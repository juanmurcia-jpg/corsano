from typing import List
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule

from ..incertidumbre.identificabilidad import IdentifiabilityResult
from ..uncertainty.tornado import TornadoResult
from ..uncertainty.monte_carlo import MonteCarloScenarioResult

FILL_HDR = PatternFill("solid", fgColor="1B4D3E")
FILL_SUB = PatternFill("solid", fgColor="2C6E58")
FILL_SEC = PatternFill("solid", fgColor="D9E8E3")
FILL_ZEBRA = PatternFill("solid", fgColor="F4F8F6")
FILL_WHITE = PatternFill("solid", fgColor="FFFFFF")
FILL_TOT = PatternFill("solid", fgColor="E2EEEA")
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


def export_uncertainty_v4_excel(
    output_path: str,
    ident: IdentifiabilityResult,
    tornado: TornadoResult,
    mc_scenarios: List[MonteCarloScenarioResult],
) -> str:
    wb = Workbook()

    # --- TAB 1: Resumen Monte Carlo LHS + Spearman ---
    ws1 = wb.active
    ws1.title = "01_Resumen_MonteCarlo_LHS"
    _banner(
        ws1, 10,
        "BIOPRO_SIM v4.0 — SIMULACIÓN MONTE CARLO LHS (BETA-PERT + IMAN-CONOVER, N=1.000)",
        "Distribución probabilística del VPN (MM COP, 10 años, 10 %) bajo escenarios fiscales y de mitigación."
    )
    _hdr(ws1, 4, [
        "Escenario Monte Carlo", "Régimen", "Media VPN", "Mediana (P50)", "Desv. Est.",
        "P5 (Riesgo)", "P95 (Óptimo)", "CVaR 5% (Cola)", "P(VPN > 0)", "Veredicto Riesgo"
    ])
    for idx, mc in enumerate(mc_scenarios, start=5):
        ws1.row_dimensions[idx].height = 22
        if mc.prob_npv_positive >= 0.75:
            verd, fl_v = "ROBUSTO (>=75%)", FILL_GREEN
        elif mc.prob_npv_positive >= 0.40:
            verd, fl_v = "RIESGO MODERADO", FILL_AMBER
        else:
            verd, fl_v = "ALTO RIESGO / INVIABLE", FILL_RED
        vals = [
            mc.scenario_name, mc.fiscal_regime, mc.mean_npv_mm, mc.median_npv_mm,
            mc.std_npv_mm, mc.p5_npv_mm, mc.p95_npv_mm, mc.cvar_5_mm, mc.prob_npv_positive, verd
        ]
        for j, v in enumerate(vals, 1):
            c = ws1.cell(idx, j, v); c.border = B_DATA
            c.fill = fl_v if j in (9, 10) else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 9, 10) else FONT_REG
            if j in (1, 10): c.alignment = AL_L
            elif j == 2: c.alignment = AL_C
            elif j == 9: c.alignment = AL_R; c.number_format = "0.0%"
            else: c.alignment = AL_R; c.number_format = "#,##0.0"

    # Spearman table below (from base scenario mc_scenarios[0])
    r_sp = 5 + len(mc_scenarios) + 2
    ws1.merge_cells(f"A{r_sp}:F{r_sp}")
    csp = ws1.cell(r_sp, 1, "CONTRIBUCIÓN A LA VARIANZA DEL VPN — CORRELACIÓN POR RANGOS DE SPEARMAN (ESCENARIO BASE)")
    csp.font = FONT_SEC; csp.fill = FILL_SEC
    _hdr(ws1, r_sp + 1, ["Ranking", "Variable Incierta (Beta-PERT)", "PRCC (Parcial)", "Spearman ρ", "Peso PRCC² (%)", "Dirección Efecto"])
    mc0 = mc_scenarios[0]
    sorted_sp = sorted(mc0.variance_contrib_pct.items(), key=lambda kv: kv[1], reverse=True)
    for rank, (lbl, pct) in enumerate(sorted_sp, start=1):
        rr = r_sp + 1 + rank
        pr = mc0.prcc[lbl]
        rho = mc0.spearman_rho[lbl]
        ws1.row_dimensions[rr].height = 19
        vals = [rank, lbl, pr, rho, pct/100.0, "Favorable (+)" if pr >= 0 else "Costo / Riesgo (−)"]
        for j, v in enumerate(vals, 1):
            c = ws1.cell(rr, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
            c.font = FONT_BOLD if j in (1, 5) else FONT_REG
            if j in (1, 6): c.alignment = AL_C
            elif j == 2: c.alignment = AL_L
            elif j in (3, 4): c.alignment = AL_R; c.number_format = "+0.000;-0.000;0.000"
            else: c.alignment = AL_R; c.number_format = "0.0%"
    _widths(ws1, [30, 15, 14, 15, 13, 14, 14, 15, 13, 24])

    # --- TAB 2: Tornado OAT & Break-Even ---
    ws2 = wb.create_sheet("02_Tornado_y_BreakEven")
    _banner(
        ws2, 9,
        "ANÁLISIS TORNADO (OAT) Y PRECIOS DE EQUILIBRIO (BREAK-EVEN VPN = 0)",
        f"Caso Base: {tornado.fiscal_regime} | VPN Base = {tornado.base_npv_mm:+,.1f} MM COP."
    )
    _hdr(ws2, 4, ["Parámetro", "Tag", "Unidad", "Bajo", "Base", "Alto", "VPN en Bajo", "VPN en Alto", "Amplitud Swing (MM COP)"])
    for idx, b in enumerate(tornado.bars, start=5):
        ws2.row_dimensions[idx].height = 20
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        vals = [b.label, b.provenance, b.unit, b.low_val, b.base_val, b.high_val, b.npv_at_low_mm, b.npv_at_high_mm, b.swing_mm]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(idx, j, v); c.border = B_DATA; c.fill = fl
            c.font = FONT_BOLD if j in (1, 9) else FONT_REG
            if j == 1: c.alignment = AL_L
            elif j in (2, 3): c.alignment = AL_C
            else:
                c.alignment = AL_R
                c.number_format = "0.00" if b.unit in ("fracción", "× Base") and j in (4, 5, 6) else "#,##0.1"

    r_be = 5 + len(tornado.bars) + 2
    ws2.merge_cells(f"A{r_be}:F{r_be}")
    cbe = ws2.cell(r_be, 1, "UMBRALES DE EQUILIBRIO EXACTOS (VPN = 0) — MARGEN DE SEGURIDAD")
    cbe.font = FONT_SEC; cbe.fill = FILL_SEC
    _hdr(ws2, r_be + 1, ["Variable Crítica", "Unidad", "Valor Base", "Valor Equilibrio (VPN=0)", "Margen Seguridad (%)", "Interpretación"])
    for idx, be in enumerate(tornado.breakevens, start=r_be + 2):
        ws2.row_dimensions[idx].height = 20
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        vals = [be.label, be.unit, be.base_val, be.breakeven_val, be.margin_safety_pct/100.0 if be.margin_safety_pct is not None else None, be.note]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(idx, j, v); c.border = B_DATA; c.fill = fl
            c.font = FONT_BOLD if j in (1, 4) else FONT_REG
            if j in (1, 6): c.alignment = AL_L
            elif j == 2: c.alignment = AL_C
            elif j == 5: c.alignment = AL_R; c.number_format = "+0.0%;-0.0%;0.0%"
            else: c.alignment = AL_R; c.number_format = "0.000" if be.unit in ("fracción", "× Base") else "#,##0.1"
    _widths(ws2, [34, 12, 12, 14, 14, 14, 15, 15, 22])

    # --- TAB 3: Banda de Identificabilidad Cinética (mu_max, X0) ---
    ws3 = wb.create_sheet("03_Identificabilidad_Cinetica")
    _banner(
        ws3, 9,
        "BANDA DE IDENTIFICABILIDAD CINÉTICA (µ_max, X₀) — P-206 FERMENTADOR DE VINO",
        f"Familia continua compatible con Murcia Palacios (2013): P(12,5 h) = {ident.P_target_gL} g/L desde S0 = {ident.S0_assay_gL} g/L."
    )
    _hdr(ws3, 4, [
        "X₀_assay (g/L)", "µ_max calibrado (h⁻¹)",
        "t_ferm X₀=0,5 (h)", "Pico Chiller X₀=0,5 (kW)", "t_ciclo X₀=0,5 (h)",
        "t_ferm X₀=2,0 (h)", "Pico Chiller X₀=2,0 (kW)", "t_ciclo X₀=2,0 (h)", "N_F Moresi Pico"
    ])
    for idx, pt in enumerate(ident.points, start=5):
        ws3.row_dimensions[idx].height = 19
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        vals = [
            pt.x0_assay_gL, pt.mu_max_h,
            pt.t_ferm_05_h, pt.q_peak_05_kw, pt.t_cycle_05_h,
            pt.t_ferm_20_h, pt.q_peak_20_kw, pt.t_cycle_20_h, pt.nf_required_peak
        ]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(idx, j, v); c.border = B_DATA; c.fill = fl
            c.font = FONT_BOLD if j in (1, 2) else FONT_REG
            c.alignment = AL_R; c.number_format = "0.000" if j <= 2 else "0.00"
    _widths(ws3, [15, 19, 16, 20, 16, 16, 20, 16, 16])

    # --- TAB 4: Muestra de 200 corridas LHS (auditoría de reproducibilidad) ---
    ws4 = wb.create_sheet("04_Muestra_LHS_Auditoria")
    _banner(
        ws4, 12,
        "MUESTRA DE AUDITORÍA MONTE CARLO LHS (PRIMERAS 200 CORRIDAS DE N=1.000 — SEED=2026)",
        "Permite verificar marginales Beta-PERT, correlaciones de Iman-Conover y trazabilidad de VPN."
    )
    keys = list(mc0.sample_inputs.keys())
    _hdr(ws4, 4, ["Corrida #", "VPN Base (MM)", "VPN D.1474 (MM)"] + keys[:9])
    for i in range(min(200, mc0.n_samples)):
        rr = 5 + i
        ws4.row_dimensions[rr].height = 18
        fl = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
        vals = [i + 1, float(mc_scenarios[0].npv_samples_mm[i]), float(mc_scenarios[1].npv_samples_mm[i])] + [float(mc0.sample_inputs[k][i]) for k in keys[:9]]
        for j, v in enumerate(vals, 1):
            c = ws4.cell(rr, j, v); c.border = B_DATA; c.fill = fl; c.font = FONT_REG
            c.alignment = AL_C if j == 1 else AL_R
            if j in (2, 3): c.number_format = "#,##0.1"
            elif j > 3: c.number_format = "0.00" if v < 10 else "#,##0.0"
    _widths(ws4, [11, 15, 16] + [16]*9)

    wb.save(output_path)
    return output_path
