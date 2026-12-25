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


def export_critical_fixes_v52_excel(
    output_path: str,
    boiler_comp: Dict,
    water_comp: Dict,
    thermo_suite: Dict,
    v51_ideal_npv: float,
    v52_rigorous_ideal_npv: float,
    coupled_results: List,
) -> str:
    wb = Workbook()

    # --- TAB 1: Corrección Crítica 1A — Caldera PCI_ar y Balance Hídrico Cerrado ---
    ws1 = wb.active
    ws1.title = "01_Caldera_PCI_y_Agua_Cerrada"
    _banner(
        ws1, 7,
        "CORRECCIÓN CRÍTICA 1A (v5.2) — CIERRE TERMODINÁMICO CALDERA (PCI_ar) Y BALANCE HÍDRICO",
        "Elimina la sobreestimación HHV en biomasa al 80% de humedad (incorpora prensa P-503P a 50% hum.) y cierra la PTAR."
    )
    _hdr(ws1, 4, ["Caso Caldera P-503", "Humedad Aliment. (%)", "¿Combustión Viable?", "Calor Útil Coronas (GJ/año)", "Respaldo GLP (GJ/año)", "Autonomía Térmica (%)", "Observación Termodinámica"])
    b_rows = [
        ("v5.1 HHV Ingenuo (anterior)", 0.80, "NO (Inválido)", boiler_comp["v51_bio_gj"], boiler_comp["v51_lpg_gj"], boiler_comp["v51_bio_gj"]/boiler_comp["tot_heat_gj"], "Usaba 0,20 × PCS_seco × 0,80 sin descontar calor latente de 800 kg H2O"),
        ("Directo 80% hum. (PCI_ar)", 0.80, "NO (>55% hum.)", boiler_comp["direct80_bio_gj"], boiler_comp["direct80_lpg_gj"], boiler_comp["direct80_bio_gj"]/boiler_comp["tot_heat_gj"], "Calor latente absorbe 1,95 GJ/t; no sostiene combustión en parrilla"),
        ("v5.2 Prensado P-503P (50% hum., PCI_ar)", 0.50, "SÍ (<=55% hum.)", boiler_comp["v52_bio_gj"], boiler_comp["v52_lpg_gj"], boiler_comp["v52_bio_gj"]/boiler_comp["tot_heat_gj"], "Prensa de tornillo P-503P (96% MS) -> 2,034 GJ/t fresca; +633 GJ/año GLP real"),
    ]
    for idx, r in enumerate(b_rows, start=5):
        ws1.row_dimensions[idx].height = 22
        is_ok = idx == 7
        for j, v in enumerate(r, 1):
            c = ws1.cell(idx, j, v); c.border = B_DATA
            c.fill = (FILL_GREEN if is_ok else FILL_RED) if j == 3 else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 3, 6) else FONT_REG
            if j in (1, 7): c.alignment = AL_L
            elif j == 3: c.alignment = AL_C
            elif j in (2, 6): c.alignment = AL_R; c.number_format = "0.0%"
            else: c.alignment = AL_R; c.number_format = "#,##0.1"

    ws1.merge_cells("A10:G10")
    cw = ws1.cell(10, 1, "BALANCE HÍDRICO CERRADO HACIA PTAR (P-504/P-505) — SIN CONSTANTE HARDCODED DE 4.050 m³/AÑO")
    cw.font = FONT_SEC; cw.fill = FILL_SEC; ws1.row_dimensions[10].height = 20
    _hdr(ws1, 11, ["Corriente / Rubro Hídrico", "Caudal (m³/año)", "Participación (%)", "Destino / Tratamiento", "Tag", "Comparación vs. v5.1", "Notas de Cierre"])
    tot_w = water_comp["v52_total_ptar_m3"]
    w_rows = [
        ("Agua de lavado de fruta (P-101, 0,5 m³/t)", water_comp["wash_p101_m3"], water_comp["wash_p101_m3"]/tot_w, "PTAR (P-504 -> P-505)", "[S]", "Incluida en balance", "Lavado + arrastre suciedad campo"),
        ("Agua de lavado CIP unidades (S2–S4)", water_comp["cip_units_m3"], water_comp["cip_units_m3"]/tot_w, "PTAR (P-504 -> P-505)", "[S]", "Suma algebraica 13 equipos", "15 L/m² membranas + 120 L/m³ tanques"),
        ("Licor prensado de coronas (S-501W, P-503P)", water_comp["crown_pressate_m3"], water_comp["crown_pressate_m3"]/tot_w, "PTAR (P-504 -> P-505)", "[L]", "NUEVA corriente v5.2", "Agua extraída al prensar 80% -> 50%"),
        ("TOTAL EFLUENTE CERRADO A PTAR (v5.2)", tot_w, 1.0, "P-504 Electrocoag. + P-505", "[C/S]", f"+{(tot_w/water_comp['v51_hardcoded_m3']-1)*100:.1f}% vs. 4.050 fijo", "Fluye directo a OPEX PTAR en tea.py"),
        ("Condensado liofilizador (S-308V, agua limpia)", water_comp["condensate_m3"], water_comp["condensate_m3"]/tot_w, "Reúso lavado / caldera", "[L]", "Crédito agua fresca", "No carga PTAR; reduce captación"),
    ]
    for idx, r in enumerate(w_rows, start=12):
        ws1.row_dimensions[idx].height = 20
        is_tot = idx == 15
        for j, v in enumerate(r, 1):
            c = ws1.cell(idx, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if is_tot else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if (is_tot or j == 1) else FONT_REG
            if j in (1, 4, 6, 7): c.alignment = AL_L
            elif j == 5: c.alignment = AL_C
            elif j == 3: c.alignment = AL_R; c.number_format = "0.0%"
            else: c.alignment = AL_R; c.number_format = "#,##0.1"
    _widths(ws1, [36, 15, 16, 22, 16, 22, 42])

    # --- TAB 2: Corrección Crítica 1B — Estabilidad Térmica Dinámica dT/dt ---
    ws2 = wb.create_sheet("02_Estabilidad_Termica_dTdt")
    _banner(
        ws2, 10,
        "CORRECCIÓN CRÍTICA 1B (v5.2) — BALANCE TÉRMICO DINÁMICO dT/dt Y ESTABILIDAD (HL vs. HG)",
        "Verificación no isotérmica de P-206 (Vino, 4-EDO) y P-404 (Acetificador, 7-EDO) en clima tropical del Chocó."
    )
    _hdr(ws2, 4, [
        "Equipo", "Escenario Enfriamiento", "Duración (h)", "¿Completó?", "Prod. Final (g/L)",
        "T_max (°C)", "HG+W Máx (kW)", "HL Cap. 32°C (kW)", "Ratio HL/HG", "Veredicto Estabilidad"
    ])
    for idx, key in enumerate(["P206_normal", "P206_derated", "P206_tower", "P404_normal", "P404_derated", "P404_tower"], start=5):
        r = thermo_suite[key]
        ws2.row_dimensions[idx].height = 21
        fl_v = FILL_GREEN if r.thermally_stable else (FILL_AMBER if r.completed else FILL_RED)
        vals = [
            r.unit_id, r.scenario_name, r.duration_h, "SÍ" if r.completed else "NO",
            r.final_product_gL, r.T_max_c, r.HG_total_max_kw, r.HL_capacity_at_32c_kw,
            r.stability_ratio_HL_HG, r.verdict
        ]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(idx, j, v); c.border = B_DATA
            c.fill = fl_v if j in (9, 10) else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 9, 10) else FONT_REG
            if j in (2, 10): c.alignment = AL_L
            elif j in (1, 4): c.alignment = AL_C
            else: c.alignment = AL_R; c.number_format = "0.00"
    _widths(ws2, [10, 28, 12, 11, 15, 11, 14, 15, 12, 30])

    # --- TAB 3: Corrección Crítica 2 — Lazo Bidireccional DES -> CAPEX/OPEX -> TEA ---
    ws3 = wb.create_sheet("03_Lazo_Acoplado_DES_TEA")
    _banner(
        ws3, 12,
        "CORRECCIÓN CRÍTICA 2 (v5.2) — LAZO BIDIRECCIONAL CERRADO EDO + DES (WARM-UP 7 d, N=30 CRN) → TEA",
        f"Referencia v5.1 Ideal (sin correcciones): VPN = {v51_ideal_npv:+,.0f} MM COP | v5.2 Termo Riguroso (sin pérdidas DES): VPN = {v52_rigorous_ideal_npv:+,.0f} MM COP."
    )
    _hdr(ws3, 4, [
        "Escenario Acoplado (Warm-up 7 d, N=30 CRN)", "PEC Total (MM)", "FCI Total (MM)", "Δ FCI vs Base",
        "Merma Fruta (t/año)", "Zero-Runs (/año)", "Fuga Ing.+OPEX (MM/año)", "EBITDA Medio (MM/año)",
        "VPN Medio ± IC95 (MM)", "Δ VPN vs Base (MM)", "IC 95% Δ VPN", "Payback Incr. (años)"
    ])
    for idx, c in enumerate(coupled_results, start=5):
        ws3.row_dimensions[idx].height = 22
        is_best = (c is coupled_results[-1])
        fuga_tot = c.mean_spoilage_rev_loss_mm_yr + c.mean_zerorun_loss_mm_yr + c.holiday_surcharge_mm_yr
        pb_txt = "Base" if idx == 5 else (f"{c.incremental_payback_yr:.2f}" if c.incremental_payback_yr is not None else "N/A")
        ci_d_txt = "Base" if idx == 5 else f"[{c.delta_npv_vs_base_ci95_lo:+,.0f}; {c.delta_npv_vs_base_ci95_hi:+,.0f}]" + (" *" if c.delta_npv_significant_95 else "")
        vals = [
            c.scenario_name, c.pec_total_mm, c.fci_total_mm, c.delta_fci_vs_base_mm,
            c.mean_annual_spoilage_t, c.mean_annual_zero_runs, fuga_tot, c.mean_ebitda_mm,
            f"{c.mean_npv_mm:+,.0f} ± {c.ci95_npv_half_mm:,.0f}", c.delta_npv_vs_base_mean_mm, ci_d_txt, pb_txt
        ]
        for j, v in enumerate(vals, 1):
            cell = ws3.cell(idx, j, v); cell.border = B_DATA
            cell.fill = FILL_GREEN if (is_best and j in (9, 10, 11)) else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            cell.font = FONT_BOLD if j in (1, 9, 10) else FONT_REG
            if j == 1: cell.alignment = AL_L
            elif j in (9, 11, 12): cell.alignment = AL_C
            else:
                cell.alignment = AL_R
                cell.number_format = "+#,##0.0;-#,##0.0;0.0" if j in (4, 10) else "#,##0.1"
    _widths(ws3, [36, 13, 13, 13, 15, 13, 18, 16, 19, 15, 22, 15])

    # --- TAB 4: Desglose de Ajustes CAPEX (PEC) por Escenario ---
    ws4 = wb.create_sheet("04_Desglose_CAPEX_Acoplado")
    _banner(
        ws4, 6,
        "DESGLOSE DE AJUSTES CAPEX (PEC EN MM COP) POR ESCENARIO DE BLINDAJE (THROUGHPUT-ADJUSTMENT)",
        "Incluye P-503P obligatoria, 2.º skid CIP, buffer frío 1.500 L, ATS redundante y recorte modular de generador/chiller ZNI."
    )
    _hdr(ws4, 4, ["Rubro PEC [MM COP]"] + [c.short_label.replace("\n", " ") for c in coupled_results] + ["Criterio de Escalamiento"])
    rubros = list(coupled_results[0].capex_breakdown_mm.keys())
    notes_r = [
        "Catálogo TRL-9 Tabla 3.1 (16 paquetes)",
        "Obligatoria Corrección #1 (80% -> 50% hum.)",
        "Elimina 95% de cola CIP (28,8 -> 1,4 h/mes)",
        "Elimina 100% de bloqueo P-305 ante P-306",
        "Transferencia <5 s reduce 89% zero-runs P-404",
        "2,8 MM COP/kWe × Δ Pico P95 ZNI",
        "1,8 MM COP/kW_th × Δ Pico P95 Chiller",
    ]
    for idx, (rub, nt) in enumerate(zip(rubros, notes_r), start=5):
        ws4.row_dimensions[idx].height = 20
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        vals = [rub] + [c.capex_breakdown_mm[rub] for c in coupled_results] + [nt]
        for j, v in enumerate(vals, 1):
            cell = ws4.cell(idx, j, v); cell.border = B_DATA; cell.fill = fl
            cell.font = FONT_BOLD if j == 1 else FONT_REG
            if j in (1, 6): cell.alignment = AL_L
            else: cell.alignment = AL_R; cell.number_format = "#,##0.1"
    # Total PEC & FCI rows
    r_tot = 5 + len(rubros)
    for k_off, (lbl_t, vals_t) in enumerate([
        ("TOTAL PEC [MM COP]", [c.pec_total_mm for c in coupled_results]),
        ("TOTAL FCI INSTALADO (× 3,14 Lang) [MM COP]", [c.fci_total_mm for c in coupled_results]),
    ]):
        rr = r_tot + k_off
        ws4.row_dimensions[rr].height = 21
        row_v = [lbl_t] + vals_t + ["Base para mantenimiento (5%), seguros (3%) y depreciación"]
        for j, v in enumerate(row_v, 1):
            cell = ws4.cell(rr, j, v); cell.border = B_DATA; cell.fill = FILL_GREEN if k_off == 1 else FILL_SEC
            cell.font = FONT_BOLD
            if j in (1, 6): cell.alignment = AL_L
            else: cell.alignment = AL_R; cell.number_format = "#,##0.1"
    _widths(ws4, [34, 15, 15, 15, 17, 42])

    wb.save(output_path)
    return output_path
