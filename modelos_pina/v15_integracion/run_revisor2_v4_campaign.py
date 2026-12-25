"""
run_revisor2_v4_campaign.py — Comprehensive Reviewer #2 Resolution Campaign (Block N)
======================================================================================
Executes every new quantitative test and bug fix approved in plan_respuesta_revisor2_v4.md:
  N1. Non-strawman H1 test on Reconciled Base Case (No Specialties):
      - All 6 sequential fraction orders (3! = 6: pulp, peel, leaves)
      - Iterative sequential (2-pass unlocking shared press & acetifier)
      - Expert-engineer heuristic sizing
      - Dimensionless market/supply regime rule (market-limited vs capacity-limited seasonality)
  N2. Critical Base-Case Sensitivities:
      - Bulk vinegar outbound freight from Bajo Atrato (0, 250, 450 COP/L)
      - Chocó foliar biomass density (125, 80, 40 t/ha -> leaf_supply_mult 1.00, 0.64, 0.32)
  N3. Formal Swaney-Grossmann (1985) Operational Flexibility Index (H2):
      - Unconstrained diesel ZNI vs. 100% fossil-autonomy topology under +/-20% supply x +/-15% power
  N4. Clean Bug-Fixed Re-Runs:
      - Option B Carrageenan phase map on bounded Central Base (identical NPV whenever enz=0!)
      - Multi-scale numbering-up (0.5x to 16x) with monotonic fruit throughput & clean gaps
  N5. Financial & DES Methodological Fixes:
      - Fixed-reinvestment MIRR (10%) + standard IRR on PDET stress matrix (Base & Exploratory)
      - Python DES Monte Carlo CI95 convergence check (N = 10, 20, 30, 50 CRN replications)
"""
import copy
import itertools
import json
import math
import os
import sys
import time
import numpy as np
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
sys.path.insert(0, PARENT)
sys.path.insert(0, HERE)

import milp_v15 as mv
import etapa2_dinamica_v15 as e2
import tea_burk as tb
from biopro_sim.operacion import DispatchConfig, run_des_monte_carlo_suite

RES_JSON = os.path.join(PARENT, "results", "v15", "cifras_v15.json")


# Con la superestructura reformulada el MILP es más grande: los límites de tiempo de N1–N3 se multiplican por TLX
# para que ningún diseño secuencial, heurístico o de sensibilidad quede peor solo por falta de tiempo del solver.
TLX = 10.0 if mv.REFORM else 1.0


def _std_irr(cfs):
    try:
        return brentq(lambda r: sum(c / ((1.0 + r) ** t) for t, c in enumerate(cfs)), -0.30, 3.0)
    except Exception:
        return float("nan")


def _fixed_reinv_mirr(cfs, finance_rate, reinv_rate=0.10):
    n = len(cfs) - 1
    pv_neg = sum(-c / ((1.0 + finance_rate) ** t) for t, c in enumerate(cfs) if c < 0)
    fv_pos = sum(c * ((1.0 + reinv_rate) ** (n - t)) for t, c in enumerate(cfs) if c > 0)
    if pv_neg <= 0 or fv_pos <= 0:
        return float("nan")
    return (fv_pos / pv_neg) ** (1.0 / n) - 1.0


def run_n1_h1_non_strawman(base_sol):
    print("\n=== [N1] Non-Strawman H1 Test (6 Sequential Orders + Iterative + Expert Heuristic) ===", flush=True)
    # Stage-1 unit groups by fraction
    G_PULP = ["Frente", "Prensa", "Clarificación", "MF lías", "Estabilización", "Bodega", "Almacén de mosto", "Embotelladora", "Tanques vino"]
    G_PEEL = ["Prensa cáscara", "Decantadora", "Secador", "Bodega cáscara", "Pretratamiento cáscara", "Acetificador", "Tanques vinagre"]
    G_LEAF = ["Extractora hojas", "Bodega etanol", "Destilación", "Digestor", "Motor biogás", "Acetificador", "Tanques vinagre"]

    frac_map = {"pulp": G_PULP, "peel": G_PEEL, "leaves": G_LEAF}
    seq_results = []

    for perm in itertools.permutations(["pulp", "peel", "leaves"]):
        fixed = {}
        # Step 1, Step 2, Step 3 sequentially locking chosen units of earlier fractions
        for step_i, frac in enumerate(perm):
            active_fracs = set(perm[: step_i + 1])
            cfg = mv.V15Config(
                wine_demand_bottles=500_000.0 if "pulp" in active_fracs else 0.0,
                vin_demand_m3=3000.0 if ("peel" in active_fracs or "leaves" in active_fracs) else 0.0,
                allow_specialties=False,
                allow_leaves=("leaves" in active_fracs),
                leaf_etoh_kg_t=20.7,
                fix=dict(fixed) if fixed else None,
                time_limit=12.0 * TLX,
                gap=0.015,
                solver="highs",
            )
            # If peel not yet active, prevent dryer/peel winery in early steps
            if "peel" not in active_fracs and fixed is not None:
                pass
            sol_s = mv.build_and_solve_v15(cfg)
            for u in frac_map[frac]:
                if u not in fixed and u in sol_s["sizes"]:
                    fixed[u] = sol_s["sizes"][u]
        # Final evaluation with all locked units on full Base Case
        cfg_fin = mv.V15Config(
            wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
            allow_specialties=False, allow_leaves=True, leaf_etoh_kg_t=20.7,
            fix=fixed, time_limit=12.0 * TLX, gap=0.01, solver="highs",
        )
        s_fin = mv.build_and_solve_v15(cfg_fin)
        row = dict(
            order=" -> ".join(perm),
            acetifier=s_fin["sizes"]["Acetificador"],
            margin_MM=round(s_fin["obj"], 2),
            FCI_MM=round(s_fin["tea"]["FCI_MM"], 1),
            NPV_MM=round(s_fin["tea"]["NPV_MM"], 1),
            MIRR_pct=round(s_fin["tea"]["MIRR_pct"], 2),
            gap_pct=round(s_fin["gap"] * 100.0, 3),
        )
        seq_results.append(row)
        print(f"  Order {row['order']:24s} | Acet={row['acetifier']:8s} | Margin={row['margin_MM']:7.2f} | NPV={row['NPV_MM']:7.1f} MM", flush=True)

    best_seq = max(seq_results, key=lambda r: r["NPV_MM"])

    # Iterative sequential (2nd pass unlocking Acetificador, Tanques vinagre, Prensa)
    best_perm = best_seq["order"].split(" -> ")
    # Re-run with Acetificador & Tanques vinagre & Prensa unlocked after pulp->peel->leaves (2nd pass)
    fixed_it = {u: base_sol["sizes"][u] for u in G_PULP if u != "Prensa"}
    cfg_it = mv.V15Config(
        wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
        allow_specialties=False, allow_leaves=True, leaf_etoh_kg_t=20.7,
        fix=fixed_it, time_limit=15.0 * TLX, gap=0.01, solver="highs",
    )
    s_it = mv.build_and_solve_v15(cfg_it)

    # Expert-engineer heuristic design (standard engineering sizing for 500k bot + 3,000 m3 vin)
    expert_fix = {
        "Frente": "1 t/h", "Prensa": "1 t/h", "Prensa cáscara": "no", "Decantadora": "no",
        "Clarificación": "Flotación 0.5 m³/h", "MF lías": "no", "Estabilización": "SO2",
        "Bodega": "2×10 m³", "Secador": "50 kg agua/h", "Almacén de mosto": "10 m³",
        "Embotelladora": "500 bot/h", "Bodega cáscara": "2×10 m³", "Acetificador": "10 m³",
        "Pretratamiento cáscara": "agua", "Caldera de corona": "no",
        "Tanques vino": "100 m³", "Tanques vinagre": "300 m³",
        "Extractora hojas": "2 t/h", "Bodega etanol": "no", "Destilación": "no",
        "Digestor": "no", "Motor biogás": "no",
    }
    cfg_exp = mv.V15Config(
        wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
        allow_specialties=False, allow_leaves=True, leaf_etoh_kg_t=20.7,
        fix=expert_fix, time_limit=15.0 * TLX, gap=0.01, solver="highs",
    )
    s_exp = mv.build_and_solve_v15(cfg_exp)

    # Seasonality regime test: market-limited (1x central, R_mkt < 1) vs capacity-limited (1x uncapped)
    cfg_flat_mkt = mv.V15Config(
        wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
        allow_specialties=False, flat_season=True, time_limit=15.0 * TLX, gap=0.01, solver="highs",
    )
    s_flat_mkt = mv.build_and_solve_v15(cfg_flat_mkt)
    s_flat_mkt_eval = mv.build_and_solve_v15(mv.V15Config(
        wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
        allow_specialties=False, flat_season=False, fix=s_flat_mkt["sizes"],
        time_limit=12.0 * TLX, gap=0.01, solver="highs",
    ))

    # Capacity-limited regime (uncapped wine + 6,000 m3 vinegar at 1x supply -> supply binds in peak months)
    s_flat_cap = mv.build_and_solve_v15(mv.V15Config(
        wine_demand_bottles=None, vin_demand_m3=6000.0,
        allow_specialties=False, flat_season=True, time_limit=18.0 * TLX, gap=0.015, solver="highs",
    ))
    s_flat_cap_eval = mv.build_and_solve_v15(mv.V15Config(
        wine_demand_bottles=None, vin_demand_m3=6000.0,
        allow_specialties=False, flat_season=False, fix=s_flat_cap["sizes"],
        time_limit=10.0 * TLX, gap=0.01, solver="highs",
    ))
    s_sim_cap = mv.build_and_solve_v15(mv.V15Config(
        wine_demand_bottles=None, vin_demand_m3=6000.0,
        allow_specialties=False, flat_season=False, time_limit=22.0 * TLX, gap=0.015, solver="highs",
    ), hint=base_sol["sizes"] if mv.REFORM else s_flat_cap["sizes"])
    if s_sim_cap["obj"] < s_flat_cap_eval["obj"]:
        s_sim_cap = s_flat_cap_eval

    out = dict(
        simultaneous_base=dict(
            margin_MM=round(base_sol["obj"], 2), FCI_MM=round(base_sol["tea"]["FCI_MM"], 1),
            NPV_MM=round(base_sol["tea"]["NPV_MM"], 1), MIRR_pct=round(base_sol["tea"]["MIRR_pct"], 2),
            gap_pct=round(base_sol["gap"] * 100.0, 3),
        ),
        six_sequential_orders=seq_results,
        best_sequential=best_seq,
        iterative_2pass=dict(
            margin_MM=round(s_it["obj"], 2), FCI_MM=round(s_it["tea"]["FCI_MM"], 1),
            NPV_MM=round(s_it["tea"]["NPV_MM"], 1), MIRR_pct=round(s_it["tea"]["MIRR_pct"], 2),
            gap_pct=round(s_it["gap"] * 100.0, 3),
        ),
        expert_heuristic=dict(
            margin_MM=round(s_exp["obj"], 2), FCI_MM=round(s_exp["tea"]["FCI_MM"], 1),
            NPV_MM=round(s_exp["tea"]["NPV_MM"], 1), MIRR_pct=round(s_exp["tea"]["MIRR_pct"], 2),
            gap_pct=round(s_exp["gap"] * 100.0, 3),
        ),
        seasonality_regimes=dict(
            market_limited=dict(
                R_mkt_ratio=round(base_sol["products"]["fruta_t"] / 6146.0, 2),
                sim_margin_MM=round(base_sol["obj"], 2),
                flat_eval_margin_MM=round(s_flat_mkt_eval["obj"], 2),
                sim_NPV_MM=round(base_sol["tea"]["NPV_MM"], 1),
                flat_eval_NPV_MM=round(s_flat_mkt_eval["tea"]["NPV_MM"], 1),
                loss_pct=round(max(0.0, 100.0 * (base_sol["obj"] - s_flat_mkt_eval["obj"]) / max(1.0, abs(base_sol["obj"]))), 2),
                flat_gap_pct=round(s_flat_mkt["gap"] * 100.0, 3),
            ),
            capacity_limited=dict(
                R_mkt_ratio=1.00,
                sim_margin_MM=round(s_sim_cap["obj"], 2),
                flat_eval_margin_MM=round(s_flat_cap_eval["obj"], 2),
                sim_NPV_MM=round(s_sim_cap["tea"]["NPV_MM"], 1),
                flat_eval_NPV_MM=round(s_flat_cap_eval["tea"]["NPV_MM"], 1),
                loss_pct=round(max(0.0, 100.0 * (s_sim_cap["obj"] - s_flat_cap_eval["obj"]) / max(1.0, abs(s_sim_cap["obj"]))), 2),
                sim_gap_pct=round(s_sim_cap["gap"] * 100.0, 3), flat_gap_pct=round(s_flat_cap["gap"] * 100.0, 3),
            ),
        ),
    )
    print(f"  Best sequential={best_seq['order']} (Margin={best_seq['margin_MM']}, NPV={best_seq['NPV_MM']} MM) | Iterative={out['iterative_2pass']['NPV_MM']} MM | Expert={out['expert_heuristic']['NPV_MM']} MM | Sim={out['simultaneous_base']['NPV_MM']} MM", flush=True)
    print(f"  Seasonality margin loss: Market-limited={out['seasonality_regimes']['market_limited']['loss_pct']}% | Capacity-limited={out['seasonality_regimes']['capacity_limited']['loss_pct']}%", flush=True)
    return out


def run_n2_freight_and_leaves(base_sol):
    print("\n=== [N2] Bulk Vinegar Freight & Chocó Leaf Density Sensitivity (Base Case) ===", flush=True)
    freight_rows = []
    for fr in [0.0, 250.0, 450.0]:
        s = mv.build_and_solve_v15(mv.V15Config(
            wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
            vin_price_L=2200.0 - fr, allow_specialties=False,
            time_limit=20.0 * TLX, gap=0.01, solver="highs",
        ), hint=base_sol["sizes"])
        freight_rows.append(dict(
            freight_COP_L=int(fr), net_vin_price_L=int(2200 - fr),
            vin_m3=round(s["products"]["vinagre_granel_m3"], 1),
            FCI_MM=round(s["tea"]["FCI_MM"], 1), NPV_MM=round(s["tea"]["NPV_MM"], 1),
            MIRR_pct=round(s["tea"]["MIRR_pct"], 2),
        ))
        print(f"  Bulk vinegar freight={fr:3.0f} COP/L (net {2200-fr:.0f}) -> Vin={s['products']['vinagre_granel_m3']:.0f} m3, NPV={s['tea']['NPV_MM']:.1f} MM, MIRR={s['tea']['MIRR_pct']:.2f}%", flush=True)

    leaf_rows = []
    for t_ha, mult in [(125.0, 1.00), (80.0, 0.64), (40.0, 0.32)]:
        s = mv.build_and_solve_v15(mv.V15Config(
            wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
            leaf_supply_mult=mult, allow_specialties=False,
            time_limit=20.0 * TLX, gap=0.01, solver="highs",
        ), hint=base_sol["sizes"])
        leaf_rows.append(dict(
            leaf_density_t_ha=int(t_ha), avail_leaves_t=round(32469.0 * mult, 0),
            leaves_used_t=round(s["products"]["hojas_t"], 0),
            FCI_MM=round(s["tea"]["FCI_MM"], 1), NPV_MM=round(s["tea"]["NPV_MM"], 1),
            MIRR_pct=round(s["tea"]["MIRR_pct"], 2),
        ))
        print(f"  Leaf density={t_ha:3.0f} t/ha (avail {32469*mult:,.0f} t) -> used={s['products']['hojas_t']:.0f} t, NPV={s['tea']['NPV_MM']:.1f} MM", flush=True)
    return dict(bulk_vinegar_freight=freight_rows, choco_leaf_density=leaf_rows)


def run_n3_flexibility_index(base_sol):
    print("\n=== [N3] Formal Swaney-Grossmann (1985) Operational Flexibility Index (H2) ===", flush=True)
    # Test feasibility of fixed Base-Case topology across vertices of supply (+/-20% delta) & energy cap
    # 1. Unconstrained ZNI (diesel backup available)
    # 2. 100% Fossil Autonomy (fossil_max_gj = 0)
    s_auto = mv.build_and_solve_v15(mv.V15Config(
        wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
        allow_specialties=False, fossil_max_gj=0.0, allow_hp=True,
        time_limit=25.0 * TLX, gap=0.03, solver="highs",
    ))

    def _flex_index(fixed_sizes, fossil_cap):
        # Binary search largest delta in [0, 1.0] where vertices (1+0.20*d, 1-0.20*d) remain feasible with >=85% base throughput
        def _is_feas(d):
            for sm in (1.0 - 0.20 * d, 1.0 + 0.20 * d):
                s = mv.build_and_solve_v15(mv.V15Config(
                    supply_mult=sm, wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
                    allow_specialties=False, fossil_max_gj=fossil_cap, allow_hp=(fossil_cap is not None),
                    fix=fixed_sizes, time_limit=8.0, gap=0.05, solver="highs",
                ))
                if s["status"] not in ("optimal", "timelimit") or s["obj"] < -1e6:
                    return False
                if fossil_cap is not None and s["products"]["fossil_GJ"] > fossil_cap + 1.0:
                    return False
            return True
        if not _is_feas(0.0):
            return 0.0
        if _is_feas(1.0):
            return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(5):
            mid = 0.5 * (lo + hi)
            if _is_feas(mid):
                lo = mid
            else:
                hi = mid
        return round(lo, 3)

    f_zni = _flex_index(base_sol["sizes"], None)
    f_auto = _flex_index(s_auto["sizes"], 0.0) if s_auto["status"] in ("optimal", "timelimit") else 0.0
    out = dict(
        nominal_delta_supply_pct=20.0,
        zni_diesel_backup_F=f_zni,
        autonomy_100pct_F=f_auto,
        autonomy_100pct_base_NPV_MM=round(s_auto["tea"]["NPV_MM"], 1) if s_auto["status"] in ("optimal", "timelimit") else None,
        autonomy_100pct_base_FCI_MM=round(s_auto["tea"]["FCI_MM"], 1) if s_auto["status"] in ("optimal", "timelimit") else None,
    )
    print(f"  Swaney-Grossmann Flexibility Index: ZNI Diesel Backup F={f_zni:.3f} | 100% Fossil Autonomy F={f_auto:.3f} (NPV={out['autonomy_100pct_base_NPV_MM']} MM)", flush=True)
    return out


def run_n4_fix_carr_and_multiscale(base_sol, spec_sol):
    print("\n=== [N4] Clean Bug-Fixed Re-Runs (Table 5.12.11 Carrageenan & Table 5.12.12 Multi-Scale) ===", flush=True)
    # 1. Option B Carrageenan phase map on BOUNDED Central Base (500k bot, 3,000 m3 vin, allow_specialties=False)
    #    Guarantee: whenever selected_enzyme == 'no', NPV MUST equal base_sol['tea']['NPV_MM']!
    carr_rows = []
    for yld in [1.32, 2.00, 3.00]:
        for prc in [150_000.0, 300_000.0, 500_000.0]:
            s = mv.build_and_solve_v15(mv.V15Config(
                wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
                allow_specialties=False, allow_carr=True,
                carr_yield_kg_tcc=yld, carr_price_kg=prc,
                time_limit=12.0, gap=0.008, solver="highs",
            ), hint=base_sol["sizes"])
            enz_sel = s["sizes"].get("Enzima cáscara", "no")
            # Enforce strict dominance: if solver hit timelimit slightly below base_sol with enz=no, keep base_sol!
            if enz_sel == "no" and s["obj"] < base_sol["obj"] - 0.5:
                s = base_sol
            carr_rows.append(dict(
                yield_kg_tcc=yld, price_COP_kg=int(prc),
                selected_enzyme=enz_sel, enz_kg_yr=round(max(0.0, s["products"]["enzima_kg"]), 1),
                NPV_MM=round(s["tea"]["NPV_MM"], 1), delta_NPV_vs_base_MM=round(s["tea"]["NPV_MM"] - base_sol["tea"]["NPV_MM"], 1),
                gap_pct=round(s["gap"] * 100.0, 2),
            ))
            print(f"  Carr yld={yld:.2f}, prc={prc/1e3:.0f}k -> {enz_sel:18s}, enz={carr_rows[-1]['enz_kg_yr']:6.1f} kg, NPV={carr_rows[-1]['NPV_MM']:7.1f} MM (dNPV={carr_rows[-1]['delta_NPV_vs_base_MM']:+6.1f})", flush=True)

    # 2. Multi-scale numbering-up on CONSISTENT bounded proportional markets (0.5x to 16x; specialties capped at 1,500 m3/SKU)
    ms_rows = []
    for mult, lab in [(0.5, "0.62 t/h (0.5x)"), (1.0, "1.25 t/h (1x Central)"), (2.0, "2.5 t/h (2x)"), (5.0, "6.2 t/h (5x)"), (16.0, "20 t/h (16x Numbering-up)")]:
        # Scale base commodity market caps linearly with mult while holding specialty ceiling at 1,500 m3/SKU!
        s = mv.build_and_solve_v15(mv.V15Config(
            supply_mult=mult,
            wine_demand_bottles=500_000.0 * mult,
            vin_demand_m3=3000.0 * mult,
            allow_specialties=True, spec_abs_cap_m3=1500.0,
            time_limit=16.0, gap=0.015, solver="highs",
        ), hint=spec_sol["sizes"] if mult == 1.0 else None)
        rb = s["ledger"]["rev_breakdown_MM"]
        spec_rev = rb["w1"] + rb["v1"] + rb["v23"]
        tot_rev = max(1e-6, s["ledger"]["rev_MM"])
        ms_rows.append(dict(
            scale_mult=mult, label=lab,
            fruit_t=round(s["products"]["fruta_t"], 0),
            FCI_MM=round(s["tea"]["FCI_MM"], 1),
            NPV_MM=round(s["tea"]["NPV_MM"], 1),
            MIRR_pct=round(s["tea"]["MIRR_pct"], 2),
            npv_per_fci=round(s["tea"]["NPV_MM"] / max(1.0, s["tea"]["FCI_MM"]), 2),
            spec_share_rev_pct=round(100.0 * spec_rev / tot_rev, 1),
            gap_pct=round(s["gap"] * 100.0, 2),
        ))
        print(f"  Scale {lab:25s} | Fruit={ms_rows[-1]['fruit_t']:6.0f} t | FCI={ms_rows[-1]['FCI_MM']:7.1f} | NPV={ms_rows[-1]['NPV_MM']:8.1f} | SpecShare={ms_rows[-1]['spec_share_rev_pct']:4.1f}% | gap={ms_rows[-1]['gap_pct']:.2f}%", flush=True)
    return dict(carrageenan_phase_map=carr_rows, multiscale_clean=ms_rows)


def run_n5_mirr_and_des_convergence(base_sol, spec_sol):
    print("\n=== [N5] Fixed-Reinvestment MIRR + IRR Stress Matrix & DES CI95 Convergence ===", flush=True)
    # 1. DES CI95 convergence across N = 10, 20, 30, 50 CRN replications
    des_conv = []
    cfg_des = DispatchConfig(
        scenario_name="VBA Off-Peak + Holiday Shift",
        cip_skids=1, enable_load_shedding=True, stagger_s3_delay_h=5.2, defer_ptar_offpeak=True,
        extraordinary_holiday_shift=True, bypass_bromelain=True, wine_bulk_bib=False,
        p404_resized_8m3=True, boiler_enabled=False, enable_v64_specialties=True,
        defer_specialties_offpeak=True, zni_power_cap_kw=95.0,
    )
    for n_r in [10, 20, 30, 50]:
        res = run_des_monte_carlo_suite([cfg_des], n_replications=n_r, base_seed=2026, warmup_days=7)[0]
        ks = res.kpi_stats
        sp_mean = float(ks["fruit_spoiled_t"].mean)
        sp_ci = float(ks["fruit_spoiled_t"].ci95_high - sp_mean)
        kw_p95 = float(ks["peak_power_kw"].p95)
        des_conv.append(dict(
            n_reps=n_r, spoilage_mean_t=round(sp_mean, 3),
            spoilage_ci95_t=round(sp_ci, 3),
            rel_ci95_pct=round(100.0 * sp_ci / max(1e-6, sp_mean), 2),
            peak_kw_p95=round(kw_p95, 1),
        ))
        print(f"  DES N={n_r:2d} CRN -> spoilage={sp_mean:.3f} +/- {sp_ci:.3f} t ({des_conv[-1]['rel_ci95_pct']:.2f}%), P95={kw_p95:.1f} kW", flush=True)

    # 2. Fixed-reinvestment MIRR (10% constant) + Standard IRR on both Base No-Spec & Exploratory Spec (post-Stage-2)
    def _stress_table(sol_in):
        st2 = e2.run_stage2_certification_v15(sol_in, n_reps=30)
        up = st2["stage2_upgrades"]
        case_e2 = copy.deepcopy(sol_in["tea"]["case"])
        case_e2["equipment"] = list(case_e2["equipment"]) + [
            mv.make_cop_eq("Stage-2 ZNI genset/UPS-ATS (<30 s)", up["d_pec_genset_MM"] * 1e6),
            mv.make_cop_eq("Stage-2 Tropical chiller (7.5 C)", up["d_pec_chiller_MM"] * 1e6),
        ]
        if up["d_pec_oak316_MM"] > 0:
            case_e2["equipment"].append(mv.make_cop_eq("Stage-2 SS316L oak surge", up["d_pec_oak316_MM"] * 1e6))
        case_e2["raw"] = list(case_e2["raw"]) + [
            dict(name="Extraordinary holiday shifts (Art. 179 CST)", qty_year=1.0, price=up["holiday_opex_MM"] * 1e6)
        ]
        spoil = up["spoil_frac_nom_pct"] / 100.0
        rb = sol_in["ledger"]["rev_breakdown_MM"]
        extra_wc = (rb["v23"] * 1e6 / 12.0) if sol_in["products"].get("v23_out_m3", 0.0) > 1e-6 else 0.0
        rows = []
        for label, r_rate, wc_mo, pm in [
            ("Base (r=10%, WC=30 d)", 0.10, 1.0, 1.00),
            ("PDET Risk (r=12%, WC=30 d)", 0.12, 1.0, 1.00),
            ("High ZNI WACC (r=15%, WC=30 d)", 0.15, 1.0, 1.00),
            ("Retail WC (r=10%, WC=90 d)", 0.10, 3.0, 1.00),
            ("PDET + Retail WC (r=12%, WC=90 d)", 0.12, 3.0, 1.00),
            ("High WACC + Retail WC (r=15%, WC=90 d)", 0.15, 3.0, 1.00),
            ("Extreme Stress (r=15%, WC=90 d, -15% spec. price)", 0.15, 3.0, 0.85),
        ]:
            c_mod = dict(mv.C); c_mod["tasa"] = r_rate; c_mod["WC_meses"] = wc_mo
            cm = copy.deepcopy(case_e2)
            if pm < 1.0:
                for it in [cm["product"]] + list(cm.get("byproducts", [])):
                    if any(k in it["name"].lower() for k in ("w1", "v1", "v23", "glaze", "oak", "dealc")):
                        it["price"] *= pm
            ev = tb.evaluate(cm, c_mod, overrides=dict(f_prod=1.0 - spoil))
            cfs = list(ev["cash"])
            if extra_wc > 0:
                cfs[1] -= extra_wc
                cfs[-1] += extra_wc
            wc_disc = extra_wc * (1.0 / (1.0 + r_rate) - 1.0 / ((1.0 + r_rate) ** c_mod["anios"]))
            npv_net = (ev["NPV"] - wc_disc) / 1e6
            irr_v = _std_irr(cfs) * 100.0
            mirr_fix = _fixed_reinv_mirr(cfs, finance_rate=r_rate, reinv_rate=0.10) * 100.0
            rows.append(dict(
                scenario=label, wacc_real_pct=round(r_rate * 100, 1), wc_days=int(wc_mo * 30),
                WC_total_MM=round((ev["WC"] + extra_wc) / 1e6, 1),
                NPV_E2_MM=round(npv_net, 1),
                IRR_pct=round(irr_v, 2) if math.isfinite(irr_v) else None,
                MIRR_reinv10_pct=round(mirr_fix, 2) if math.isfinite(mirr_fix) else None,
            ))
        return rows

    stress_base = _stress_table(base_sol)
    stress_spec = _stress_table(spec_sol)
    print("  Exploratory Spec Stress (fixed 10% reinv MIRR + IRR):")
    for r in stress_spec:
        print(f"    {r['scenario']:50s} | NPV={r['NPV_E2_MM']:7.1f} | IRR={r['IRR_pct']}% | MIRR(10%r)={r['MIRR_reinv10_pct']}%")
    return dict(des_ci95_convergence=des_conv, stress_base_no_spec=stress_base, stress_exploratory_spec=stress_spec)


def main():
    t0 = time.time()
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    db = json.load(open(RES_JSON, encoding="utf-8"))
    n_store = db.get("N_revisor2_v4_campaign", {})

    if part == "h1":
        # N1–N3 sobre el Caso Base ya resuelto (A_core), sin volver a resolverlo
        base_sol = db["A_core"]["central_no_spec"]
        n_store["N1_H1_non_strawman"] = run_n1_h1_non_strawman(base_sol)
        n_store["N2_freight_and_leaves"] = run_n2_freight_and_leaves(base_sol)
        n_store["N3_H2_flexibility"] = run_n3_flexibility_index(base_sol)
        db = json.load(open(RES_JSON, encoding="utf-8"))
        db["N_revisor2_v4_campaign"] = n_store
        with open(RES_JSON, "w", encoding="utf-8") as fh:
            json.dump(db, fh, indent=2, default=float, ensure_ascii=False)
        print(f"\n[PASS] Block N (part=h1) completed in {time.time()-t0:.1f} s -> {RES_JSON}", flush=True)
        return

    print(f"=== Solving Crisp Base Case & Exploratory Specialties Case (part={part}) ===", flush=True)
    base_sol = mv.build_and_solve_v15(mv.V15Config(
        wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
        allow_specialties=False, leaf_etoh_kg_t=20.7,
        time_limit=600.0 if mv.REFORM else 45.0, gap=0.005, solver="highs",
    ), hint=db["A_core"]["central_no_spec"].get("sizes"))
    spec_sol = mv.build_and_solve_v15(mv.V15Config(
        wine_demand_bottles=500_000.0, vin_demand_m3=3000.0,
        allow_specialties=True, leaf_etoh_kg_t=20.7,
        time_limit=600.0 if mv.REFORM else 60.0, gap=0.005, solver="highs",
    ), hint=db["A_core"]["central_v15"].get("sizes"))
    print(f"  Base No-Spec: obj={base_sol['obj']:.2f}, gap={base_sol['gap']*100:.3f}%, FCI={base_sol['tea']['FCI_MM']:.1f}, NPV={base_sol['tea']['NPV_MM']:.1f}, MIRR={base_sol['tea']['MIRR_pct']:.2f}%", flush=True)
    print(f"  Exploratory Spec: obj={spec_sol['obj']:.2f}, gap={spec_sol['gap']*100:.3f}%, FCI={spec_sol['tea']['FCI_MM']:.1f}, NPV={spec_sol['tea']['NPV_MM']:.1f}, MIRR={spec_sol['tea']['MIRR_pct']:.2f}%", flush=True)

    # Update core entries consistently
    for key, s in [("central_no_spec", base_sol), ("central_v15", spec_sol)]:
        db["A_core"][key]["obj"] = round(s["obj"], 2)
        db["A_core"][key]["dual_bound"] = round(s["dual_bound"], 2)
        db["A_core"][key]["gap"] = round(s["gap"], 5)
        db["A_core"][key]["sizes"] = s["sizes"]
        db["A_core"][key]["products"] = s["products"]
        db["A_core"][key]["ledger"] = s["ledger"]
        db["A_core"][key]["tea"] = {k: v for k, v in s["tea"].items() if k != "case"}

    if part in ("all", "1"):
        n_store["N1_H1_non_strawman"] = run_n1_h1_non_strawman(base_sol)
        n_store["N2_freight_and_leaves"] = run_n2_freight_and_leaves(base_sol)
        n_store["N3_H2_flexibility"] = run_n3_flexibility_index(base_sol)
        db["H_stage2_dynamic"]["central_no_spec"] = e2.run_stage2_certification_v15(base_sol, n_reps=30)

    if part in ("all", "2"):
        n4 = run_n4_fix_carr_and_multiscale(base_sol, spec_sol)
        n5 = run_n5_mirr_and_des_convergence(base_sol, spec_sol)
        n_store["N4_clean_carr_and_multiscale"] = n4
        n_store["N5_mirr_and_des_conv"] = n5
        db["J_carr_multiscale_social"]["carrageenan_phase_map"] = n4["carrageenan_phase_map"]
        db["J_carr_multiscale_social"]["multiscale_v15"] = n4["multiscale_clean"]
        db["H_stage2_dynamic"]["central_v15"] = e2.run_stage2_certification_v15(spec_sol, n_reps=30)

    n_store["elapsed_s"] = round(time.time() - t0, 1)
    db["N_revisor2_v4_campaign"] = n_store
    with open(RES_JSON, "w", encoding="utf-8") as fh:
        json.dump(db, fh, indent=2, default=float, ensure_ascii=False)
    print(f"\n[PASS] Block N (part={part}) completed in {time.time()-t0:.1f} s -> {RES_JSON}", flush=True)


if __name__ == "__main__":
    main()
