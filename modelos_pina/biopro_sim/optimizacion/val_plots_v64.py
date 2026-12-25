from typing import Dict, List
import numpy as np
import matplotlib.pyplot as plt


def plot_stage2_validation_v64_dashboard(
    des_rows: List[Dict],
    sizing_v64: List[Dict],
    tea_bridge: List[Dict],
    i2f_audit: Dict[str, float],
    output_path: str = "Validacion_Etapa2_DES_ZNI_v64.png",
) -> str:
    """
    4-panel doctoral Step-3 Closed-Loop Validation Dashboard for biopro_sim v6.4:
      A. ZNI Electrical Peak Power (Mean ± IC95 & P95) & Hours > 95 kWe across 5 DES Scenarios (N=30 CRN)
      B. Tropical Chiller Peak Load (Mean & P95) & SS316L Oak Battery Peak Holdup vs Annual Static Estimate
      C. Monthly Specialty Output (W1, V1, V2/V3) & Fruit Spoilage under May Peak (640 t) + 16 h Fluvial Stress
      D. Closed-Loop Stage-1 v6.4 vs Stage-2 Certified TEA Reconciliation (incorporating ZNI/Chiller/316L CAPEX & DES losses)
    """
    fig, axes = plt.subplots(2, 2, figsize=(16.5, 11.0), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Paso 3 (biopro_sim v6.4) — Cierre de Lazo Etapa 1 ↔ Etapa 2: DES-INOSIM (N=30 CRN, Mayo 640 t), ZNI/Chiller y TEA Certificado",
        fontsize=11.8, fontweight="bold", color="#1B4D3E", y=0.98
    )

    short_lbls = [
        "Ref v6.2\nNúcleo Lean",
        "v6.4-A\nSin VBA",
        "v6.4-B\nL1816+VBA",
        "v6.4-C\nD1474 BiB+VBA",
        "v6.4-D\nL1816+Fluv.16h",
    ]
    x = np.arange(len(des_rows))

    # Panel A: ZNI Electrical Peak (Mean ± IC95 & P95) + Hours > 95 kWe
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    pks = [r["peak_kw"] for r in des_rows]
    pk_ci = [r["peak_kw_ci"] for r in des_rows]
    p95s = [r["peak_kw_p95"] for r in des_rows]
    h95 = [r["hours_above_95"] for r in des_rows]
    cols_a = ["#7F8C8D", "#C0392B", "#1B4D3E", "#2E86AB", "#2C6E58"]
    bars = ax.bar(x - 0.16, pks, yerr=pk_ci, capsize=3.5, width=0.34, color=cols_a, alpha=0.90, label="Pico Eléctrico Medio ± IC95 [kWe]")
    b_p95 = ax.bar(x + 0.18, p95s, width=0.30, color=cols_a, alpha=0.40, edgecolor=cols_a, lw=1.3, hatch="//", label="Pico P95 Diseño Generador [kWe]")
    ax.axhline(95.0, color="#C0392B", ls="--", lw=1.2, label="Techo ZNI v6.2 (95 kWe / genset 100 kWe)")
    ax.axhline(115.0, color="#1B4D3E", ls=":", lw=1.4, label="Generador Certificado v6.4 (115 kWe / 125 kVA)")
    for i, (m_v, p_v, h_v) in enumerate(zip(pks, p95s, h95)):
        ax.text(i - 0.16, m_v + pk_ci[i] + 2.0, f"{m_v:.1f}", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#1F2925", bbox=dict(boxstyle="round,pad=0.10", facecolor="white", edgecolor="none", alpha=0.85))
        ax.text(i + 0.18, p_v + 2.2, f"P95:{p_v:.0f}\n({h_v:.1f}h)", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color="#922B21" if p_v > 115 else "#1B4D3E", bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.88))
    ax.set_xticks(x); ax.set_xticklabels(short_lbls, fontsize=7.6, fontweight="bold")
    ax.set_ylim(0, 156)
    ax.set_ylabel("Potencia Eléctrica Pico ZNI [kWe]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.0, frameon=True, facecolor="white", ncol=2)
    ax.set_title("A. Pico Eléctrico ZNI Real con Especialidades W1+V1+V2/3 (DES N=30 CRN)", fontsize=9.4, fontweight="bold", color="#1B4D3E")

    # Panel B: Chiller Peak Load (kW_th) + SS316L Oak Battery Seasonal Peak Audit
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    ch_m = [r["peak_cool_kw"] for r in des_rows]
    ch_p95 = [r["peak_cool_p95"] for r in des_rows]
    oak_nom = [r["oak_peak_m3"] / 0.80 for r in des_rows]
    bc1 = ax.bar(x - 0.18, ch_m, width=0.34, color="#2E86AB", alpha=0.90, label="Chiller Pico Medio [kW_th]")
    bc2 = ax.bar(x + 0.16, ch_p95, width=0.30, color="#85C1E9", edgecolor="#1B4F72", lw=1.1, label="Chiller P95 Diseño [kW_th]")
    ax.axhline(95.0, color="#7F8C8D", ls="--", lw=1.2, label="Chiller v6.2 (95 kW_th)")
    ax.axhline(145.0, color="#1B4F72", ls=":", lw=1.4, label="Chiller Certificado v6.4 (145 kW_th)")
    for i, (cm, cp) in enumerate(zip(ch_m, ch_p95)):
        ax.text(i + 0.16, cp + 3.0, f"{cp:.0f} kW_th", ha="center", va="bottom", fontsize=7.1, fontweight="bold", color="#1B4F72", bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.88))

    ax2 = ax.twinx()
    ax2.plot(x[1:], oak_nom[1:], color="#C0392B", marker="D", ms=6.0, lw=2.0, label="Batería 316L Mayo (nom. 80%) [m³]")
    ax2.axhline(38.3, color="#D4A359", ls="--", lw=1.3, label="Estimación anual E1 (38,3 m³)")
    ax2.set_ylabel("Capacidad Nominal Batería 316L [m³]", fontsize=8.8, fontweight="bold", color="#922B21")
    ax2.set_ylim(0, 82)
    ax.annotate(f"Hallazgo E2:\nCondensador W1 (+55 kW_th)\ny pico Mayo 316L (46,4 vs 38,3 m³)\nDiagn. W4 17°C: {i2f_audit['duration_h']:.0f}h, N_F={i2f_audit['nf_moresi_full_pulp']:.1f}",
                xy=(2, 136), xytext=(-0.38, 174),
                fontsize=7.0, fontweight="bold", color="#7E5109",
                bbox=dict(boxstyle="round,pad=0.30", facecolor="#FEF9E7", edgecolor="#D4A359"))
    ax.set_xticks(x); ax.set_xticklabels(short_lbls, fontsize=7.6, fontweight="bold")
    ax.set_ylim(0, 224)
    ax.set_ylabel("Carga Pico Chilled Water [kW_th]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="lower right", fontsize=6.7, frameon=True, facecolor="white", ncol=2)
    ax.set_title("B. Descubrimientos Etapa 2: Chiller Condensador W1 (+52 %) y Batería 316L (+21 %)", fontsize=9.3, fontweight="bold", color="#1B4D3E")

    # Panel C: Monthly Specialty Volumes & Spoilage Resilience (May Peak 640 t)
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    w1_v = np.array([r["w1_m3"] for r in des_rows])
    v1_v = np.array([r["v1_m3"] for r in des_rows])
    v23_v = np.array([r["v23_m3"] for r in des_rows])
    spoil = [r["spoilage_t"] for r in des_rows]
    sp_ci = [r["spoilage_t_ci"] for r in des_rows]
    ax.bar(x - 0.16, w1_v, width=0.34, color="#2E86AB", label="W1 Desalcoholizado [m³/mes]")
    ax.bar(x - 0.16, v1_v, bottom=w1_v, width=0.34, color="#D4A359", label="V1 Glaseado Balsámico [m³/mes]")
    ax.bar(x - 0.16, v23_v, bottom=w1_v + v1_v, width=0.34, color="#1B4D3E", label="V2/V3 Vinagre Roble [m³/mes]")
    tot_sp = w1_v + v1_v + v23_v
    for i, tv in enumerate(tot_sp):
        if tv > 1.0:
            ax.text(i - 0.16, tv + 3.0, f"{tv:.0f} m³", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#1B4D3E")

    ax2c = ax.twinx()
    ax2c.bar(x + 0.20, spoil, yerr=sp_ci, capsize=3.0, width=0.30, color="#C0392B", alpha=0.82, label="Merma fruta >72 h [t/mes]")
    for i, (sv, sci) in enumerate(zip(spoil, sp_ci)):
        ax2c.text(i + 0.20, sv + sci + 0.6, f"{sv:.1f} t", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#922B21")
    ax.set_xticks(x); ax.set_xticklabels(short_lbls, fontsize=7.6, fontweight="bold")
    ax.set_ylim(0, 178)
    ax2c.set_ylim(0, 32)
    ax.set_ylabel("Producción Mensual Especialidades [m³/mes]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax2c.set_ylabel("Merma Fruta Perecedera [t/mes]", fontsize=9.0, fontweight="bold", color="#922B21")
    ax.grid(axis="y", ls="--", alpha=0.4)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2c.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.0, frameon=True, facecolor="white", ncol=2)
    ax.set_title("C. Producción Efectiva de Especialidades y Resiliencia Fluvial (16 h) en Mayo Pico", fontsize=9.3, fontweight="bold", color="#1B4D3E")

    # Panel D: Closed-Loop Stage-1 v6.4 vs Stage-2 Certified TEA Bridge
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    tb_lbls = [r["short"] for r in tea_bridge]
    xt = np.arange(len(tea_bridge))
    nl = [r["npv_l1816"] for r in tea_bridge]
    nd = [r["npv_d1474"] for r in tea_bridge]
    w2 = 0.36
    bl = ax.bar(xt - w2/2, nl, width=w2, color="#1B4D3E", alpha=0.90, label="Ley 1816 de 2016")
    bd = ax.bar(xt + w2/2, nd, width=w2, color="#2E86AB", alpha=0.88, label="Decreto 1474/2025")
    for b in list(bl) + list(bd):
        hv = b.get_height()
        ax.text(b.get_x() + b.get_width()/2, hv + 900, f"{hv:+,.0f}", ha="center", va="bottom", fontsize=7.4, fontweight="bold", color="#1F2925")
    ax.annotate(f"Cierre Lazo E1 ↔ E2:\n+187 MM PEC (+587 MM FCI)\n(115 kWe + 145 kW_th + 50 m³ 316L)\n+ pérdidas DES y turno festivo\n→ VPN certif. E2: {nl[2]:+,.0f} / {nd[2]:+,.0f} MM",
                xy=(2 + w2/2, nd[2] + 3800), xytext=(-0.38, 49500),
                arrowprops=dict(arrowstyle="->", color="#1B4D3E", lw=1.2),
                fontsize=7.0, fontweight="bold", color="#1B4D3E",
                bbox=dict(boxstyle="round,pad=0.30", facecolor="#E8F5E9", edgecolor="#1B4D3E"))
    ax.set_xticks(xt); ax.set_xticklabels(tb_lbls, fontsize=7.6, fontweight="bold")
    ax.set_ylim(0, 65000)
    ax.set_ylabel("VPN Exacto 10 años [MM COP]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=7.4, frameon=True, facecolor="white")
    ax.set_title("D. Conciliación TEA Lazo Cerrado: Etapa 1 v6.4 vs. Etapa 2 Certificada (EDO+DES)", fontsize=9.3, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
