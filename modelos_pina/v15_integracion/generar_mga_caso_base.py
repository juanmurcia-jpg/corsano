"""
Libro DNP MGA Web Fase II del caso base (results/v15/MGA_FaseII_v15.xlsx).

Reemplaza la versión que usaba el escenario exploratorio de especialidades y RPC uniformes sin fuente
(capital 0,82; mano de obra 0,60; insumos 0,85; productos 0,95). Ahora el libro describe el caso base
(A_core.central_no_spec) y toma la evaluación económica y social del puente privado -> social de
puente_social_acv.py (bloque V_alcance_acv_social de cifras_v15.json):
  1. Evaluacion_Financiera        TEA privado del caso base (WACC real 10 %).
  2. Evaluacion_Economica_Social  Puente paso a paso, variantes y precios cuenta del DNP con su fuente.
  3. Impacto_Territorial          Compra regional de fruta (M4) y empleo del caso base.
  4. DoE_WP1_WP8_GoNoGo           Hoja de ruta experimental; WP2 y WP7 ajustados al caso base (vino en botella,
                                  vinagre de vino y de jugo de cáscara, impuesto de la Ley 1816 corregido).

No resuelve ningún modelo: solo lee cifras_v15.json. Correr desde modelos_pina:
    python3 v15_integracion/generar_mga_caso_base.py
"""
import json
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
RES_JSON = os.path.join(PARENT, "results", "v15", "cifras_v15.json")
MGA_PATH = os.path.join(PARENT, "results", "v15", "MGA_FaseII_v15.xlsx")

H1 = Font(bold=True, size=13, color="1F4E79")
BOLD = Font(bold=True)
ITAL = Font(italic=True, color="595959")
HDR_FILL = PatternFill("solid", fgColor="D9E1F2")
ACCENT_FILL = PatternFill("solid", fgColor="E2EFDA")
DEC1 = "#,##0.0"
DEC2 = "0.00"
DEC3 = "0.000"
PCT = "0.0%"
PCT2 = "0.00%"

# Traducción de las etiquetas en inglés del bloque V (las mismas de las Tablas 5.12.13b y 5.12.13c de la tesis).
PASOS_ES = {
    "Private NPV (after income tax, 10% real WACC)": ("VPN privado (después de renta, WACC real 10 %)",
                                                       "TEA del caso base (reglas de flujo de tea_burk)"),
    "Income tax treated as a transfer": ("Impuesto de renta como transferencia", "Se retira la renta del 35 %"),
    "Local property taxes treated as a transfer": ("Impuestos locales como transferencia",
                                                   "Se retira el 3 % anual del FCI"),
    "Social discount rate 9% real": ("Tasa social de descuento 9 % real", "Resolución DNP 1092 de 2022, art. 1"),
    "Capital at accounting prices": ("Capital a precios cuenta", "Equipo 0,792; obra e instalación 0,905"),
    "Labour at accounting prices": ("Mano de obra a precios cuenta", "Operarios 0,722; supervisión 1,018"),
    "Inputs at accounting prices": ("Insumos a precios cuenta",
                                    "Fruta 0,995; vidrio 0,933; químicos 0,924; diésel 0,900; GLP 0,990"),
    "Carbon externality (corrected LCA baseline)": ("Externalidad de carbono (línea base ACV corregida)", None),
    "Excise reclassified as a transfer (v3 treatment)": ("Impuesto al consumo como transferencia (tratamiento v3)",
                                                         "Se retira el impuesto de los costos mientras sigue dentro del ingreso"),
}
VARIANTES_ES = {
    "As published in v3 (uniform RPC, excise as transfer, old LCA baseline)":
        "Publicado en la v3 (RPC uniformes, impuesto como transferencia, línea base ACV anterior)",
    "Bridge, excise as a transfer": "Puente, impuesto al consumo como transferencia",
    "Bridge, excise kept as a social cost (recommended)": "Puente, impuesto al consumo como costo social (recomendado)",
    "Recommended, carbon at 0 COP/t": "Recomendado, carbono a 0 COP/t",
    "Recommended, carbon at 500,000 COP/t": "Recomendado, carbono a 500 000 COP/t",
    "Recommended, carbon with the v3 LCA baseline": "Recomendado, carbono con la línea base ACV de la v3",
    "Recommended, wine valued at the import RPC 0.643": "Recomendado, vino a la RPC de importación 0,643",
}
RPC_ES = {
    "equipo": "Maquinaria y equipo de proceso", "obra": "Obra civil e instalación",
    "mano_obra": "Mano de obra rural (operarios)", "supervision": "Supervisión calificada",
    "fruta": "Fruta fresca (piña)", "panela": "Panela", "envase": "Envase de vidrio",
    "quimicos": "Químicos orgánicos básicos", "diesel": "Diésel para generación", "glp": "GLP",
    "servicios": "Agua, efluentes y compostaje", "vino_sens": "Vino (sensibilidad: bien importado)",
}

DOE_ROWS = [
    ('WP', 'Work Package', 'Months', 'Experimental Design (DoE)', 'Key Parameter Validated', 'Go / No-Go Criterion'),
    ('WP1', 'Whole-Plant Feedstock & Residue Characterization', 'M1–M3', 'Stratified 4-quarter sampling (Chocó tabugana & la chocoana cultivars + pesticide residue screen)', 'Fruit 45/30/10/15%, sugar titer (resolving 158.8 g/L), leaf density (t/ha), crown LHV_ar', 'Fermentable sugar >= 115 g/L; pesticide residues < MRL; crown LHV_ar >= 1,800 MJ/t'),
    ('WP2', 'Fruit-Must Wine & Peel-Juice Vinegar Fermentation', 'M2–M5', '2^3 factorial (yeast dose x DAP x temperature) on Chocó pulp must in 5 L bioreactors with ethanol, residual sugar and biomass time courses; 5 L acetator runs on diverted wine and peel juice', 'Must-to-wine ethanol yield and kinetics behind 369 m³/yr of bottled wine; acetic yield of diverted wine and peel juice behind 3,000 m³/yr of bulk vinegar', 'Wine meets NTC/INVIMA specs for bottled wine; vinegar >= 4.00% w/v AcOH (NTC 2188) at the design panela dose'),
    ('WP3', 'Green Carrageenan Bromelain Recovery (Option B)', 'M3–M6', 'CCD (pH 4.0-5.5 x carrageenan 0.15-0.35% x T 4-15 C); Kjeldahl TN + CDU activity', 'Active protein (1.32 vs 3.00 g/L) & SD retention (>=85%)', 'Active protein >= 2.2 g/L & >= 1,200 GDU/g (else defer Option B)'),
    ('WP4', 'W1 Vacuum Dealcoholization (<0.5% v/v)', 'M4–M7', 'Vacuum rectification trials (40-50 C, 60-100 mbar) + GC-MS aroma + consumer market test', 'Residual EtOH < 0.45% v/v; yield >= 92%; verified commercial price', 'EtOH < 0.50% & confirmed off-take price/volume'),
    ('WP5', 'V1 Balsamic Formulation & V2/V3 Certified Oak', 'M5–M8', 'Culinary syrup Brix/acidity map; 30-d FSC/FDA toasted oak (Q. petraea/Q. alba) + 0.5% own fiber', 'NTC 2188 4.00% AcOH floor; 180-d suspension stability', 'Zero phase separation & NTC 2188 microbiological compliance'),
    ('WP6', 'Pilot ZNI Thermal & Aeration-Cut Audit', 'M6–M9', '500 L acetator controlled 5-60 s air-cut + 7.5 C glycol loop test (benchmark vs Emde 2017)', '6-ODE mortality/productivity curve & HL/HG >= 1.25', 'ATS transfer <= 15 s; full productivity recovery after 15 s cut'),
    ('WP7', 'INVIMA Sanitary Registry & Wine Excise (Law 1816)', 'M7–M11', 'INVIMA registration and labeling dossiers for bottled pineapple wine, bulk pineapple vinegar, peel flour and bromelain; excise registration with the Chocó departmental tax office (Law 1816/2016, arts. 19–20); binding written DIAN ruling on W1/V1/V2-V3 only if the exploratory specialties are pursued', 'Excise per bottle under the departmental ordinance in force vs. 4,220 COP/bottle of Eq. 3.34; registration route, time and cost per product', 'INVIMA registrations granted & excise confirmed at <= 4,220 COP/bottle (Eq. 3.34), else the base case re-run at the confirmed rate'),
    ('WP8', 'Atrato Siting, EPC Quotes & Financial Close', 'M10–M12', 'Atrato river bathymetry/flood hydrology, vendor EPC quotes (+/-15%), MGA Phase III, off-take MoUs', 'Updated FCI, bulk-vinegar freight & >=60% contracted demand', 'Base-case NPV > 0 & verified demand -> GO Phase 2 (2027-2030 build)'),
]


def es(x, d=1, sign=False):
    """Número con formato colombiano para los textos: espacio de miles y coma decimal."""
    t = f"{x:+,.{d}f}" if sign else f"{x:,.{d}f}"
    return t.replace(",", " ").replace(".", ",")


def _table(ws, rows, start, num_cols, fmt_col=None, widths=None, highlight=None):
    """Escribe una tabla con encabezado; fmt_col(row) -> formato numérico por fila."""
    for r_i, row in enumerate(rows, start=start):
        for c_i, val in enumerate(row, start=1):
            cell = ws.cell(row=r_i, column=c_i, value=val)
            if r_i == start:
                cell.font = BOLD
                cell.fill = HDR_FILL
            elif isinstance(val, (int, float)) and c_i in num_cols:
                cell.number_format = fmt_col(row, c_i) if fmt_col else DEC1
            if highlight and r_i > start and highlight(row):
                cell.font = BOLD
                cell.fill = ACCENT_FILL
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    return start + len(rows)


def build(db, path=MGA_PATH):
    c = db["A_core"]["central_no_spec"]
    tea, pr = c["tea"], c["products"]
    V = db["V_alcance_acv_social"]
    m4, m9, m10 = V["M4_alcance"], V["M9_acv"], V["M10_puente_social"]
    rec = next(v for v in m10["variantes"] if v["variant"].startswith("Bridge, excise kept as a social cost"))
    trf = next(v for v in m10["variantes"] if v["variant"].startswith("Bridge, excise as a transfer"))
    priv = m10["pasos"][0]

    wb = Workbook()

    # ---------------------------------------------------------------- 1. Evaluación financiera (caso base)
    ws1 = wb.active
    ws1.title = "Evaluacion_Financiera"
    ws1["A1"] = "DNP MGA Web Fase II — Evaluación financiera del caso base (precios de mercado, COP 2026)"
    ws1["A1"].font = H1
    ws1["A2"] = ("Caso base reconciliado: vino embotellado y vinagre a granel, sin especialidades "
                 "(A_core.central_no_spec), biorrefinería regional de fruta de piña del Chocó.")
    fin = [
        ("Parámetro / indicador", "Valor", "Unidad", "Fuente / regla"),
        ("Fruta comprada", m4["compra_t"], "t/año", f"{es(m4['cuota_compra_pct'], 1)} % de la oferta 2022 del Chocó (EVA/UPRA)"),
        ("Precio de la fruta", m4["precio_fruta_base_COP_kg"], "COP/kg", "Supuesto [S]; umbral de VPN = 0 en "
         f"{es(m4['precio_fruta_umbral_COP_kg'], 0)} COP/kg"),
        ("Inversión de capital fijo (FCI)", tea["FCI_MM"], "MM COP", "MILP v15 + factores de Lang (Burk)"),
        ("  de la cual, equipo comprado", tea["purchase_MM"], "MM COP", "Costo de equipos del MILP"),
        ("Capital de trabajo", tea["WC_MM"], "MM COP", "Un mes de costos de operación"),
        ("Ingresos anuales (año 2–10, 95 % vendido)", tea["revenue_MM"], "MM COP/año", "Vino embotellado y vinagre a granel"),
        ("Impuesto al consumo (Ley 1816 de 2016, arts. 19–20)", m10["excise_MM_anio"], "MM COP/año",
         "4 220 COP/botella, ec. 3.34 corregida"),
        ("Costos variables (incluye impuesto al consumo)", tea["var_MM"], "MM COP/año", "Fruta, envase, químicos, energía, impuesto"),
        ("Costos fijos de operación", tea["fixed_MM"], "MM COP/año", "Nómina, supervisión, mantenimiento, impuestos locales"),
        ("  de los cuales, mano de obra", tea["labor_MM"], "MM COP/año", f"{tea['workers']} empleos directos"),
        ("EBITDA anual estabilizado (año 2–10)", tea["ebitda_MM"], "MM COP/año", "Ingresos − costos variables − costos fijos"),
        ("Tasa de descuento financiera (real)", 0.10, "/año", "WACC real sin apalancamiento (Burk)"),
        ("VPN financiero", tea["NPV_MM"], "MM COP", "Horizonte 10 años, renta 35 %, año 1 al 50 %"),
        ("TIR financiera", priv["IRR_pct"] / 100.0, "%", "Flujo privado del puente (réplica exacta del TEA)"),
        ("TIR modificada (MIRR)", tea["MIRR_pct"] / 100.0, "%", "TEA del caso base"),
        ("Período de recuperación simple", tea["payback_yr"], "años", "TEA del caso base"),
        ("Período de recuperación descontado", tea["payback_disc_yr"], "años", "TEA del caso base"),
    ]

    def fmt1(row, c_i):
        return PCT2 if row[2] in ("%", "/año") else ("#,##0" if row[2] == "COP/kg" else DEC1)

    n = _table(ws1, fin, 4, {2}, fmt1, highlight=lambda r: r[0].startswith("VPN financiero"))
    ws1.cell(row=n + 1, column=1, value="[S] supuesto sin dato de campo; ver Tabla 5.12.1c y Sección 5.12.6 de la tesis.").font = ITAL
    for col, w in (("A", 50), ("B", 16), ("C", 14), ("D", 58)):
        ws1.column_dimensions[col].width = w

    # ---------------------------------------------------------------- 2. Evaluación económica y social (puente)
    ws2 = wb.create_sheet("Evaluacion_Economica_Social")
    ws2["A1"] = "DNP MGA Web Fase II — Evaluación económica y social del caso base (TSD 9 % real, Res. DNP 1092 de 2022)"
    ws2["A1"].font = H1
    ws2["A2"] = ("Puente de la evaluación privada a la social, un ajuste a la vez (puente_social_acv.py; "
                 "Tabla 5.12.13b de la tesis). Variante recomendada: impuesto al consumo como costo social.")
    rows = [("Paso del puente", "VPN (MM COP)", "Cambio (MM COP)", "TIR", "RBC", "Nota")]
    for s in m10["pasos"]:
        lab, note = PASOS_ES.get(s["step"], (s["step"], s["note"]))
        if note is None:
            note = (f"GWP neto corregido {es(m9['net_corr_25_t'], 1, sign=True)} t CO2e/año × 250 000 COP/t [S] = "
                    f"{es(m10['carbono_MM_anio'], 1, sign=True)} MM COP/año")
        rows.append((lab, s["NPV_MM"], s["delta_MM"], s["IRR_pct"] / 100.0, s["RBC"], note))

    def fmt2(row, c_i):
        return {2: DEC1, 3: '+#,##0.0;-#,##0.0;0.0', 4: PCT2, 5: DEC2}[c_i]

    n = _table(ws2, rows, 4, {2, 3, 4, 5}, fmt2,
               highlight=lambda r: r[0].startswith("Externalidad de carbono"))
    ws2.cell(row=n, column=1, value=("El paso resaltado es la variante recomendada (impuesto al consumo como costo "
                                     "social); el último paso muestra el tratamiento de la v3.")).font = ITAL

    n += 2
    ws2.cell(row=n, column=1, value="Variantes del VPN social (VPNS)").font = BOLD
    rows = [("Variante", "VPNS (MM COP)", "TIRS", "RBC", "Criterio MGA")]
    for v in m10["variantes"]:
        ok = "Cumple (VPNS > 0, TIRS > 9 %, RBC > 1)" if (v["NPV_MM"] > 0 and v["IRR_pct"] > 9 and v["RBC"] > 1) else "No cumple"
        rows.append((VARIANTES_ES.get(v["variant"], v["variant"]), v["NPV_MM"], v["IRR_pct"] / 100.0, v["RBC"], ok))
    n = _table(ws2, rows, n + 1, {2, 3, 4}, lambda r, c_i: {2: DEC1, 3: PCT2, 4: DEC2}[c_i],
               highlight=lambda r: r[0].endswith("(recomendado)"))

    n += 1
    ws2.cell(row=n, column=1, value="Precios cuenta (razones precio cuenta, RPC) y parámetros").font = BOLD
    rows = [("Rubro", "RPC", "Fuente")]
    for k, v in m10["rpc"].items():
        rows.append((RPC_ES.get(k, k), v["valor"], v["fuente"]))
    rows += [
        ("Tasa social de descuento", m10["sdr_pct"] / 100.0, "Resolución DNP 1092 de 2022, art. 1 (9 % real)"),
        ("Precio sombra del carbono (COP/t CO2e)", m10["scc_COP_t"],
         "Supuesto [S]: el DNP no publica un precio oficial; ~60 USD/t a TRM 4 150"),
        ("Impuesto al consumo (MM COP/año)", m10["excise_MM_anio"],
         f"Costo social en la variante recomendada; la v3 usaba {es(m10['excise_v3_MM_anio'], 1)}"),
        ("Externalidad de carbono (MM COP/año)", m10["carbono_MM_anio"],
         "Negativo = costo social; GWP neto con la línea base corregida (M9)"),
    ]

    def fmt3(row, c_i):
        v = row[1]
        if isinstance(v, float) and v < 1.1 and row[0] != "Externalidad de carbono (MM COP/año)":
            return PCT if row[0].startswith("Tasa") else DEC3
        return DEC1

    n = _table(ws2, rows, n + 1, {2}, fmt3)
    n += 1
    ws2.cell(row=n, column=1, value="Diferencias con la evaluación publicada en la v3").font = BOLD
    for i, d in enumerate(m10["diferencias_v3"], start=1):
        ws2.cell(row=n + i, column=1, value=f"{i}. {d}").alignment = Alignment(wrap_text=False)
    ws2.cell(row=n + len(m10["diferencias_v3"]) + 2, column=1,
             value=("Pendiente: el puente social del escenario exploratorio de especialidades no está calculado; "
                    "este libro cubre solo el caso base.")).font = ITAL
    for col, w in (("A", 58), ("B", 16), ("C", 16), ("D", 12), ("E", 10), ("F", 62)):
        ws2.column_dimensions[col].width = w

    # ---------------------------------------------------------------- 3. Impacto territorial (caso base)
    ws3 = wb.create_sheet("Impacto_Territorial")
    ws3["A1"] = "Indicadores territoriales del caso base — Chocó (biorrefinería regional de fruta)"
    ws3["A1"].font = H1
    com = m4["fruta_comercial_t"]
    comp = m4["fruta_comercial_pct"]
    rows = [
        ("Indicador", "Valor", "Unidad", "Fuente / nota"),
        ("Oferta de piña del Chocó, 2022", m4["choco_2022_t"], "t/año", "Evaluaciones agropecuarias municipales (UPRA)"),
        ("Fruta comprada por la planta", m4["compra_t"], "t/año", f"{es(m4['cuota_compra_pct'], 1)} % de la oferta"),
        ("Fruta de rechazo disponible (25 % de pérdida)", m4["rechazo_t"]["piso_25"], "t/año", "Piso de pérdida poscosecha"),
        ("Fruta de rechazo disponible (35 % de pérdida)", m4["rechazo_t"]["techo_35"], "t/año", "Techo de pérdida poscosecha"),
        ("Fruta de grado comercial comprada (rechazo 25 %)", com["con_rechazo_25"], "t/año", f"{es(comp['con_rechazo_25'], 1)} % de la compra"),
        ("Fruta de grado comercial comprada (rechazo 35 %)", com["con_rechazo_35"], "t/año", f"{es(comp['con_rechazo_35'], 1)} % de la compra"),
        ("Pago anual a productores por la fruta", m4["pago_fruta_MM"], "MM COP/año",
         f"{es(m4['precio_fruta_base_COP_kg'], 0)} COP/kg [S]"),
        ("Precio de la fruta con VPN = 0", m4["precio_fruta_umbral_COP_kg"], "COP/kg", "Tornado del caso base"),
        ("VPN con fruta a precio alto (reoptimizado)", m4["npv_fruta_alta_reopt_MM"], "MM COP",
         f"{es(m4['precio_fruta_alto_COP_kg'], 0)} COP/kg; compra {es(m4['fruta_comprada_fruta_alta_t'], 1)} t/año"),
        ("VPN con solo fruta de rechazo", m4["solo_rechazo"]["NPV_MM"], "MM COP",
         f"{es(m4['solo_rechazo']['fruta_procesada_t'], 0)} t/año procesadas; FCI {es(m4['solo_rechazo']['FCI_MM'], 1)} MM COP"),
        ("Empleos directos en planta", tea["workers"], "empleos", "Nómina del TEA del caso base"),
        ("Masa salarial de operarios", tea["labor_MM"], "MM COP/año", "Sin supervisión"),
        ("Hojas recolectadas", 0.0, "t/año", "El caso base no usa hojas"),
        ("Vino desviado a vinagre", m4["vino_a_vinagre_pct"] / 100.0, "%",
         f"{es(m4['vino_a_vinagre_m3'], 1)} de {es(m4['vino_total_m3'], 1)} m³/año"),
        ("Participación del vinagre en el ingreso", m4["ingreso_vinagre_pct"] / 100.0, "%", "Vinagre a granel"),
    ]

    def fmt4(row, c_i):
        return PCT if row[2] == "%" else ("#,##0" if row[2] in ("COP/kg", "empleos") else DEC1)

    n = _table(ws3, rows, 3, {2}, fmt4)
    ws3.cell(row=n + 1, column=1, value=("La planta compite con el mercado de fruta fresca por la mayor parte de la "
                                         "cosecha; el precio de compra requiere acuerdos con productores (Sección 2.1.2).")).font = ITAL
    for col, w in (("A", 50), ("B", 16), ("C", 14), ("D", 62)):
        ws3.column_dimensions[col].width = w

    # ---------------------------------------------------------------- 4. DoE (WP2 y WP7 del caso base)
    ws4 = wb.create_sheet("DoE_WP1_WP8_GoNoGo")
    ws4["A1"] = "Phase 1 (12-Month Pre-FID) Experimental Validation Roadmap (DoE WP1–WP8) & Go/No-Go Gates"
    ws4["A1"].font = H1
    _table(ws4, DOE_ROWS, 3, set())
    for col, w in (("A", 8), ("B", 34), ("C", 10), ("D", 38), ("E", 34), ("F", 38)):
        ws4.column_dimensions[col].width = w

    wb.save(path)
    return dict(path=path, vpns_MM=rec["NPV_MM"], tirs_pct=rec["IRR_pct"], rbc=rec["RBC"],
                vpns_transfer_MM=trf["NPV_MM"], npv_privado_MM=priv["NPV_MM"])


if __name__ == "__main__":
    db = json.load(open(RES_JSON, encoding="utf-8"))
    res = build(db)
    print(f"  MGA Fase II del caso base -> {res['path']}")
    print(f"  VPN privado {es(res['npv_privado_MM'], 1)} | VPNS recomendado {es(res['vpns_MM'], 1)} "
          f"(TIRS {es(res['tirs_pct'], 2)} %, RBC {es(res['rbc'], 2)}) | VPNS con impuesto como transferencia "
          f"{es(res['vpns_transfer_MM'], 1)}")
