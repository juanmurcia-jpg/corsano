"""
Barrido del gasificador (reformulación): ¿en qué condiciones paga la cogeneración con hojas?
Para cada combinación de factor de capital, eficiencia eléctrica, O&M y precio de venta del excedente, se evalúa el
diseño R0 pulido sin gasificación y con cada candidato de gasificación (tamaños fijos). El valor de la cogeneración es la
diferencia de margen entre el mejor candidato con gasificación y R0.

Uso:  python barrido_gasificador.py <índice de lote> <número de lotes>   → results/reformulado/barrido_gas_<i>.json
"""
import json, os, sys, itertools
import dimensionamiento as dm
import reformulado as rf
import campana_reformulado as cr

GRID = list(itertools.product((1.0, 0.5, 0.25),                 # factor de capital del gasificador, secador y briquetadora
                              (0.20, 0.25),                      # eficiencia eléctrica global
                              (150.0, 75.0),                     # O&M COP/kWh
                              ((False, 0.0), (True, 700.0), (True, 1400.0))))   # venta del excedente y su precio


def run(i, n):
    out = {}
    path = os.path.join(rf.OUT_DIR, f"barrido_gas_{i}.json")
    cands = dict(cr.gas_candidates(), **cr.leafgas_candidates())
    for k, (cf, eta, om, (exp, val)) in enumerate(GRID):
        if k % n != i:
            continue
        over = dict(GAS_CAPEX_F=cf, ETA_EL_G=eta, GAS_OM=om, EXPORT=exp, VAL_EXC=val, LEAF_WHOLE_GAS=True, MS_LEAF_G=0.20)
        rf.setup(**over)
        base = dm.solve(with_bromelain=True, fix=cr.r0_design(), time_limit=120, gap=0.002)
        best = (None, -1e18, None)
        for lab, fix in cands.items():
            rf.setup(**over)
            r = dm.solve(with_bromelain=True, fix=fix, time_limit=120, gap=0.002)
            if "scen" in r and r["obj"] > best[1]:
                best = (lab, r["obj"], r)
        p = best[2]["scen"][0]["products"] if best[2] else {}
        key = f"capital ×{cf} · η {eta} · O&M {om:g} · venta {'sí a ' + format(val, 'g') if exp else 'no'}"
        out[key] = dict(R0=base.get("obj"), mejor=best[0], margen_gas=best[1], valor_cogeneracion=best[1] - base.get("obj", 0.0),
                        elec_gas_kWh=p.get("elec_gas_kWh", 0.0), excedente_kWh=p.get("elec_gas_excedente_kWh", 0.0))
        print(f"{out[key]['valor_cogeneracion']:9,.0f}  {key}  ({best[0]})", flush=True)
        json.dump(out, open(path, "w", encoding="utf-8"), default=float, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    run(int(sys.argv[1]), int(sys.argv[2]))
