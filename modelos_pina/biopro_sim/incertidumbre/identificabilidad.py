from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from ..fenomenos.fermentation_ode import MonodKineticParams, FermentationODEResult, solve_alcoholic_fermentation_ode


@dataclass
class IdentifiabilityPoint:
    x0_assay_gL: float
    mu_max_h: float
    # Plant performance at X0_plant = 0.5 g/L (central plant inoculum)
    t_ferm_05_h: float
    q_peak_05_kw: float
    t_cycle_05_h: float
    # Plant performance at X0_plant = 2.0 g/L (high starter culture)
    t_ferm_20_h: float
    q_peak_20_kw: float
    t_cycle_20_h: float
    # Moresi fermenter count at peak flow Q_peak (10 m3 vessel, 80% fill = 8 m3 useful)
    nf_required_peak: float


@dataclass
class IdentifiabilityResult:
    S0_assay_gL: float
    P_target_gL: float
    t_assay_h: float
    points: List[IdentifiabilityPoint]
    mu_min: float
    mu_max: float
    t_band_05_h: Tuple[float, float]
    t_band_20_h: Tuple[float, float]
    q_peak_band_05_kw: Tuple[float, float]
    q_peak_band_20_kw: Tuple[float, float]
    time_ratio_20: float
    time_ratio_05: float
    chiller_ratio_05: float
    extreme_trajectories_05: Dict[str, FermentationODEResult]
    extreme_trajectories_20: Dict[str, FermentationODEResult]


def _ethanol_at_t(mu_max: float, x0: float, S0: float, t_eval: float, base_p: MonodKineticParams) -> float:
    def rhs(t, y):
        X, S, P = max(y[0], 0.0), max(y[1], 0.0), max(y[2], 0.0)
        mu = mu_max * (S / (base_p.Ks + S)) * max(0.0, 1.0 - P / base_p.P_max)
        return [mu * X - base_p.kd * X, -(mu * X) / base_p.Y_xs, base_p.Y_ps * (mu * X) / base_p.Y_xs]
    sol = solve_ivp(rhs, [0.0, t_eval], [x0, S0, 0.0], method="LSODA", max_step=0.05, rtol=1e-7, atol=1e-9)
    return float(sol.y[2, -1])


def run_kinetic_identifiability_analysis(
    S0_gL: float = 158.83,
    P_measured_gL: float = 65.31,
    t_measured_h: float = 12.5,
    batch_vol_m3: float = 7.31,
    q_must_peak_m3_h: float = 0.55,
    vessel_vol_m3: float = 10.0,
    turnaround_h: float = 3.5,
    x0_min: float = 0.05,
    x0_max: float = 2.00,
    n_points: int = 16,
) -> IdentifiabilityResult:
    """
    Solves the structural/practical kinetic non-identifiability ridge (mu_max, X0_assay)
    compatible with the single endpoint measured by Murcia Palacios (2013):
    P(12.5 h) = 65.31 g/L from S0 = 158.83 g/L at 30 C, pH 4.5.
    Propagates the resulting parameter band upward to P-206 fermentation time,
    exponential chiller peak load, and Moresi fermenter sizing.
    """
    base_p = MonodKineticParams()
    x0_grid = np.geomspace(x0_min, x0_max, n_points)
    points: List[IdentifiabilityPoint] = []
    traj_05: Dict[str, FermentationODEResult] = {}
    traj_20: Dict[str, FermentationODEResult] = {}

    for idx, x0 in enumerate(x0_grid):
        mu_sol = float(brentq(
            lambda m: _ethanol_at_t(m, float(x0), S0_gL, t_measured_h, base_p) - P_measured_gL,
            0.10, 1.00, xtol=1e-5
        ))
        r05 = solve_alcoholic_fermentation_ode(
            S0_gL, batch_vol_m3, MonodKineticParams(mu_max=mu_sol, X0=0.50, target_conversion=0.97)
        )
        r20 = solve_alcoholic_fermentation_ode(
            S0_gL, batch_vol_m3, MonodKineticParams(mu_max=mu_sol, X0=2.00, target_conversion=0.97)
        )
        # Moresi's sizing rule: N_F = 1 + Q_peak * (t_ferm + turnaround) / (0.80 * V_F)
        t_cyc_05 = r05.duration_h + turnaround_h
        t_cyc_20 = r20.duration_h + turnaround_h
        nf_req = 1.0 + q_must_peak_m3_h * t_cyc_05 / (0.80 * vessel_vol_m3)

        points.append(IdentifiabilityPoint(
            x0_assay_gL=float(x0),
            mu_max_h=mu_sol,
            t_ferm_05_h=r05.duration_h,
            q_peak_05_kw=r05.peak_cooling_kw,
            t_cycle_05_h=t_cyc_05,
            t_ferm_20_h=r20.duration_h,
            q_peak_20_kw=r20.peak_cooling_kw,
            t_cycle_20_h=t_cyc_20,
            nf_required_peak=nf_req,
        ))
        if idx == 0:
            traj_05["rapido"] = r05
            traj_20["rapido"] = r20
        elif idx == n_points // 2:
            traj_05["central"] = r05
            traj_20["central"] = r20
        elif idx == n_points - 1:
            traj_05["lento"] = r05
            traj_20["lento"] = r20

    t05 = [pt.t_ferm_05_h for pt in points]
    t20 = [pt.t_ferm_20_h for pt in points]
    q05 = [pt.q_peak_05_kw for pt in points]
    q20 = [pt.q_peak_20_kw for pt in points]
    mus = [pt.mu_max_h for pt in points]

    return IdentifiabilityResult(
        S0_assay_gL=S0_gL,
        P_target_gL=P_measured_gL,
        t_assay_h=t_measured_h,
        points=points,
        mu_min=min(mus),
        mu_max=max(mus),
        t_band_05_h=(min(t05), max(t05)),
        t_band_20_h=(min(t20), max(t20)),
        q_peak_band_05_kw=(min(q05), max(q05)),
        q_peak_band_20_kw=(min(q20), max(q20)),
        time_ratio_20=max(t20) / min(t20),
        time_ratio_05=max(t05) / min(t05),
        chiller_ratio_05=max(q05) / min(q05),
        extreme_trajectories_05=traj_05,
        extreme_trajectories_20=traj_20,
    )
