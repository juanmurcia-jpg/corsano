from typing import List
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


def export_major_fixes_v53_excel(
    output_path: str,
    pinch,
    collin_list: List,
    mlca,
    coupled_tea: List,
    mc_des_list: List,
) -> str:
    wb = Workbook()

    # --- TAB 1: Análisis Pinch Térmico ---
    ws1 = wb.active
    ws1.title = "01_Analisis_Pinch_Termico"
    _banner(
        ws1, 7,
        "CORRECCIÓN MAYOR 1 (v5.3) — ANÁLISIS PINCH TÉRMICO (PROBLEM TABLE ALGORITHM)",
        f"ΔT_min = {pinch.dt_min_c:.0f} °C | T_Pinch = {pinch.t_pinch_shifted_c:.1f} °C | Q_rec = {pinch.q_recovery_max_kw:.1f} kW_th ({pinch.q_recovery_gj_yr:.0f} GJ/año) | Ahorro GLP = {pinch.lpg_savings_pct_of_v52:.1f}%."
    )
    _hdr(ws1, 4, ["ID", "Corriente Térmica", "Tipo", "T_entrada (°C)", "T_objetivo (°C)", "Carga (kW_th)", "Carga (GJ/año)"])
    for idx, s in enumerate(pinch.streams, start=5):
        ws1.row_dimensions[idx].height = 19
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        vals = [s.stream_id, s.name, s.stream_type, s.t_supply_c, s.t_target_c, s.duty_kw_avg, s.duty_gj_yr]
        for j, v in enumerate(vals, 1):
            c = ws1.cell(idx, j, v); c.border = B_DATA; c.fill = fl
            c.font = FONT_BOLD if j in (1, 3) else FONT_REG
            c.alignment = AL_L if j == 2 else (AL_C if j in (1, 3) else AL_R)
            if j >= 4: c.number_format = "#,##0.1"

    r_sw = 5 + len(pinch.streams) + 2
    ws1.merge_cells(f"A{r_sw}:F{r_sw}")
    csw = ws1.cell(r_sw, 1, "BARRIDO DE ΔT_min (SENSIBILIDAD DE RECUPERACIÓN TÉRMICA PINCH)")
    csw.font = FONT_SEC; csw.fill = FILL_SEC
    _hdr(ws1, r_sw + 1, ["ΔT_min (°C)", "T_Pinch (°C)", "Q_H,min (kW)", "Q_C,min (kW)", "Q_rec (kW)", "Q_rec (GJ/año)"])
    for k, sw in enumerate(pinch.dt_sweep, start=r_sw + 2):
        ws1.row_dimensions[k].height = 19
        vals = [sw["dt_min_c"], sw["t_pinch_c"], sw["qh_min_kw"], sw["qc_min_kw"], sw["q_rec_kw"], sw["q_rec_gj_yr"]]
        for j, v in enumerate(vals, 1):
            c = ws1.cell(k, j, v); c.border = B_DATA; c.fill = FILL_GREEN if sw["dt_min_c"] == 10.0 else FILL_WHITE
            c.font = FONT_BOLD if sw["dt_min_c"] == 10.0 else FONT_REG
            c.alignment = AL_R; c.number_format = "#,##0.1"
    _widths(ws1, [12, 32, 12, 15, 15, 15, 16])

    # --- TAB 2: Colinealidad de Brun e Identificabilidad Práctica ---
    ws2 = wb.create_sheet("02_Colinealidad_Brun_DoE")
    _banner(
        ws2, 8,
        "CORRECCIÓN MAYOR 2 (v5.3) — IDENTIFICABILIDAD PRÁCTICA (ÍNDICE DE COLINEALIDAD DE BRUN γ_K)",
        "Umbral de identificabilidad práctica: γ_K <= 15 (Brun et al., 2001). Define el diseño experimental piloto mínimo (DoE)."
    )
    _hdr(ws2, 4, ["Unidad", "Modelo Dinámico", "N Parámetros", "γ_K Completo", "Mejor Subconjunto (γ_K<=15)", "γ_K Subconjunto", "Par Más Colineal (γ)", "Protocolo Experimental DoE Requerido"])
    for idx, c in enumerate(collin_list, start=5):
        ws2.row_dimensions[idx].height = 34
        fg_txt = ">10,000 (No ident.)" if c.full_subset_gamma >= 1e4 else f"{c.full_subset_gamma:,.1f}"
        vals = [
            c.unit_id, c.model_name, len(c.param_names), fg_txt,
            ", ".join(c.best_identifiable_subset), c.best_subset_gamma,
            f"{c.worst_pair[0]}–{c.worst_pair[1]} ({c.worst_pair_gamma:,.1f})",
            c.experimental_doe_recommendation
        ]
        for j, v in enumerate(vals, 1):
            cell = ws2.cell(idx, j, v); cell.border = B_DATA
            cell.fill = FILL_RED if j == 4 else (FILL_GREEN if j in (5, 6) else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE))
            cell.font = FONT_BOLD if j in (1, 4, 6) else FONT_REG
            cell.alignment = AL_L if j in (2, 5, 7, 8) else (AL_C if j in (1, 3, 4) else AL_R)
            if j == 6: cell.number_format = "0.00"
    _widths(ws2, [10, 26, 13, 18, 28, 15, 24, 52])

    # --- TAB 3: ACV Multicriterio ISO 14044, Asignación y EVEI ---
    ws3 = wb.create_sheet("03_ACV_Multicriterio_EVEI")
    _banner(
        ws3, 8,
        "CORRECCIÓN MAYOR 3 (v5.3) — ACV MULTICRITERIO ISO 14044 (5 CATEGORÍAS), ASIGNACIÓN Y EVEI",
        f"Unidad Funcional: {mlca.functional_unit}."
    )
    _hdr(ws3, 4, ["Categoría de Impacto (Cuna-a-Puerta)", "Total Anual", "Unidad", "Hotspot #1", "Hotspot #2", "Observación Burden-Shifting"])
    cat_rows = [
        ("Cambio Climático (GWP100, IPCC AR6)", mlca.gwp_t_co2e_yr, "t CO2e/año", "Botellas vidrio", "Diésel ZNI + GLP v5.2", "Aumenta por GLP real (+633 GJ/año)"),
        ("Material Particulado (PM2,5)", mlca.pm25_kg_yr, "kg PM2.5e/año", "Botellas vidrio", "Diésel ZNI + Caldera coronas", "Exige multiciclón / filtro mangas en P-503"),
        ("Acidificación Terrestre (AP)", mlca.acidification_kg_so2e_yr, "kg SO2e/año", "Botellas vidrio", "Diésel ZNI (NOx/SO2)", "Mitigable con PV solar ZNI"),
        ("Eutrofización Dulceacuícola (EP)", mlca.eutrophication_kg_po4e_yr, "kg PO4e/año", "Botellas + energía", "PTAR P-505 remanente", "97% DQO removida protege río Atrato"),
        ("Huella Hídrica Neta (WF)", mlca.net_water_footprint_m3_yr, "m³/año", "Lavado P-101", "CIP S2–S4 (−cond. P-306)", "Reúso condensado liofilizador ahorra 99 m³"),
    ]
    for idx, r in enumerate(cat_rows, start=5):
        ws3.row_dimensions[idx].height = 20
        for j, v in enumerate(r, 1):
            c = ws3.cell(idx, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
            c.font = FONT_BOLD if j in (1, 2) else FONT_REG
            c.alignment = AL_L if j in (1, 4, 5, 6) else (AL_C if j == 3 else AL_R)
            if j == 2: c.number_format = "#,##0.1"

    ws3.merge_cells("A12:H12")
    ca = ws3.cell(12, 1, "ASIGNACIÓN MULTIFUNCIONAL ISO 14044 (ECONÓMICA VS. MÁSICA) Y ANÁLISIS DE VALOR / EVEI")
    ca.font = FONT_SEC; ca.fill = FILL_SEC
    _hdr(ws3, 13, ["Producto", "Unidad", "Asig. Econ (%)", "Asig. Masa (%)", "GWP Econ (kg/u)", "GWP Masa (kg/u)", "Margen VOP−COP (MM)", "EVEI (MM COP / t CO2e)"])
    for idx, (al, ev) in enumerate(zip(mlca.allocation_table, mlca.evei_table), start=14):
        ws3.row_dimensions[idx].height = 20
        vals = [
            al["product"], al["unit"], al["econ_share_pct"]/100.0, al["mass_share_pct"]/100.0,
            al["gwp_econ_kg_per_unit"], al["gwp_mass_kg_per_unit"], ev["margin_mm_yr"], ev["evei_mm_cop_per_tco2"]
        ]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(idx, j, v); c.border = B_DATA; c.fill = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
            c.font = FONT_BOLD if j in (1, 7, 8) else FONT_REG
            c.alignment = AL_L if j == 1 else (AL_C if j == 2 else AL_R)
            if j in (3, 4): c.number_format = "0.0%"
            elif j in (5, 6): c.number_format = "0.00"
            else: c.number_format = "+#,##0.1;-#,##0.1;0.0"
    _widths(ws3, [28, 15, 14, 14, 15, 15, 20, 22])

    # --- TAB 4: Esc. 5 Lean (ΔVPN > 0), HACCP Bromelina y Estrés Fluvial Chocó ---
    ws4 = wb.create_sheet("04_Esc5_Lean_HACCP_Fluvial")
    _banner(
        ws4, 10,
        "CORRECCIÓN MAYOR 4 (v5.3) — ÓPTIMO LEAN (SIN 2.º CIP), CALIDAD HACCP BROMELINA Y TRÁNSITO FLUVIAL",
        "CEPCI base = 800 (2026) | TRM = 4.150 COP/USD | Warm-up 7 días | N=30 réplicas CRN."
    )
    _hdr(ws4, 4, [
        "Escenario Evaluado", "FCI Total (MM)", "Δ FCI vs Base", "Merma (t/año)", "Zero-Runs (/año)",
        "Retención Bromelina (%)", "Espera UF-2 (h)", "VPN Acoplado ± IC95 (MM)", "Δ VPN vs Base (MM)", "¿Signif. 95%?"
    ])
    for idx, (ct, mcd) in enumerate(zip(coupled_tea, mc_des_list), start=5):
        ws4.row_dimensions[idx].height = 22
        is_lean = "Lean" in ct.scenario_name
        ret_pct = mcd.kpi_stats["bromelain_activity_retention_pct"].mean
        hold_h = mcd.kpi_stats["mean_uf2_hold_h"].mean
        vals = [
            ct.scenario_name, ct.fci_total_mm, ct.delta_fci_vs_base_mm, ct.mean_annual_spoilage_t, ct.mean_annual_zero_runs,
            ret_pct/100.0, hold_h, f"{ct.mean_npv_mm:+,.0f} ± {ct.ci95_npv_half_mm:,.0f}",
            ct.delta_npv_vs_base_mean_mm, "Base" if idx == 5 else ("SÍ (p<0,05)" if ct.delta_npv_significant_95 else "No signif.")
        ]
        for j, v in enumerate(vals, 1):
            c = ws4.cell(idx, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if (is_lean and j in (8, 9, 10)) else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 8, 9) else FONT_REG
            if j == 1: c.alignment = AL_L
            elif j in (8, 10): c.alignment = AL_C
            elif j == 6: c.alignment = AL_R; c.number_format = "0.0%"
            else:
                c.alignment = AL_R
                c.number_format = "+#,##0.0;-#,##0.0;0.0" if j in (3, 9) else "#,##0.1"
    _widths(ws4, [38, 14, 14, 13, 14, 19, 14, 21, 16, 14])

    wb.save(output_path)
    return output_path
