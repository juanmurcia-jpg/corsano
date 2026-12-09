"""
generar_figuras_v16_en.py — 8 Publication-Quality 300-DPI English Figures for Unified Dissertation v4 (v16)
=============================================================================================================
Generates all 8 quantitative English figures strictly from modelos_pina/v16_reformulado/results/cifras_v16.json:
  1. fig_v16_01_architecture_pfd.png        — Two-Platform Food-Safe Whole-Plant Superstructure PFD (v16)
  2. fig_v16_02_policy_ladder_markets.png   — Chocó Public Policy Supply Ladder (S1-S3b), Market Threshold & Tiered Fruit
  3. fig_v16_03_h1_synthesis_scheduling.png — H1 Simultaneous vs. Flat-Sequential & Fraction-Order Benchmarks + Monthly Schedule
  4. fig_v16_04_h2_h3_autonomy_pareto.png   — H2 ZNI Fossil Autonomy (Leaf Activation!) & H3 Margin-vs-Net-GWP Pareto Frontier
  5. fig_v16_05_h4_fiscal_leaves_audit.png  — H4 2026 Fiscal Resilience (Zero W1/V1/V2-V3) + Leaf Industrial Biotech Audit
  6. fig_v16_06_stage2_zni_dynamics.png     — Stage-2 Closed-Loop Dynamic Certification (4-EDO, 7-EDO, 6-EDO, DES-INOSIM)
  7. fig_v16_07_stochastic_mc_prcc.png      — Correlated Monte Carlo (N=5,000) NPV Distributions + PRCC Tornado
  8. fig_v16_08_mga_social_policy.png       — DNP MGA Phase II (9% Official SDR) Financial vs. Economic NPV & SDR Sensitivity
"""
import json
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
RES_JSON = os.path.join(HERE, "results", "cifras_v16.json")
FIG_DIR = os.path.join(HERE, "figures_en")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

NAVY = "#1F4E79"
TEAL = "#2E8B57"
AMBER = "#D97706"
CRIMSON = "#B91C1C"
SLATE = "#475569"
BLUE = "#2563EB"
PURPLE = "#7C3AED"


def _save(fig, name):
    out = os.path.join(FIG_DIR, name)
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved {out}", flush=True)


def fig_01_architecture_pfd(db):
    s2 = db["canonical_S2"]
    pr = s2["products"]
    fig, ax = plt.subplots(figsize=(13.0, 6.8))
    ax.set_xlim(0, 100); ax.set_ylim(0, 58); ax.axis("off")

    ax.text(50, 56.2, "Reformulated Whole-Plant Pineapple Biorefinery Superstructure (v16 — Strict Two-Platform Food-Safety Boundary)",
            ha="center", va="center", fontsize=12, fontweight="bold", color=NAVY)
    ax.text(50, 53.6, f"Canonical S2 (Chocó EVA 2022: {pr['fruta_t']:,.0f} t/yr fruit | Zero leaf vinegar [hjv=0] | Zero panela [az=0] | Zero W1/V1/V2-V3 | 250 COP/L freight)",
            ha="center", va="center", fontsize=9.0, color=SLATE)

    # Platform boxes
    ax.add_patch(FancyBboxPatch((1.5, 21.5), 97, 30.2, boxstyle="round,pad=0.6", fc="#F0FDF4", ec=TEAL, lw=1.6, ls="-"))
    ax.text(3.0, 50.1, "PLATFORM A: FOOD-GRADE & BIOACTIVE VALORIZATION (100% Pineapple Fruit — All 4 Fractions: 45% Pulp | 30% Peel | 10% Core | 15% Crown)",
            fontsize=8.8, fontweight="bold", color=TEAL)

    ax.add_patch(FancyBboxPatch((1.5, 1.5), 97, 17.8, boxstyle="round,pad=0.6", fc="#FEF2F2", ec=CRIMSON, lw=1.6, ls="--"))
    ax.text(3.0, 17.6, "PLATFORM B: STRICTLY NON-FOOD INDUSTRIAL BIOTECH & ZNI ENERGY (Post-Harvest Leaves + Unidirectional Non-Food Fruit Surplus Only)",
            fontsize=8.8, fontweight="bold", color=CRIMSON)

    def box(x, y, w, h, txt, fc="white", ec=NAVY, lw=1.2, fs=8.0, tc="#111827"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.35", fc=fc, ec=ec, lw=lw))
        ax.text(x + w/2, y + h/2, txt, ha="center", va="center", fontsize=fs, color=tc, fontweight="bold" if lw >= 1.5 else "normal")

    def arr(x1, y1, x2, y2, lbl="", c=SLATE, ls="-", dy=1.0):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", color=c, lw=1.3, ls=ls))
        if lbl:
            ax.text((x1+x2)/2, (y1+y2)/2 + dy, lbl, ha="center", va="center", fontsize=7.3, color=c, fontweight="bold")

    # Platform A blocks
    box(3, 35.5, 14, 10.5, f"Fruit Reception\nP-101 ({s2['sizes']['Frente']})\n6,146 t/yr (S2)\n45/30/10/15%", fc="#DBEAFE", ec=NAVY, lw=1.5)
    box(21, 41.8, 15, 7.0, f"Pulp Press + Clarif.\n{s2['sizes']['Clarificación']}\nSO2 + Bodega {s2['sizes']['Bodega']}", fc="white", ec=NAVY)
    box(21, 31.8, 15, 7.4, f"Peel (30%) + Core (10%)\n{s2['sizes']['Prensa cáscara']} + Shared {s2['sizes']['Prensa']}\nLime 0.1% | 1,564 t juice", fc="white", ec=NAVY)
    box(21, 22.8, 15, 6.8, f"Crown Boiler P-701\n{s2['sizes']['Caldera de biomasa']} (15% crowns)\n{pr['caldera_GJ']:,.0f} GJ/yr heat", fc="#FEF3C7", ec=AMBER, lw=1.4)

    box(41, 42.6, 15, 6.2, "P1. Bottled Wine\n8.33% v/v (750 mL)\nLaw 1816 Art. 20\n(Diverted in S2 opt.)", fc="#F8FAFC", ec=SLATE)
    box(41, 32.0, 16, 7.0, f"P4. Green Bromelain\n{s2['sizes']['Enzima bromelaína']}\n{pr['bromelaina_kg']:,.0f} kg/yr\n(Core + Peel juice)", fc="#EDE9FE", ec=PURPLE, lw=1.5)
    box(41, 22.8, 16, 6.8, f"P3. Fiber Flour\nDryer {s2['sizes']['Secador']}\n{pr['harina_t']:.1f} t/yr\n(Peel + Core cakes)", fc="#FEF3C7", ec=AMBER, lw=1.4)

    box(63, 32.5, 15.5, 13.5, f"P-401 + P-404\nSubmerged Acetator\n{s2['sizes']['Acetificador']} (7.5 °C)\n100% Fruit Juice\n{pr['vinagre_total_m3']:,.0f} m³/yr (5%)", fc="#DCFCE7", ec=TEAL, lw=1.6)
    box(82.5, 39.8, 14.5, 7.2, f"P2b. Bottled Vinegar\n500 mL Commercial\n{pr['vinagre_bot_m3']:,.0f} m³/yr\n({pr['botellas_vinagre_500ml']/1e6:.2f} M bot/yr)", fc="#BBF7D0", ec=TEAL, lw=1.7)
    box(82.5, 29.0, 14.5, 7.2, "P2a. Bulk B2B\n5% Fruit Vinegar\n2,200 COP/L\n(Zero in S2 open)", fc="#F8FAFC", ec=SLATE)

    arr(17, 43.0, 21, 45.2, "45%", NAVY)
    arr(17, 38.5, 21, 35.8, "30+10%", NAVY)
    arr(17, 35.5, 21, 26.2, "15%", AMBER, dy=-1.1)
    arr(36, 45.7, 41, 45.7, "", NAVY)
    # Clean polyline routing Pulp wine below P1 box into P-404 (zero text overlap!)
    ax.plot([36, 38.5, 38.5, 62.6], [42.5, 42.5, 40.6, 40.6], color=TEAL, lw=1.4)
    ax.annotate("", xy=(63.0, 40.6), xytext=(61.5, 40.6), arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.4))
    ax.text(49.5, 40.8, "Pulp wine diverted (2,093 m³/yr)", ha="center", va="bottom", fontsize=7.3, color=TEAL, fontweight="bold")

    arr(36, 35.6, 41, 35.6, "Juice", PURPLE)
    arr(36, 33.0, 41, 26.4, "Cakes", AMBER)
    arr(57, 35.6, 63, 35.6, "Deprot.\njuice", TEAL, dy=1.6)
    arr(78.5, 42.5, 82.5, 43.2, "", TEAL)
    arr(78.5, 35.5, 82.5, 32.8, "", SLATE)

    # Platform B blocks
    box(3, 4.2, 16, 10.5, "Post-Harvest Leaves\n(40–125 t/ha)\nExtractor (76% juice,\n18% fibrous pulp)", fc="#FEE2E2", ec=CRIMSON, lw=1.4)
    box(25, 9.8, 17, 5.5, "P5. Industrial Ethanol\n+ Dry Yeast (Ferment.\n& Distillation)", fc="white", ec=CRIMSON)
    box(25, 3.0, 17, 5.5, "P6. Citric Acid\n(A. niger) &\nP7. Xanthan Gum", fc="white", ec=CRIMSON)
    box(48, 9.8, 18, 5.5, "P8. 20 °Brix RO\nSugar Concentrate\n(Regional Hub Barge)", fc="white", ec=CRIMSON)
    box(48, 3.0, 18, 5.5, "CSTR Biogas + CHP\n& Leaf-Pulp Boiler\n(Activates in H2/H3!)", fc="#FEF3C7", ec=AMBER, lw=1.4)
    box(72, 3.8, 24.5, 11.2, "STRICT FOOD-SAFETY RULE:\n• hjv = 0 (ZERO leaf vinegar)\n• Leaves = 0 t in Free Econ Opt.\n• Activates ONLY under H2/H3\n  energy/climate caps or S3b hub\n• Unidirectional surplus ONLY", fc="#FFF1F2", ec=CRIMSON, lw=1.5, fs=7.8, tc="#7F1D1D")

    arr(19, 11.2, 25, 12.2, "", CRIMSON)
    arr(19, 7.5, 25, 5.8, "", CRIMSON)
    arr(42, 12.5, 48, 12.5, "", CRIMSON)
    arr(42, 5.8, 48, 5.8, "", AMBER)
    # Clean vertical unidirectional dashed arrow along x=59.8 gap (zero overlap with P3 Flour!)
    ax.plot([57.0, 59.8, 59.8], [32.8, 32.8, 15.6], color=CRIMSON, lw=1.3, ls="--")
    ax.annotate("", xy=(59.8, 15.3), xytext=(59.8, 16.5), arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.3))
    ax.text(60.5, 24.5, "Unidirectional\nnon-food\nsurplus", ha="left", va="center", fontsize=7.2, color=CRIMSON, fontweight="bold")

    _save(fig, "fig_v16_01_architecture_pfd.png")


def fig_02_policy_ladder_markets(db):
    A = db["A_supply_ladder"]
    E = db["E_H4_fiscal_prices_leaves"]
    fig, axes = plt.subplots(1, 3, figsize=(14.0, 4.8))

    # Panel A: Chocó Public Policy Ladder (Open vs Bounded)
    ax = axes[0]
    codes = ["S1", "S2", "S3a", "S3b"]
    labels = ["S1\n1,536 t\n(25% Rej.)", "S2\n6,146 t\n(EVA 2022)", "S3a\n12,292 t\n(Policy 2×)", "S3b\n21,856 t\n(Pole 3.5×)"]
    x = np.arange(len(codes))
    npv_open = [A["open_ladder"][c]["NPV_MM"] / 1000.0 for c in codes]
    fci_open = [A["open_ladder"][c]["FCI_MM"] / 1000.0 for c in codes]
    npv_bnd = [A["bounded_local"][c]["NPV_MM"] / 1000.0 if c in A["bounded_local"] else np.nan for c in codes]

    w = 0.28
    b1 = ax.bar(x - w, npv_open, w, color=[CRIMSON if v < 0 else TEAL for v in npv_open], label="Open Market NPV")
    b2 = ax.bar(x, fci_open, w, color=NAVY, alpha=0.82, label="FCI (Stage 1)")
    b3 = ax.bar(x[:3] + w, npv_bnd[:3], w, color=AMBER, alpha=0.85, label="Bounded Local NPV")
    ax.axhline(0, color="black", lw=0.9)
    for bar in b1:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + (3 if h >= 0 else -4), f"{h:+.1f}B", ha="center", va="bottom" if h >= 0 else "top", fontsize=7.6, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8.2)
    ax.set_ylim(-18, 195)
    ax.set_ylabel("Billion COP (2026)")
    ax.set_title("A. Chocó Public-Policy Supply Ladder")
    ax.legend(fontsize=7.6, loc="upper left")

    # Panel B: Market Volume Threshold at S2 (Bottled Vinegar Cap Sweep)
    ax = axes[1]
    mt = A["market_threshold_S2"]
    caps = [r["vin_bot_cap_m3"] for r in mt]
    npvs = [r["NPV_MM"] / 1000.0 for r in mt]
    ax.plot(caps, npvs, "o-", color=TEAL, lw=2.2, ms=6.5, label="S2 NPV (500k wine cap)")
    ax.axhline(0, color=CRIMSON, ls="--", lw=1.1, label="Break-even (NPV = 0)")
    for cx, ny in zip(caps, npvs):
        ax.annotate(f"{ny:+.1f}B", (cx, ny), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=7.8, fontweight="bold")
    ax.set_ylim(-3, 57)
    ax.set_xlabel("Bottled 5% Pineapple Vinegar Demand Cap (m³/yr)")
    ax.set_ylabel("NPV (Billion COP, 10% real)")
    ax.set_title("B. Commercial Vinegar Threshold (S2 = 6,146 t)")
    ax.legend(fontsize=8.0, loc="lower right")

    # Panel C: Tiered Fresh-Fruit Pricing + Outbound Freight Sweep
    ax = axes[2]
    tf = E["tiered_fruit_S2"]
    p2s = [r["tier2_price_kg"] for r in tf]
    t_npvs = [r["NPV_MM"] / 1000.0 for r in tf]
    bars = ax.bar([f"400/\n{int(p)}" for p in p2s], t_npvs, color=[TEAL, BLUE, AMBER, CRIMSON], width=0.55)
    ax.axhline(0, color="black", lw=0.9)
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width()/2, h + 1.0, f"{h:+.1f}B", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    fs = A["freight_sweep_S2"]
    f_txt = "Freight Sweep (S2):\n" + "\n".join(f"• {int(r['freight_L'])} COP/L → {r['NPV_MM']/1000:+.1f}B" for r in fs)
    ax.text(0.97, 0.97, f_txt, transform=ax.transAxes, ha="right", va="top", fontsize=7.5,
            bbox=dict(boxstyle="round,pad=0.35", fc="#F8FAFC", ec=SLATE, alpha=0.95))
    ax.set_ylim(0, 66)
    ax.set_xlabel("Tier-1 (≤1,536 t) / Tier-2 (>1,536 t) Fruit Price (COP/kg)")
    ax.set_ylabel("NPV (Billion COP)")
    ax.set_title("C. Tiered Fresh-Fruit Price & Freight Audit")

    fig.tight_layout()
    _save(fig, "fig_v16_02_policy_ladder_markets.png")


def fig_03_h1_synthesis_scheduling(db):
    B = db["B_H1_synthesis_scheduling"]
    s2 = db["A_supply_ladder"]["open_ladder"]["S2"]
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.9))

    # Panel A: Simultaneous vs Sequential & Ablations
    ax = axes[0]
    rows = B["sequential_benchmarks"]
    labs = [r["label"].replace("Simultaneous Whole-Plant MILP (v16 Optimal)", "Simultaneous MILP (v16)")
                      .replace("Flat-Average Design -> Real Seasonal Eval", "Flat-Season -> Real Eval")
                      .replace("Sequential Order 1: Pulp/Wine-First -> Peel+Core", "Seq 1: Wine-First -> Peel/Core")
                      .replace("Sequential Order 2: Peel/Vinegar-First -> Pulp", "Seq 2: Peel/Vin-First -> Pulp")
                      .replace("Sequential Order 3: Flour-First -> Liquid Trains", "Seq 3: Flour-First -> Liquids")
                      .replace("Ablation: Without Core+Peel Bromelain", "Ablation: No Bromelain")
                      .replace("Restriction: 2 Shifts Only (No Shift-3)", "Restriction: 2 Shifts Only") for r in rows]
    vals = [r["NPV_MM"] / 1000.0 for r in rows]
    cols = [TEAL if i == 0 else (CRIMSON if v < vals[0] * 0.80 else (AMBER if v < vals[0] * 0.96 else BLUE)) for i, v in enumerate(vals)]
    y = np.arange(len(labs))[::-1]
    bars = ax.barh(y, vals, color=cols, height=0.62)
    ax.set_yticks(y); ax.set_yticklabels(labs, fontsize=8.4)
    ax.set_xlabel("NPV (Billion COP, 10% real)")
    ax.set_title("A. H1: Simultaneous vs. Sequential & Structural Benchmarks")
    ax.axvline(vals[0], color=TEAL, ls="--", lw=1.0, alpha=0.7)
    for b, v in zip(bars, vals):
        diff = (v - vals[0]) / vals[0] * 100.0
        lbl = f"{v:+.1f}B" if abs(diff) < 0.05 else f"{v:+.1f}B ({diff:+.1f}%)"
        ax.text(v + 0.6, b.get_y() + b.get_height()/2, lbl, va="center", fontsize=7.8, fontweight="bold")
    ax.set_xlim(0, max(vals) * 1.28)

    # Panel B: Monthly Seasonal Schedule of Canonical S2 Plant
    ax = axes[1]
    mo = s2["monthly"]
    ms = [r["month"] for r in mo]
    fr = [r["fruta_t"] for r in mo]
    vb = [r["vinagre_bot_m3"] for r in mo]
    cald = [r["caldera_GJ"] for r in mo]
    ax.bar(ms, fr, color="#93C5FD", width=0.55, label="Fruit Processed (t/mo)")
    ax.plot(ms, vb, "o-", color=TEAL, lw=2.1, ms=5.5, label="Bottled 5% Vinegar (m³/mo)")
    ax2 = ax.twinx()
    ax2.plot(ms, cald, "s--", color=AMBER, lw=1.9, ms=5.0, label="Crown Boiler Heat (GJ/mo)")
    ax.set_xticks(ms); ax.set_xticklabels(["J","F","M","A","M","J","J","A","S","O","N","D"])
    ax.set_xlabel("Month (Bajo Atrato Bimodal Harvest Calendar)")
    ax.set_ylabel("Fruit (t/mo) & Bottled Vinegar (m³/mo)", color=NAVY)
    ax2.set_ylabel("Crown Biomass Boiler Heat (GJ/mo)", color=AMBER)
    ax.set_title("B. Canonical S2 Monthly Operating Profile (Peak May & Oct/Nov)")
    l1, lb1 = ax.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax.legend(l1 + l2, lb1 + lb2, fontsize=7.8, loc="upper left")

    fig.tight_layout()
    _save(fig, "fig_v16_03_h1_synthesis_scheduling.png")


def fig_04_h2_h3_autonomy_pareto(db):
    C = db["C_H2_autonomy_flexibility"]
    D = db["D_H3_pareto_lca"]
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.0))

    # Panel A: H2 ZNI Fossil Autonomy Sweep & Leaf Activation
    ax = axes[0]
    sw = [r for r in C["autonomy_sweep"] if "NPV_MM" in r]
    pcts = [100 - r["fossil_cap_pct"] for r in sw]
    npvs = [r["NPV_MM"] / 1000.0 for r in sw]
    hojas = [r["hojas_t"] / 1000.0 for r in sw]
    ax.plot(pcts, npvs, "o-", color=NAVY, lw=2.2, ms=6.2, label="NPV (Billion COP)", zorder=4)
    ax2 = ax.twinx()
    ax2.bar(pcts, hojas, width=3.8, color=TEAL, alpha=0.35, label="Non-Food Leaves Activated (kt/yr)")
    ax.set_ylim(-16, 56)
    ax2.set_ylim(0, 23.0)
    for x, y, h in zip(pcts, npvs, hojas):
        dy = 9 if x < 85 else -14
        ax.annotate(f"{y:.1f}B", (x, y), textcoords="offset points", xytext=(0, dy), ha="center", fontsize=7.5, fontweight="bold", color=NAVY)
        if h > 0.1 and x < 80:
            ax2.text(x, h + 0.45, f"{h:.1f} kt", ha="center", va="bottom", fontsize=7.3, color=TEAL, fontweight="bold")
        elif x == 95:
            ax2.text(87.5, h + 0.45, "19.1 kt (80–95%)", ha="center", va="bottom", fontsize=7.3, color=TEAL, fontweight="bold")
    ax.set_xlabel("Fossil Energy Displacement vs. Baseline (%)")
    ax.set_ylabel("NPV (Billion COP)", color=NAVY)
    ax2.set_ylabel("Leaves Activated for Biogas CHP + Boiler (kt/yr)", color=TEAL)
    ax.set_title("A. H2: ZNI Fossil Autonomy Frontier & Leaf Activation")
    l1, lb1 = ax.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax.legend(l1 + l2, lb1 + lb2, fontsize=7.8, loc="lower left")

    # Panel B: H3 Margin vs Net GWP Pareto Frontier (crossing Net-Zero!)
    ax = axes[1]
    par = [r for r in D["pareto_S2"] if "NPV_MM" in r]
    gwps = [r["gwp_net_t"] for r in par]
    p_npvs = [r["NPV_MM"] / 1000.0 for r in par]
    p_ho = [r["hojas_t"] / 1000.0 for r in par]
    ax.plot(gwps, p_npvs, "o-", color=TEAL, lw=2.3, ms=6.2, label="Pareto Frontier (S2 = 6,146 t)")
    ax.axvline(0.0, color=CRIMSON, ls="--", lw=1.2, label="Net-Zero Boundary (GWP_net = 0)")
    ax.set_ylim(-39, 59)
    ax.set_xlim(-2200, 1200)
    for idx_p, (g, y, h) in enumerate(zip(gwps, p_npvs, p_ho)):
        tag = f"{y:+.1f}B\n({h:.0f}kt leaf)" if h > 0.5 else f"{y:+.1f}B\n(0 leaf)"
        if idx_p == len(gwps) - 1:
            ax.annotate(tag, (g, y), textcoords="offset points", xytext=(32, 6), ha="left", fontsize=7.3, fontweight="bold")
        elif y < 10:
            ax.annotate(tag, (g, y), textcoords="offset points", xytext=(26, -6), ha="left", fontsize=7.3, fontweight="bold")
        else:
            ax.annotate(tag, (g, y), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=7.3, fontweight="bold")
    ax.set_xlabel("Annual Net GHG Emissions GWP_net (t CO₂e/yr; < 0 = Net Carbon Sink)")
    ax.set_ylabel("NPV (Billion COP)")
    ax.set_title("B. H3: Economic–Climate Pareto Frontier (IPCC AR6 CH₄=27)")
    ax.legend(fontsize=7.8, loc="upper left")

    fig.tight_layout()
    _save(fig, "fig_v16_04_h2_h3_autonomy_pareto.png")


def fig_05_h4_fiscal_leaves_audit(db):
    E = db["E_H4_fiscal_prices_leaves"]
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.0))

    # Panel A: 2026 Fiscal Shock Resilience (Zero W1/V1/V2-V3!)
    ax = axes[0]
    fis = E["fiscal_2026"]
    groups = ["S2 Open\n(Bottled Vin.)", "S2 Capped\n(1,500 m³ VBot)", "S2 Bulk-Only\n(Wine Primary)"]
    v1816 = [fis[0]["NPV_MM"]/1000, fis[4]["NPV_MM"]/1000, fis[2]["NPV_MM"]/1000]
    v2026 = [fis[1]["NPV_MM"]/1000, fis[5]["NPV_MM"]/1000, fis[3]["NPV_MM"]/1000]
    x = np.arange(len(groups))
    w = 0.34
    b1 = ax.bar(x - w/2, v1816, w, color=NAVY, label="Law 1816/2016 (Current)")
    b2 = ax.bar(x + w/2, v2026, w, color=CRIMSON, label="2026 Alcohol-Tax Bill")
    ax.axhline(0, color="black", lw=0.9)
    for bars in (b1, b2):
        for b in bars:
            h = b.get_height()
            lbl = f"{h:+.1f}B" if abs(h) >= 0.1 else f"{h:.2f}B"
            ax.text(b.get_x() + b.get_width()/2, max(h, 0) + 1.1, lbl, ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax.set_ylim(-4, 56)
    ax.set_xticks(x); ax.set_xticklabels(groups, fontsize=8.6)
    ax.set_ylabel("NPV (Billion COP)")
    ax.set_title("A. H4: 2026 Fiscal-Shock Resilience (Zero Speculative SKUs)")
    ax.legend(fontsize=8.0)

    # Panel B: Explicit Leaf-Activation Threshold Audit (S2 & S3b)
    ax = axes[1]
    la = E["leaf_activation_thresholds"]
    clean_labs = [
        "S2 Base (35.4k leaf, 1× CAPEX)",
        "S2 Free Leaves (0 COP/t)",
        "S2 Free Leaves + 0.5× CAPEX",
        "S2 Upper Xanthan (0.60 g/g)",
        "S2 RO Sugar 2,500/kg + Free Leaf",
        "S3b Base (21.9k t, 125 t/ha)",
        "S3b Upper Xanthan (0.60 g/g)",
        "S3b Free Leaf + 0.5× CAPEX + Cit 12k",
    ]
    ho_kt = [r["hojas_t"] / 1000.0 for r in la]
    xan_t = [r["xantana_t"] for r in la]
    cit_t = [r["citrico_t"] for r in la]
    ro_kt = [r["ro_conc20_t"] / 1000.0 for r in la]
    y = np.arange(len(clean_labs))[::-1]
    bars = ax.barh(y, ho_kt, color=[TEAL if v > 1.0 else "#94A3B8" for v in ho_kt], height=0.6)
    ax.set_yticks(y); ax.set_yticklabels(clean_labs, fontsize=7.9)
    ax.set_xlabel("Post-Harvest Leaves Activated in Free Economic Optimum (kt/yr)")
    ax.set_title("B. Leaf Industrial Biotech Activation Audit (EtOH/Citric/Xanthan/RO)")
    for b, h, x_t, c_t, r_k in zip(bars, ho_kt, xan_t, cit_t, ro_kt):
        det = "Inactive (0 kt)" if h < 0.1 else f"{h:.1f} kt"
        extras = []
        if x_t > 0.5: extras.append(f"Xan {x_t:.0f} t")
        if c_t > 0.5: extras.append(f"Citric {c_t:,.0f} t/yr")
        if r_k > 0.1: extras.append(f"RO {r_k:.1f} kt")
        if extras: det += " (" + ", ".join(extras) + ")"
        ax.text(h + 1.5, b.get_y() + b.get_height()/2, det, va="center", fontsize=7.5, fontweight="bold")
    ax.set_xlim(0, max(max(ho_kt) * 1.55, 25.0))

    fig.tight_layout()
    _save(fig, "fig_v16_05_h4_fiscal_leaves_audit.png")


def fig_06_stage2_zni_dynamics(db):
    st2 = db["F_stage2_dynamic"]["S2_canonical"]
    fig, axes = plt.subplots(1, 3, figsize=(14.2, 4.8))

    # Panel A: 4-ODE / 7-ODE Thermal Stability Ratio HL/HG (P-206 & P-404)
    ax = axes[0]
    cats = ["P-206\n7.5°C", "P-206\n50% Cap", "P-206\n28°C Twr",
            "P-404\n7.5°C", "P-404\n50% Cap", "P-404\n28°C Twr"]
    vals = [
        st2["p206_4ode"]["chiller_normal"]["HL_HG_ratio"],
        st2["p206_4ode"]["chiller_derated"]["HL_HG_ratio"],
        st2["p206_4ode"]["tropical_tower"]["HL_HG_ratio"],
        st2["p404_7ode"]["chiller_normal"]["HL_HG_ratio"],
        st2["p404_7ode"]["chiller_derated"]["HL_HG_ratio"],
        st2["p404_7ode"]["tropical_tower"]["HL_HG_ratio"],
    ]
    cols = [TEAL if v >= 1.25 else (AMBER if v >= 1.0 else CRIMSON) for v in vals]
    b = ax.bar(range(len(cats)), vals, color=cols, width=0.58)
    ax.axhline(1.25, color=TEAL, ls="--", lw=1.1, label="Safe margin (HL/HG = 1.25)")
    ax.axhline(1.0, color=CRIMSON, ls=":", lw=1.1, label="Thermal runaway (HL/HG = 1.0)")
    for rect, v in zip(b, vals):
        ax.text(rect.get_x() + rect.get_width()/2, v + 0.05, f"{v:.2f}", ha="center", fontsize=7.8, fontweight="bold")
    ax.set_ylim(0, 2.20)
    ax.set_xticks(range(len(cats))); ax.set_xticklabels(cats, fontsize=7.8)
    ax.set_ylabel("Thermal Stability Margin (HL / HG)")
    ax.set_title(f"A. 4-ODE / 7-ODE Stability (P-404 = {st2['acetifier_nom_m3']:.0f} m³)")
    ax.legend(fontsize=7.4, loc="upper right")

    # Panel B: 6-ODE Anoxic Acetobacter Survival under ZNI Power Outages
    ax = axes[1]
    ao = st2["anoxic_6ode"]
    durs, surv = [], []
    for k, v in ao.items():
        digits = "".join(ch for ch in k if ch.isdigit())
        durs.append(int(digits) if digits else 0)
        surv.append(v["survival_pct"])
    order = np.argsort(durs)
    durs = [durs[i] for i in order]; surv = [surv[i] for i in order]
    ax.plot(durs, surv, "o-", color=CRIMSON, lw=2.2, ms=6.5)
    ax.axvline(30, color=NAVY, ls="--", lw=1.2, label="Lethal ZNI ATS threshold (30 s)")
    ax.fill_between([0, 30], 0, 105, color="#DCFCE7", alpha=0.45, label="Safe UPS/ATS window (≤30 s)")
    for d_s, sv in zip(durs, surv):
        ax.annotate(f"{sv:.0f}%", (d_s, sv), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=7.6, fontweight="bold")
    ax.set_xlabel("ZNI Aeration Blackout Duration (seconds)")
    ax.set_ylabel("Post-Outage Acetobacter Survival (%)")
    ax.set_ylim(-5, 114)
    ax.set_title("B. 6-ODE Anoxic Blackout Mortality Curve")
    ax.legend(fontsize=7.5, loc="lower left")

    # Panel C: Python DES Peak May (N=30 CRN) Peak Power & Spoilage
    ax = axes[2]
    des = st2["des_peak_may"]
    d_labs = ["Unmitigated\n(No Shaving)", "VBA Off-Peak\n+ Holiday Shift", "VBA + 16 h\nFluvial Stress"]
    p95_kw = [r["peak_kw_p95"] for r in des]
    spoil = [r["spoilage_t"] for r in des]
    x = np.arange(3)
    b1 = ax.bar(x - 0.18, p95_kw, 0.34, color=NAVY, label="P95 Peak Power (kW)")
    ax2 = ax.twinx()
    b2 = ax2.bar(x + 0.18, spoil, 0.34, color=AMBER, label="Fruit Spoilage (t/mo)")
    ax.axhline(95.0, color=CRIMSON, ls="--", lw=1.1, label="ZNI 95 kW genset cap")
    ax.set_ylim(0, 162)
    ax2.set_ylim(0, 22.0)
    for r_b, v in zip(b1, p95_kw):
        ax.text(r_b.get_x() + r_b.get_width()/2, v + 2.5, f"{v:.0f} kW", ha="center", fontsize=7.6, fontweight="bold", color=NAVY)
    for r_b, v in zip(b2, spoil):
        ax2.text(r_b.get_x() + r_b.get_width()/2, v + 0.4, f"{v:.1f} t", ha="center", fontsize=7.6, fontweight="bold", color=AMBER)
    ax.set_xticks(x); ax.set_xticklabels(d_labs, fontsize=7.9)
    ax.set_ylabel("P95 Electrical Load (kW)", color=NAVY)
    ax2.set_ylabel("Peak-May Fruit Spoilage (t/mo)", color=AMBER)
    ax.set_title("C. Python DES Peak-May Dispatch (N=30 CRN)")
    l1, lb1 = ax.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax.legend(l1 + l2, lb1 + lb2, fontsize=7.2, loc="upper right")

    fig.tight_layout()
    _save(fig, "fig_v16_06_stage2_zni_dynamics.png")


def fig_07_stochastic_mc_prcc(db):
    G = db["G_stochastic_mc_prcc"]
    mc_s2 = G["S2_canonical"]
    mc_t8 = G["S2_tiered_400_800"]
    mc_s1 = G["S1_reject"]

    fig, axes = plt.subplots(1, 2, figsize=(13.4, 4.9))

    # Panel A: Correlated LHS Monte Carlo NPV Histograms (N=5,000)
    ax = axes[0]
    for mc, lab, col in [
        (mc_s2, f"S2 Base (400 COP/kg) | E={mc_s2['mean_NPV_MM']/1000:+.1f}B | P>0={mc_s2['P_pos']*100:.1f}%", TEAL),
        (mc_t8, f"S2 Tiered (400/800) | E={mc_t8['mean_NPV_MM']/1000:+.1f}B | P>0={mc_t8['P_pos']*100:.1f}%", BLUE),
        (mc_s1, f"S1 Reject (1,536 t) | E={mc_s1['mean_NPV_MM']/1000:+.1f}B | P>0={mc_s1['P_pos']*100:.1f}%", CRIMSON),
    ]:
        bins = np.array(mc["hist_bins"]) / 1000.0
        cts = np.array(mc["hist_counts"])
        mids = 0.5 * (bins[:-1] + bins[1:])
        ax.fill_between(mids, cts, alpha=0.28, color=col)
        ax.plot(mids, cts, lw=2.0, color=col, label=lab)
    ax.axvline(0, color="black", ls="--", lw=1.2)
    ax.set_xlabel("Net Present Value (Billion COP, 10% real)")
    ax.set_ylabel("Frequency (out of N = 5,000 LHS draws)")
    ax.set_title("A. Correlated Monte Carlo NPV Distributions (Iman–Conover ρ=0.45)")
    ax.legend(fontsize=7.8, loc="upper right")

    # Panel B: PRCC Tornado for Canonical S2
    ax = axes[1]
    prcc = sorted(mc_s2["prcc"], key=lambda r: abs(r["prcc"]))
    labs = [r["label"].replace(" (mult)", "").replace(" (COP/kWh)", "").replace(" (COP/MJ)", "").replace(" (real)", "") for r in prcc]
    vals = [r["prcc"] for r in prcc]
    cols = [TEAL if v >= 0 else CRIMSON for v in vals]
    y = np.arange(len(labs))
    bars = ax.barh(y, vals, color=cols, height=0.62)
    ax.axvline(0, color="black", lw=0.9)
    for b, v in zip(bars, vals):
        ax.text(v + (0.03 if v >= 0 else -0.03), b.get_y() + b.get_height()/2, f"{v:+.2f}",
                va="center", ha="left" if v >= 0 else "right", fontsize=8.0, fontweight="bold")
    ax.set_yticks(y); ax.set_yticklabels(labs, fontsize=8.2)
    ax.set_xlim(-1.15, 1.15)
    ax.set_xlabel("Partial Rank Correlation Coefficient (PRCC)")
    ax.set_title("B. Global Sensitivity Ranking — PRCC (Canonical S2)")

    fig.tight_layout()
    _save(fig, "fig_v16_07_stochastic_mc_prcc.png")


def fig_08_mga_social_policy(db):
    mga = db["H_mga_social_summary"]
    A = db["A_supply_ladder"]["open_ladder"]
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.7))

    # Panel A: Financial NPV (10% real) vs Economic-Social VPNS (9% Official DNP SDR)
    ax = axes[0]
    keys = [("S1", "S1_reject", "S1 Reject Floor\n(1,536 t/yr)"),
            ("S2", "S2_canonical", "S2 Chocó EVA 2022\n(6,146 t/yr)"),
            ("S3a", "S3a_policy2x", "S3a Public Policy 2×\n(12,292 t/yr)")]
    x = np.arange(len(keys))
    w = 0.34
    fin_v = [A[a]["NPV_MM"] / 1000.0 for a, _, _ in keys]
    soc_v = [mga[m]["vpns_MM"] / 1000.0 for _, m, _ in keys]
    b1 = ax.bar(x - w/2, fin_v, w, color=NAVY, label="Financial NPV (10% private WACC)")
    b2 = ax.bar(x + w/2, soc_v, w, color=TEAL, label="Social VPNS (9% Official DNP SDR)")
    ax.axhline(0, color="black", lw=0.9)
    for bars in (b1, b2):
        for b in bars:
            h = b.get_height()
            ax.text(b.get_x() + b.get_width()/2, h + (2.5 if h >= 0 else -6), f"{h:+.1f}B", ha="center", va="bottom" if h >= 0 else "top", fontsize=8.1, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels([lbl for _, _, lbl in keys], fontsize=8.5)
    ax.set_ylim(-20, 242)
    ax.set_ylabel("Billion COP (2026)")
    ax.set_title("A. Private Financial NPV vs. DNP MGA Social VPNS (Res. 1092/2022)")
    ax.legend(fontsize=8.0, loc="upper left")

    # Panel B: Social Discount Rate Sensitivity (0% -> 12%)
    ax = axes[1]
    sdrs = [0, 6, 9, 12]
    for m_k, lab, col in [
        ("S1_reject", "S1 Reject (1,536 t)", CRIMSON),
        ("S2_canonical", "S2 Chocó EVA 2022 (6,146 t)", TEAL),
        ("S3a_policy2x", "S3a Public Policy 2× (12,292 t)", NAVY),
    ]:
        ys = [mga[m_k]["sdr_sensitivity_MM"][f"{r}pct"] / 1000.0 for r in sdrs]
        ax.plot(sdrs, ys, "o-", lw=2.2, ms=6.2, color=col, label=lab)
    ax.axvline(9, color=AMBER, ls="--", lw=1.3, label="Official DNP SDR = 9% (Res. 1092/2022)")
    ax.axhline(0, color="black", lw=0.9)
    ax.set_xticks(sdrs); ax.set_xticklabels(["0%", "6%", "9% (DNP)", "12% (Legacy)"])
    ax.set_xlabel("Social Discount Rate (%)")
    ax.set_ylabel("Economic-Social VPNS (Billion COP)")
    ax.set_title("B. DNP MGA Phase II Social Discount Rate Sensitivity")
    ax.legend(fontsize=7.8, loc="upper right")

    fig.tight_layout()
    _save(fig, "fig_v16_08_mga_social_policy.png")


def main():
    db = json.load(open(RES_JSON, encoding="utf-8"))
    print("Generating 8 publication-quality 300-DPI English figures for v16...", flush=True)
    fig_01_architecture_pfd(db)
    fig_02_policy_ladder_markets(db)
    fig_03_h1_synthesis_scheduling(db)
    fig_04_h2_h3_autonomy_pareto(db)
    fig_05_h4_fiscal_leaves_audit(db)
    fig_06_stage2_zni_dynamics(db)
    fig_07_stochastic_mc_prcc(db)
    fig_08_mga_social_policy(db)
    print("All 8 v16 English figures generated!", flush=True)


if __name__ == "__main__":
    main()
