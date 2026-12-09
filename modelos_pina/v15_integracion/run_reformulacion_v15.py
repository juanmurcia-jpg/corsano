# -*- coding: utf-8 -*-
"""
Bloque R de cifras_v15.json: auditoría de la superestructura reformulada (2026-12).

Cada variante cambia una sola cosa respecto del Caso Base reformulado (A_core.central_no_spec) y se resuelve
con HiGHS partiendo de su diseño. Responde a cuatro preguntas de la tesis:
  R1  ¿cuánto valía el vinagre de jugo de hoja? (se reactiva junto con la venta de excedente)
  R2  ¿qué pasa si solo se compra el rechazo realista (25 % de la producción de Chocó)?
  R3  ¿a qué capital entra la gasificación de bagazo y hojas con CHP?
  R4  ¿a qué precio o rendimiento entran el hub (ácido cítrico, xantana) y el módulo de corazón?

Uso: python run_reformulacion_v15.py [límite_s]
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
for p in (HERE, PARENT):
    if p not in sys.path:
        sys.path.insert(0, p)

import milp_v15 as mv

RES_JSON = os.path.join(PARENT, "results", "v15", "cifras_v15.json")
TL = float(sys.argv[1]) if len(sys.argv) > 1 else 300.0

BASE = dict(wine_demand_bottles=500_000.0, vin_demand_m3=3000.0, allow_specialties=False, leaf_etoh_kg_t=20.7,
            allow_leaf_vinegar=False, export_elec=False, allow_gasif=True, allow_hub=True, allow_core=True, allow_carr=True,
            gap=0.005, solver="highs")

VARIANTS = [
    ("R1_leaf_vinegar_restored", "Leaf-juice vinegar and surplus-power sales restored (former base)",
     dict(allow_leaf_vinegar=True, export_elec=True)),
    ("R2_reject_supply_25pct", "Reject-fruit supply only (25% of 2022 Chocó output, 1,536 t/yr)",
     dict(supply_mult=0.25)),
    ("R3_gasifier_capex_50pct", "Gasifier and bagasse-dryer capital at 50% of estimate",
     dict(gasif_capex_f=0.5)),
    ("R3_gasifier_capex_25pct", "Gasifier and bagasse-dryer capital at 25% of estimate",
     dict(gasif_capex_f=0.25)),
    ("R3_gasifier_capex_25pct_export", "Gasifier capital at 25% and surplus power sold at the diesel tariff",
     dict(gasif_capex_f=0.25, export_elec=True)),
    ("R4_hub_price_x3", "Citric acid and xanthan prices x3 (regional food-grade premium)",
     dict(hub_price_mult={"Ácido cítrico": 3.0, "Xantana": 3.0})),
    ("R4_core_bromelain_4p5", "Core bromelain yield 4.5 kg/t (upper bound of the proposal range)",
     dict(core_brom_kg_t=4.5)),
    ("R4_powder_price_x2", "Nutraceutical powder price x2 (80,000 COP/kg)",
     dict(powder_price_kg=80_000.0)),
]


def _row(key, label, s, t0):
    p, tea = s["products"], s["tea"]
    rb = s["ledger"]["rev_breakdown_MM"]
    return dict(
        key=key, label=label, status=s["status"], margin_MM=round(s["obj"], 2), dual_MM=round(s["dual_bound"], 2),
        gap_pct=round(s["gap"] * 100, 3), FCI_MM=round(tea["FCI_MM"], 1), NPV_MM=round(tea["NPV_MM"], 1),
        MIRR_pct=round(tea["MIRR_pct"], 2), contrib_gap_pct=round(tea["reconciliation"]["contrib_gap_pct"], 4),
        fruit_t=round(p["fruta_t"], 1), leaves_t=round(p.get("hojas_t", 0.0), 1),
        vinegar_m3=round(p.get("vinagre_granel_m3", 0.0), 1), wine_to_vinegar_m3=round(p.get("vino_a_vinagre_m3", 0.0), 1),
        bromelain_peel_kg=round(p.get("enzima_kg", 0.0), 1), bromelain_core_kg=round(p.get("bromelaina_corazon_kg", 0.0), 1),
        powder_t=round(p.get("polvo_t", 0.0), 2), citric_kg=round(p.get("citrico_kg", 0.0), 1),
        xanthan_kg=round(p.get("xantana_kg", 0.0), 1), elec_gas_kWh=round(p.get("elec_gas_kWh", 0.0), 0),
        gwp_net_t=round(p["gwp_net_t"], 1), rev_hub_MM=round(rb.get("hub", 0.0), 1), rev_core_MM=round(rb.get("core", 0.0), 1),
        sizes={k: v for k, v in s["sizes"].items() if v != "no"}, solve_s=round(time.time() - t0, 1),
    )


def main():
    db = json.load(open(RES_JSON, encoding="utf-8"))
    base = db["A_core"]["central_no_spec"]
    hint = dict(base["sizes"], turno3=base.get("turno3", 0))
    rows = []
    for key, label, over in VARIANTS:
        t0 = time.time()
        cfg = mv.V15Config(**{**BASE, **over, "time_limit": TL})
        s = mv.build_and_solve_v15(cfg, hint=hint if key != "R2_reject_supply_25pct" else None)
        r = _row(key, label, s, t0)
        rows.append(r)
        print(f"{key}: margen {r['margin_MM']:.1f} gap {r['gap_pct']:.2f}% VPN {r['NPV_MM']:.0f} fruta {r['fruit_t']:.0f} "
              f"hojas {r['leaves_t']:.0f} kWh_gas {r['elec_gas_kWh']:.0f} hub {r['rev_hub_MM']:.0f} corazón {r['rev_core_MM']:.0f}",
              flush=True)
    db = json.load(open(RES_JSON, encoding="utf-8"))   # releer por si otro proceso escribió
    db["R_reformulation"] = dict(
        base=dict(margin_MM=round(base["obj"], 2), gap_pct=round(base["gap"] * 100, 3),
                  NPV_MM=round(base["tea"]["NPV_MM"], 1), fruit_t=round(base["products"]["fruta_t"], 1)),
        variants=rows,
    )
    json.dump(db, open(RES_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    print("Bloque R_reformulation guardado en", RES_JSON)


if __name__ == "__main__":
    main()
