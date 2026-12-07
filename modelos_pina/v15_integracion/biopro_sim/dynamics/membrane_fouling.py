from dataclasses import dataclass
from typing import Optional
import numpy as np
from scipy.integrate import solve_ivp


@dataclass
class MembraneFoulingParams:
    """
    Resistance-in-series + cake-filtration dynamic cross-flow UF/MF parameters
    (Nor et al., 2016, 2018; Laorko et al., 2010).
    """
    Rm: float = 1.25e13            # Intrinsic ceramic membrane resistance [m^-1]
    alpha_cake: float = 5.5e9      # Reversible cake deposition coefficient [m^-1 / ((g/L)*LMH*h)]
    k_shear: float = 0.35          # Cross-flow shear removal rate [h^-1]
    beta_irrev: float = 7.5e8      # Irreversible pore-blocking rate [m^-1 / ((g/L)*LMH*h)]
    mu0_pa_s: float = 0.00115      # Base permeate viscosity at 20 C [Pa*s]
    visc_slope: float = 0.003      # Viscosity sensitivity to retentate concentration [1/(g/L)]
    j_min_lmh: float = 4.0         # Minimum flux threshold triggering early CIP [LMH]
    pump_base_kw: float = 1.2      # Cross-flow recirculation baseline pump power [kW]
    pump_pressure_factor: float = 0.06  # Extra pumping power with rising resistance [kW per 1e13 m^-1]


UF1_75KDA_DEFAULTS = MembraneFoulingParams(
    Rm=1.25e13, alpha_cake=5.5e9, k_shear=0.35, beta_irrev=7.5e8, pump_base_kw=1.8
)
UF2_10KDA_DEFAULTS = MembraneFoulingParams(
    Rm=2.05e13, alpha_cake=1.35e10, k_shear=0.30, beta_irrev=2.1e9, pump_base_kw=2.2
)


@dataclass
class MembraneODEResult:
    t_h: np.ndarray
    Vp_L: np.ndarray
    J_lmh: np.ndarray
    Cb_gL: np.ndarray
    R_rev: np.ndarray
    R_irr: np.ndarray
    power_kw: np.ndarray
    duration_h: float
    j_initial_lmh: float
    j_final_lmh: float
    j_avg_lmh: float
    rm_pct: float
    r_rev_pct: float
    r_irr_pct: float
    early_cip_triggered: bool


def solve_membrane_fouling_ode(
    V0_L: float,
    area_m2: float,
    concentration_factor: float,
    tmp_bar: float,
    Cb0_gL: float,
    R_solute: float = 0.96,
    params: Optional[MembraneFoulingParams] = None,
    t_max_h: float = 20.0,
    n_grid: int = 160,
) -> MembraneODEResult:
    """
    Integrates batch concentration ultrafiltration with dynamic cake resistance,
    cross-flow shear scouring, irreversible pore blocking, and viscosity rise.
    """
    p = params or UF1_75KDA_DEFAULTS
    Vp_target = V0_L * (1.0 - 1.0 / concentration_factor)
    TMP_Pa = tmp_bar * 1e5

    def eval_flux(Vp, Rr, Ri):
        Vr = max(V0_L - Vp, V0_L / (concentration_factor * 1.15))
        vrf_cur = V0_L / Vr
        Cb = Cb0_gL * (vrf_cur ** R_solute)
        mu = p.mu0_pa_s * (1.0 + p.visc_slope * max(0.0, Cb - Cb0_gL))
        J_ms = TMP_Pa / (mu * (p.Rm + Rr + Ri))
        return J_ms * 3.6e6, Cb  # LMH, g/L

    def rhs(t, y):
        Vp, Rr, Ri = y
        J_lmh, Cb = eval_flux(Vp, Rr, Ri)
        dVp = area_m2 * J_lmh
        dRr = p.alpha_cake * Cb * J_lmh - p.k_shear * Rr
        dRi = p.beta_irrev * Cb * J_lmh
        return [dVp, dRr, dRi]

    def ev_target(t, y):
        return Vp_target - y[0]
    ev_target.terminal = True
    ev_target.direction = -1

    def ev_jmin(t, y):
        J_lmh, _ = eval_flux(y[0], y[1], y[2])
        return J_lmh - p.j_min_lmh
    ev_jmin.terminal = True
    ev_jmin.direction = -1

    sol = solve_ivp(
        rhs, [0.0, t_max_h], [0.0, 0.0, 0.0],
        method="LSODA", events=[ev_target, ev_jmin], max_step=0.05, rtol=1e-6, atol=1e-8
    )
    t_end = float(sol.t[-1])
    early_cip = len(sol.t_events[1]) > 0 and len(sol.t_events[0]) == 0
    t_grid = np.linspace(0.0, t_end, n_grid)
    Vp_g = np.interp(t_grid, sol.t, sol.y[0])
    Rr_g = np.interp(t_grid, sol.t, sol.y[1])
    Ri_g = np.interp(t_grid, sol.t, sol.y[2])

    J_g = np.zeros_like(t_grid)
    Cb_g = np.zeros_like(t_grid)
    P_g = np.zeros_like(t_grid)
    for i in range(len(t_grid)):
        J_g[i], Cb_g[i] = eval_flux(Vp_g[i], Rr_g[i], Ri_g[i])
        R_tot_i = p.Rm + Rr_g[i] + Ri_g[i]
        P_g[i] = p.pump_base_kw + p.pump_pressure_factor * (R_tot_i / 1e13)

    R_tot_end = p.Rm + float(Rr_g[-1]) + float(Ri_g[-1])
    j_avg = float(Vp_g[-1]) / (area_m2 * t_end) if t_end > 0 else 0.0

    return MembraneODEResult(
        t_h=t_grid,
        Vp_L=Vp_g,
        J_lmh=J_g,
        Cb_gL=Cb_g,
        R_rev=Rr_g,
        R_irr=Ri_g,
        power_kw=P_g,
        duration_h=t_end,
        j_initial_lmh=float(J_g[0]),
        j_final_lmh=float(J_g[-1]),
        j_avg_lmh=j_avg,
        rm_pct=p.Rm / R_tot_end * 100.0,
        r_rev_pct=float(Rr_g[-1]) / R_tot_end * 100.0,
        r_irr_pct=float(Ri_g[-1]) / R_tot_end * 100.0,
        early_cip_triggered=early_cip,
    )
