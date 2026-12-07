from typing import Dict, List
import numpy as np
import matplotlib.pyplot as plt
from .milp_optimizer import SynthesisSolution


def plot_superstructure_milp_dashboard(
    hs_l1816: SynthesisSolution,
    hs_d1474: SynthesisSolution,
    top5_l1816: List[SynthesisSolution],
    top5_d1474: List[SynthesisSolution],
    scale_results: Dict[str, Dict[str, SynthesisSolution]],
    pareto_front: List[SynthesisSolution],
    thresholds_l1816: List[Dict],
    thresholds_d1474: List[Dict],
    output_path: str = "Sintesis_MILP_Superestructura_Pareto_v6.png",
) -> str:
    """4-panel doctoral synthesis figure: Fiscal Rescue, Multi-Scale Economies, GWP-PM2.5 Pareto Front, and Alert Thresholds."""
    fig, axes = plt.subplots(2, 2, figsize=(16.2, 10.8), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Etapa 1 — Síntesis MILP Multiobjetivo de Superestructura (biopro_sim v6.0 | HiGHS + Certificación Exacta Q^0,6)",
        fontsize=12.2, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: Fixed v5.3 Baseline vs MILP Optimal Topologies (Ley 1816 vs Decreto 1474/2025)
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    cats = [
        "Base Fija v5.3\n(Con Bromelina)",
        "MILP Top #1\n(Bypass Brom.)",
        "MILP Top #2\n(Caldera PCI_ar)",
        "MILP Top #3\n(Cald. + Pinch)"
    ]
    v_1816 = [hs_l1816.npv_10yr_exact_mm, top5_l1816[0].npv_10yr_exact_mm, top5_l1816[1].npv_10yr_exact_mm, top5_l1816[2].npv_10yr_exact_mm]
    v_1474 = [hs_d1474.npv_10yr_exact_mm, top5_d1474[0].npv_10yr_exact_mm, top5_d1474[1].npv_10yr_exact_mm, top5_d1474[2].npv_10yr_exact_mm]
    x = np.arange(len(cats))
    w = 0.36
    b1 = ax.bar(x - w/2, v_1816, width=w, color="#1B4D3E", alpha=0.90, label="Ley 1816 (Vino Embotellado 750 mL)")
    b2 = ax.bar(x + w/2, v_1474, width=w, color="#C0392B", alpha=0.86, label="Decreto 1474/2025 (MILP cambia a Vino BiB!)")
    ax.axhline(0.0, color="#222826", lw=1.1)
    for bar in list(b1) + list(b2):
        hv = bar.get_height()
        dy = 1200 if hv >= 0 else -4200
        ax.text(bar.get_x() + bar.get_width()/2, hv + dy, f"{hv:+,.0f}", ha="center", va="bottom", fontsize=7.3, fontweight="bold")
    ax.annotate(f"Rescate fiscal MILP:\n{v_1474[0]:+,.0f} → {v_1474[1]:+,.0f} MM\n({v_1474[1]-v_1474[0]:+,.0f} MM COP!)",
                xy=(1 + w/2, v_1474[1]), xytext=(1.55, -24000),
                arrowprops=dict(arrowstyle="->", color="#C0392B", lw=1.3),
                fontsize=7.6, fontweight="bold", color="#922B21",
                bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFF4E5", edgecolor="#C0392B"))
    ax.set_xticks(x); ax.set_xticklabels(cats, fontsize=7.9, fontweight="bold")
    ax.set_ylim(-53000, 38000)
    ax.set_ylabel("VPN Exacto 10 años (Q^0,6) [MM COP]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.5, frameon=True, facecolor="white")
    ax.set_title("A. Impacto de Síntesis MILP: Base Fija v5.3 vs. Top-3 Óptimos Globales (Escala B)", fontsize=9.6, fontweight="bold", color="#1B4D3E")

    # Panel B: Multi-Scale Optimal NPV & Economies of Scale (Escala A / B / C)
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    s_keys = list(scale_results.keys())
    xs = np.arange(len(s_keys))
    npv_a = [scale_results[k]["ley_1816"].npv_10yr_exact_mm for k in s_keys]
    npv_b = [scale_results[k]["decreto_1474"].npv_10yr_exact_mm for k in s_keys]
    fci_a = [scale_results[k]["ley_1816"].fci_exact_mm for k in s_keys]
    ba = ax.bar(xs - 0.19, npv_a, width=0.36, color="#1B4D3E", alpha=0.90, label="VPN Óptimo Ley 1816 [MM COP]")
    bb = ax.bar(xs + 0.19, npv_b, width=0.36, color="#2E86AB", alpha=0.88, label="VPN Óptimo D. 1474 (Vino BiB) [MM COP]")
    ax.axhline(0.0, color="#222826", lw=1.0)
    for bar, k_i in zip(ba, s_keys):
        hv = bar.get_height()
        mirr = scale_results[k_i]["ley_1816"].mirr_pct_exact
        ax.text(bar.get_x() + bar.get_width()/2, hv + 1200, f"{hv:+,.0f}\n({mirr:.1f}%)", ha="center", va="bottom", fontsize=7.3, fontweight="bold", color="#1B4D3E")
    for bar, k_i in zip(bb, s_keys):
        hv = bar.get_height()
        dy = 1200 if hv >= 0 else -5200
        ax.text(bar.get_x() + bar.get_width()/2, hv + dy, f"{hv:+,.0f}", ha="center", va="bottom", fontsize=7.3, fontweight="bold", color="#2E86AB")
    ax2 = ax.twinx()
    ax2.plot(xs, fci_a, color="#D4A359", lw=2.2, marker="D", ms=5.5, label="FCI Instalado Óptimo [MM COP]")
    ax2.set_ylabel("FCI Instalado Exacto Q^0,6 [MM COP]", fontsize=9.0, fontweight="bold", color="#B7791F")
    ax2.set_ylim(0, max(fci_a) * 1.35)
    ax.set_xticks(xs); ax.set_xticklabels(s_keys, fontsize=8.3, fontweight="bold")
    ax.set_ylim(-10000, max(npv_a) * 1.24)
    ax.set_ylabel("VPN Exacto 10 años [MM COP]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.4, frameon=True, facecolor="white")
    ax.set_title("B. Economías de Escala (Q^0,6) en Escalas A, B y C (Error PWL vs. NL < 0,6 %)", fontsize=9.6, fontweight="bold", color="#1B4D3E")

    # Panel C: Multiobjective Pareto Front (Max NPV vs Min GWP100, colored by PM2.5)
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    gwps = np.array([s.gwp_t_co2e_yr for s in pareto_front])
    npvs = np.array([s.npv_10yr_exact_mm for s in pareto_front])
    pms = np.array([s.pm25_kg_yr for s in pareto_front])
    ax.plot(gwps, npvs, color="#1B4D3E", lw=2.0, alpha=0.75, zorder=2)
    sc = ax.scatter(gwps, npvs, c=pms, cmap="RdYlGn_r", s=72, edgecolors="#1F2925", lw=0.8, zorder=4)
    cb = plt.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label("PM2,5 Local [kg/año]", fontsize=8.2, fontweight="bold", color="#1B4D3E")

    # Plot fixed v5.3 baseline as a dominated reference star!
    ax.scatter([hs_l1816.gwp_t_co2e_yr], [hs_l1816.npv_10yr_exact_mm], marker="*", s=190, color="#C0392B", edgecolors="black", zorder=5,
               label=f"Base Fija v5.3 (Dominada: GWP={hs_l1816.gwp_t_co2e_yr:.0f} t, VPN={hs_l1816.npv_10yr_exact_mm:,.0f} MM)")
    ax.annotate("Óptimo Econ.\n(100% Bot, SoloGLP)", xy=(gwps[0], npvs[0]), xytext=(gwps[0]-580, npvs[0]-1200),
                arrowprops=dict(arrowstyle="->", color="#1B4D3E", lw=1.1), fontsize=7.3, fontweight="bold", color="#1B4D3E")
    if len(gwps) >= 2:
        ax.annotate(f"Activa Caldera+Pinch\n(−{gwps[0]-gwps[1]:.0f} t CO2e, {npvs[1]-npvs[0]:+,.0f} MM)", xy=(gwps[1], npvs[1]), xytext=(gwps[1]-730, npvs[1]-3200),
                    arrowprops=dict(arrowstyle="->", color="#2E86AB", lw=1.1), fontsize=7.2, fontweight="bold", color="#2E86AB")
    ax.annotate(f"Mín. GWP ({gwps[-1]:.0f} t, −{(1-gwps[-1]/hs_l1816.gwp_t_co2e_yr)*100:.0f}%)\n100% Vino BiB + Pinch\n(VPN={npvs[-1]:+,.0f} MM)", xy=(gwps[-1], npvs[-1]), xytext=(gwps[-1]+320, npvs[-1]+800),
                arrowprops=dict(arrowstyle="->", color="#1B4D3E", lw=1.1), fontsize=7.3, fontweight="bold", color="#1B4D3E",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#CBD5D1"))
    ax.set_xlabel("Huella de Carbono Cuna-a-Puerta GWP100 [t CO2e/año]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("VPN Exacto 10 años [MM COP]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_xlim(min(gwps) - 100, hs_l1816.gwp_t_co2e_yr + 120)
    ax.set_ylim(min(npvs) - 2500, max(npvs) + 3000)
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.4, frameon=True, facecolor="white")
    ax.set_title("C. Frontera de Pareto ε-Constraint (Max VPN vs. Min GWP100 y PM2,5 — Ley 1816)", fontsize=9.5, fontweight="bold", color="#1B4D3E")

    # Panel D: Exact Parametric Switch Thresholds for [⚠] Alert Routes (Ratio vs Base/Ref)
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    # Show clean horizontal summary of exact switch thresholds in native units (normalized bar by challenge factor)
    t_lbls = [
        "I5b Red Pinch HEN\n(PEC máx. admisible)",
        "I5a Caldera Coronas\n(GLP mín. equilibrio)",
        "I2c Jugo Clarif. MF\n(Precio mín. D. 1474)",
        "I2c Jugo Clarif. MF\n(Precio mín. Ley 1816)",
        "I3b Bromelina Líq.\n(Precio mín. eq. act.)",
        "I3a Bromelina Polvo\n(Precio mín. eq. act.)",
    ]
    def _find(tlist, rid):
        for r in tlist:
            if r["route_id"].startswith(rid):
                return r["threshold"] or 0.0
        return 0.0
    t_vals = [
        _find(thresholds_l1816, "I5b"),
        _find(thresholds_l1816, "I5a"),
        _find(thresholds_d1474, "I2c"),
        _find(thresholds_l1816, "I2c"),
        _find(thresholds_l1816, "I3b"),
        _find(thresholds_l1816, "I3a"),
    ]
    # Normalize each threshold against its current reference value to display "Barrier Multiplier (x Ref)"!
    refs = [220.0, 159.0, 3800.0, 3800.0, 300000.0, 300000.0]
    ref_notes = [
        f"≤ {t_vals[0]:.0f} MM COP (ref. 220 MM)",
        f"≥ {t_vals[1]:.0f} COP/MJ (base 159)",
        f"≥ {t_vals[2]:,.0f} COP/L (vs BiB)",
        f"≥ {t_vals[3]:,.0f} COP/L (vs Bot.)",
        f"≥ {t_vals[4]:,.0f} COP/kg (base 300k)",
        f"≥ {t_vals[5]:,.0f} COP/kg (base 300k)",
    ]
    # Difficulty ratio: >1 means needs higher price than ref; for HEN PEC <= 159 vs 220 -> 220/159 = 1.38x cost cut needed
    ratios = [refs[0]/max(t_vals[0], 1.0), t_vals[1]/refs[1], t_vals[2]/refs[2], t_vals[3]/refs[3], t_vals[4]/refs[4], t_vals[5]/refs[5]]
    cols_t = ["#1B4D3E" if r <= 1.45 else ("#D4A359" if r <= 2.6 else "#C0392B") for r in ratios]
    yt = np.arange(len(t_lbls))
    ax.barh(yt, ratios, height=0.60, color=cols_t, alpha=0.88)
    ax.axvline(1.0, color="#2E86AB", ls="--", lw=1.3, label="Umbral de paridad (1,0× valor referencial)")
    for i, (rv, txt) in enumerate(zip(ratios, ref_notes)):
        ax.text(rv + 0.08, i, f"{rv:.2f}×  |  {txt}", va="center", fontsize=7.3, fontweight="bold", color="#1F2925")
    ax.set_yticks(yt); ax.set_yticklabels(t_lbls, fontsize=7.8, fontweight="bold")
    ax.set_xlim(0, max(ratios) * 1.78)
    ax.set_xlabel("Brecha de Entrada a la Base Óptima y* [múltiplo sobre valor referencial]", fontsize=8.8, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="x", ls="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.5, frameon=True, facecolor="white")
    ax.set_title("D. Umbrales Exactos de Entrada (Switch Thresholds) para Rutas de Alerta [Paramétricas]", fontsize=9.6, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
