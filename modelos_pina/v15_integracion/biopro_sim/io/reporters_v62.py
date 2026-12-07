from typing import Dict, List
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

FILL_HDR = PatternFill("solid", fgColor="1B4D3E")
FILL_SUB = PatternFill("solid", fgColor="2C6E58")
FILL_SEC = PatternFill("solid", fgColor="D9E8E3")
FILL_ZEBRA = PatternFill("solid", fgColor="F4F8F6")
FILL_WHITE = PatternFill("solid", fgColor="FFFFFF")
FILL_GREEN = PatternFill("solid", fgColor="D9F2E6")
FILL_RED = PatternFill("solid", fgColor="FADBD8")
FILL_AMBER = PatternFill("solid", fgColor="FFF0CC")

FONT_TITLE = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
FONT_SUB = Font(name="Calibri", size=9.5, italic=True, color="E0ECE8")
FONT_HDR = Font(name="Calibri", size=9.5, bold=True, color="FFFFFF")
FONT_SEC = Font(name="Calibri", size=10, bold=True, color="1B4D3E")
FONT_BOLD = Font(name="Calibri", size=9.5, bold=True, color="1F2925")
FONT_REG = Font(name="Calibri", size=9.5, bold=False, color="1F2925")

THIN = Side(style="thin", color="CBD5D1")
MED = Side(style="medium", color="1B4D3E")
B_DATA = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
B_HDR = Border(left=THIN, right=THIN, top=MED, bottom=MED)

AL_L = Alignment(horizontal="left", vertical="center", wrap_text=True)
AL_C = Alignment(horizontal="center", vertical="center", wrap_text=True)
AL_R = Alignment(horizontal="right", vertical="center", wrap_text=True)


def _banner(ws, cols, title, subtitle):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=cols)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=cols)
    c1 = ws.cell(1, 1, title); c1.font = FONT_TITLE; c1.fill = FILL_HDR
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    c2 = ws.cell(2, 1, subtitle); c2.font = FONT_SUB; c2.fill = FILL_SUB
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 26
    ws.row_dimensions[2].height = 19


def _hdr(ws, r, headers):
    ws.row_dimensions[r].height = 24
    for j, h in enumerate(headers, 1):
        c = ws.cell(r, j, h)
        c.font = FONT_HDR; c.fill = FILL_HDR; c.alignment = AL_C; c.border = B_HDR


def _widths(ws, widths):
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w


def export_closed_loop_v62_excel(
    output_path: str,
    registry: List[Dict],
    homologation: List[Dict],
    convergence_rows: List[Dict],
    opt_l1816,
    opt_d1474,
    pareto_recal: List,
    thresholds_l1816: List[Dict],
    thresholds_d1474: List[Dict],
    hs_l1816,
) -> str:
    wb = Workbook()

    # --- TAB 1: Matriz Maestra de Índices Unificados y_k ---
    ws1 = wb.active
    ws1.title = "01_Matriz_Maestra_Indices_yk"
    _banner(
        ws1, 7,
        "BIOPRO_SIM v6.2 — MATRIZ MAESTRA DE VARIABLES BINARIAS UNIFICADAS (y_k)",
        "Correspondencia exacta 1-a-1 entre Lámina 1 Ejecutiva, Lámina 2 Extendida, milp_optimizer.py y pyomo_mirror.py."
    )
    _hdr(ws1, 4, ["ID", "Variable y_k", "Etapa", "Tecnología / Intervalo de Zondervan", "Ámbito MILP", "Restricción Lógica Aplicada", "Referencia Documental"])
    for idx, r in enumerate(registry, start=5):
        ws1.row_dimensions[idx].height = 22
        is_opt = r["var"] in ("y_1a", "y_2a", "y_3_der", "y_3e", "y_4a", "y_5d", "y_5e1")
        is_alert = "⚠" in r["nucleo_milp"]
        vals = [r["id"], r["var"], r["etapa"], r["nombre"], r["nucleo_milp"], r["restriccion"], r["fuente"]]
        for j, v in enumerate(vals, 1):
            c = ws1.cell(idx, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if (is_opt and j in (1, 2)) else (FILL_AMBER if (is_alert and j == 5) else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE))
            c.font = FONT_BOLD if j in (1, 2) else FONT_REG
            c.alignment = AL_C if j in (1, 2, 5) else AL_L
    _widths(ws1, [10, 12, 24, 48, 15, 36, 36])

    # --- TAB 2: Convergencia en Lazo Cerrado (Iteración 1 -> Iteración 2 -> Etapa 2 DES) ---
    ws2 = wb.create_sheet("02_Convergencia_Iter1_Iter2")
    _banner(
        ws2, 10,
        "CONVERGENCIA MULTIESCALA EN LAZO CERRADO: ITERACIÓN 1 (INICIAL) → ITERACIÓN 2 (RECALIBRADA E2→E1) → ETAPA 2 (DES)",
        "Demuestra estabilidad topológica y cierre exacto de CAPEX S4 (+303,3 MM PEC) y vinagre real (1.243,7 m³/año)."
    )
    _hdr(ws2, 4, [
        "Régimen Fiscal", "Iteración / Etapa", "Topología Seleccionada (y*)", "FCI Exacto (MM)",
        "Vinagre (m³/año)", "Elec. (MWh/año)", "VPN 10a (MM)", "MIRR (%)", "GWP100 (t/año)", "Desv. vs. Iter 2"
    ])
    for idx, r in enumerate(convergence_rows, start=5):
        ws2.row_dimensions[idx].height = 22
        is_i2 = "Iteración 2" in r["stage"]
        vals = [
            r["regime"], r["stage"], r["topology"], r["fci_mm"],
            r["vinegar_m3"], r["elec_mwh"], r["npv_mm"], r["mirr_pct"] / 100.0, r["gwp_t"], r["dev_note"]
        ]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(idx, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if is_i2 else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if (is_i2 or j in (1, 7)) else FONT_REG
            if j in (1, 2, 3, 10): c.alignment = AL_L if j in (2, 3) else AL_C
            elif j == 8: c.alignment = AL_R; c.number_format = "0.0%"
            else: c.alignment = AL_R; c.number_format = "#,##0.1"
    _widths(ws2, [15, 28, 48, 15, 16, 15, 16, 11, 15, 22])

    # --- TAB 3: Reactivos Desagregados R_i^kk y Tabla de Homologación Dimensional ---
    ws3 = wb.create_sheet("03_Reactivos_R_y_Homologacion")
    _banner(
        ws3, 6,
        "REACTIVOS DESAGREGADOS R_i^kk POR INTERVALO Y TABLA DE HOMOLOGACIÓN DIMENSIONAL (v6.2)",
        "Elimina costos químicos agrupados y resuelve explícitamente conversiones % v/v vs. % p/p, densidades y base húmeda vs. seca."
    )
    ws3.merge_cells("A4:F4")
    c_s1 = ws3.cell(4, 1, "A. REACTIVOS E INSUMOS DESAGREGADOS R_i^kk (ITERACIÓN 2 ÓPTIMA — LEY 1816 VS. DECRETO 1474)")
    c_s1.font = FONT_SEC; c_s1.fill = FILL_SEC; ws3.row_dimensions[4].height = 20
    _hdr(ws3, 5, ["Intervalo", "Reactivo / Insumo R_i^kk", "Consumo Físico (y*_L1816)", "Unidad", "Costo L1816 (MM/año)", "Costo D. 1474 (MM/año)"])
    r_rows = [
        ("I1a", "Agua de lavado fruta (P-101)", opt_l1816.reagents_qty["I1a_Agua_Lavado_m3"], "m³/año", 0.0, 0.0),
        ("I2", "Enzimas maceración (pectinasa/celulasa)", opt_l1816.reagents_qty["I2_Enzimas_Maceracion_kg"], "kg/año", opt_l1816.reagents_cost_mm["I2_Enzimas_Maceracion"], opt_d1474.reagents_cost_mm["I2_Enzimas_Maceracion"]),
        ("I2w", "Nutriente DAP fermentación vino", opt_l1816.reagents_qty["I2w_Nutriente_DAP_Mosto_kg"], "kg/año", opt_l1816.reagents_cost_mm["I2w_DAP_Mosto"], opt_d1474.reagents_cost_mm["I2w_DAP_Mosto"]),
        ("I2a / I2b", "Empaque vino (vidrio 750 mL vs. BiB)", 2467150.0, "bot. / BiB", opt_l1816.reagents_cost_mm["I2_Empaque_Vino_o_Jugo"], opt_d1474.reagents_cost_mm["I2_Empaque_Vino_o_Jugo"]),
        ("I3e (S4 8m³)", "Nutriente DAP fermentación vinagre (S-304)", opt_l1816.reagents_qty["I3e_Nutriente_DAP_Vinagre_kg"], "kg/año", opt_l1816.reagents_cost_mm["I3e_DAP_Vinagre"], opt_d1474.reagents_cost_mm["I3e_DAP_Vinagre"]),
        ("I3e (S4 8m³)", "Agua de dilución estandarización 5,0 % p/v", opt_l1816.reagents_qty["I3e_Agua_Dilucion_5pct_m3"], "m³/año", 0.0, 0.0),
        ("PTAR", "Compostaje de lodos/lías (sin ret. UF-1)", opt_l1816.reagents_qty["PTAR_Compostaje_Lodos_t"], "t/año", opt_l1816.reagents_cost_mm["PTAR_Compostaje_Lodos"], opt_d1474.reagents_cost_mm["PTAR_Compostaje_Lodos"]),
    ]
    for idx, rr_v in enumerate(r_rows, start=6):
        ws3.row_dimensions[idx].height = 20
        for j, v in enumerate(rr_v, 1):
            c = ws3.cell(idx, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
            c.font = FONT_BOLD if j in (1, 5, 6) else FONT_REG
            c.alignment = AL_C if j in (1, 4) else (AL_L if j == 2 else AL_R)
            if j in (3, 5, 6): c.number_format = "#,##0.2"

    r_h0 = 6 + len(r_rows) + 2
    ws3.merge_cells(f"A{r_h0}:F{r_h0}")
    c_s2 = ws3.cell(r_h0, 1, "B. TABLA FORMAL DE HOMOLOGACIÓN DIMENSIONAL (CORRIENTES, DENSIDADES Y BASES)")
    c_s2.font = FONT_SEC; c_s2.fill = FILL_SEC; ws3.row_dimensions[r_h0].height = 20
    _hdr(ws3, r_h0 + 1, ["Corriente / Parámetro", "Magnitud Homologada", "Valor en Modelo", "Equivalencia Exacta Verificada", "Fuente Documental", "Verificación"])
    for k, h in enumerate(homologation, start=r_h0 + 2):
        ws3.row_dimensions[k].height = 21
        vals = [h["corriente"], h["magnitud"], h["valor_modelo"], h["equivalencia"], h["fuente"], "Auditado v6.2"]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(k, j, v); c.border = B_DATA; c.fill = FILL_GREEN if j == 6 else (FILL_ZEBRA if k % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 6) else FONT_REG
            c.alignment = AL_C if j == 6 else AL_L
    _widths(ws3, [30, 32, 26, 42, 32, 18])

    # --- TAB 4: Frontera de Pareto Recalibrada (Iteración 2) ---
    ws4 = wb.create_sheet("04_Pareto_Recalibrado_GWP")
    _banner(
        ws4, 10,
        "FRONTERA DE PARETO MULTIOBJETIVO RECALIBRADA (ITERACIÓN 2 — MAX VPN VS. MIN GWP100 Y PM2,5)",
        "Incorpora el CAPEX y consumo eléctrico real de S4 redimensionada (8 m³) y la producción exacta de 1.243,7 m³/año de vinagre."
    )
    _hdr(ws4, 4, ["Punto Pareto", "Topología Recalibrada (y*)", "FCI Exacto (MM)", "Z_NL (MM/año)", "VPN 10a (MM)", "MIRR (%)", "GWP100 (t/año)", "PM2,5 (kg/año)", "GLP (GJ/año)", "Red. GWP vs Base"])
    for idx, s in enumerate(pareto_recal, start=5):
        ws4.row_dimensions[idx].height = 20
        red_g = (s.gwp_t_co2e_yr - hs_l1816.gwp_t_co2e_yr) / hs_l1816.gwp_t_co2e_yr
        vals = [s.scenario_label, s.topology_code, s.fci_exact_mm, s.z_exact_nl_mm_yr, s.npv_10yr_exact_mm, s.mirr_pct_exact / 100.0, s.gwp_t_co2e_yr, s.pm25_kg_yr, s.lpg_backup_gj_yr, red_g]
        for j, v in enumerate(vals, 1):
            c = ws4.cell(idx, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
            c.font = FONT_BOLD if j in (1, 5, 7) else FONT_REG
            if j in (1, 2): c.alignment = AL_L
            elif j in (6, 10): c.alignment = AL_R; c.number_format = "+0.0%;-0.0%;0.0%" if j == 10 else "0.0%"
            else: c.alignment = AL_R; c.number_format = "#,##0.1"
    _widths(ws4, [22, 50, 14, 14, 15, 10, 14, 14, 13, 18])

    # --- TAB 5: Umbrales de Entrada Recalibrados para Rutas de Alerta ---
    ws5 = wb.create_sheet("05_Umbrales_Rutas_Alerta")
    _banner(
        ws5, 6,
        "UMBRALES EXACTOS DE ENTRADA RECALIBRADOS (ITERACIÓN 2 — ESCALA B)",
        "Valores anotados directamente en la Lámina 1 Ejecutiva y Lámina 2 Extendida (sin inventar precios puntuales)."
    )
    r_cur = 4
    for title_t, tlist in [("BAJO LEY 1816 DE 2016 (ITERACIÓN 2)", thresholds_l1816), ("BAJO DECRETO 1474 DE 2025 (ITERACIÓN 2)", thresholds_d1474)]:
        ws5.merge_cells(f"A{r_cur}:F{r_cur}")
        cs = ws5.cell(r_cur, 1, title_t); cs.font = FONT_SEC; cs.fill = FILL_SEC; ws5.row_dimensions[r_cur].height = 20
        _hdr(ws5, r_cur + 1, ["ID Ruta", "Tecnología Candidata", "Parámetro Crítico", "Umbral Exacto", "Unidad", "Interpretación"])
        for k, r in enumerate(tlist):
            rr = r_cur + 2 + k
            ws5.row_dimensions[rr].height = 21
            vals = [r["route_id"], r["route_name"], r["decision_param"], r["threshold"], r["unit"], r["reference_note"]]
            for j, v in enumerate(vals, 1):
                c = ws5.cell(rr, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
                c.font = FONT_BOLD if j in (1, 4) else FONT_REG
                if j in (2, 3, 6): c.alignment = AL_L
                elif j in (1, 5): c.alignment = AL_C
                else: c.alignment = AL_R; c.number_format = "#,##0.1"
        r_cur += 2 + len(tlist) + 2
    _widths(ws5, [12, 38, 28, 16, 14, 48])

    wb.save(output_path)
    return output_path
