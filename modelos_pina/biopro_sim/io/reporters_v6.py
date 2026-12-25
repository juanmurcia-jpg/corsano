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


def _hdr(ws, row_idx, headers):
    ws.row_dimensions[row_idx].height = 24
    for j, h in enumerate(headers, 1):
        c = ws.cell(row_idx, j, h)
        c.font = FONT_HDR; c.fill = FILL_HDR; c.alignment = AL_C; c.border = B_HDR


def _widths(ws, widths):
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w


def export_synthesis_milp_v6_excel(
    output_path: str,
    hs_l1816,
    hs_d1474,
    top5_l1816: List,
    top5_d1474: List,
    scale_results: Dict,
    pareto_front: List,
    thresholds_l1816: List[Dict],
    thresholds_d1474: List[Dict],
) -> str:
    wb = Workbook()

    # --- TAB 1: Certificación Top-5 (Ley 1816 vs D. 1474) + Handshake v5.3 ---
    ws1 = wb.active
    ws1.title = "01_Top5_Certificacion_NL"
    _banner(
        ws1, 11,
        "BIOPRO_SIM v6.0 — ETAPA 1 SÍNTESIS MILP (HIGHS) + CERTIFICACIÓN EXACTA NO LINEAL (Q^0,6)",
        "Cortes enteros Top-5 bajo Ley 1816 y Decreto 1474/2025 comparados contra la planta fija v5.3 (Handshake <0,1% error)."
    )
    r_cur = 4
    for title_blk, hs, top_list in [
        ("RÉGIMEN 1: LEY 1816 DE 2016 (ESCALA B = 6.146 t/año)", hs_l1816, top5_l1816),
        ("RÉGIMEN 2: DECRETO 1474 DE 2025 / ESTRÉS FISCAL (ESCALA B = 6.146 t/año)", hs_d1474, top5_d1474),
    ]:
        ws1.merge_cells(f"A{r_cur}:K{r_cur}")
        cs = ws1.cell(r_cur, 1, title_blk); cs.font = FONT_SEC; cs.fill = FILL_SEC
        ws1.row_dimensions[r_cur].height = 20
        _hdr(ws1, r_cur + 1, [
            "Ranking", "Topología Seleccionada (y*)", "PEC PWL (MM)", "PEC NL Exacto",
            "Error PWL %", "FCI Exacto (MM)", "Z_MILP (MM/año)", "Z_NL Exacto",
            "VPN 10a Exacto (MM)", "GWP100 (t/año)", "PM2,5 (kg/año)"
        ])
        all_rows = [hs] + top_list
        for idx, s in enumerate(all_rows):
            rr = r_cur + 2 + idx
            ws1.row_dimensions[rr].height = 20
            is_best = idx == 1
            is_hs = idx == 0
            vals = [
                "Base Fija v5.3" if is_hs else s.scenario_label, s.topology_code,
                s.pec_pwl_mm, s.pec_exact_nl_mm, s.pwl_capex_error_pct / 100.0, s.fci_exact_mm,
                s.z_milp_mm_yr, s.z_exact_nl_mm_yr, s.npv_10yr_exact_mm, s.gwp_t_co2e_yr, s.pm25_kg_yr
            ]
            for j, v in enumerate(vals, 1):
                c = ws1.cell(rr, j, v); c.border = B_DATA
                c.fill = FILL_GREEN if is_best else (FILL_AMBER if is_hs else (FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE))
                c.font = FONT_BOLD if (is_best or is_hs or j in (1, 9)) else FONT_REG
                if j == 2: c.alignment = AL_L
                elif j == 1: c.alignment = AL_C
                elif j == 5: c.alignment = AL_R; c.number_format = "+0.00%;-0.00%;0.00%"
                else: c.alignment = AL_R; c.number_format = "#,##0.1"
        r_cur += 2 + len(all_rows) + 2
    _widths(ws1, [14, 48, 13, 13, 12, 14, 15, 14, 17, 14, 14])

    # --- TAB 2: Multi-Escala (Escalas A, B y C) ---
    ws2 = wb.create_sheet("02_Optimos_MultiEscala_ABC")
    _banner(
        ws2, 11,
        "SÍNTESIS ÓPTIMA MULTI-ESCALA (ESCALA A: 1.277 t | ESCALA B: 6.146 t | ESCALA C: 10.000 t/año)",
        "Economías de escala Q^0,6 certificadas (brecha PWL vs. NL < 0,6 % en todo el dominio)."
    )
    _hdr(ws2, 4, [
        "Escala", "Régimen Fiscal", "Topología Óptima Global (y*)", "FCI Exacto (MM)",
        "Error PWL %", "EBITDA (MM/año)", "VPN 10a (MM)", "MIRR (%)", "GWP100 (t/año)", "PM2,5 (kg/año)", "Empleos Directos"
    ])
    rr = 5
    for sc_lbl, d_reg in scale_results.items():
        for reg_f, s in d_reg.items():
            ws2.row_dimensions[rr].height = 21
            fl = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
            vals = [
                sc_lbl, reg_f, s.topology_code, s.fci_exact_mm, s.pwl_capex_error_pct / 100.0,
                s.ebitda_mm_yr, s.npv_10yr_exact_mm, s.mirr_pct_exact / 100.0,
                s.gwp_t_co2e_yr, s.pm25_kg_yr, s.direct_jobs
            ]
            for j, v in enumerate(vals, 1):
                c = ws2.cell(rr, j, v); c.border = B_DATA
                c.fill = (FILL_GREEN if s.npv_10yr_exact_mm > 0 else FILL_RED) if j == 7 else fl
                c.font = FONT_BOLD if j in (1, 7) else FONT_REG
                if j in (1, 3): c.alignment = AL_L
                elif j in (2, 11): c.alignment = AL_C
                elif j in (5, 8): c.alignment = AL_R; c.number_format = "0.0%"
                else: c.alignment = AL_R; c.number_format = "#,##0.1"
            rr += 1
    _widths(ws2, [20, 14, 48, 15, 12, 15, 15, 10, 14, 14, 15])

    # --- TAB 3: Frontera de Pareto ε-Constraint (Max Z vs Min GWP100) ---
    ws3 = wb.create_sheet("03_Frontera_Pareto_GWP")
    _banner(
        ws3, 10,
        "FRONTERA DE PARETO MULTIOBJETIVO ε-CONSTRAINT (MAX VPN VS. MIN GWP100 Y PM2,5 — ESCALA B, LEY 1816)",
        "Traza las transiciones tecnológicas óptimas desde el óptimo económico hasta la mínima huella de carbono."
    )
    _hdr(ws3, 4, [
        "Punto Pareto", "Topología Óptima (y*)", "FCI Exacto (MM)", "Z_NL (MM/año)",
        "VPN 10a (MM)", "MIRR (%)", "GWP100 (t/año)", "PM2,5 (kg/año)", "GLP (GJ/año)", "Reducción GWP vs Base"
    ])
    for idx, s in enumerate(pareto_front, start=5):
        ws3.row_dimensions[idx].height = 20
        red_gwp = (s.gwp_t_co2e_yr - hs_l1816.gwp_t_co2e_yr) / hs_l1816.gwp_t_co2e_yr
        vals = [
            s.scenario_label, s.topology_code, s.fci_exact_mm, s.z_exact_nl_mm_yr,
            s.npv_10yr_exact_mm, s.mirr_pct_exact / 100.0, s.gwp_t_co2e_yr, s.pm25_kg_yr, s.lpg_backup_gj_yr, red_gwp
        ]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(idx, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
            c.font = FONT_BOLD if j in (1, 5, 7) else FONT_REG
            if j in (1, 2): c.alignment = AL_L
            elif j in (6, 10): c.alignment = AL_R; c.number_format = "+0.0%;-0.0%;0.0%" if j == 10 else "0.0%"
            else: c.alignment = AL_R; c.number_format = "#,##0.1"
    _widths(ws3, [22, 50, 14, 14, 15, 10, 14, 14, 13, 18])

    # --- TAB 4: Umbrales de Entrada (Switch Thresholds) para Rutas de Alerta [⚠] ---
    ws4 = wb.create_sheet("04_Umbrales_Rutas_Alerta")
    _banner(
        ws4, 6,
        "UMBRALES EXACTOS DE ENTRADA (SWITCH THRESHOLDS) PARA RUTAS DE ALERTA [⚠] — ESCALA B",
        "Evita inventar precios puntuales: identifica el precio mínimo o CAPEX máximo exacto para entrar en y*."
    )
    r_cur = 4
    for title_t, tlist in [
        ("BAJO LEY 1816 DE 2016", thresholds_l1816),
        ("BAJO DECRETO 1474 DE 2025", thresholds_d1474),
    ]:
        ws4.merge_cells(f"A{r_cur}:F{r_cur}")
        cs = ws4.cell(r_cur, 1, title_t); cs.font = FONT_SEC; cs.fill = FILL_SEC
        ws4.row_dimensions[r_cur].height = 20
        _hdr(ws4, r_cur + 1, ["ID Ruta", "Tecnología Candidata", "Parámetro Crítico", "Umbral Exacto", "Unidad", "Interpretación Económica"])
        for k, r in enumerate(tlist):
            rr = r_cur + 2 + k
            ws4.row_dimensions[rr].height = 21
            vals = [r["route_id"], r["route_name"], r["decision_param"], r["threshold"], r["unit"], r["reference_note"]]
            for j, v in enumerate(vals, 1):
                c = ws4.cell(rr, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
                c.font = FONT_BOLD if j in (1, 4) else FONT_REG
                if j in (2, 3, 6): c.alignment = AL_L
                elif j in (1, 5): c.alignment = AL_C
                else: c.alignment = AL_R; c.number_format = "#,##0.1"
        r_cur += 2 + len(tlist) + 2
    _widths(ws4, [12, 38, 28, 16, 14, 48])

    wb.save(output_path)
    return output_path
