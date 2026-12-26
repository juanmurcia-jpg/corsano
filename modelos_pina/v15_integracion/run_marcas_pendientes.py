"""
run_marcas_pendientes.py — Corridas para cerrar las marcas ⟦PENDING⟧ que quedaron tras los PR #1–#7 (dic. 2026)
==============================================================================================================
Fases (cada una guarda una pieza en V15_MP_PIECES y 'merge' las lleva a cifras_v15.json["W_marcas_pendientes"]):
  h3c      Frente margen–GWP neto de H3 re-optimizado con la línea base corregida del ACV (M9): crédito de
           descomposición evitada solo para la fruta de rechazo (25 % de la oferta 2022 = 1 536,5 t) y las hojas.
           Extremos (máximo margen = caso base; mínimo GWP neto) y tres puntos ε, con cota dual y brecha.
  explo    Escenario exploratorio de especialidades re-optimizado con el impuesto corregido (Ec. 3.34).
  supply   Barrido de escala de oferta del caso base (multiplicador de la oferta de fruta).
  gourmet  Barrido de topes gourmet por SKU del escenario exploratorio con el impuesto corregido.
Uso: python run_marcas_pendientes.py FASE [FASE ...]
"""
import os, sys, json, time, copy, math
import multiprocessing

# Worker processes are spawned, not forked: a HiGHS solve in this process (a single job runs here) starts HiGHS's
# thread pool, and a worker forked after it never returns from h.run(), not even at its time limit.
Pool = multiprocessing.get_context("spawn").Pool

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
for p in (HERE, PARENT):
    if p not in sys.path:
        sys.path.insert(0, p)

import milp_v15 as mv
import run_hipotesis_caso_base as RH
import etapa2_dinamica_v15 as e2

OUT_JSON = os.path.join(PARENT, "results", "v15", "cifras_v15.json")
PIECES = os.environ.get("V15_MP_PIECES", os.path.join(PARENT, "results", "v15", "_mp_pieces"))
KEY = "W_marcas_pendientes"
NPROC = int(os.environ.get("V15_MP_PROCS", "2"))
CHOCO_2022_T = 6146.0
REJ_LO = 0.25
CRED_CAP = REJ_LO * CHOCO_2022_T            # 1 536,5 t de fruta de rechazo con crédito de descomposición


def _db():
    return json.load(open(OUT_JSON, encoding="utf-8"))


def save_piece(name, obj):
    os.makedirs(PIECES, exist_ok=True)
    json.dump(obj, open(os.path.join(PIECES, name + ".json"), "w", encoding="utf-8"), indent=1, default=float,
              ensure_ascii=False)


def load_piece(name):
    p = os.path.join(PIECES, name + ".json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def _job(job):
    """Una corrida libre o fija. job = (nombre, cfg_dict, hint, tiempo)."""
    name, cfgd, hint, tl = job
    cache = os.path.join(PIECES, "jobs", name + ".json")
    if os.path.exists(cache):
        rec = json.load(open(cache, encoding="utf-8"))
        print(f"  {name}: cached ({rec.get('status')}, gap {rec.get('gap_pct')} %)", flush=True)
        return name, rec
    t0 = time.time()
    fruit = cfgd.pop("_fruit", 400.0)
    RH._set_fruit(fruit)
    try:
        c = dict(cfgd, time_limit=tl)
        r = mv.build_and_solve_v15(mv.V15Config(**c), hint=hint)
    finally:
        RH._set_fruit(400.0)
    rec = RH._row(r, RH._base())
    if rec.get("feasible"):
        rec["design"] = RH._design(r)
        pr = r["products"]
        rec["products"] = {k: (round(v, 3) if isinstance(v, (int, float)) else v) for k, v in pr.items()}
        rec["tea_full"] = {k: v for k, v in r["tea"].items() if k != "case"}
        rec["fiscal"] = r.get("fiscal")
    rec["time_limit_s"] = tl
    rec["elapsed_s"] = round(time.time() - t0, 1)
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    json.dump(rec, open(cache, "w", encoding="utf-8"), indent=1, default=float, ensure_ascii=False)
    print(f"  {name}: {rec.get('status')} margin={rec.get('margin_MM')} dual={rec.get('dual_MM')} gap={rec.get('gap_pct')}% "
          f"NPV={rec.get('NPV_MM')} GWPnet={rec.get('gwp_net_t')} ({rec['elapsed_s']} s)", flush=True)
    return name, rec


def run(jobs, nproc=None):
    nproc = nproc or NPROC
    if nproc <= 1 or len(jobs) == 1:
        return dict(_job(j) for j in jobs)
    with Pool(nproc) as pool:
        return dict(pool.map(_job, jobs, chunksize=1))


def base_cfg(**kw):
    c = dict(RH._base()["cfg"])
    c.update(fix=None, gap=0.005, solver="highs")
    c.update(kw)
    return c


# ---- H3 con línea base corregida ----------------------------------------------------------------------------------
def phase_h3c():
    S_EXT = float(os.environ.get("V15_MP_EXT_S", "900"))
    S_EPS = float(os.environ.get("V15_MP_EPS_S", "1500"))
    base = RH._base()
    hint_b = RH._design(base)
    common = dict(allow_hp=True, allow_pinch=True, credit_fruit_cap_t=CRED_CAP, gwp_net_mode=True)
    # El máximo margen no depende de la línea base (el objetivo es el margen y no hay tope de GWP): es el punto
    # max_margin de U_hipotesis_caso_base.H3 (mismo modelo, bomba de calor y red Pinch permitidas), re-puntuado.
    mm = dict(_db()["U_hipotesis_caso_base"]["H3"]["front"][0])
    mm.pop("frac", None)
    cred = min(mm["fruit_t"], CRED_CAP) + mm["leaves_t"]
    mm["gwp_base_t"] = round(base["cfg"]["decomp_factor"] / 1000.0 * cred, 1)
    mm["gwp_net_t"] = round(mm["gwp_proc_t"] - mm["gwp_base_t"], 1)
    mm["note"] = "punto max_margin de U.H3 re-puntuado con la línea base corregida (el diseño no cambia)"
    ext = dict(h3c_max_margin=mm)
    ext.update(run([("h3c_min_gwp", base_cfg(objective="gwp", **common), hint_b, S_EXT)]))
    g_hi, g_lo = ext["h3c_max_margin"]["gwp_net_t"], ext["h3c_min_gwp"]["gwp_net_t"]
    hint_g = ext["h3c_min_gwp"]["design"]
    fr = (0.25, 0.50, 0.75)
    jobs = [(f"h3c_eps_{int(f*100)}", base_cfg(gwp_max_t=g_hi - f * (g_hi - g_lo), **common), hint_g, S_EPS) for f in fr]
    res = run(jobs)
    front = [dict(frac=0.0, **ext["h3c_max_margin"])]
    front += [dict(frac=f, gwp_cap_t=round(g_hi - f * (g_hi - g_lo), 1), **res[f"h3c_eps_{int(f*100)}"]) for f in fr]
    front.append(dict(frac=1.0, **ext["h3c_min_gwp"]))
    crf = 0.10 / (1 - 1.10 ** -10)
    seg = []
    for a, b in zip(front[:-1], front[1:]):
        if not (a.get("feasible") and b.get("feasible")):
            continue
        dg = a["gwp_net_t"] - b["gwp_net_t"]
        if dg <= 1e-6:
            continue
        # Cotas del costo marginal de abatimiento con la cota dual del margen: el margen verdadero del punto b está
        # entre su incumbente y su cota dual, y el de a también; el costo está entre (a_inc - b_dual) y (a_dual - b_inc).
        lo = (a["ledger_margin_MM"] - b["dual_MM"]) * 1e6 / dg
        hi = (a["dual_MM"] - b["ledger_margin_MM"]) * 1e6 / dg
        seg.append(dict(frm=a["frac"], to=b["frac"], abated_t=round(dg, 1),
                        mac_margin_COP_t=round((a["ledger_margin_MM"] - b["ledger_margin_MM"]) * 1e6 / dg, 0),
                        mac_lo_COP_t=round(max(lo, 0.0), 0), mac_hi_COP_t=round(hi, 0),
                        mac_npv_COP_t=round((a["NPV_MM"] - b["NPV_MM"]) * crf * 1e6 / dg, 0),
                        gap_pct_max=max(a["gap_pct"], b["gap_pct"])))
    save_piece("h3c", dict(credit_fruit_cap_t=CRED_CAP, front=front, segments=seg, crf=round(crf, 5),
                           time_limit_s=dict(extremes=S_EXT, eps=S_EPS)))


# ---- Escenario exploratorio con el impuesto corregido --------------------------------------------------------------
def phase_explo():
    S = float(os.environ.get("V15_MP_EXPLO_S", "1200"))
    db = _db()
    ex = db["A_core"]["central_v15"]
    c = dict(ex["cfg"]); c.update(fix=None, gap=0.005, solver="highs")
    hint = dict(ex["sizes"], turno3=ex["turno3"])
    res = run([("explo_central", c, hint, S)], nproc=1)
    save_piece("explo", dict(central=res["explo_central"], earlier=dict(margin_MM=round(ex["obj"], 2),
                             gap_pct=round(100 * ex["gap"], 3), NPV_MM=ex["tea"]["NPV_MM"], FCI_MM=ex["tea"]["FCI_MM"],
                             MIRR_pct=ex["tea"]["MIRR_pct"])))


# ---- Barrido de escala de oferta del caso base ----------------------------------------------------------------------
def phase_supply():
    S = float(os.environ.get("V15_MP_SUP_S", "600"))
    base = RH._base(); hint_b = RH._design(base)
    mults = (0.25, 0.50, 0.75, 1.25)
    res = run([(f"supply_{int(m*100)}", base_cfg(supply_mult=m), hint_b, S) for m in mults])
    rows = [dict(supply_mult=m, **res[f"supply_{int(m*100)}"]) for m in mults]
    save_piece("supply", dict(rows=rows, time_limit_s=S))


# ---- Topes gourmet del escenario exploratorio ----------------------------------------------------------------------
def phase_gourmet():
    S = float(os.environ.get("V15_MP_GOUR_S", "900"))
    db = _db()
    ex = db["A_core"]["central_v15"]
    c0 = dict(ex["cfg"]); c0.update(fix=None, gap=0.005, solver="highs")
    hint = dict(ex["sizes"], turno3=ex["turno3"])
    caps = (0.0, 100.0, 250.0, 500.0, 1000.0)
    res = run([(f"gourmet_{int(cp)}", dict(c0, spec_abs_cap_m3=cp), hint, S) for cp in caps])
    save_piece("gourmet", dict(rows=[dict(cap_m3=cp, **res[f"gourmet_{int(cp)}"]) for cp in caps], time_limit_s=S))


def phase_merge():
    db = _db()
    W = db.get(KEY, {})
    for nm in ("h3c", "explo", "supply", "gourmet", "post", "kin"):
        pc = load_piece(nm)
        if pc is not None:
            W[nm] = pc
    db[KEY] = W
    json.dump(db, open(OUT_JSON, "w", encoding="utf-8"), indent=2, default=float, ensure_ascii=False)
    print("merged:", list(W))



# ---- Post-proceso sin optimización libre: caso base con el diseño fijo ---------------------------------------------
def _fixed_base(**over):
    """Despacho re-optimizado con el diseño del caso base fijo (devuelve la solución completa con el caso TEA)."""
    b = RH._base()
    return RH._solve(over=over, fix=RH._design(b))


def _zomac(case, revenue):
    import datos as DT
    import tea_burk as tb
    uvt = revenue / DT.val("uvt_2026")
    size = ("micro o pequeña" if uvt <= DT.val("tope_uvt_pequena") else
            ("mediana" if uvt <= DT.val("tope_uvt_mediana") else "grande"))
    N = tb.COMMON["anios"]; y0 = int(DT.val("anio_arranque")) - 1; g = DT.val("renta_general")
    rates = lambda pr: [g * (DT.val("zomac_mipyme_prorroga") if (pr and size != "grande" and y0 + t <= 2033) else 1.0)
                        for t in range(N + 1)]
    ev0 = tb.evaluate(dict(case, renta_years=rates(False)))
    ev1 = tb.evaluate(dict(case, renta_years=rates(True)))
    return dict(size_class=size, revenue_UVT=round(uvt, 0), start_year=y0 + 1,
                years_reduced=[y0 + t for t in range(N + 1) if (size != "grande" and y0 + t <= 2033 and t >= 1)],
                NPV_law_MM=round(ev0["NPV"] / 1e6, 1), NPV_extension_MM=round(ev1["NPV"] / 1e6, 1),
                dNPV_MM=round((ev1["NPV"] - ev0["NPV"]) / 1e6, 1),
                MIRR_law_pct=round(ev0["MIRR"] * 100, 2), MIRR_extension_pct=round(ev1["MIRR"] * 100, 2),
                rate_extension=DT.val("zomac_mipyme_prorroga"))


def _lca_contrib(r):
    """Contribución al GWP de proceso por fuente, con los factores del MILP (milp_v15); el resto es la descomposición
    de residuos que la planta no aprovecha (corona y corazón no quemados, lías, cáscara a compost)."""
    import datos as DT
    pr = r["products"]
    parts = dict(
        electricity=mv.EF_KWH * pr["elec_net_kWh"],
        lpg_heat=mv.EF_GLP_UTIL * pr["heat_glp_MJ"],
        biomass_boiler=mv.EF_BIO_FUEL * pr["heat_boiler_MJ"],
        fruit_transport=mv.EF_FRUIT_T * pr["fruta_t"],
        panela=mv.EF_AZ * 1000.0 * pr["azucar_t"],
        bottles=mv.EF_BOT * pr["botellas_clasico"],
        effluent=mv.EF_PTAR_M3 * DT.val("frac_efluente") * pr["water_t"],
    )
    parts = {k: v / 1000.0 for k, v in parts.items()}
    tot = pr["gwp_proc_t"]
    parts["residue_decomposition_rest"] = tot - sum(parts.values())
    return dict(total_t=round(tot, 1), parts_t={k: round(v, 1) for k, v in parts.items()},
                share_pct={k: round(100 * v / tot, 1) for k, v in parts.items()},
                EF=dict(kWh=round(mv.EF_KWH, 4), lpg_MJ=round(mv.EF_GLP_UTIL, 4), bio_MJ=round(mv.EF_BIO_FUEL, 5),
                        fruit_t=round(mv.EF_FRUIT_T, 2), bottle=mv.EF_BOT))


def phase_post():
    import run_v15_campaign as RC
    out = {}
    r = _fixed_base()
    base = RH._base()
    out["fixed_base"] = dict(margin_MM=round(r["obj"], 1), NPV_MM=round(r["tea"]["NPV_MM"], 1),
                             gwp_proc_t=round(r["products"]["gwp_proc_t"], 1))
    out["hotspots_base"] = RC._hotspots_v15(r)
    out["social_base"] = RC._social_v15(r)
    out["evei_base"] = RC._evei_by_sku(r)
    case = r["tea"]["case"]
    import tea_burk as tb
    out["zomac_base"] = _zomac(case, tb.evaluate(case)["revenue"])
    out["lca_contrib_base"] = _lca_contrib(r)
    # Mapa precio del vino x precio del vinagre (diseño fijo, despacho re-optimizado)
    grid = []
    for pvp in (12000.0, 14000.0, 16000.0, 18000.0, 20000.0):
        for vin in (1400.0, 1800.0, 2200.0, 2600.0, 3000.0):
            c = dict(base["cfg"]); c.update(fix=RH._design(base), time_limit=90, gap=0.001, solver="highs",
                                             wine_pvp_bot=pvp, vin_price_L=vin)
            s = mv.build_and_solve_v15(mv.V15Config(**c))
            ok = "tea" in s
            grid.append(dict(wine_pvp=pvp, vin_price=vin, status=s.get("status"),
                             NPV_MM=round(s["tea"]["NPV_MM"], 1) if ok else None,
                             margin_MM=round(s["obj"], 1) if ok else None,
                             wine_m3=round(s["products"]["vino_bot_m3"], 1) if ok else None,
                             vinegar_m3=round(s["products"]["vinagre_granel_m3"], 1) if ok else None))
            print("  map", pvp, vin, grid[-1]["NPV_MM"], flush=True)
    out["price_map_base"] = grid
    # Sensibilidad del factor de descomposición con la línea base corregida (diseño fijo)
    save_piece("post", out)
    print(json.dumps({k: v for k, v in out.items() if k not in ("price_map_base",)}, indent=1, default=float,
                     ensure_ascii=False)[:4000])


# ---- Capital del grupo electrógeno mayor (Etapa 2) -----------------------------------------------------------------
GENSET_KW = 115.0
GENSET_USD_KW = (447.0, 800.0)   # NREL/TP-6A50-72509 (Ericson y Olis, 2019): 447 USD/kW (calculadora Generac, 500 kW,
                                 # Tier 4) y 800 USD/kW (caso base del informe); Lazard 2017: 500-800 USD/kW, 250-1000 kW


def genset_cost(case, kw=None):
    import tea_burk as tb
    kw = kw or GENSET_KW
    e0 = tb.evaluate(case, mv.C)
    out = dict(kw=kw, source="NREL/TP-6A50-72509 (Ericson & Olis, 2019)", rows=[])
    for usd_kw in GENSET_USD_KW:
        inst = kw * usd_kw * mv.C["TRM"]
        c = dict(case)
        c["equipment"] = list(case["equipment"]) + [mv.make_cop_eq(f"Dedicated {kw:.0f} kW diesel genset (installed)", inst / mv.LANG)]
        e = tb.evaluate(c, mv.C)
        out["rows"].append(dict(usd_kw=usd_kw, installed_MM=round(inst / 1e6, 1), dFCI_MM=round((e["FCI"] - e0["FCI"]) / 1e6, 1),
                                dNPV_MM=round((e["NPV"] - e0["NPV"]) / 1e6, 1)))
    return out


def _rating(h):
    """Potencia mínima del grupo: P95 del DES con regla fuera de pico y tránsito fluvial, redondeada a 5 kW."""
    import math as _m
    return 5.0 * _m.ceil(max(r["peak_kw_p95"] for r in h["des_peak_may"][1:]) / 5.0)


def phase_genset():
    db = _db()
    r = _fixed_base()
    pc = load_piece("post") or {}
    pc["genset_base"] = genset_cost(r["tea"]["case"], _rating(db["H_stage2_dynamic"]["central_no_spec"]))
    _, _, _, sx = _explo_sol()
    pc["genset_explo"] = genset_cost(sx["tea"]["case"], _rating(db["H_stage2_dynamic"]["central_v15"]))
    save_piece("post", pc)
    print(pc["genset_base"], pc["genset_explo"])


# ---- Acople cinética -> planta: banda no identificable de tiempos de proceso (v14, prueba U) ----------------------
def _kin_job(arg):
    name, f, free_s = arg
    T0p, T0c = 12.5 + 2.5, mv.DT.val("t_proc_jugo_cascara")
    mv.T_PROC, mv.T_PEEL = T0p * f, T0c * f
    try:
        base = RH._base()
        fx = _job((name + "_fixed", base_cfg(fix=RH._design(base), gap=0.001), None, 90))[1]
        fr = _job((name + "_free", base_cfg(), RH._design(base), free_s))[1]
    finally:
        mv.T_PROC, mv.T_PEEL = T0p, T0c
    return name, dict(f=f, fixed=fx, free=fr)


def phase_kin():
    import json as _j
    S = float(os.environ.get("V15_MP_KIN_S", "600"))
    U = _j.load(open(os.path.join(PARENT, "results", "v14", "U.json"), encoding="utf-8"))["band"]
    args = [("kin_fast", U["f_min"], S), ("kin_slow", U["f_max"], S)]
    with Pool(2) as pool:
        res = dict(pool.map(_kin_job, args, chunksize=1))
    save_piece("kin", dict(f_min=U["f_min"], f_max=U["f_max"], rows=res, time_limit_s=S,
                           note="T_PROC (pulpa) y T_PEEL (cáscara) multiplicados por f; banda de multiescala_v14 (prueba U)"))


# ---- Escenario exploratorio con el impuesto corregido: post-proceso completo ----------------------------------------
def _explo_sol():
    db = _db()
    ex = db["A_core"]["central_v15"]
    new = load_piece("explo")["central"]
    c = dict(ex["cfg"]); c.update(fix=dict(new["design"]), time_limit=60, gap=0.0005, solver="highs")
    sol = mv.build_and_solve_v15(mv.V15Config(**c))
    return db, ex, new, sol


def _stress_rows(sol_in, st2):
    import run_revisor2_v4_campaign as R4
    import tea_burk as tb
    up = st2["stage2_upgrades"]
    case_e2 = copy.deepcopy(sol_in["tea"]["case"])
    case_e2["equipment"] = list(case_e2["equipment"]) + [
        mv.make_cop_eq("Stage-2 ZNI genset/UPS-ATS (<30 s)", up["d_pec_genset_MM"] * 1e6),
        mv.make_cop_eq("Stage-2 Tropical chiller (7.5 C)", up["d_pec_chiller_MM"] * 1e6),
    ]
    if up["d_pec_oak316_MM"] > 0:
        case_e2["equipment"].append(mv.make_cop_eq("Stage-2 SS316L oak surge", up["d_pec_oak316_MM"] * 1e6))
    case_e2["raw"] = list(case_e2["raw"]) + [
        dict(name="Extraordinary holiday shifts (Art. 179 CST)", qty_year=1.0, price=up["holiday_opex_MM"] * 1e6)]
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
        irr_v = R4._std_irr(cfs) * 100.0
        m_r = R4._fixed_reinv_mirr(cfs, finance_rate=r_rate, reinv_rate=0.10) * 100.0
        m_10 = R4._fixed_reinv_mirr(cfs, finance_rate=0.10, reinv_rate=0.10) * 100.0
        rows.append(dict(
            scenario=label, wacc_real_pct=round(r_rate * 100, 1), wc_days=int(wc_mo * 30),
            WC_total_MM=round((ev["WC"] + extra_wc) / 1e6, 1),
            NPV_E2_MM=round((ev["NPV"] - wc_disc) / 1e6, 1),
            IRR_pct=round(irr_v, 2) if math.isfinite(irr_v) else None,
            MIRR_reinv10_pct=round(m_r, 2) if math.isfinite(m_r) else None,
            MIRR_fin10_reinv10_pct=round(m_10, 2) if math.isfinite(m_10) else None,
        ))
    return rows


def phase_explo_post():
    import run_v15_campaign as RC
    db, ex, new, sol = _explo_sol()
    print(f"  explo fijo: obj={sol['obj']:.2f} NPV={sol['tea']['NPV_MM']:.1f}", flush=True)
    st2 = e2.run_stage2_certification_v15(sol, n_reps=30)
    up = st2["stage2_upgrades"]
    c_cert = dict(sol["tea"]["case"])
    c_cert["equipment"] = list(c_cert["equipment"]) + [
        mv.make_cop_eq("Stage-2 ZNI genset/UPS-ATS (<30 s)", up.get("d_pec_genset_MM", 16.8) * 1e6),
        mv.make_cop_eq("Stage-2 Tropical chiller upgrade", up.get("d_pec_chiller_MM", 10.0) * 1e6)]
    if up.get("d_pec_oak316_MM", 0.0) > 0:
        c_cert["equipment"].append(mv.make_cop_eq("Stage-2 SS316L oak surge", up["d_pec_oak316_MM"] * 1e6))
    c_cert["raw"] = list(c_cert["raw"]) + [
        dict(name="Extraordinary holiday shifts (peak months)", qty_year=1.0, price=up.get("holiday_opex_MM", 9.0) * 1e6)]
    extra_wc = sol["ledger"]["rev_breakdown_MM"]["v23"] * 1e6 / 12.0
    mc = RC._tea_mc_prcc_tornado(c_cert, extra_wc=extra_wc, n_iter=1000, seed=2026)
    mc.pop("_mc_for_excel", None)
    st = RC._strip(sol)
    st["gap"] = new["gap_pct"] / 100.0
    st["dual_bound"] = new["dual_MM"]
    out = dict(
        A_central_v15=st, H_stage2=st2, mc_certified_v15=mc,
        evei_by_sku=RC._evei_by_sku(sol), social=RC._social_v15(sol), hotspots=RC._hotspots_v15(sol),
        stress=_stress_rows(sol, st2), earlier=load_piece("explo")["earlier"],
    )
    save_piece("explo_post", out)
    print(f"  E2 NPV={st2['certified_e2_tea']['NPV_E2_MM']} MIRR={st2['certified_e2_tea']['MIRR_E2_pct']} | "
          f"P(NPV>0)={mc['P_pos']*100:.1f}%", flush=True)


def phase_apply_explo():
    """Escribe el escenario exploratorio recalculado con la Ec. 3.34 en los bloques que lee el generador."""
    db = _db()
    P = load_piece("explo_post")
    new = load_piece("explo")["central"]
    a = P["A_central_v15"]
    a["cfg"] = dict(db["A_core"]["central_v15"]["cfg"])
    a["elapsed"] = new["elapsed_s"]
    db["A_core"]["central_v15"] = a
    old_h = db["H_stage2_dynamic"]["central_v15"]
    h = dict(P["H_stage2"])
    if "anoxic_sweep" in old_h:          # barrido de cortes: física del acetificador, no depende del impuesto
        h["anoxic_sweep"] = old_h["anoxic_sweep"]
    db["H_stage2_dynamic"]["central_v15"] = h
    db["I_stochastic_mc_evei"]["mc_certified_v15"] = P["mc_certified_v15"]
    db["I_stochastic_mc_evei"]["evei_by_sku"] = P["evei_by_sku"]
    db["J_carr_multiscale_social"]["social_central_v15"] = P["social"]
    db["J_carr_multiscale_social"]["hotspots_central_v15"] = P["hotspots"]
    db["N_revisor2_v4_campaign"]["N5_mirr_and_des_conv"]["stress_exploratory_spec"] = P["stress"]
    W = db.setdefault(KEY, {})
    W["explo_applied"] = dict(excise="Eq. 3.34 (4,220 COP/bottle)", gap_pct=new["gap_pct"],
                              earlier=P["earlier"])
    json.dump(db, open(OUT_JSON, "w", encoding="utf-8"), indent=2, default=float, ensure_ascii=False)
    print("exploratorio aplicado:", round(a["obj"], 1), round(a["tea"]["NPV_MM"], 1))


def phase_bridge_explo():
    """Puente privado -> social (M10) aplicado al diseño exploratorio recalculado con la Ec. 3.34."""
    import puente_social_acv as PS
    db = _db()
    d2 = copy.deepcopy(db)
    d2["A_core"]["central_no_spec"] = db["A_core"]["central_v15"]
    m = PS.build(d2)["M10_puente_social"]
    keep = ("Bridge, excise as a transfer", "Bridge, excise kept as a social cost", "Recommended, carbon at 0 ",
            "Recommended, carbon at 500", "Recommended, wine valued at the import RPC")
    pc = load_piece("post") or {}
    pc["social_bridge_explo"] = dict(
        npv_private_MM=m["npv_privado_TEA_MM"], replica_error_MM=m["replica_error_MM"],
        excise_MM=m["excise_MM_anio"], carbon_MM=m["carbono_MM_anio"], steps=m["pasos"],
        variants=[v for v in m["variantes"] if v["variant"].startswith(keep)])
    save_piece("post", pc)
    print(pc["social_bridge_explo"]["variants"])


if __name__ == "__main__":
    for ph in sys.argv[1:]:
        globals()["phase_" + ph]()
