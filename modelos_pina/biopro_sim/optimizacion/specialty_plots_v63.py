from typing import Dict, List
import numpy as np
import matplotlib.pyplot as plt
from .milp_optimizer import SynthesisSolution


def plot_specialty_v63_dashboard(
    base_l1816: SynthesisSolution,
    base_d1474: SynthesisSolution,
    cap_l1816: SynthesisSolution,
    cap_d1474: SynthesisSolution,
    uncap_l1816: SynthesisSolution,
    scale_v62: Dict[str, Dict[str, SynthesisSolution]],
    scale_v63: Dict[str, Dict[str, SynthesisSolution]],
    pf_v62_l: List[SynthesisSolution],
    pf_v63_l: List[SynthesisSolution],
    pf_v63_d: List[SynthesisSolution],
    th_l1816: List[Dict],
    th_d1474: List[Dict],
    output_path: str = "Sintesis_Especialidades_v63_Pareto.png",
) -> str:
    """4-panel doctoral synthesis figure comparing v6.2 core vs v6.3 Specialty Portfolio (Morata 2022 & Bekatorou 2020)."""
    fig, axes = plt.subplots(2, 2, figsize=(16.5, 11.0), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "biopro_sim v6.3 — Integración de Especialidades (White Wine Tech. 2022 & Adv. Vinegar Prod. 2020) en MILP Multiobjetivo",
        fontsize=12.0, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: Multi-Scale NPV Leap (Escala A / B / C — v6.2 Core vs v6.3 Realistic 30% Capped)
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    s_keys = list(scale_v63.keys())
    x = np.arange(len(s_keys))
    w = 0.20
    v62_l = [scale_v62[k]["ley_1816"].npv_10yr_exact_mm for k in s_keys]
    v63_l = [scale_v63[k]["ley_1816"].npv_10yr_exact_mm for k in s_keys]
    v62_d = [scale_v62[k]["decreto_1474"].npv_10yr_exact_mm for k in s_keys]
    v63_d = [scale_v63[k]["decreto_1474"].npv_10yr_exact_mm for k in s_keys]

    b1 = ax.bar(x - 1.5*w, v62_l, width=w, color="#8FB5A8", label="v6.2 Núcleo (Ley 1816)")
    b2 = ax.bar(x - 0.5*w, v63_l, width=w, color="#1B4D3E", label="v6.3 Especialidades 30% (Ley 1816)")
    b3 = ax.bar(x + 0.5*w, v62_d, width=w, color="#A9CCE3", label="v6.2 Núcleo (D. 1474)")
    b4 = ax.bar(x + 1.5*w, v63_d, width=w, color="#2E86AB", label="v6.3 Especialidades 30% (D. 1474)")
    ax.axhline(0.0, color="#222826", lw=1.0)
    for bars, col_t in [(b2, "#1B4D3E"), (b4, "#1B4F72")]:
        for b in bars:
            hv = b.get_height()
            ax.text(b.get_x() + b.get_width()/2, hv + 1600, f"{hv:+,.0f}", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color=col_t)
    ax.annotate("Escala A viable\nincluso bajo D.1474\n(−4.328 → +1.163 MM)",
                xy=(0 + 1.5*w, v63_d[0] + 6200), xytext=(-0.38, 30000),
                arrowprops=dict(arrowstyle="->", color="#2E86AB", lw=1.2),
                fontsize=7.3, fontweight="bold", color="#1B4F72",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="#EBF5FB", edgecolor="#2E86AB"))
    ax.set_xticks(x); ax.set_xticklabels(s_keys, fontsize=8.2, fontweight="bold")
    ax.set_ylim(-10000, max(v63_l) * 1.18)
    ax.set_ylabel("VPN Exacto 10 años (Q^0,6) [MM COP]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.2, frameon=True, facecolor="white")
    ax.set_title("A. Salto Multi-Escala (A/B/C): Núcleo v6.2 vs. Especialidades v6.3 (Acotado 30 %)", fontsize=9.4, fontweight="bold", color="#1B4D3E")

    # Panel B: Pareto Front Shift (v6.2 vs v6.3 Ley 1816 & Decreto 1474)
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    g62 = [s.gwp_t_co2e_yr for s in pf_v62_l]; n62 = [s.npv_10yr_exact_mm for s in pf_v62_l]
    g63l = [s.gwp_t_co2e_yr for s in pf_v63_l]; n63l = [s.npv_10yr_exact_mm for s in pf_v63_l]
    g63d = [s.gwp_t_co2e_yr for s in pf_v63_d]; n63d = [s.npv_10yr_exact_mm for s in pf_v63_d]

    ax.plot(g62, n62, color="#7F8C8D", ls="--", lw=1.9, marker="s", ms=4.8, label="Frontera v6.2 Núcleo (Ley 1816)")
    ax.plot(g63l, n63l, color="#1B4D3E", lw=2.4, marker="o", ms=5.8, label="Frontera v6.3 Especialidades 30% (Ley 1816)")
    ax.plot(g63d, n63d, color="#2E86AB", lw=2.2, marker="^", ms=5.8, label="Frontera v6.3 Especialidades 30% (Decreto 1474)")

    # Highlight eco-efficiency star: V1 Glaze retained at GWP = 843 t!
    p_eco = pf_v63_l[-2]  # GWP ~ 843 t
    ax.scatter([p_eco.gwp_t_co2e_yr], [p_eco.npv_10yr_exact_mm], s=170, marker="*", color="#D4A359", edgecolors="#1F2925", zorder=6)
    ax.annotate(f"Punto Eco-Eficiente:\nBiB + V1 Glaseado PET + Pinch\nGWP={p_eco.gwp_t_co2e_yr:.0f} t (−{(1-p_eco.gwp_t_co2e_yr/base_l1816.gwp_t_co2e_yr)*100:.0f} %), VPN={p_eco.npv_10yr_exact_mm:+,.0f} MM",
                xy=(p_eco.gwp_t_co2e_yr, p_eco.npv_10yr_exact_mm), xytext=(p_eco.gwp_t_co2e_yr + 180, p_eco.npv_10yr_exact_mm - 8000),
                arrowprops=dict(arrowstyle="->", color="#B7791F", lw=1.2),
                fontsize=7.2, fontweight="bold", color="#7E5109",
                bbox=dict(boxstyle="round,pad=0.28", facecolor="#FEF9E7", edgecolor="#D4A359"))
    ax.annotate(f"Ópt. v6.3 D.1474\nVPN={cap_d1474.npv_10yr_exact_mm:+,.0f} MM\n(> v6.2 Ley 1816!)",
                xy=(g63d[0], n63d[0]), xytext=(g63d[0] + 180, n63d[0] - 4200),
                arrowprops=dict(arrowstyle="->", color="#2E86AB", lw=1.2),
                fontsize=7.2, fontweight="bold", color="#1B4F72",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="#EBF5FB", edgecolor="#2E86AB"))

    ax.set_xlabel("Huella de Carbono Cuna-a-Puerta GWP100 [t CO2e/año]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("VPN Exacto 10 años [MM COP]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.set_xlim(480, 2600)
    ax.set_ylim(4000, max(n63l) * 1.14)
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.3, frameon=True, facecolor="white")
    ax.set_title("B. Desplazamiento de la Frontera de Pareto ε-Constraint (Escala B: v6.2 → v6.3)", fontsize=9.4, fontweight="bold", color="#1B4D3E")

    # Panel C: Net Revenue Composition by SKU (Escala B: v6.2 vs v6.3 L1816 vs v6.3 D1474)
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    sc_names = ["v6.2 Base\n(Ley 1816)", "v6.3 Acotado\n(Ley 1816)", "v6.2 Base\n(D. 1474)", "v6.3 Acotado\n(D. 1474)"]
    sols_c = [base_l1816, cap_l1816, base_d1474, cap_d1474]
    sku_groups = [
        ("Vino Clásico / W4 L.th",       lambda s: s.revenues_by_sku_mm["I2a_Vino_Clasico_750mL"] + s.revenues_by_sku_mm["I2f_W4_Lthermo_GSH"], "#1B4D3E"),
        ("Vino BiB (Granel)",            lambda s: s.revenues_by_sku_mm["I2b_Vino_Granel_BiB"], "#5DADE2"),
        ("W1 Desalcoholizado (<0,5%)",   lambda s: s.revenues_by_sku_mm["I2e_W1_Desalcoholizado"], "#2E86AB"),
        ("V1 Glaseado Balsámico (250mL)",lambda s: s.revenues_by_sku_mm["I3f_V1_Glaseado_Balsamico"], "#D4A359"),
        ("V2/3 Vinagre Roble+Fibra",     lambda s: s.revenues_by_sku_mm["I3g_V2V3_Vinagre_Roble_Fibra"], "#A04000"),
        ("Vinagre Granel + Harina Fibra",lambda s: s.revenues_by_sku_mm["I3e_Vinagre_Base_Granel"] + s.revenues_by_sku_mm["I4a_Harina_Fibra"], "#7F8C8D"),
    ]
    xc = np.arange(len(sc_names))
    bot = np.zeros(len(sc_names))
    for g_lbl, fn, col in sku_groups:
        vals = np.array([fn(s) for s in sols_c])
        ax.bar(xc, vals, bottom=bot, width=0.52, color=col, alpha=0.90, label=g_lbl)
        bot += vals
    for i, s in enumerate(sols_c):
        ax.text(i, bot[i] + 700, f"Ing: {s.net_revenue_mm_yr:,.0f} MM\nVPN: {s.npv_10yr_exact_mm:+,.0f} MM",
                ha="center", va="bottom", fontsize=7.3, fontweight="bold", color="#1F2925")
    ax.set_xticks(xc); ax.set_xticklabels(sc_names, fontsize=8.0, fontweight="bold")
    ax.set_ylim(0, max(bot) * 1.24)
    ax.set_ylabel("Ingresos Netos Anuales por SKU [MM COP/año]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=7.0, frameon=True, facecolor="white", ncol=2)
    ax.set_title("C. Diversificación de Ingresos Netos por SKU (Escala B, 30 % Cota de Mercado)", fontsize=9.4, fontweight="bold", color="#1B4D3E")

    # Panel D: Exact Switch Thresholds vs Conservative Parametric Test Price (Margin of Safety!)
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    def _gt(tl, rid):
        for r in tl:
            if r["route_id"].startswith(rid):
                return r["threshold"] or 0.0
        return 0.0
    p_lbls = [
        "V2/V3 Vinagre Roble+Fibra\n(Ref. 13.000 COP/L)",
        "V1 Glaseado Balsámico\n(Ref. 16.000 COP/L)",
        "W1 Desalcoholizado D.1474\n(Ref. 12.500 COP/L)",
        "W1 Desalcoholizado L.1816\n(Ref. 12.500 COP/L)",
        "W4 L.th + GSH (Ley 1816)\n(Ref. PVP 16.000 COP/bot)",
    ]
    th_vals = [_gt(th_l1816, "I3g"), _gt(th_l1816, "I3f"), _gt(th_d1474, "I2e"), _gt(th_l1816, "I2e"), _gt(th_l1816, "I2f")]
    ref_vals = [13000.0, 16000.0, 12500.0, 12500.0, 16000.0]
    pct_of_ref = [t / r * 100.0 for t, r in zip(th_vals, ref_vals)]
    safety_margin = [(1.0 - t / r) * 100.0 for t, r in zip(th_vals, ref_vals)]
    yd = np.arange(len(p_lbls))
    ax.barh(yd, pct_of_ref, height=0.56, color="#1B4D3E", alpha=0.88, label="Precio mínimo de equilibrio (% sobre precio de prueba)")
    ax.barh(yd, safety_margin, left=pct_of_ref, height=0.56, color="#D9F2E6", edgecolor="#1B4D3E", ls="--", lw=1.0, label="Margen de seguridad comercial antes de perder contra v6.2")
    ax.axvline(100.0, color="#C0392B", ls="--", lw=1.3, label="Precio conservador de prueba (100 %)")
    for i, (th, pr, sm) in enumerate(zip(th_vals, pct_of_ref, safety_margin)):
        u_s = "COP/bot" if i == 4 else "COP/L"
        ax.text(102.0, i, f"Umbral: {th:,.0f} {u_s} (margen {sm:+.1f}%)", va="center", fontsize=7.3, fontweight="bold", color="#1F2925")
    ax.set_yticks(yd); ax.set_yticklabels(p_lbls, fontsize=7.8, fontweight="bold")
    ax.set_xlim(0, 184)
    ax.set_ylim(-1.35, 4.65)
    ax.set_xlabel("Umbral de Entrada relativo al Precio Conservador de Prueba [%]", fontsize=8.8, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="x", ls="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.0, frameon=True, facecolor="white")
    ax.set_title("D. Margen de Seguridad Comercial de Especialidades v6.3 (Sin Inventar Precios)", fontsize=9.4, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
