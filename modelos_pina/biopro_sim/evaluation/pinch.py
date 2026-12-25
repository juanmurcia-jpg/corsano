from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np


@dataclass
class ThermalStream:
    stream_id: str
    name: str
    stream_type: str        # 'HOT' or 'COLD'
    t_supply_c: float
    t_target_c: float
    duty_kw_avg: float      # Annual-average continuous equivalent duty [kW_th]
    duty_gj_yr: float
    note: str = ""

    @property
    def mcp_kw_K(self) -> float:
        dt = abs(self.t_target_c - self.t_supply_c)
        return self.duty_kw_avg / dt if dt > 0.1 else self.duty_kw_avg


@dataclass
class PinchAnalysisResult:
    dt_min_c: float
    streams: List[ThermalStream]
    t_pinch_shifted_c: float
    t_pinch_hot_c: float
    t_pinch_cold_c: float
    q_hot_demand_kw: float
    q_cold_demand_kw: float
    qh_min_kw: float
    qc_min_kw: float
    q_recovery_max_kw: float
    q_recovery_gj_yr: float
    lpg_savings_pct_of_v52: float
    lpg_savings_mm_cop_yr: float
    # Composite curve points (H [kW], T [C])
    hot_H_kw: np.ndarray
    hot_T_c: np.ndarray
    cold_H_kw: np.ndarray
    cold_T_c: np.ndarray
    gcc_H_kw: np.ndarray
    gcc_T_shifted_c: np.ndarray
    dt_sweep: List[Dict[str, float]]


def extract_escala_b_thermal_streams(sim_v52: Dict, n_batches: int = 265, aot_h: float = 7889.0) -> List[ThermalStream]:
    """
    Extracts time-averaged thermal streams [kW_th] from the rigorous v5.2 plant balance
    for Pinch Analysis (Linnhoff & Hindmarsh, 1983).
    """
    smap = {s.id: s for s in sim_v52["streams"]}
    pmap = {p.id: p for p in sim_v52["procedures"]}
    es = sim_v52["energy_summary"]

    def gj_to_kw(gj_yr: float) -> float:
        return (gj_yr * 1e6) / (aot_h * 3600.0)

    # COLD STREAMS (Require Heating)
    q_mac_gj = pmap["P-201"].heating_gj_batch * n_batches
    q_dry_tot_gj = pmap["P-501"].heating_gj_batch * n_batches
    # Split belt dryer into sensible preheating (29 -> 65 C, ~12%) and evaporation (65 -> 80 C, ~88%)
    q_dry_sens_gj = q_dry_tot_gj * 0.12
    q_dry_evap_gj = q_dry_tot_gj * 0.88
    # Hot caustic CIP heating (40% of unit CIP water heated from 25 -> 55 C)
    cip_m3 = es["water_balance"]["cip_units_m3_yr"]
    q_cip_gj = (cip_m3 * 0.40 * 1000.0 * 4.184 * (55.0 - 25.0)) / 1e6

    # HOT STREAMS (Require Cooling)
    # H1: Macerated pulp/juice cooling P-201 -> P-203 (55 -> 22 C)
    q_h1_gj = pmap["P-203"].cooling_gj_batch * n_batches + (smap["S-202"].annual_mass_t(n_batches) * 1000.0 * 3.9 * (55.0 - 32.0)) / 1e6
    # H2: Peel+core juice cooling P-302 -> P-303 (28 -> 20 C)
    q_h2_gj = pmap["P-303"].cooling_gj_batch * n_batches
    # H3: Wine fermentation exothermic heat P-206 (30.5 -> 29.5 C)
    q_h3_gj = pmap["P-206"].cooling_gj_batch * n_batches
    # H4: Submerged acetifier exothermic heat P-404 (30.5 -> 29.5 C)
    q_h4_gj = pmap["P-404"].cooling_gj_batch * n_batches
    # H5: Humid dryer exhaust vapor partial condensation recovery (85 -> 52 C, ~30% recoverable latent/sensible)
    q_h5_gj = q_dry_evap_gj * 0.22

    return [
        ThermalStream("C1", "Maceración pulpa P-201", "COLD", 28.0, 55.0, gj_to_kw(q_mac_gj), q_mac_gj, "Calentamiento enzimático"),
        ThermalStream("C2", "Precalentamiento torta P-501", "COLD", 29.0, 65.0, gj_to_kw(q_dry_sens_gj), q_dry_sens_gj, "Sensible secador banda"),
        ThermalStream("C3", "Evaporación secador P-501", "COLD", 65.0, 80.0, gj_to_kw(q_dry_evap_gj), q_dry_evap_gj, "Carga térmica dominante"),
        ThermalStream("C4", "Agua caliente CIP alcalino", "COLD", 25.0, 55.0, gj_to_kw(q_cip_gj), q_cip_gj, "40% CIP NaOH 55 °C"),
        ThermalStream("H1", "Enfriamiento mosto P-201→P-203", "HOT", 55.0, 22.0, gj_to_kw(q_h1_gj), q_h1_gj, "Corriente caliente S2"),
        ThermalStream("H2", "Enfriamiento jugo C+C P-303", "HOT", 28.0, 20.0, gj_to_kw(q_h2_gj), q_h2_gj, "Protección bromelina 20 °C"),
        ThermalStream("H3", "Calor fermentación vino P-206", "HOT", 31.0, 29.0, gj_to_kw(q_h3_gj), q_h3_gj, "Exotérmico 30 °C"),
        ThermalStream("H4", "Calor acetificación P-404", "HOT", 31.0, 29.0, gj_to_kw(q_h4_gj), q_h4_gj, "Exotérmico 30 °C"),
        ThermalStream("H5", "Vaho húmedo secador P-501", "HOT", 85.0, 52.0, gj_to_kw(q_h5_gj), q_h5_gj, "Recuperable en economizador"),
    ]


def _problem_table_solve(streams: List[ThermalStream], dt_min: float):
    # Shifted temperatures: T*_hot = T - dt_min/2; T*_cold = T + dt_min/2
    pts = set()
    shifted = []
    for s in streams:
        if s.stream_type == "HOT":
            ts, tt = s.t_supply_c - 0.5 * dt_min, s.t_target_c - 0.5 * dt_min
        else:
            ts, tt = s.t_supply_c + 0.5 * dt_min, s.t_target_c + 0.5 * dt_min
        t_hi, t_lo = max(ts, tt), min(ts, tt)
        pts.add(t_hi); pts.add(t_lo)
        shifted.append((s.stream_type, t_hi, t_lo, s.mcp_kw_K))

    levels = sorted(pts, reverse=True)
    casc = [0.0]
    for i in range(len(levels) - 1):
        t_top, t_bot = levels[i], levels[i + 1]
        dT = t_top - t_bot
        sum_hot = sum(mcp for st, hi, lo, mcp in shifted if st == "HOT" and hi >= t_top - 1e-9 and lo <= t_bot + 1e-9)
        sum_cold = sum(mcp for st, hi, lo, mcp in shifted if st == "COLD" and hi >= t_top - 1e-9 and lo <= t_bot + 1e-9)
        casc.append(casc[-1] + (sum_hot - sum_cold) * dT)

    min_c = min(casc)
    qh_min = max(0.0, -min_c)
    gcc_H = np.array([c + qh_min for c in casc])
    qc_min = float(gcc_H[-1])
    pinch_idx = int(np.argmin(gcc_H))
    t_pinch_sh = float(levels[pinch_idx])
    return levels, gcc_H, qh_min, qc_min, t_pinch_sh


def _build_composite(streams: List[ThermalStream], stype: str) -> Tuple[np.ndarray, np.ndarray]:
    sub = [s for s in streams if s.stream_type == stype]
    pts = sorted({s.t_supply_c for s in sub} | {s.t_target_c for s in sub})
    H_vals = [0.0]
    for i in range(len(pts) - 1):
        t_lo, t_hi = pts[i], pts[i + 1]
        mcp_sum = sum(
            s.mcp_kw_K for s in sub
            if min(s.t_supply_c, s.t_target_c) <= t_lo + 1e-9 and max(s.t_supply_c, s.t_target_c) >= t_hi - 1e-9
        )
        H_vals.append(H_vals[-1] + mcp_sum * (t_hi - t_lo))
    return np.array(H_vals), np.array(pts)


def run_pinch_analysis(
    sim_v52: Dict,
    dt_min_c: float = 10.0,
    aot_h: float = 7889.0,
    lpg_price_cop_mj: float = 159.0,
) -> PinchAnalysisResult:
    """Runs exact Pinch Analysis (Problem Table Algorithm + Composite Curves + Delta-T_min sweep)."""
    streams = extract_escala_b_thermal_streams(sim_v52, aot_h=aot_h)
    levels, gcc_H, qh_min, qc_min, t_pinch_sh = _problem_table_solve(streams, dt_min_c)

    q_cold_dem = sum(s.duty_kw_avg for s in streams if s.stream_type == "COLD")
    q_hot_dem = sum(s.duty_kw_avg for s in streams if s.stream_type == "HOT")
    q_rec_kw = max(0.0, q_cold_dem - qh_min)
    q_rec_gj = q_rec_kw * aot_h * 3600.0 / 1e6

    lpg_v52 = sim_v52["energy_summary"]["lpg_backup_gj_yr"]
    lpg_sav_pct = min(100.0, q_rec_gj / lpg_v52 * 100.0) if lpg_v52 > 0 else 0.0
    lpg_sav_mm = (q_rec_gj * 1000.0 * lpg_price_cop_mj) / 1e6

    hot_H, hot_T = _build_composite(streams, "HOT")
    cold_H_raw, cold_T = _build_composite(streams, "COLD")
    # Shift cold composite curve right by qc_min so closest vertical approach == dt_min
    cold_H = cold_H_raw + qc_min

    sweep = []
    for dt in (5.0, 10.0, 15.0, 20.0):
        _, _, qh_d, qc_d, tp_d = _problem_table_solve(streams, dt)
        rec_d = max(0.0, q_cold_dem - qh_d)
        sweep.append({
            "dt_min_c": dt, "t_pinch_c": tp_d, "qh_min_kw": qh_d,
            "qc_min_kw": qc_d, "q_rec_kw": rec_d, "q_rec_gj_yr": rec_d * aot_h * 3600.0 / 1e6
        })

    return PinchAnalysisResult(
        dt_min_c=dt_min_c, streams=streams,
        t_pinch_shifted_c=t_pinch_sh, t_pinch_hot_c=t_pinch_sh + 0.5 * dt_min_c, t_pinch_cold_c=t_pinch_sh - 0.5 * dt_min_c,
        q_hot_demand_kw=q_hot_dem, q_cold_demand_kw=q_cold_dem,
        qh_min_kw=qh_min, qc_min_kw=qc_min, q_recovery_max_kw=q_rec_kw, q_recovery_gj_yr=q_rec_gj,
        lpg_savings_pct_of_v52=lpg_sav_pct, lpg_savings_mm_cop_yr=lpg_sav_mm,
        hot_H_kw=hot_H, hot_T_c=hot_T, cold_H_kw=cold_H, cold_T_c=cold_T,
        gcc_H_kw=gcc_H, gcc_T_shifted_c=np.array(levels), dt_sweep=sweep,
    )
