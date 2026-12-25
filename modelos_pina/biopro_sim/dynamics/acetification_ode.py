from dataclasses import dataclass
from typing import Dict, Optional
import numpy as np
from scipy.integrate import solve_ivp


@dataclass
class AcetificationODEParams:
    """
    Stiff 6-state semi-continuous submerged acetification kinetics
    (Jiménez-Hornero / García-García; Emde, 2017; Ebrahimi, 2026).
    Captures fast dissolved O2 depletion and anoxic cell death during ZNI power outages.
    """
    O_star_gL: float = 0.0072       # Dissolved O2 saturation at 30 C [g/L] (7.2 mg/L)
    kLa_h: float = 260.0            # Oxygen mass transfer coefficient [h^-1] (Frings turbine)
    qE_max: float = 7.45            # Max specific ethanol oxidation rate [g EtOH / (g Xv * h)]
    KE_gL: float = 1.20             # Ethanol Monod constant [g/L]
    KO_gL: float = 0.0005           # Dissolved O2 Monod constant [g/L] (0.5 mg/L)
    A_inh_gL: float = 95.0          # Acetic acid inhibition ceiling [g/L]
    Yx_e: float = 0.012             # Biomass yield on oxidized ethanol [g Xv / g EtOH]
    kd_base: float = 0.015          # Basal cell death rate [h^-1]
    kd_anox: float = 280.0          # Anoxic cell death rate when O < O_crit [h^-1] (30-45 s lethal window)
    O_crit_gL: float = 0.0005       # Critical dissolved O2 threshold [g/L] (0.5 mg/L)
    eta_acet: float = 0.94          # Practical stoichiometric yield (94% of 1.304 g/g)
    delta_h_kj_mol: float = -493.0  # Exothermic heat of acetification [kJ/mol AcOH]
    E_stop_gL: float = 2.10         # Semi-continuous discharge trigger (~0.21-0.27% EtOH)
    Xv0_gL: float = 0.18            # Initial viable Acetobacter after reload into active heel [g/L]
    Xd0_gL: float = 0.02            # Initial dead cells [g/L]
    O0_gL: float = 0.0042           # Initial dissolved O2 [g/L]


@dataclass
class AcetificationODEResult:
    t_h: np.ndarray
    Xv_gL: np.ndarray
    Xd_gL: np.ndarray
    E_gL: np.ndarray
    A_gL: np.ndarray
    O_mgL: np.ndarray
    V_L: np.ndarray
    q_cool_kw: np.ndarray
    duration_h: float
    completed: bool
    survival_pct_post_outage: float
    min_O_mgL: float
    final_E_gL: float
    final_A_gL: float
    total_cooling_gj: float
    peak_cooling_kw: float
    avg_cooling_kw: float
    peak_to_avg_ratio: float


def solve_acetification_ode(
    E0_gL: float = 34.4,
    A0_gL: float = 14.9,
    working_volume_m3: float = 4.8,
    params: Optional[AcetificationODEParams] = None,
    outage_duration_s: float = 0.0,
    outage_start_h: float = 8.0,
    t_max_h: float = 48.0,
    n_grid: int = 240,
) -> AcetificationODEResult:
    """
    Solves the stiff 6-ODE submerged acetification system [Xv, Xd, E, A, O, V] using Radau.
    When outage_duration_s > 0, integrates piecewise across [0, t_cut], [t_cut, t_cut+dt], [t_cut+dt, t_max]
    so the stiff solver resolves every second of the aeration blackout accurately.
    """
    p = params or AcetificationODEParams()
    MW_E, MW_A, MW_O = 46.0684, 60.0520, 31.9988
    V0_L = working_volume_m3 * 1000.0
    y0 = [p.Xv0_gL, p.Xd0_gL, E0_gL, A0_gL, p.O0_gL, V0_L]

    def rhs(t, y, kLa_override=None):
        Xv, Xd, E, A, O, V = [max(v, 0.0) for v in y]
        kLa = p.kLa_h if kLa_override is None else kLa_override
        f_E = E / (p.KE_gL + E)
        f_O = O / (p.KO_gL + O)
        f_A = max(0.0, 1.0 - (A / p.A_inh_gL) ** 1.5)
        r_E = p.qE_max * Xv * f_E * f_O * f_A
        r_A = r_E * (MW_A / MW_E) * p.eta_acet
        r_O = r_E * (MW_O / MW_E) * 1.08
        r_Xc = p.Yx_e * r_E
        anox = 1.0 / (1.0 + np.exp(np.clip((O - p.O_crit_gL) / 0.00008, -50.0, 50.0)))
        r_Xd = (p.kd_base + p.kd_anox * anox) * Xv
        return [r_Xc - r_Xd, r_Xd, -r_E, r_A, kLa * (p.O_star_gL - O) - r_O, 0.0]

    def ev_done(t, y):
        return y[2] - p.E_stop_gL
    ev_done.terminal = True
    ev_done.direction = -1

    if outage_duration_s > 0.0:
        t1 = outage_start_h
        t2 = outage_start_h + outage_duration_s / 3600.0
        s1 = solve_ivp(lambda t, y: rhs(t, y, p.kLa_h), [0.0, t1], y0, method="Radau", events=ev_done, max_step=0.1, rtol=1e-6, atol=1e-9)
        s2 = solve_ivp(lambda t, y: rhs(t, y, 0.0), [t1, t2], s1.y[:, -1], method="Radau", max_step=0.5/3600.0, rtol=1e-6, atol=1e-9)
        s3 = solve_ivp(lambda t, y: rhs(t, y, p.kLa_h), [t2, t_max_h], s2.y[:, -1], method="Radau", events=ev_done, max_step=0.15, rtol=1e-6, atol=1e-9)
        t_raw = np.concatenate([s1.t, s2.t[1:], s3.t[1:]])
        y_raw = np.concatenate([s1.y, s2.y[:, 1:], s3.y[:, 1:]], axis=1)
        xv_pre, xv_post = float(s1.y[0, -1]), float(s2.y[0, -1])
        completed = len(s3.t_events[0]) > 0 or len(s1.t_events[0]) > 0
        # Preserve fine outage points alongside regular grid for clean plotting
        t_base = np.linspace(0.0, float(t_raw[-1]), n_grid)
        t_grid = np.unique(np.concatenate([t_base, s2.t]))
    else:
        sol = solve_ivp(lambda t, y: rhs(t, y, p.kLa_h), [0.0, t_max_h], y0, method="Radau", events=ev_done, max_step=0.1, rtol=1e-6, atol=1e-9)
        t_raw, y_raw = sol.t, sol.y
        xv_pre = xv_post = float(np.interp(outage_start_h, t_raw, y_raw[0]))
        completed = len(sol.t_events[0]) > 0
        t_grid = np.linspace(0.0, float(t_raw[-1]), n_grid)

    Xv_g = np.interp(t_grid, t_raw, y_raw[0])
    Xd_g = np.interp(t_grid, t_raw, y_raw[1])
    E_g = np.interp(t_grid, t_raw, y_raw[2])
    A_g = np.interp(t_grid, t_raw, y_raw[3])
    O_g = np.interp(t_grid, t_raw, y_raw[4])
    V_g = np.interp(t_grid, t_raw, y_raw[5])

    # Instantaneous heat release [kW_th] = r_A [g/(L*h)] * V [L] / MW_A * (-deltaH [kJ/mol]) / 3600
    r_A_arr = np.array([
        rhs(t, [xv, xd, e, a, o, v], 0.0 if (outage_duration_s > 0 and outage_start_h <= t <= outage_start_h + outage_duration_s/3600.0) else p.kLa_h)[3]
        for t, xv, xd, e, a, o, v in zip(t_grid, Xv_g, Xd_g, E_g, A_g, O_g, V_g)
    ])
    q_cool_kw = r_A_arr * V_g / MW_A * (-p.delta_h_kj_mol) / 3600.0
    tot_cool_gj = float(np.trapezoid(q_cool_kw, t_grid) * 3600.0 / 1e6)
    t_end = float(t_grid[-1])
    peak_kw = float(np.max(q_cool_kw))
    avg_kw = float(tot_cool_gj * 1e6 / (t_end * 3600.0)) if t_end > 0 else 0.0

    return AcetificationODEResult(
        t_h=t_grid,
        Xv_gL=Xv_g,
        Xd_gL=Xd_g,
        E_gL=E_g,
        A_gL=A_g,
        O_mgL=O_g * 1000.0,
        V_L=V_g,
        q_cool_kw=q_cool_kw,
        duration_h=t_end,
        completed=completed,
        survival_pct_post_outage=(xv_post / xv_pre * 100.0) if xv_pre > 0 else 0.0,
        min_O_mgL=float(np.min(O_g) * 1000.0),
        final_E_gL=float(E_g[-1]),
        final_A_gL=float(A_g[-1]),
        total_cooling_gj=tot_cool_gj,
        peak_cooling_kw=peak_kw,
        avg_cooling_kw=avg_kw,
        peak_to_avg_ratio=peak_kw / avg_kw if avg_kw > 0 else 1.0,
    )


def simulate_zni_power_outage_suite(
    E0_gL: float = 34.4,
    A0_gL: float = 14.9,
    working_volume_m3: float = 4.8,
) -> Dict[str, AcetificationODEResult]:
    """Runs the 3-way ZNI power outage stress test (Normal vs 5s Backup Genset vs 45s Blackout)."""
    return {
        "normal_0s": solve_acetification_ode(E0_gL, A0_gL, working_volume_m3, outage_duration_s=0.0),
        "genset_5s": solve_acetification_ode(E0_gL, A0_gL, working_volume_m3, outage_duration_s=5.0, outage_start_h=8.0),
        "blackout_45s": solve_acetification_ode(E0_gL, A0_gL, working_volume_m3, outage_duration_s=45.0, outage_start_h=8.0),
    }
