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
FILL_AMBER = PatternFill("solid", fgColor="FFF0CC")
FILL_RED = PatternFill("solid", fgColor="FADBD8")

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


def export_specialty_v63_excel(
    output_path: str,
    summary_sols: List,
    scale_v62: Dict,
    scale_v63: Dict,
    pf_v62_l: List,
    pf_v63_l: List,
    pf_v63_d: List,
    th_l1816: List[Dict],
    th_d1474: List[Dict],
    registry: List[Dict],
) -> str:
    wb = Workbook()

    # Tab 1: Portfolio Comparison (v6.2 Base vs v6.3 Capped 30% vs v6.3 Uncapped)
    ws1 = wb.active
    ws1.title = "01_Portafolio_Especialidades"
    _banner(
        ws1, 12,
        "BIOPRO_SIM v6.3 — COMPARATIVA DE PORTAFOLIO CON ESPECIALIDADES (MORATA 2022 & BEKATOROU 2020)",
        "Escala B (6.146 t/año) | Evaluación bajo Ley 1816 y Decreto 1474/2025 | CAPEX PWL 5 segmentos (error <0,6 %)."
    )
    _hdr(ws1, 4, [
        "Escenario", "Régimen", "Topología Seleccionada (y*)", "FCI Exacto (MM)", "Error PWL %",
        "Ing. Netos (MM)", "OPEX (MM)", "EBITDA (MM)", "VPN 10a (MM)", "MIRR (%)", "GWP100 (t/año)", "PM2,5 (kg/año)"
    ])
    for i, s in enumerate(summary_sols, start=5):
        ws1.row_dimensions[i].height = 24
        is_cap = "Acotado" in s.scenario_label
        vals = [
            s.scenario_label, s.fiscal_regime, s.topology_code, s.fci_exact_mm, s.pwl_capex_error_pct / 100.0,
            s.net_revenue_mm_yr, s.total_opex_mm_yr, s.ebitda_mm_yr, s.npv_10yr_exact_mm,
            s.mirr_pct_exact / 100.0, s.gwp_t_co2e_yr, s.pm25_kg_yr
        ]
        for j, v in enumerate(vals, 1):
            c = ws1.cell(i, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if is_cap else (FILL_ZEBRA if i % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if (is_cap or j in (1, 9)) else FONT_REG
            if j in (1, 3): c.alignment = AL_L
            elif j == 2: c.alignment = AL_C
            elif j in (5, 10): c.alignment = AL_R; c.number_format = "0.0%"
            else: c.alignment = AL_R; c.number_format = "#,##0.1"
    _widths(ws1, [22, 14, 52, 15, 12, 15, 14, 14, 15, 10, 14, 14])

    # Tab 2: Multi-Scale A/B/C (v6.2 vs v6.3 Capped 30%)
    ws2 = wb.create_sheet("02_MultiEscala_ABC_v63")
    _banner(
        ws2, 10,
        "IMPACTO MULTI-ESCALA (ESCALA A: 1.277 t | ESCALA B: 6.146 t | ESCALA C: 10.000 t/año)",
        "Compara Núcleo v6.2 vs. Especialidades v6.3 (30 % cota de mercado) con certificación Q^0,6."
    )
    _hdr(ws2, 4, [
        "Escala", "Régimen", "FCI v6.2 (MM)", "VPN v6.2 (MM)", "FCI v6.3 (MM)",
        "Error PWL v6.3", "VPN v6.3 (MM)", "MIRR v6.3 (%)", "Delta VPN (MM)", "GWP v6.3 (t/año)"
    ])
    rr = 5
    for sc_lbl in scale_v63.keys():
        for reg_f in ("ley_1816", "decreto_1474"):
            s2 = scale_v62[sc_lbl][reg_f]
            s3 = scale_v63[sc_lbl][reg_f]
            ws2.row_dimensions[rr].height = 21
            vals = [
                sc_lbl.replace("\n", " "), reg_f,
                s2.fci_exact_mm, s2.npv_10yr_exact_mm, s3.fci_exact_mm,
                s3.pwl_capex_error_pct / 100.0, s3.npv_10yr_exact_mm,
                s3.mirr_pct_exact / 100.0, s3.npv_10yr_exact_mm - s2.npv_10yr_exact_mm, s3.gwp_t_co2e_yr
            ]
            for j, v in enumerate(vals, 1):
                c = ws2.cell(rr, j, v); c.border = B_DATA
                c.fill = FILL_GREEN if j in (7, 9) else (FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE)
                c.font = FONT_BOLD if j in (1, 7, 9) else FONT_REG
                if j == 1: c.alignment = AL_L
                elif j == 2: c.alignment = AL_C
                elif j in (6, 8): c.alignment = AL_R; c.number_format = "0.0%"
                else: c.alignment = AL_R; c.number_format = "#,##0.1"
            rr += 1
    _widths(ws2, [24, 14, 14, 15, 14, 13, 15, 12, 16, 15])

    # Tab 3: Pareto Front Shift (v6.2 vs v6.3 Ley 1816 & Decreto 1474)
    ws3 = wb.create_sheet("03_Pareto_Comparativo")
    _banner(
        ws3, 9,
        "FRONTERA DE PARETO ε-CONSTRAINT COMPARATIVA (v6.2 NÚCLEO VS. v6.3 ESPECIALIDADES 30 %)",
        "Orden de mérito eco-eficiente: V1 (Glaseado en PET squeeze) sobrevive hasta GWP = 843 t CO2e/año."
    )
    r_cur = 4
    for title_p, pfl in [
        ("A. FRONTERA PARETO v6.3 ESPECIALIDADES 30 % — LEY 1816", pf_v63_l),
        ("B. FRONTERA PARETO v6.3 ESPECIALIDADES 30 % — DECRETO 1474/2025", pf_v63_d),
        ("C. REFERENCIA FRONTERA PARETO v6.2 NÚCLEO — LEY 1816", pf_v62_l),
    ]:
        ws3.merge_cells(f"A{r_cur}:I{r_cur}")
        cs = ws3.cell(r_cur, 1, title_p); cs.font = FONT_SEC; cs.fill = FILL_SEC; ws3.row_dimensions[r_cur].height = 20
        _hdr(ws3, r_cur + 1, ["Punto", "Topología (y*)", "FCI (MM)", "Z_NL (MM/a)", "VPN 10a (MM)", "MIRR (%)", "GWP100 (t/a)", "PM2,5 (kg/a)", "GLP (GJ/a)"])
        for k, s in enumerate(pfl):
            rr = r_cur + 2 + k
            ws3.row_dimensions[rr].height = 20
            vals = [s.scenario_label, s.topology_code, s.fci_exact_mm, s.z_exact_nl_mm_yr, s.npv_10yr_exact_mm, s.mirr_pct_exact / 100.0, s.gwp_t_co2e_yr, s.pm25_kg_yr, s.lpg_backup_gj_yr]
            for j, v in enumerate(vals, 1):
                c = ws3.cell(rr, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
                c.font = FONT_BOLD if j in (1, 5, 7) else FONT_REG
                if j in (1, 2): c.alignment = AL_L
                elif j == 6: c.alignment = AL_R; c.number_format = "0.0%"
                else: c.alignment = AL_R; c.number_format = "#,##0.1"
        r_cur += 2 + len(pfl) + 2
    _widths(ws3, [22, 56, 13, 13, 15, 10, 13, 13, 12])

    # Tab 4: Switch Thresholds v6.3
    ws4 = wb.create_sheet("04_Umbrales_Entrada_v63")
    _banner(
        ws4, 6,
        "UMBRALES EXACTOS DE ENTRADA (SWITCH THRESHOLDS) — ESPECIALIDADES v6.3 Y RUTAS DE ALERTA",
        "Precios mínimos ex-planta o PVP para entrar a la topología óptima y* (bisección exacta sobre MILP)."
    )
    r_cur = 4
    for t_lbl, tlist in [("LEY 1816 DE 2016", th_l1816), ("DECRETO 1474 DE 2025", th_d1474)]:
        ws4.merge_cells(f"A{r_cur}:F{r_cur}")
        cs = ws4.cell(r_cur, 1, t_lbl); cs.font = FONT_SEC; cs.fill = FILL_SEC; ws4.row_dimensions[r_cur].height = 20
        _hdr(ws4, r_cur + 1, ["ID", "Producto / Ruta", "Parámetro Crítico", "Umbral Exacto", "Unidad", "Margen / Lectura"])
        for k, r in enumerate(tlist):
            rr = r_cur + 2 + k
            ws4.row_dimensions[rr].height = 21
            vals = [r["route_id"], r["route_name"], r["decision_param"], r["threshold"], r["unit"], r["reference_note"]]
            for j, v in enumerate(vals, 1):
                c = ws4.cell(rr, j, v); c.border = B_DATA; c.fill = FILL_GREEN if k < 4 else (FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE)
                c.font = FONT_BOLD if j in (1, 4) else FONT_REG
                if j in (2, 3, 6): c.alignment = AL_L
                elif j in (1, 5): c.alignment = AL_C
                else: c.alignment = AL_R; c.number_format = "#,##0.1"
        r_cur += 2 + len(tlist) + 2
    _widths(ws4, [13, 44, 28, 16, 13, 48])

    # Tab 5: Master Binary Registry (26 variables y_k)
    ws5 = wb.create_sheet("05_Registro_26_Variables_yk")
    _banner(ws5, 7, "REGISTRO MAESTRO DE 26 VARIABLES BINARIAS UNIFICADAS (v6.3)", "Sincronizado con milp_optimizer.py y pyomo_mirror.py.")
    _hdr(ws5, 4, ["ID", "Variable", "Etapa", "Tecnología / Producto", "Ámbito MILP", "Restricción Lógica", "Fuente"])
    for idx, r in enumerate(registry, start=5):
        ws5.row_dimensions[idx].height = 21
        is_new = "v6.3" in r["nucleo_milp"]
        vals = [r["id"], r["var"], r["etapa"], r["nombre"], r["nucleo_milp"], r["restriccion"], r["fuente"]]
        for j, v in enumerate(vals, 1):
            c = ws5.cell(idx, j, v); c.border = B_DATA
            c.fill = FILL_AMBER if is_new else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if (is_new or j in (1, 2)) else FONT_REG
            c.alignment = AL_C if j in (1, 2, 5) else AL_L
    _widths(ws5, [10, 12, 24, 48, 16, 36, 36])

    wb.save(output_path)
    return output_path
