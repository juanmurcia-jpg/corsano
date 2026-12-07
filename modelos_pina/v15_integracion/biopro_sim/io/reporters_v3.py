from typing import Dict, List, Optional
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule

FILL_HDR = PatternFill("solid", fgColor="1B4D3E")
FILL_SUB = PatternFill("solid", fgColor="2C6E58")
FILL_ZEBRA = PatternFill("solid", fgColor="F4F8F6")
FILL_WHITE = PatternFill("solid", fgColor="FFFFFF")
FILL_TOT = PatternFill("solid", fgColor="E2EEEA")
FILL_GREEN = PatternFill("solid", fgColor="D9F2E6")
FILL_RED = PatternFill("solid", fgColor="FADBD8")
FILL_AMBER = PatternFill("solid", fgColor="FFF0CC")

FONT_TITLE = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
FONT_SUB = Font(name="Calibri", size=9.5, italic=True, color="E0ECE8")
FONT_HDR = Font(name="Calibri", size=9.5, bold=True, color="FFFFFF")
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


def export_dynamic_v3_excel(
    output_path: str,
    sim_v2: Dict,
    sim_v3: Dict,
    outage_suite: Dict,
    tea_v2,
    tea_v3,
    mf_study: Optional[Dict] = None,
) -> str:
    wb = Workbook()

    # --- TAB 1: Comparativo Directo v2.0 Estático vs v3.1 Dinámico (7 equipos EDO) ---
    ws1 = wb.active
    ws1.title = "01_Comparativo_v2_vs_v31"
    _banner(
        ws1, 7,
        "BIOPRO_SIM v3.1 — BENCHMARK DIRECTO: ESTÁTICO (v2.0) VS. DINÁMICO EDO COMPLETO (v3.1)",
        "Acoplamiento de 7 equipos dinámicos: P-204 (MF Mosto), P-206 (Vino), P-304/305 (UF), P-402 (Permeado), P-404 (Acetif.) y P-405 (MF Vinagre)."
    )
    _hdr(ws1, 4, ["Dimensión", "Indicador Clave", "Unidad", "v2.0 Estático", "v3.1 Dinámico", "Variación (%)", "Implicación de Ingeniería ZNI"])

    p2 = {p.id: p for p in sim_v2["procedures"]}
    p3 = {p.id: p for p in sim_v3["procedures"]}
    e2, e3 = sim_v2["energy_summary"], sim_v3["energy_summary"]

    m204 = p3["P-204"].dynamic_result
    m405 = p3["P-405"].dynamic_result

    comp_rows = [
        ("MF Mosto", "Duración MF Mosto sin SO2 (P-204, 35 m2)", "h", p2["P-204"].operations[0].duration_h, m204.duration_h, f"4 resistencias (Laorko): J_prom={m204.j_avg_lmh:.1f} LMH, torta dom."),
        ("MF Vinagre", "Duración MF Vinagre fibra hueca (P-405, 6 m2)", "h", p2["P-405"].operations[0].duration_h, m405.duration_h, f"Backflush 30 min ({m405.n_backflushes} pulsos): J_prom={m405.j_avg_lmh:.1f} LMH"),
        ("Ciclo Lote", "Duración reacción Vino (P-206)", "h", p2["P-206"].operations[1].duration_h, p3["P-206"].operations[1].duration_h, "Calibrado con Murcia Palacios (2013)"),
        ("Ciclo Lote", "Duración reacción Permeado (P-402)", "h", p2["P-402"].operations[1].duration_h, p3["P-402"].operations[1].duration_h, "Menor azúcar inicial -> ciclo 0,9 h más corto"),
        ("Ciclo Lote", "Duración ciclo Acetificador (P-404)", "h", p2["P-404"].operations[1].duration_h, p3["P-404"].operations[1].duration_h, "6-EDO Radau alcanza 54,5 g/L AcOH en 23,2 h"),
        ("Membranas UF", "Duración filtración UF-1 75 kDa (P-304)", "h", p2["P-304"].operations[0].duration_h, p3["P-304"].operations[0].duration_h, "Flujo decae 45,1 -> 13,4 LMH (prom 26,7)"),
        ("Membranas UF", "Duración filtración UF-2 10 kDa (P-305)", "h", p2["P-305"].operations[0].duration_h, p3["P-305"].operations[0].duration_h, "Flujo decae 27,5 -> 8,7 LMH (prom 16,7)"),
        ("Chiller P-206", "Pico enfriamiento fermentador vino (P-206)", "kW_th", p2["P-206"].operations[1].cooling_kw, float(np.max(p3["P-206"].operations[1].profile_cooling_kw)), "Efecto Moresi: pico exponencial +63 % sobre plano"),
        ("Chiller P-404", "Pico enfriamiento acetificador (P-404)", "kW_th", p2["P-404"].operations[1].cooling_kw, float(np.max(p3["P-404"].operations[1].profile_cooling_kw)), "Pico al final de fase exponencial de Acetobacter"),
        ("Planta ZNI", "Pico global Chilled Water (ventana 30–90 h)", "kW_th", e2["peak_cooling_kw"], e3["peak_cooling_kw"], "Dimensionamiento real del chiller ZNI"),
        ("Planta ZNI", "Pico eléctrico global ZNI (ventana 30–90 h)", "kWe", e2["peak_power_kw"], e3["peak_power_kw"], "Incluye bombeo recirculación turbulenta MF (CFV^2.2)"),
        ("Planta ZNI", "Electricidad anual total ZNI", "MWh/año", e2["total_elec_mwh_yr"], e3["total_elec_mwh_yr"], "Integral anual con bombeo dinámico MF/UF"),
        ("TEA (Ley 1816)", "OPEX Anual Total", "MM COP/año", tea_v2.total_opex_mm_cop, tea_v3.total_opex_mm_cop, "Consistencia de balance único conservada"),
        ("TEA (Ley 1816)", "VPN (10 años, 10 % descuento)", "MM COP", tea_v2.npv_mm_cop, tea_v3.npv_mm_cop, "Impacto en VPN base y dimensionamiento eléctrico"),
    ]

    for idx, (dim, ind, u, v2_val, v3_val, note) in enumerate(comp_rows, start=5):
        ws1.row_dimensions[idx].height = 21
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        ws1.cell(idx, 1, dim).alignment = AL_C
        ws1.cell(idx, 2, ind).alignment = AL_L
        ws1.cell(idx, 3, u).alignment = AL_C
        c4 = ws1.cell(idx, 4, v2_val); c4.alignment = AL_R; c4.number_format = "#,##0.2"
        c5 = ws1.cell(idx, 5, v3_val); c5.alignment = AL_R; c5.number_format = "#,##0.2"
        c6 = ws1.cell(idx, 6, f"=(E{idx}-D{idx})/D{idx}"); c6.alignment = AL_R; c6.number_format = "+0.0%;-0.0%;0.0%"
        ws1.cell(idx, 7, note).alignment = AL_L
        for j in range(1, 8):
            c = ws1.cell(idx, j); c.border = B_DATA; c.fill = fl
            c.font = FONT_BOLD if j in (1, 6) else FONT_REG
    ws1.conditional_formatting.add(f"F5:F{4+len(comp_rows)}", CellIsRule(operator="greaterThan", formula=["0.15"], fill=FILL_AMBER, font=Font(bold=True, color="7D6608")))
    _widths(ws1, [15, 38, 13, 14, 14, 14, 48])

    # --- TAB 2: Dinámica MF P-204 & P-405 (CFV, Backflush, 4 Resistencias & Hermia) ---
    if mf_study:
        ws_mf = wb.create_sheet("02_Dinamica_MF_P204_P405")
        _banner(
            ws_mf, 12,
            "DINÁMICA DE MICROFILTRACIÓN TANGENCIAL 0,2 µm (P-204 MOSTO Y P-405 VINAGRE)",
            "Estudio paramétrico de CFV, Backflush automático, 4 resistencias (Laorko et al., 2011) y diagnóstico Hermia (1982)."
        )
        _hdr(ws_mf, 4, [
            "Caso MF", "CFV (m/s)", "TMP (bar)", "Backflush", "Duración (h)", "J_prom (LMH)",
            "J_final (LMH)", "Rm (%)", "Rrf Torta (%)", "Rif-ex (%)", "Rif-in Poro (%)", "Mecanismo Hermia Dominante"
        ])
        labels_mf = [
            ("P-204 Mosto (CFV 1,5 sin BF)", "P204_CFV1.5_noBF", "OFF"),
            ("P-204 Mosto (CFV 2,5 Base sin BF)", "P204_CFV2.5_noBF", "OFF"),
            ("P-204 Mosto (CFV 3,4 sin BF)", "P204_CFV3.4_noBF", "OFF"),
            ("P-204 Mosto (CFV 2,5 + BF 30 min)", "P204_CFV2.5_BF30m", "Cada 30 min"),
            ("P-405 Vinagre (CFV 2,2 sin BF)", "P405_noBF", "OFF"),
            ("P-405 Vinagre (CFV 2,2 + BF 30 min Cetotec)", "P405_BF30m", "Cada 30 min"),
        ]
        for idx, (lbl, key, bf_s) in enumerate(labels_mf, start=5):
            r = mf_study[key]
            ws_mf.row_dimensions[idx].height = 21
            is_base = key in ("P204_CFV2.5_noBF", "P405_BF30m")
            fl = FILL_GREEN if is_base else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            dom_txt = r.dominant_hermia
            if r.hermia_r2:
                dom_txt += f" (R²={max(r.hermia_r2.values()):.3f})"
            vals = [
                lbl, r.cfv_ms, r.tmp_bar, bf_s, r.duration_h, r.j_avg_lmh, r.j_final_lmh,
                r.rm_pct/100.0, r.r_rf_pct/100.0, r.r_if_ex_pct/100.0, r.r_if_in_pct/100.0, dom_txt
            ]
            for j, v in enumerate(vals, 1):
                c = ws_mf.cell(idx, j, v); c.border = B_DATA; c.fill = fl
                c.font = FONT_BOLD if (j == 1 or is_base) else FONT_REG
                if j in (1, 12): c.alignment = AL_L
                elif j == 4: c.alignment = AL_C
                elif j in (2, 3, 5, 6, 7): c.alignment = AL_R; c.number_format = "0.00" if j in (2, 3, 5) else "0.0"
                else: c.alignment = AL_R; c.number_format = "0.0%"
        _widths(ws_mf, [34, 10, 10, 13, 13, 13, 13, 10, 13, 11, 13, 34])

    # --- TAB 3: Prueba de Estrés ZNI Corte Eléctrico (P-404) ---
    ws2 = wb.create_sheet("03_Estres_Corte_ZNI_P404")
    _banner(
        ws2, 8,
        "PRUEBA DE ESTRÉS ZNI — CORTE ELÉCTRICO EN ACETIFICADOR SUMERGIDO (P-404, 6 EDO RADAU)",
        "Cuantificación del colapso de O2 disuelto y muerte anóxica (zero-run) a 45 s vs. respaldo automático en 5 s."
    )
    _hdr(ws2, 4, ["Escenario ZNI", "Corte Aire (s)", "Duración Ciclo (h)", "¿Completó Lote?", "Superv. Celular (%)", "O2 Mín (mg/L)", "AcOH Final (g/L)", "Veredicto Operativo"])
    out_meta = [
        ("Operación Normal (sin corte)", 0, outage_suite["normal_0s"], "SEGURO"),
        ("Respaldo Automático Genset (5 s)", 5, outage_suite["genset_5s"], "SEGURO (Respaldo efectivo)"),
        ("Apagón ZNI sin respaldo (45 s)", 45, outage_suite["blackout_45s"], "FALLA ZERO-RUN (Cultivo muerto)"),
    ]
    for idx, (nm, sec_c, r, verd) in enumerate(out_meta, start=5):
        ws2.row_dimensions[idx].height = 22
        is_fail = not r.completed
        fl = FILL_RED if is_fail else FILL_GREEN
        vals = [nm, sec_c, r.duration_h, "SÍ" if r.completed else "NO (>48 h)", r.survival_pct_post_outage/100.0, r.min_O_mgL, r.final_A_gL, verd]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(idx, j, v); c.border = B_DATA
            c.fill = fl if j in (4, 8) else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 4, 8) else FONT_REG
            c.alignment = AL_L if j in (1, 8) else (AL_C if j in (2, 4) else AL_R)
            if j in (3, 6, 7): c.number_format = "0.00"
            elif j == 5: c.number_format = "0.0%"
    _widths(ws2, [30, 14, 16, 15, 18, 15, 16, 30])

    # --- TAB 4: Trayectorias Dinámicas Muestreadas (P-206, P-404, P-204, P-405, P-304, P-305) ---
    ws3 = wb.create_sheet("04_Trayectorias_EDO")
    _banner(
        ws3, 14,
        "TRAYECTORIAS TEMPORALES EDO (MUESTREADAS EN 40 PUNTOS PARA GRÁFICOS EN EXCEL)",
        "Curvas exactas de Fermentador Vino (P-206), Acetificador (P-404), MF Mosto (P-204), MF Vinagre (P-405) y UF (P-304/P-305)."
    )
    _hdr(ws3, 4, [
        "t Vino (h)", "S Vino (g/L)", "P Vino (g/L)", "Q_cool P-206 (kW)",
        "t Acet (h)", "A Acet (g/L)", "Q_cool P-404 (kW)",
        "t MF-204 (h)", "J MF-204 (LMH)", "t MF-405 (h)", "J MF-405 (LMH)",
        "t UF-1 (h)", "J UF-1 (LMH)", "J UF-2 (LMH)"
    ])
    fw = p3["P-206"].dynamic_result
    ac = p3["P-404"].dynamic_result
    u1 = p3["P-304"].dynamic_result
    u2 = p3["P-305"].dynamic_result

    idx_fw = np.linspace(0, len(fw.t_h)-1, 40, dtype=int)
    idx_ac = np.linspace(0, len(ac.t_h)-1, 40, dtype=int)
    idx_m1 = np.linspace(0, len(m204.t_h)-1, 40, dtype=int)
    idx_m2 = np.linspace(0, len(m405.t_h)-1, 40, dtype=int)
    idx_u1 = np.linspace(0, len(u1.t_h)-1, 40, dtype=int)
    idx_u2 = np.linspace(0, len(u2.t_h)-1, 40, dtype=int)

    for k in range(40):
        rr = 5 + k
        ws3.row_dimensions[rr].height = 18
        fl = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
        vals = [
            float(fw.t_h[idx_fw[k]]), float(fw.S_gL[idx_fw[k]]), float(fw.P_gL[idx_fw[k]]), float(p3["P-206"].operations[1].profile_cooling_kw[idx_fw[k]]),
            float(ac.t_h[idx_ac[k]]), float(ac.A_gL[idx_ac[k]]), float(p3["P-404"].operations[1].profile_cooling_kw[idx_ac[k]]),
            float(m204.t_h[idx_m1[k]]), float(m204.J_lmh[idx_m1[k]]),
            float(m405.t_h[idx_m2[k]]), float(m405.J_lmh[idx_m2[k]]),
            float(u1.t_h[idx_u1[k]]), float(u1.J_lmh[idx_u1[k]]), float(u2.J_lmh[idx_u2[k]]),
        ]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(rr, j, v); c.border = B_DATA; c.fill = fl; c.font = FONT_REG
            c.alignment = AL_R; c.number_format = "0.00"
    _widths(ws3, [11, 11, 11, 15, 11, 11, 15, 12, 13, 12, 13, 11, 12, 12])

    wb.save(output_path)
    return output_path
