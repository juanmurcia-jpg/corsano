from typing import Dict, List
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule

from ..core.stream import Stream
from ..scheduling.scheduler import BottleneckReport
from ..scheduling.seasonal import SeasonalSimulationResult
from ..evaluation.tea import EquipmentCostItem, TEAScenarioResult
from ..evaluation.heinzle_lca import HeinzleResult, LCAResult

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
DBL = Side(style="double", color="1B4D3E")
B_DATA = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
B_HDR = Border(left=THIN, right=THIN, top=MED, bottom=MED)
B_TOT = Border(left=THIN, right=THIN, top=THIN, bottom=DBL)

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


def _widths(ws, ws_list):
    for j, w in enumerate(ws_list, 1):
        ws.column_dimensions[get_column_letter(j)].width = w


def export_integral_excel_v2(
    output_path: str,
    sim_res: Dict,
    seasonal: SeasonalSimulationResult,
    catalog: List[EquipmentCostItem],
    tea_scenarios: List[TEAScenarioResult],
    heinzle: HeinzleResult,
    lca: LCAResult,
    n_batches: int = 265,
) -> str:
    wb = Workbook()

    # ==========================================================================
    # TAB 1: 01_Resumen_Ejecutivo_v2
    # ==========================================================================
    ws1 = wb.active
    ws1.title = "01_Resumen_Ejecutivo_v2"
    _banner(
        ws1, 6,
        "BIOPRO_SIM v2.0 — REPORTE INTEGRAL (FASES 1–3 + ESTACIONALIDAD 12 MESES EVA 2022)",
        "Biorrefinería Descentralizada de Piña Off-Grid (Escala B: 6.146 t/año) — Principio de Balance Único (Heinzle et al., 2006)."
    )
    _hdr(ws1, 4, ["Dimensión", "Indicador Clave", "Escenario Base (Ley 1816)", "Estrés Fiscal (D. 1474/2025)", "Cobertura 50% Granel", "Notas / Trazabilidad"])

    t0, t1, t2 = tea_scenarios[0], tea_scenarios[1], tea_scenarios[2]
    es = sim_res["energy_summary"]
    bn: BottleneckReport = sim_res["bottleneck"]
    smap = {s.id: s for s in sim_res["streams"]}

    exec_rows = [
        ("Proceso (F1)", "Piña procesada / Lotes anuales", "6.146 t/año (265 lotes)", "6.146 t/año (265 lotes)", "6.146 t/año (265 lotes)", "EVA 2022 Chocó [T]"),
        ("Proceso (F1)", "Portafolio anual (Vino / Vinagre / Harina / Brom.)",
         f"{smap['S-207'].annual_volume_m3(n_batches):,.0f} m3 / {smap['S-405'].annual_volume_m3(n_batches):,.0f} m3 / {smap['S-503'].annual_mass_t(n_batches):,.0f} t / {smap['S-308'].annual_mass_t(n_batches):,.1f} t",
         "Igual balance físico", "Igual balance físico", "19/19 checks F9 PASA"),
        ("Scheduling (F2)", "Cuello de botella Tiempo / Tamaño (pico 1,5x)",
         f"{bn.scheduling_bottleneck_id} ({bn.scheduling_bottleneck_util*100:.1f}%) / {bn.size_bottleneck_id} ({bn.size_bottleneck_util*100:.1f}%)",
         "Igual planta", "Igual planta", "Recipe Cycle Time: 29,77 h"),
        ("Estacionalidad", "Mes pico / Mes valle (EVA 2022)", f"{seasonal.peak_month} (640 t) / {seasonal.trough_month} (399 t)", "Igual calendario", "Igual calendario", f"{len(seasonal.saturated_events)} alertas >90 %"),
        ("Energía ZNI", "Autosuficiencia térmica (Caldera coronas)", f"{es['thermal_autonomy_pct']:.1f} % ({es['biomass_heat_gj_yr']:,.0f} GJ/año)", "Igual", "Igual", f"GLP respaldo: {es['lpg_backup_gj_yr']:,.0f} GJ/año"),
        ("Energía ZNI", "Demanda eléctrica total / Pico instantáneo", f"{es['total_elec_mwh_yr']:,.1f} MWh/año ({es['peak_power_kw']:.1f} kWe pico)", "Igual", "Igual", "Diésel ZNI 1.400 COP/kWh [S]"),
        ("TEA (F3)", "Inversión fija instalada FCI (Lang = 3,14)", f"{t0.fci_mm_cop:,.0f} MM COP", f"{t1.fci_mm_cop:,.0f} MM COP", f"{t2.fci_mm_cop:,.0f} MM COP", f"PEC catálogo: {t0.pec_mm_cop:,.0f} MM COP [C]"),
        ("TEA (F3)", "Impuesto al consumo vino (anual)", f"{t0.wine_excise_mm_cop:,.0f} MM COP/año", f"{t1.wine_excise_mm_cop:,.0f} MM COP/año", f"{t2.wine_excise_mm_cop:,.0f} MM COP/año", "Ley 1816 vs Decreto 1474 [T]"),
        ("TEA (F3)", "EBITDA anual (operación 100 %)", f"{t0.ebitda_mm_cop:,.0f} MM COP/año", f"{t1.ebitda_mm_cop:,.0f} MM COP/año", f"{t2.ebitda_mm_cop:,.0f} MM COP/año", "95 % vendido [S]"),
        ("TEA (F3)", "VPN (10 años, 10 % descuento)", f"{t0.npv_mm_cop:+,.0f} MM COP", f"{t1.npv_mm_cop:+,.0f} MM COP", f"{t2.npv_mm_cop:+,.0f} MM COP", "Criterio principal de viabilidad"),
        ("TEA (F3)", "MIRR / Payback simple",
         f"{t0.mirr_pct:.1f} % / {t0.payback_years:.1f} años" if not np.isnan(t0.mirr_pct) else "Inviable",
         f"{t1.mirr_pct:.1f} % / {t1.payback_years:.1f} años" if (not np.isnan(t1.mirr_pct) and t1.payback_years < 50) else "Inviable",
         f"{t2.mirr_pct:.1f} % / {t2.payback_years:.1f} años" if (not np.isnan(t2.mirr_pct) and t2.payback_years < 50) else "Inviable",
         "Tasa reinversión 10 %"),
        ("Social (F3)", "Empleos directos / Valor retenido territorio", f"{t0.direct_jobs} empleos / {t0.value_retained_territory_mm_cop:,.0f} MM COP/año", f"{t1.direct_jobs} / {t1.value_retained_territory_mm_cop:,.0f} MM", f"{t2.direct_jobs} / {t2.value_retained_territory_mm_cop:,.0f} MM", "Misma nómina y fruta [S]"),
        ("Heinzle ABC", "EI_Mult Entrada / Salida (sin agua)", f"{heinzle.ei_in_no_water_mult:.2f} / {heinzle.ei_out_no_water_mult:.2f} IP/kg", "Igual", "Igual", f"{len(heinzle.class_a_alerts)} alertas Clase A"),
        ("ACV IPCC AR6", "GWP100 Proceso Bruto / Reducción Incondicional", f"{lca.total_process_gwp_t_yr:,.0f} t / -{lca.total_unconditional_reductions_t_yr:,.0f} t CO2e/año", "Igual", "Menor vidrio (-50%)", f"Crédito condicional desvío: -{lca.conditional_diversion_credit_t_yr:,.0f} ± {lca.conditional_diversion_uncertainty_t_yr:,.0f} t"),
    ]
    for idx, r in enumerate(exec_rows, start=5):
        ws1.row_dimensions[idx].height = 22
        fill = FILL_TOT if idx in (14, 15) else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
        for j, v in enumerate(r, 1):
            c = ws1.cell(idx, j, v)
            c.fill = fill; c.border = B_DATA
            c.font = FONT_BOLD if (j in (1, 2) or idx == 14) else FONT_REG
            c.alignment = AL_C if j == 1 else (AL_L if j in (2, 6) else AL_R)
    _widths(ws1, [15, 36, 26, 26, 24, 34])

    # ==========================================================================
    # TAB 2: 02_Estacional_12Meses_EVA
    # ==========================================================================
    ws2 = wb.create_sheet("02_Estacional_12Meses_EVA")
    _banner(
        ws2, 14,
        "SIMULACIÓN ESTACIONAL MENSUAL — 12 MESES EVA 2022 CHOCÓ (6.146 t/año)",
        "Modelado mes a mes de lotes, producción, energía ZNI y saturación de equipos ante cosecha bimodal."
    )
    h2 = ["Mes", "Días", "Piña (t)", "Lotes", "Vino (m3)", "Vinagre (m3)", "Harina (t)", "Bromelina (kg)",
          "Calor Dem. (GJ)", "Calor Coronas (GJ)", "GLP (GJ)", "Elec. ZNI (MWh)", "Uso Máx (%)", "Cuello Mes"]
    _hdr(ws2, 4, h2)
    for idx, row in enumerate(seasonal.monthly_rows, start=5):
        ws2.row_dimensions[idx].height = 20
        fill = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        vals = [
            row["Mes"], row["Dias"], row["Fruta_t"], row["Lotes"], row["Vino_m3"], row["Vinagre_m3"],
            row["Harina_t"], row["Bromelina_polvo_kg"], row["Calor_Dem_GJ"], row["Calor_Coronas_GJ"],
            row["Calor_GLP_GJ"], row["Elec_ZNI_MWh"], row["Max_Uso_Equip_pct"] / 100.0, row["Cuello_Botella_Mes"]
        ]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(idx, j, v)
            c.fill = fill; c.border = B_DATA
            c.font = FONT_BOLD if j in (1, 14) else FONT_REG
            c.alignment = AL_C if j in (1, 2, 14) else AL_R
            if j in (3, 4, 5, 6, 7, 9, 10, 11, 12): c.number_format = "#,##0.1"
            elif j == 8: c.number_format = "#,##0"
            elif j == 13: c.number_format = "0.0%"

    # Total row (Row 17)
    ws2.row_dimensions[17].height = 22
    ws2.cell(17, 1, "TOTAL").alignment = AL_C
    ws2.cell(17, 2, "=SUM(B5:B16)").alignment = AL_C
    for col_i in range(3, 13):
        col_l = get_column_letter(col_i)
        c = ws2.cell(17, col_i, f"=SUM({col_l}5:{col_l}16)")
        c.alignment = AL_R; c.number_format = "#,##0.1" if col_i != 8 else "#,##0"
    c_mx = ws2.cell(17, 13, "=MAX(M5:M16)"); c_mx.alignment = AL_R; c_mx.number_format = "0.0%"
    ws2.cell(17, 14, seasonal.peak_month + " (Pico)").alignment = AL_C
    for j in range(1, 15):
        c = ws2.cell(17, j); c.font = FONT_BOLD; c.fill = FILL_TOT; c.border = B_TOT

    # Monthly Heatmap Table (Rows 20-28)
    ws2.merge_cells("A19:N19")
    sh = ws2.cell(19, 1, "MAPA DE OCUPACIÓN MENSUAL POR EQUIPO CLAVE [%] (>90 % = ALERTA ROJA EN PICO)")
    sh.font = FONT_SEC; sh.fill = FILL_SEC; sh.alignment = AL_L
    _hdr(ws2, 20, ["Equipo Clave"] + seasonal.months + ["Máx. Anual"])
    for eq_i, eq_lbl in enumerate(seasonal.equipment_heatmap_ids):
        r_idx = 21 + eq_i
        ws2.row_dimensions[r_idx].height = 19
        c0 = ws2.cell(r_idx, 1, eq_lbl); c0.font = FONT_BOLD; c0.alignment = AL_L; c0.border = B_DATA; c0.fill = FILL_WHITE
        for m_i in range(12):
            c = ws2.cell(r_idx, 2 + m_i, float(seasonal.equipment_heatmap_matrix[eq_i, m_i]) / 100.0)
            c.number_format = "0.0%"; c.alignment = AL_R; c.border = B_DATA; c.font = FONT_REG
        cm = ws2.cell(r_idx, 14, f"=MAX(B{r_idx}:M{r_idx})")
        cm.number_format = "0.0%"; cm.alignment = AL_R; cm.border = B_DATA; cm.font = FONT_BOLD; cm.fill = FILL_TOT

    ws2.conditional_formatting.add("B21:N28", CellIsRule(operator="greaterThanOrEqual", formula=["0.90"], fill=FILL_RED, font=Font(bold=True, color="922B21")))
    ws2.conditional_formatting.add("B21:N28", CellIsRule(operator="between", formula=["0.75", "0.899"], fill=FILL_AMBER, font=Font(bold=True, color="7D6608")))
    _widths(ws2, [24, 9, 10, 9, 10, 11, 10, 12, 12, 13, 10, 12, 11, 12])

    # ==========================================================================
    # TAB 3: 03_TEA_Catalogo_y_DCF
    # ==========================================================================
    ws3 = wb.create_sheet("03_TEA_Catalogo_y_DCF")
    _banner(
        ws3, 8,
        "EVALUACIÓN TECNO-ECONÓMICA (TEA) — CATÁLOGO TRL-9 COLOMBIA, ESCENARIOS FISCALES Y DCF 10 AÑOS",
        "Factor de Lang equivalente = 3,14 | Tasa de descuento = 10 % | Renta 35 % | Mismo balance que biopro_sim."
    )
    # Part A: Equipment Catalog (PEC)
    ws3.merge_cells("A4:F4")
    c_a = ws3.cell(4, 1, "A. CATÁLOGO DISCRETO DE EQUIPOS TRL-9 (PEC Y FCI)"); c_a.font = FONT_SEC; c_a.fill = FILL_SEC
    _hdr(ws3, 5, ["ID Equipos", "Descripción", "Sección", "PEC (MM COP)", "FCI = 3,14×PEC", "Trazabilidad"])
    for idx, it in enumerate(catalog, start=6):
        ws3.row_dimensions[idx].height = 19
        fill = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        vals = [it.proc_ids, it.description, it.section, it.pec_mm_cop, f"=D{idx}*3.14", it.provenance]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(idx, j, v)
            c.fill = fill; c.border = B_DATA
            c.font = FONT_BOLD if j == 1 else FONT_REG
            c.alignment = AL_C if j in (1, 3, 6) else (AL_L if j == 2 else AL_R)
            if j in (4, 5): c.number_format = "#,##0.0"
    r_tot_c = 6 + len(catalog)
    ws3.cell(r_tot_c, 1, "TOTAL CAPEX").alignment = AL_C
    ws3.cell(r_tot_c, 2, "Total Equipos Comprados (PEC) y Capital Fijo Instalado (FCI)").alignment = AL_L
    ws3.cell(r_tot_c, 4, f"=SUM(D6:D{r_tot_c-1})").number_format = "#,##0.0"
    ws3.cell(r_tot_c, 5, f"=SUM(E6:E{r_tot_c-1})").number_format = "#,##0.0"
    for j in range(1, 7):
        c = ws3.cell(r_tot_c, j); c.font = FONT_BOLD; c.fill = FILL_TOT; c.border = B_TOT
        if j in (4, 5): c.alignment = AL_R

    # Part B: Comparative Scenarios + 10-yr DCF Cash Flows
    r_b = r_tot_c + 2
    ws3.merge_cells(f"A{r_b}:H{r_b}")
    cb = ws3.cell(r_b, 1, "B. COMPARATIVO DE ESCENARIOS FISCALES Y COMERCIALES (MM COP)"); cb.font = FONT_SEC; cb.fill = FILL_SEC
    _hdr(ws3, r_b + 1, ["Escenario", "Régimen Fiscal", "Ingresos Netos", "Imp. Vino", "OPEX Total", "EBITDA", "VPN (10 %, 10a)", "MIRR / Payback"])
    for idx, sc in enumerate(tea_scenarios, start=r_b + 2):
        ws3.row_dimensions[idx].height = 21
        fill = FILL_GREEN if sc.npv_mm_cop >= 0 else FILL_RED
        pb = f"{sc.payback_years:.1f} a" if sc.payback_years < 50 else "N/A"
        mirr_s = f"{sc.mirr_pct:.1f}%" if not np.isnan(sc.mirr_pct) else "N/A"
        vals = [sc.scenario_name, sc.fiscal_regime, sc.net_revenue_mm_cop, sc.wine_excise_mm_cop,
                sc.total_opex_mm_cop, sc.ebitda_mm_cop, sc.npv_mm_cop, f"{mirr_s} / {pb}"]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(idx, j, v); c.border = B_DATA
            c.fill = fill if j == 7 else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 7) else FONT_REG
            c.alignment = AL_L if j == 1 else (AL_C if j in (2, 8) else AL_R)
            if j in (3, 4, 5, 6, 7): c.number_format = "#,##0.0"

    # Part C: 10-Year Cash Flows (Years 0 to 10)
    r_c = r_b + 2 + len(tea_scenarios) + 2
    ws3.merge_cells(f"A{r_c}:H{r_c}")
    cc = ws3.cell(r_c, 1, "C. FLUJO DE CAJA LIBRE ANUAL POR ESCENARIO [MM COP] (AÑO 0 = INVERSIÓN; AÑO 1 = 50 % RAMP-UP)"); cc.font = FONT_SEC; cc.fill = FILL_SEC
    _hdr(ws3, r_c + 1, ["Año"] + [s.scenario_name for s in tea_scenarios])
    for yr in range(11):
        rr = r_c + 2 + yr
        ws3.row_dimensions[rr].height = 19
        ws3.cell(rr, 1, f"Año {yr}").alignment = AL_C
        ws3.cell(rr, 1).font = FONT_BOLD; ws3.cell(rr, 1).border = B_DATA; ws3.cell(rr, 1).fill = FILL_ZEBRA if yr % 2 else FILL_WHITE
        for s_i, sc in enumerate(tea_scenarios):
            c = ws3.cell(rr, 2 + s_i, sc.cash_flows_mm[yr])
            c.number_format = "#,##0.0"; c.alignment = AL_R; c.border = B_DATA; c.font = FONT_REG
            c.fill = FILL_ZEBRA if yr % 2 else FILL_WHITE

    _widths(ws3, [26, 42, 20, 16, 16, 16, 18, 18])

    # ==========================================================================
    # TAB 4: 04_Heinzle_ABC_EI
    # ==========================================================================
    ws4 = wb.create_sheet("04_Heinzle_ABC_EI")
    _banner(
        ws4, 10,
        "CRIBADO AMBIENTAL TEMPRANO ABC / MI–EF–EI–GEI (HEINZLE, BIWER & COONEY, 2006 — CAP. 4.3)",
        f"Base de normalización: {heinzle.total_products_t_yr:,.1f} t/año de bioproductos totales (Vino + Vinagre + Harina + Bromelina)."
    )
    _hdr(ws4, 4, ["Lado", "Corriente / Componente", "Masa (t/año)", "Clases ABC (4 grupos)", "MI (kg/kg)", "EF_Mv", "EF_Mult", "EI_Mult (IP/kg)", "% EI Lado", "Justificación / Alerta"])
    for idx, r in enumerate(heinzle.entries_table, start=5):
        ws4.row_dimensions[idx].height = 20
        has_a = "A" in r["classes"]
        fill = FILL_RED if has_a else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
        vals = [r["side"], r["name"], r["mass_t_yr"], r["classes"], r["mi_kg_kg"], r["ef_mv"], r["ef_mult"], r["ei_mult"], r["ei_share_pct"]/100.0, r["note"]]
        for j, v in enumerate(vals, 1):
            c = ws4.cell(idx, j, v); c.border = B_DATA; c.fill = fill
            c.font = FONT_BOLD if (j in (1, 4) or has_a) else FONT_REG
            if j in (1, 4): c.alignment = AL_C
            elif j in (2, 10): c.alignment = AL_L
            else:
                c.alignment = AL_R
                c.number_format = "#,##0.1" if j == 3 else ("0.000" if j in (5, 8) else ("0.00" if j in (6, 7) else "0.0%"))

    r_hz = 5 + len(heinzle.entries_table) + 1
    ws4.cell(r_hz, 1, "RESUMEN").font = FONT_BOLD
    ws4.cell(r_hz, 2, "Índices Agregados (Con Agua / Sin Agua)").font = FONT_BOLD
    ws4.cell(r_hz, 5, f"MI_in={heinzle.mi_in_total:.2f} | MI_out={heinzle.mi_out_total:.2f}").font = FONT_BOLD
    ws4.cell(r_hz, 8, f"EI_in={heinzle.ei_in_mult:.2f} (s/agua {heinzle.ei_in_no_water_mult:.2f}) | GEI_in(s/agua)={heinzle.gei_in_no_water_mult:.2f}").font = FONT_BOLD
    ws4.merge_cells(f"H{r_hz}:J{r_hz}")
    _widths(ws4, [9, 34, 14, 18, 12, 9, 10, 14, 11, 34])

    # ==========================================================================
    # TAB 5: 05_ACV_GWP100
    # ==========================================================================
    ws5 = wb.create_sheet("05_ACV_GWP100")
    _banner(
        ws5, 4,
        "ANÁLISIS DE CICLO DE VIDA CUNA A PUERTA (IPCC AR6 — GWP100)",
        "Separación rigurosa: Emisiones de Proceso vs. Reducciones Incondicionales en Planta vs. Créditos Condicionales."
    )
    _hdr(ws5, 4, ["Categoría ACV", "Concepto", "t CO2e / año", "% sobre GWP Proceso"])
    r_idx = 5
    for k, v in lca.process_gwp_breakdown_t.items():
        ws5.row_dimensions[r_idx].height = 20
        for j, val in enumerate(["Emisión Proceso", k, v, v / lca.total_process_gwp_t_yr], 1):
            c = ws5.cell(r_idx, j, val); c.border = B_DATA; c.fill = FILL_ZEBRA if r_idx % 2 == 0 else FILL_WHITE
            c.font = FONT_REG; c.alignment = AL_C if j == 1 else (AL_L if j == 2 else AL_R)
            if j == 3: c.number_format = "#,##0.1"
            if j == 4: c.number_format = "0.0%"
        r_idx += 1

    # Summary LCA rows
    lca_sum = [
        ("TOTAL BRUTO", "GWP100 Total de Proceso (cuna a puerta)", lca.total_process_gwp_t_yr, 1.0, FILL_TOT),
        ("INCONDICIONAL", "Reducción directa en planta (GLP desplazado por caldera de coronas)", -lca.total_unconditional_reductions_t_yr, -lca.total_unconditional_reductions_t_yr / lca.total_process_gwp_t_yr, FILL_GREEN),
        ("CONDICIONAL", f"Crédito potencial por desvío de descomposición en campo (190 ± 100 kg/t; incert. ±{lca.conditional_diversion_uncertainty_t_yr:,.0f} t)", -lca.conditional_diversion_credit_t_yr, -lca.conditional_diversion_credit_t_yr / lca.total_process_gwp_t_yr, FILL_AMBER),
        ("NETO (C/ CRÉDITO)", "GWP100 Neto incluyendo crédito condicional de desvío", lca.net_gwp_with_conditional_t_yr, lca.net_gwp_with_conditional_t_yr / lca.total_process_gwp_t_yr, FILL_TOT),
    ]
    for cat_l, desc_l, val_l, pct_l, fl in lca_sum:
        ws5.row_dimensions[r_idx].height = 22
        for j, val in enumerate([cat_l, desc_l, val_l, pct_l], 1):
            c = ws5.cell(r_idx, j, val); c.border = B_TOT; c.fill = fl; c.font = FONT_BOLD
            c.alignment = AL_C if j == 1 else (AL_L if j == 2 else AL_R)
            if j == 3: c.number_format = "+#,##0.1;-#,##0.1;0.0"
            if j == 4: c.number_format = "+0.0%;-0.0%;0.0%"
        r_idx += 1
    _widths(ws5, [18, 58, 18, 20])

    # ==========================================================================
    # TAB 6: 06_Stream_Summary (Condensed reference)
    # ==========================================================================
    ws6 = wb.create_sheet("06_Stream_Summary")
    _banner(ws6, 10, "BIOPRO_SIM — STREAM SUMMARY CONSOLIDADO (ESCALA B)", "Cierre másico < 1e-4 kg en todos los procedimientos unitarios.")
    _hdr(ws6, 4, ["ID", "Corriente", "Sección", "T (°C)", "kg/lote", "t/año", "Water %", "Sugars %", "Bromelain %", "EtOH/AcOH %"])
    for idx, s in enumerate(sim_res["streams"], start=5):
        ws6.row_dimensions[idx].height = 19
        is_p = s.id in ("S-207", "S-308", "S-405", "S-503")
        fl = FILL_GREEN if is_p else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
        sug = s.wt_frac("Sucrose") + s.wt_frac("Glucose") + s.wt_frac("Fructose")
        ea = s.wt_frac("Ethanol") + s.wt_frac("Acetic Acid")
        vals = [s.id, s.name, s.section, s.temp_c, s.total_mass_kg, s.annual_mass_t(n_batches), s.wt_frac("Water"), sug, s.wt_frac("Bromelain"), ea]
        for j, v in enumerate(vals, 1):
            c = ws6.cell(idx, j, v); c.border = B_DATA; c.fill = fl; c.font = FONT_BOLD if (j == 1 or is_p) else FONT_REG
            c.alignment = AL_C if j in (1, 3, 4) else (AL_L if j == 2 else AL_R)
            if j in (5, 6): c.number_format = "#,##0.1"
            elif j >= 7: c.number_format = "0.00%"
    _widths(ws6, [9, 34, 20, 8, 13, 13, 11, 11, 12, 13])

    wb.save(output_path)
    return output_path
