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


def export_validation_etapa2_v64_excel(
    output_path: str,
    des_rows: List[Dict],
    sizing_v64: List[Dict],
    tea_bridge: List[Dict],
    i2f_audit: Dict[str, float],
    feedback_rows: List[Dict],
) -> str:
    wb = Workbook()

    # Tab 1: DES-INOSIM v6.4 (N=30 CRN, May Peak 640 t, Warm-up 7 d)
    ws1 = wb.active
    ws1.title = "01_DES_INOSIM_v64_N30"
    _banner(
        ws1, 12,
        "PASO 3 (biopro_sim v6.4) — VALIDACIÓN ESTOCÁSTICA DES-INOSIM PARA ESPECIALIDADES (N=30 CRN, MAYO 640 t)",
        "Integra P-210 (W1 Vacío+Cond.), P-211 (Pasteuriz.), P-407 (V1 Glaseado) y P-408 (V2/3 Roble 316L) en el motor DES."
    )
    _hdr(ws1, 4, [
        "Escenario DES (N=30 CRN)", "Merma (t)", "Pico ZNI (kWe)", "P95 ZNI (kWe)", "h > 95 kWe",
        "Chiller Medio (kW_th)", "Chiller P95 (kW_th)", "Cola CIP (h)", "Zero-Runs",
        "W1 (m³/m)", "V1 (m³/m)", "Pico 316L Nom. (m³)"
    ])
    for i, r in enumerate(des_rows, start=5):
        ws1.row_dimensions[i].height = 21
        vals = [
            r["name"], r["spoilage_t"], r["peak_kw"], r["peak_kw_p95"], r["hours_above_95"],
            r["peak_cool_kw"], r["peak_cool_p95"], r["cip_wait_h"], r["zero_runs"],
            r["w1_m3"], r["v1_m3"], r["oak_peak_m3"] / 0.80
        ]
        for j, v in enumerate(vals, 1):
            c = ws1.cell(i, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if (i in (7, 8) and j in (1, 4, 7)) else (FILL_RED if (i == 6 and j in (4, 7)) else (FILL_ZEBRA if i % 2 == 0 else FILL_WHITE))
            c.font = FONT_BOLD if j in (1, 4, 7, 12) else FONT_REG
            c.alignment = AL_L if j == 1 else AL_R
            if j > 1: c.number_format = "0.00" if j == 9 else "#,##0.1"
    _widths(ws1, [38, 11, 14, 14, 11, 18, 17, 12, 11, 11, 11, 18])

    # Tab 2: Certificación de Equipos ZNI/Chiller/316L y Auditoría Térmica I2f (17 °C)
    ws2 = wb.create_sheet("02_Dimensionamiento_ZNI_y_17C")
    _banner(
        ws2, 7,
        "CERTIFICACIÓN DE SERVICIOS ZNI, CHILLER, BATERÍA AISI 316L Y AUDITORÍA TÉRMICA I2f (17 °C)",
        "Cierre de brechas de dimensionamiento descubiertas en Etapa 2 antes de certificar el TEA definitivo."
    )
    _hdr(ws2, 4, ["Activo / Servicio Crítico", "Capacidad Etapa 1 (v6.4)", "Demanda P95 Etapa 2 (DES)", "Capacidad Certificada", "Δ PEC (MM)", "Δ FCI (MM)", "Justificación Física"])
    for i, r in enumerate(sizing_v64, start=5):
        ws2.row_dimensions[i].height = 24
        vals = [r["asset"], r["e1_cap"], r["e2_p95"], r["cert_cap"], r["d_pec"], r["d_fci"], r["reason"]]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(i, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if j == 4 else (FILL_ZEBRA if i % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 4, 5, 6) else FONT_REG
            if j in (1, 7): c.alignment = AL_L
            elif j in (2, 3, 4): c.alignment = AL_C
            else: c.alignment = AL_R; c.number_format = "+#,##0.1;-#,##0.1;0.0"

    r_i2f = 5 + len(sizing_v64) + 2
    ws2.merge_cells(f"A{r_i2f}:G{r_i2f}")
    ci = ws2.cell(r_i2f, 1, "AUDITORÍA DINÁMICA NO ISOTÉRMICA (4-EDO dT/dt) — RUTA DIAGNÓSTICA I2f (W4 L. thermotolerans a 17 °C en Chocó 30 °C)")
    ci.font = FONT_BOLD; ci.fill = FILL_AMBER; ws2.row_dimensions[r_i2f].height = 20
    _hdr(ws2, r_i2f + 1, ["Duración Lote (h)", "T_max (°C)", "HG+Amb Máx (kW)", "HL Cap. 18,5°C (kW)", "Ratio HL/HG", "N_F Moresi (10 m³)", "Elec. Extra (kWh/t)"])
    ws2.row_dimensions[r_i2f + 2].height = 20
    vals_f = [i2f_audit["duration_h"], i2f_audit["T_max_c"], i2f_audit["HG_max_kw"], i2f_audit["HL_cap_185c_kw"], i2f_audit["HL_HG_ratio"], i2f_audit["nf_moresi_full_pulp"], i2f_audit["extra_elec_kwh_per_t_pulp"]]
    for j, v in enumerate(vals_f, 1):
        c = ws2.cell(r_i2f + 2, j, v); c.border = B_DATA; c.fill = FILL_WHITE; c.font = FONT_BOLD; c.alignment = AL_R; c.number_format = "0.00"
    _widths(ws2, [28, 22, 22, 22, 14, 15, 42])

    # Tab 3: Conciliación TEA Lazo Cerrado (Etapa 1 v6.4 vs Etapa 2 Certificada)
    ws3 = wb.create_sheet("03_TEA_Certificado_Etapa2_v64")
    _banner(
        ws3, 9,
        "CONCILIACIÓN TEA EN LAZO CERRADO: v6.2 CERTIFICADA VS. v6.4 ETAPA 1 VS. v6.4 CERTIFICADA ETAPA 2",
        "Incorpora +187,0 MM PEC (+587,2 MM FCI) de servicios ZNI/Chiller/316L + pérdidas DES (merma, zero-runs) y turno festivo."
    )
    _hdr(ws3, 4, ["Configuración / Nivel", "FCI L1816 (MM)", "VPN L1816 (MM)", "MIRR L1816", "FCI D1474 (MM)", "VPN D1474 (MM)", "MIRR D1474", "Pico ZNI P95", "Estado Validación"])
    for i, r in enumerate(tea_bridge, start=5):
        ws3.row_dimensions[i].height = 22
        vals = [r["label"], r["fci_l1816"], r["npv_l1816"], r["mirr_l1816"]/100.0, r["fci_d1474"], r["npv_d1474"], r["mirr_d1474"]/100.0, r["p95_kw"], r["status"]]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(i, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if i == 7 else (FILL_ZEBRA if i % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 3, 6, 9) else FONT_REG
            if j in (1, 9): c.alignment = AL_L
            elif j in (4, 7): c.alignment = AL_R; c.number_format = "0.0%"
            elif j == 8: c.alignment = AL_C
            else: c.alignment = AL_R; c.number_format = "#,##0.1"
    _widths(ws3, [36, 15, 16, 12, 15, 16, 12, 14, 28])

    # Tab 4: Retroalimentación Etapa 2 -> Etapa 1 (v6.4)
    ws4 = wb.create_sheet("04_Retroalimentacion_E2_E1")
    _banner(ws4, 5, "REGISTRO DE HALLAZGOS Y RETROALIMENTACIÓN ETAPA 2 → ETAPA 1 (v6.4)", "Evidencia técnica para defensa ante Revisor 2 y Capítulo de Ingeniería de Detalle.")
    _hdr(ws4, 4, ["#", "Hallazgo Etapa 2 (DES / dT/dt)", "Impacto Sin Mitigar", "Acción de Ingeniería Certificada", "Efecto Neto Verificado"])
    for i, r in enumerate(feedback_rows, start=5):
        ws4.row_dimensions[i].height = 34
        for j, k in enumerate(["id", "finding", "unmitigated", "action", "effect"], 1):
            c = ws4.cell(i, j, r[k]); c.border = B_DATA; c.fill = FILL_ZEBRA if i % 2 == 0 else FILL_WHITE
            c.font = FONT_BOLD if j in (1, 2) else FONT_REG
            c.alignment = AL_C if j == 1 else AL_L
    _widths(ws4, [6, 30, 32, 34, 34])

    wb.save(output_path)
    return output_path
