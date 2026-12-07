from dataclasses import dataclass
from typing import Dict, Optional
import numpy as np
from scipy.integrate import solve_ivp


@dataclass
class MonodKineticParams:
    """
    Monod growth with ethanol inhibition and cell death (Corsano et al., 2004;
    calibrated on Murcia Palacios, 2013 for Chocó pineapple must at 30 C, pH 4.5).
    """
    mu_max: float = 0.363         # Maximum specific growth rate [h^-1]
    Ks: float = 1.50              # Substrate half-saturation constant [g/L]
    P_max: float = 95.4           # Ethanol inhibition ceiling [g/L]
    X0: float = 0.50              # Initial viable yeast inoculum [g/L]
    Y_xs: float = 0.0825          # Biomass yield on consumed sugar [g X / g S]
    Y_ps: float = 0.4227          # Ethanol yield on consumed sugar [g P / g S] (<= 0.511 SAT ceiling)
    kd: float = 0.010             # First-order death rate [h^-1]
    target_conversion: float = 0.97
    delta_h_kj_mol_hexose: float = -96.6   # Exothermic heat of fermentation [kJ/mol hexose]
    mw_hexose: float = 180.1559


@dataclass
class FermentationODEResult:
    t_h: np.ndarray
    X_gL: np.ndarray
    S_gL: np.ndarray
    P_gL: np.ndarray
    q_cool_kw: np.ndarray
    duration_h: float
    conversion_achieved: float
    final_ethanol_gL: float
    final_sugar_gL: float
    final_biomass_gL: float
    total_cooling_gj: float
    peak_cooling_kw: float
    avg_cooling_kw: float
    peak_to_avg_ratio: float


def solve_alcoholic_fermentation_ode(
    S0_gL: float,
    volume_m3: float,
    params: Optional[MonodKineticParams] = None,
    t_max_h: float = 40.0,
    n_grid: int = 200,
) -> FermentationODEResult:
    """
    Integrates the ethanol-inhibited Monod ODE system using LSODA with event detection
    at target sugar conversion, enforcing the Gay-Lussac Stoichiometric Audit Test (SAT).
    """
    p = params or MonodKineticParams()
    # Stoichiometric Audit Test (SAT): Gay-Lussac ceiling (0.511 g/g hexose; 0.538 g/g sucrose)
    if p.Y_ps > 0.511 + 1e-6:
        raise ValueError(f"SAT Violation: Y_ps={p.Y_ps:.4f} exceeds Gay-Lussac ceiling (0.511 g/g hexose).")

    S_target = S0_gL * (1.0 - p.target_conversion)

    def rhs(t, y):
        X = max(y[0], 0.0)
        S = max(y[1], 0.0)
        P = max(y[2], 0.0)
        mu = p.mu_max * (S / (p.Ks + S)) * max(0.0, 1.0 - P / p.P_max)
        dX = mu * X - p.kd * X
        dS = -(mu * X) / p.Y_xs
        dP = p.Y_ps * (mu * X) / p.Y_xs
        return [dX, dS, dP]

    def stop_event(t, y):
        return y[1] - S_target
    stop_event.terminal = True
    stop_event.direction = -1

    sol = solve_ivp(
        rhs, [0.0, t_max_h], [p.X0, S0_gL, 0.0],
        method="LSODA", events=stop_event, max_step=0.05, rtol=1e-7, atol=1e-9
    )
    t_end = float(sol.t[-1])
    t_grid = np.linspace(0.0, t_end, n_grid)
    X_g = np.interp(t_grid, sol.t, sol.y[0])
    S_g = np.interp(t_grid, sol.t, sol.y[1])
    P_g = np.interp(t_grid, sol.t, sol.y[2])

    # Instantaneous sugar consumption rate [g/(L*h)] -> cooling duty [kW_th]
    # dS_dt [g/(L*h)] * V [L] = g/h -> / MW_hexose = mol/h -> * (-deltaH [kJ/mol]) / 3600 = kW_th
    V_L = volume_m3 * 1000.0
    dS_abs = np.array([abs(rhs(t, [x, s, pr])[1]) for t, x, s, pr in zip(t_grid, X_g, S_g, P_g)])
    q_cool_kw = dS_abs * V_L / p.mw_hexose * (-p.delta_h_kj_mol_hexose) / 3600.0

    # Exact integral via trapezoidal rule [GJ]
    total_cool_gj = float(np.trapezoid(q_cool_kw, t_grid) * 3600.0 / 1e6)
    peak_kw = float(np.max(q_cool_kw))
    avg_kw = float(total_cool_gj * 1e6 / (t_end * 3600.0)) if t_end > 0 else 0.0
    conv_ach = (S0_gL - float(S_g[-1])) / S0_gL if S0_gL > 0 else 0.0

    return FermentationODEResult(
        t_h=t_grid,
        X_gL=X_g,
        S_gL=S_g,
        P_gL=P_g,
        q_cool_kw=q_cool_kw,
        duration_h=t_end,
        conversion_achieved=conv_ach,
        final_ethanol_gL=float(P_g[-1]),
        final_sugar_gL=float(S_g[-1]),
        final_biomass_gL=float(X_g[-1]),
        total_cooling_gj=total_cool_gj,
        peak_cooling_kw=peak_kw,
        avg_cooling_kw=avg_kw,
        peak_to_avg_ratio=peak_kw / avg_kw if avg_kw > 0 else 1.0,
    )
