"""
pulir_caso_base.py — despacho del Caso Base re-optimizado con su diseño fijo (paso de regenerar.py)
=================================================================================================
La corrida libre del Caso Base (bloque A de run_v15_campaign.py y la re-resolución de run_revisor2_v4_campaign.py)
se detiene en la brecha de 0,5 % con un incumbente cuyo despacho puede quedar algo por debajo del óptimo del mismo
diseño (p. ej. VPN 3 432,9 en vez de 3 436,3 MM COP con los mismos equipos). Este paso fija el diseño guardado en
A_core.central_no_spec, re-optimiza solo la operación (SCIP, brecha 0,1 %, como la prueba de regresión y el
tornado) y escribe ese despacho si su margen no es menor que el del incumbente libre. La cota dual de la corrida
libre se conserva, así que la brecha que se informa sigue siendo la del diseño frente a la superestructura completa.

Uso: python pulir_caso_base.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
for p in (HERE, PARENT):
    if p not in sys.path:
        sys.path.insert(0, p)

import milp_v15 as mv

RES_JSON = os.path.join(PARENT, "results", "v15", "cifras_v15.json")


def main():
    db = json.load(open(RES_JSON, encoding="utf-8"))
    s = db["A_core"]["central_no_spec"]
    c = dict(s["cfg"])
    c.update(fix=dict(s["sizes"], turno3=s["turno3"]), time_limit=60, gap=0.001, solver="scip")
    r = mv.build_and_solve_v15(mv.V15Config(**c))
    if r.get("tea") is None or r["sizes"] != s["sizes"] or r["turno3"] != s["turno3"]:
        print("diseño fijo sin solución comparable; el Caso Base queda como estaba", flush=True)
        return 1
    libre = dict(obj=round(s["obj"], 2), NPV_MM=round(s["tea"]["NPV_MM"], 1), gap=s["gap"])
    if r["obj"] < s["obj"] - 1e-6:
        print(f"el despacho con diseño fijo ({r['obj']:.2f}) no mejora el libre ({s['obj']:.2f}); sin cambios", flush=True)
        return 0
    dual = s["dual_bound"]
    s["obj"] = r["obj"]
    s["gap"] = (dual - r["obj"]) / max(abs(r["obj"]), 1e-9)
    for k in ("products", "ledger", "fiscal", "monthly"):
        if k in r:
            s[k] = r[k]
    s["tea"] = {k: v for k, v in r["tea"].items() if k != "case"}
    s["polish"] = dict(free_incumbent=libre, fixed_design_gap=r.get("gap"), solver="scip",
                       note="operation re-optimized with the design fixed; dual bound of the free run kept")
    db = json.load(open(RES_JSON, encoding="utf-8"))      # releer por si otro proceso escribió
    db["A_core"]["central_no_spec"] = s
    with open(RES_JSON, "w", encoding="utf-8") as fh:
        json.dump(db, fh, indent=2, default=float, ensure_ascii=False)
    print(f"Caso Base pulido: margen {libre['obj']:.2f} -> {r['obj']:.2f} | VPN {libre['NPV_MM']:.1f} -> "
          f"{r['tea']['NPV_MM']:.1f} | brecha frente a la cota libre {100 * s['gap']:.3f} %", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
