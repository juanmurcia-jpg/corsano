"""
Campaña R1–R6 de la superestructura reformulada, con pulido por candidatos en cada caso (como pulido_v12.py):
  1. se evalúan diseños candidatos con los tamaños fijos (diseños de la tesis, el R0 pulido y vecinos con gasificador,
     hub o aspersión);
  2. una corrida libre arranca desde el mejor y registra la cota dual;
  3. TEA y Monte Carlo (500 muestras) del diseño final.

Uso:  python campana_reformulado.py G1 [G2 …]     (cada grupo escribe results/reformulado/campana_<G>.json)
Grupos: G1 R1 (θ) · G2–G4 R2 (escala × 1, × 2, × 3,56 con hub regional) · G5–G7 R3 (precios de cítrico, xantana y polvo)
        G8 R4 (gasificación sin y con venta del excedente) · G9 R5 (mínimo regional) · G10 R6 (sin etanol de hojas)
"""
import json, os, sys
import dimensionamiento as dm
import reformulado as rf

NEW = ("Secador bagazo", "Gasificador CHP", "Aspersión", "Prensa corazón", "Bomba de calor")
KEYS = ["E1|Óptimo económico", "E1|Óptimo sin SO₂", "E1|Óptimo sin opciones v10 (sin hojas ni hub)", "E1|Diseño v11 con parámetros v12",
        "E1|Óptimo sin vinagre", "E9|demanda 2 000 000 botellas/año", "E8|demanda 6 000 m³/año sin azúcar"]


def r0_design():
    p = json.load(open(os.path.join(rf.OUT_DIR, "pulido_R0.json"), encoding="utf-8"))["R0 pulido|corrida libre desde el mejor candidato"]
    return dict(p["sizes"], turno3=p["turno3"])


def base_candidates():
    d = json.load(open(os.path.join(dm.RES, "dimensionamiento.json"), encoding="utf-8"))
    C = {}
    for k in KEYS:
        if d.get(k, {}).get("sizes"):
            s = {u: v for u, v in d[k]["sizes"].items() if u not in NEW}
            C[k + " · sin extractora"] = dict(s, **{"Extractora hojas": "no"}, turno3=d[k].get("turno3", 0))
    C["R0 pulido"] = r0_design()
    return C


def gas_candidates():
    r0 = r0_design()
    return {f"R0 + extractora {e} + gasificador {g} + secador {s}": dict(r0, **{"Extractora hojas": e, "Gasificador CHP": g, "Secador bagazo": s})
            for e, g, s in (("2 t/h", "30 kWe", "100 kg agua/h"), ("2 t/h", "50 kWe", "100 kg agua/h"), ("2 t/h", "50 kWe", "200 kg agua/h"),
                            ("5 t/h", "80 kWe", "300 kg agua/h"), ("5 t/h", "100 kWe", "300 kg agua/h"))}


def hub_candidates(big=False):
    r0 = r0_design(); C = {}
    for s in (5, 10, 25, 50, 100) + ((250, 500, 1000) if big else ()):
        C[f"R0 + ácido cítrico {s} kg/h"] = dict(r0, **{"Ácido cítrico": f"{s:g} kg/h"})
    for s in (2, 5, 10, 25) + ((250, 500) if big else ()):
        C[f"R0 + xantana {s} kg/h"] = dict(r0, **{"Xantana": f"{s:g} kg/h"})
    return C


def powder_candidates():
    r0 = r0_design()
    return {f"R0 + aspersión {s} kg agua/h": dict(r0, **{"Aspersión": f"{s:g} kg agua/h", "Prensa corazón": "1 t/h"}) for s in (5, 10, 25, 50)}


def leafgas_candidates():
    r0 = r0_design()
    return {f"R0 + hoja entera a gasificador {g} + secador {d}": dict(r0, **{"Extractora hojas": "no", "Gasificador CHP": g, "Secador bagazo": d})
            for g, d in (("30 kWe", "100 kg agua/h"), ("30 kWe", "200 kg agua/h"), ("50 kWe", "200 kg agua/h"),
                         ("80 kWe", "300 kg agua/h"), ("100 kWe", "500 kg agua/h"))}


def enzyme_candidates():
    r0 = r0_design(); C = {}
    for lab in ("Precipitación 0.25 t/h", "Precipitación 0.5 t/h", "Precipitación 1 t/h", "UF 0.25 t/h", "UF 0.5 t/h"):
        C[f"R0 + enzima de cáscara {lab}"] = dict(r0, **{"Enzima cáscara": lab})
    return C


def polish(label, cands, out, over=None, scen=None, allow=None, free_time=300, tea=True):
    over = over or {}
    res = dict(candidatos={})
    best = (None, -1e18, None)
    for lab, fix in cands.items():
        rf.setup(**over)
        try:
            r = dm.solve(scen=scen, with_bromelain=True, fix=fix, allow=allow, time_limit=120, gap=0.002)
        except Exception as ex:   # un tamaño que no existe en este caso (p. ej., hub regional sin HUB_BIG)
            res["candidatos"][lab] = dict(error=str(ex)); continue
        if "scen" not in r:
            res["candidatos"][lab] = dict(status=r.get("status")); continue
        res["candidatos"][lab] = dict(margen=r["obj"], gap=r["gap"])
        print(f"   {r['obj']:9,.1f}  {lab}", flush=True)
        if r["obj"] > best[1]:
            best = (lab, r["obj"], r)
    if best[2] is None:
        out[label] = dict(res, status="ningún candidato factible"); print(label, "ningún candidato factible", flush=True); return res
    rf.setup(**over)
    hint = dict(best[2]["sizes"], turno3=best[2]["turno3"])
    r = dm.solve(scen=scen, with_bromelain=True, allow=allow, time_limit=free_time, hint=hint)
    if "scen" not in r or r["obj"] < best[1] - 1e-6:
        r = best[2]
    p = r["scen"][0]["products"]
    res.update(mejor_candidato=best[0], margen=r["obj"], gap=r["gap"], cota_dual=r["obj"] * (1 + r["gap"]), sizes=r["sizes"], turno3=r["turno3"],
               productos={k: p.get(k, 0.0) for k in rf.KEEP}, cambios={k: v for k, v in over.items()})
    if tea:
        import tea_dimensionado as td
        rf.setup(**over)
        t = td.run(td.build_case(r, label, True), mc_n=500)
        res["TEA"] = dict(NPV=t["res"]["NPV"], MIRR=t["res"].get("MIRR"), FCI=t["capex"].get("FCI"), breakeven_vinagre=t["breakeven_vinegar"],
                          mc={k: t["mc"][k] for k in ("P_pos", "P5", "P50", "P95", "CVaR5")})
    out[label] = res
    print(label, "|", best[0], "|", dm.brief(r), "| VPN", round(res.get("TEA", {}).get("NPV", float("nan")) / 1e6), flush=True)
    return res


def group(G):
    out = {}
    path = os.path.join(rf.OUT_DIR, f"campana_{G}.json")
    save = lambda: json.dump(out, open(path, "w", encoding="utf-8"), default=float, ensure_ascii=False, indent=1)
    C0 = base_candidates()
    if G == "G1":
        for th in (0.2, 0.4, 0.6):
            polish(f"R1|θ = {th}", C0, out, over=dict(THETA_PANELA=th)); save()
    if G in ("G2", "G3", "G4"):
        f = {"G2": 1.0, "G3": 2.0, "G4": 21856 / dm.SUPPLY}[G]
        polish(f"R2|oferta × {f:.2f}, hub regional", dict(C0, **hub_candidates(big=True)), out, over=dict(HUB_BIG=True),
               scen=[dict(sup=f, p=1.0)]); save()
    if G in ("G5", "G6"):
        prod = "Ácido cítrico" if G == "G5" else "Xantana"
        base_price = dm.HUB[prod]["price"]
        for k in (1.5, 2.0):
            dm.HUB[prod]["price"] = base_price * k
            polish(f"R3|{prod} × {k}", dict(C0, **hub_candidates()), out); save()
        dm.HUB[prod]["price"] = base_price
    if G == "G7":
        for pp in (80_000.0, 120_000.0):
            polish(f"R3|polvo {pp:,.0f} COP/kg", dict(C0, **powder_candidates()), out, over=dict(POWDER_PRICE=pp)); save()
    if G == "G8":
        for exp in (False, True):
            polish(f"R4|gasificación, venta de excedente {'sí' if exp else 'no'}", dict(C0, **gas_candidates()), out, over=dict(EXPORT=exp)); save()
    if G == "G9":
        eps = json.loads(os.environ.get("EPS_REG", '{"citrico_kg": 5000, "xantana_kg": 1000}'))
        r0 = r0_design()
        both = {f"R0 + ácido cítrico {c} kg/h + xantana {x} kg/h": dict(r0, **{"Ácido cítrico": f"{c:g} kg/h", "Xantana": f"{x:g} kg/h"})
                for c in (5, 10, 25) for x in (2, 5, 10)}
        polish(f"R5|mínimo regional {eps}", dict(C0, **hub_candidates(), **both), out, over=dict(EPS_REG=eps)); save()
    if G in ("S1a", "S1b", "S1c"):   # anteproyecto: azúcar del jugo de pulpa (°Brix de ecotipos nativos)
        bx = {"S1a": 10.5, "S1b": 12.0, "S1c": 13.5}[G]
        polish(f"S1|jugo de pulpa a {bx} °Brix", C0, out, over=dict(BRIX=bx)); save()
    if G in ("S2a", "S2b", "S2c"):   # anteproyecto: materia seca de la hoja entera que va a gasificación
        ms = {"S2a": 0.17, "S2b": 0.20, "S2c": 0.25}[G]
        polish(f"S2|hoja entera a gasificación, MS {ms}", dict(C0, **gas_candidates(), **leafgas_candidates()), out,
               over=dict(LEAF_WHOLE_GAS=True, MS_LEAF_G=ms)); save()
    if G in ("S3a", "S3b", "S3c"):   # anteproyecto: bromelaína por t de residuo húmedo (cáscara y corazón)
        kg = {"S3a": 1.5, "S3b": 3.0, "S3c": 4.5}[G]
        polish(f"S3|bromelaína {kg} kg/t de residuo", dict(C0, **enzyme_candidates(), **powder_candidates()), out,
               over=dict(BROM_KG_T=kg)); save()
    if G == "G10":
        polish("R6|sin etanol de hojas", C0, out, allow=dm.NO_ETOH); save()
    save()


if __name__ == "__main__":
    for G in sys.argv[1:]:
        group(G)
