from typing import Dict, List
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from .scheduler import ScheduledEvent, BottleneckReport

SECTION_COLORS = {
    "S1_FrontEnd":           "#546E7A",
    "S2_Vino":               "#1B4D3E",
    "S3_Bromelina_UF":       "#D4A359",
    "S4_Vinagre_Secuencial": "#2E86AB",
    "S5_Harina_Servicios":   "#8D5B4C",
}
CIP_COLOR = "#B0BEC5"


def plot_eoc_gantt(
    events: List[ScheduledEvent],
    report: BottleneckReport,
    output_path: str = "EOC_Gantt_Biorrefineria_Pina_EscalaB.png",
    max_hours: float = 100.0,
) -> str:
    """Generates a publication-grade SuperPro-style Equipment Occupancy Chart (EOC)."""
    # Preserve logical plant order of unique equipment rows
    seen = []
    for e in events:
        if e.equip_label not in seen:
            seen.append(e.equip_label)
    y_map = {lbl: idx for idx, lbl in enumerate(reversed(seen))}

    fig, ax = plt.subplots(figsize=(14, 9.5), dpi=180)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#FAFDFC")

    for e in events:
        if e.start_h >= max_hours:
            continue
        dur = min(e.end_h, max_hours) - e.start_h
        if dur <= 0:
            continue
        y = y_map[e.equip_label]
        color = CIP_COLOR if e.op_type == "CIP" else SECTION_COLORS.get(e.section, "#37474F")
        alpha = 0.88 if e.op_type != "CIP" else 0.75
        edge = "#111111" if e.proc_id in (report.scheduling_bottleneck_id, report.size_bottleneck_id) else "white"
        lw = 1.0 if edge == "#111111" else 0.6

        ax.barh(y, dur, left=e.start_h, height=0.68, color=color, alpha=alpha, edgecolor=edge, linewidth=lw)
        if dur >= 4.2 and e.op_type != "CIP":
            lbl_txt = f"B{e.batch_num}" if e.batch_num > 0 else "24/7"
            ax.text(
                e.start_h + dur / 2.0, y, lbl_txt,
                ha="center", va="center", color="white", fontsize=7.2, fontweight="bold"
            )

    ax.set_yticks(list(y_map.values()))
    ax.set_yticklabels(list(y_map.keys()), fontsize=8.3, fontweight="medium")
    ax.set_xlim(0, max_hours)
    ax.set_xlabel("Tiempo de Simulación [horas]", fontsize=10.5, fontweight="bold", color="#1B4D3E")
    ax.set_title(
        f"Equipment Occupancy Chart (EOC) — Biorrefinería de Piña Escala B (6.146 t/año | 3 Lotes Consecutivos)\n"
        f"Recipe Cycle Time: {report.recipe_cycle_time_h:.2f} h  |  Cuello de Botella Tiempo: {report.scheduling_bottleneck_id} ({report.scheduling_bottleneck_util*100:.1f}%)  |  "
        f"Cuello de Botella Tamaño: {report.size_bottleneck_id} ({report.size_bottleneck_util*100:.1f}%)",
        fontsize=11, fontweight="bold", color="#1B4D3E", pad=12
    )
    ax.grid(axis="x", linestyle="--", alpha=0.45, color="#90A4AE")
    ax.set_axisbelow(True)

    # Vertical markers for Recipe Cycle Time
    for k in range(1, int(max_hours // report.recipe_cycle_time_h) + 1):
        ax.axvline(k * report.recipe_cycle_time_h, color="#C0392B", linestyle=":", linewidth=1.0, alpha=0.65)
        ax.text(
            k * report.recipe_cycle_time_h + 0.5, len(seen) - 0.35,
            f"Inicio Lote {k+1} ({k*report.recipe_cycle_time_h:.1f} h)",
            color="#C0392B", fontsize=7.5, fontweight="bold"
        )

    patches = [mpatches.Patch(color=c, label=s) for s, c in SECTION_COLORS.items()]
    patches.append(mpatches.Patch(color=CIP_COLOR, label="Limpieza CIP"))
    ax.legend(handles=patches, loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5D1", fontsize=8.2, ncol=3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path


def plot_utility_profiles(
    ts: Dict[str, np.ndarray],
    output_path: str = "Perfiles_Demanda_ZNI_Biorrefineria_Pina_EscalaB.png",
    max_hours: float = 100.0,
) -> str:
    """Plots instantaneous electrical power [kW] (process + chiller) and Chilled Water cooling [kW_th] for ZNI sizing."""
    t = ts["time_h"]
    mask = t <= max_hours
    t = t[mask]
    p_proc = ts["power_process_kw"][mask]
    p_chil = ts["power_chiller_kw"][mask]
    p_tot = ts["power_total_kw"][mask]
    q_cool = ts["cooling_kw_th"][mask]

    # Steady multi-batch window (30 to 90 h) for realistic peak & average metrics
    win = (t >= 30.0) & (t <= 90.0)
    p_peak = float(np.max(p_tot[win])) if np.any(win) else float(np.max(p_tot))
    p_avg = float(np.mean(p_tot[win])) if np.any(win) else float(np.mean(p_tot))
    q_peak = float(np.max(q_cool[win])) if np.any(win) else float(np.max(q_cool))
    q_avg = float(np.mean(q_cool[win])) if np.any(win) else float(np.mean(q_cool))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 7.2), dpi=180, sharex=True)
    fig.patch.set_facecolor("white")

    # Top: Electrical Power (Process + Chiller = Total ZNI Genset/PV Load)
    ax1.set_facecolor("#FAFDFC")
    ax1.fill_between(t, 0, p_proc, color="#1B4D3E", alpha=0.75, label="Electricidad Proceso (motores, bombas, UF, aireación, liofilizador)")
    ax1.fill_between(t, p_proc, p_tot, color="#2E86AB", alpha=0.65, label="Electricidad Chiller (COP = 3,0)")
    ax1.axhline(p_peak, color="#C0392B", linestyle="--", linewidth=1.2, label=f"Pico ZNI (ventana estable): {p_peak:.1f} kWe")
    ax1.axhline(p_avg, color="#D4A359", linestyle="-.", linewidth=1.2, label=f"Promedio ZNI: {p_avg:.1f} kWe")
    ax1.set_ylabel("Potencia Eléctrica [kWe]", fontsize=10, fontweight="bold", color="#1B4D3E")
    ax1.set_title("Perfiles Horarios de Demanda Eléctrica y Refrigeración (ZNI Off-Grid — Escala B)", fontsize=11.5, fontweight="bold", color="#1B4D3E", pad=10)
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend(loc="upper right", fontsize=8.3, frameon=True, facecolor="white")

    # Bottom: Chilled Water Thermal Load
    ax2.set_facecolor("#FAFDFC")
    ax2.fill_between(t, 0, q_cool, color="#2C6E58", alpha=0.72, label="Demanda Instantánea Chilled Water (5 °C → 10 °C)")
    ax2.axhline(q_peak, color="#C0392B", linestyle="--", linewidth=1.2, label=f"Pico Refrigeración: {q_peak:.1f} kW_th")
    ax2.axhline(q_avg, color="#D4A359", linestyle="-.", linewidth=1.2, label=f"Promedio Refrigeración: {q_avg:.1f} kW_th")
    ax2.set_ylabel("Carga Térmica Chiller [kW_th]", fontsize=10, fontweight="bold", color="#1B4D3E")
    ax2.set_xlabel("Tiempo de Simulación [horas]", fontsize=10, fontweight="bold", color="#1B4D3E")
    ax2.grid(True, linestyle="--", alpha=0.4)
    ax2.legend(loc="upper right", fontsize=8.3, frameon=True, facecolor="white")

    plt.tight_layout()
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
