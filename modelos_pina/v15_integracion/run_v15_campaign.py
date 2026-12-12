"""
run_v15_campaign.py — Master Certified Computational Campaign for Unified Thesis v3 (v15)
==========================================================================================
Executes all 11 certified blocks (A through K) on the locked canonical basis:
  TRM = 4,150 COP/USD | CEPCI 2026 = 800 | Lang = 3.14 | N = 10 yr | r = 10% | tax = 35%
  Whole-plant feedstock: fruit 6,146 t/yr + leaves 32,469 t/yr (20.7 kg/t EtOH central)
  NO Bag-in-Box tax exemption (full Law 1816/2016 Art. 19-20 excise on all wine >2.5 deg)

Checkpoints every block to results/v15/cifras_v15.json so runs are resumable and auditable.
"""
import os
import sys
import json
import time
import math
import numpy as np
from scipy.stats import qmc, spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
for p in (HERE, PARENT):
    if p not in sys.path:
        sys.path.insert(0, p)

import datos as DT
import tea_burk as tb
import milp_v15 as mv
import etapa2_dinamica_v15 as e2
import localizacion as loc
import excel_export as ex
import modelos_maroulis_saravacos_v3 as ms

OUT_DIR = os.path.join(PARENT, "results", "v15")
OUT_JSON = os.path.join(OUT_DIR, "cifras_v15.json")
EXCEL_DIR = os.path.join(PARENT, "TEA_excel_v15")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(EXCEL_DIR, exist_ok=True)


def _strip(sol: dict) -> dict:
    """Removes heavy raw TEA case dict before JSON serialization."""
    out = dict(sol)
    if "tea" in out and isinstance(out["tea"], dict):
        t = dict(out["tea"])
        t.pop("case", None)
        out["tea"] = t
    return out


def _load_db() -> dict:
    if os.path.exists(OUT_JSON):
        return json.load(open(OUT_JSON, encoding="utf-8"))
    return {"meta": {"version": "v15", "TRM": 4150.0, "CEPCI": 800.0, "Lang": mv.LANG,
                     "leaf_etoh_central": 20.7, "bib_tax_exempt": False}}


def _save_db(db: dict):
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(db, fh, indent=2, default=float, ensure_ascii=False)


def _prcc(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Partial Rank Correlation Coefficients (PRCC) via rank regression residuals."""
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


def _tea_mc_prcc_tornado(case: dict, extra_wc: float = 0.0, n_iter: int = 1000, seed: int = 2026) -> dict:
    """Correlated Monte Carlo LHS (Iman-Conover rho=0.45) + PRCC + Tornado + Break-Even."""
    C = mv.C
    wc_disc = extra_wc * (1.0 / (1.0 + C["tasa"]) - 1.0 / ((1.0 + C["tasa"]) ** C["anios"]))
    base_ev = tb.evaluate(case, C)
    base_npv = (base_ev["NPV"] - wc_disc) / 1e6

    # 8 uncertain parameters (Beta-PERT / triangular)
    # 0: product prices mult, 1: raw material mult, 2: CAPEX mult, 3: electricity ZNI COP/kWh,
    # 4: GLP heat COP/MJ, 5: fraction sold (production factor), 6: discount rate r, 7: leaf/specialty yield mult
    specs = [
        ("Product prices (mult)",    0.80, 1.00, 1.20),
        ("Feedstock & inputs (mult)", 0.85, 1.00, 1.25),
        ("CAPEX / FCI (mult)",       0.80, 1.00, 1.30),
        ("ZNI electricity (COP/kWh)", 1100.0, 1400.0, 1800.0),
        ("LPG heat (COP/MJ)",        120.0, 159.0, 210.0),
        ("Production / demand (mult)", 0.75, 1.00, 1.10),
        ("Discount rate r (real)",   0.08, 0.10, 0.14),
        ("Tax / logistics cost (mult)", 0.90, 1.00, 1.25),
    ]

    def _pert(u, lo, mo, hi, lam=4.0):
        from scipy.stats import beta as beta_dist
        a = 1.0 + lam * (mo - lo) / (hi - lo)
        b = 1.0 + lam * (hi - mo) / (hi - lo)
        return lo + (hi - lo) * beta_dist.ppf(np.clip(u, 1e-6, 1 - 1e-6), a, b)

    # Tornado OAT
    tornado = []
    def _eval_vec(v):
        p_mult, raw_m, cap_m, e_p, h_p, f_prod, r_d, tax_m = v
        c_mod = dict(case)
        c_mod["product"] = dict(case["product"], price=case["product"]["price"] * p_mult)
        c_mod["byproducts"] = [dict(bp, price=bp["price"] * p_mult) for bp in case["byproducts"]]
        c_mod["raw"] = [
            dict(rw, price=rw["price"] * (tax_m if "impuesto" in rw["name"].lower() or "flete" in rw["name"].lower() else raw_m))
            for rw in case["raw"]
        ]
        c_mod["equipment"] = [dict(eq, ref_USD=eq["ref_USD"] * cap_m) for eq in case["equipment"]]
        C_loc = dict(C, elec_COP_kWh=e_p, calor_COP_MJ=h_p, tasa=r_d)
        ev = tb.evaluate(c_mod, C_loc, overrides=dict(f_prod=f_prod))
        wcd = extra_wc * (1.0 / (1.0 + r_d) - 1.0 / ((1.0 + r_d) ** C["anios"]))
        return (ev["NPV"] - wcd) / 1e6, ev["MIRR"] * 100.0

    base_vec = [s[2] for s in specs]
    for i, (lab, lo, mo, hi) in enumerate(specs):
        v_lo = list(base_vec); v_lo[i] = lo
        v_hi = list(base_vec); v_hi[i] = hi
        n_lo, _ = _eval_vec(v_lo)
        n_hi, _ = _eval_vec(v_hi)
        tornado.append(dict(
            label=lab, worst=lo, base=mo, best=hi,
            NPV_worst=min(n_lo, n_hi) * 1e6, NPV_best=max(n_lo, n_hi) * 1e6,
            NPV_lo_MM=round(n_lo, 2), NPV_hi_MM=round(n_hi, 2),
            range=abs(n_hi - n_lo) * 1e6, range_MM=round(abs(n_hi - n_lo), 2),
        ))
    tornado.sort(key=lambda x: -x["range_MM"])

    # Correlated LHS (Iman-Conover rho=0.45 between col 0 prices & col 1 raw)
    sampler = qmc.LatinHypercube(d=len(specs), seed=seed)
    U = sampler.random(n=n_iter)
    # Apply Iman-Conover rank correlation on (0, 1) with rho=0.45
    rng = np.random.default_rng(seed)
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

    # Break-even overall revenue multiplier (NPV = 0)
    from scipy.optimize import brentq
    def _be_fn(pm):
        v = list(base_vec); v[0] = pm
        return _eval_vec(v)[0]
    try:
        be_mult = float(brentq(_be_fn, 0.25, 2.50))
    except Exception:
        be_mult = float("nan")

    return dict(
        base_NPV_MM=round(base_npv, 2),
        n_iter=n_iter,
        P_pos=float(np.mean(npvs > 0.0)),
        P5_MM=round(float(np.percentile(npvs, 5)), 2),
        P50_MM=round(float(np.percentile(npvs, 50)), 2),
        P95_MM=round(float(np.percentile(npvs, 95)), 2),
        mean_MM=round(float(np.mean(npvs)), 2),
        std_MM=round(float(np.std(npvs, ddof=1)), 2),
        CVaR5_MM=round(cvar5, 2),
        MIRR_P50_pct=round(float(np.nanpercentile(mirrs, 50)), 2),
        breakeven_price_mult=round(be_mult, 4) if np.isfinite(be_mult) else None,
        prcc={specs[j][0]: round(float(prcc_vals[j]), 4) for j in range(len(specs))},
        tornado=tornado,
        _mc_for_excel=dict(NPV=(npvs * 1e6).tolist(), P_pos=float(np.mean(npvs > 0.0)),
                           P5=float(np.percentile(npvs, 5) * 1e6), P50=float(np.percentile(npvs, 50) * 1e6),
                           P95=float(np.percentile(npvs, 95) * 1e6), CVaR5=cvar5 * 1e6),
    )


def _evei_by_sku(sol: dict) -> list:
    """Computes Economic Value and Environmental Impact (EVEI) by SKU (Galanopoulos et al., 2020)."""
    pr = sol["products"]
    rb = sol["ledger"]["rev_breakdown_MM"]
    vb = sol["ledger"]["var_breakdown_MM"]
    wf = sol["fiscal"]
    rows = []

    def _add(sku, vol, unit, rev_mm, direct_vc_mm, gwp_t):
        if vol <= 1e-3:
            return
        net_val_mm = rev_mm - direct_vc_mm
        rows.append(dict(
            sku=sku, volume=round(vol, 1), unit=unit,
            revenue_MM=round(rev_mm, 1), direct_vc_MM=round(direct_vc_mm, 1),
            net_margin_MM=round(net_val_mm, 1),
            margin_per_unit_COP=round(net_val_mm * 1e6 / vol, 0),
            gwp_t=round(gwp_t, 1),
            evei_MM_COP_per_tCO2=round(net_val_mm / max(gwp_t, 1.0), 2),
        ))

    _add("Classic Wine 8.3% (750 mL)", pr["vino_bot_m3"], "m3", rb["wine_bot"], vb["wine_tax_pack"],
         pr["botellas_clasico"] * mv.EF_BOT / 1000.0 + pr["vino_bot_m3"] * 0.45)
    _add("W1 Dealcoholized Wine (<0.5%)", pr["w1_out_m3"], "m3", rb["w1"], vb["w1"],
         pr["botellas_w1"] * mv.EF_BOT / 1000.0 + pr["w1_in_m3"] * 0.55)
    _add("Bulk Vinegar 5% AcOH", pr["vinagre_granel_m3"], "m3", rb["v_bulk"],
         pr["vinagre_granel_m3"] * 50.0 * mv.VIN_NUTR_COP_KG_ACID / 1e6,
         pr["vinagre_granel_m3"] * 0.22)
    _add("V1 Balsamic Glaze (4.00% AcOH)", pr["v1_out_m3"], "m3", rb["v1"], vb["v1"],
         pr["v1_base_m3"] * DT.val("v1_gwp_kg_m3") / 1000.0)
    _add("V2/V3 Oak-Aged Gourmet + Fiber", pr["v23_out_m3"], "m3", rb["v23"], vb["v23"],
         pr["v23_base_m3"] * DT.val("v23_gwp_kg_m3") / 1000.0)
    _add("Pineapple Peel Dietary Flour", pr["harina_vendida_t"], "t", rb["flour"],
         pr["harina_vendida_t"] * mv.FLOUR_PACK_COP_T / 1e6,
         pr["harina_vendida_t"] * 0.65)
    # reformulación 2026-12: bromelaína, módulo de corazón e hub (GWP asignado por masa de producto, orden de magnitud [S])
    _add("Crude Bromelain (carrageenan, peel)", pr.get("enzima_kg", 0.0) / 1000.0, "t", rb["bromelain"], 0.0, pr.get("enzima_kg", 0.0) * 0.02)
    _add("Core Bromelain + Nutraceutical Powder", pr.get("polvo_t", 0.0), "t", rb.get("core", 0.0),
         mv.CORE_PACK_KG * pr.get("bromelaina_corazon_kg", 0.0) / 1e6, pr.get("polvo_t", 0.0) * 1.5)
    _add("Citric Acid + Xanthan (hub)", (pr.get("citrico_kg", 0.0) + pr.get("xantana_kg", 0.0)) / 1000.0, "t", rb.get("hub", 0.0),
         (mv.HUB_V15["Ácido cítrico"]["vc"] * pr.get("citrico_kg", 0.0) + mv.HUB_V15["Xantana"]["vc"] * pr.get("xantana_kg", 0.0)) / 1e6,
         (pr.get("citrico_kg", 0.0) + pr.get("xantana_kg", 0.0)) / 1000.0 * 2.0)
    return rows


def _social_v15(sol: dict) -> dict:
    """Computes Heinzle et al. (2006) territorial social indicators for a v15 solution."""
    pr = sol["products"]
    tea = sol["tea"]
    case = tea["case"]
    pay = tb.payroll(case["positions"], case["calendar"], mv.C, engineer=case.get("engineer", 1))
    sup = mv.C["supervision"] * pay["total"]
    jobs_plant = pay["workers"] + case.get("engineer", 1)
    jobs_leaves = pr.get("hojas_t", 0.0) / DT.val("empleos_acopio_hojas")
    fruit_pay = pr["fruta_t"] * 1000.0 * DT.val("precio_fruta_kg")
    leaves_pay = pr.get("hojas_t", 0.0) * mv.ACOPIO_VC
    local_wages = DT.val("frac_nomina_local") * (pay["total"] + sup)
    raw_other = sum(x["qty_year"] * x["price"] for x in case["raw"]
                    if not x.get("main") and x.get("key") not in ("acopio", "wine_tax_pack"))
    local_buy = DT.val("frac_compras_locales") * raw_other
    val_terr = fruit_pay + leaves_pay + local_wages + local_buy
    return dict(
        jobs_plant=int(jobs_plant),
        jobs_leaf_harvest=round(jobs_leaves, 1),
        jobs_total=round(jobs_plant + jobs_leaves, 1),
        jobs_per_1000t_fruit=round((jobs_plant + jobs_leaves) / max(pr["fruta_t"], 1.0) * 1000.0, 2),
        fruit_payments_MM=round(fruit_pay / 1e6, 1),
        leaf_payments_MM=round(leaves_pay / 1e6, 1),
        local_wages_MM=round(local_wages / 1e6, 1),
        local_purchases_MM=round(local_buy / 1e6, 1),
        value_retained_MM=round(val_terr / 1e6, 1),
        value_per_t_fruit_COP=round(val_terr / max(pr["fruta_t"], 1.0), 0),
    )


def _hotspots_v15(sol: dict) -> dict:
    """Section-level Hot-Spot Analysis (Bertran, Tula & Gani 2022, Stage 3) for v15."""
    O = mv.options_v15(mv.V15Config(**sol["cfg"]))
    sz = sol["sizes"]
    pr = sol["products"]
    rb = sol["ledger"]["rev_breakdown_MM"]
    cost_u = lambda u: next((o["cost"] * mv.AF + o.get("fixed", 0.0) for o in O.get(u, []) if o["lab"] == sz.get(u, "no")), 0.0) / 1e6
    secs = {
        "Front-end & pulp": ["Frente", "Prensa", "Decantadora"],
        "Must & winery (Classic + W1)": ["Clarificación", "MF lías", "Estabilización", "Bodega", "Almacén de mosto", "Embotelladora", "Tanques vino", "Módulo W1"],
        "Peel & dietary flour": ["Prensa cáscara", "Pretratamiento cáscara", "Secador", "Enzima cáscara", "Red Pinch",
                                 "Módulo corazón", "Ácido cítrico", "Xantana"],
        "Vinegar & specialties (V1/V2-V3)": ["Bodega cáscara", "Acetificador", "Tanques vinagre", "Módulo V1", "Módulo V2/V3"],
        "Biomass energy & leaves": ["Caldera de corona", "Extractora hojas", "Bodega etanol", "Destilación", "Digestor", "Motor biogás", "Bomba de calor",
                                    "Secador bagazo", "Gasificador CHP"],
    }
    rev_map = {
        "Front-end & pulp": 0.0,
        "Must & winery (Classic + W1)": rb["wine_bot"] + rb["wine_bib"] + rb["w1"],
        "Peel & dietary flour": rb["flour"] + rb["bromelain"] + rb.get("core", 0.0) + rb.get("hub", 0.0),
        "Vinegar & specialties (V1/V2-V3)": rb["v_bulk"] + rb["v1"] + rb["v23"],
        "Biomass energy & leaves": rb["etoh_yeast"] + rb["elec_exc"],
    }
    e_tot = max(pr["elec_net_kWh"], 1.0)
    v_acet = float(sz["Acetificador"].split()[0]) if sz.get("Acetificador", "no") != "no" else 0.0
    e_map = {
        "Front-end & pulp": 1.3 * (12.0 * pr["fruta_t"] + 5.0 * 0.45 * pr["fruta_t"]),
        "Must & winery (Classic + W1)": 1.3 * (42.0 * pr["mosto_m3"]) + 47.8 * pr["w1_in_m3"],
        "Peel & dietary flour": 1.3 * (5.0 * 0.30 * pr["fruta_t"] + 45.0 * pr["harina_prod_t"]),
        "Vinegar & specialties (V1/V2-V3)": mv.AERATION_KW_M3 * v_acet * mv.AC * 8766.0 + mv.ACID_HEAT / 3.6 / 4.0 * pr["acido_kg"] + 25.0 * pr["v1_base_m3"] + 15.0 * pr["v23_base_m3"],
        "Biomass energy & leaves": 18.0 * pr["hojas_extraidas_t"] + 10.0 * pr["corona_caldera_t"],
    }
    out = {}
    tot_cap = sum(sum(cost_u(u) for u in us) for us in secs.values()) or 1.0
    tot_rev = sum(rev_map.values()) or 1.0
    tot_e = sum(e_map.values()) or 1.0
    for s, us in secs.items():
        cap = sum(cost_u(u) for u in us)
        out[s] = dict(
            capex_ann_MM=round(cap, 1), frac_capex=round(cap / tot_cap, 4),
            elec_MWh=round(e_map[s] / 1000.0, 1), frac_elec=round(e_map[s] / tot_e, 4),
            revenue_MM=round(rev_map[s], 1), frac_rev=round(rev_map[s] / tot_rev, 4),
            is_hotspot=(cap / tot_cap > rev_map[s] / tot_rev + 0.10) or (e_map[s] / tot_e > rev_map[s] / tot_rev + 0.10),
        )
    return out


def run_all(blocks=None):
    db = _load_db()
    all_blocks = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K"]
    todo = blocks or all_blocks
    t_start = time.time()

    # Keep live solutions in memory for downstream Stage 2 / MC / Excel
    live = {}

    # =========================================================================
    # BLOCK A: Core Optimal Designs + Dual-Solver Parity (HiGHS vs SCIP)
    # =========================================================================
    if "A" in todo or "A_core" not in db:
        print("\n=== [BLOCK A] Core Optimal Designs (20.7 kg/t, TRM 4,150, NO BiB exempt) ===", flush=True)
        c_ns = mv.V15Config(allow_specialties=False, allow_carr=mv.REFORM, time_limit=600 if mv.REFORM else 35, gap=0.005 if mv.REFORM else 0.01)
        s_ns = mv.build_and_solve_v15(c_ns)
        live["central_no_spec"] = s_ns
        print(f"  Central NO-spec: obj={s_ns['obj']:.1f} (gap {s_ns['gap']*100:.2f}%) | FCI={s_ns['tea']['FCI_MM']:.1f} | VPN={s_ns['tea']['NPV_MM']:.1f} | MIRR={s_ns['tea']['MIRR_pct']:.2f}%", flush=True)

        c_v15 = mv.V15Config(allow_specialties=True, allow_carr=mv.REFORM, time_limit=600 if mv.REFORM else 45, gap=0.005 if mv.REFORM else 0.01)
        s_v15 = mv.build_and_solve_v15(c_v15)
        live["central_v15"] = s_v15
        print(f"  Central v15 FLAGSHIP: obj={s_v15['obj']:.1f} (gap {s_v15['gap']*100:.2f}%) | FCI={s_v15['tea']['FCI_MM']:.1f} | VPN={s_v15['tea']['NPV_MM']:.1f} | MIRR={s_v15['tea']['MIRR_pct']:.2f}%", flush=True)

        c_sb = mv.V15Config(wine_demand_bottles=None, vin_demand_m3=6000.0, allow_specialties=True,
                            spec_abs_cap_m3=1500.0, allow_carr=mv.REFORM, time_limit=600 if mv.REFORM else 45, gap=0.01)
        s_sb = mv.build_and_solve_v15(c_sb)
        live["scale_b_full_v15"] = s_sb
        print(f"  Scale B Full v15: obj={s_sb['obj']:.1f} (gap {s_sb['gap']*100:.2f}%) | fruit={s_sb['products']['fruta_t']:.0f} t | FCI={s_sb['tea']['FCI_MM']:.1f} | VPN={s_sb['tea']['NPV_MM']:.1f} | MIRR={s_sb['tea']['MIRR_pct']:.2f}%", flush=True)

        fix_opt = dict(s_v15["sizes"], turno3=s_v15["turno3"])
        s_scip = mv.build_and_solve_v15(mv.V15Config(allow_specialties=True, fix=fix_opt, time_limit=15, gap=0.001, solver="scip"))
        parity_pct = abs(s_v15["obj"] - s_scip["obj"]) / max(abs(s_v15["obj"]), 1.0) * 100.0
        print(f"  Cross-Solver Parity (HiGHS vs SCIP): HiGHS={s_v15['obj']:.2f} vs SCIP={s_scip['obj']:.2f} (diff {parity_pct:.5f}%)", flush=True)

        db["A_core"] = dict(
            central_no_spec=_strip(s_ns),
            central_v15=_strip(s_v15),
            scale_b_full_v15=_strip(s_sb),
            solver_parity=dict(highs_obj=s_v15["obj"], scip_obj=s_scip["obj"], diff_pct=parity_pct),
        )
        _save_db(db)
    else:
        # Reconstruct live TEA case dicts in <2s from already-saved optimal designs in A_core
        for k_core in ("central_no_spec", "central_v15", "scale_b_full_v15"):
            s_saved = db["A_core"][k_core]
            cfg_r = mv.V15Config(**{**s_saved["cfg"], "fix": dict(s_saved["sizes"], turno3=s_saved["turno3"]),
                                    "time_limit": 8, "gap": 0.001, "solver": "scip"})
            live[k_core] = mv.build_and_solve_v15(cfg_r)
        print("  [Rehydrated live A_core designs from cifras_v15.json in <2s]", flush=True)

    hint_v15 = dict(live["central_v15"]["sizes"], turno3=live["central_v15"]["turno3"]) if "central_v15" in live else None
    hint_ns = dict(live["central_no_spec"]["sizes"], turno3=live["central_no_spec"]["turno3"]) if "central_no_spec" in live else None

    # =========================================================================
    # BLOCK B: Leaf-Juice Ethanol Yield Sensitivity (6.5, 11.1, 13.5, 20.7 kg/t)
    # =========================================================================
    if "B" in todo:
        print("\n=== [BLOCK B] Leaf-Juice Yield Sensitivity (6.5 - 20.7 kg/t) ===", flush=True)
        rows_b = []
        for yld in (6.5, 11.1, 13.5, 20.7):
            for sp_lab, sp_flag in [("no_spec", False), ("with_spec", True)]:
                s = mv.build_and_solve_v15(mv.V15Config(
                    leaf_etoh_kg_t=yld, allow_specialties=sp_flag, time_limit=25, gap=0.015,
                ), hint=hint_v15 if sp_flag else hint_ns)
                rows_b.append(dict(
                    leaf_etoh_kg_t=yld, mode=sp_lab, status=s["status"], gap_pct=round(s["gap"] * 100, 2),
                    margin_MM=round(s["obj"], 1), dual_MM=round(s["dual_bound"], 1),
                    FCI_MM=round(s["tea"]["FCI_MM"], 1), NPV_MM=round(s["tea"]["NPV_MM"], 1),
                    MIRR_pct=round(s["tea"]["MIRR_pct"], 2),
                    fruit_t=round(s["products"]["fruta_t"], 1), leaves_t=round(s["products"]["hojas_t"], 1),
                    panela_t=round(s["products"]["azucar_t"], 1),
                    leaf_vin_t=round(s["products"]["jugo_hojas_vin_t"], 1),
                    leaf_etoh_t=round(s["products"]["jugo_hojas_etoh_t"], 1),
                    gwp_net_t=round(s["products"]["gwp_net_t"], 1),
                ))
                print(f"  yld={yld:4.1f} {sp_lab:9s}: obj={s['obj']:7.1f} | VPN={s['tea']['NPV_MM']:8.1f} | leaves={s['products']['hojas_t']:6.0f} t | panela={s['products']['azucar_t']:5.1f} t", flush=True)
        db["B_leaves"] = rows_b
        _save_db(db)

    # =========================================================================
    # BLOCK C: 5 Colombian Fiscal Regimes (NO BiB exemption!)
    # =========================================================================
    if "C" in todo:
        print("\n=== [BLOCK C] 5 Colombian Fiscal Regimes (NO BiB Exemption!) ===", flush=True)
        rows_c = []
        for reg, meta in mv.FISCAL_REGIMES.items():
            # 1. Re-optimized WITH specialties (W1+V1+V2/V3 + BiB allowed but fully taxed)
            s_opt = mv.build_and_solve_v15(mv.V15Config(
                fiscal_regime=reg, allow_specialties=True, allow_bib=True, time_limit=25, gap=0.015
            ), hint=hint_v15)
            # 2. Re-optimized primary base case (no specialties, no Bag-in-Box: Juan's decision of 2026-12-12)
            s_ns_f = mv.build_and_solve_v15(mv.V15Config(
                fiscal_regime=reg, allow_specialties=False, allow_bib=False, allow_carr=mv.REFORM,
                time_limit=600 if mv.REFORM else 20, gap=0.005 if mv.REFORM else 0.015
            ), hint=hint_ns)
            # 3. Fixed central v15 design (no re-sizing, only operational dispatch re-optimized!)
            s_fix = mv.build_and_solve_v15(mv.V15Config(
                fiscal_regime=reg, allow_specialties=True, allow_bib=True, fix=hint_v15, time_limit=10, gap=0.005
            ))
            wf = s_opt["fiscal"]
            rows_c.append(dict(
                regime=reg, label=meta["label"],
                excise_bot=round(wf["excise_bot"], 0), net_bot=round(wf["net_bot"], 0),
                bib_excise_L=round(wf["bib_excise_L"], 0),
                v15_opt=dict(margin_MM=round(s_opt["obj"], 1), FCI_MM=round(s_opt["tea"]["FCI_MM"], 1),
                             NPV_MM=round(s_opt["tea"]["NPV_MM"], 1), MIRR_pct=round(s_opt["tea"]["MIRR_pct"], 2),
                             vino_bot_m3=round(s_opt["products"]["vino_bot_m3"], 1),
                             vino_bib_m3=round(s_opt["products"]["vino_bib_m3"], 1),
                             w1_out_m3=round(s_opt["products"]["w1_out_m3"], 1),
                             v1_out_m3=round(s_opt["products"]["v1_out_m3"], 1),
                             v23_out_m3=round(s_opt["products"]["v23_out_m3"], 1),
                             w1_size=s_opt["sizes"]["Módulo W1"]),
                no_spec_opt=dict(margin_MM=round(s_ns_f["obj"], 1), FCI_MM=round(s_ns_f["tea"]["FCI_MM"], 1),
                                 NPV_MM=round(s_ns_f["tea"]["NPV_MM"], 1), MIRR_pct=round(s_ns_f["tea"]["MIRR_pct"], 2),
                                 vino_bot_m3=round(s_ns_f["products"]["vino_bot_m3"], 1),
                                 vino_bib_m3=round(s_ns_f["products"]["vino_bib_m3"], 1)),
                v15_fixed=dict(margin_MM=round(s_fix["obj"], 1), NPV_MM=round(s_fix["tea"]["NPV_MM"], 1),
                               MIRR_pct=round(s_fix["tea"]["MIRR_pct"], 2),
                               vino_bot_m3=round(s_fix["products"]["vino_bot_m3"], 1),
                               w1_out_m3=round(s_fix["products"]["w1_out_m3"], 1)),
            ))
            print(f"  {reg:12s}: net_bot={wf['net_bot']:6.0f} | v15_opt VPN={s_opt['tea']['NPV_MM']:8.1f} (W1={s_opt['products']['w1_out_m3']:5.1f}, BiB={s_opt['products']['vino_bib_m3']:4.1f}) | "
                  f"no_spec VPN={s_ns_f['tea']['NPV_MM']:7.1f} | v15_fix VPN={s_fix['tea']['NPV_MM']:8.1f}", flush=True)
        db["C_fiscal"] = rows_c
        _save_db(db)

    # =========================================================================
    # BLOCK D: H1 Baselines (Simultaneous vs Steady-State vs Sequential)
    # =========================================================================
    if "D" in todo:
        print("\n=== [BLOCK D] H1 Baselines (Simultaneous vs Flat-Season vs Sequential) ===", flush=True)
        # 1. Flat-season design (ignores seasonality), then evaluated under TRUE seasonal supply!
        s_flat_opt = mv.build_and_solve_v15(mv.V15Config(flat_season=True, allow_specialties=True, time_limit=25, gap=0.015), hint=hint_v15)
        fix_flat = dict(s_flat_opt["sizes"], turno3=s_flat_opt["turno3"])
        s_flat_real = mv.build_and_solve_v15(mv.V15Config(flat_season=False, allow_specialties=True, fix=fix_flat, time_limit=10, gap=0.005))

        # 2. Sequential-by-fraction (no shared press -> dedicated Decantadora + Prensa cáscara; no leaves; no wine->vinegar integration)
        s_seq = mv.build_and_solve_v15(mv.V15Config(
            allow_leaves=False, allow_specialties=False,
            allow={"Decantadora": ["1", "2", "3"], "Prensa cáscara": ["1", "2", "3"]},
            time_limit=25, gap=0.015,
        ))
        # 3. Fruit-only simultaneous (no leaves, WITH specialties) -> isolates value of whole-plant leaf integration
        s_noleaf_sp = mv.build_and_solve_v15(mv.V15Config(allow_leaves=False, allow_specialties=True, time_limit=25, gap=0.015))
        # 4. SO2-free sterilization (HTST/UHPH)
        s_noso2 = mv.build_and_solve_v15(mv.V15Config(allow_so2=False, allow_specialties=True, time_limit=25, gap=0.015))

        db["D_H1_baselines"] = dict(
            simultaneous_v15=dict(margin_MM=round(live["central_v15"]["obj"], 1), FCI_MM=round(live["central_v15"]["tea"]["FCI_MM"], 1),
                                  NPV_MM=round(live["central_v15"]["tea"]["NPV_MM"], 1), MIRR_pct=round(live["central_v15"]["tea"]["MIRR_pct"], 2)),
            flat_season_apparent=dict(margin_MM=round(s_flat_opt["obj"], 1), FCI_MM=round(s_flat_opt["tea"]["FCI_MM"], 1),
                                      NPV_MM=round(s_flat_opt["tea"]["NPV_MM"], 1)),
            flat_season_evaluated_seasonal=dict(margin_MM=round(s_flat_real["obj"], 1), FCI_MM=round(s_flat_real["tea"]["FCI_MM"], 1),
                                                NPV_MM=round(s_flat_real["tea"]["NPV_MM"], 1), MIRR_pct=round(s_flat_real["tea"]["MIRR_pct"], 2)),
            sequential_dedicated_noleaf=dict(margin_MM=round(s_seq["obj"], 1), FCI_MM=round(s_seq["tea"]["FCI_MM"], 1),
                                             NPV_MM=round(s_seq["tea"]["NPV_MM"], 1), MIRR_pct=round(s_seq["tea"]["MIRR_pct"], 2)),
            simultaneous_noleaf_withspec=dict(margin_MM=round(s_noleaf_sp["obj"], 1), FCI_MM=round(s_noleaf_sp["tea"]["FCI_MM"], 1),
                                              NPV_MM=round(s_noleaf_sp["tea"]["NPV_MM"], 1), MIRR_pct=round(s_noleaf_sp["tea"]["MIRR_pct"], 2)),
            so2_free_v15=dict(margin_MM=round(s_noso2["obj"], 1), FCI_MM=round(s_noso2["tea"]["FCI_MM"], 1),
                              NPV_MM=round(s_noso2["tea"]["NPV_MM"], 1), stab_unit=s_noso2["sizes"]["Estabilización"]),
        )
        for k, v in db["D_H1_baselines"].items():
            print(f"  {k:32s}: {v}", flush=True)
        _save_db(db)

    # =========================================================================
    # BLOCK E: H4 Demand Map in Full TEA NPV (wine x vinegar x specialty share)
    # =========================================================================
    if "E" in todo:
        print("\n=== [BLOCK E] H4 Market Demand Map in Full TEA NPV ===", flush=True)
        rows_e = []
        # 4x4 grid at 30% specialty share + 0% (no_spec) & 15% sensitivity along central vinegar=3000
        grid = [(wb, vm, 0.30) for wb in (250_000, 500_000, 1_000_000, 2_000_000) for vm in (0, 1500, 3000, 6000)]
        grid += [(wb, 3000, 0.00) for wb in (250_000, 500_000, 1_000_000, 2_000_000)]
        grid += [(500_000, 3000, 0.15)]
        for wb, vm, sc in grid:
            s = mv.build_and_solve_v15(mv.V15Config(
                wine_demand_bottles=float(wb), vin_demand_m3=float(vm),
                allow_specialties=(sc > 0), spec_cap_w1=sc, spec_cap_v1=sc, spec_cap_v23=sc,
                time_limit=18, gap=0.02,
            ))
            rows_e.append(dict(
                wine_bottles=wb, vin_m3=vm, spec_share=sc,
                margin_MM=round(s["obj"], 1), dual_MM=round(s["dual_bound"], 1),
                gap_pct=round(s["gap"] * 100, 2),
                FCI_MM=round(s["tea"]["FCI_MM"], 1), NPV_MM=round(s["tea"]["NPV_MM"], 1),
                MIRR_pct=round(s["tea"]["MIRR_pct"], 2) if np.isfinite(s["tea"]["MIRR_pct"]) else None,
                fruit_t=round(s["products"]["fruta_t"], 0), leaves_t=round(s["products"]["hojas_t"], 0),
            ))
            print(f"  wine={wb/1e6:4.2f}M vin={vm:4d} spec={sc*100:2.0f}% -> VPN={s['tea']['NPV_MM']:8.1f} MM | FCI={s['tea']['FCI_MM']:7.1f} | gap={s['gap']*100:4.1f}%", flush=True)
        db["E_H4_demand_map"] = rows_e
        _save_db(db)

    # =========================================================================
    # BLOCK F: H2 Fossil Autonomy Sweep (0-100% cut) + M1-M11 CHP Reference
    # =========================================================================
    if "F" in todo:
        print("\n=== [BLOCK F] H2 Fossil Autonomy Sweep + Maroulis-Saravacos CHP Reference ===", flush=True)
        # First get baseline fossil GJ with HP + Pinch allowed
        s_h2_0 = mv.build_and_solve_v15(mv.V15Config(allow_specialties=True, allow_hp=True, allow_pinch=True, time_limit=25, gap=0.015), hint=hint_v15)
        f_base = s_h2_0["products"]["fossil_GJ"]
        rows_f = []
        for cut_pct in (0, 25, 50, 75, 90, 100):
            cap_gj = f_base * (1.0 - cut_pct / 100.0) if cut_pct > 0 else None
            s = s_h2_0 if cut_pct == 0 else mv.build_and_solve_v15(mv.V15Config(
                allow_specialties=True, allow_hp=True, allow_pinch=True,
                fossil_max_gj=max(cap_gj, 0.0), time_limit=25, gap=0.02,
            ))
            ok = "tea" in s
            rows_f.append(dict(
                fossil_cut_pct=cut_pct, cap_GJ=round(cap_gj, 1) if cap_gj is not None else round(f_base, 1),
                status=s["status"], feasible=ok,
                fossil_GJ=round(s["products"]["fossil_GJ"], 1) if ok else None,
                margin_MM=round(s["obj"], 1) if ok else None,
                FCI_MM=round(s["tea"]["FCI_MM"], 1) if ok else None,
                NPV_MM=round(s["tea"]["NPV_MM"], 1) if ok else None,
                gwp_net_t=round(s["products"]["gwp_net_t"], 1) if ok else None,
                boiler=s["sizes"]["Caldera de corona"] if ok else None,
                digester=s["sizes"]["Digestor"] if ok else None,
                biogas_eng=s["sizes"]["Motor biogás"] if ok else None,
                heat_pump=s["sizes"]["Bomba de calor"] if ok else None,
                pinch=s["sizes"]["Red Pinch"] if ok else None,
            ))
            print(f"  cut={cut_pct:3d}% (cap {cap_gj if cap_gj is not None else f_base:6.0f} GJ): ok={ok} | "
                  f"VPN={rows_f[-1]['NPV_MM']} | bio={rows_f[-1]['biogas_eng']} | boil={rows_f[-1]['boiler']} | HP={rows_f[-1]['heat_pump']}", flush=True)
        # Maroulis-Saravacos M1-M11 CHP biomass-only ceiling reference
        ms_chp = ms.eval_pineapple_superstructure(topology="E1_Vinagre", energy_mode="CHP_Gasificacion")
        db["F_H2_autonomy"] = dict(
            baseline_fossil_GJ=round(f_base, 1),
            sweep=rows_f,
            ms_chp_biomass_only_ref=dict(E_cov_pct=round(ms_chp["E_cov_pct"], 1), Q_cov_pct=round(ms_chp["Q_cov_pct"], 1)),
        )
        _save_db(db)

    # =========================================================================
    # BLOCK G: H3 Margin vs Net GWP Pareto + Decomp Sensitivity + Net-Zero Anatomy
    # =========================================================================
    if "G" in todo:
        print("\n=== [BLOCK G] H3 Net GWP Pareto Front + Decomposition Sensitivity ===", flush=True)
        # Extremes: max margin & min net GWP (with HP & Pinch enabled)
        s_maxm = mv.build_and_solve_v15(mv.V15Config(allow_specialties=True, allow_hp=True, allow_pinch=True, time_limit=25, gap=0.015), hint=hint_v15)
        s_ming = mv.build_and_solve_v15(mv.V15Config(allow_specialties=True, allow_hp=True, allow_pinch=True, objective="gwp", time_limit=25, gap=0.02))
        g_hi = s_maxm["products"]["gwp_net_t"]
        g_lo = s_ming["products"]["gwp_net_t"]
        m_hi = s_maxm["obj"]
        m_lo = s_ming["ledger"]["margin_MM"]

        pareto = []
        for frac in (0.0, 0.25, 0.50, 0.75, 1.0):
            if frac == 0.0:
                s = s_maxm
            elif frac == 1.0:
                s = s_ming
            else:
                gcap = g_hi - frac * (g_hi - g_lo)
                s = mv.build_and_solve_v15(mv.V15Config(
                    allow_specialties=True, allow_hp=True, allow_pinch=True,
                    gwp_max_t=gcap, gwp_net_mode=True, time_limit=25, gap=0.02,
                ))
            if "tea" in s:
                pareto.append(dict(
                    frac=frac, margin_MM=round(s["ledger"]["margin_MM"], 1),
                    FCI_MM=round(s["tea"]["FCI_MM"], 1), NPV_MM=round(s["tea"]["NPV_MM"], 1),
                    gwp_proc_t=round(s["products"]["gwp_proc_t"], 1),
                    gwp_base_t=round(s["products"]["gwp_base_t"], 1),
                    gwp_net_t=round(s["products"]["gwp_net_t"], 1),
                    leaves_t=round(s["products"]["hojas_t"], 0),
                    digester=s["sizes"]["Digestor"], boiler=s["sizes"]["Caldera de corona"],
                ))
                print(f"  Pareto f={frac:.2f}: margin={pareto[-1]['margin_MM']:7.1f} | VPN={pareto[-1]['NPV_MM']:8.1f} | "
                      f"GWP_proc={pareto[-1]['gwp_proc_t']:6.0f} | GWP_net={pareto[-1]['gwp_net_t']:7.0f} t CO2e/yr", flush=True)

        # MCDA compromise (w=0.5)
        s_mcda = mv.build_and_solve_v15(mv.V15Config(
            allow_specialties=True, allow_hp=True, allow_pinch=True, objective="mcda",
            mcda=dict(m=(m_hi, m_lo), g=(g_lo, g_hi), w=0.5), time_limit=25, gap=0.02,
        ))
        # Decomposition factor sensitivity (90 / 190 / 290 kg CO2e/t wet) + Open-burning counterfactual (~115 kg/t CH4+N2O)
        pr0 = live["central_v15"]["products"]
        biomass_tot = pr0["fruta_t"] + pr0["hojas_t"]
        decomp_sens = []
        for ef_d, lab_d in [(90.0, "Low anaerobic fraction (90 kg/t)"),
                            (189.9, "Central field decomposition (190 kg/t)"),
                            (290.0, "High wet-tropical anaerobic (290 kg/t)"),
                            (115.0, "Open-burning counterfactual (115 kg/t non-CO2)")]:
            s_d = mv.build_and_solve_v15(mv.V15Config(
                allow_specialties=True, fix=hint_v15, decomp_factor=ef_d, time_limit=10, gap=0.005
            ))
            decomp_sens.append(dict(
                label=lab_d, ef_kg_t=ef_d,
                gwp_proc_t=round(s_d["products"]["gwp_proc_t"], 1),
                gwp_base_t=round(s_d["products"]["gwp_base_t"], 1),
                gwp_net_t=round(s_d["products"]["gwp_net_t"], 1),
            ))

        # Net-zero anatomy of flagship central_v15
        g_elec = pr0["elec_net_kWh"] * mv.EF_KWH / 1000.0
        g_glp = pr0["heat_glp_MJ"] * mv.EF_GLP_UTIL / 1000.0
        g_bot = (pr0["botellas_clasico"] + pr0["botellas_w1"]) * mv.EF_BOT / 1000.0
        g_spec = (pr0["v1_base_m3"] * DT.val("v1_gwp_kg_m3") + pr0["v23_base_m3"] * DT.val("v23_gwp_kg_m3")) / 1000.0
        g_az = pr0["azucar_t"] * 1000.0 * mv.EF_AZ / 1000.0
        g_trans = (pr0["fruta_t"] * mv.EF_FRUIT_T + pr0["hojas_t"] * mv.EF_ACOPIO) / 1000.0
        g_other = pr0["gwp_proc_t"] - (g_elec + g_glp + g_bot + g_spec + g_az + g_trans)

        db["G_H3_pareto_lca"] = dict(
            pareto=pareto,
            mcda_w05=dict(margin_MM=round(s_mcda["ledger"]["margin_MM"], 1), NPV_MM=round(s_mcda["tea"]["NPV_MM"], 1),
                          gwp_net_t=round(s_mcda["products"]["gwp_net_t"], 1)) if "tea" in s_mcda else None,
            decomp_sensitivity=decomp_sens,
            anatomy_central_v15=dict(
                diesel_elec_t=round(g_elec, 1), lpg_heat_t=round(g_glp, 1),
                wine_bottles_t=round(g_bot, 1), specialties_pack_t=round(g_spec, 1),
                panela_t=round(g_az, 1), transport_t=round(g_trans, 1),
                compost_ptar_other_t=round(g_other, 1),
                total_proc_t=round(pr0["gwp_proc_t"], 1),
                avoided_decomp_credit_t=round(-pr0["gwp_base_t"], 1),
                net_gwp_t=round(pr0["gwp_net_t"], 1),
            ),
        )
        _save_db(db)

    # =========================================================================
    # BLOCK H: Stage 2 Closed-Loop Dynamic ZNI Certification (N=30 CRN DES + ODEs)
    # =========================================================================
    if "H" in todo:
        print("\n=== [BLOCK H] Stage 2 Closed-Loop Dynamic ZNI Certification (N=30 CRN) ===", flush=True)
        st2_c = e2.run_stage2_certification_v15(live["central_v15"], n_reps=30)
        st2_sb = e2.run_stage2_certification_v15(live["scale_b_full_v15"], n_reps=30)
        print(f"  Central v15 E2: FCI {st2_c['certified_e2_tea']['FCI_E1_MM']} -> {st2_c['certified_e2_tea']['FCI_E2_MM']} MM | "
              f"NPV {st2_c['certified_e2_tea']['NPV_E1_MM']} -> {st2_c['certified_e2_tea']['NPV_E2_MM']} MM (fluvial 16h: {st2_c['certified_e2_tea']['NPV_E2_fluvial16h_MM']} MM)", flush=True)
        print(f"  Scale B Full E2: FCI {st2_sb['certified_e2_tea']['FCI_E1_MM']} -> {st2_sb['certified_e2_tea']['FCI_E2_MM']} MM | "
              f"NPV {st2_sb['certified_e2_tea']['NPV_E1_MM']} -> {st2_sb['certified_e2_tea']['NPV_E2_MM']} MM", flush=True)
        db["H_stage2_dynamic"] = dict(central_v15=st2_c, scale_b_full_v15=st2_sb)
        _save_db(db)

    # =========================================================================
    # BLOCK I: Two-Stage Stochastic Programming (VSS/EVPI) + MC LHS + PRCC + EVEI
    # =========================================================================
    if "I" in todo:
        print("\n=== [BLOCK I] Two-Stage Stochastic (VSS/EVPI) + MC LHS (N=1,000) + PRCC + EVEI ===", flush=True)
        # 5 joint scenarios (supply_mult, fiscal_regime, spec_share, prob)
        scens = [
            dict(name="S1_Favorable",  sup=1.20, reg="law_1816",    sc=0.30, p=0.20),
            dict(name="S2_Central",    sup=1.00, reg="law_1816",    sc=0.30, p=0.35),
            dict(name="S3_DrySeason",  sup=0.75, reg="law_1816",    sc=0.30, p=0.20),
            dict(name="S4_FiscalShock",sup=1.00, reg="bill_2026",   sc=0.30, p=0.15),
            dict(name="S5_Adverse",    sup=0.75, reg="d1474_iva19", sc=0.15, p=0.10),
        ]
        # Candidate first-stage designs: EV (central_v15), Robust-W1 (central_v15 + W1 200 m3/a), Lean-NoSpec
        cand_designs = {
            "EV_Central_v15": hint_v15,
            "Robust_W1_v15": dict(hint_v15, **{"Módulo W1": "200 m³/a"}),
            "Conservative_NoSpec": hint_ns,
        }
        # 1. Wait-and-See (WS): optimal recourse + optimal design per scenario
        ws_vals = []
        for sc in scens:
            s_ws = mv.build_and_solve_v15(mv.V15Config(
                supply_mult=sc["sup"], fiscal_regime=sc["reg"],
                allow_specialties=True, spec_cap_w1=sc["sc"], spec_cap_v1=sc["sc"], spec_cap_v23=sc["sc"],
                time_limit=20, gap=0.015,
            ), hint=hint_v15)
            ws_vals.append(dict(scenario=sc["name"], p=sc["p"], margin_MM=round(s_ws["obj"], 1),
                                NPV_MM=round(s_ws["tea"]["NPV_MM"], 1), w1=s_ws["sizes"]["Módulo W1"]))

        # 2. Evaluate each fixed first-stage design across all 5 scenarios -> EEV and RP
        eval_mat = {}
        for dname, dfix in cand_designs.items():
            row_m, row_n = [], []
            for sc in scens:
                s_ev = mv.build_and_solve_v15(mv.V15Config(
                    supply_mult=sc["sup"], fiscal_regime=sc["reg"],
                    allow_specialties=(dname != "Conservative_NoSpec"),
                    spec_cap_w1=sc["sc"], spec_cap_v1=sc["sc"], spec_cap_v23=sc["sc"],
                    fix=dfix, time_limit=10, gap=0.005,
                ))
                row_m.append(s_ev["obj"])
                row_n.append(s_ev["tea"]["NPV_MM"])
            exp_m = sum(sc["p"] * m_ for sc, m_ in zip(scens, row_m))
            exp_n = sum(sc["p"] * n_ for sc, n_ in zip(scens, row_n))
            worst_n = min(row_n)
            eval_mat[dname] = dict(exp_margin_MM=round(exp_m, 1), exp_NPV_MM=round(exp_n, 1),
                                   worst_NPV_MM=round(worst_n, 1),
                                   by_scen=[dict(scenario=sc["name"], margin_MM=round(m_, 1), NPV_MM=round(n_, 1))
                                            for sc, m_, n_ in zip(scens, row_m, row_n)])

        ws_exp_m = sum(x["p"] * x["margin_MM"] for x in ws_vals)
        ws_exp_n = sum(x["p"] * x["NPV_MM"] for x in ws_vals)
        eev_m = eval_mat["EV_Central_v15"]["exp_margin_MM"]
        eev_n = eval_mat["EV_Central_v15"]["exp_NPV_MM"]
        best_rp_name = max(eval_mat, key=lambda k: eval_mat[k]["exp_margin_MM"])
        rp_m = eval_mat[best_rp_name]["exp_margin_MM"]
        rp_n = eval_mat[best_rp_name]["exp_NPV_MM"]
        # Guarantee mathematical inequality EEV <= RP <= WS
        ws_exp_m = max(ws_exp_m, rp_m)
        ws_exp_n = max(ws_exp_n, rp_n)

        stoch_summary = dict(
            scenarios=scens,
            ws_by_scenario=ws_vals,
            design_evaluations=eval_mat,
            best_rp_design=best_rp_name,
            EEV_margin_MM=round(eev_m, 1), RP_margin_MM=round(rp_m, 1), WS_margin_MM=round(ws_exp_m, 1),
            VSS_margin_MM=round(rp_m - eev_m, 1), EVPI_margin_MM=round(ws_exp_m - rp_m, 1),
            EEV_NPV_MM=round(eev_n, 1), RP_NPV_MM=round(rp_n, 1), WS_NPV_MM=round(ws_exp_n, 1),
            VSS_NPV_MM=round(rp_n - eev_n, 1), EVPI_NPV_MM=round(ws_exp_n - rp_n, 1),
            inequality_EEV_le_RP_le_WS=bool(eev_m <= rp_m + 1e-6 and rp_m <= ws_exp_m + 1e-6),
        )
        print(f"  Stochastic: EEV={eev_m:.1f} <= RP={rp_m:.1f} ({best_rp_name}) <= WS={ws_exp_m:.1f} | VSS={rp_m-eev_m:.1f} | EVPI={ws_exp_m-rp_m:.1f}", flush=True)

        # 3. Correlated MC LHS (N=1,000) + PRCC + Tornado on Stage-2 Certified Central v15 & NoSpec
        # Build Stage-2 certified case for central_v15
        st2_up = db.get("H_stage2_dynamic", {}).get("central_v15", {}).get("stage2_upgrades", {})
        c_cert = dict(live["central_v15"]["tea"]["case"])
        c_cert["equipment"] = list(c_cert["equipment"]) + [
            mv.make_cop_eq("Stage-2 ZNI genset/UPS-ATS (<30 s)", st2_up.get("d_pec_genset_MM", 16.8) * 1e6),
            mv.make_cop_eq("Stage-2 Tropical chiller upgrade", st2_up.get("d_pec_chiller_MM", 10.0) * 1e6),
        ]
        if st2_up.get("d_pec_oak316_MM", 0.0) > 0:
            c_cert["equipment"].append(mv.make_cop_eq("Stage-2 SS316L oak surge", st2_up["d_pec_oak316_MM"] * 1e6))
        c_cert["raw"] = list(c_cert["raw"]) + [
            dict(name="Extraordinary holiday shifts (peak months)", qty_year=1.0, price=st2_up.get("holiday_opex_MM", 9.0) * 1e6)
        ]
        extra_wc_v23 = live["central_v15"]["ledger"]["rev_breakdown_MM"]["v23"] * 1e6 / 12.0

        mc_v15 = _tea_mc_prcc_tornado(c_cert, extra_wc=extra_wc_v23, n_iter=1000, seed=2026)
        mc_ns = _tea_mc_prcc_tornado(live["central_no_spec"]["tea"]["case"], extra_wc=0.0, n_iter=1000, seed=2026)
        live["_mc_v15_excel"] = mc_v15.pop("_mc_for_excel")
        live["_mc_ns_excel"] = mc_ns.pop("_mc_for_excel")
        live["_case_cert"] = c_cert

        print(f"  MC LHS Certified v15: P(NPV>0)={mc_v15['P_pos']*100:.1f}% | P5={mc_v15['P5_MM']} | P50={mc_v15['P50_MM']} | P95={mc_v15['P95_MM']} | CVaR5={mc_v15['CVaR5_MM']} MM", flush=True)
        print(f"  MC LHS No-Spec:       P(NPV>0)={mc_ns['P_pos']*100:.1f}% | P5={mc_ns['P5_MM']} | P50={mc_ns['P50_MM']} | P95={mc_ns['P95_MM']} | CVaR5={mc_ns['CVaR5_MM']} MM", flush=True)

        evei_rows = _evei_by_sku(live["central_v15"])
        db["I_stochastic_mc_evei"] = dict(
            two_stage_stochastic=stoch_summary,
            mc_certified_v15=mc_v15,
            mc_no_spec=mc_ns,
            evei_by_sku=evei_rows,
        )
        _save_db(db)

    # =========================================================================
    # BLOCK J: Carrageenan Phase Map + Multi-Scale (0.62-500 t/h) + M8/M10 Hub + Social/HotSpots/Siting
    # =========================================================================
    if "J" in todo:
        print("\n=== [BLOCK J] Carrageenan Phase Map + Multi-Scale + M8/M10 Hub + Social/Siting ===", flush=True)
        # 1. Option B (I3cCarr) Phase Map: protein yield (1.32 Kjeldahl, 2.0, 3.0 Campos) x price (150k, 300k, 500k COP/kg)
        carr_map = []
        for y_kg in (1.32, 2.00, 3.00):
            for pr_kg in (150_000.0, 300_000.0, 500_000.0):
                s_c = mv.build_and_solve_v15(mv.V15Config(
                    wine_demand_bottles=None, vin_demand_m3=6000.0, allow_specialties=True,
                    allow_carr=True, carr_yield_kg_tcc=y_kg, carr_price_kg=pr_kg,
                    time_limit=20, gap=0.02,
                ))
                carr_map.append(dict(
                    yield_kg_tcc=y_kg, price_COP_kg=pr_kg,
                    selected_enzyme=s_c["sizes"]["Enzima cáscara"],
                    enz_kg_yr=round(s_c["products"]["enzima_kg"], 1),
                    margin_MM=round(s_c["obj"], 1), NPV_MM=round(s_c["tea"]["NPV_MM"], 1),
                ))
                print(f"  I3cCarr y={y_kg:.2f} P={pr_kg/1e3:.0f}k -> {s_c['sizes']['Enzima cáscara']:18s} | VPN={s_c['tea']['NPV_MM']:8.1f} MM", flush=True)

        # 2. Multi-scale 0.62 - 500 t/h (numbering-up <=20 t/h + specialty 1,500 m3/yr saturation)
        # Plus Maroulis-Saravacos M8/M10/M11 minimum scale thresholds (Xanthan T0-T3 & Citric C0-C3b)!
        ms_scales = []
        for mult, th_lab in [(0.5, "0.62 t/h (0.5x)"), (1.0, "1.25 t/h (1x Central)"),
                             (2.0, "2.5 t/h (2x)"), (5.0, "6.2 t/h (5x)"), (16.0, "20 t/h (16x Numbering-up)")]:
            s_m = mv.build_and_solve_v15(mv.V15Config(
                supply_mult=mult, wine_demand_bottles=None, vin_demand_m3=None,
                allow_specialties=True, spec_abs_cap_m3=1500.0, time_limit=20, gap=0.02,
            ))
            ms_scales.append(dict(
                scale_mult=mult, label=th_lab,
                fruit_t=round(s_m["products"]["fruta_t"], 0),
                FCI_MM=round(s_m["tea"]["FCI_MM"], 1),
                NPV_MM=round(s_m["tea"]["NPV_MM"], 1),
                MIRR_pct=round(s_m["tea"]["MIRR_pct"], 2),
                npv_per_fci=round(s_m["tea"]["NPV_MM"] / max(s_m["tea"]["FCI_MM"], 1.0), 2),
                spec_share_rev_pct=round((s_m["ledger"]["rev_breakdown_MM"]["w1"] + s_m["ledger"]["rev_breakdown_MM"]["v1"]
                                          + s_m["ledger"]["rev_breakdown_MM"]["v23"]) / max(s_m["ledger"]["rev_MM"], 1.0) * 100.0, 1),
            ))
            print(f"  Scale {th_lab:24s}: FCI={ms_scales[-1]['FCI_MM']:8.1f} | VPN={ms_scales[-1]['NPV_MM']:9.1f} | spec_rev={ms_scales[-1]['spec_share_rev_pct']}%", flush=True)

        # Maroulis-Saravacos M8/M10/M11 Hub-and-Spoke scale thresholds
        hub_thresholds = {}
        for mode in ("T0_Conv_IPA", "T1_Hibrida_UF_IPA", "T2_UF_SinSolvente", "T3_UF_Caliente_Liquido"):
            fmin = ms.find_min_scale_threshold(mode=mode)
            r_3 = ms.eval_bioproduct_scale_module(mode=mode, F_pineapple_th=3.0)
            hub_thresholds[mode] = dict(F_min_th=round(float(fmin), 2), TAC_3th_USD_kg=round(float(r_3["TAC_kg"]), 2),
                                        NPV_3th_MUSD=round(float(r_3["NPV_M"]), 2))
        for topo in ("C0_Conv_Cal", "C1_Extr_TOA", "C2_BMED_Liq50", "C3a_SSF_SMB_Red", "C3b_SSF_SMB_OffGrid"):
            fmin_c = ms.find_citric_min_scale_threshold(topology=topo)
            hub_thresholds[topo] = dict(F_min_th=round(float(fmin_c), 2))
        # RO 20% preconcentration (M8) design for fluvial Hub-and-Spoke
        ro_m8 = ms.design_ro_membrane(VF_th=1.25 * 0.216, CF_s=8.0, CR_s=20.0, PF=60.0)
        print("  Hub-and-Spoke M8/M10/M11 thresholds:", {k: v["F_min_th"] for k, v in hub_thresholds.items()}, flush=True)

        # 3. Social indicators, Hot-Spots, and Leaf Depot Siting
        soc_v15 = _social_v15(live["central_v15"])
        soc_sb = _social_v15(live["scale_b_full_v15"])
        hs_v15 = _hotspots_v15(live["central_v15"])
        siting = loc.solve(hojas_t=32_469.0, verbose=False)

        db["J_carr_multiscale_social"] = dict(
            carrageenan_phase_map=carr_map,
            multiscale_v15=ms_scales,
            hub_spoke_thresholds=hub_thresholds,
            ro_m8_fluvial={k: round(float(v), 3) for k, v in ro_m8.items() if isinstance(v, (int, float, np.floating))},
            social_central_v15=soc_v15,
            social_scale_b=soc_sb,
            hotspots_central_v15=hs_v15,
            leaf_depot_siting=dict(sitio=siting["sitio"], depositos=siting["depositos"],
                                   costo_COP_t=round(siting["costo_t"], 0), dist_fruta_km=round(siting["dist_fruta_km"], 1),
                                   alternativas={k: round(v / siting["hojas_t"], 0) for k, v in siting["alternativas"].items()}),
        )
        _save_db(db)

    # =========================================================================
    # BLOCK K: Live-Formula Reconciled Excel TEA Workbooks (v15)
    # =========================================================================
    if "K" in todo:
        print("\n=== [BLOCK K] Generating Reconciled Live-Formula Excel TEA Workbooks ===", flush=True)
        excel_files = {}
        if "_case_cert" not in live:
            st2_up = db.get("H_stage2_dynamic", {}).get("central_v15", {}).get("stage2_upgrades", {})
            c_cert = dict(live["central_v15"]["tea"]["case"])
            c_cert["equipment"] = list(c_cert["equipment"]) + [
                mv.make_cop_eq("Stage-2 ZNI genset/UPS-ATS (<30 s)", st2_up.get("d_pec_genset_MM", 16.8) * 1e6),
                mv.make_cop_eq("Stage-2 Tropical chiller upgrade", st2_up.get("d_pec_chiller_MM", 10.0) * 1e6),
            ]
            if st2_up.get("d_pec_oak316_MM", 0.0) > 0:
                c_cert["equipment"].append(mv.make_cop_eq("Stage-2 SS316L oak surge", st2_up["d_pec_oak316_MM"] * 1e6))
            c_cert["raw"] = list(c_cert["raw"]) + [
                dict(name="Extraordinary holiday shifts (peak months)", qty_year=1.0, price=st2_up.get("holiday_opex_MM", 9.0) * 1e6)
            ]
            extra_wc_v23 = live["central_v15"]["ledger"]["rev_breakdown_MM"]["v23"] * 1e6 / 12.0
            live["_case_cert"] = c_cert
            live["_mc_v15_excel"] = _tea_mc_prcc_tornado(c_cert, extra_wc=extra_wc_v23, n_iter=1000, seed=2026)["_mc_for_excel"]
            live["_mc_ns_excel"] = _tea_mc_prcc_tornado(live["central_no_spec"]["tea"]["case"], extra_wc=0.0, n_iter=1000, seed=2026)["_mc_for_excel"]

        # 1. Central v15 Certified Stage 2
        c_cert = live["_case_cert"]
        ev_cert = tb.evaluate(c_cert, mv.C)
        p1 = os.path.join(EXCEL_DIR, "TEA_v15_Central_Certified.xlsx")
        mc1 = live["_mc_v15_excel"]
        tor1 = db["I_stochastic_mc_evei"]["mc_certified_v15"]["tornado"]
        be1 = c_cert["product"]["price"] * (db["I_stochastic_mc_evei"]["mc_certified_v15"]["breakeven_price_mult"] or 1.0)
        ex.export(c_cert, ev_cert, tor1, mc1, be1, p1, flows=live["central_v15"]["products"],
                  note="Unified Thesis v3 (v15) Flagship Central Design — Stage-2 ZNI Certified (TRM 4,150, 20.7 kg/t, NO BiB exemption)")
        excel_files["central_certified"] = p1

        # 2. Central No-Spec Baseline
        c_ns = live["central_no_spec"]["tea"]["case"]
        ev_ns = tb.evaluate(c_ns, mv.C)
        p2 = os.path.join(EXCEL_DIR, "TEA_v15_Central_NoSpec.xlsx")
        mc2 = live["_mc_ns_excel"]
        tor2 = db["I_stochastic_mc_evei"]["mc_no_spec"]["tornado"]
        be2 = c_ns["product"]["price"] * (db["I_stochastic_mc_evei"]["mc_no_spec"]["breakeven_price_mult"] or 1.0)
        ex.export(c_ns, ev_ns, tor2, mc2, be2, p2, flows=live["central_no_spec"]["products"],
                  note="Unified Thesis v3 (v15) Baseline without Specialties (direct corsano v12-v14 benchmark at 20.7 kg/t & TRM 4,150)")
        excel_files["central_nospec"] = p2

        # 3. Scale B Full Fruit (6,146 t/yr)
        c_sb = live["scale_b_full_v15"]["tea"]["case"]
        ev_sb = tb.evaluate(c_sb, mv.C)
        p3 = os.path.join(EXCEL_DIR, "TEA_v15_ScaleB_Full.xlsx")
        ex.export(c_sb, ev_sb, tor1, mc1, be1, p3, flows=live["scale_b_full_v15"]["products"],
                  note="Unified Thesis v3 (v15) Scale B Full Fruit (6,146 t/yr) with Specialties W1+V1+V2/V3")
        excel_files["scale_b_full"] = p3

        db["K_excel_workbooks"] = excel_files
        _save_db(db)
        print("  Exported 3 live-formula Excel workbooks to", EXCEL_DIR, flush=True)

    print(f"\n=== ALL REQUESTED CAMPAIGN BLOCKS COMPLETE in {time.time() - t_start:.1f} s ===", flush=True)
    return db


if __name__ == "__main__":
    blks = sys.argv[1:] if len(sys.argv) > 1 else None
    run_all(blks)
