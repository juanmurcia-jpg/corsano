"""
etapa2_dinamica_v16.py — Closed-Loop Stage-2 Dynamic ZNI Certification for Reformulated MILP v16
================================================================================================
Couples the optimal food-safe, 100%-fruit MILP v16 plant (zero leaf vinegar, zero panela, zero W1/V1/V2-V3)
to the audited continuous-time ODE and discrete-event ZNI physics engines:
  1. 4-EDO non-isothermal wine/must fermentation stability (P-206: Chiller 7.5 C vs 50% derated vs 28 C tower).
  2. 7-EDO non-isothermal submerged acetification stability (P-404 sized to actual MILP v16 V_acet, thermal death >33.5 C).
  3. 6-EDO anoxic Acetobacter mortality under ZNI power outages (0, 15, 30, 45, 60, 120 s -> >30 s lethal threshold).
  4. 4-EDO physical refutation of L. thermotolerans at 17 C in 30 C Bajo Atrato climate (I2f).
  5. DES-INOSIM (N=30 CRN, 7-day warm-up, peak May) with VBA Off-Peak peak-shaving & 16 h fluvial transit stress.
  6. Closed-loop Stage-2 CAPEX/OPEX feedback into reconciled Burk TEA v16 -> Certified Stage-2 NPV & MIRR.
"""
import os
import sys
import time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
V15_DIR = os.path.join(PARENT, "v15_integracion")
for p in (HERE, PARENT, V15_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from biopro_sim.dynamics.thermal_stability import (
    solve_p206_thermal_stability,
    solve_p404_thermal_stability,
    solve_i2f_17c_thermal_audit,
)
from biopro_sim.dynamics.acetification_ode import simulate_zni_power_outage_suite
from biopro_sim.des import DispatchConfig, run_des_monte_carlo_suite
import tea_burk as tb
import milp_v16 as mv16


def run_stage2_certification_v16(sol: dict, n_reps: int = 30) -> dict:
    """Runs complete Stage-2 dynamic & stochastic verification on a MILP v16 solution."""
    t0 = time.time()
    sizes = sol["sizes"]
    pr = sol["products"]
    tea_e1 = sol["tea"]

    acet_lab = sizes.get("Acetificador", "no")
    v_acet_nom = float(acet_lab.split()[0]) if acet_lab != "no" else 10.0
    v_acet_work = 0.80 * v_acet_nom
    ua_acet = 0.35 * v_acet_work
    w_air_acet = mv16.AERATION_KW_M3 * v_acet_nom

    # 1. Non-isothermal 4-EDO (P-206, 10 m3 fermenter -> 8.0 m3 working)
    p206 = {
        "chiller_normal": solve_p206_thermal_stability("Chiller 7.5 C (100%)", UA_kw_K=1.80, T_cw_c=7.5, chiller_avail=1.0, V_m3=8.0),
        "chiller_derated": solve_p206_thermal_stability("Chiller 7.5 C (50%)", UA_kw_K=1.80, T_cw_c=7.5, chiller_avail=0.5, V_m3=8.0),
        "tropical_tower": solve_p206_thermal_stability("Tropical cooling tower (28 C)", UA_kw_K=1.80, T_cw_c=28.0, chiller_avail=1.0, V_m3=8.0),
    }

    # 2. Non-isothermal 7-EDO (P-404 sized to actual MILP v16 acetifier!)
    p404 = {
        "chiller_normal": solve_p404_thermal_stability(f"Chiller 7.5 C (100%, {v_acet_nom:g} m3)", UA_kw_K=ua_acet, T_cw_c=7.5, chiller_avail=1.0, W_air_kw=w_air_acet, V_m3=v_acet_work),
        "chiller_derated": solve_p404_thermal_stability(f"Chiller 7.5 C (50%, {v_acet_nom:g} m3)", UA_kw_K=ua_acet, T_cw_c=7.5, chiller_avail=0.5, W_air_kw=w_air_acet, V_m3=v_acet_work),
        "tropical_tower": solve_p404_thermal_stability(f"Tropical cooling tower (28 C, {v_acet_nom:g} m3)", UA_kw_K=ua_acet, T_cw_c=28.0, chiller_avail=1.0, W_air_kw=w_air_acet, V_m3=v_acet_work),
    }

    def _ser_th(r):
        return dict(
            unit=r.unit_id, scenario=r.scenario_name, duration_h=round(r.duration_h, 2),
            completed=bool(r.completed), T_max_c=round(r.T_max_c, 2),
            HG_max_kw=round(r.HG_total_max_kw, 2), HL_cap_kw=round(r.HL_capacity_at_32c_kw, 2),
            HL_HG_ratio=round(r.stability_ratio_HL_HG, 2), area_req_m2=round(r.area_required_m2, 2),
            stable=bool(r.thermally_stable), verdict=r.verdict,
        )

    # 3. 6-EDO Anoxic Acetobacter blackout curve
    outage_raw = simulate_zni_power_outage_suite(working_volume_m3=v_acet_work)
    outage = {
        str(k): dict(
            scenario=str(k), duration_h=round(float(v.duration_h), 2), completed=bool(v.completed),
            survival_pct=round(float(v.survival_pct_post_outage), 2), min_O_mgL=round(float(v.min_O_mgL), 4),
            peak_cool_kw=round(float(v.peak_cooling_kw), 2), avg_cool_kw=round(float(v.avg_cooling_kw), 2),
        )
        for k, v in outage_raw.items()
    }

    # 4. 4-EDO Physical refutation of I2f (L. thermotolerans at 17 C in 30 C climate)
    i2f = solve_i2f_17c_thermal_audit()
    i2f_out = {k: (float(v) if isinstance(v, (int, float, np.floating)) else v)
               for k, v in i2f.items() if not isinstance(v, np.ndarray)}

    # 5. DES-INOSIM (N=30 CRN, peak May, 7-day warm-up) — strictly v16 authentic portfolio (NO W1/V1/V2-V3!)
    boiler_on = sizes.get("Caldera de biomasa", "no") != "no"
    brom_off = sizes.get("Enzima bromelaína", "no") == "no"
    configs = [
        DispatchConfig(
            scenario_name="Unmitigated (No Peak-Shaving)",
            cip_skids=1, enable_load_shedding=False, stagger_s3_delay_h=0.0, defer_ptar_offpeak=False,
            extraordinary_holiday_shift=False, bypass_bromelain=brom_off, wine_bulk_bib=False,
            p404_resized_8m3=True, boiler_enabled=boiler_on, enable_v64_specialties=False,
            defer_specialties_offpeak=False,
        ),
        DispatchConfig(
            scenario_name="VBA Off-Peak + Holiday Shift",
            cip_skids=1, enable_load_shedding=True, stagger_s3_delay_h=5.2, defer_ptar_offpeak=True,
            extraordinary_holiday_shift=True, bypass_bromelain=brom_off, wine_bulk_bib=False,
            p404_resized_8m3=True, boiler_enabled=boiler_on, enable_v64_specialties=False,
            defer_specialties_offpeak=True, zni_power_cap_kw=95.0,
        ),
        DispatchConfig(
            scenario_name="VBA Off-Peak + 16 h Fluvial Transit Stress",
            cip_skids=1, enable_load_shedding=True, stagger_s3_delay_h=5.2, defer_ptar_offpeak=True,
            extraordinary_holiday_shift=True, bypass_bromelain=brom_off, wine_bulk_bib=False,
            p404_resized_8m3=True, boiler_enabled=boiler_on, enable_v64_specialties=False,
            defer_specialties_offpeak=True, zni_power_cap_kw=95.0,
            fluvial_transit_h_mean=16.0, fluvial_transit_h_std=4.0,
        ),
    ]
    mc_res = run_des_monte_carlo_suite(configs, n_replications=n_reps, base_seed=2026, warmup_days=7)
    des_rows = []
    for r in mc_res:
        ks = r.kpi_stats
        des_rows.append(dict(
            scenario=r.scenario_name,
            fruit_proc_t=round(ks["fruit_processed_t"].mean, 2),
            spoilage_t=round(ks["fruit_spoiled_t"].mean, 2),
            spoilage_ci95=round(ks["fruit_spoiled_t"].ci95_high - ks["fruit_spoiled_t"].mean, 2),
            peak_kw_mean=round(ks["peak_power_kw"].mean, 2),
            peak_kw_p95=round(ks["peak_power_kw"].p95, 2),
            hours_above_95=round(ks["hours_above_cap"].mean, 2),
            peak_cool_p95=round(ks["peak_cooling_kw"].p95, 2),
            cip_wait_h=round(ks["cip_total_wait_h"].mean, 2),
            blocked_h=round(ks["p305_blocked_h"].mean, 2),
            zero_runs=round(ks["zni_zero_runs"].mean, 4),
        ))

    # 6. Closed-Loop Stage-2 Feedback to TEA v16
    scale_fruit = max(0.35, min(2.0, pr["fruta_t"] / 6146.0))
    # Mandatory ZNI UPS/ATS (<30 s) + backup genset + tropical chiller margin for P-404 at v_acet_nom
    d_pec_genset_mm = 32.0 * (v_acet_nom / 15.0) ** 0.60
    d_pec_chiller_mm = 45.0 * (v_acet_nom / 15.0) ** 0.65
    d_pec_e2_mm = d_pec_genset_mm + d_pec_chiller_mm
    d_fci_e2_mm = d_pec_e2_mm * mv16.LANG

    case_e2 = dict(tea_e1["case"])
    case_e2["equipment"] = list(tea_e1["case"]["equipment"]) + [
        mv16.make_cop_eq("Stage-2 ZNI genset/UPS-ATS (<30 s) upgrade", d_pec_genset_mm * 1e6),
        mv16.make_cop_eq("Stage-2 Tropical 7.5 C chiller margin upgrade", d_pec_chiller_mm * 1e6),
    ]
    spoil_frac_nom = (des_rows[1]["spoilage_t"] * 4.64 / 6146.0) * min(1.0, scale_fruit)
    spoil_frac_fluv = (des_rows[2]["spoilage_t"] * 4.64 / 6146.0) * min(1.0, scale_fruit)
    holiday_mm = 18.0 * max(0.5, scale_fruit)
    case_e2["raw"] = list(tea_e1["case"]["raw"]) + [
        dict(name="Extraordinary holiday shifts (peak months, Art. 179 CST)", qty_year=1.0, price=holiday_mm * 1e6)
    ]

    ev_e2 = tb.evaluate(case_e2, mv16.C, overrides=dict(f_prod=1.0 - spoil_frac_nom))
    ev_fluv = tb.evaluate(case_e2, mv16.C, overrides=dict(f_prod=1.0 - spoil_frac_fluv))

    return dict(
        elapsed_s=round(time.time() - t0, 2),
        acetifier_nom_m3=v_acet_nom,
        p206_4ode={k: _ser_th(v) for k, v in p206.items()},
        p404_7ode={k: _ser_th(v) for k, v in p404.items()},
        anoxic_6ode=outage,
        i2f_refutation=i2f_out,
        des_peak_may=des_rows,
        stage2_upgrades=dict(
            d_pec_genset_MM=round(d_pec_genset_mm, 2),
            d_pec_chiller_MM=round(d_pec_chiller_mm, 2),
            d_pec_total_MM=round(d_pec_e2_mm, 2),
            d_fci_total_MM=round(d_fci_e2_mm, 2),
            holiday_opex_MM=round(holiday_mm, 2),
            spoil_frac_nom_pct=round(spoil_frac_nom * 100.0, 3),
            spoil_frac_fluv_pct=round(spoil_frac_fluv * 100.0, 3),
        ),
        certified_e2_tea=dict(
            FCI_E1_MM=round(tea_e1["FCI_MM"], 2),
            FCI_E2_MM=round(ev_e2["FCI"] / 1e6, 2),
            NPV_E1_MM=round(tea_e1["NPV_MM"], 2),
            NPV_E2_MM=round(ev_e2["NPV"] / 1e6, 2),
            MIRR_E2_pct=round(ev_e2["MIRR"] * 100.0, 2),
            NPV_E2_fluvial16h_MM=round(ev_fluv["NPV"] / 1e6, 2),
            MIRR_E2_fluvial16h_pct=round(ev_fluv["MIRR"] * 100.0, 2),
        ),
    )


if __name__ == "__main__":
    s2 = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, K=1, time_limit=30.0, gap=0.01))
    st2 = run_stage2_certification_v16(s2, n_reps=10)
    print("Stage-2 v16 smoke:", st2["certified_e2_tea"], "P-404 normal HL/HG:", st2["p404_7ode"]["chiller_normal"]["HL_HG_ratio"])
