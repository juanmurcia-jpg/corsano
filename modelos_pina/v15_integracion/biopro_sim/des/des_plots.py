from typing import List
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from .engine import DESSimulationResult

STATE_COLORS = {
    "PROCESSING":       "#1B4D3E",
    "CIP":              "#2E86AB",
    "WAITING_RESOURCE": "#D4A359",
    "BLOCKED":          "#E67E22",
    "DOWNTIME":         "#C0392B",
    "IDLE":             "#E5ECE9",
}


def plot_des_gantt_and_states(
    des_res: DESSimulationResult,
    output_path: str = "INOSIM_DES_Gantt_y_Estados_Mayo_v5.png",
    gantt_start_h: float = 288.0,   # Day 13 (Sat) -> Day 20 (Sat): captures Sunday + Monday Holiday (Day 15)!
    gantt_end_h: float = 456.0,     # 7 full days (168 h)
) -> str:
    """2-panel INOSIM-style figure: 7-day Real Stochastic Gantt (incl. Sunday & Monday Holiday) + 100% Equipment State Breakdown."""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15.5, 11.2), dpi=180, gridspec_kw={"height_ratios": [1.35, 1.0]})
    fig.patch.set_facecolor("white")
    fig.suptitle(
        f"Simulación de Eventos Discretos (biopro_sim v5.0 — Estilo INOSIM) | {des_res.scenario_name} (Mayo Pico: 640 t)",
        fontsize=12.4, fontweight="bold", color="#1B4D3E", y=0.985
    )

    # Panel A: 7-Day Real Stochastic Gantt (Week 3: includes Sunday + Monday Holiday)
    ax1.set_facecolor("#FAFDFC")
    slot_order = [
        "P-101", "P-202", "P-204", "P-206", "STG01>>P-206", "P-209",
        "P-302", "P-304", "P-305", "P-306",
        "P-402", "STG01>>P-402", "P-404", "P-405", "P-504"
    ]
    y_map = {s: idx for idx, s in enumerate(reversed(slot_order))}

    # Shade Sunday (day 13 -> 312..336 h) & Monday Holiday (day 14 -> 336..360 h)
    ax1.axvspan(312.0, 336.0, color="#CFD8DC", alpha=0.35, label="Domingo (Turnos cerrados)")
    if des_res.config.include_monday_holiday:
        ax1.axvspan(336.0, 360.0, color="#FFCCBC", alpha=0.35, label="Lunes Festivo (Turnos cerrados)")

    for iv in des_res.state_log:
        if iv.unit_slot not in y_map:
            continue
        if iv.end_h <= gantt_start_h or iv.start_h >= gantt_end_h:
            continue
        s_clip = max(iv.start_h, gantt_start_h)
        e_clip = min(iv.end_h, gantt_end_h)
        dur = e_clip - s_clip
        if dur <= 0.02:
            continue
        y = y_map[iv.unit_slot]
        col = STATE_COLORS.get(iv.state, "#546E7A")
        ax1.barh(y, dur, left=s_clip, height=0.68, color=col, alpha=0.90, edgecolor="white", lw=0.4)
        if dur >= 4.0 and iv.state == "PROCESSING" and iv.batch_id > 0:
            ax1.text(s_clip + dur / 2.0, y, f"B{iv.batch_id}", ha="center", va="center", color="white", fontsize=6.8, fontweight="bold")
        elif dur >= 6.0 and iv.state == "DOWNTIME":
            ax1.text(s_clip + dur / 2.0, y, "FALLA / ZERO-RUN", ha="center", va="center", color="white", fontsize=6.8, fontweight="bold")

    ax1.set_yticks(list(y_map.values()))
    ax1.set_yticklabels(list(y_map.keys()), fontsize=8.3, fontweight="bold")
    ax1.set_xlim(gantt_start_h, gantt_end_h)
    day_ticks = np.arange(gantt_start_h, gantt_end_h + 1, 24.0)
    day_labels = [f"Día {int(t//24)+1}\n({int(t)}h)" for t in day_ticks]
    ax1.set_xticks(day_ticks)
    ax1.set_xticklabels(day_labels, fontsize=8.5, fontweight="bold")
    ax1.grid(axis="x", ls="--", alpha=0.5, color="#90A4AE")
    ax1.set_title("A. Diagrama de Gantt Real Estocástico — Semana 3 (Incluye Domingo + Lunes Festivo + Colas/Bloqueos)", fontsize=10.2, fontweight="bold", color="#1B4D3E", pad=28)

    patches = [
        mpatches.Patch(color=STATE_COLORS["PROCESSING"], label="Procesando"),
        mpatches.Patch(color=STATE_COLORS["CIP"], label="Limpieza CIP"),
        mpatches.Patch(color=STATE_COLORS["WAITING_RESOURCE"], label="Esperando Recurso / ZNI"),
        mpatches.Patch(color=STATE_COLORS["BLOCKED"], label="Bloqueado (Buffer lleno)"),
        mpatches.Patch(color=STATE_COLORS["DOWNTIME"], label="Falla / Zero-Run ZNI"),
        mpatches.Patch(color="#CFD8DC", alpha=0.6, label="Domingo cerrado"),
        mpatches.Patch(color="#FFCCBC", alpha=0.6, label="Lunes Festivo cerrado"),
    ]
    ax1.legend(handles=patches, loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=7, fontsize=7.4, frameon=True, facecolor="white")

    # Panel B: INOSIM 100% Equipment State Breakdown over full 30 days (720 h)
    ax2.set_facecolor("#FAFDFC")
    sb = list(reversed(des_res.state_breakdown))
    yb = np.arange(len(sb))
    lbls = [f"{r['equip_id']} {r['name']}" for r in sb]
    s_proc = np.array([r["PROCESSING_pct"] for r in sb])
    s_cip = np.array([r["CIP_pct"] for r in sb])
    s_wait = np.array([r["WAITING_pct"] for r in sb])
    s_blk = np.array([r["BLOCKED_pct"] for r in sb])
    s_dn = np.array([r["DOWNTIME_pct"] for r in sb])
    s_idle = np.array([r["IDLE_pct"] for r in sb])

    ax2.barh(yb, s_proc, color=STATE_COLORS["PROCESSING"], height=0.66, label="Procesando")
    ax2.barh(yb, s_cip, left=s_proc, color=STATE_COLORS["CIP"], height=0.66, label="CIP")
    b2 = s_proc + s_cip
    ax2.barh(yb, s_wait, left=b2, color=STATE_COLORS["WAITING_RESOURCE"], height=0.66, label="Esperando Recurso / ZNI")
    b3 = b2 + s_wait
    ax2.barh(yb, s_blk, left=b3, color=STATE_COLORS["BLOCKED"], height=0.66, label="Bloqueado (Buffer)")
    b4 = b3 + s_blk
    ax2.barh(yb, s_dn, left=b4, color=STATE_COLORS["DOWNTIME"], height=0.66, label="Falla / Zero-Run")
    b5 = b4 + s_dn
    ax2.barh(yb, s_idle, left=b5, color=STATE_COLORS["IDLE"], height=0.66, edgecolor="#CBD5D1", lw=0.4, label="Ocioso / Cierre turno")

    for i in range(len(sb)):
        active_pct = s_proc[i] + s_cip[i] + s_wait[i] + s_blk[i] + s_dn[i]
        extra = ""
        if s_blk[i] >= 1.5:
            extra += f" | Bloq {s_blk[i]:.1f}%"
        if s_dn[i] >= 1.0:
            extra += f" | Falla {s_dn[i]:.1f}%"
        ax2.text(101.2, i, f"Uso {s_proc[i]+s_cip[i]:.1f}%{extra}",
                 va="center", fontsize=7.6, fontweight="bold", color="#1F2925")

    ax2.set_yticks(yb); ax2.set_yticklabels(lbls, fontsize=8.0)
    ax2.set_xlim(0, 118)
    ax2.set_xlabel("Distribución de Tiempo en 30 Días Calendario (720 h) [%]", fontsize=9.5, fontweight="bold", color="#1B4D3E")
    ax2.grid(axis="x", ls="--", alpha=0.4)
    ax2.set_title("B. Desglose de Estados de Equipos Estilo INOSIM (30 Días — Mes Pico Mayo)", fontsize=10.2, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.945])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path


def plot_des_zni_peakshaving_and_buffers(
    scenarios: List[DESSimulationResult],
    output_path: str = "INOSIM_DES_ZNI_PeakShaving_y_Buffers_v5.png",
) -> str:
    """3-panel DES comparison: ZNI Power Peak-Shaving overlay, Finite Buffer Levels, and Scenario KPI comparison."""
    fig = plt.figure(figsize=(15.5, 10.8), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Efecto de Reglas de Despacho Estilo VBA (Peak-Shaving ZNI, Buffers y Redundancia) — Mes Pico Mayo (640 t)",
        fontsize=12.3, fontweight="bold", color="#1B4D3E", y=0.98
    )
    gs = fig.add_gridspec(3, 1, height_ratios=[1.15, 1.15, 1.05], hspace=0.38)

    base_sc = scenarios[0]
    opt_sc = scenarios[-1]

    # Panel A: 7-Day Zoom of ZNI Electrical Power (Baseline vs VBA Load-Shedding)
    ax1 = fig.add_subplot(gs[0])
    ax1.set_facecolor("#FAFDFC")
    t0 = base_sc.power_ts["time_h"]; m0 = (t0 >= 120.0) & (t0 <= 288.0)
    t1 = opt_sc.power_ts["time_h"];  m1 = (t1 >= 120.0) & (t1 <= 288.0)
    ax1.plot(t0[m0], base_sc.power_ts["power_total_kw"][m0], color="#C0392B", lw=1.7, alpha=0.82,
             label=f"{base_sc.scenario_name}: Pico 30d = {base_sc.peak_power_kw:.1f} kWe ({base_sc.hours_above_cap:.1f} h > {base_sc.config.zni_power_cap_kw:.0f} kWe)")
    ax1.fill_between(t1[m1], 0, opt_sc.power_ts["power_total_kw"][m1], color="#1B4D3E", alpha=0.22)
    ax1.plot(t1[m1], opt_sc.power_ts["power_total_kw"][m1], color="#1B4D3E", lw=2.0,
             label=f"{opt_sc.scenario_name}: Pico 30d = {opt_sc.peak_power_kw:.1f} kWe ({opt_sc.hours_above_cap:.1f} h > {opt_sc.config.zni_power_cap_kw:.0f} kWe)")
    ax1.axhline(opt_sc.config.zni_power_cap_kw, color="#2E86AB", ls="--", lw=1.4, label=f"Techo objetivo ZNI ({opt_sc.config.zni_power_cap_kw:.0f} kWe)")
    ax1.set_ylabel("Potencia Total ZNI [kWe]", fontsize=9.5, fontweight="bold", color="#1B4D3E")
    ax1.set_xlabel("Tiempo de simulación [h] (Zoom Semana 2: Días 6–12)", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax1.set_ylim(0, max(base_sc.peak_power_kw, opt_sc.peak_power_kw) * 1.24)
    ax1.grid(True, ls="--", alpha=0.4)
    ax1.legend(loc="upper right", fontsize=8.0, frameon=True, facecolor="white")
    ax1.set_title("A. Recorte de Pico Eléctrico ZNI (Peak-Shaving VBA: Desfase S3 + Deslastre P-504)", fontsize=10.2, fontweight="bold", color="#1B4D3E")

    # Panel B: Normalized Buffer Levels (% of capacity) over 30 days in Base Scenario vs Blindada
    ax2 = fig.add_subplot(gs[1])
    ax2.set_facecolor("#FAFDFC")
    colors_b = {"Tolva Fruta [t]": "#1B4D3E", "P-205 Mosto [L]": "#2E86AB", "Buffer Frío UF-2 [L]": "#C0392B"}
    for bname, col in colors_b.items():
        tb, lb, cap = base_sc.buffer_histories[bname]
        ax2.step(tb / 24.0, (lb / cap) * 100.0, where="post", color=col, lw=1.7, alpha=0.88,
                 label=f"{bname} — Base (Cap={cap:,.0f})")
    # Overlay expanded UF-2 Cold Buffer in Scenario 3
    tb3, lb3, cap3 = opt_sc.buffer_histories["Buffer Frío UF-2 [L]"]
    ax2.step(tb3 / 24.0, (lb3 / cap3) * 100.0, where="post", color="#D4A359", lw=2.0, ls="--",
             label=f"Buffer Frío UF-2 — Blindada (Cap={cap3:,.0f} L, cero bloqueo P-305)")
    ax2.axhline(100.0, color="#C0392B", ls=":", lw=1.1)
    ax2.set_xlim(0, 30)
    ax2.set_ylim(0, 118)
    ax2.set_xlabel("Tiempo del mes pico de Mayo [días]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax2.set_ylabel("Nivel de Inventario [% Cap.]", fontsize=9.5, fontweight="bold", color="#1B4D3E")
    ax2.grid(True, ls="--", alpha=0.4)
    ax2.legend(loc="upper right", ncol=2, fontsize=7.8, frameon=True, facecolor="white")
    ax2.set_title("B. Dinámica de Tanques Pulmón e Inventario Perecedero (30 Días — Tolva Fruta, P-205 y Buffer UF-2)", fontsize=10.2, fontweight="bold", color="#1B4D3E")

    # Panel C: Comparative KPIs across the 3 DES Scenarios
    ax3 = fig.add_subplot(gs[2])
    ax3.set_facecolor("#FAFDFC")
    sc_names = [s.scenario_name for s in scenarios]
    x = np.arange(len(sc_names))
    w = 0.22
    v_peak = [s.peak_power_kw for s in scenarios]
    v_blk = [s.p305_blocked_h for s in scenarios]
    v_cip = [s.cip_total_wait_h for s in scenarios]
    v_spoil = [s.fruit_spoiled_t for s in scenarios]

    b1 = ax3.bar(x - 1.5*w, v_peak, width=w, color="#1B4D3E", label="Pico ZNI [kWe]")
    b2 = ax3.bar(x - 0.5*w, v_blk,  width=w, color="#E67E22", label="Bloqueo P-305 [h/mes]")
    b3 = ax3.bar(x + 0.5*w, v_cip,  width=w, color="#2E86AB", label="Cola CIP [h/mes]")
    b4 = ax3.bar(x + 1.5*w, v_spoil,width=w, color="#C0392B", label="Fruta vencida [t/mes]")
    for grp in (b1, b2, b3, b4):
        for bar in grp:
            hv = bar.get_height()
            ax3.text(bar.get_x() + bar.get_width()/2, hv + 1.5, f"{hv:.1f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax3.set_xticks(x); ax3.set_xticklabels(sc_names, fontsize=8.8, fontweight="bold")
    ax3.set_ylim(0, max(v_peak + v_blk + v_cip + v_spoil) * 1.25)
    ax3.set_ylabel("Magnitud KPI [kWe / h / t]", fontsize=9.5, fontweight="bold", color="#1B4D3E")
    ax3.grid(axis="y", ls="--", alpha=0.4)
    ax3.legend(loc="upper right", ncol=4, fontsize=8.0, frameon=True, facecolor="white")
    ax3.set_title("C. Comparativo Operativo de los 3 Escenarios DES (Pico Eléctrico, Bloqueos, Colas CIP y Mermas)", fontsize=10.2, fontweight="bold", color="#1B4D3E")

    fig.subplots_adjust(left=0.07, right=0.97, top=0.92, bottom=0.06, hspace=0.42)
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
