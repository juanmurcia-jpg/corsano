from typing import List
import numpy as np
import matplotlib.pyplot as plt

from .pinch import PinchAnalysisResult
from .multicriteria_lca_evei import MulticriteriaLCAResult
from .coupled_tea import CoupledScenarioTEAResult
from ..incertidumbre.colinealidad import CollinearityAuditResult


def plot_major_fixes_v53_dashboard(
    pinch: PinchAnalysisResult,
    collin: List[CollinearityAuditResult],
    mlca: MulticriteriaLCAResult,
    coupled_tea: List[CoupledScenarioTEAResult],
    output_path: str = "Correcciones_Mayores_Pinch_Brun_ACV_Lean_v53.png",
) -> str:
    """4-panel publication-grade figure summarizing all Reviewer-2 Major Corrections (v5.3)."""
    fig, axes = plt.subplots(2, 2, figsize=(16.0, 10.6), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Correcciones Mayores Revisor 2 (biopro_sim v5.3) — Pinch, Colinealidad de Brun, ACV Multicriterio/EVEI y Óptimo Lean",
        fontsize=12.0, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: Pinch Analysis Composite Curves (T-H)
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    ax.plot(pinch.hot_H_kw, pinch.hot_T_c, color="#C0392B", lw=2.4, marker="o", ms=3.5, label="Curva Compuesta Caliente (Hot)")
    ax.plot(pinch.cold_H_kw, pinch.cold_T_c, color="#2E86AB", lw=2.4, marker="s", ms=3.5, label="Curva Compuesta Fría (Cold)")
    # Highlight overlap (Heat Recovery)
    h_ov_lo = max(float(pinch.hot_H_kw[0]), float(pinch.cold_H_kw[0]))
    h_ov_hi = min(float(pinch.hot_H_kw[-1]), float(pinch.cold_H_kw[-1]))
    if h_ov_hi > h_ov_lo:
        ax.axvspan(h_ov_lo, h_ov_hi, color="#1B4D3E", alpha=0.12,
                   label=f"Recuperación Máx Q_rec = {pinch.q_recovery_max_kw:.1f} kW_th ({pinch.q_recovery_gj_yr:.0f} GJ/año)")
    ax.axhline(pinch.t_pinch_hot_c, color="#C0392B", ls=":", lw=1.0)
    ax.axhline(pinch.t_pinch_cold_c, color="#2E86AB", ls=":", lw=1.0)
    ax.text(
        0.03, 0.70,
        f"ΔT_min = {pinch.dt_min_c:.0f} °C | T_Pinch = {pinch.t_pinch_shifted_c:.1f} °C\n"
        f"• Q_H,min = {pinch.qh_min_kw:.1f} kW_th | Q_C,min = {pinch.qc_min_kw:.1f} kW_th\n"
        f"• Ahorro GLP potencial: {pinch.lpg_savings_pct_of_v52:.1f}% ({pinch.lpg_savings_mm_cop_yr:.0f} MM/año)",
        transform=ax.transAxes, fontsize=7.8,
        bbox=dict(boxstyle="round,pad=0.38", facecolor="#FBF8F1", edgecolor="#D4A359")
    )
    ax.set_xlabel("Entalpía Acumulada H [kW_th equivalente anual]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Temperatura [°C]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title("A. Integración Térmica Pinch (Curvas Compuestas T–H, Escala B v5.2)", fontsize=9.7, fontweight="bold", color="#1B4D3E")

    # Panel B: Brun Collinearity Index (gamma_K) Full vs Best Identifiable Subset (log scale)
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    x = np.arange(len(collin))
    w = 0.34
    g_full = [min(c.full_subset_gamma, 1e4) for c in collin]
    g_best = [c.best_subset_gamma for c in collin]
    b1 = ax.bar(x - w/2, g_full, width=w, color="#C0392B", alpha=0.86, label="Todos los parámetros (sin DoE dedicado)")
    b2 = ax.bar(x + w/2, g_best, width=w, color="#1B4D3E", alpha=0.88, label="Mejor subconjunto identificable (γ_K ≤ 15)")
    ax.axhline(15.0, color="#2E86AB", ls="--", lw=1.4, label="Umbral práctico de Brun (γ_K = 15)")
    ax.set_yscale("log")
    for i, c in enumerate(collin):
        lbl_f = ">10⁴" if c.full_subset_gamma >= 1e4 else f"{c.full_subset_gamma:.0f}"
        ax.text(i - w/2, g_full[i] * 1.18, lbl_f, ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#C0392B")
        ax.text(i + w/2, g_best[i] * 1.18, f"{c.best_subset_gamma:.1f}\n({c.identifiable_max_k}/{len(c.param_names)})",
                ha="center", va="bottom", fontsize=7.4, fontweight="bold", color="#1B4D3E")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{c.unit_id}\n{c.model_name.split('(')[0].strip()}" for c in collin], fontsize=8.0, fontweight="bold")
    ax.set_ylim(0.8, 4e4)
    ax.set_ylabel("Índice de Colinealidad de Brun γ_K (escala log)", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=7.5, frameon=True, facecolor="white")
    ax.set_title("B. Identificabilidad Práctica (Brun et al., 2001): Colinealidad de Modelos EDO", fontsize=9.7, fontweight="bold", color="#1B4D3E")

    # Panel C: EVEI & Value Analysis (VOP vs COP + Margin per product)
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    ev = mlca.evei_table
    xe = np.arange(len(ev))
    vop = [r["vop_mm_yr"] for r in ev]
    cop = [r["cop_mm_yr"] for r in ev]
    evei_v = [r["evei_mm_cop_per_tco2"] for r in ev]
    ax.bar(xe - 0.19, vop, width=0.36, color="#1B4D3E", alpha=0.88, label="VOP (Ingreso neto) [MM COP/año]")
    ax.bar(xe + 0.19, cop, width=0.36, color="#D4A359", alpha=0.88, label="COP (Costo asignado) [MM COP/año]")
    for i, r in enumerate(ev):
        top_v = max(vop[i], cop[i])
        ax.text(i, top_v + 350, f"Margen: {r['margin_mm_yr']:+,.0f}\nEVEI: {r['evei_mm_cop_per_tco2']:+.1f} MM/t",
                ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#1F2925")
    ax.set_xticks(xe)
    ax.set_xticklabels([r["product"].replace(" (", "\n(") for r in ev], fontsize=7.8, fontweight="bold")
    ax.set_ylim(0, max(vop + cop) * 1.28)
    ax.set_ylabel("Flujo Anual VOP / COP [MM COP/año]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=7.5, frameon=True, facecolor="white")
    ax.set_title(f"C. Análisis de Valor (VOP/COP) y EVEI | ACV: PM2.5={mlca.pm25_kg_yr:.0f} kg, AP={mlca.acidification_kg_so2e_yr:,.0f} kg SO2e", fontsize=9.3, fontweight="bold", color="#1B4D3E")

    # Panel D: Coupled DES -> TEA Optimization (Esc. 1 Base vs Esc. 4 Full vs Esc. 5 Lean vs Esc. 6 Fluvial Stress)
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    xd = np.arange(len(coupled_tea))
    npvs = [c.mean_npv_mm for c in coupled_tea]
    errs = [c.ci95_npv_half_mm for c in coupled_tea]
    cols_d = ["#D4A359", "#2E86AB", "#1B4D3E", "#C0392B"][:len(coupled_tea)]
    bars_d = ax.bar(xd, npvs, width=0.52, color=cols_d, alpha=0.90, yerr=errs, capsize=4.5, edgecolor="white")
    ax.axhline(coupled_tea[0].mean_npv_mm, color="#546E7A", ls="--", lw=1.2, label=f"Base Realista ({coupled_tea[0].mean_npv_mm:,.0f} MM)")
    for i, c in enumerate(coupled_tea):
        d_txt = "Base" if i == 0 else f"Δ={c.delta_npv_vs_base_mean_mm:+,.0f}" + (" *" if c.delta_npv_significant_95 else "")
        ax.text(i, npvs[i] + errs[i] + 180, f"{npvs[i]:,.0f} MM\n({d_txt})", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#1F2925")
    ax.set_xticks(xd); ax.set_xticklabels([c.short_label for c in coupled_tea], fontsize=7.9, fontweight="bold")
    ax.set_ylim(min(npvs) - 2500, max(npvs) + 1800)
    ax.set_ylabel("VPN Acoplado Realista ± IC 95 % [MM COP]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title("D. Óptimo Económico Lean (ΔVPN > 0 sin 2.º CIP) y Estrés Fluvial Chocó (16 h)", fontsize=9.6, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
