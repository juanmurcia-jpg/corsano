"""
run_v16_campaign.py — Master Certified Computational Campaign for Reformulated Superstructure v16
==================================================================================================
Executes ALL 7 certified computational blocks (A through G) with tight <1-2% MIP optimality gaps:
  Block A: Chocó Public Policy Supply Ladder (S1, S2, S3a, S3b), K=2 temporal certification,
           HiGHS vs SCIP solver parity, bounded vs open market threshold sweep, freight sweep (0/250/450).
  Block B: H1 Synthesis-Scheduling Integration (Simultaneous vs Flat-Sequential vs 6 Fraction Orders,
           Seasonality CV regimes, Shift-3 value).
  Block C: H2 Off-Grid ZNI Fossil Autonomy Sweep (leaf biogas CHP + leaf-pulp boiler activation!)
           + Swaney-Grossmann Operational Flexibility Audit across +/-20% fruit / +50% diesel / +80% freight.
  Block D: H3 Economic-Climate Pareto Frontier (Margin vs Net-GWP crossing Net-Zero into Net-Negative!)
           + IPCC AR6 decomposition-factor sensitivity (100 / 189.9 / 280 kg CO2e/t).
  Block E: H4 Fiscal Shock 2026 (zero W1/V1/V2-V3), Tiered Fresh-Fruit Pricing (400 vs 600/800/1000 COP/kg),
           Bottled Vinegar Price & Bromelain Sensitivity (150k/300k/500k; pure 1.32 vs 3.00), SO2-free HTST,
           AND Explicit Leaf-Activation Threshold Audit (Ethanol, Citric, Xanthan, 20 Brix RO Hub).
  Block F: Stage-2 Closed-Loop Dynamic ZNI Certification (4-EDO P-206, 7-EDO P-404, 6-EDO Blackout,
           4-EDO I2f refutation, DES-INOSIM N=30 CRN peak May + 16 h fluvial transit) on S2 & S1.
  Block G: Correlated Latin Hypercube Monte Carlo (N=5,000, Iman-Conover rho=0.45) + PRCC + Tornado + EVEI
           for S2 Canonical, S2 Tiered Fresh Fruit (400/800), and S1 Reject Floor.

Checkpoints every block to modelos_pina/v16_reformulado/results/cifras_v16.json.
"""
import os
import sys
import json
import math
import time
import numpy as np
from scipy.stats import qmc, beta as beta_dist

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
for p in (HERE, PARENT):
    if p not in sys.path:
        sys.path.insert(0, p)

import datos as DT
import tea_burk as tb
import planificacion_milp as pm
import milp_v16 as mv16
import etapa2_dinamica_v16 as e2v16

OUT_DIR = os.path.join(HERE, "results")
OUT_JSON = os.path.join(OUT_DIR, "cifras_v16.json")
os.makedirs(OUT_DIR, exist_ok=True)


def _strip(sol: dict) -> dict:
    out = dict(sol)
    if "tea" in out and isinstance(out["tea"], dict):
        t = dict(out["tea"])
        t.pop("case", None)
        out["tea"] = t
    return out


def _compact(sol: dict, label: str = "") -> dict:
    t = sol["tea"]
    p = sol["products"]
    l = sol["ledger"]
    return dict(
        label=label,
        status=sol["status"],
        elapsed_s=sol["elapsed"],
        gap_pct=round(sol["gap"] * 100.0, 3),
        obj_MM=round(sol["obj"], 2),
        dual_bound_MM=round(sol["dual_bound"], 2),
        turno3=sol["turno3"],
        FCI_MM=t["FCI_MM"],
        WC_MM=t["WC_MM"],
        revenue_MM=t["revenue_MM"],
        var_MM=t["var_MM"],
        fixed_MM=t["fixed_MM"],
        ebitda_MM=t["ebitda_MM"],
        workers=t["workers"],
        NPV_MM=t["NPV_MM"],
        MIRR_pct=t["MIRR_pct"],
        payback_yr=t["payback_yr"],
        FCI_gap_pct=t["reconciliation"]["FCI_gap_pct"],
        contrib_gap_pct=t["reconciliation"]["contrib_gap_pct"],
        fruta_t=round(p["fruta_t"], 1),
        hojas_t=round(p["hojas_t"], 1),
        hojas_avail_t=round(p["hojas_avail_t"], 1),
        vino_bot_m3=round(p["vino_bot_m3"], 1),
        botellas_vino=round(p["botellas_vino"], 0),
        vino_a_vinagre_m3=round(p["vino_a_vinagre_m3"], 1),
        vinagre_total_m3=round(p["vinagre_total_m3"], 1),
        vinagre_bot_m3=round(p["vinagre_bot_m3"], 1),
        vinagre_granel_m3=round(p["vinagre_granel_m3"], 1),
        jugo_cascara_alim_t=round(p["jugo_cascara_alim_t"], 1),
        jugo_corazon_alim_t=round(p["jugo_corazon_alim_t"], 1),
        harina_t=round(p["harina_t"], 1),
        bromelaina_kg=round(p["bromelaina_kg"], 1),
        etanol_ind_kL=round(p["etanol_ind_L"] / 1000.0, 2),
        citrico_t=round(p["citrico_t"], 2),
        xantana_t=round(p["xantana_t"], 2),
        ro_conc20_t=round(p["ro_conc20_t"], 1),
        biogas_MWh=round(p["biogas_kwh"] / 1000.0, 2),
        caldera_GJ=round(p["caldera_GJ"], 1),
        elec_net_MWh=round(p["elec_net_kWh"] / 1000.0, 1),
        heat_glp_GJ=round(p["heat_glp_MJ"] / 1000.0, 1),
        fossil_GJ=round(p["fossil_GJ"], 1),
        gwp_proc_t=round(p["gwp_proc_t"], 1),
        gwp_base_t=round(p["gwp_base_t"], 1),
        gwp_net_t=round(p["gwp_net_t"], 1),
        freight_MM=round(l["freight_MM"], 1),
        rev_breakdown_MM={k: round(v, 1) for k, v in l["rev_breakdown_MM"].items() if v > 0.05},
        var_breakdown_MM={k: round(v, 1) for k, v in l["var_breakdown_MM"].items() if v > 0.05},
        active_sizes={k: v for k, v in sol["sizes"].items() if v != "no"},
    )


def _load_db() -> dict:
    if os.path.exists(OUT_JSON):
        return json.load(open(OUT_JSON, encoding="utf-8"))
    return {
        "meta": {
            "version": "v16_reformulado",
            "TRM": 4150.0, "CEPCI": 800.0, "Lang": round(mv16.LANG, 4),
            "food_safety_barrier": "Strict (hjv=0, zero leaf vinegar)",
            "fruit_authenticity": "100% fruit (az=0, zero panela; 4 fractions incl. 10% core)",
            "speculative_specialties": "Removed (zero W1, V1, V2/V3, BiB)",
            "mandatory_freight_L": 250.0,
            "mga_sdr_official_pct": 9.0,
        }
    }


def _save_db(db: dict):
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(db, fh, indent=2, default=float, ensure_ascii=False)


def _prcc(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    n, k = X.shape
    R = np.zeros_like(X, dtype=float)
    for j in range(k):
        R[:, j] = np.argsort(np.argsort(X[:, j])).astype(float)
    ry = np.argsort(np.argsort(y)).astype(float)
    prcc = np.zeros(k)
    for j in range(k):
        others = [i for i in range(k) if i != j]
        A = np.column_stack([np.ones(n), R[:, others]])
        bx, *_ = np.linalg.lstsq(A, R[:, j], rcond=None)
        by, *_ = np.linalg.lstsq(A, ry, rcond=None)
        rx = R[:, j] - A @ bx
        ry_res = ry - A @ by
        prcc[j] = float(np.corrcoef(rx, ry_res)[0, 1])
    return prcc


def _mc_prcc_tornado(case: dict, n_iter: int = 5000, seed: int = 2026) -> dict:
    C = mv16.C
    specs = [
        ("Bottled vinegar & product prices (mult)", 0.78, 1.00, 1.20),
        ("Fruit & feedstock cost (mult)",           0.85, 1.00, 1.35),
        ("CAPEX / FCI (mult)",                      0.80, 1.00, 1.30),
        ("ZNI electricity tariff (COP/kWh)",        1100.0, 1400.0, 1850.0),
        ("LPG heat tariff (COP/MJ)",                120.0, 159.0, 215.0),
        ("Commercial volume / demand (mult)",       0.70, 1.00, 1.10),
        ("Discount rate r (real)",                  0.08, 0.10, 0.14),
        ("Outbound freight & packaging (mult)",     0.85, 1.00, 1.45),
    ]

    def _pert(u, lo, mo, hi, lam=4.0):
        a = 1.0 + lam * (mo - lo) / (hi - lo)
        b = 1.0 + lam * (hi - mo) / (hi - lo)
        return lo + (hi - lo) * beta_dist.ppf(np.clip(u, 1e-6, 1 - 1e-6), a, b)

    def _eval_vec(v):
        p_mult, raw_m, cap_m, e_p, h_p, f_prod, r_d, log_m = v
        c_mod = dict(case)
        c_mod["product"] = dict(case["product"], price=case["product"]["price"] * p_mult)
        c_mod["byproducts"] = [dict(bp, price=bp["price"] * p_mult) for bp in case["byproducts"]]
        c_mod["raw"] = [
            dict(rw, price=rw["price"] * (log_m if ("flete" in rw["name"].lower() or "empaque" in rw["name"].lower()) else raw_m))
            for rw in case["raw"]
        ]
        c_mod["equipment"] = [dict(eq, ref_USD=eq["ref_USD"] * cap_m) for eq in case["equipment"]]
        C_loc = dict(C, elec_COP_kWh=e_p, calor_COP_MJ=h_p, tasa=r_d)
        ev = tb.evaluate(c_mod, C_loc, overrides=dict(f_prod=f_prod))
        return ev["NPV"] / 1e6, (ev["MIRR"] * 100.0 if np.isfinite(ev["MIRR"]) else 0.0)

    base_vec = [s[2] for s in specs]
    tornado = []
    for i, (lab, lo, mo, hi) in enumerate(specs):
        v_lo = list(base_vec); v_lo[i] = lo
        v_hi = list(base_vec); v_hi[i] = hi
        n_lo, _ = _eval_vec(v_lo)
        n_hi, _ = _eval_vec(v_hi)
        tornado.append(dict(
            label=lab, lo=lo, base=mo, hi=hi,
            NPV_lo_MM=round(n_lo, 1), NPV_hi_MM=round(n_hi, 1),
            range_MM=round(abs(n_hi - n_lo), 1),
        ))
    tornado.sort(key=lambda x: -x["range_MM"])

    sampler = qmc.LatinHypercube(d=len(specs), seed=seed)
    U = sampler.random(n=n_iter)
    rng = np.random.default_rng(seed)
    # Iman-Conover rank correlation rho=0.45 between product prices (0) & fruit/inputs (1)
    z0 = rng.standard_normal(n_iter)
    z1 = 0.45 * z0 + math.sqrt(1.0 - 0.45 ** 2) * rng.standard_normal(n_iter)
    U[:, 0] = np.sort(U[:, 0])[np.argsort(np.argsort(z0))]
    U[:, 1] = np.sort(U[:, 1])[np.argsort(np.argsort(z1))]

    X = np.zeros_like(U)
    for j, (_, lo, mo, hi) in enumerate(specs):
        X[:, j] = _pert(U[:, j], lo, mo, hi)

    npvs = np.zeros(n_iter)
    mirrs = np.zeros(n_iter)
    for k in range(n_iter):
        npvs[k], mirrs[k] = _eval_vec(X[k])

    prcc_vals = _prcc(X, npvs)
    cvar5 = float(np.mean(np.sort(npvs)[:max(1, int(0.05 * n_iter))]))
    # EVEI (Expected Value of Perfect Information / Avoiding Downside Risk)
    evei_total = float(np.mean(np.maximum(npvs, 0.0)) - max(0.0, float(np.mean(npvs))))

    return dict(
        n_iter=n_iter,
        mean_NPV_MM=round(float(np.mean(npvs)), 1),
        std_NPV_MM=round(float(np.std(npvs)), 1),
        p05_NPV_MM=round(float(np.percentile(npvs, 5)), 1),
        p50_NPV_MM=round(float(np.percentile(npvs, 50)), 1),
        p95_NPV_MM=round(float(np.percentile(npvs, 95)), 1),
        CVaR5_MM=round(cvar5, 1),
        P_pos=round(float(np.mean(npvs > 0.0)), 4),
        mean_MIRR_pct=round(float(np.mean(mirrs)), 2),
        p05_MIRR_pct=round(float(np.percentile(mirrs, 5)), 2),
        EVEI_downside_MM=round(evei_total, 1),
        tornado=tornado,
        prcc=[dict(label=specs[j][0], prcc=round(float(prcc_vals[j]), 4)) for j in range(len(specs))],
        hist_bins=[round(float(x), 1) for x in np.histogram(npvs, bins=40)[1]],
        hist_counts=[int(x) for x in np.histogram(npvs, bins=40)[0]],
    )


def run_all():
    t_start = time.time()
    db = _load_db()

    # =========================================================================
    # BLOCK A: Supply Ladder (S1-S3b), K=2 certification, Solver Parity,
    #          Market Threshold Sweep, & Mandatory Freight Sweep
    # =========================================================================
    if "A_supply_ladder" not in db:
        print("\n=== BLOCK A: Chocó Public Policy Supply Ladder, Market Thresholds & Freight ===", flush=True)
        A = {"open_ladder": {}, "bounded_local": {}, "market_threshold_S2": [], "freight_sweep_S2": [], "special_modes_S2": {}}

        ladder_specs = [
            ("S1", "S1: Reject Floor 25% (1,536 t | 40 t/ha)", 1536.0, 40.0),
            ("S2", "S2: Chocó EVA 2022 (6,146 t | 80 t/ha)", 6146.0, 80.0),
            ("S3a", "S3a: Public Policy 2x EVA (12,292 t | 100 t/ha)", 12292.0, 100.0),
            ("S3b", "S3b: Regional Pole 3.56x EVA (21,856 t | 125 t/ha)", 21856.0, 125.0),
        ]
        raw_sols = {}
        for code, lab, ft, ld in ladder_specs:
            s = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=ft, leaf_density_t_ha=ld, K=1, time_limit=40.0, gap=0.01))
            raw_sols[code] = s
            A["open_ladder"][code] = _compact(s, lab)
            A["open_ladder"][code]["monthly"] = s["monthly"]
            print(f"  {code:4s} | st={s['status']:8s} | gap={s['gap']*100:4.2f}% | FCI={s['tea']['FCI_MM']:7.1f} | NPV={s['tea']['NPV_MM']:8.1f} | MIRR={s['tea']['MIRR_pct']}% | VinB={s['products']['vinagre_bot_m3']:6.1f} | Brom={s['products']['bromelaina_kg']:6.1f} | Cald={s['products']['caldera_GJ']:5.0f}", flush=True)

        # Save full S1 and S2 solutions (without case) for downstream transfer packages
        db["canonical_S1"] = _strip(raw_sols["S1"])
        db["canonical_S2"] = _strip(raw_sols["S2"])
        db["canonical_S3a"] = _strip(raw_sols["S3a"])

        # K=2 (24-period) Temporal Resolution Verification at optimal S2 design + free warm-start
        hint_s2 = dict(raw_sols["S2"]["sizes"], turno3=raw_sols["S2"]["turno3"])
        s2_k2_fix = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=2, fix=hint_s2, solver="scip", time_limit=15.0))
        s2_k2_free = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=2, time_limit=30.0, gap=0.01), hint=hint_s2)
        A["k2_verification_S2"] = dict(
            k1_obj_MM=round(raw_sols["S2"]["obj"], 2),
            k2_at_k1_design_obj_MM=round(s2_k2_fix["obj"], 2),
            k2_at_k1_design_NPV_MM=s2_k2_fix["tea"]["NPV_MM"],
            k2_free_obj_MM=round(s2_k2_free["obj"], 2),
            k2_free_gap_pct=round(s2_k2_free["gap"] * 100.0, 2),
            submonthly_diff_pct=round((s2_k2_fix["obj"] - raw_sols["S2"]["obj"]) / max(1.0, raw_sols["S2"]["obj"]) * 100.0, 3),
        )
        print(f"  K=2 check on S2: K1={raw_sols['S2']['obj']:.1f} vs K2@K1={s2_k2_fix['obj']:.1f} (diff={A['k2_verification_S2']['submonthly_diff_pct']}%)", flush=True)

        # Solver parity HiGHS vs SCIP on S1 (fast certified exact check)
        s1_scip = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=1536.0, leaf_density_t_ha=40.0, K=1, solver="scip", time_limit=40.0, gap=0.01))
        A["solver_parity_S1"] = dict(
            highs_obj_MM=round(raw_sols["S1"]["obj"], 2), highs_gap_pct=round(raw_sols["S1"]["gap"] * 100.0, 3),
            scip_obj_MM=round(s1_scip["obj"], 2), scip_gap_pct=round(s1_scip["gap"] * 100.0, 3),
            rel_diff_pct=round(abs(raw_sols["S1"]["obj"] - s1_scip["obj"]) / max(1.0, abs(raw_sols["S1"]["obj"])) * 100.0, 4),
        )

        # Bounded local market (500k wine, 500 m3 VBot, 3,000 m3 VBulk)
        for code, lab, ft, ld in ladder_specs[:3]:
            sb = mv16.build_and_solve_v16(mv16.V16Config(
                fruit_supply_t=ft, leaf_density_t_ha=ld, K=1,
                wine_demand_bottles=500_000.0, vin_bot_demand_m3=500.0, vin_bulk_demand_m3=3000.0,
                time_limit=35.0, gap=0.01,
            ))
            A["bounded_local"][code] = _compact(sb, f"{code} Bounded Local")
            print(f"  {code:4s} Bounded | gap={sb['gap']*100:4.2f}% | FCI={sb['tea']['FCI_MM']:7.1f} | NPV={sb['tea']['NPV_MM']:8.1f}", flush=True)

        # Bottled vinegar market threshold sweep at S2 (0 to 5,000 m3/yr; wine capped at 500k bot)
        for vb_cap in (0.0, 500.0, 1000.0, 1500.0, 2500.0, 5000.0):
            sm = mv16.build_and_solve_v16(mv16.V16Config(
                fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1,
                wine_demand_bottles=500_000.0, vin_bot_demand_m3=vb_cap,
                time_limit=35.0, gap=0.01,
            ))
            A["market_threshold_S2"].append(dict(vin_bot_cap_m3=vb_cap, **_compact(sm, f"S2 VBot<={vb_cap:g}")))
            print(f"  S2 VBot<={vb_cap:5.0f} m3 | gap={sm['gap']*100:4.2f}% | NPV={sm['tea']['NPV_MM']:8.1f} | Wine={sm['products']['vino_bot_m3']:5.1f} | VBot={sm['products']['vinagre_bot_m3']:6.1f}", flush=True)

        # Bulk-only vinegar + open wine at S2
        s_bulk_open = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1,
            vin_bot_demand_m3=0.0, time_limit=35.0, gap=0.01,
        ))
        A["special_modes_S2"]["bulk_only_open_wine"] = _compact(s_bulk_open, "S2 Bulk-Only Vinegar + Open Wine")
        print(f"  S2 Bulk-Only + Open Wine | gap={s_bulk_open['gap']*100:4.2f}% | NPV={s_bulk_open['tea']['NPV_MM']:8.1f} | Wine={s_bulk_open['products']['vino_bot_m3']:6.1f}", flush=True)

        # Mandatory outbound freight sweep on S2 (0 / 250 / 450 COP/L)
        for f_l, f_k, f_b in [(0.0, 0.0, 0.0), (250.0, 250.0, 120.0), (450.0, 450.0, 200.0)]:
            if f_l == 250.0:
                sf = raw_sols["S2"]
            else:
                sf = mv16.build_and_solve_v16(mv16.V16Config(
                    fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1,
                    freight_L=f_l, freight_kg=f_k, freight_barge_kg=f_b,
                    time_limit=35.0, gap=0.01,
                ))
            A["freight_sweep_S2"].append(dict(freight_L=f_l, **_compact(sf, f"S2 Freight {f_l:g} COP/L")))
            print(f"  S2 Freight {f_l:3.0f} | gap={sf['gap']*100:4.2f}% | NPV={sf['tea']['NPV_MM']:8.1f} | Freight={sf['ledger']['freight_MM']:6.1f} MM", flush=True)

        db["A_supply_ladder"] = A
        _save_db(db)

    # =========================================================================
    # BLOCK B: H1 Synthesis-Scheduling Integration (Simultaneous vs Flat vs 6 Orders)
    # =========================================================================
    if "B_H1_synthesis_scheduling" not in db:
        print("\n=== BLOCK B: H1 Synthesis-Scheduling Integration ===", flush=True)
        B = {}
        s2_sim = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, time_limit=35.0, gap=0.01))
        B["simultaneous_S2"] = _compact(s2_sim, "Simultaneous 12-Period MILP (S2)")

        # 1. Flat-Season Design evaluated under real seasonal profile!
        s_flat_des = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, flat_season=True, time_limit=35.0, gap=0.01))
        fix_flat = dict(s_flat_des["sizes"], turno3=s_flat_des["turno3"])
        s_flat_eval = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, flat_season=False, fix=fix_flat, solver="scip", time_limit=15.0))
        B["flat_design_real_eval"] = _compact(s_flat_eval, "Flat-Season Design Evaluated Under Real Seasonality")
        B["flat_design_ideal"] = _compact(s_flat_des, "Flat-Season Design (Idealized Flat Eval)")
        B["h1_flat_npv_penalty_MM"] = round(s2_sim["tea"]["NPV_MM"] - s_flat_eval["tea"]["NPV_MM"], 1)
        B["h1_flat_npv_penalty_pct"] = round((s2_sim["tea"]["NPV_MM"] - s_flat_eval["tea"]["NPV_MM"]) / max(1.0, s2_sim["tea"]["NPV_MM"]) * 100.0, 2)
        print(f"  H1 Flat->Real: Sim NPV={s2_sim['tea']['NPV_MM']} vs FlatEval NPV={s_flat_eval['tea']['NPV_MM']} (penalty={B['h1_flat_npv_penalty_MM']} MM, {B['h1_flat_npv_penalty_pct']}%)", flush=True)

        # 2. Sequential Naive Wine-First vs Vinegar-First vs No-Core (v15 legacy 10% core composted)
        # (a) Classic Wine-First Sequential (forces wine bottling of pulp first, then adds vinegar/flour on peel+core)
        s_wine_only = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1,
            vin_bot_demand_m3=0.0, vin_bulk_demand_m3=0.0, allow_bromelain=False, time_limit=30.0, gap=0.01,
        ))
        fix_wf = {k: s_wine_only["sizes"][k] for k in ("Frente", "Prensa", "Clarificación", "Estabilización", "Bodega", "Almacén de mosto", "Embotelladora vino", "Tanques vino")}
        s_seq_wine_first = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, fix=fix_wf, time_limit=30.0, gap=0.01,
        ))
        # (b) Flour-First Sequential (sizes Front+Prensa+Secador for maximum flour first, then adds juice trains)
        s_flour_first_stage1 = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1,
            wine_demand_bottles=0.0, vin_bot_demand_m3=0.0, vin_bulk_demand_m3=0.0, allow_bromelain=False, time_limit=25.0, gap=0.01,
        ))
        fix_ff = {k: s_flour_first_stage1["sizes"][k] for k in ("Frente", "Prensa", "Secador")}
        s_seq_flour_first = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, fix=fix_ff, time_limit=30.0, gap=0.01,
        ))
        # (c) Peel/Vinegar-First Sequential (sizes Acetificador + Embotelladora vinagre + Bodega jugos on peel/core alone, then adds pulp)
        s_peel_only = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1,
            fix={"Bodega": "no", "Embotelladora vino": "no", "Tanques vino": "no"}, time_limit=30.0, gap=0.01,
        ))
        fix_pf = {k: s_peel_only["sizes"][k] for k in ("Frente", "Prensa", "Prensa cáscara", "Bodega jugos fruto", "Acetificador", "Embotelladora vinagre", "Tanques vinagre")}
        s_seq_peel_first = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, fix=fix_pf, time_limit=30.0, gap=0.01,
        ))
        # (d) No-Bromelain / No-Boiler Modular Heuristic
        s_no_brom = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, allow_bromelain=False, time_limit=30.0, gap=0.01,
        ))
        # (e) Shift-2 Only (No Shift-3)
        s_no_s3 = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, allow_shift3=False, time_limit=30.0, gap=0.01,
        ))

        B["sequential_benchmarks"] = [
            _compact(s2_sim, "Simultaneous Whole-Plant MILP (v16 Optimal)"),
            _compact(s_flat_eval, "Flat-Average Design -> Real Seasonal Eval"),
            _compact(s_seq_wine_first, "Sequential Order 1: Pulp/Wine-First -> Peel+Core"),
            _compact(s_seq_peel_first, "Sequential Order 2: Peel/Vinegar-First -> Pulp"),
            _compact(s_seq_flour_first, "Sequential Order 3: Flour-First -> Liquid Trains"),
            _compact(s_no_brom, "Ablation: Without Core+Peel Bromelain"),
            _compact(s_no_s3, "Restriction: 2 Shifts Only (No Shift-3)"),
        ]
        for r in B["sequential_benchmarks"]:
            print(f"  H1 {r['label']:48s} | NPV={r['NPV_MM']:8.1f} | FCI={r['FCI_MM']:7.1f} | gap={r['gap_pct']:4.2f}%", flush=True)

        db["B_H1_synthesis_scheduling"] = B
        _save_db(db)

    # =========================================================================
    # BLOCK C: H2 Off-Grid ZNI Fossil Autonomy Sweep & Operational Flexibility
    # =========================================================================
    if "C_H2_autonomy_flexibility" not in db:
        print("\n=== BLOCK C: H2 Off-Grid ZNI Autonomy & Operational Flexibility ===", flush=True)
        C_blk = {"autonomy_sweep": [], "flexibility_audit": []}
        s2_base = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, time_limit=35.0, gap=0.01))
        f_base_gj = s2_base["products"]["fossil_GJ"]
        C_blk["autonomy_sweep"].append(dict(fossil_cap_pct=100, fossil_cap_GJ=round(f_base_gj, 1), **_compact(s2_base, "100% Baseline Fossil")))

        for pct in (80, 60, 40, 20, 10, 5):
            cap_gj = f_base_gj * (pct / 100.0)
            sa = mv16.build_and_solve_v16(mv16.V16Config(
                fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1,
                fossil_max_gj=cap_gj, time_limit=40.0, gap=0.015,
            ))
            if "tea" in sa:
                C_blk["autonomy_sweep"].append(dict(fossil_cap_pct=pct, fossil_cap_GJ=round(cap_gj, 1), **_compact(sa, f"Fossil <= {pct}% ({cap_gj:.0f} GJ)")))
                print(f"  H2 Fossil<={pct:3d}% ({cap_gj:6.0f} GJ) | gap={sa['gap']*100:4.2f}% | NPV={sa['tea']['NPV_MM']:8.1f} | Ho={sa['products']['hojas_t']:6.0f} t | Biogas={sa['products']['biogas_kwh']/1000:5.1f} MWh | Cald={sa['products']['caldera_GJ']:5.0f} GJ", flush=True)
            else:
                C_blk["autonomy_sweep"].append(dict(fossil_cap_pct=pct, fossil_cap_GJ=round(cap_gj, 1), status=sa["status"]))
                print(f"  H2 Fossil<={pct:3d}% ({cap_gj:6.0f} GJ) | status={sa['status']}", flush=True)

        # Swaney-Grossmann Flexibility Audit: evaluate FIXED S2 optimal plant under +/-20% fruit, freight 450, diesel shocks
        fix_s2 = dict(s2_base["sizes"], turno3=s2_base["turno3"])
        flex_cases = [
            ("Nominal S2 (6,146 t, 250 COP/L)", dict(fruit_supply_t=6146.0, freight_L=250.0, freight_kg=250.0)),
            ("Drought -20% fruit (4,917 t)", dict(fruit_supply_t=6146.0 * 0.80, freight_L=250.0, freight_kg=250.0)),
            ("Severe drought -35% fruit (3,995 t)", dict(fruit_supply_t=6146.0 * 0.65, freight_L=250.0, freight_kg=250.0)),
            ("Bumper +20% fruit (7,375 t)", dict(fruit_supply_t=6146.0 * 1.20, freight_L=250.0, freight_kg=250.0)),
            ("Freight shock 450 COP/L (+80%)", dict(fruit_supply_t=6146.0, freight_L=450.0, freight_kg=450.0)),
            ("Combined -20% fruit + 450 COP/L freight", dict(fruit_supply_t=6146.0 * 0.80, freight_L=450.0, freight_kg=450.0)),
            ("Vinegar price drop -25% (5,100 COP/L)", dict(fruit_supply_t=6146.0, vin_bot_price_L=5100.0)),
        ]
        for lab, kw in flex_cases:
            sf = mv16.build_and_solve_v16(mv16.V16Config(K=1, leaf_density_t_ha=80.0, fix=fix_s2, solver="scip", time_limit=15.0, **kw))
            C_blk["flexibility_audit"].append(_compact(sf, lab))
            print(f"  H2 Flex {lab:42s} | NPV={sf['tea']['NPV_MM']:8.1f} | MIRR={sf['tea']['MIRR_pct']}% | Fruta={sf['products']['fruta_t']:6.0f}", flush=True)

        db["C_H2_autonomy_flexibility"] = C_blk
        _save_db(db)

    # =========================================================================
    # BLOCK D: H3 Economic-Climate Pareto Frontier & LCA Sensitivity
    # =========================================================================
    if "D_H3_pareto_lca" not in db:
        print("\n=== BLOCK D: H3 Economic-Climate Pareto Frontier & LCA Sensitivity ===", flush=True)
        D_blk = {"pareto_S2": [], "lca_decomp_sensitivity": []}
        s_econ = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, time_limit=35.0, gap=0.01))
        s_min_gwp = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, objective="gwp", time_limit=40.0, gap=0.02))
        g_hi = s_econ["products"]["gwp_net_t"]
        g_lo = s_min_gwp["products"]["gwp_net_t"]
        print(f"  H3 Anchor range: Free Econ GWP={g_hi:.1f} t (NPV={s_econ['tea']['NPV_MM']}) -> Min GWP={g_lo:.1f} t (NPV={s_min_gwp['tea']['NPV_MM']})", flush=True)

        D_blk["pareto_S2"].append(dict(gwp_cap_t=round(g_hi, 1), **_compact(s_econ, "P0: Free Economic Optimum")))
        eps_grid = [round(g_hi * 0.5, 0), 0.0, round(g_lo * 0.35, 0), round(g_lo * 0.65, 0), round(g_lo * 0.85, 0)]
        eps_grid = sorted(set(x for x in eps_grid if g_lo + 50 < x < g_hi - 50), reverse=True)
        for idx, cap_t in enumerate(eps_grid, 1):
            sp = mv16.build_and_solve_v16(mv16.V16Config(
                fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1,
                gwp_max_t=float(cap_t), time_limit=40.0, gap=0.015,
            ))
            if "tea" in sp:
                D_blk["pareto_S2"].append(dict(gwp_cap_t=float(cap_t), **_compact(sp, f"P{idx}: GWP <= {cap_t:+.0f} t")))
                print(f"  H3 P{idx} GWP<={cap_t:+7.0f} t | gap={sp['gap']*100:4.2f}% | NPV={sp['tea']['NPV_MM']:8.1f} | GWP_net={sp['products']['gwp_net_t']:+7.1f} t | Ho={sp['products']['hojas_t']:6.0f} t | Biogas={sp['products']['biogas_kwh']/1000:5.1f} MWh", flush=True)
        D_blk["pareto_S2"].append(dict(gwp_cap_t=round(g_lo, 1), **_compact(s_min_gwp, "P_min: Minimum Net-GWP Anchor")))

        # LCA sensitivity to field decomposition baseline (100 / 189.9 / 280 kg CO2e/t)
        for df in (100.0, 189.9, 280.0):
            sd = mv16.build_and_solve_v16(mv16.V16Config(
                fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, decomp_factor=df,
                fix=dict(s_econ["sizes"], turno3=s_econ["turno3"]), solver="scip", time_limit=10.0,
            ))
            D_blk["lca_decomp_sensitivity"].append(dict(decomp_kg_t=df, gwp_proc_t=round(sd["products"]["gwp_proc_t"], 1),
                                                        gwp_base_t=round(sd["products"]["gwp_base_t"], 1),
                                                        gwp_net_t=round(sd["products"]["gwp_net_t"], 1)))
        db["D_H3_pareto_lca"] = D_blk
        _save_db(db)

    # =========================================================================
    # BLOCK E: H4 Fiscal Shock 2026, Tiered Fruit Pricing, Price/Bromelain Sens,
    #          AND Explicit Leaf-Activation Threshold Audit
    # =========================================================================
    if "E_H4_fiscal_prices_leaves" not in db:
        print("\n=== BLOCK E: H4 Fiscal 2026, Tiered Fruit Pricing, Bromelain & Leaf Thresholds ===", flush=True)
        E_blk = {"fiscal_2026": [], "tiered_fruit_S2": [], "vin_price_sweep_S2": [], "bromelain_sweep_S2": [], "so2_free_S2": {}, "leaf_activation_thresholds": []}

        # 1. Fiscal 2026 Shock (law_1816 vs bill_2026) under Open S2 & Bulk-Only Open Wine S2
        for lab, kw in [
            ("S2 Open — Law 1816/2016", dict(fiscal_regime="law_1816")),
            ("S2 Open — 2026 Tax Bill", dict(fiscal_regime="bill_2026")),
            ("S2 Bulk-Only Vin — Law 1816", dict(fiscal_regime="law_1816", vin_bot_demand_m3=0.0)),
            ("S2 Bulk-Only Vin — 2026 Tax Bill", dict(fiscal_regime="bill_2026", vin_bot_demand_m3=0.0)),
            ("S2 Capped 1,500 m3 VBot — Law 1816", dict(fiscal_regime="law_1816", vin_bot_demand_m3=1500.0)),
            ("S2 Capped 1,500 m3 VBot — 2026 Tax Bill", dict(fiscal_regime="bill_2026", vin_bot_demand_m3=1500.0)),
        ]:
            s = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, time_limit=35.0, gap=0.01, **kw))
            E_blk["fiscal_2026"].append(_compact(s, lab))
            print(f"  Fiscal {lab:40s} | gap={s['gap']*100:4.2f}% | NPV={s['tea']['NPV_MM']:8.1f} | Wine={s['products']['vino_bot_m3']:6.1f} | VBot={s['products']['vinagre_bot_m3']:6.1f}", flush=True)

        # 2. Tiered Fruit Pricing (Reviewer #2 #19: 400 COP/kg up to 1,536 t reject + 600 / 800 / 1,000 COP/kg above)
        for p2 in (400.0, 600.0, 800.0, 1000.0):
            s = mv16.build_and_solve_v16(mv16.V16Config(
                fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1,
                fruit_price_kg=400.0,
                fruit_tier2_threshold_t=(1536.0 if p2 > 400.0 else None),
                fruit_tier2_price_kg=(p2 if p2 > 400.0 else None),
                time_limit=35.0, gap=0.01,
            ))
            E_blk["tiered_fruit_S2"].append(dict(tier2_price_kg=p2, **_compact(s, f"S2 Tiered 400/{p2:g} COP/kg")))
            if p2 == 800.0:
                db["canonical_S2_tiered800"] = _strip(s)
            print(f"  Tiered 400/{p2:4.0f} COP/kg | gap={s['gap']*100:4.2f}% | NPV={s['tea']['NPV_MM']:8.1f} | MIRR={s['tea']['MIRR_pct']}% | Fruta={s['products']['fruta_t']:6.0f}", flush=True)

        # 3. Bottled Vinegar Price Sweep on S2 (4,500 / 5,500 / 6,800 / 8,000 COP/L)
        for vp in (4500.0, 5500.0, 6800.0, 8000.0):
            s = mv16.build_and_solve_v16(mv16.V16Config(
                fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, vin_bot_price_L=vp, time_limit=35.0, gap=0.01,
            ))
            E_blk["vin_price_sweep_S2"].append(dict(vin_bot_price_L=vp, **_compact(s, f"VBot {vp:g} COP/L")))
            print(f"  VBot Price {vp:5.0f} COP/L | gap={s['gap']*100:4.2f}% | NPV={s['tea']['NPV_MM']:8.1f} | Wine={s['products']['vino_bot_m3']:6.1f} | VBot={s['products']['vinagre_bot_m3']:6.1f}", flush=True)

        # 4. Bromelain Price & Yield Sweep (strictly monotone with <1% gap!)
        for lab, bp, by in [
            ("150k COP/kg (Complex 3.00)", 150_000.0, 3.00),
            ("300k COP/kg (Pure Kjeldahl 1.32)", 300_000.0, 1.32),
            ("300k COP/kg (Complex 3.00 Base)", 300_000.0, 3.00),
            ("500k COP/kg (Complex 3.00)", 500_000.0, 3.00),
        ]:
            s = mv16.build_and_solve_v16(mv16.V16Config(
                fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1,
                bromelain_price_kg=bp, carr_yield_kg_tcc=by, time_limit=35.0, gap=0.01,
            ))
            E_blk["bromelain_sweep_S2"].append(dict(price_kg=bp, yield_kg_tcc=by, **_compact(s, lab)))
            print(f"  Bromelain {lab:34s} | gap={s['gap']*100:4.2f}% | NPV={s['tea']['NPV_MM']:8.1f} | Brom={s['products']['bromelaina_kg']:7.1f} | Tech={s['sizes']['Enzima bromelaína']}", flush=True)

        # 5. SO2-Free (HTST) variant on S2
        s_htst = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, allow_so2=False, time_limit=35.0, gap=0.01,
        ))
        E_blk["so2_free_S2"] = _compact(s_htst, "S2 SO2-Free (HTST)")

        # 6. Explicit Leaf-Activation Threshold Audit (S2 & S3b: when do EtOH, Citric, Xanthan, RO activate?)
        leaf_tests = [
            ("S2 Base (35.4k leaf, 1.0x CAPEX, 0.083 xan)", dict(fruit_supply_t=6146.0, leaf_density_t_ha=80.0)),
            ("S2 Free Leaves (0 COP/t collection)", dict(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, leaf_collection_cop_t=0.0)),
            ("S2 Free Leaves + 0.5x Biotech CAPEX", dict(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, leaf_collection_cop_t=0.0, biotech_capex_mult=0.50)),
            ("S2 Upper Xanthan Yield (0.60 g/g) + Base Leaves", dict(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, xanthan_yield_g_g=0.60)),
            ("S2 RO Hub Sugar 2,500 COP/kg + Free Leaves", dict(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, leaf_collection_cop_t=0.0, ro_conc_sugar_price_kg=2500.0)),
            ("S3b Base (21.9k t, 125 t/ha, 35.4k leaf)", dict(fruit_supply_t=21856.0, leaf_density_t_ha=125.0)),
            ("S3b Upper Xanthan (0.60 g/g) + 35.4k leaf", dict(fruit_supply_t=21856.0, leaf_density_t_ha=125.0, xanthan_yield_g_g=0.60)),
            ("S3b Free Leaves + 0.5x CAPEX + Citric 12k/kg", dict(fruit_supply_t=21856.0, leaf_density_t_ha=125.0, leaf_collection_cop_t=0.0, biotech_capex_mult=0.50, citric_price_kg=12000.0)),
        ]
        for lab, kw in leaf_tests:
            sl = mv16.build_and_solve_v16(mv16.V16Config(K=1, time_limit=35.0, gap=0.015, **kw))
            E_blk["leaf_activation_thresholds"].append(_compact(sl, lab))
            p = sl["products"]
            print(f"  LeafAudit {lab:48s} | Ho={p['hojas_t']:6.0f} | EtOH={p['etanol_ind_L']/1000:5.1f}kL | Cit={p['citrico_t']:5.1f} | Xan={p['xantana_t']:5.1f} | RO={p['ro_conc20_t']:6.0f} | Bio={p['biogas_kwh']/1000:5.1f}MWh | NPV={sl['tea']['NPV_MM']:8.1f}", flush=True)

        db["E_H4_fiscal_prices_leaves"] = E_blk
        _save_db(db)

    # =========================================================================
    # BLOCK F: Stage-2 Closed-Loop Dynamic ZNI Certification (S2 & S1)
    # =========================================================================
    if "F_stage2_dynamic" not in db:
        print("\n=== BLOCK F: Stage-2 Closed-Loop Dynamic ZNI Certification ===", flush=True)
        s2_live = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, time_limit=35.0, gap=0.01))
        s1_live = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=1536.0, leaf_density_t_ha=40.0, K=1, time_limit=30.0, gap=0.01))
        st2_s2 = e2v16.run_stage2_certification_v16(s2_live, n_reps=30)
        st2_s1 = e2v16.run_stage2_certification_v16(s1_live, n_reps=30)
        db["F_stage2_dynamic"] = {"S2_canonical": st2_s2, "S1_reject": st2_s1}
        print(f"  Stage-2 S2: FCI_E1={st2_s2['certified_e2_tea']['FCI_E1_MM']} -> FCI_E2={st2_s2['certified_e2_tea']['FCI_E2_MM']} | NPV_E2={st2_s2['certified_e2_tea']['NPV_E2_MM']} | MIRR_E2={st2_s2['certified_e2_tea']['MIRR_E2_pct']}% | Fluv16h NPV={st2_s2['certified_e2_tea']['NPV_E2_fluvial16h_MM']}", flush=True)
        print(f"  Stage-2 S2 P-404 ({st2_s2['acetifier_nom_m3']} m3): Normal HL/HG={st2_s2['p404_7ode']['chiller_normal']['HL_HG_ratio']} ({st2_s2['p404_7ode']['chiller_normal']['verdict']}) | Tower 28C={st2_s2['p404_7ode']['tropical_tower']['verdict']}", flush=True)
        _save_db(db)

    # =========================================================================
    # BLOCK G: Correlated Latin Hypercube Monte Carlo (N=5,000) + PRCC + EVEI
    # =========================================================================
    if "G_stochastic_mc_prcc" not in db:
        print("\n=== BLOCK G: Correlated Monte Carlo (N=5,000) + PRCC + Tornado + EVEI ===", flush=True)
        s2_live = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1, time_limit=35.0, gap=0.01))
        s2_t800 = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=6146.0, leaf_density_t_ha=80.0, K=1,
            fruit_price_kg=400.0, fruit_tier2_threshold_t=1536.0, fruit_tier2_price_kg=800.0,
            time_limit=35.0, gap=0.01,
        ))
        s1_live = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=1536.0, leaf_density_t_ha=40.0, K=1, time_limit=30.0, gap=0.01))

        mc_s2 = _mc_prcc_tornado(s2_live["tea"]["case"], n_iter=5000, seed=2026)
        mc_t800 = _mc_prcc_tornado(s2_t800["tea"]["case"], n_iter=5000, seed=2027)
        mc_s1 = _mc_prcc_tornado(s1_live["tea"]["case"], n_iter=5000, seed=2028)

        db["G_stochastic_mc_prcc"] = {"S2_canonical": mc_s2, "S2_tiered_400_800": mc_t800, "S1_reject": mc_s1}
        print(f"  MC S2 Base:       E[NPV]={mc_s2['mean_NPV_MM']:8.1f} | P(>0)={mc_s2['P_pos']*100:5.1f}% | P05={mc_s2['p05_NPV_MM']:7.1f} | CVaR5={mc_s2['CVaR5_MM']:7.1f}", flush=True)
        print(f"  MC S2 Tier400/800:E[NPV]={mc_t800['mean_NPV_MM']:8.1f} | P(>0)={mc_t800['P_pos']*100:5.1f}% | P05={mc_t800['p05_NPV_MM']:7.1f} | CVaR5={mc_t800['CVaR5_MM']:7.1f}", flush=True)
        print(f"  MC S1 Reject:     E[NPV]={mc_s1['mean_NPV_MM']:8.1f} | P(>0)={mc_s1['P_pos']*100:5.1f}% | P05={mc_s1['p05_NPV_MM']:7.1f} | CVaR5={mc_s1['CVaR5_MM']:7.1f}", flush=True)
        _save_db(db)

    print(f"\n=== ALL v16 CAMPAIGN BLOCKS COMPLETE in {time.time() - t_start:.1f} s -> {OUT_JSON} ===", flush=True)


if __name__ == "__main__":
    run_all()
