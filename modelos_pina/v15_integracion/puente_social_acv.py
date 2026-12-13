"""
puente_social_acv.py — Observaciones mayores M4, M9 y M10 del informe de jurado sobre la v3 (dic. 2026)
=======================================================================================================
Sin solver: re-evalúa el caso base primario (A_core.central_no_spec) ya resuelto y escribe el bloque
V_alcance_acv_social en results/v15/cifras_v15.json.

M4  Alcance: cuánto de la fruta comprada es rechazo y cuánto es fruta comercial; desvío de vino a vinagre.
M9  ACV: la línea base "sin planta" acredita la descomposición solo de la fruta que realmente se pierde
    (piso de rechazo poscosecha del 25 %, banda 35 %) y de las hojas de renovación; la fruta comercial que hoy
    se vende fresca no recibe crédito. El diseño del caso base no cambia (el objetivo es el margen), así que el
    GWP neto se recalcula sobre el inventario resuelto. Los puntos del frente de H3 se re-puntúan con la misma
    regla, pero el frente en sí se optimizó con la línea base anterior y queda pendiente de re-ejecución.
M10 Puente privado -> social: réplica exacta del flujo de caja privado de tea_burk.evaluate y cambios de a uno
    (renta, impuestos locales, TSD, RPC de capital, mano de obra e insumos, externalidad de carbono, impuesto al
    consumo), con las RPC tomadas de DNP Archivos de Economía 497 y 498 (2019).

Uso:  python puente_social_acv.py            (actualiza cifras_v15.json)
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
RES_JSON = os.path.join(PARENT, "results", "v15", "cifras_v15.json")  # modelos_pina/results/v15

# --- Constantes del caso (registro y plantilla Burk; ver tea_burk.COMMON) ---
CHOCO_2022_T = 6146.0            # EVA 2022 (UPRA), Chocó
REJ_LO, REJ_HI = 0.25, 0.35      # rechazo poscosecha en corredores fluviales (Murcia Palacios, 2013; UPRA, 2022)
ELEC_COP_KWH = 1400.0            # diésel ZNI [S]
CALOR_COP_MJ = 159.0             # GLP
WATER_ALL_COP_T = 28000.0 + 1620.98 + 2250.0   # agua + ARD + PTAR por t (milp_v15.WATER_ALL_COP)
VEND = 0.95
TASA_PRIV, ANIOS, RENTA, INV, TASA_OP1 = 0.10, 10, 0.35, (0.3, 0.7), 0.5
SUPERV, MANT, IMP_LOC, WC_MESES = 0.6, 0.05, 0.03, 1.0
SDR = 0.09                       # Res. DNP 1092 de 2022, art. 1 (9 % real)
SCC_COP_T = 250_000.0            # precio sombra del carbono [S] (~60 USD/t a 4 150 COP/USD); sin documento DNP

# --- RPC documentadas (DNP, Archivos de Economía 497 y 498, 1-ago-2019) ---
RPC = dict(
    equipo=(0.792, "DNP 497, Annex 1, code 320205 (machinery for food, beverages and tobacco)"),
    obra=(0.905, "DNP 497, Annex 1, code 410100 (construction of buildings)"),
    mano_obra=(0.722, "DNP 498, Table 11, rural labour (2018)"),
    supervision=(1.018, "DNP 498, Table 11, skilled urban labour (2018)"),
    fruta=(0.995, "DNP 497, Annex 1, code 20399 (other fresh fruit, including pineapple)"),
    panela=(0.999, "DNP 497, Annex 1, code 150002 (panela)"),
    quimicos=(0.924, "DNP 497, Annex 1, code 280101 (basic organic chemicals)"),
    envase=(0.933, "DNP 497, Annex 1, code 300101 (glass and glass products)"),
    diesel=(0.900, "DNP 497, Annex 1, code 270202 (light and medium petroleum oils; diesel for power)"),
    glp=(0.990, "DNP 497, Annex 1, code 270205 (petroleum gases; LPG)"),
    servicios=(1.000, "Water, effluent and composting: no published ratio; 1.0 assumed [S]"),
    vino_sens=(0.643, "DNP 497, Annex 1, code 180105 (wines, imported good); sensitivity only"),
)


def _npv_irr(cf, r):
    npv = sum(c / (1.0 + r) ** t for t, c in enumerate(cf))
    lo, hi = -0.9, 5.0
    f = lambda x: sum(c / (1.0 + x) ** t for t, c in enumerate(cf))
    irr = float("nan")
    if f(lo) * f(hi) < 0:
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if f(lo) * f(mid) <= 0:
                hi = mid
            else:
                lo = mid
        irr = 0.5 * (lo + hi)
    pos = sum(max(c, 0.0) / (1.0 + r) ** t for t, c in enumerate(cf))
    neg = -sum(min(c, 0.0) / (1.0 + r) ** t for t, c in enumerate(cf))
    return npv, irr, (pos / neg if neg > 0 else float("nan"))


def cash_flow(p):
    """Réplica de tea_burk.evaluate (inversión 30/70, año 1 al 50 %, depreciación 10 %, renta con un año de
    rezago y arrastre de pérdidas, capital de trabajo de un mes recuperado en el año 10)."""
    N = ANIOS
    fci = p["fci_equipo"] * p["k_equipo"] + p["fci_resto"] * p["k_obra"]
    var = p["var"]
    labor = p["labor"] * p["k_mo"]
    sup = SUPERV * p["labor"] * p["k_sup"]
    maint = MANT * (p["fci_equipo"] + p["fci_resto"]) * (fci / (p["fci_equipo"] + p["fci_resto"]))
    taxes_loc = IMP_LOC * (p["fci_equipo"] + p["fci_resto"]) if p["imp_locales"] else 0.0
    fixed = labor + sup + maint + taxes_loc
    wc = WC_MESES * (var + labor + sup + maint + taxes_loc) / 12.0
    rev = p["rev"]
    carb = p["carbono"]
    cf, pool, taxable = [], 0.0, []
    gross = []
    for t in range(N + 1):
        rate = 0.0 if t == 0 else (TASA_OP1 if t == 1 else 1.0)
        g = rate * (rev - var + carb) - (fixed if rate > 0 else 0.0)
        gross.append(g)
    dep = [0.0] + [0.1 * fci] * N
    for t in range(N + 1):
        base = gross[t] - dep[t]
        use = min(pool, max(base, 0.0))
        taxable.append(max(base - use, 0.0))
        pool = pool - use + max(-base, 0.0)
    tax = [0.0] * (N + 1)
    if p["renta"]:
        for t in range(1, N + 1):
            tax[t] = taxable[t - 1] * RENTA
        tax[N] += taxable[N] * RENTA
    inv = [INV[0] * fci, INV[1] * fci] + [0.0] * (N - 1)
    for t in range(N + 1):
        cf.append(gross[t] - tax[t] - inv[t])
    cf[1] -= wc
    cf[N] += wc
    return cf


def build(db):
    c = db["A_core"]["central_no_spec"]
    pr, tea, led, fis = c["products"], c["tea"], c["ledger"], c["fiscal"]
    vb, rb = led["var_breakdown_MM"], led["rev_breakdown_MM"]
    out = {}

    # ------------------------------------------------------------------ M4: alcance regional
    fruit = pr["fruta_t"]
    rej_lo, rej_hi = REJ_LO * CHOCO_2022_T, REJ_HI * CHOCO_2022_T
    r_rej = next(v for v in db["R_reformulation"]["variants"] if v["key"] == "R2_reject_supply_25pct")
    tor = db["T_tornado_caso_base"]
    fr_row = next((r for r in tor["tornado"] if r["key"] == "fruit"), None)
    fr_rng = next(r for r in tor["ranges"] if r["key"] == "fruit")
    out["M4_alcance"] = dict(
        choco_2022_t=CHOCO_2022_T, compra_t=round(fruit, 1),
        cuota_compra_pct=round(fruit / CHOCO_2022_T * 100.0, 1),
        rechazo_t=dict(piso_25=round(rej_lo, 1), techo_35=round(rej_hi, 1)),
        fruta_comercial_t=dict(con_rechazo_25=round(fruit - min(fruit, rej_lo), 1),
                               con_rechazo_35=round(fruit - min(fruit, rej_hi), 1)),
        fruta_comercial_pct=dict(con_rechazo_25=round((fruit - min(fruit, rej_lo)) / fruit * 100.0, 1),
                                 con_rechazo_35=round((fruit - min(fruit, rej_hi)) / fruit * 100.0, 1)),
        vino_total_m3=round(pr["vino_total_m3"], 1), vino_a_vinagre_m3=round(pr["vino_a_vinagre_m3"], 1),
        vino_a_vinagre_pct=round(pr["vino_a_vinagre_m3"] / pr["vino_total_m3"] * 100.0, 1),
        vino_embotellado_m3=round(pr["vino_bot_m3"], 1),
        ingreso_vinagre_pct=round(rb["v_bulk"] / led["rev_MM"] * 100.0, 1),
        solo_rechazo=dict(fruta_procesada_t=r_rej["fruit_t"], NPV_MM=r_rej["NPV_MM"], FCI_MM=r_rej["FCI_MM"]),
        precio_fruta_umbral_COP_kg=(fr_row or {}).get("zero_NPV_threshold"),
        precio_fruta_base_COP_kg=fr_rng["base"], precio_fruta_alto_COP_kg=fr_rng["high"],
        precio_fruta_fuente_alto=fr_rng.get("source", ""),
        npv_fruta_alta_reopt_MM=tor["reopt"]["fruit_high"]["NPV_MM"],
        fruta_comprada_fruta_alta_t=tor["reopt"]["fruit_high"]["fruit_t"],
        pago_fruta_MM=round(vb["fruit"], 1),
    )

    # ------------------------------------------------------------------ M9: línea base del ACV
    ef = c["cfg"]["decomp_factor"] / 1000.0          # t CO2e / t húmeda
    leaves = pr["hojas_t"]

    def base_corr(fr, lv, ef_t=ef, rej=rej_lo):
        return ef_t * (min(fr, rej) + lv)

    proc = pr["gwp_proc_t"]
    b_v3 = pr["gwp_base_t"]
    b25, b35 = base_corr(fruit, leaves), base_corr(fruit, leaves, rej=rej_hi)
    h3 = db["U_hipotesis_caso_base"]["H3"]
    front = []
    for pt in h3["front"]:
        bc = base_corr(pt["fruit_t"], pt["leaves_t"])
        front.append(dict(frac=pt["frac"], fruit_t=pt["fruit_t"], leaves_t=pt["leaves_t"], NPV_MM=pt["NPV_MM"],
                          gap_pct=pt["gap_pct"], gwp_proc_t=pt["gwp_proc_t"], gwp_net_v3_t=pt["gwp_net_t"],
                          gwp_base_corr_t=round(bc, 1), gwp_net_corr_t=round(pt["gwp_proc_t"] - bc, 1)))
    dec = []
    for d in h3["decomp_sensitivity"]:
        bc = base_corr(fruit, leaves, ef_t=d["ef_kg_t"] / 1000.0)
        dec.append(dict(label=d["label"], ef_kg_t=d["ef_kg_t"], gwp_proc_t=d["gwp_proc_t"],
                        gwp_net_v3_t=d["gwp_net_t"], gwp_base_corr_t=round(bc, 1),
                        gwp_net_corr_t=round(d["gwp_proc_t"] - bc, 1)))
    out["M9_acv"] = dict(
        regla=("Crédito de descomposición evitada solo para la fruta de rechazo (hasta el 25 % de la oferta de "
               "2022; banda 35 %) y para las hojas de renovación; sin crédito para la fruta comercial."),
        ef_kg_t=c["cfg"]["decomp_factor"],
        gwp_proc_t=round(proc, 1),
        base_v3_t=round(b_v3, 1), net_v3_t=round(proc - b_v3, 1),
        base_corr_25_t=round(b25, 1), net_corr_25_t=round(proc - b25, 1),
        base_corr_35_t=round(b35, 1), net_corr_35_t=round(proc - b35, 1),
        net_sin_credito_t=round(proc, 1),
        kg_por_t_fruta=dict(proc=round(proc / fruit * 1000.0, 1), net_corr_25=round((proc - b25) / fruit * 1000.0, 1)),
        kg_por_L_producto=round((proc - b25) * 1000.0 / ((pr["vino_bot_m3"] + pr["vinagre_granel_m3"]) * 1000.0), 3),
        h3_front_repuntuado=front, decomp_sensibilidad=dec,
        nota_h3=("El frente se optimizó con la línea base anterior; los diseños de menor GWP compran toda la fruta "
                 "y las hojas para ganar crédito. Re-optimizar el frente con la línea base corregida queda "
                 "pendiente (requiere el solver)."),
    )

    # ------------------------------------------------------------------ M10: puente privado -> social
    excise = VEND * pr["botellas_clasico"] * fis["excise_bot"] / 1e6
    pack = vb["wine_tax_pack"] - excise
    elec = pr["elec_net_kWh"] * ELEC_COP_KWH / 1e6
    heat = pr["heat_glp_MJ"] * CALOR_COP_MJ / 1e6
    water = pr["water_t"] * WATER_ALL_COP_T / 1e6
    util_other = vb["util"] - elec - heat - water
    var_items = dict(fruta=vb["fruit"] + vb.get("leaves", 0.0), panela=vb["panela"], impuesto_consumo=excise,
                     envase=pack, quimicos=vb["chem"] + vb.get("w1", 0) + vb.get("v1", 0) + vb.get("v23", 0),
                     electricidad_diesel=elec, calor_glp=heat, agua_efluentes=water + util_other,
                     compostaje=vb["waste"])
    var_rpc_key = dict(fruta="fruta", panela="panela", impuesto_consumo=None, envase="envase", quimicos="quimicos",
                       electricidad_diesel="diesel", calor_glp="glp", agua_efluentes="servicios",
                       compostaje="servicios")
    fci = tea["FCI_MM"]
    fci_eq = tea["purchase_MM"]
    labor = tea["labor_MM"]

    def params(**kw):
        p = dict(fci_equipo=fci_eq, fci_resto=fci - fci_eq, k_equipo=1.0, k_obra=1.0, labor=labor, k_mo=1.0,
                 k_sup=1.0, imp_locales=True, renta=True, rev=tea["revenue_MM"], carbono=0.0,
                 var=sum(var_items.values()))
        p.update(kw)
        return p

    def var_soc(rpc_on, excise_cost):
        s = 0.0
        for k, v in var_items.items():
            if k == "impuesto_consumo":
                s += v if excise_cost else 0.0
            else:
                s += v * (RPC[var_rpc_key[k]][0] if rpc_on else 1.0)
        return s

    gwp_net_corr = proc - b25
    carb_corr = -gwp_net_corr * SCC_COP_T / 1e6
    steps = []

    def add(label, p, r, note):
        cf = cash_flow(p)
        npv, irr, rbc = _npv_irr(cf, r)
        steps.append(dict(step=label, NPV_MM=round(npv, 1), IRR_pct=round(irr * 100.0, 2), RBC=round(rbc, 2),
                          note=note, _p=p, _r=r))
        return p

    p = add("Private NPV (after income tax, 10% real WACC)", params(), TASA_PRIV, "Base-case TEA (tea_burk cash-flow rules)")
    p = add("Income tax treated as a transfer", dict(p, renta=False), TASA_PRIV, "35% income tax removed")
    p = add("Local property taxes treated as a transfer", dict(p, imp_locales=False), TASA_PRIV,
            "3% of FCI per year removed")
    p = add("Social discount rate 9% real", p, SDR, "Resolución DNP 1092 de 2022, Art. 1")
    p = add("Capital at accounting prices", dict(p, k_equipo=RPC["equipo"][0], k_obra=RPC["obra"][0]), SDR,
            "equipment 0.792; buildings and installation 0.905")
    p = add("Labour at accounting prices", dict(p, k_mo=RPC["mano_obra"][0], k_sup=RPC["supervision"][0]), SDR,
            "operators 0.722; supervision 1.018")
    p = add("Inputs at accounting prices", dict(p, var=var_soc(True, True)), SDR,
            "fruit 0.995; glass 0.933; chemicals 0.924; diesel 0.900; LPG 0.990")
    p = add("Carbon externality (corrected LCA baseline)", dict(p, carbono=carb_corr), SDR,
            f"net GWP {gwp_net_corr:+,.0f} t/yr x 250,000 COP/t [S]")
    social_b = steps[-1]
    p_a = add("Excise reclassified as a transfer (v3 treatment)", dict(p, var=var_soc(True, False)), SDR,
              "excise removed from costs while it stays inside revenue")
    social_a = steps[-1]

    def variant(label, **kw):
        pp = dict(social_b["_p"], **kw)
        npv, irr, rbc = _npv_irr(cash_flow(pp), SDR)
        return dict(variant=label, NPV_MM=round(npv, 1), IRR_pct=round(irr * 100.0, 2), RBC=round(rbc, 2))

    wine_rev = rb["wine_bot"]
    variants = [
        dict(variant="As published in v3 (uniform RPC, excise as transfer, old LCA baseline)",
             NPV_MM=db["L_mga_social_summary"]["base_no_spec"]["vpns_MM"],
             IRR_pct=db["L_mga_social_summary"]["base_no_spec"]["tirs_pct"],
             RBC=db["L_mga_social_summary"]["base_no_spec"]["rbc"]),
        dict(variant="Bridge, excise as a transfer", NPV_MM=social_a["NPV_MM"], IRR_pct=social_a["IRR_pct"],
             RBC=social_a["RBC"]),
        dict(variant="Bridge, excise kept as a social cost (recommended)", NPV_MM=social_b["NPV_MM"],
             IRR_pct=social_b["IRR_pct"], RBC=social_b["RBC"]),
        variant("Recommended, carbon at 0 COP/t", carbono=0.0),
        variant("Recommended, carbon at 500,000 COP/t", carbono=2.0 * carb_corr),
        variant("Recommended, carbon with the v3 LCA baseline", carbono=-(proc - b_v3) * SCC_COP_T / 1e6),
        variant("Recommended, wine valued at the import RPC 0.643",
                rev=tea["revenue_MM"] - (wine_rev - excise) * (1.0 - RPC["vino_sens"][0])),
    ]
    for s in steps:
        s.pop("_p"); s.pop("_r")
    for i in range(1, len(steps)):
        steps[i]["delta_MM"] = round(steps[i]["NPV_MM"] - steps[i - 1]["NPV_MM"], 1)
    steps[0]["delta_MM"] = 0.0
    priv_check = abs(steps[0]["NPV_MM"] - tea["NPV_MM"])
    out["M10_puente_social"] = dict(
        sdr_pct=SDR * 100.0, scc_COP_t=SCC_COP_T,
        npv_privado_TEA_MM=round(tea["NPV_MM"], 1), replica_error_MM=round(priv_check, 2),
        pasos=steps, variantes=variants,
        excise_MM_anio=round(excise, 1), envase_MM_anio=round(pack, 1),
        excise_v3_MM_anio=db["L_mga_social_summary"]["base_no_spec"]["excise_transfer_MM"],
        carbono_MM_anio=round(carb_corr, 1),
        costos_variables=dict(privado=round(sum(var_items.values()), 1),
                              social_con_impuesto=round(var_soc(True, True), 1),
                              social_sin_impuesto=round(var_soc(True, False), 1)),
        var_items_MM={k: round(v, 1) for k, v in var_items.items()},
        rpc={k: dict(valor=v[0], fuente=v[1]) for k, v in RPC.items()},
        diferencias_v3=[
            "RPC uniformes sin fuente (capital 0,82; mano de obra 0,60; insumos 0,85; productos 0,95)",
            "inversión 50/50 y sin capital de trabajo, frente a 30/70 y un mes de capital de trabajo en el TEA",
            "impuestos locales del 3 % del FCI valorados como costo a 0,82 en lugar de transferencia",
            "impuesto al consumo estimado como 68 % del rubro impuesto + empaque en lugar de 4 220 COP/botella",
            "crédito de carbono con la línea base que acredita la fruta comercial",
        ],
    )
    return out


if __name__ == "__main__":
    db = json.load(open(RES_JSON, encoding="utf-8"))
    res = build(db)
    db["V_alcance_acv_social"] = res
    with open(RES_JSON, "w", encoding="utf-8") as fh:
        json.dump(db, fh, indent=2, default=float, ensure_ascii=False)
    m10 = res["M10_puente_social"]
    print("Replica privada:", m10["pasos"][0]["NPV_MM"], "vs TEA", m10["npv_privado_TEA_MM"])
    for s in m10["pasos"]:
        print(f"  {s['step']:<55s} {s['NPV_MM']:>10,.1f}  {s['delta_MM']:>+10,.1f}  TIR {s['IRR_pct']}")
    for v in m10["variantes"]:
        print(f"  {v['variant']:<75s} {v['NPV_MM']:>10,.1f}  {v['IRR_pct']}  {v['RBC']}")
    m9 = res["M9_acv"]
    print("M9:", {k: m9[k] for k in ("gwp_proc_t", "base_v3_t", "net_v3_t", "base_corr_25_t", "net_corr_25_t",
                                     "base_corr_35_t", "net_corr_35_t")})
    print("M4:", {k: v for k, v in res["M4_alcance"].items() if k != "precio_fruta_fuente_alto"})
