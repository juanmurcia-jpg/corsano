"""
generar_figuras_v15_en.py — Publication-Grade English Figures for Unified Thesis v3 (v15)
==========================================================================================
Reads results/v15/cifras_v15.json and generates 8 high-resolution (300 DPI) English figures
under modelos_pina/figs/en/fig_v15_*.png for embedding into Tesis_v3_Unificada_EN.docx.
"""
import json
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
RES_JSON = os.path.join(PARENT, "results", "v15", "cifras_v15.json")
FIG_DIR = os.path.join(PARENT, "figs", "en")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "figure.facecolor": "white",
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

PAL = {
    "navy": "#1B365D",
    "teal": "#008080",
    "amber": "#D97706",
    "crimson": "#B91C1C",
    "forest": "#15803D",
    "slate": "#475569",
    "sky": "#0284C7",
    "purple": "#6D28D9",
    "light": "#F1F5F9",
}


def _save(fig, name):
    path = os.path.join(FIG_DIR, name)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved {path}", flush=True)


def fig_01_architecture_pfd(db):
    """Unified Two-Stage Closed-Loop Architecture & Whole-Plant Pineapple Biorefinery Superstructure."""
    sol = db["A_core"]["central_v15"]
    st2 = db["H_stage2_dynamic"]["central_v15"]
    pr = sol["products"]
    ce2 = st2["certified_e2_tea"]

    fig, ax = plt.subplots(figsize=(13.5, 6.8))
    ax.set_xlim(0, 100); ax.set_ylim(0, 56); ax.axis("off")

    def box(x, y, w, h, title, body, fc, ec, tc="white"):
        rect = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.5,rounding_size=1.1",
                                       facecolor=fc, edgecolor=ec, linewidth=1.6)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.45, title, ha="center", va="top", fontsize=8.4, fontweight="bold", color=tc)
        ax.text(x + w / 2, y + (h - 2.3) / 2, body, ha="center", va="center", fontsize=7.2, color=tc, linespacing=1.22)

    def arrow(x1, y1, x2, y2, col=PAL["slate"], lw=1.6, style="->"):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle=style, color=col, lw=lw, shrinkA=2, shrinkB=2))

    # Stage 1 banner
    ax.add_patch(mpatches.Rectangle((1, 18), 98, 35, facecolor="#F8FAFC", edgecolor=PAL["navy"], lw=1.2, ls="--"))
    ax.text(2.2, 51.3, "STAGE 1: WHOLE-PLANT CONTINUOUS-TIME SEASONAL MILP + EXACT BURK TEA RECONCILIATION (0.00% GAP)",
            fontsize=9.2, fontweight="bold", color=PAL["navy"])

    # Feedstock
    box(2.5, 31, 17, 17, "WHOLE-PLANT FEED",
        f"Rejected Fruit:\n{pr['fruta_t']:,.0f} t/yr (cap 6,146)\n45/30/10/15% split\n\nPost-Harvest Leaves:\n{pr['hojas_t']:,.0f} t/yr (cap 32,469)\n20.7 kg EtOH/t juice",
        PAL["navy"], PAL["navy"])

    # Core Front-end & Fractions
    box(23.5, 39, 17, 9.5, "PULP -> WINERY",
        f"Press + Flotation + SO2\nP-206 ({sol['sizes']['Bodega']})\nMust: {pr['mosto_m3']:,.0f} m3/yr\n30 C | Chiller 7.5 C",
        PAL["sky"], PAL["navy"])
    box(23.5, 28, 17, 9.5, "PEEL & LEAF JUICE",
        f"Leaf Press ({sol['sizes']['Extractora hojas']})\nP-401 ({sol['sizes']['Bodega cáscara']})\nP-404 ({sol['sizes']['Acetificador']})\nBase 5% Vin: {pr['vinagre_base_m3']:,.0f} m3/yr",
        PAL["teal"], PAL["navy"])
    box(23.5, 19.5, 17, 7.2, "PEEL CAKE & CROWNS",
        f"Dryer ({sol['sizes']['Secador']})\nFlour: {pr['harina_prod_t']:.1f} t/yr\nOption B: Carr+SD/Lyo\nPinch HEN + Boiler",
        PAL["forest"], PAL["navy"])

    # Specialty & Market Products
    box(45, 39, 24, 9.5, "WINE PORTFOLIO (LAW 1816)",
        f"Classic 8.33%: {pr['vino_bot_m3']:.0f} m3 ({pr['botellas_clasico']/1e3:.0f}k bot)\nFull Excise (NO BiB loophole)\nW1 (<0.5%, exploratory): {pr['w1_out_m3']:.0f} m3\n(activates under 2026 Fiscal Shock)",
        "#EFF6FF", PAL["sky"], tc=PAL["navy"])
    box(45, 28, 24, 9.5, "VINEGAR & EXPLORATORY SPEC.",
        f"Bulk 5% Vinegar: {pr['vinagre_granel_m3']:,.0f} m3/yr\nV1 Balsamic Glaze (4.00%): {pr['v1_out_m3']:,.0f} m3/yr\nV2/V3 FSC Oak + Fiber: {pr['v23_out_m3']:,.0f} m3/yr\nCoupled: y_V23 <= y_Dryer (-{pr['harina_a_v23_t']:.1f} t flour)",
        "#F0FDFA", PAL["teal"], tc=PAL["navy"])
    box(45, 19.5, 24, 7.2, "FLOUR & ENERGY / LCA",
        f"Dietary Flour Sold: {pr['harina_vendida_t']:.1f} t/yr\nNet Elec: {pr['elec_net_kWh']/1e3:.0f} MWh | LPG: {pr['heat_glp_MJ']/1e3:.0f} GJ\nNet GWP: {pr['gwp_net_t']:,.0f} t CO2e/yr",
        "#F0FDF4", PAL["forest"], tc=PAL["navy"])

    # Economic output Stage 1
    ns_tea = db["A_core"]["central_no_spec"]["tea"]
    box(73.5, 26, 23.5, 21, "STAGE 1 RESULTS",
        f"FCI_MILP = FCI_TEA (0.00% gap)\n\nBase Case (No Spec.):\nFCI: {ns_tea['FCI_MM']:,.0f} | NPV: {ns_tea['NPV_MM']:,.0f} MM\nMIRR: {ns_tea['MIRR_pct']:.2f}%\n\nExploratory Spec. Scenario:\nFCI: {ce2['FCI_E1_MM']:,.0f} | NPV: {ce2['NPV_E1_MM']:,.0f} MM",
        PAL["amber"], "#92400E", tc="white")

    # Stage 2 banner
    ax.add_patch(mpatches.Rectangle((1, 1.5), 98, 14.5, facecolor="#FEF2F2", edgecolor=PAL["crimson"], lw=1.4))
    ax.text(2.2, 14.3, "STAGE 2: DYNAMIC ZNI OPERABILITY FEEDBACK (4/7/6-ODE + PYTHON DES) -> UPGRADES & SPOILAGE BACK INTO TEA",
            fontsize=9.0, fontweight="bold", color=PAL["crimson"])

    box(3, 3, 21, 9.8, "4-ODE & 7-ODE THERMAL",
        f"P-206 & P-404 ({st2['acetifier_nom_m3']:.0f} m3)\nChiller 7.5 C: HL/HG={st2['p404_7ode']['chiller_normal']['HL_HG_ratio']:.2f} (OK)\nTower 28 C: FAILS (>33.5 C)\nI2f 17 C Refuted",
        "white", PAL["crimson"], tc=PAL["navy"])
    box(26.5, 3, 21, 9.8, "6-ODE ANOXIC SENSITIVITY",
        f"Acetobacter O2 depletion\n5 s Genset/UPS: {st2['anoxic_6ode']['genset_5s']['survival_pct']:.0f}% surv.\n45 s Outage: {st2['anoxic_6ode']['blackout_45s']['survival_pct']:.1f}% (FAIL)\nTarget ATS <= 30 s",
        "white", PAL["crimson"], tc=PAL["navy"])
    box(50, 3, 21, 9.8, "PYTHON DES (N=30 CRN)",
        f"Peak May + 7-d warm-up\nOff-Peak P95: {st2['des_peak_may'][1]['peak_kw_p95']:.1f} kW\nSpoilage: {st2['des_peak_may'][1]['spoilage_t']:.1f} t\n16 h Fluvial: {st2['des_peak_may'][2]['spoilage_t']:.1f} t",
        "white", PAL["crimson"], tc=PAL["navy"])
    box(73.5, 3, 23.5, 9.8, "STAGE-2 ADJUSTED TEA",
        f"Delta FCI: +{st2['stage2_upgrades']['d_fci_total_MM']:.0f} MM -> {ce2['FCI_E2_MM']:,.0f} MM\nExpl. NPV (S2): {ce2['NPV_E2_MM']:,.0f} MM\nExpl. MIRR (S2): {ce2['MIRR_E2_pct']:.2f}%\nFluvial 16h: {ce2['NPV_E2_fluvial16h_MM']:,.0f} MM",
        PAL["crimson"], "#7F1D1D", tc="white")

    # Arrows
    for yy in (43.5, 32.5, 23.0):
        arrow(19.6, 39.5 if yy > 35 else (35.0 if yy > 27 else 32.0), 23.3, yy)
        arrow(40.6, yy, 44.8, yy)
        arrow(69.1, yy, 73.3, 36.5)
    # Closed-loop arrows Stage 1 <-> Stage 2
    arrow(85.2, 25.8, 85.2, 13.0, col=PAL["crimson"], lw=2.2)
    arrow(24.2, 7.9, 26.3, 7.9, col=PAL["crimson"], lw=1.6)
    arrow(47.7, 7.9, 49.8, 7.9, col=PAL["crimson"], lw=1.6)
    arrow(71.2, 7.9, 73.3, 7.9, col=PAL["crimson"], lw=1.6)

    ax.set_title("Figure 3.8. Two-Stage Biorefinery Architecture (MILP Stage 1 Coupled to Stage-2 Dynamic ZNI Operability & Burk TEA)",
                 fontsize=11.5, fontweight="bold", pad=6, color=PAL["navy"])
    _save(fig, "fig_v15_01_architecture_pfd.png")


def fig_02_fiscal_shield(db):
    """5 Colombian Fiscal Regimes (NO BiB Exemption): NPV Comparison & Endogenous W1 Phase Transition."""
    rows = db["C_fiscal"]
    labs = ["Law 1816\n(Current)", "Spec. x3\n(729; 20%)", "D.1474\n(5% VAT)", "D.1474\n(19% VAT)", "2026 Bill\n(750; 35%; 19%)"]
    npv_opt = [r["v15_opt"]["NPV_MM"] / 1000.0 for r in rows]
    npv_fix = [r["v15_fixed"]["NPV_MM"] / 1000.0 for r in rows]
    npv_ns = [r["no_spec_opt"]["NPV_MM"] / 1000.0 for r in rows]
    w_bot = [r["v15_opt"]["vino_bot_m3"] for r in rows]
    w_bib = [r["v15_opt"]["vino_bib_m3"] for r in rows]
    w1_out = [r["v15_opt"]["w1_out_m3"] for r in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.8))
    x = np.arange(len(labs)); w = 0.26
    b1 = ax1.bar(x - w, npv_opt, w, label="v15 Re-optimized (W1+V1+V2/V3)", color=PAL["teal"])
    b2 = ax1.bar(x, npv_fix, w, label="v15 Fixed Central (dispatch only)", color=PAL["sky"])
    b3 = ax1.bar(x + w, npv_ns, w, label="No-Specialties Baseline (v12-v14)", color=PAL["slate"])
    ax1.axhline(0, color="black", lw=1.0)
    for bars in (b1, b3):
        for bar in bars:
            v = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, v + (0.6 if v >= 0 else -1.8),
                     f"{v:.1f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=7.8, fontweight="bold")
    ax1.set_xticks(x); ax1.set_xticklabels(labs, fontsize=8.5)
    ax1.set_ylabel("Net Present Value (Billion COP 2026)")
    ax1.set_title("(A) NPV Across 5 Colombian Fiscal Regimes (NO BiB Tax Loophole)")
    ax1.legend(fontsize=8.0, loc="lower left")

    ax2.bar(x, w_bot, 0.52, label="Classic Wine 8.33% (Bottled, taxed)", color=PAL["navy"])
    ax2.bar(x, w_bib, 0.52, bottom=w_bot, label="Bag-in-Box 8.33% (Fully taxed)", color=PAL["amber"])
    ax2.bar(x, w1_out, 0.52, bottom=np.array(w_bot) + np.array(w_bib),
            label="W1 Dealcoholized <0.5% (Excise-Exempt)", color=PAL["forest"])
    for i in range(len(labs)):
        if w1_out[i] > 5:
            ax2.text(i, w_bot[i] + w_bib[i] + w1_out[i] / 2, f"W1\n{w1_out[i]:.0f} m3",
                     ha="center", va="center", color="white", fontsize=8.0, fontweight="bold")
        if w_bot[i] > 30:
            ax2.text(i, w_bot[i] / 2, f"{w_bot[i]:.0f} m3", ha="center", va="center", color="white", fontsize=8.0)
    ax2.set_xticks(x); ax2.set_xticklabels(labs, fontsize=8.5)
    ax2.set_ylabel("Optimal Wine Portfolio Output (m3/yr)")
    ax2.set_title("(B) Endogenous Wine Portfolio Phase Transition Under Fiscal Shock")
    ax2.legend(fontsize=8.0, loc="upper right")

    fig.suptitle("Figure 2. Colombian Fiscal Shock Resilience (Law 1816/2016 to 2026 Bill, Legal Excise Enforcement)",
                 fontsize=11.0, fontweight="bold", y=1.02)
    _save(fig, "fig_v15_02_fiscal_shield.png")


def fig_03_leaves_and_h4(db):
    """Panel A: Leaf-Juice Yield Sensitivity (6.5-20.7 kg/t); Panel B: H4 Demand Map in Full TEA NPV."""
    rows_b = db["B_leaves"]
    ylds = sorted(set(r["leaf_etoh_kg_t"] for r in rows_b))
    npv_sp = [next(r["NPV_MM"] / 1000.0 for r in rows_b if r["leaf_etoh_kg_t"] == y and r["mode"] == "with_spec") for y in ylds]
    npv_ns = [next(r["NPV_MM"] / 1000.0 for r in rows_b if r["leaf_etoh_kg_t"] == y and r["mode"] == "no_spec") for y in ylds]
    pan_sp = [next(r["panela_t"] for r in rows_b if r["leaf_etoh_kg_t"] == y and r["mode"] == "with_spec") for y in ylds]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.8))
    ax1.plot(ylds, npv_sp, "o-", color=PAL["teal"], lw=2.4, ms=7, label="v15 With Specialties (W1+V1+V2/V3)")
    ax1.plot(ylds, npv_ns, "s--", color=PAL["navy"], lw=2.0, ms=6, label="Baseline Without Specialties")
    ax1.axvline(20.7, color=PAL["forest"], ls=":", lw=1.4, label="Canonical Basis (20.7 kg/t, K. marxianus)")
    ax1.axvline(11.1, color=PAL["amber"], ls=":", lw=1.2, label="v12 Conservative Ref. (11.1 kg/t)")
    for y, v in zip(ylds, npv_sp):
        ax1.annotate(f"{v:.1f} B", (y, v), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8.2, fontweight="bold", color=PAL["teal"])
    for y, v in zip(ylds, npv_ns):
        ax1.annotate(f"{v:.1f} B", (y, v), textcoords="offset points", xytext=(0, -13), ha="center", fontsize=8.0, color=PAL["navy"])
    ax1.set_xlabel("Leaf-Juice Ethanol Yield (kg EtOH / t leaf juice)")
    ax1.set_ylabel("Full TEA NPV (Billion COP 2026)")
    ax1.set_title("(A) Leaf-Juice Ethanol Yield Sensitivity (WP2 Experimental Domain)")
    ax1.legend(fontsize=7.8, loc="center left")

    # H4 Heatmap (wine x vinegar at 30% specialty cap)
    rows_e = [r for r in db["E_H4_demand_map"] if abs(r["spec_share"] - 0.30) < 1e-4]
    wines = sorted(set(r["wine_bottles"] for r in rows_e))
    vins = sorted(set(r["vin_m3"] for r in rows_e))
    mat = np.zeros((len(vins), len(wines)))
    for i, vm in enumerate(vins):
        for j, wb in enumerate(wines):
            r = next(x for x in rows_e if x["wine_bottles"] == wb and x["vin_m3"] == vm)
            mat[i, j] = r["NPV_MM"] / 1000.0
    im = ax2.imshow(mat, cmap="RdYlGn", aspect="auto", origin="lower")
    ax2.set_xticks(range(len(wines))); ax2.set_xticklabels([f"{w/1e6:.2f}M" for w in wines])
    ax2.set_yticks(range(len(vins))); ax2.set_yticklabels([f"{v:,.0f}" for v in vins])
    ax2.set_xlabel("Annual Wine Market Demand Cap (bottles of 750 mL)")
    ax2.set_ylabel("Annual Vinegar Market Demand Cap (m3/yr)")
    ax2.set_title("(B) H4 Market Demand Frontier in Full TEA NPV (Billion COP, 30% Spec.)")
    for i in range(len(vins)):
        for j in range(len(wines)):
            v = mat[i, j]
            ax2.text(j, i, f"{v:+.1f} B", ha="center", va="center",
                     color="white" if (v < 5 or v > 55) else "black", fontsize=8.5, fontweight="bold")
    plt.colorbar(im, ax=ax2, label="Full TEA NPV (Billion COP)")

    fig.suptitle("Figure 3. Whole-Plant Leaf Yield Sensitivity and H4 Market-Demand NPV Frontier (TRM 4,150)",
                 fontsize=11.0, fontweight="bold", y=1.02)
    _save(fig, "fig_v15_03_leaves_and_h4.png")


def fig_04_h2_h3_lca(db):
    """Panel A: H2 Fossil Autonomy Sweep + CHP Ref; Panel B: H3 Net GWP Pareto & Anatomy."""
    sw = [r for r in db["F_H2_autonomy"]["sweep"] if r["feasible"]]
    chp_ref = db["F_H2_autonomy"]["ms_chp_biomass_only_ref"]
    par = db["G_H3_pareto_lca"]["pareto"]
    anat = db["G_H3_pareto_lca"]["anatomy_central_v15"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.5, 4.6))
    # Panel A: H2
    cuts = [r["fossil_cut_pct"] for r in sw]
    npvs = [r["NPV_MM"] / 1000.0 for r in sw]
    fcis = [r["FCI_MM"] / 1000.0 for r in sw]
    ax1.plot(cuts, npvs, "o-", color=PAL["teal"], lw=2.3, ms=7, label="Full TEA NPV (B COP)")
    ax1_r = ax1.twinx()
    ax1_r.plot(cuts, fcis, "s--", color=PAL["amber"], lw=1.8, ms=6, label="FCI (B COP)")
    ax1_r.spines["top"].set_visible(False)
    ax1.axvline(chp_ref["E_cov_pct"], color=PAL["crimson"], ls=":", lw=1.4)
    ax1.text(chp_ref["E_cov_pct"] + 2, min(npvs) + 0.5, f"M1-M11 CHP\nelec. ceiling\n({chp_ref['E_cov_pct']:.0f}%)",
             fontsize=7.5, color=PAL["crimson"])
    ax1.set_xlabel("Fossil Energy Reduction Target (%)")
    ax1.set_ylabel("NPV (Billion COP)", color=PAL["teal"])
    ax1_r.set_ylabel("FCI (Billion COP)", color=PAL["amber"])
    ax1.set_title("(A) H2 Fossil Autonomy Sweep")

    # Panel B: H3 Pareto Front
    gx = [r["gwp_net_t"] for r in par]
    my = [r["NPV_MM"] / 1000.0 for r in par]
    ax2.plot(gx, my, "o-", color=PAL["navy"], lw=2.3, ms=7, label="Pareto Frontier (v15)")
    mcda = db["G_H3_pareto_lca"].get("mcda_w05")
    if mcda:
        ax2.scatter([mcda["gwp_net_t"]], [mcda["NPV_MM"] / 1000.0], s=130, marker="*", color=PAL["crimson"],
                    zorder=5, label=f"MCDA Compromise (w=0.5)")
    ax2.axvline(0, color=PAL["forest"], ls="--", lw=1.3, label="Net-Zero GWP Threshold")
    ax2.set_xlabel("Net Annual GWP vs. Field Decomposition (t CO2e/yr)")
    ax2.set_ylabel("Full TEA NPV (Billion COP)")
    ax2.set_title("(B) H3 Economic-Climate Pareto Front")
    ax2.legend(fontsize=7.6, loc="lower right")

    # Panel C: Net-Zero Anatomy Breakdown
    cats = ["Diesel\nElec.", "LPG\nHeat", "Glass\nBottles", "Spec.\nPack/Ing", "Panela &\nTransp.", "Avoided\nDecomp.", "NET\nGWP"]
    vals = [anat["diesel_elec_t"], anat["lpg_heat_t"], anat["wine_bottles_t"],
            anat["specialties_pack_t"], anat["panela_t"] + anat["transport_t"] + anat["compost_ptar_other_t"],
            anat["avoided_decomp_credit_t"], anat["net_gwp_t"]]
    cols = [PAL["slate"], PAL["amber"], PAL["sky"], PAL["purple"], "#64748B", PAL["forest"],
            PAL["crimson"] if anat["net_gwp_t"] > 0 else PAL["teal"]]
    ax3.bar(range(len(cats)), vals, color=cols, edgecolor="black", lw=0.5)
    ax3.axhline(0, color="black", lw=1.0)
    for i, v in enumerate(vals):
        ax3.text(i, v + (35 if v >= 0 else -110), f"{v:+.0f}", ha="center", fontsize=7.6, fontweight="bold")
    ax3.set_xticks(range(len(cats))); ax3.set_xticklabels(cats, fontsize=7.6)
    ax3.set_ylabel("Annual Emissions / Credit (t CO2e/yr)")
    ax3.set_title("(C) Net-Zero LCA Anatomy (Central v15)")

    fig.suptitle("Figure 4. Energy Autonomy (H2), Economic-Climate Pareto Frontier (H3), and LCA Carbon Anatomy",
                 fontsize=11.0, fontweight="bold", y=1.02)
    _save(fig, "fig_v15_04_h2_h3_lca.png")


def fig_05_stage2_zni_dynamics(db):
    """4-Panel Stage-2 ZNI Certification: 7-EDO Thermal, 6-EDO Anoxic, DES Peak-Shaving, Closed-Loop E1->E2."""
    st2 = db["H_stage2_dynamic"]["central_v15"]
    p4 = st2["p404_7ode"]
    anx = st2["anoxic_6ode"]
    des = st2["des_peak_may"]
    ce2 = st2["certified_e2_tea"]

    fig, axes = plt.subplots(2, 2, figsize=(13.0, 8.2))

    # (A) 7-EDO Thermal Stability HL/HG
    ax = axes[0, 0]
    sc_th = ["Chiller 7.5 C\n(100%)", "Chiller 7.5 C\n(50% derated)", "Tropical Tower\n(28 C)"]
    keys_th = ["chiller_normal", "chiller_derated", "tropical_tower"]
    hlhg = [p4[k]["HL_HG_ratio"] for k in keys_th]
    tmax = [p4[k]["T_max_c"] for k in keys_th]
    cols = [PAL["forest"] if p4[k]["stable"] else PAL["crimson"] for k in keys_th]
    bars = ax.bar(sc_th, hlhg, color=cols, width=0.52)
    ax.axhline(1.25, color=PAL["navy"], ls="--", lw=1.4, label="Stability Threshold (HL/HG >= 1.25)")
    for b, t_ in zip(bars, tmax):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.08,
                f"HL/HG={b.get_height():.2f}\nTmax={t_:.1f} C", ha="center", fontsize=8.0, fontweight="bold")
    ax.set_ylabel("Cooling-to-Heat Ratio (HL / HG)")
    ax.set_ylim(0, max(hlhg) * 1.28)
    ax.set_title(f"(A) 7-ODE Non-Isothermal Stability (P-404, {st2['acetifier_nom_m3']:.0f} m3)")
    ax.legend(fontsize=8.0)

    # (B) 6-ODE Anoxic Outage Sensitivity
    ax = axes[0, 1]
    sc_an = ["Normal\n(0 s)", "Genset/UPS\n(5 s)", "Unmitigated\nOutage (45 s)"]
    keys_an = ["normal_0s", "genset_5s", "blackout_45s"]
    surv = [anx[k]["survival_pct"] for k in keys_an]
    cols_an = [PAL["forest"], PAL["teal"], PAL["crimson"]]
    bars = ax.bar(sc_an, surv, color=cols_an, width=0.50)
    ax.axhline(50.0, color=PAL["amber"], ls="--", lw=1.3, label="Critical Threshold (ATS <= 30 s target)")
    for b, k in zip(bars, keys_an):
        st_txt = "PASS" if anx[k]["completed"] else "ABORT"
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 2.5,
                f"{b.get_height():.1f}%\n({st_txt})", ha="center", fontsize=8.2, fontweight="bold")
    ax.set_ylabel("Post-Outage Acetobacter Survival (%)")
    ax.set_ylim(0, 118)
    ax.set_title("(B) 6-ODE Anoxic Outage Sensitivity Under ZNI Cuts")
    ax.legend(fontsize=8.0, loc="lower left")

    # (C) Python DES Peak-Shaving & 16 h Fluvial Stress
    ax = axes[1, 0]
    d_labs = ["Unmitigated\n(No Shaving)", "Off-Peak Rule\n+ Holiday Shift", "Off-Peak Rule +\n16 h Fluvial Stress"]
    pk_p95 = [r["peak_kw_p95"] for r in des]
    spoil = [r["spoilage_t"] for r in des]
    x = np.arange(3)
    ax.bar(x - 0.18, pk_p95, 0.34, color=PAL["navy"], label="Peak Power P95 (kW)")
    ax.axhline(95.0, color=PAL["crimson"], ls="--", lw=1.3, label="ZNI Genset Cap (95 kW)")
    ax_r = ax.twinx()
    ax_r.bar(x + 0.18, spoil, 0.34, color=PAL["amber"], label="Peak-Month Spoilage (t)")
    ax_r.spines["top"].set_visible(False)
    for i, (p_, s_) in enumerate(zip(pk_p95, spoil)):
        ax.text(i - 0.18, p_ + 2, f"{p_:.0f} kW", ha="center", fontsize=7.8, fontweight="bold", color=PAL["navy"])
        ax_r.text(i + 0.18, s_ + 0.4, f"{s_:.1f} t", ha="center", fontsize=7.8, fontweight="bold", color="#92400E")
    ax.set_xticks(x); ax.set_xticklabels(d_labs, fontsize=8.2)
    ax.set_ylim(0, max(pk_p95) * 1.35)
    ax_r.set_ylim(0, max(spoil) * 1.28)
    ax.set_ylabel("Peak Electrical Power P95 (kW)", color=PAL["navy"])
    ax_r.set_ylabel("May Peak-Month Spoilage (t)", color="#92400E")
    ax.set_title("(C) Python DES Peak-Shaving & Fluvial Stress (N=30 CRN)")
    ax.legend(fontsize=7.6, loc="upper right")

    # (D) Stage 1 -> Stage 2 Adjusted NPV Bridge (Exploratory Scenarios)
    ax = axes[1, 1]
    br_labs = ["Stage 1\nExpl. NPV", "Stage 2 ZNI\nAdjusted NPV", "Stage 2 + 16 h\nFluvial Stress", "Scale B Full\nStage-2 NPV"]
    sb_e2 = db["H_stage2_dynamic"]["scale_b_full_v15"]["certified_e2_tea"]
    br_vals = [ce2["NPV_E1_MM"] / 1000.0, ce2["NPV_E2_MM"] / 1000.0,
               ce2["NPV_E2_fluvial16h_MM"] / 1000.0, sb_e2["NPV_E2_MM"] / 1000.0]
    br_cols = [PAL["sky"], PAL["teal"], PAL["amber"], PAL["navy"]]
    bars = ax.bar(br_labs, br_vals, color=br_cols, width=0.52)
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8,
                f"{b.get_height():.1f} B", ha="center", fontsize=8.5, fontweight="bold")
    ax.set_ylabel("Net Present Value (Billion COP 2026)")
    ax.set_ylim(0, max(br_vals) * 1.18)
    ax.set_title("(D) Stage 1 -> Stage 2 Adjusted TEA (Exploratory Scenario)")

    fig.suptitle("Stage-2 Dynamic ZNI Operability Analysis (4-ODE/7-ODE/6-ODE + Python DES N=30 CRN)",
                 fontsize=11.0, fontweight="bold", y=1.01)
    fig.tight_layout()
    _save(fig, "fig_v15_05_stage2_zni_dynamics.png")


def fig_06_stochastic_mc_prcc_evei(db):
    """3-Panel Risk & Value: MC LHS Summary, PRCC Sensitivity, EVEI by SKU."""
    mc_v = db["I_stochastic_mc_evei"]["mc_certified_v15"]
    mc_n = db["I_stochastic_mc_evei"]["mc_no_spec"]
    st = db["I_stochastic_mc_evei"]["two_stage_stochastic"]
    evei = db["I_stochastic_mc_evei"]["evei_by_sku"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.6, 4.8))

    # Panel A: MC Quantiles + Stochastic EEV/RP/WS
    cats = ["Certified v15\n(MC LHS N=1000)", "No-Spec Base\n(MC LHS N=1000)", "Stoch. EEV", "Stoch. RP", "Stoch. WS"]
    p50s = [mc_v["P50_MM"] / 1e3, mc_n["P50_MM"] / 1e3, st["EEV_NPV_MM"] / 1e3, st["RP_NPV_MM"] / 1e3, st["WS_NPV_MM"] / 1e3]
    err_lo = [max(0, (mc_v["P50_MM"] - mc_v["P5_MM"]) / 1e3), max(0, (mc_n["P50_MM"] - mc_n["P5_MM"]) / 1e3), 0, 0, 0]
    err_hi = [max(0, (mc_v["P95_MM"] - mc_v["P50_MM"]) / 1e3), max(0, (mc_n["P95_MM"] - mc_n["P50_MM"]) / 1e3), 0, 0, 0]
    cols = [PAL["teal"], PAL["slate"], PAL["amber"], PAL["navy"], PAL["forest"]]
    bars = ax1.bar(range(len(cats)), p50s, color=cols, yerr=[err_lo, err_hi], capsize=5, width=0.55)
    ax1.axhline(0, color="black", lw=1.0)
    for i, v in enumerate(p50s):
        ax1.text(i, v + err_hi[i] + 1.2, f"{v:.1f} B", ha="center", fontsize=8.0, fontweight="bold")
    ax1.set_xticks(range(len(cats))); ax1.set_xticklabels(cats, fontsize=7.6)
    ax1.set_ylabel("NPV (Billion COP, P5-P95 bars)")
    ax1.set_title(f"(A) Risk Profile: P(NPV>0) = {mc_v['P_pos']*100:.1f}% (v15) vs {mc_n['P_pos']*100:.1f}%")

    # Panel B: PRCC Ranking
    prcc = mc_v["prcc"]
    items = sorted(prcc.items(), key=lambda kv: abs(kv[1]))
    y_pos = np.arange(len(items))
    vals = [kv[1] for kv in items]
    labs = [kv[0] for kv in items]
    ax2.barh(y_pos, vals, color=[PAL["teal"] if v >= 0 else PAL["crimson"] for v in vals])
    ax2.axvline(0, color="black", lw=0.9)
    for i, v in enumerate(vals):
        ax2.text(v + (0.03 if v >= 0 else -0.03), i, f"{v:+.2f}", va="center",
                 ha="left" if v >= 0 else "right", fontsize=8.0, fontweight="bold")
    ax2.set_yticks(y_pos); ax2.set_yticklabels(labs, fontsize=8.0)
    ax2.set_xlim(-1.15, 1.15)
    ax2.set_xlabel("Partial Rank Correlation Coefficient (PRCC)")
    ax2.set_title("(B) Global Sensitivity (PRCC, Correlated LHS)")

    # Panel C: EVEI by SKU
    skus = [r["sku"].replace(" (750 mL)", "").replace(" (4.00% AcOH)", "") for r in evei]
    margins = [r["net_margin_MM"] / 1000.0 for r in evei]
    eveis = [r["evei_MM_COP_per_tCO2"] for r in evei]
    y_s = np.arange(len(skus))
    ax3.barh(y_s, eveis, color=PAL["navy"])
    for i, (ev_, mg_) in enumerate(zip(eveis, margins)):
        ax3.text(ev_ + 0.3, i, f"{ev_:.1f} MM/t ({mg_:.1f} B)", va="center", fontsize=7.6, fontweight="bold")
    ax3.set_yticks(y_s); ax3.set_yticklabels(skus, fontsize=7.8)
    ax3.set_xlim(0, max(eveis) * 1.42)
    ax3.set_xlabel("EVEI Ratio (MM COP Net Margin / t CO2e)")
    ax3.set_title("(C) Eco-Efficiency by SKU (EVEI)")

    fig.suptitle("Figure 6. Correlated Monte Carlo Risk, Two-Stage Stochastic Value (VSS/EVPI), PRCC, and EVEI by SKU",
                 fontsize=11.0, fontweight="bold", y=1.02)
    _save(fig, "fig_v15_06_stochastic_mc_prcc_evei.png")


def fig_07_carr_multiscale_hub(db):
    """3-Panel: Option B Carrageenan Phase Map, Multi-Scale Numbering-Up, and M8/M10/M11 Hub Thresholds."""
    carr = db["J_carr_multiscale_social"]["carrageenan_phase_map"]
    ms_sc = db["J_carr_multiscale_social"]["multiscale_v15"]
    hub = db["J_carr_multiscale_social"]["hub_spoke_thresholds"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.6, 4.7))

    # Panel A: Carrageenan Phase Map (3 yields x 3 prices)
    ylds = sorted(set(r["yield_kg_tcc"] for r in carr))
    prs = sorted(set(r["price_COP_kg"] for r in carr))
    mat = np.zeros((len(ylds), len(prs)))
    txt_mat = [["" for _ in prs] for _ in ylds]
    for i, y in enumerate(ylds):
        for j, p in enumerate(prs):
            r = next(x for x in carr if x["yield_kg_tcc"] == y and x["price_COP_kg"] == p)
            sel = r["selected_enzyme"]
            code = 0 if sel == "no" else (1 if sel.startswith("Carr+SD") else (2 if sel.startswith("Carr+Lyo") else -1))
            mat[i, j] = code
            txt_mat[i][j] = "OFF\n(no)" if sel == "no" else sel.replace(" t/a", "")
    im = ax1.imshow(mat, cmap="YlGn", vmin=0, vmax=2.2, aspect="auto", origin="lower")
    ax1.set_xticks(range(len(prs))); ax1.set_xticklabels([f"{p/1e3:.0f}k" for p in prs])
    ax1.set_yticks(range(len(ylds))); ax1.set_yticklabels([f"{y:.2f}" for y in ylds])
    ax1.set_xlabel("Bromelain Complex Price (COP/kg)")
    ax1.set_ylabel("Recoverable Yield (kg / t peel+core)")
    ax1.set_title("(A) Option B (I3cCarr) Optimal Tech Map")
    for i in range(len(ylds)):
        for j in range(len(prs)):
            ax1.text(j, i, txt_mat[i][j], ha="center", va="center",
                     color="white" if mat[i, j] >= 1.5 else "black", fontsize=8.0, fontweight="bold")

    # Panel B: Multi-Scale Numbering-Up & Specialty Saturation
    labs_s = [r["label"].split(" (")[0] for r in ms_sc]
    npv_fci = [r["npv_per_fci"] for r in ms_sc]
    sp_rev = [r["spec_share_rev_pct"] for r in ms_sc]
    x = np.arange(len(labs_s))
    ax2.bar(x, npv_fci, 0.5, color=PAL["teal"], label="NPV / FCI Ratio (x)")
    ax2_r = ax2.twinx()
    ax2_r.plot(x, sp_rev, "o-", color=PAL["crimson"], lw=2.2, ms=6, label="Specialties Rev. Share (%)")
    ax2_r.spines["top"].set_visible(False)
    ax2.set_xticks(x); ax2.set_xticklabels(labs_s, fontsize=8.0)
    ax2.set_ylabel("Capital Efficiency (NPV / FCI)", color=PAL["teal"])
    ax2_r.set_ylabel("Specialties Share of Revenue (%)", color=PAL["crimson"])
    ax2.set_title("(B) Multi-Scale Numbering-Up & 1,500 m3 Cap")

    # Panel C: Hub-and-Spoke M8/M10/M11 Scale Thresholds (F_min t/h)
    h_pairs = [
        ("T3_UF_Caliente_Liquido", "Xanthan T3\n(Hot Liq UF)"),
        ("T2_UF_SinSolvente",      "Xanthan T2\n(Solvent-Free)"),
        ("T1_Hibrida_UF_IPA",      "Xanthan T1\n(Hybrid UF)"),
        ("C1_Extr_TOA",            "Citric C1\n(TOA Extr.)"),
        ("C3a_SSF_SMB_Red",        "Citric C3a\n(SSF+SMB Grid)"),
        ("C2_BMED_Liq50",          "Citric C2\n(BMED 50%)"),
        ("C0_Conv_Cal",            "Citric C0\n(Conv. Lime)"),
    ]
    h_labs = [lab for k, lab in h_pairs if k in hub and np.isfinite(hub[k]["F_min_th"])]
    h_vals = [hub[k]["F_min_th"] for k, _ in h_pairs if k in hub and np.isfinite(hub[k]["F_min_th"])]
    y_h = np.arange(len(h_vals))
    cols_h = [PAL["forest"] if v <= 20.0 else (PAL["amber"] if v <= 100.0 else PAL["crimson"]) for v in h_vals]
    ax3.barh(y_h, h_vals, color=cols_h)
    ax3.axvline(1.25, color=PAL["navy"], ls="--", lw=1.4, label="Local Scale B (1.25 t/h)")
    for i, v in enumerate(h_vals):
        ax3.text(v + 3.0, i, f"{v:.1f} t/h", va="center", fontsize=8.0, fontweight="bold")
    ax3.set_yticks(y_h); ax3.set_yticklabels(h_labs, fontsize=7.6)
    ax3.set_xlim(0, max(h_vals) * 1.25)
    ax3.set_xlabel("Minimum Profitable Plant Scale F_min (t/h fruit)")
    ax3.set_title("(C) Hub-and-Spoke Thresholds (MS-RO/Xan/Cit)")
    ax3.legend(fontsize=7.6, loc="lower right")

    fig.subplots_adjust(wspace=0.48)
    fig.suptitle("Green Bromelain Phase Map (Option B), Multi-Scale Saturation, and Fluvial Hub-and-Spoke Thresholds",
                 fontsize=11.0, fontweight="bold", y=1.02)
    _save(fig, "fig_v15_07_carr_multiscale_hub.png")


def fig_08_hotspots_social(db):
    """Panel A: Section Hot-Spot Analysis (Stage 3); Panel B: Territorial Value & MGA Social vs Financial NPV."""
    hs = db["J_carr_multiscale_social"]["hotspots_central_v15"]
    soc_c = db["J_carr_multiscale_social"]["social_central_v15"]
    soc_b = db["J_carr_multiscale_social"]["social_scale_b"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.6))

    secs = list(hs.keys())
    short = [s.replace(" (", "\n(") for s in secs]
    x = np.arange(len(secs)); w = 0.25
    ax1.bar(x - w, [hs[s]["frac_capex"] * 100 for s in secs], w, color=PAL["navy"], label="Annualized CAPEX (%)")
    ax1.bar(x, [hs[s]["frac_elec"] * 100 for s in secs], w, color=PAL["amber"], label="Electricity Demand (%)")
    ax1.bar(x + w, [hs[s]["frac_rev"] * 100 for s in secs], w, color=PAL["teal"], label="Gross Revenue (%)")
    for i, s in enumerate(secs):
        if hs[s]["is_hotspot"]:
            top = max(hs[s]["frac_capex"], hs[s]["frac_elec"], hs[s]["frac_rev"]) * 100
            ax1.text(i, top + 2.0, "HOT-SPOT", ha="center", fontsize=7.5, fontweight="bold", color=PAL["crimson"])
    ax1.set_xticks(x); ax1.set_xticklabels(short, fontsize=7.8)
    ax1.set_ylabel("Share of Plant Total (%)")
    ax1.set_title("(A) Stage-3 Section Hot-Spot Diagnosis (Central v15)")
    ax1.legend(fontsize=8.0)

    # Panel B: Territorial Value Retained in Bajo Atrato (ZOMAC)
    cats_s = ["Fruit Payments\n(Farmers)", "Leaf Harvest\nPayments", "Local Wages\n(Retained)", "Local Input\nPurchases"]
    v_c = [soc_c["fruit_payments_MM"], soc_c["leaf_payments_MM"], soc_c["local_wages_MM"], soc_c["local_purchases_MM"]]
    v_b = [soc_b["fruit_payments_MM"], soc_b["leaf_payments_MM"], soc_b["local_wages_MM"], soc_b["local_purchases_MM"]]
    x2 = np.arange(len(cats_s))
    ax2.bar(x2 - 0.18, v_c, 0.34, color=PAL["teal"], label=f"Central v15 ({soc_c['value_retained_MM']:,.0f} MM/yr; {soc_c['jobs_total']:.0f} jobs)")
    ax2.bar(x2 + 0.18, v_b, 0.34, color=PAL["navy"], label=f"Scale B Full ({soc_b['value_retained_MM']:,.0f} MM/yr; {soc_b['jobs_total']:.0f} jobs)")
    for i, (vc, vb) in enumerate(zip(v_c, v_b)):
        ax2.text(i - 0.18, vc + 40, f"{vc:,.0f}", ha="center", fontsize=7.8, color=PAL["teal"], fontweight="bold")
        ax2.text(i + 0.18, vb + 40, f"{vb:,.0f}", ha="center", fontsize=7.8, color=PAL["navy"], fontweight="bold")
    ax2.set_xticks(x2); ax2.set_xticklabels(cats_s, fontsize=8.2)
    ax2.set_ylabel("Annual Value Retained in Territory (MM COP 2026)")
    ax2.set_title("(B) Rural Economic Value Retained in Bajo Atrato (ZOMAC / PDET)")
    ax2.legend(fontsize=8.0, loc="upper right")

    fig.suptitle("Figure 8. Plant Section Hot-Spots and Territorial Economic Inclusion in Bajo Atrato (Chocó)",
                 fontsize=11.0, fontweight="bold", y=1.02)
    _save(fig, "fig_v15_08_hotspots_social.png")


if __name__ == "__main__":
    db = json.load(open(RES_JSON, encoding="utf-8"))
    print("=== GENERATING 8 ENGLISH PUBLICATION FIGURES (v15) ===", flush=True)
    fig_01_architecture_pfd(db)
    fig_02_fiscal_shield(db)
    fig_03_leaves_and_h4(db)
    fig_04_h2_h3_lca(db)
    fig_05_stage2_zni_dynamics(db)
    fig_06_stochastic_mc_prcc_evei(db)
    fig_07_carr_multiscale_hub(db)
    fig_08_hotspots_social(db)
    print("=== ALL 8 ENGLISH FIGURES SAVED ===", flush=True)
