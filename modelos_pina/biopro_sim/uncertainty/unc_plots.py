from typing import List
import numpy as np
import matplotlib.pyplot as plt
from ..incertidumbre.identificabilidad import IdentifiabilityResult
from .tornado import TornadoResult
from .monte_carlo import MonteCarloScenarioResult


def plot_kinetic_identifiability_dashboard(
    ident: IdentifiabilityResult,
    output_path: str = "Identificabilidad_Cinetica_v4.png",
) -> str:
    """4-panel publication-grade figure quantifying the (mu_max, X0) non-identifiability band."""
    pts = ident.points
    x0s = np.array([p.x0_assay_gL for p in pts])
    mus = np.array([p.mu_max_h for p in pts])
    t05 = np.array([p.t_ferm_05_h for p in pts])
    t20 = np.array([p.t_ferm_20_h for p in pts])
    q05 = np.array([p.q_peak_05_kw for p in pts])
    q20 = np.array([p.q_peak_20_kw for p in pts])
    nfs = np.array([p.nf_required_peak for p in pts])

    fig, axes = plt.subplots(2, 2, figsize=(15.5, 10.2), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Análisis de Identificabilidad Cinética (µ_max, X₀) en P-206 (biopro_sim v4.0) | Calibrado sobre Murcia Palacios (2013)",
        fontsize=12.3, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: Non-identifiable Ridge (X0_assay vs mu_max)
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    ax.plot(x0s, mus, color="#1B4D3E", lw=2.5, marker="o", ms=5.5,
            label="Familia continua: P(12,5 h) = 65,31 g/L exacto")
    ax.fill_between(x0s, mus * 0.96, mus * 1.04, color="#2C6E58", alpha=0.14, label="Banda ±4 % error analítico HPLC")
    ax.annotate(f"Extremo rápido:\nX₀={x0s[0]:.2f} g/L → µ_max={mus[0]:.3f} h⁻¹",
                xy=(x0s[0], mus[0]), xytext=(0.35, 0.53),
                arrowprops=dict(arrowstyle="->", color="#C0392B", lw=1.2),
                fontsize=8.0, fontweight="bold", color="#C0392B")
    ax.annotate(f"Extremo lento:\nX₀={x0s[-1]:.2f} g/L → µ_max={mus[-1]:.3f} h⁻¹",
                xy=(x0s[-1], mus[-1]), xytext=(1.05, 0.34),
                arrowprops=dict(arrowstyle="->", color="#2E86AB", lw=1.2),
                fontsize=8.0, fontweight="bold", color="#2E86AB")
    ax.set_xlabel("Inóculo efectivo desconocido del ensayo X₀_assay [g/L]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Tasa máxima de crecimiento µ_max [h⁻¹]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=8.0, frameon=True, facecolor="white")
    ax.set_title("A. Cresta de No-Identificabilidad (µ_max, X₀) con Punto Final Único", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel B: Envelope of Plant Fermentation Trajectories P(t) & S(t) at X0_plant = 0.5 g/L
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    tr_f = ident.extreme_trajectories_05["rapido"]
    tr_c = ident.extreme_trajectories_05["central"]
    tr_s = ident.extreme_trajectories_05["lento"]
    ax.plot(tr_f.t_h, tr_f.P_gL, color="#C0392B", lw=2.2, ls="--", label=f"Etanol rápido (µ={mus[0]:.2f}): fin {tr_f.duration_h:.2f} h")
    ax.plot(tr_c.t_h, tr_c.P_gL, color="#1B4D3E", lw=2.4, label=f"Etanol central: fin {tr_c.duration_h:.2f} h")
    ax.plot(tr_s.t_h, tr_s.P_gL, color="#2E86AB", lw=2.2, ls="-.", label=f"Etanol lento (µ={mus[-1]:.2f}): fin {tr_s.duration_h:.2f} h")
    ax.plot(tr_f.t_h, tr_f.S_gL, color="#D4A359", lw=1.5, ls="--", alpha=0.8)
    ax.plot(tr_s.t_h, tr_s.S_gL, color="#D4A359", lw=1.5, ls="-.", alpha=0.8, label="Banda consumo azúcar S(t) [g/L]")
    ax.axvspan(tr_f.duration_h, tr_s.duration_h, color="#D4A359", alpha=0.14,
               label=f"Incertidumbre tiempo lote: {tr_f.duration_h:.1f}–{tr_s.duration_h:.1f} h ({ident.time_ratio_05:.2f}×)")
    ax.set_xlabel("Tiempo en fermentador de planta P-206 [h] (X₀_planta = 0,5 g/L)", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Concentración [g/L]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="center right", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title("B. Propagación de la Banda al Tiempo de Fermentación en Planta (P-206)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel C: Trade-off between Fermentation Time and Chiller Peak Load
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    ax.plot(mus, t05, color="#1B4D3E", lw=2.3, marker="s", ms=4.5, label=f"t_ferm (X₀=0,5 g/L): {ident.t_band_05_h[0]:.1f}–{ident.t_band_05_h[1]:.1f} h")
    ax.plot(mus, t20, color="#2E86AB", lw=2.0, ls="--", marker="^", ms=4.5, label=f"t_ferm (X₀=2,0 g/L): {ident.t_band_20_h[0]:.1f}–{ident.t_band_20_h[1]:.1f} h")
    ax.set_xlabel("µ_max compatible con el ensayo [h⁻¹]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Duración de fermentación [h]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(True, ls="--", alpha=0.4)

    ax_c = ax.twinx()
    ax_c.plot(mus, q05, color="#C0392B", lw=2.3, marker="o", ms=4.5, label=f"Pico Chiller P-206 (X₀=0,5): {ident.q_peak_band_05_kw[0]:.1f}–{ident.q_peak_band_05_kw[1]:.1f} kW_th")
    ax_c.set_ylabel("Pico Instantáneo Chiller P-206 [kW_th]", fontsize=9.2, fontweight="bold", color="#C0392B")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax_c.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper center", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title("C. Trade-Off Dinámico: Menor Tiempo de Lote ↔ Mayor Pico de Chiller", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel D: Engineering Consequence on Moresi Fermenters & Chiller CapEx Risk
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    ax.plot(t05, nfs, color="#1B4D3E", lw=2.4, marker="o", ms=5.0, label="N_F requerido (Regla de Moresi, pico 0,55 m³/h)")
    ax.axhline(2.0, color="#2C6E58", ls="--", lw=1.4, label="Diseño instalado Escala B (2 × 10 m³ Stagger)")
    ax.fill_between(t05, 2.0, np.maximum(2.0, nfs), color="#C0392B", alpha=0.20, label="Zona de subdimensionamiento (>2 tanques)")
    ax.text(
        0.04, 0.72,
        "Valor de la Información Cinética (Prioridad I+D #1):\n"
        f"• Sin curva de 6 puntos: t_ferm varía {ident.time_ratio_05:.2f}× y el pico\n"
        f"  del chiller varía {ident.chiller_ratio_05:.2f}× ({ident.q_peak_band_05_kw[0]:.1f} a {ident.q_peak_band_05_kw[1]:.1f} kW_th).\n"
        "• Una curva experimental (S, P, X en 6 tiempos) colapsa\n"
        "  toda la banda y evita sobredimensionar el chiller ZNI.",
        transform=ax.transAxes, fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#FBF8F1", edgecolor="#D4A359", lw=1.2)
    )
    ax.set_xlabel("Duración de fermentación en planta P-206 [h]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Número continuo de fermentadores N_F (10 m³)", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylim(1.2, max(2.6, float(np.max(nfs)) * 1.15))
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.8, frameon=True, facecolor="white")
    ax.set_title("D. Impacto en Dimensionamiento de Bodega (Moresi) y Necesidad Experimental", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path


def plot_tornado_and_montecarlo_dashboard(
    tornado: TornadoResult,
    mc_scenarios: List[MonteCarloScenarioResult],
    output_path: str = "Incertidumbre_Tornado_MonteCarlo_v4.png",
) -> str:
    """4-panel executive uncertainty dashboard: Tornado OAT, MC LHS Histogram, CDF curves, and Variance Contribution."""
    fig, axes = plt.subplots(2, 2, figsize=(15.8, 10.4), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Análisis de Incertidumbre y Riesgo Financiero (biopro_sim v4.0 — LHS Beta-PERT + Iman-Conover, N=1.000) | Escala B",
        fontsize=12.3, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: Tornado OAT (sorted largest swing at top)
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    bars_rev = list(reversed(tornado.bars))
    y = np.arange(len(bars_rev))
    base = tornado.base_npv_mm
    for i, b in enumerate(bars_rev):
        lo_d = b.npv_at_low_mm - base
        hi_d = b.npv_at_high_mm - base
        ax.barh(i, lo_d, left=base, height=0.62, color="#C0392B", alpha=0.85,
                label="Valor Bajo del rango" if i == 0 else "")
        ax.barh(i, hi_d, left=base, height=0.62, color="#1B4D3E", alpha=0.85,
                label="Valor Alto del rango" if i == 0 else "")
        # Swing label on right side
        x_txt = max(b.npv_at_low_mm, b.npv_at_high_mm) + 1200
        ax.text(x_txt, i, f"Δ={b.swing_mm:,.0f}", va="center", fontsize=7.4, fontweight="bold", color="#222826")
    ax.axvline(base, color="#222826", lw=1.2)
    ax.axvline(0.0, color="#C0392B", ls=":", lw=1.3, label="Umbral VPN = 0")
    ax.set_yticks(y); ax.set_yticklabels([f"{b.label} {b.provenance}" for b in bars_rev], fontsize=7.7)
    x_min = min(min(b.npv_at_low_mm, b.npv_at_high_mm) for b in bars_rev) - 5000
    x_max = max(max(b.npv_at_low_mm, b.npv_at_high_mm) for b in bars_rev) + 14000
    ax.set_xlim(x_min, x_max)
    ax.set_xlabel("VPN [MM COP, 10 años, 10 %] — Caso Base Ley 1816", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="x", ls="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title(f"A. Análisis Tornado OAT (VPN Base = {base:+,.0f} MM COP)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel B: Monte Carlo LHS Histograms across Scenarios
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    sc_colors = ["#1B4D3E", "#C0392B", "#2E86AB"]
    for idx, mc in enumerate(mc_scenarios):
        col = sc_colors[idx % len(sc_colors)]
        ax.hist(mc.npv_samples_mm, bins=32, density=True, alpha=0.42, color=col, edgecolor="white",
                label=f"{mc.scenario_name}\n  Media={mc.mean_npv_mm:+,.0f} MM | P(VPN>0)={mc.prob_npv_positive*100:.1f}%")
        ax.axvline(mc.mean_npv_mm, color=col, lw=1.8, ls="--")
    ax.axvline(0.0, color="#222826", lw=1.5, ls="-", label="Umbral viabilidad (VPN = 0)")
    ax.set_xlabel("VPN [MM COP, 10 años, 10 %]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Densidad de Probabilidad", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.24)
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.4, frameon=True, facecolor="white")
    ax.set_title("B. Distribución Monte Carlo LHS (N=1.000, Beta-PERT + Iman-Conover)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel C: Cumulative Distribution Function (CDF) & Risk Percentiles
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    for idx, mc in enumerate(mc_scenarios):
        col = sc_colors[idx % len(sc_colors)]
        s_npv = np.sort(mc.npv_samples_mm)
        cdf = np.linspace(0, 100, len(s_npv))
        ax.plot(s_npv, cdf, color=col, lw=2.3,
                label=f"{mc.scenario_name}: P5={mc.p5_npv_mm:+,.0f} | P50={mc.median_npv_mm:+,.0f} | P95={mc.p95_npv_mm:+,.0f} MM")
    ax.axvline(0.0, color="#C0392B", ls=":", lw=1.4)
    ax.axhline(50.0, color="#7F8C8D", ls="--", lw=0.9)
    ax.axhline(5.0, color="#7F8C8D", ls="--", lw=0.9)
    ax.set_xlabel("VPN [MM COP]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Probabilidad Acumulada [%]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylim(0, 122)
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.3, frameon=True, facecolor="white")
    ax.set_title("C. Curvas Acumuladas de Riesgo (CDF) — P5, Mediana (P50) y P95", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel D: Partial Rank Correlation Coefficient (PRCC — controls for Iman-Conover)
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    mc0 = mc_scenarios[0]
    items = sorted(mc0.prcc.items(), key=lambda kv: abs(kv[1]))
    lbls = [k for k, _ in items]
    prcc_vals = [v for _, v in items]
    cols = ["#1B4D3E" if r >= 0 else "#C0392B" for r in prcc_vals]
    yd = np.arange(len(lbls))
    ax.barh(yd, prcc_vals, color=cols, alpha=0.88, height=0.64)
    ax.axvline(0.0, color="#222826", lw=1.0)
    for i, r in enumerate(prcc_vals):
        x_p = r + 0.03 if r >= 0 else r - 0.03
        ha = "left" if r >= 0 else "right"
        ax.text(x_p, i, f"{r:+.2f}", va="center", ha=ha, fontsize=7.8, fontweight="bold", color="#222826")
    ax.set_yticks(yd); ax.set_yticklabels(lbls, fontsize=8.0)
    ax.set_xlim(-1.18, 1.18)
    ax.set_xlabel("Correlación Parcial por Rangos PRCC (Verde: aumenta VPN, Rojo: reduce VPN)", fontsize=8.8, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="x", ls="--", alpha=0.4)
    ax.set_title("D. Sensibilidad Global Parcial (PRCC — Controlando Correlaciones Iman-Conover)", fontsize=9.6, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
