from typing import Dict, List
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

FILL_HDR = PatternFill("solid", fgColor="1B4D3E")
FILL_SUB = PatternFill("solid", fgColor="2C6E58")
FILL_ZEBRA = PatternFill("solid", fgColor="F4F8F6")
FILL_WHITE = PatternFill("solid", fgColor="FFFFFF")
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


def _hdr(ws, r, headers):
    ws.row_dimensions[r].height = 24
    for j, h in enumerate(headers, 1):
        c = ws.cell(r, j, h)
        c.font = FONT_HDR; c.fill = FILL_HDR; c.alignment = AL_C; c.border = B_HDR


def _widths(ws, widths):
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w


def export_validation_v61_excel(
    output_path: str,
    sizing_rows: List[Dict],
    des_rows: List[Dict],
    tea_bridge: List[Dict],
    feedback_rows: List[Dict],
) -> str:
    wb = Workbook()

    # Tab 1: Stage-2 Debottlenecking & 7-EDO Thermal Stability
    ws1 = wb.active
    ws1.title = "01_Auditoria_S4_y_Termica"
    _banner(
        ws1, 7,
        "BIOPRO_SIM v6.1 — AUDITORÍA DE DIMENSIONAMIENTO S4 Y ESTABILIDAD TÉRMICA 7-EDO (dT/dt)",
        "El bypass de UF-1/UF-2 incrementa en +25,6 % el volumen y +23,4 % los azúcares a S4 (4.602 L/lote)."
    )
    _hdr(ws1, 4, ["Equipo / Parámetro", "Unidad", "S4 Sin Redimensionar", "Estado Anterior", "S4 Redimensionada (v6.1)", "Estado Certificado", "Delta PEC (MM COP)"])
    for i, r in enumerate(sizing_rows, start=5):
        ws1.row_dimensions[i].height = 21
        vals = [r["item"], r["unit"], r["legacy_val"], r["legacy_status"], r["resized_val"], r["resized_status"], r["delta_pec_mm"]]
        for j, v in enumerate(vals, 1):
            c = ws1.cell(i, j, v); c.border = B_DATA
            c.fill = FILL_RED if (j == 4 and "FALLA" in str(v)) else (FILL_GREEN if j == 6 else (FILL_ZEBRA if i % 2 == 0 else FILL_WHITE))
            c.font = FONT_BOLD if j in (1, 4, 6) else FONT_REG
            if j == 1: c.alignment = AL_L
            elif j in (2, 4, 6): c.alignment = AL_C
            else: c.alignment = AL_R; c.number_format = "#,##0.2"
    _widths(ws1, [36, 12, 20, 22, 22, 22, 18])

    # Tab 2: DES-INOSIM N=30 CRN Validation Results
    ws2 = wb.create_sheet("02_Validacion_DES_N30_CRN")
    _banner(
        ws2, 11,
        "VALIDACIÓN ESTOCÁSTICA DES-INOSIM (MAYO PICO = 640 t | WARM-UP 7 DÍAS | N = 30 RÉPLICAS CRN)",
        "Comparativa de la Base Fija v5.3 contra la topología ganadora MILP (sin redimensionar, redimensionada + Lean, BiB y estrés fluvial)."
    )
    _hdr(ws2, 4, [
        "Escenario DES", "Procesada (t)", "Merma (t)", "IC95 Merma", "Bloqueo S3/S4 (h)",
        "Espera CIP (h)", "Pico ZNI (kWe)", "h > 95 kWe", "Pico Frío (kW_th)", "Zero-Runs", "Vinagre Mayo (m³)"
    ])
    for i, r in enumerate(des_rows, start=5):
        ws2.row_dimensions[i].height = 21
        vals = [
            r["name"], r["proc_t"], r["spoilage_t"], r["spoilage_t_ci"], r["blocked_h"],
            r["cip_wait_h"], r["peak_kw"], r["hours_above_95"], r["peak_cool_kw"], r["zero_runs"], r["vinegar_m3"]
        ]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(i, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if (i in (7, 8) and j in (1, 7, 11)) else (FILL_ZEBRA if i % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 7, 11) else FONT_REG
            c.alignment = AL_L if j == 1 else AL_R
            if j > 1:
                c.number_format = "0.00" if j == 10 else "#,##0.1"
    _widths(ws2, [38, 13, 12, 12, 16, 14, 14, 12, 16, 11, 16])

    # Tab 3: Closed-Loop TEA Bridge (Stage 1 MILP vs Stage 2 Certified EDO+DES)
    ws3 = wb.create_sheet("03_Cierre_TEA_Etapa1_Etapa2")
    _banner(
        ws3, 9,
        "CONCILIACIÓN TEA EN LAZO CERRADO: BASE v5.3 VS. ETAPA 1 MILP VS. ETAPA 2 CERTIFICADA (EDO + DES)",
        "Incorpora el redimensionamiento real de S4 (+303,3 MM PEC / +952 MM FCI), el rendimiento exacto de vinagre (+23,4 %) y las mermas DES."
    )
    _hdr(ws3, 4, [
        "Etapa / Configuración", "FCI L1816 (MM)", "VPN L1816 (MM)", "MIRR L1816 (%)",
        "FCI D1474 (MM)", "VPN D1474 (MM)", "MIRR D1474 (%)", "GWP L1816 (t/año)", "Vinagre (m³/año)"
    ])
    for i, r in enumerate(tea_bridge, start=5):
        ws3.row_dimensions[i].height = 21
        vals = [
            r["label"], r["fci_l1816"], r["npv_l1816"], r["mirr_l1816"] / 100.0,
            r["fci_d1474"], r["npv_d1474"], r["mirr_d1474"] / 100.0, r["gwp_l1816"], r["vinegar_m3_yr"]
        ]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(i, j, v); c.border = B_DATA
            c.fill = FILL_GREEN if i == 7 else (FILL_ZEBRA if i % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j in (1, 3, 6) else FONT_REG
            c.alignment = AL_L if j == 1 else AL_R
            if j in (4, 7): c.number_format = "0.0%"
            elif j > 1: c.number_format = "#,##0.1"
    _widths(ws3, [38, 15, 16, 13, 15, 16, 13, 16, 15])

    # Tab 4: PSE Stage-2 -> Stage-1 Feedback Register
    ws4 = wb.create_sheet("04_Retroalimentacion_PSE")
    _banner(
        ws4, 5,
        "REGISTRO DE RETROALIMENTACIÓN MULTIESCALA (ETAPA 2 EDO/DES → ETAPA 1 MILP)",
        "Hallazgos físicos invisibles en el MILP estacionario que ajustan el diseño definitivo."
    )
    _hdr(ws4, 4, ["#", "Fenómeno Detectado en Etapa 2", "Impacto Sin Corregir", "Acción de Ingeniería (v6.1)", "Efecto Neto Verificado"])
    for i, r in enumerate(feedback_rows, start=5):
        ws4.row_dimensions[i].height = 34
        for j, k in enumerate(["id", "phenomenon", "unmitigated", "action", "effect"], 1):
            c = ws4.cell(i, j, r[k]); c.border = B_DATA; c.fill = FILL_ZEBRA if i % 2 == 0 else FILL_WHITE
            c.font = FONT_BOLD if j in (1, 2) else FONT_REG
            c.alignment = AL_C if j == 1 else AL_L
    _widths(ws4, [6, 30, 32, 34, 34])

    wb.save(output_path)
    return output_path
