"""
Superestructura reformulada (2026-12): corridas R0–R7.

Cambios respecto del modelo de la tesis (dimensionamiento.py, banderas en la sección «reformulación»):
  - sin vinagre de jugo de hojas (no existe como producto): LEAF_VINEGAR = False;
  - sin venta de jugo de cáscara (no hay comprador): PJ_SALE = 0;
  - cogeneración con el bagazo prensado de hojas: secador + briquetadora + gasificador con motor (GASIF = True);
  - el excedente de electricidad solo se vende en el escenario con comprador (EXPORT);
  - ácido cítrico y xantana se mantienen y, en R2, con catálogo de hub regional (HUB_BIG);
  - polvo nutracéutico con precio del registro (POWDER_PRICE) y tope opcional (POWDER_CAP_T): configuración B;
  - tope θ al aporte de la panela al ácido del vinagre (THETA_PANELA) y mínimos de suministro regional (EPS_REG).

Uso:  python reformulado.py R0 R4 R6 R7        (sin argumentos corre todo)
Resultados: results/reformulado/reformulado.json
"""
import json, os, sys, copy
import dimensionamiento as dm
import datos as DT

OUT_DIR = os.path.join(dm.RES, "reformulado")
OUT = os.path.join(OUT_DIR, "reformulado.json")
BASE = dict(LEAF_VINEGAR=False, PJ_SALE=0.0, GASIF=True, EXPORT=False, HUB_BIG=False, THETA_PANELA=None,
            POWDER_PRICE=DT.val("precio_polvo_nutraceutico_kg"), POWDER_CAP_T=None, EPS_REG={},
            HOJAS_SUPPLY=dm.HOJAS_SUPPLY, ETA_EL_G=dm.ETA_EL_G, LEAF_WHOLE_GAS=False, MS_LEAF_G=DT.val("ms_hojas"),
            BRIX=None, BROM_KG_T=None)   # anteproyecto: None = valores de la tesis
KEEP = ("fruta_t", "vino_m3", "vino_a_vinagre_m3", "botellas", "vinagre_m3", "acido_kg", "azucar_kg", "harina_t", "harina_lias_t",
        "bromelaina_kg", "polvo_t", "enzima_cascara_kg", "citrico_kg", "xantana_kg", "etanol_L", "hojas_t", "bagazo_gasif_t",
        "elec_gas_kWh", "elec_gas_usada_kWh", "elec_gas_excedente_kWh", "calor_gas_usado_MJ", "elec_bio_kWh", "elec_diesel_kWh",
        "calor_glp_MJ", "fosil_MJ", "gwp_kg", "gwp_neto_kg")


def setup(**over):
    """Fija las banderas de la reformulación (y los cambios del caso) en el módulo del modelo."""
    cfg = dict(BASE, **over)
    brix, brom = cfg.pop("BRIX"), cfg.pop("BROM_KG_T")
    for k, v in cfg.items():
        setattr(dm, k, copy.deepcopy(v))
    dm.set_juice_sugar(brix)            # escenarios del anteproyecto (None = tesis)
    dm.set_bromelain_yield(brom)


def hint():
    """Arranque en caliente: el óptimo de la tesis, sin las unidades que no tenía."""
    path = os.path.join(dm.RES, "dimensionamiento.json")
    if not os.path.exists(path):
        return None
    r0 = json.load(open(path, encoding="utf-8")).get("E1|Óptimo económico")
    if not r0:
        return None
    h = dict(r0["sizes"], turno3=r0.get("turno3", 0))
    h.update({"Aspersión": "no", "Prensa corazón": "no", "Secador bagazo": "no", "Gasificador CHP": "no", "Bomba de calor": "no"})
    return h


def run_case(label, out, time_limit=300, allow=None, scen=None, **over):
    setup(**over)
    r = dm.solve(scen=scen, with_bromelain=True, time_limit=time_limit, hint=hint(), allow=allow)
    if "scen" not in r:
        out[label] = dict(status=r.get("status")); print(label, r.get("status"), flush=True); return r
    p = r["scen"][0]["products"]
    out[label] = dict(status=r["status"], margen=r["obj"], gap=r["gap"], FCI=r["FCI"], sizes=r["sizes"], turno3=r["turno3"],
                      productos={k: p.get(k, 0.0) for k in KEEP}, cambios=over)
    print(label, dm.brief(r), {k: round(p.get(k, 0.0)) for k in ("vinagre_m3", "harina_t", "polvo_t", "citrico_kg", "xantana_kg",
                                                                  "elec_gas_kWh", "elec_diesel_kWh")}, flush=True)
    return r


def main(which):
    os.makedirs(OUT_DIR, exist_ok=True)
    out = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    save = lambda: json.dump(out, open(OUT, "w", encoding="utf-8"), default=float, ensure_ascii=False, indent=1)
    full = {}
    if "R0" in which or "R7" in which:   # base reformulada: Chocó 2022, topes centrales, sin venta de electricidad, sin mínimo regional
        full["R0"] = run_case("R0|Base reformulada", out); save()
    if "R1" in which:   # identidad del vinagre: tope θ al ácido que aporta la panela
        for th in (0.2, 0.4, 0.6):
            run_case(f"R1|θ = {th}", out, THETA_PANELA=th); save()
    if "R2" in which:   # escala y hub regional de ácido cítrico y xantana
        for f in (1.0, 2.0, 21856 / dm.SUPPLY):
            run_case(f"R2|oferta × {f:.2f}, hub regional", out, scen=[dict(sup=f, p=1.0)], HUB_BIG=True); save()
    if "R3" in which:   # precio al que entra cada producto nuevo (uno a la vez)
        for lab, ch in (("ácido cítrico × 1,5", dict(HUB_PRICE=("Ácido cítrico", 1.5))), ("ácido cítrico × 2", dict(HUB_PRICE=("Ácido cítrico", 2.0))),
                        ("xantana × 1,5", dict(HUB_PRICE=("Xantana", 1.5))), ("xantana × 2", dict(HUB_PRICE=("Xantana", 2.0))),
                        ("polvo 80 000 COP/kg", dict(POWDER_PRICE=80_000.0)), ("polvo 120 000 COP/kg", dict(POWDER_PRICE=120_000.0))):
            hp = ch.pop("HUB_PRICE", None)
            old = dm.HUB[hp[0]]["price"] if hp else None
            if hp:
                dm.HUB[hp[0]]["price"] = old * hp[1]
            run_case(f"R3|{lab}", out, **ch); save()
            if hp:
                dm.HUB[hp[0]]["price"] = old
    if "R4" in which:   # cogeneración: con comprador del excedente y sin gasificador
        run_case("R4|con venta de excedente (ψ = 1)", out, EXPORT=True); save()
        run_case("R4|sin gasificador", out, GASIF=False); save()
    if "R5" in which:   # suministro regional mínimo (valores de ejemplo: los define el autor)
        eps = json.loads(os.environ.get("EPS_REG", '{"harina_t": 100, "vinagre_m3": 1500}'))
        run_case(f"R5|mínimo regional {eps}", out, EPS_REG=eps); save()
    if "R6" in which:   # etanol de hojas: sin la ruta
        run_case("R6|sin etanol de hojas", out, allow=dm.NO_ETOH); save()
    if "R7" in which:   # TEA y Monte Carlo del diseño R0
        import tea_dimensionado as td
        setup()
        r0 = full.get("R0")
        if r0 and "scen" in r0:
            case = td.build_case(r0, "Reformulada · R0", True)
            t = td.run(case, mc_n=1000)
            out["R7|TEA y Monte Carlo de R0"] = dict(NPV=t["res"]["NPV"], MIRR=t["res"].get("MIRR"), FCI=t["capex"].get("FCI"),
                                                     breakeven_vinagre=t["breakeven_vinegar"], tamano=t["size"],
                                                     mc={k: t["mc"][k] for k in ("P_pos", "P5", "P50", "P95", "CVaR5")})
            save(); print("R7", {k: out["R7|TEA y Monte Carlo de R0"][k] for k in ("NPV", "MIRR", "FCI")}, out["R7|TEA y Monte Carlo de R0"]["mc"], flush=True)
    save()


if __name__ == "__main__":
    main(sys.argv[1:] or ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"])
