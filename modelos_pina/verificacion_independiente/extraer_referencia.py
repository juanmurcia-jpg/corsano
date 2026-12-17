"""Reads the figures the independent check is compared against.

This is the only file of the package that touches the main model: it imports it to itemise the purchase cost
of each selected unit into the components the main model adds up, and copies the base-case results from
results/v15/cifras_v15.json. The independent calculation (balances.py, costos_libro.py, economia.py) never
imports it or the main model.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(HERE)
SALIDA = os.path.join(RAIZ, "results", "v15", "referencia_modelo_principal.json")


def extraer():
    sys.path.insert(0, RAIZ)
    sys.path.insert(0, os.path.join(RAIZ, "v15_integracion"))
    import milp_v15 as mv
    import datos as DT
    import planta_trl9 as pt

    caso = json.load(open(os.path.join(RAIZ, "results", "v15", "cifras_v15.json"), encoding="utf-8"))["A_core"]["central_no_spec"]
    b = mv.buy_cop
    MM = 1e-6
    q_ferm = 1 * mv.VF / mv.T_PROC * mv.HEAT_KW_PER_M3H * 1.1
    q_peel = 1 * mv.VF / mv.T_PEEL * mv.HEAT_KW_PER_M3H * 1.1
    acid_rate = 10.0 * mv.ACET_PROD / 24.0
    comp = {
        "Frente": {"lavado_seleccion": b("lavado_seleccion", 2), "peladora_descorazonadora": b("peladora_descorazonadora", 2)},
        "Prensa": {"prensa_banda": b("prensa_banda", 2), "trituradora": b("trituradora", 2),
                   "macerador_camisa": b("macerador_camisa", 2 / 1.06 * 1.2)},
        "Clarificación": {"flotador_mosto": b("flotador_mosto", 1)},
        "Estabilización": {"dosificador_SO2": b("dosificador_SO2", 1)},
        "Bodega": {"fermentadores_2x10": mv.ferm_cost_cop(2), "chiller": b("chiller", q_ferm),
                   "centrifuga_discos": b("centrifuga_discos", 1 * mv.VF / mv.T_PROC * 1.5),
                   "filtro_cartuchos": b("filtro_cartuchos", 1 * mv.VF / mv.T_PROC * 1.5),
                   "propagador": b("propagador", 0.5)},
        "Secador": {"secador_banda": b("secador_banda", 100), "quemador": b("caldera", 100 * 3.2 / 3.6 * 1.1),
                    "molino_tamiz": b("molino_tamiz", 100 / 1000.0 / mv.DRY_W * mv.FLOUR_PC * 1000.0),
                    "empacadora": b("empacadora", 1)},
        "Almacén de mosto": {"tanque_pulmon": b("tanque_pulmon", 10)},
        "Embotelladora": {"embotelladora": b("embotelladora", 500)},
        "Bodega cáscara": {"fermentadores_2x10": mv.ferm_cost_cop(2), "chiller": b("chiller", q_peel)},
        "Acetificador": {"acetador": b("acetador", 10),
                         "chiller": b("chiller", acid_rate * mv.ACID_HEAT / 3.6 * 1.1),
                         "grupo_electrogeno": b("grupo_electrogeno", mv.AERATION_KW_M3 * 10 * 1.25 + acid_rate * mv.ACID_HEAT / 3.6 / 4.0),
                         "centrifuga_espuma": b("centrifuga_espuma", 1), "lavador_gases": b("lavador_gases", 1),
                         "MF_vinagre": b("MF_vinagre", acid_rate / mv.VIN_ACID * 1000.0 / 100.0)},
        "Caldera de corona": {"caldera": 1.3 * b("caldera", 100),
                              "astilladora": b("astilladora_secador_biomasa", 100 * 3.6 / mv.CROWN_MJ_T)},
        "Tanques vino": {"tanque_guarda": b("tanque_guarda", 100)},
        "Tanques vinagre": {"tanque_guarda": b("tanque_guarda", 300)},
        "Enzima cáscara": {"precipitacion_carragenina": DT.val("carr_ppt_pec_ref_MM") * 1e6 * (1200 / 1220.0) ** 0.6,
                           "secado_aspersion": DT.val("carr_sd_pec_ref_MM") * 1e6 * (1200 / 1220.0) ** 0.6},
        "Auxiliares fijos": {e.get("name", e.get("cat", "aux")): mv.tb.equipment_cost(e, mv.C)[0] for e in mv.FIXED_AUX_EQS},
    }
    comp = {u: {k: v * MM for k, v in d.items()} for u, d in comp.items()}
    total = sum(sum(d.values()) for d in comp.values())
    ref = dict(
        nota="Purchase costs (MM COP 2026) itemised with the main model's own functions; base case from cifras_v15.json",
        compras_MM=comp, compras_total_MM=total, compras_caso_MM=caso["ledger"]["purchase_MM"],
        products=caso["products"], ledger=caso["ledger"], tea=caso["tea"], fiscal=caso["fiscal"], sizes=caso["sizes"],
        constantes=dict(kwh_unit=mv.KWH_UNIT, elec_aux=mv.ELEC_AUX, q_mac_MJ_t=mv.Q_MAC, q_cake_MJ_t=mv.Q_CAKE,
                        dry_w=mv.DRY_W, crown_MJ_t=mv.CROWN_MJ_T, acet_prod=mv.ACET_PROD, aeration_kw_m3=mv.AERATION_KW_M3,
                        rho_juice=mv.cp.RHO_JUICE, A_WINE=mv.A_WINE, A_PJ=mv.A_PJ, A_AZ=mv.A_AZ, lang=mv.LANG,
                        ipp=mv.C["IPP_base"] / mv.C["IPP_2024"]),
        catalogo_USD={k: dict(ref=list(pt.CAT[k]["ref"]), n=pt.CAT[k]["n"]) for k in
                      ("tanque_guarda", "tanque_pulmon", "acetador", "chiller", "prensa_banda", "secador_banda", "caldera")},
    )
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(ref, f, ensure_ascii=False, indent=1)
    return ref


if __name__ == "__main__":
    r = extraer()
    print(f"purchase itemised {r['compras_total_MM']:.1f} MM COP vs base case {r['compras_caso_MM']:.1f}")
    for u, d in r["compras_MM"].items():
        print(f"  {u:20s} {sum(d.values()):8.1f}  " + ", ".join(f"{k} {v:.1f}" for k, v in d.items()))
