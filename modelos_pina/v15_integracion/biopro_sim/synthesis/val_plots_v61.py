from typing import Dict, List
import numpy as np
import matplotlib.pyplot as plt


def plot_stage2_validation_dashboard(
    sizing_rows: List[Dict],
    des_rows: List[Dict],
    tea_bridge: List[Dict],
    th_legacy,
    th_upgraded,
    output_path: str = "Validacion_Etapa2_Topologia_Ganadora_v61.png",
) -> str:
    """4-panel doctoral closed-loop validation figure (Stage 1 MILP -> Stage 2 EDO + Thermal + DES-INOSIM + TEA)."""
    fig, axes = plt.subplots(2, 2, figsize=(16.2, 10.8), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Validación de Lazo Cerrado Etapa 1 (MILP) → Etapa 2 (EDO + Estabilidad dT/dt + DES-INOSIM N=30 CRN | biopro_sim v6.1)",
        fontsize=11.8, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: Stage-2 Debottlenecking Audit on S4 (Legacy 6 m3 vs Debottlenecked 8 m3 + 7-EDO Thermal)
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    metrics = ["Util. Vol.\nP-402 (%)", "Util. Vol.\nP-404 (%)", "Ciclo P-404\n/ 24 h (%)", "Margen Térmico\nHL/HG × 80 (%)"]
    v_old = [
        sizing_rows[0]["legacy_val"],
        sizing_rows[1]["legacy_val"],
        sizing_rows[2]["legacy_val"] / 24.0 * 100.0,
        th_legacy.stability_ratio_HL_HG * 80.0,  # 1.25 -> 100% threshold!
    ]
    v_new = [
        sizing_rows[0]["resized_val"],
        sizing_rows[1]["resized_val"],
        sizing_rows[2]["resized_val"] / 24.0 * 100.0,
        th_upgraded.stability_ratio_HL_HG * 80.0,
    ]
    x = np.arange(len(metrics))
    w = 0.35
    b1 = ax.bar(x - w/2, v_old, width=w, color="#C0392B", alpha=0.86, label="S4 Sin Redimensionar (P-402 2×5 m³, P-404 6 m³, UA=1,6)")
    b2 = ax.bar(x + w/2, v_new, width=w, color="#1B4D3E", alpha=0.90, label="S4 Redimensionada (P-402 2×6 m³, P-404 8 m³, UA=2,2)")
    ax.axhline(100.0, color="#222826", ls="--", lw=1.3, label="Límite de diseño (100 % cap. o HL/HG = 1,25)")
    for i, (bo, bn) in enumerate(zip(b1, b2)):
        ho, hn = bo.get_height(), bn.get_height()
        lbl_o = f"{th_legacy.stability_ratio_HL_HG:.2f}" if i == 3 else (f"{sizing_rows[2]['legacy_val']:.1f}h" if i == 2 else f"{ho:.1f}%")
        lbl_n = f"{th_upgraded.stability_ratio_HL_HG:.2f}" if i == 3 else (f"{sizing_rows[2]['resized_val']:.1f}h" if i == 2 else f"{hn:.1f}%")
        ax.text(bo.get_x() + bo.get_width()/2, ho + 2.2, lbl_o, ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#922B21")
        ax.text(bn.get_x() + bn.get_width()/2, hn + 2.2, lbl_n, ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#1B4D3E")
    ax.set_xticks(x); ax.set_xticklabels(metrics, fontsize=8.0, fontweight="bold")
    ax.set_ylim(0, 174)
    ax.set_ylabel("Índice Normalizado de Carga / Margen [%]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.1, frameon=True, facecolor="white")
    ax.set_title("A. Hallazgo Etapa 2: Sobrecarga S4 (+25,6 % Vol.) y Redimensionamiento", fontsize=9.5, fontweight="bold", color="#1B4D3E")

    # Panel B: DES-INOSIM Peak Power & ZNI Overload Hours (N=30 CRN, May Peak 640 t)
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    lbls_d = ["Base v5.3\n(Bromelina)", "Val 1: y*\nSin Redim.", "Val 2: y*_L1816\nRedim.+Lean", "Val 3: y*_D1474\nBiB+Lean", "Val 4: y*_L1816\nFluvial 16h"]
    xd = np.arange(len(lbls_d))
    pks = [r["peak_kw"] for r in des_rows]
    pk_ci = [r["peak_kw_ci"] for r in des_rows]
    hrs = [r["hours_above_95"] for r in des_rows]
    cols_p = ["#C0392B", "#D4A359", "#1B4D3E", "#2E86AB", "#2C6E58"]
    bars = ax.bar(xd, pks, yerr=pk_ci, capsize=3.5, width=0.52, color=cols_p, alpha=0.88, error_kw={"lw": 1.1})
    ax.axhline(95.0, color="#C0392B", ls="--", lw=1.3, label="Techo ZNI objetivo (95 kWe)")
    for b, pk, ci_v, h95 in zip(bars, pks, pk_ci, hrs):
        ax.text(b.get_x() + b.get_width()/2, pk + ci_v + 2.2, f"{pk:.1f} kW\n({h95:.1f} h>95)", ha="center", va="bottom",
                fontsize=7.2, fontweight="bold", color="#1F2925",
                bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.88))
    ax.set_xticks(xd); ax.set_xticklabels(lbls_d, fontsize=7.6, fontweight="bold")
    ax.set_ylim(0, 136)
    ax.set_ylabel("Demanda Eléctrica Pico ZNI [kWe] (IC 95 %)", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title("B. Descompresión Eléctrica ZNI en Mayo Pico (DES-INOSIM N=30 CRN)", fontsize=9.5, fontweight="bold", color="#1B4D3E")

    # Panel C: DES May Peak Vinegar Throughput & Fruit Spoilage (N=30 CRN)
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    vins = [r["vinegar_m3"] for r in des_rows]
    vin_ci = [r["vinegar_m3_ci"] for r in des_rows]
    spoil = [r["spoilage_t"] for r in des_rows]
    spoil_ci = [r["spoilage_t_ci"] for r in des_rows]
    bv = ax.bar(xd - 0.18, vins, yerr=vin_ci, capsize=3.0, width=0.35, color="#1B4D3E", alpha=0.90, label="Vinagre 5 % p/v producido en Mayo [m³]")
    for b, v in zip(bv, vins):
        ax.text(b.get_x() + b.get_width()/2, v + 2.5, f"{v:.1f}", ha="center", va="bottom", fontsize=7.4, fontweight="bold", color="#1B4D3E")
    ax2 = ax.twinx()
    bs = ax2.bar(xd + 0.18, spoil, yerr=spoil_ci, capsize=3.0, width=0.35, color="#C0392B", alpha=0.82, label="Merma fruta en tolva (>72 h) [t/mes]")
    for b, sp, ci_s in zip(bs, spoil, spoil_ci):
        ax2.text(b.get_x() + b.get_width()/2, sp + ci_s + 0.5, f"{sp:.1f} t", ha="center", va="bottom",
                 fontsize=7.3, fontweight="bold", color="#922B21",
                 bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.88))
    ax.set_xticks(xd); ax.set_xticklabels(lbls_d, fontsize=7.6, fontweight="bold")
    ax.set_ylim(0, 155)
    ax2.set_ylim(0, 29.5)
    ax.set_ylabel("Producción Vinagre Mayo Pico [m³/mes]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax2.set_ylabel("Merma Fruta Perecedera [t/mes]", fontsize=9.0, fontweight="bold", color="#922B21")
    ax.grid(axis="y", ls="--", alpha=0.4)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.3, frameon=True, facecolor="white")
    ax.set_title("C. Rescate de Vinagre (+25,5 %) y Reducción de Merma (−48 %) en Mayo", fontsize=9.5, fontweight="bold", color="#1B4D3E")

    # Panel D: Closed-Loop TEA Reconciliation (Base v5.3 vs MILP Stage 1 vs Certified Stage 2 EDO+DES)
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    t_cats = ["Base Fija v5.3\n(DES Base)", "MILP Etapa 1\n(y* Predicho)", "Etapa 2 Validada\n(S4 8m³ + DES)", "Etapa 2 Validada\n(+ Fluvial 16h)"]
    xt = np.arange(len(t_cats))
    npv_1816 = [r["npv_l1816"] for r in tea_bridge]
    npv_1474 = [r["npv_d1474"] for r in tea_bridge]
    w2 = 0.36
    bt1 = ax.bar(xt - w2/2, npv_1816, width=w2, color="#1B4D3E", alpha=0.90, label="Ley 1816 (y*_L1816 Vino Bot.)")
    bt2 = ax.bar(xt + w2/2, npv_1474, width=w2, color="#2E86AB", alpha=0.88, label="Decreto 1474 (y*_D1474 Vino BiB)")
    ax.axhline(0.0, color="#222826", lw=1.1)
    for b in list(bt1) + list(bt2):
        hv = b.get_height()
        dy = 1200 if hv >= 0 else -4600
        ax.text(b.get_x() + b.get_width()/2, hv + dy, f"{hv:+,.0f}", ha="center", va="bottom", fontsize=7.3, fontweight="bold")
    ax.set_xticks(xt); ax.set_xticklabels(t_cats, fontsize=7.8, fontweight="bold")
    ax.set_ylim(-54000, 38000)
    ax.set_ylabel("VPN Exacto 10 años [MM COP]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.5, frameon=True, facecolor="white")
    ax.set_title("D. Conciliación Lazo Cerrado: Etapa 1 MILP vs. Etapa 2 Certificada (EDO+DES)", fontsize=9.4, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
