from typing import List
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule
from ..operacion.engine import DESSimulationResult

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


def _hdr(ws, row_idx, headers):
    ws.row_dimensions[row_idx].height = 24
    for j, h in enumerate(headers, 1):
        c = ws.cell(row_idx, j, h)
        c.font = FONT_HDR; c.fill = FILL_HDR; c.alignment = AL_C; c.border = B_HDR


def _widths(ws, widths):
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w


def export_des_v5_excel(output_path: str, scenarios: List[DESSimulationResult]) -> str:
    wb = Workbook()

    # --- TAB 1: Comparativo de Escenarios DES ---
    ws1 = wb.active
    ws1.title = "01_Comparativo_Escenarios_DES"
    _banner(
        ws1, 6,
        "BIOPRO_SIM v5.0 — SIMULACIÓN DE EVENTOS DISCRETOS (ESTILO INOSIM) — MES PICO MAYO (640 t)",
        "Horizonte: 30 días (720 h) con calendario Lun–Sáb, cierres dominicales, lunes festivo, fallas y apagones ZNI."
    )
    _hdr(ws1, 4, ["KPI Operativo (30 días Mayo)", "Unidad"] + [s.scenario_name for s in scenarios] + ["Lectura de Ingeniería"])

    kpi_rows = [
        ("Fruta recibida (EVA 2022 Mayo)", "t", [s.fruit_arrived_t for s in scenarios], "Demanda de entrada pico bimodal"),
        ("Fruta procesada efectiva", "t", [s.fruit_processed_t for s in scenarios], "Throughput real bajo turnos + festivo"),
        ("Fruta perdida / vencida (>72 h)", "t", [s.fruit_spoiled_t for s in scenarios], "Pérdida por perecibilidad tropical"),
        ("Lotes iniciados en P-101", "lotes", [s.batches_started for s in scenarios], "Lotes de ~23,2 t procesados"),
        ("Vino producido (S-207)", "m3/mes", [s.wine_produced_m3 for s in scenarios], "Entregado tras P-206 + P-209"),
        ("Vinagre 5% producido (S-405)", "m3/mes", [s.vinegar_produced_m3 for s in scenarios], "Afectado por zero-runs ZNI en P-404"),
        ("Polvo de Bromelina (S-308)", "kg/mes", [s.bromelain_powder_kg for s in scenarios], "Limitado por ciclo 24 h de P-306"),
        ("Harina de fibra (S-503)", "t/mes", [s.flour_produced_t for s in scenarios], "Secado continuo 24/7"),
        ("Pico eléctrico ZNI (30 días)", "kWe", [s.peak_power_kw for s in scenarios], "Reducción directa por reglas VBA"),
        ("Horas por encima del techo ZNI", "h/mes", [s.hours_above_cap for s in scenarios], "Exposiciones sobre techo de generador"),
        ("Potencia eléctrica promedio", "kWe", [s.avg_power_kw for s in scenarios], "Carga media en 720 h"),
        ("Pico Chilled Water", "kW_th", [s.peak_cooling_kw for s in scenarios], "Dimensionamiento chiller ZNI"),
        ("Tiempo bloqueado P-305 (por P-306)", "h/mes", [s.p305_blocked_h for s in scenarios], "Eliminado con Buffer Frío de 3 lotes"),
        ("Espera acumulada estación CIP", "h/mes", [s.cip_total_wait_h for s in scenarios], "Efecto 1 skid vs. 2 skids CIP"),
        ("Fallas mecánicas aleatorias", "eventos", [s.mechanical_faults for s in scenarios], "MTBF/MTTR estocástico"),
        ("Apagones ZNI / Zero-Runs P-404", "eventos", [f"{s.zni_outages_total} / {s.zni_zero_runs}" for s in scenarios], "Falla transferencia >30 s = 36 h paro"),
    ]
    for idx, (lbl, u, vals, note) in enumerate(kpi_rows, start=5):
        ws1.row_dimensions[idx].height = 20
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        row_v = [lbl, u] + vals + [note]
        for j, v in enumerate(row_v, 1):
            c = ws1.cell(idx, j, v); c.border = B_DATA; c.fill = fl
            c.font = FONT_BOLD if j == 1 else FONT_REG
            if j in (1, 6): c.alignment = AL_L
            elif j == 2 or isinstance(v, str): c.alignment = AL_C
            else: c.alignment = AL_R; c.number_format = "#,##0.1" if isinstance(v, float) else "#,##0"
    _widths(ws1, [34, 11, 22, 24, 24, 38])

    # --- TAB 2: Desglose de Estados Estilo INOSIM (Escenario Base vs Blindado) ---
    ws2 = wb.create_sheet("02_Estados_Equipos_INOSIM")
    _banner(
        ws2, 9,
        "DESGLOSE DE ESTADOS DE EQUIPOS ESTILO INOSIM (30 DÍAS = 720 h CALENDARIO)",
        "Porcentaje de tiempo en cada estado operativo para el Escenario Base (arriba) y el Escenario Blindado (abajo)."
    )
    r_cur = 4
    for sc in (scenarios[0], scenarios[-1]):
        ws2.merge_cells(f"A{r_cur}:I{r_cur}")
        cs = ws2.cell(r_cur, 1, f"ESCENARIO: {sc.scenario_name}")
        cs.font = FONT_BOLD; cs.fill = FILL_AMBER if sc is scenarios[0] else FILL_GREEN; cs.alignment = AL_L
        ws2.row_dimensions[r_cur].height = 20
        _hdr(ws2, r_cur + 1, ["ID", "Equipo", "Sección", "Procesando %", "CIP %", "Esperando %", "Bloqueado %", "Falla/ZeroRun %", "Ocioso %"])
        for k, row in enumerate(sc.state_breakdown):
            rr = r_cur + 2 + k
            ws2.row_dimensions[rr].height = 19
            fl = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
            vals = [
                row["equip_id"], row["name"], row["section"],
                row["PROCESSING_pct"]/100.0, row["CIP_pct"]/100.0, row["WAITING_pct"]/100.0,
                row["BLOCKED_pct"]/100.0, row["DOWNTIME_pct"]/100.0, row["IDLE_pct"]/100.0
            ]
            for j, v in enumerate(vals, 1):
                c = ws2.cell(rr, j, v); c.border = B_DATA; c.fill = fl
                c.font = FONT_BOLD if j == 1 else FONT_REG
                if j in (1, 3): c.alignment = AL_C
                elif j == 2: c.alignment = AL_L
                else: c.alignment = AL_R; c.number_format = "0.0%"
        r_cur += 2 + len(sc.state_breakdown) + 2
    _widths(ws2, [9, 26, 20, 14, 10, 13, 13, 15, 11])

    # --- TAB 3: Log de Eventos Críticos (Base) ---
    ws3 = wb.create_sheet("03_Log_Eventos_y_Fallas")
    _banner(ws3, 6, "BITÁCORA DE EVENTOS CRÍTICOS DES (ESCENARIO BASE — MAYO 640 t)", "Registra bloqueos, fallas mecánicas, mermas >72 h y apagones ZNI.")
    _hdr(ws3, 4, ["Tiempo (h)", "Día", "Categoría", "Equipo / Buffer", "Lote #", "Descripción del Evento"])
    for idx, ev in enumerate(scenarios[0].event_log, start=5):
        ws3.row_dimensions[idx].height = 19
        fl = FILL_RED if ev["category"] in ("ZNI_ZERO_RUN", "SPOILAGE", "OVERFLOW") else (FILL_AMBER if ev["category"] in ("BLOCKING", "FAULT") else FILL_GREEN)
        vals = [ev["time_h"], ev["day"], ev["category"], ev["unit"], ev["batch_id"], ev["message"]]
        for j, v in enumerate(vals, 1):
            c = ws3.cell(idx, j, v); c.border = B_DATA
            c.fill = fl if j == 3 else (FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE)
            c.font = FONT_BOLD if j == 3 else FONT_REG
            c.alignment = AL_L if j == 6 else AL_C
    _widths(ws3, [12, 8, 18, 16, 10, 62])

    # --- TAB 4: Serie Horaria ZNI (muestra cada 1 h) ---
    ws4 = wb.create_sheet("04_Perfiles_ZNI_Horarios")
    _banner(ws4, 6, "PERFILES HORARIOS DE POTENCIA ZNI (BASE VS. PEAK-SHAVING VBA — 720 HORAS)", "Muestreo horario para dimensionamiento de generador diésel o microrred fotovoltaica.")
    _hdr(ws4, 4, ["Hora", "Día", "Potencia Base (kWe)", "Potencia Blindada (kWe)", "Chiller Base (kW_th)", "Chiller Blindada (kW_th)"])
    t_b = scenarios[0].power_ts["time_h"]
    p_b = scenarios[0].power_ts["power_total_kw"]
    q_b = scenarios[0].power_ts["cooling_kw_th"]
    p_o = scenarios[-1].power_ts["power_total_kw"]
    q_o = scenarios[-1].power_ts["cooling_kw_th"]
    step_idx = np.arange(0, len(t_b), 4)  # every 1.0 h (dt=0.25)
    for k, i in enumerate(step_idx[:240], start=5):  # First 10 days (240 h) clean sample
        ws4.row_dimensions[k].height = 18
        fl = FILL_ZEBRA if k % 2 == 0 else FILL_WHITE
        vals = [float(t_b[i]), int(t_b[i]//24)+1, float(p_b[i]), float(p_o[i]), float(q_b[i]), float(q_o[i])]
        for j, v in enumerate(vals, 1):
            c = ws4.cell(k, j, v); c.border = B_DATA; c.fill = fl; c.font = FONT_REG
            c.alignment = AL_C if j <= 2 else AL_R
            if j > 2: c.number_format = "0.0"
    _widths(ws4, [10, 8, 22, 24, 22, 24])

    wb.save(output_path)
    return output_path


def export_mc_des_v51_excel(output_path: str, mc_results) -> str:
    """Exports a 3-tab INOSIM-grade Monte Carlo DES statistical workbook (95% CIs, CRN paired tests, raw replications)."""
    from ..operacion.mc_des import KPI_META
    wb = Workbook()

    # --- TAB 1: Resumen Estadístico (Media, DE, IC 95 %, P50, P95) y Confiabilidad ---
    ws1 = wb.active
    ws1.title = "01_Resumen_IC95_Escenarios"
    n_rep = mc_results[0].n_replications
    _banner(
        ws1, 10,
        f"BIOPRO_SIM v5.1 — MONTE CARLO SOBRE MOTOR DES (N={n_rep} RÉPLICAS CRN, IC 95 %) | MAYO PICO (640 t)",
        "Intervalos de confianza Student-t al 95 %, percentiles P5/P50/P95 y probabilidades de cumplimiento mensual."
    )

    r_cur = 4
    for sc in mc_results:
        ws1.merge_cells(f"A{r_cur}:J{r_cur}")
        cs = ws1.cell(r_cur, 1, f"ESCENARIO: {sc.scenario_name}  |  P(0 Merma)={sc.prob_zero_spoilage*100:.0f}%  |  P(0 Zero-Runs)={sc.prob_zero_runs_zero*100:.0f}%  |  P(0 Bloqueo P-305)={sc.prob_zero_blocking*100:.0f}%  |  P(Pico<=110kWe)={sc.prob_peak_le_110*100:.0f}%")
        cs.font = FONT_BOLD; cs.fill = FILL_GREEN if sc is mc_results[-1] else FILL_AMBER; cs.alignment = AL_L
        ws1.row_dimensions[r_cur].height = 21
        _hdr(ws1, r_cur + 1, ["KPI Operativo", "Unidad", "Media", "Desv. Est.", "IC 95% Inf", "IC 95% Sup", "Mediana P50", "P5", "P95", "Máximo"])
        for idx, (k, _, _) in enumerate(KPI_META):
            st = sc.kpi_stats[k]
            rr = r_cur + 2 + idx
            ws1.row_dimensions[rr].height = 18
            fl = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
            vals = [st.label, st.unit, st.mean, st.std, st.ci95_low, st.ci95_high, st.median, st.p5, st.p95, st.max_val]
            for j, v in enumerate(vals, 1):
                c = ws1.cell(rr, j, v); c.border = B_DATA; c.fill = fl
                c.font = FONT_BOLD if j in (1, 3) else FONT_REG
                if j == 1: c.alignment = AL_L
                elif j == 2: c.alignment = AL_C
                else: c.alignment = AL_R; c.number_format = "#,##0.2"
        r_cur += 2 + len(KPI_META) + 2
    _widths(ws1, [30, 10, 12, 11, 12, 12, 12, 11, 11, 11])

    # --- TAB 2: Pruebas de Diferencias Pareadas CRN vs Escenario 1 Base ---
    ws2 = wb.create_sheet("02_Diferencias_Pareadas_CRN")
    _banner(
        ws2, 9,
        "PRUEBAS DE DIFERENCIAS PAREADAS CON NÚMEROS ALEATORIOS COMUNES (CRN vs. ESC. 1 BASE)",
        "Compara cada escenario contra el Base usando las mismas semillas (seed=2026..2055) para minimizar varianza."
    )
    r_cur = 4
    key_focus = [
        "fruit_processed_t", "fruit_spoiled_t", "vinegar_produced_m3",
        "peak_power_kw", "hours_above_cap", "peak_cooling_kw",
        "p305_blocked_h", "cip_total_wait_h", "zni_zero_runs"
    ]
    for sc in mc_results[1:]:
        ws2.merge_cells(f"A{r_cur}:I{r_cur}")
        cs = ws2.cell(r_cur, 1, f"CONTRASTE CRN: {sc.scenario_name}  vs.  {mc_results[0].scenario_name}")
        cs.font = FONT_BOLD; cs.fill = FILL_GREEN if sc is mc_results[-1] else FILL_AMBER; cs.alignment = AL_L
        ws2.row_dimensions[r_cur].height = 21
        _hdr(ws2, r_cur + 1, ["KPI Operativo", "Unidad", "Media Base", "Media Escenario", "Dif. Media (Δ)", "IC 95% Δ Inf", "IC 95% Δ Sup", "Cambio (%)", "¿Signif. 95%?"])
        for idx, k in enumerate(key_focus):
            pd_st = sc.paired_vs_base[k]
            rr = r_cur + 2 + idx
            ws2.row_dimensions[rr].height = 19
            fl = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
            vals = [
                pd_st.label, pd_st.unit, pd_st.base_mean, pd_st.sc_mean,
                pd_st.mean_diff, pd_st.ci95_low, pd_st.ci95_high, pd_st.pct_change / 100.0,
                "SÍ (p<0.05)" if pd_st.significant_95 else "No signif."
            ]
            for j, v in enumerate(vals, 1):
                c = ws2.cell(rr, j, v); c.border = B_DATA
                c.fill = (FILL_GREEN if pd_st.significant_95 else FILL_WHITE) if j == 9 else fl
                c.font = FONT_BOLD if j in (1, 5, 9) else FONT_REG
                if j == 1: c.alignment = AL_L
                elif j in (2, 9): c.alignment = AL_C
                elif j == 8: c.alignment = AL_R; c.number_format = "+0.0%;-0.0%;0.0%"
                else: c.alignment = AL_R; c.number_format = "+#,##0.2;-#,##0.2;0.00" if j in (5, 6, 7) else "#,##0.2"
        r_cur += 2 + len(key_focus) + 2
    _widths(ws2, [30, 10, 13, 15, 14, 14, 14, 13, 15])

    # --- TAB 3: Tabla Completa de Réplicas Individuales (Auditoría) ---
    ws3 = wb.create_sheet("03_Replicas_Individuales")
    _banner(
        ws3, 13,
        f"REGISTRO COMPLETO DE RÉPLICAS INDIVIDUALES ({len(mc_results)} ESCENARIOS × {n_rep} RÉPLICAS = {len(mc_results)*n_rep} CORRIDAS)",
        "Trazabilidad semilla por semilla de fruta procesada, merma, producción, pico ZNI, bloqueos y zero-runs."
    )
    cols_raw = [
        ("scenario", "Escenario"), ("replication", "Réplica #"), ("seed", "Semilla"),
        ("fruit_processed_t", "Fruta Proc (t)"), ("fruit_spoiled_t", "Merma >72h (t)"),
        ("wine_produced_m3", "Vino (m3)"), ("vinegar_produced_m3", "Vinagre (m3)"),
        ("peak_power_kw", "Pico ZNI (kWe)"), ("hours_above_cap", "h > 95 kWe"),
        ("peak_cooling_kw", "Pico Chiller (kW)"), ("p305_blocked_h", "Bloq P-305 (h)"),
        ("cip_total_wait_h", "Cola CIP (h)"), ("zni_zero_runs", "Zero-Runs P-404"),
    ]
    _hdr(ws3, 4, [c[1] for c in cols_raw])
    rr = 5
    for sc in mc_results:
        for rec in sc.raw_records:
            ws3.row_dimensions[rr].height = 18
            fl = FILL_ZEBRA if rr % 2 == 0 else FILL_WHITE
            for j, (ck, _) in enumerate(cols_raw, 1):
                v = rec[ck]
                c = ws3.cell(rr, j, v); c.border = B_DATA; c.fill = fl; c.font = FONT_REG
                if j == 1: c.alignment = AL_L
                elif j in (2, 3, 13): c.alignment = AL_C; c.number_format = "0"
                else: c.alignment = AL_R; c.number_format = "#,##0.2"
            rr += 1
    _widths(ws3, [34, 10, 10, 14, 14, 11, 13, 14, 12, 16, 14, 13, 15])

    wb.save(output_path)
    return output_path
