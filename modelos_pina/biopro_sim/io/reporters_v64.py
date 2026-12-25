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


def export_rigor_v64_excel(
    output_path: str,
    summary_rows: List[Dict],
    scale_rows: List[Dict],
    closures_audit: List[Dict],
    mc_results: List,
    evei_l: List[Dict],
    evei_d: List[Dict],
    pf_l: List,
    th_l: List[Dict],
    th_d: List[Dict],
    registry: List[Dict],
) -> str:
    wb = Workbook()

    # Tab 1: Comparativo v6.2 -> v6.3 -> v6.4 & Multi-Escala A/B/C
    ws1 = wb.active
    ws1.title = "01_Comparativo_v62_v63_v64"
    _banner(
        ws1, 11,
        "BIOPRO_SIM v6.4 — RESPUESTA AL REVISOR 2: COMPARATIVO v6.2 VS. v6.3 VS. v6.4 CERRADO",
        "Cuantifica el recorte de rigor (balances cerrados, CAPEX aséptico/316L/17 °C, nómina variable y flete fluvial 450 COP/L)."
    )
    _hdr(ws1, 4, [
        "Escenario", "Régimen", "Nivel Validación", "FCI (MM)", "WC (MM)", "Empleos",
        "Ing. Netos (MM)", "EBITDA (MM)", "VPN 10a (MM)", "MIRR (%)", "GWP100 (t/a)"
    ])
    for i, r in enumerate(summary_rows, start=5):
        ws1.row_dimensions[i].height = 22
        is_v64 = "v6.4" in r["label"]
        vals = [
            r["label"], r["regime"], r["stage_tag"], r["fci"], r["wc"], r["jobs"],
            r["rev"], r["ebitda"], r["npv"], r["mirr"] / 100.0, r["gwp"]
        ]
        for j, v in enumerate(vals, 1):
            c = ws1.cell(i, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if is_v64 else (FILL_ZEBRA if i % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if (is_v64 or j in (1, 9)) else FONT_REG
            if j in (1, 3): c.alignment = AL_L
            elif j in (2, 6): c.alignment = AL_C
            elif j == 10: c.alignment = AL_R; c.number_format = "0.0%"
            else: c.alignment = AL_R; c.number_format = "#,##0.1"

    r_sc = 5 + len(summary_rows) + 2
    ws1.merge_cells(f"A{r_sc}:K{r_sc}")
    cs = ws1.cell(r_sc, 1, "IMPACTO MULTI-ESCALA v6.4 CERRADO (ESCALAS A, B Y C — ERROR PWL 5 SEGMENTOS < 0,6 %)")
    cs.font = FONT_SEC; cs.fill = FILL_SEC; ws1.row_dimensions[r_sc].height = 20
    _hdr(ws1, r_sc + 1, ["Escala", "Régimen", "Topología Óptima v6.4", "FCI (MM)", "Error PWL", "Empleos", "VPN v6.3 (MM)", "VPN v6.4 (MM)", "Δ Rigor R2", "MIRR v6.4", "Veredicto"])
    for k, r in enumerate(scale_rows):
        rr = r_sc + 2 + k
        ws1.row_dimensions[rr].height = 21
        vals = [r["scale"], r["regime"], r["topo"], r["fci"], r["pwl_err"]/100.0, r["jobs"], r["npv_v63"], r["npv_v64"], r["npv_v64"] - r["npv_v63"], r["mirr"]/100.0, "VIABLE" if r["npv_v64"] > 0 else "INVIABLE (<0)"]
        for j, v in enumerate(vals, 1):
            c = ws1.cell(rr, j, v); c.border = B_DATA
            c.fill = (FILL_GREEN if r["npv_v64"] > 0 else FILL_RED) if j in (8, 11) else (FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 8, 11) else FONT_REG
            if j in (1, 3): c.alignment = AL_L
            elif j in (2, 6, 11): c.alignment = AL_C
            elif j in (5, 10): c.alignment = AL_R; c.number_format = "0.0%"
            else: c.alignment = AL_R; c.number_format = "+#,##0.1;-#,##0.1;0.0" if j == 9 else "#,##0.1"
    _widths(ws1, [24, 14, 38, 13, 12, 10, 14, 14, 14, 11, 14])

    # Tab 2: Auditoría de Cierres Revisor 2
    ws2 = wb.create_sheet("02_Cierres_Balances_R2")
    _banner(ws2, 6, "BITÁCORA DE CIERRES FÍSICO-QUÍMICOS Y ALGEBRAICOS (PASOS 1 Y 2 — REVISOR 2)", "Trazabilidad 1-a-1 de cada brecha cerrada en milp_optimizer.py y pyomo_mirror.py.")
    _hdr(ws2, 4, ["Módulo / Ruta", "Hallazgo Revisor 2 (v6.3)", "Valor Anterior (v6.3)", "Corrección Cerrada (v6.4)", "Verificación Unitest", "Impacto Técnico"])
    for i, r in enumerate(closures_audit, start=5):
        ws2.row_dimensions[i].height = 30
        vals = [r["module"], r["finding"], r["old_val"], r["new_val"], r["test_status"], r["impact"]]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(i, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if j == 5 else (FILL_ZEBRA if i % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 5) else FONT_REG
            c.alignment = AL_C if j in (1, 5) else AL_L
    _widths(ws2, [16, 34, 22, 34, 16, 34])

    # Tab 3: Monte Carlo LHS v6.4 (N=1,000) & PRCC
    ws3 = wb.create_sheet("03_MonteCarlo_LHS_v64")
    _banner(ws3, 11, "ANÁLISIS DE INCERTIDUMBRE GLOBAL MONTE CARLO LHS (N=1.000, BETA-PERT + IMAN-CONOVER) — v6.4", "Propaga CAPEX ±30 %, precios de especialidades [⚠], absorción de mercado 10–45 % y flete fluvial Chocó.")
    _hdr(ws3, 4, ["Escenario v6.4", "VPN Det. (MM)", "Media MC", "Mediana P50", "Desv. Est.", "P5 (Riesgo)", "P95", "CVaR 5%", "P(VPN>0)", "P(v6.4>v6.2)", "Ref. v6.2 (MM)"])
    for i, mc in enumerate(mc_results, start=5):
        ws3.row_dimensions[i].height = 22
        vals = [mc.scenario_name, mc.det_v64_npv_mm, mc.mean_npv_mm, mc.median_npv_mm, mc.std_npv_mm, mc.p5_npv_mm, mc.p95_npv_mm, mc.cvar_5_mm, mc.prob_npv_positive, mc.prob_beats_v62, mc.v62_ref_npv_mm]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(i, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if j in (9, 10) else (FILL_ZEBRA if i % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 3, 9, 10) else FONT_REG
            if j == 1: c.alignment = AL_L
            elif j in (9, 10): c.alignment = AL_R; c.number_format = "0.0%"
            else: c.alignment = AL_R; c.number_format = "#,##0.1"

    r_pr = 5 + len(mc_results) + 2
    ws3.merge_cells(f"A{r_pr}:G{r_pr}")
    cpr = ws3.cell(r_pr, 1, "SENSIBILIDAD GLOBAL PARCIAL (PRCC Y PESO EN VARIANZA DEL VPN — v6.4)"); cpr.font = FONT_SEC; cpr.fill = FILL_SEC
    _hdr(ws3, r_pr + 1, ["Variable Incierta (Beta-PERT)", "PRCC Ley 1816", "Peso % L1816", "PRCC D. 1474", "Peso % D1474", "Spearman L1816", "Spearman D1474"])
    mc_l, mc_d = mc_results[0], mc_results[1]
    for k, lbl in enumerate(sorted(mc_d.prcc.keys(), key=lambda s: abs(mc_d.prcc[s]), reverse=True)):
        rr = r_pr + 2 + k
        ws3.row_dimensions[rr].height = 19
        vals = [lbl, mc_l.prcc[lbl], mc_l.variance_contrib_pct[lbl]/100.0, mc_d.prcc[lbl], mc_d.variance_contrib_pct[lbl]/100.0, mc_l.spearman_rho[lbl], mc_d.spearman_rho[lbl]]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(rr, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
            c.font = FONT_BOLD if j in (1, 3, 5) else FONT_REG
            if j == 1: c.alignment = AL_L
            elif j in (3, 5): c.alignment = AL_R; c.number_format = "0.0%"
            else: c.alignment = AL_R; c.number_format = "+0.000;-0.000;0.000"
    _widths(ws3, [34, 14, 14, 14, 13, 14, 14, 14, 12, 13, 14])

    # Tab 4: EVEI Recalculado sobre v6.4
    ws4 = wb.create_sheet("04_EVEI_Recalculado_v64")
    _banner(ws4, 9, "ANÁLISIS DE VALOR (VOP / COP) Y EVEI RECALCULADO DIRECTAMENTE SOBRE v6.4 (SIN RECICLAR v5.3)", "Cierre exacto: Σ VOP = Ingresos Netos, Σ COP = OPEX Total, Σ GWP = GWP100 Planta.")
    r_cur = 4
    for tit, ev_list in [("A. EVEI RECALCULADO v6.4 — LEY 1816 DE 2016", evei_l), ("B. EVEI RECALCULADO v6.4 — DECRETO 1474 DE 2025", evei_d)]:
        ws4.merge_cells(f"A{r_cur}:I{r_cur}")
        cs = ws4.cell(r_cur, 1, tit); cs.font = FONT_SEC; cs.fill = FILL_SEC; ws4.row_dimensions[r_cur].height = 20
        _hdr(ws4, r_cur + 1, ["Producto / SKU Activo (v6.4)", "Volumen Anual", "Unidad", "VOP (MM/a)", "COP (MM/a)", "Margen (MM/a)", "Margen %", "GWP Asig. (t/a)", "EVEI (MM/t CO2e)"])
        for k, r in enumerate(ev_list):
            rr = r_cur + 2 + k
            ws4.row_dimensions[rr].height = 20
            vals = [r["product"], r["volume_qty"], r["unit"], r["vop_mm_yr"], r["cop_mm_yr"], r["margin_mm_yr"], r["margin_pct"]/100.0, r["gwp_alloc_t_yr"], r["evei_mm_cop_per_tco2"]]
            for j, v in enumerate(vals, 1):
                c = ws4.cell(rr, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
                c.font = FONT_BOLD if j in (1, 6, 9) else FONT_REG
                if j == 1: c.alignment = AL_L
                elif j == 3: c.alignment = AL_C
                elif j == 7: c.alignment = AL_R; c.number_format = "0.0%"
                else: c.alignment = AL_R; c.number_format = "+#,##0.1;-#,##0.1;0.0" if j in (6, 9) else "#,##0.1"
        r_cur += 2 + len(ev_list) + 2
    _widths(ws4, [34, 14, 9, 13, 13, 14, 11, 15, 17])

    # Tab 5: Pareto & Umbrales v6.4
    ws5 = wb.create_sheet("05_Pareto_y_Umbrales_v64")
    _banner(ws5, 8, "FRONTERA DE PARETO ε-CONSTRAINT Y UMBRALES DE ENTRADA CERRADOS (v6.4)", "Incluye costos reales de azúcar/energía/GWP en V1, pasteurizador en W1, CAPEX 17 °C en W4, 316L en V2/V3 y nómina variable.")
    _hdr(ws5, 4, ["Punto Pareto (L1816)", "Topología Óptima v6.4", "FCI (MM)", "Empleos", "VPN 10a (MM)", "MIRR (%)", "GWP100 (t/a)", "PM2,5 (kg/a)"])
    for i, s in enumerate(pf_l, start=5):
        ws5.row_dimensions[i].height = 20
        vals = [s.scenario_label, s.topology_code, s.fci_exact_mm, s.direct_jobs, s.npv_10yr_exact_mm, s.mirr_pct_exact/100.0, s.gwp_t_co2e_yr, s.pm25_kg_yr]
        for j, v in enumerate(vals, 1):
            c = ws5.cell(i, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if i % 2 == 0 else FILL_WHITE
            c.font = FONT_BOLD if j in (1, 5, 7) else FONT_REG
            if j in (1, 2): c.alignment = AL_L
            elif j == 4: c.alignment = AL_C
            elif j == 6: c.alignment = AL_R; c.number_format = "0.0%"
            else: c.alignment = AL_R; c.number_format = "#,##0.1"
    r_th = 5 + len(pf_l) + 2
    ws5.merge_cells(f"A{r_th}:F{r_th}")
    cth = ws5.cell(r_th, 1, "UMBRALES EXACTOS DE ENTRADA (SWITCH THRESHOLDS — v6.4 CERRADO)"); cth.font = FONT_SEC; cth.fill = FILL_SEC
    _hdr(ws5, r_th + 1, ["Ruta", "Producto / Tecnología", "Parámetro Crítico", "Umbral Ley 1816", "Umbral D. 1474", "Unidad"])
    for k, (rl, rd) in enumerate(zip(th_l, th_d)):
        rr = r_th + 2 + k
        ws5.row_dimensions[rr].height = 20
        vals = [rl["route_id"], rl["route_name"], rl["decision_param"], rl["threshold"], rd["threshold"], rl["unit"]]
        for j, v in enumerate(vals, 1):
            c = ws5.cell(rr, j, v); c.border = B_DATA; c.fill = FILL_GREEN if k < 4 else FILL_WHITE
            c.font = FONT_BOLD if j in (1, 4, 5) else FONT_REG
            if j in (2, 3): c.alignment = AL_L
            elif j in (1, 6): c.alignment = AL_C
            else: c.alignment = AL_R; c.number_format = "#,##0.1"
    _widths(ws5, [22, 54, 14, 15, 15, 11, 14, 14])

    # Tab 6: Registro Maestro 26 Variables
    ws6 = wb.create_sheet("06_Registro_26_Variables_yk")
    _banner(ws6, 7, "REGISTRO MAESTRO DE 26 VARIABLES BINARIAS UNIFICADAS (v6.4)", "Sincronizado al 0,000 % entre milp_optimizer.py y pyomo_mirror.py.")
    _hdr(ws6, 4, ["ID", "Variable", "Etapa", "Tecnología / Producto", "Ámbito", "Restricción Lógica", "Fuente"])
    for i, r in enumerate(registry, start=5):
        ws6.row_dimensions[i].height = 21
        is_new = "v6.4" in r["nucleo_milp"]
        vals = [r["id"], r["var"], r["etapa"], r["nombre"], r["nucleo_milp"], r["restriccion"], r["fuente"]]
        for j, v in enumerate(vals, 1):
            c = ws6.cell(i, j, v); c.border = B_DATA
            c.fill = FILL_AMBER if is_new else (FILL_ZEBRA if i % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if (is_new or j in (1, 2)) else FONT_REG
            c.alignment = AL_C if j in (1, 2, 5) else AL_L
    _widths(ws6, [10, 12, 24, 48, 16, 38, 36])

    wb.save(output_path)
    return output_path
