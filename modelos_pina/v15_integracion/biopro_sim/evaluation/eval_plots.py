from typing import List
import numpy as np
import matplotlib.pyplot as plt
from .tea import TEAScenarioResult
from .heinzle_lca import HeinzleResult, LCAResult


def plot_phase3_sustainability_dashboard(
    tea_scenarios: List[TEAScenarioResult],
    heinzle: HeinzleResult,
    lca: LCAResult,
    output_path: str = "Dashboard_Fase3_TEA_Heinzle_ACV_EscalaB.png",
) -> str:
    """Generates a 4-panel executive dashboard: TEA NPV Scenarios, OPEX Breakdown, Heinzle EI Hotspots, and GWP100."""
    fig, axes = plt.subplots(2, 2, figsize=(15, 9.8), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Evaluación Integrada de Sostenibilidad (Fase 3 — Balance Único Heinzle) | Biorrefinería de Piña Escala B (6.146 t/año)",
        fontsize=12.5, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: TEA Scenarios Comparison (NPV & EBITDA)
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    names = [s.scenario_name.replace(" (", "\n(") for s in tea_scenarios]
    npvs = [s.npv_mm_cop for s in tea_scenarios]
    x = np.arange(len(names))
    bar_colors = ["#1B4D3E" if v >= 0 else "#C0392B" for v in npvs]
    bars = ax.bar(x, npvs, color=bar_colors, width=0.52, alpha=0.88, edgecolor="white")
    ax.axhline(0, color="#222826", linewidth=1.0)
    for b, val, s in zip(bars, npvs, tea_scenarios):
        offset = max(abs(max(npvs, default=1)), abs(min(npvs, default=1))) * 0.04
        y_pos = val + offset if val >= 0 else val - offset
        va = "bottom" if val >= 0 else "top"
        mirr_txt = f"MIRR {s.mirr_pct:.1f}%" if not np.isnan(s.mirr_pct) else "Inviable"
        ax.text(b.get_x() + b.get_width()/2, y_pos, f"{val:+,.0f} MM\n({mirr_txt})",
                ha="center", va=va, fontsize=8.0, fontweight="bold", color="#1F2925")
    ax.set_xticks(x); ax.set_xticklabels(names, fontsize=8.3, fontweight="bold")
    ax.set_ylabel("VPN [MM COP, 10 años, 10 %]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_title("A. Viabilidad Financiera y Estrés Fiscal (TEA)", fontsize=10.2, fontweight="bold", color="#1B4D3E")
    y_min = min(min(npvs), 0) * 1.28 - 1000
    y_max = max(max(npvs), 0) * 1.48 + 2000
    ax.set_ylim(y_min, y_max)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    # Panel B: OPEX Breakdown of Base Scenario (Ley 1816)
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    base_tea = tea_scenarios[0]
    items = sorted(base_tea.opex_breakdown_mm.items(), key=lambda kv: kv[1])
    lbls = [k for k, _ in items]
    vals = [v for _, v in items]
    y = np.arange(len(lbls))
    ax.barh(y, vals, color="#2C6E58", alpha=0.85, height=0.66)
    for i, v in enumerate(vals):
        ax.text(v + max(vals)*0.015, i, f"{v:,.0f} MM ({v/base_tea.total_opex_mm_cop*100:.1f}%)",
                va="center", fontsize=7.6, fontweight="bold", color="#222826")
    ax.set_yticks(y); ax.set_yticklabels(lbls, fontsize=7.8)
    ax.set_xlim(0, max(vals) * 1.38)
    ax.set_xlabel("Costo Operativo Anual [MM COP/año]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_title(f"B. Desglose OPEX Base (Total: {base_tea.total_opex_mm_cop:,.0f} MM COP/año)", fontsize=10.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="x", linestyle="--", alpha=0.4)

    # Panel C: Heinzle ABC Environmental Index Hot-Spots (EI_Mult, excluding benign water)
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    hz_items = [r for r in heinzle.entries_table if (not r["is_water"]) or r["ef_mult"] > 1.05]
    hz_items = sorted(hz_items, key=lambda r: r["ei_mult"])[-8:]  # Top 8 hotspots
    h_lbls = [f"[{r['side']}] {r['name'][:30]}" for r in hz_items]
    h_vals = [r["ei_mult"] for r in hz_items]
    h_cols = ["#C0392B" if "A" in r["classes"] else ("#D4A359" if "B" in r["classes"] else "#546E7A") for r in hz_items]
    yh = np.arange(len(h_lbls))
    ax.barh(yh, h_vals, color=h_cols, alpha=0.88, height=0.65)
    for i, (r, v) in enumerate(zip(hz_items, h_vals)):
        ax.text(v + max(h_vals)*0.018, i, f"{v:.2f} IP/kg ({r['classes']})", va="center", fontsize=7.6, fontweight="bold")
    ax.set_yticks(yh); ax.set_yticklabels(h_lbls, fontsize=7.8)
    ax.set_xlim(0, max(h_vals) * 1.38)
    ax.set_xlabel("Índice Ambiental Heinzle EI_Mult [IP / kg bioproducto]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.set_title("C. Cribado Ambiental Temprano Heinzle ABC (Rojo = Alerta Clase A)", fontsize=10.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="x", linestyle="--", alpha=0.4)

    # Panel D: Cradle-to-Gate LCA (GWP100) Strict Decomposition
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    lca_cats = [
        "Botellas vidrio",
        "Electricidad diésel ZNI",
        "GLP + Otros proceso",
        "GWP Proceso Bruto",
        "Reducción Incondicional\n(Caldera Coronas)",
        "Crédito Condicional\n(Desvío campo ±100)"
    ]
    otros_gwp = lca.total_process_gwp_t_yr - lca.process_gwp_breakdown_t["Botellas de vidrio (750 mL)"] - lca.process_gwp_breakdown_t["Electricidad ZNI (planta diésel)"]
    lca_vals = [
        lca.process_gwp_breakdown_t["Botellas de vidrio (750 mL)"],
        lca.process_gwp_breakdown_t["Electricidad ZNI (planta diésel)"],
        otros_gwp,
        lca.total_process_gwp_t_yr,
        -lca.total_unconditional_reductions_t_yr,
        -lca.conditional_diversion_credit_t_yr,
    ]
    lca_cols = ["#8D5B4C", "#C0392B", "#D4A359", "#37474F", "#1B4D3E", "#2E86AB"]
    xl = np.arange(len(lca_cats))
    bars_l = ax.bar(xl, lca_vals, color=lca_cols, width=0.58, alpha=0.88)
    ax.axhline(0, color="#222826", linewidth=1.0)
    # Error bar on conditional diversion credit
    ax.errorbar(5, -lca.conditional_diversion_credit_t_yr, yerr=lca.conditional_diversion_uncertainty_t_yr,
                fmt="none", ecolor="#1F2925", elinewidth=1.5, capsize=5)
    for b, v in zip(bars_l, lca_vals):
        yp = v + 70 if v >= 0 else v - 140
        va = "bottom" if v >= 0 else "top"
        ax.text(b.get_x() + b.get_width()/2, yp, f"{v:+,.0f} t", ha="center", va=va, fontsize=7.8, fontweight="bold")
    ax.set_xticks(xl); ax.set_xticklabels(lca_cats, fontsize=7.4, rotation=16, ha="right")
    ax.set_ylabel("Emisiones / Abatimiento [t CO2e/año]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.set_ylim(-lca.conditional_diversion_credit_t_yr * 1.85, lca.total_process_gwp_t_yr * 1.26)
    ax.set_title("D. ACV Cuna a Puerta (IPCC AR6): Incondicional vs. Condicional", fontsize=9.8, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
