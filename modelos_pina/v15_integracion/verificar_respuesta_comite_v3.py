#!/usr/bin/env python3
"""verificar_respuesta_comite_v3.py

Comprueba que las cifras de respuesta_comite/Respuesta_al_Comite.md (tablas 0.1
y 1 y secciones 1.1 a 2) coinciden con results/v15/cifras_v15.json, y que la
respuesta cuenta bien las marcas PENDING y las citas secundarias de la tesis v3.

Uso (desde modelos_pina/):
    python3 v15_integracion/verificar_respuesta_comite_v3.py

Sale con código 1 si alguna cifra no coincide o no aparece en la respuesta.
No resuelve ningún modelo: solo lee archivos.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CIFRAS = RAIZ / "results" / "v15" / "cifras_v15.json"
RESPUESTA = RAIZ / "respuesta_comite" / "Respuesta_al_Comite.md"
TESIS = RAIZ / "respuesta_comite" / "Tesis_v3_Unificada_EN.md"


def obtener(d, ruta: str):
    o = d
    for parte in ruta.split("/"):
        o = o[int(parte)] if isinstance(o, list) else o[parte]
    return o


def es(x: float, dec: int) -> str:
    """Formato de la respuesta: espacio fino de miles y coma decimal."""
    signo = "−" if x < 0 else ""
    s = f"{abs(x):,.{dec}f}".replace(",", " ").replace(".", ",")
    return signo + s


# (etiqueta, ruta en cifras_v15.json, decimales con que la cita la respuesta)
DIRECTAS = [
    ("Fruta comprada (t/año)", "V_alcance_acv_social/M4_alcance/compra_t", 1),
    ("Oferta regional (t/año)", "V_alcance_acv_social/M4_alcance/choco_2022_t", 0),
    ("Cuota de compra (%)", "V_alcance_acv_social/M4_alcance/cuota_compra_pct", 1),
    ("Botellas", "A_core/central_no_spec/products/botellas_clasico", 0),
    ("Vinagre a granel (m³)", "A_core/central_no_spec/products/vinagre_granel_m3", 0),
    ("Harina (t)", "A_core/central_no_spec/products/harina_vendida_t", 1),
    ("Bromelina (kg)", "A_core/central_no_spec/products/enzima_kg", 1),
    ("Margen MILP", "A_core/central_no_spec/obj", 1),
    ("Cota dual", "A_core/central_no_spec/dual_bound", 1),
    ("FCI", "A_core/central_no_spec/tea/FCI_MM", 1),
    ("VPN caso base", "A_core/central_no_spec/tea/NPV_MM", 1),
    ("TIRM (%)", "A_core/central_no_spec/tea/MIRR_pct", 2),
    ("P(VPN>0)", "I_stochastic_mc_evei/mc_no_spec/P_pos", 3),
    ("Impuesto por botella", "A_core/central_no_spec/fiscal/excise_bot", 1),
    ("GWP neto corregido 25 %", "V_alcance_acv_social/M9_acv/net_corr_25_t", 1),
    ("GWP neto corregido 35 %", "V_alcance_acv_social/M9_acv/net_corr_35_t", 1),
    ("GWP neto sin crédito", "V_alcance_acv_social/M9_acv/net_sin_credito_t", 1),
    ("GWP neto línea base anterior", "V_alcance_acv_social/M9_acv/net_v3_t", 1),
    ("Descomposición 90", "V_alcance_acv_social/M9_acv/decomp_sensibilidad/0/gwp_net_corr_t", 1),
    ("Descomposición 190", "V_alcance_acv_social/M9_acv/decomp_sensibilidad/1/gwp_net_corr_t", 1),
    ("Descomposición 290", "V_alcance_acv_social/M9_acv/decomp_sensibilidad/2/gwp_net_corr_t", 1),
    ("Rechazo quemado", "V_alcance_acv_social/M9_acv/decomp_sensibilidad/3/gwp_net_corr_t", 1),
    ("VPN social (impuesto como costo)", "V_alcance_acv_social/M10_puente_social/variantes/2/NPV_MM", 1),
    ("VPN social (impuesto como transferencia)", "V_alcance_acv_social/M10_puente_social/variantes/1/NPV_MM", 1),
    ("VPN social publicado en una versión intermedia", "V_alcance_acv_social/M10_puente_social/variantes/0/NPV_MM", 1),
    ("RBC social", "V_alcance_acv_social/M10_puente_social/variantes/2/RBC", 2),
    ("R1: VPN", "R_reformulation/variants/0/NPV_MM", 1),
    ("R1: fruta", "R_reformulation/variants/0/fruit_t", 0),
    ("R1: hojas", "R_reformulation/variants/0/leaves_t", 1),
    ("Fiscal: específico ×3", "C_fiscal/1/no_spec_opt/NPV_MM", 1),
    ("Fiscal: decreto IVA 5 %", "C_fiscal/2/no_spec_opt/NPV_MM", 1),
    ("Fiscal: decreto IVA 19 %", "C_fiscal/3/no_spec_opt/NPV_MM", 1),
    ("Fiscal: proyecto 2026", "C_fiscal/4/no_spec_opt/NPV_MM", 1),
    ("Impuesto específico ×3", "C_fiscal/1/excise_bot", 0),
    ("Impuesto decreto IVA 5 %", "C_fiscal/2/excise_bot", 0),
    ("Impuesto decreto IVA 19 %", "C_fiscal/3/excise_bot", 0),
    ("Impuesto proyecto 2026", "C_fiscal/4/excise_bot", 0),
    ("H1: peor orden secuencial", "U_hipotesis_caso_base/H1/orders/1/NPV_MM", 1),
    ("H1: diferencia del mejor orden (%)", "U_hipotesis_caso_base/H1/best_diff_pct", 3),
    ("H1: diseño de experto", "U_hipotesis_caso_base/H1/expert_NPV_MM", 1),
    ("H2: VPN con autonomía total", "U_hipotesis_caso_base/H2/sweep/5/NPV_MM", 1),
    ("H2: brecha con autonomía (%)", "U_hipotesis_caso_base/H2/sweep/5/gap_pct", 2),
    ("H2: F con diésel", "U_hipotesis_caso_base/H2_flex/diesel_backup/F", 3),
    ("H2: F con autonomía", "U_hipotesis_caso_base/H2_flex/autonomy_100/F", 3),
    ("Bietapa: VSS (cota inferior)", "U_hipotesis_caso_base/ST/VSS_lb_margin_MM", 2),
    ("Bietapa: EVPI (cota superior)", "U_hipotesis_caso_base/ST/EVPI_ub_margin_MM", 2),
    ("Bietapa: VPN esperado del diseño base", "U_hipotesis_caso_base/ST/RP_NPV_MM", 1),
    ("Tornado: 12 parámetros P(VPN>0)", "T_tornado_caso_base/mc_extended_12/P_pos", 3),
    ("M4: fruta comercial con rechazo 25 % (%)", "V_alcance_acv_social/M4_alcance/fruta_comercial_pct/con_rechazo_25", 1),
    ("M4: fruta comercial con rechazo 35 % (%)", "V_alcance_acv_social/M4_alcance/fruta_comercial_pct/con_rechazo_35", 1),
    ("M4: planta solo con rechazo", "V_alcance_acv_social/M4_alcance/solo_rechazo/NPV_MM", 1),
]

# Cifras que la respuesta redondea a enteros a partir de la clave indicada.
REDONDEADAS = [
    ("Umbral de fruta (COP/kg)", "T_tornado_caso_base/tornado/1/zero_NPV_threshold", 0),
    ("Umbral de flete (COP/L)", "T_tornado_caso_base/tornado/4/zero_NPV_threshold", 0),
    ("Fruta a 1 100 COP/kg, re-optimizado", "T_tornado_caso_base/reopt/fruit_high/NPV_MM", 0),
    ("Flete de 900 COP/L, re-optimizado", "T_tornado_caso_base/reopt/freight_high/NPV_MM", 0),
    ("Sin línea de bromelina: VPN", "T_tornado_caso_base/reopt/bprice_low/NPV_MM", 0),
    ("Sin línea de bromelina: FCI", "T_tornado_caso_base/reopt/bprice_low/FCI_MM", 0),
    ("Impuesto vigente (Tabla 5.12.3)", "C_fiscal/0/excise_bot", 0),
]

# Cifras que la tesis calcula a partir de listas del JSON.
def derivadas(d):
    u = d["U_hipotesis_caso_base"]
    g = [r["NPV_MM"] for r in u["H4"]["grid"]]
    sweep = u["H2"]["sweep"][5]
    return [
        ("H4: celdas con VPN > 0", f"{sum(1 for v in g if v > 0)} de {len(g)}"),
        ("H4: amplitud por demanda", es(max(g) - min(g), 0)),
        ("H2: margen perdido (cota)", es(u["H1"]["sim_margin_MM"] - sweep["dual_MM"], 1)),
        ("TIRS (%)", es(d["V_alcance_acv_social"]["M10_puente_social"]["variantes"][2]["IRR_pct"], 1)),
    ]

# Cifras que la respuesta toma del texto de la tesis (se comprueba que la tesis las dice).
EN_LA_TESIS = [
    ("6 161", "6,161 MM COP"),
    ("84 MM COP", "at most 84 MM COP"),
    ("68 945", "68,945–227,158"),
    ("227 158", "68,945–227,158 COP/t"),
    ("673 539", "673,539 COP/t"),
    ("421 170", "421,170 COP/t"),
    ("393 903", "393,903 COP/t"),
    ("23,56 %", "23.56"),
]


def main() -> int:
    d = json.loads(CIFRAS.read_text(encoding="utf-8"))
    resp = RESPUESTA.read_text(encoding="utf-8")
    tesis = TESIS.read_text(encoding="utf-8")
    fallos = 0

    def revisar(etiqueta, texto):
        nonlocal fallos
        ok = texto in resp
        fallos += not ok
        print(f"{'OK ' if ok else 'NO '} {etiqueta}: {texto}")

    for etiqueta, ruta, dec in DIRECTAS + REDONDEADAS:
        valor = obtener(d, ruta)
        if ruta.endswith("P_pos"):
            texto = f"{valor:.3f}".replace(".", ",")
        else:
            texto = es(valor, dec)
        revisar(etiqueta, texto)
    for etiqueta, texto in derivadas(d):
        revisar(etiqueta, texto)
    for en_resp, en_tesis in EN_LA_TESIS:
        ok = en_resp in resp and en_tesis in tesis
        fallos += not ok
        print(f"{'OK ' if ok else 'NO '} tesis dice «{en_tesis}», respuesta «{en_resp}»")

    pendientes = len(re.findall("⟦PENDING", tesis))
    citas = len(re.findall(r"cited by (Ebrahimi|Iakovchenko|Murcia Palacios|Quesada Salas)", tesis))
    for etiqueta, n, texto in [("Marcas PENDING en la tesis", pendientes, f"{pendientes} marca{'' if pendientes == 1 else 's'}"),
                                ("Citas secundarias", citas, f"{citas} citas secundarias")]:
        revisar(f"{etiqueta} ({n})", texto)

    print(f"\n{'Todo coincide.' if not fallos else f'{fallos} cifras no coinciden.'}")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
