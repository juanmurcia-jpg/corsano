"""
Pulido de la base reformulada (R0), como pulido_v12.py: se evalúan diseños candidatos con los tamaños fijos (MILP pequeño)
y se guarda el mejor; luego una corrida libre larga arranca desde él para buscar mejoras y registrar la cota dual.

Candidatos: los diseños de la tesis (E1, E8, E9) con y sin extractora de hojas, y vecinos del óptimo de la tesis
(acetificador y bodega de jugos más pequeños, frente más grande con prensa de cáscara). Las unidades nuevas
(secador de bagazo, gasificador, aspersión, prensa de corazón, bomba de calor) quedan libres en cada evaluación.

Uso:  python pulido_reformulado.py [segundos de la corrida libre final]
"""
import json, os, sys, copy
import dimensionamiento as dm
import reformulado as rf

NEW = ("Secador bagazo", "Gasificador CHP", "Aspersión", "Prensa corazón", "Bomba de calor")


def candidates():
    d = json.load(open(os.path.join(dm.RES, "dimensionamiento.json"), encoding="utf-8"))
    keys = ["E1|Óptimo económico", "E1|Óptimo sin SO₂", "E1|Óptimo sin opciones v10 (sin hojas ni hub)", "E1|Diseño v11 con parámetros v12",
            "E1|Óptimo sin azúcar añadido", "E1|Óptimo sin vinagre", "E9|demanda 2 000 000 botellas/año", "E8|demanda 6 000 m³/año sin azúcar"]
    base = {k: dict(d[k]["sizes"], turno3=d[k].get("turno3", 0)) for k in keys if d.get(k, {}).get("sizes")}
    C = {}
    for k, s in base.items():
        s = {u: v for u, v in s.items() if u not in NEW}
        C[k] = s
        if s.get("Extractora hojas", "no") != "no":
            C[k + " · sin extractora"] = dict(s, **{"Extractora hojas": "no"})
    o = C.get("E1|Óptimo económico · sin extractora")
    if o:
        for a in ("4 m³", "6 m³"):
            C[f"óptimo tesis sin extractora · acetificador {a}"] = dict(o, **{"Acetificador": a})
        for f in ("2 t/h", "3 t/h"):
            C[f"óptimo tesis sin extractora · frente {f} + prensa de cáscara 1 t/h"] = dict(o, **{"Frente": f, "Prensa cáscara": "1 t/h"})
    return C


def main(free_time=900):
    out_path = os.path.join(rf.OUT_DIR, "pulido_R0.json")
    os.makedirs(rf.OUT_DIR, exist_ok=True)
    res = {}
    best = (None, -1e18, None)
    for lab, fix in candidates().items():
        rf.setup()
        r = dm.solve(with_bromelain=True, fix=fix, time_limit=90, gap=0.002)
        if "scen" not in r:
            res[lab] = dict(status=r.get("status")); print("  ", lab, r.get("status"), flush=True); continue
        res[lab] = dict(margen=r["obj"], gap=r["gap"], sizes=r["sizes"], turno3=r["turno3"])
        print(f"  {r['obj']:9,.1f}  {lab}", flush=True)
        if r["obj"] > best[1]:
            best = (lab, r["obj"], dict(r["sizes"], turno3=r["turno3"]))
        json.dump(res, open(out_path, "w", encoding="utf-8"), default=float, ensure_ascii=False, indent=1)
    print("MEJOR CANDIDATO:", best[0], round(best[1], 1), flush=True)
    rf.setup()
    r = dm.solve(with_bromelain=True, time_limit=free_time, hint=best[2])
    p = r["scen"][0]["products"]
    res["R0 pulido|corrida libre desde el mejor candidato"] = dict(margen=r["obj"], gap=r["gap"], cota_dual=r["obj"] * (1 + r["gap"]),
                                                                  sizes=r["sizes"], turno3=r["turno3"], productos={k: p.get(k, 0.0) for k in rf.KEEP})
    json.dump(res, open(out_path, "w", encoding="utf-8"), default=float, ensure_ascii=False, indent=1)
    print("R0 pulido", dm.brief(r), {k: round(p.get(k, 0.0)) for k in ("fruta_t", "vinagre_m3", "vino_a_vinagre_m3", "harina_t", "hojas_t",
                                                                       "elec_gas_kWh", "elec_diesel_kWh", "azucar_kg")}, flush=True)
    # TEA y Monte Carlo del diseño pulido (R7)
    import tea_dimensionado as td
    rf.setup()
    t = td.run(td.build_case(r, "Reformulada · R0 pulido", True), mc_n=1000)
    res["R7|TEA y Monte Carlo de R0 pulido"] = dict(NPV=t["res"]["NPV"], MIRR=t["res"].get("MIRR"), FCI=t["capex"].get("FCI"),
                                                    breakeven_vinagre=t["breakeven_vinegar"], tamano=t["size"],
                                                    mc={k: t["mc"][k] for k in ("P_pos", "P5", "P50", "P95", "CVaR5")})
    json.dump(res, open(out_path, "w", encoding="utf-8"), default=float, ensure_ascii=False, indent=1)
    print("R7", res["R7|TEA y Monte Carlo de R0 pulido"], flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 900)
