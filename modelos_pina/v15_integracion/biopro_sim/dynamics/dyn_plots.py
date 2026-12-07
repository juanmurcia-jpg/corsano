from typing import Dict
import numpy as np
import matplotlib.pyplot as plt
from .fermentation_ode import FermentationODEResult
from .acetification_ode import AcetificationODEResult
from .membrane_fouling import MembraneODEResult


def plot_dynamic_unit_curves(
    ferm_wine: FermentationODEResult,
    ferm_vin: FermentationODEResult,
    outage_suite: Dict[str, AcetificationODEResult],
    uf1_dyn: MembraneODEResult,
    uf2_dyn: MembraneODEResult,
    output_path: str = "Dinamica_Equipos_Clave_v3.png",
) -> str:
    """4-panel publication-grade dynamic process telemetry figure (Fermentation, Acetification, ZNI Blackout, UF Fouling)."""
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 10.2), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Modelado Dinámico de Equipos Clave (biopro_sim v3.0 — EDO LSODA/Radau) | Biorrefinería de Piña Escala B",
        fontsize=12.5, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: Alcoholic Fermentation (P-206 Wine + P-402 Permeate cooling peak)
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    ax.plot(ferm_wine.t_h, ferm_wine.S_gL, color="#D4A359", lw=2.2, label="Azúcar Vino S(t) [g/L]")
    ax.plot(ferm_wine.t_h, ferm_wine.P_gL, color="#1B4D3E", lw=2.2, label="Etanol Vino P(t) [g/L]")
    ax.plot(ferm_vin.t_h, ferm_vin.P_gL, color="#2E86AB", lw=1.8, ls="--", label="Etanol Permeado UF-2 P(t) [g/L]")
    ax.set_xlabel("Tiempo de fermentación [h]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Concentración [g/L]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(True, ls="--", alpha=0.4)

    ax_r = ax.twinx()
    ax_r.fill_between(ferm_wine.t_h, 0, ferm_wine.q_cool_kw, color="#C0392B", alpha=0.18, label=f"Calor Chiller P-206 (pico {ferm_wine.peak_cooling_kw:.1f} kW_th = {ferm_wine.peak_to_avg_ratio:.2f}x prom)")
    ax_r.plot(ferm_wine.t_h, ferm_wine.q_cool_kw, color="#C0392B", lw=1.5)
    ax_r.axhline(ferm_wine.avg_cooling_kw, color="#C0392B", ls=":", lw=1.1, label=f"Promedio plano v2.0 ({ferm_wine.avg_cooling_kw:.1f} kW_th)")
    ax_r.set_ylabel("Carga Chiller P-206 [kW_th]", fontsize=9.2, fontweight="bold", color="#C0392B")
    ax_r.set_ylim(0, ferm_wine.peak_cooling_kw * 1.48)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax_r.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=7.3, frameon=True, facecolor="white", framealpha=0.92)
    ax.set_title(f"A. Fermentación Alcohólica Monod Inhibido (P-206: {ferm_wine.duration_h:.2f} h | P-402: {ferm_vin.duration_h:.2f} h)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel B: Submerged Acetifier P-404 Normal Cycle (E, A, Q_cool)
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    ac_n = outage_suite["normal_0s"]
    ax.plot(ac_n.t_h, ac_n.E_gL, color="#D4A359", lw=2.2, label="Etanol E(t) [g/L]")
    ax.plot(ac_n.t_h, ac_n.A_gL, color="#1B4D3E", lw=2.2, label="Ácido Acético A(t) [g/L]")
    ax.axhline(50.0, color="#2E86AB", ls=":", lw=1.2, label="Especificación comercial 50 g/L (5 %)")
    ax.set_xlabel("Tiempo de ciclo semi-continuo [h]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Concentración [g/L]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(True, ls="--", alpha=0.4)

    ax_b = ax.twinx()
    ax_b.fill_between(ac_n.t_h, 0, ac_n.q_cool_kw, color="#C0392B", alpha=0.18, label=f"Calor Chiller P-404 (pico {ac_n.peak_cooling_kw:.1f} kW_th = {ac_n.peak_to_avg_ratio:.2f}x prom)")
    ax_b.plot(ac_n.t_h, ac_n.q_cool_kw, color="#C0392B", lw=1.5)
    ax_b.axhline(ac_n.avg_cooling_kw, color="#C0392B", ls=":", lw=1.1, label=f"Promedio plano v2.0 ({ac_n.avg_cooling_kw:.1f} kW_th)")
    ax_b.set_ylabel("Carga Chiller P-404 [kW_th]", fontsize=9.2, fontweight="bold", color="#C0392B")
    ax_b.set_ylim(0, ac_n.peak_cooling_kw * 1.35)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax_b.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title(f"B. Acetificador Sumergido 6 EDO (P-404 Normal: {ac_n.duration_h:.2f} h | A_final = {ac_n.final_A_gL:.1f} g/L)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel C: ZNI Power Outage Stress Test (Normal vs 5s Genset vs 45s Blackout)
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    ac_5 = outage_suite["genset_5s"]
    ac_45 = outage_suite["blackout_45s"]
    ax.plot(ac_n.t_h, ac_n.Xv_gL, color="#1B4D3E", lw=2.2, label=f"Normal (sin corte): fin {ac_n.duration_h:.1f} h")
    ax.plot(ac_5.t_h, ac_5.Xv_gL, color="#2E86AB", lw=2.0, ls="--", label=f"Respaldo Genset 5 s: superv. {ac_5.survival_pct_post_outage:.1f}% (fin {ac_5.duration_h:.1f} h)")
    ax.plot(ac_45.t_h, ac_45.Xv_gL, color="#C0392B", lw=2.3, label=f"Corte ZNI 45 s (sin respaldo): superv. {ac_45.survival_pct_post_outage:.1f}% (ZERO-RUN >48 h)")
    ax.axvline(8.0, color="#7F8C8D", ls=":", lw=1.2)
    ax.annotate("Corte ZNI\nt = 8,0 h", xy=(8.0, 0.25), xytext=(11.5, 0.36),
                arrowprops=dict(arrowstyle="->", color="#C0392B", lw=1.2),
                fontsize=8.2, fontweight="bold", color="#C0392B")
    ax.set_xlim(0, 36.0)
    ax.set_ylim(0, max(ac_n.Xv_gL) * 1.25)
    ax.set_xlabel("Tiempo de ciclo [h]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Biomasa Viable Acetobacter Xv(t) [g/L]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.8, frameon=True, facecolor="white")
    ax.set_title("C. Prueba de Estrés ZNI en P-404: Colapso por Corte de Aire (45 s) vs. Genset (5 s)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel D: Dynamic UF Fouling J(t) for UF-1 (75 kDa) and UF-2 (10 kDa)
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    ax.plot(uf1_dyn.t_h, uf1_dyn.J_lmh, color="#1B4D3E", lw=2.3, label=f"UF-1 (75 kDa, 25 m2): {uf1_dyn.j_initial_lmh:.1f}→{uf1_dyn.j_final_lmh:.1f} LMH (prom {uf1_dyn.j_avg_lmh:.1f}, t={uf1_dyn.duration_h:.2f} h)")
    ax.axhline(25.0, color="#1B4D3E", ls=":", lw=1.1, alpha=0.75, label="UF-1 flujo constante v2.0 (25,0 LMH)")
    ax.plot(uf2_dyn.t_h, uf2_dyn.J_lmh, color="#D4A359", lw=2.3, label=f"UF-2 (10 kDa, 35 m2): {uf2_dyn.j_initial_lmh:.1f}→{uf2_dyn.j_final_lmh:.1f} LMH (prom {uf2_dyn.j_avg_lmh:.1f}, t={uf2_dyn.duration_h:.2f} h)")
    ax.axhline(15.0, color="#D4A359", ls=":", lw=1.1, alpha=0.85, label="UF-2 flujo constante v2.0 (15,0 LMH)")
    # Annotate resistance split
    ax.text(
        0.52, 0.44,
        f"Resistencias finales UF-1:\n  Rm={uf1_dyn.rm_pct:.0f}% | Torta={uf1_dyn.r_rev_pct:.0f}% | Irrev={uf1_dyn.r_irr_pct:.0f}%\n"
        f"Resistencias finales UF-2:\n  Rm={uf2_dyn.rm_pct:.0f}% | Torta={uf2_dyn.r_rev_pct:.0f}% | Irrev={uf2_dyn.r_irr_pct:.0f}%",
        transform=ax.transAxes, fontsize=7.8,
        bbox=dict(boxstyle="round,pad=0.4", facecolor="white", edgecolor="#CBD5D1", alpha=0.92)
    )
    ax.set_xlabel("Tiempo de filtración [h]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Flujo de Permeado J(t) [L/(m2·h)]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylim(0, uf1_dyn.j_initial_lmh * 1.18)
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=7.5, frameon=True, facecolor="white")
    ax.set_title("D. Dinámica de Ensuciamiento (Fouling) en Ultrafiltración Cerámica (P-304 y P-305)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path


def plot_v2_vs_v3_zni_comparison(
    ts_v2: Dict[str, np.ndarray],
    ts_v3: Dict[str, np.ndarray],
    output_path: str = "Comparativo_ZNI_Estatico_v2_vs_Dinamico_v3.png",
    max_hours: float = 100.0,
) -> str:
    """Direct overlay comparing v2.0 static flat blocks vs v3.0 dynamic ODE profiles for Chiller & ZNI Power."""
    t2 = ts_v2["time_h"]; m2 = t2 <= max_hours
    t3 = ts_v3["time_h"]; m3 = t3 <= max_hours
    win2 = (t2 >= 30.0) & (t2 <= 90.0)
    win3 = (t3 >= 30.0) & (t3 <= 90.0)

    q2_peak = float(np.max(ts_v2["cooling_kw_th"][win2]))
    q3_peak = float(np.max(ts_v3["cooling_kw_th"][win3]))
    p2_peak = float(np.max(ts_v2["power_total_kw"][win2]))
    p3_peak = float(np.max(ts_v3["power_total_kw"][win3]))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 7.6), dpi=180, sharex=True)
    fig.patch.set_facecolor("white")

    # Top: Chilled Water Cooling Load (shows Moresi exponential peak effect!)
    ax1.set_facecolor("#FAFDFC")
    ax1.plot(t2[m2], ts_v2["cooling_kw_th"][m2], color="#546E7A", lw=1.8, ls="--",
             label=f"v2.0 Estático (bloques planos) — Pico estable: {q2_peak:.1f} kW_th")
    ax1.fill_between(t3[m3], 0, ts_v3["cooling_kw_th"][m3], color="#2E86AB", alpha=0.22)
    ax1.plot(t3[m3], ts_v3["cooling_kw_th"][m3], color="#1B4D3E", lw=2.1,
             label=f"v3.0 Dinámico (EDO Monod + 6-EDO Acetif.) — Pico estable: {q3_peak:.1f} kW_th ({(q3_peak-q2_peak)/q2_peak*100:+.1f}%)")
    ax1.axhline(q3_peak, color="#C0392B", ls=":", lw=1.2)
    ax1.axhline(q2_peak, color="#546E7A", ls=":", lw=1.0)
    ax1.set_ylabel("Carga Chilled Water [kW_th]", fontsize=10, fontweight="bold", color="#1B4D3E")
    ax1.set_ylim(0, max(q2_peak, q3_peak) * 1.24)
    ax1.set_title("Impacto del Acoplamiento Dinámico (v2.0 Estático vs. v3.0 Dinámico) en Dimensionamiento ZNI (Escala B)", fontsize=11.8, fontweight="bold", color="#1B4D3E", pad=10)
    ax1.grid(True, ls="--", alpha=0.4)
    ax1.legend(loc="upper right", fontsize=8.6, frameon=True, facecolor="white")

    # Bottom: Total Electrical Power ZNI (Process + Chiller)
    ax2.set_facecolor("#FAFDFC")
    ax2.plot(t2[m2], ts_v2["power_total_kw"][m2], color="#546E7A", lw=1.8, ls="--",
             label=f"v2.0 Estático — Pico eléctrico ZNI: {p2_peak:.1f} kWe")
    ax2.fill_between(t3[m3], 0, ts_v3["power_total_kw"][m3], color="#D4A359", alpha=0.22)
    ax2.plot(t3[m3], ts_v3["power_total_kw"][m3], color="#C0392B", lw=2.0,
             label=f"v3.0 Dinámico — Pico eléctrico ZNI: {p3_peak:.1f} kWe ({(p3_peak-p2_peak)/p2_peak*100:+.1f}%)")
    ax2.set_ylabel("Potencia Eléctrica Total ZNI [kWe]", fontsize=10, fontweight="bold", color="#1B4D3E")
    ax2.set_ylim(0, max(p2_peak, p3_peak) * 1.22)
    ax2.set_xlabel("Tiempo de Simulación [horas]", fontsize=10, fontweight="bold", color="#1B4D3E")
    ax2.grid(True, ls="--", alpha=0.4)
    ax2.legend(loc="upper right", fontsize=8.6, frameon=True, facecolor="white")

    plt.tight_layout()
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
