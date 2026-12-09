"""
run_v16_escenarios_S1_S3.py — Chocó Public Policy Supply Ladder & Sensitivity Campaign (v16)
============================================================================================
Evaluates the reformulated, 100%-real-product pineapple biorefinery superstructure (milp_v16.py):
  1. Supply Ladder (Open Market — MILP chooses optimal portfolio freely by supply capacity):
     - S1  : 1,536 t/yr fruit (25% current Chocó reject floor), 40 t/ha leaves
     - S2  : 6,146 t/yr fruit (EVA 2022 departmental production), 80 t/ha leaves
     - S3a : 12,292 t/yr fruit (Chocó Public Policy Phase 1, 2x EVA), 100 t/ha leaves
     - S3b : 21,856 t/yr fruit (Consolidated Bajo Atrato-Urabá Pole, 3.56x EVA), 125 t/ha leaves
  2. Demand-Constrained Local Market Regime (e.g., 500k wine bot, 500 m3 bottled vin., 3,000 m3 bulk)
     across S1 -> S3a to compare market-limited vs. supply-limited portfolios.
  3. Key Sensitivities on S2 (6,146 t/yr):
     - Outbound river/road freight: 0, 250, 450 COP/L
     - 2026 Fiscal Shock (Law 1816 -> 2026 Bill): tests authentic vinegar-led resilience (no W1/V1/V2-V3!)
     - Bromelain price (300k vs 500k COP/kg) & Xanthan yield (0.083 real vs 0.60 glucose ref)
     - Leaf density & sugar basis (40 vs 125 t/ha; 27 g/L free sugars vs 44.9 g/kg total carb)
"""
import json
import os
import sys
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import milp_v16 as mv16

OUT_JSON = os.path.join(HERE, "results", "resultados_v16_S1_S3.json")
OUT_PNG = os.path.join(HERE, "results", "fig_v16_escenarios_S1_S3.png")


def _summarize(label, sol):
    p = sol["products"]
    t = sol["tea"]
    s = sol["sizes"]
    rb = sol["ledger"]["rev_breakdown_MM"]
    return dict(
        scenario=label,
        status=sol["status"],
        gap_pct=round(sol["gap"] * 100.0, 2),
        margin_MM=round(sol["obj"], 2),
        FCI_MM=t["FCI_MM"],
        NPV_MM=t["NPV_MM"],
        MIRR_pct=t["MIRR_pct"],
        payback_yr=t["payback_yr"],
        FCI_gap_pct=t["reconciliation"]["FCI_gap_pct"],
        contrib_gap_pct=t["reconciliation"]["contrib_gap_pct"],
        fruta_t=round(p["fruta_t"], 0),
        hojas_t=round(p["hojas_t"], 0),
        vino_bot_m3=round(p["vino_bot_m3"], 1),
        vinagre_bot_m3=round(p["vinagre_bot_m3"], 1),
        vinagre_granel_m3=round(p["vinagre_granel_m3"], 1),
        harina_t=round(p["harina_t"], 1),
        bromelaina_kg=round(p["bromelaina_kg"], 1),
        etanol_ind_kL=round(p["etanol_ind_L"] / 1000.0, 1),
        citrico_t=round(p["citrico_t"], 1),
        xantana_t=round(p["xantana_t"], 1),
        ro_conc20_t=round(p["ro_conc20_t"], 0),
        biogas_MWh=round(p["biogas_kwh"] / 1000.0, 1),
        caldera_GJ=round(p["caldera_GJ"], 0),
        freight_MM=round(sol["ledger"]["freight_MM"], 1),
        gwp_net_t=round(p["gwp_net_t"], 0),
        active_modules={k: v for k, v in s.items() if v != "no"},
        rev_breakdown_MM={k: round(v, 1) for k, v in rb.items() if v > 0.5},
    )


def _print_row(r):
    print(
        f"  {r['scenario']:38s} | Fr={r['fruta_t']:5.0f}t Ho={r['hojas_t']:6.0f}t | "
        f"Vino={r['vino_bot_m3']:4.0f} VBot={r['vinagre_bot_m3']:4.0f} VGr={r['vinagre_granel_m3']:4.0f} "
        f"Har={r['harina_t']:5.1f}t Br={r['bromelaina_kg']:5.0f}kg Cit={r['citrico_t']:5.0f}t Xan={r['xantana_t']:4.0f}t RO={r['ro_conc20_t']:4.0f}t Et={r['etanol_ind_kL']:4.0f}kL | "
        f"FCI={r['FCI_MM']:7.1f} NPV={r['NPV_MM']:8.1f} MIRR={str(r['MIRR_pct']):>5s}% gap={r['gap_pct']:4.1f}%",
        flush=True,
    )


def plot_results(open_rows, cap_rows, sens_rows):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.0, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.8), dpi=300)

    # Panel A: NPV & FCI across Supply Ladder (Open vs Constrained Markets)
    ax = axes[0]
    labs = ["S1\n(1,536 t)", "S2\n(6,146 t)", "S3a\n(12,292 t)", "S3b\n(21,856 t)"]
    x = np.arange(len(labs))
    npv_open = [r["NPV_MM"] / 1000.0 for r in open_rows]
    npv_cap = [r["NPV_MM"] / 1000.0 for r in cap_rows]
    b1 = ax.bar(x - 0.18, npv_open, 0.34, color="#0F766E", label="Open / Regional Demand")
    b2 = ax.bar(x + 0.18, npv_cap, 0.34, color="#1B365D", label="Capped Local Demand")
    ax.axhline(0, color="black", lw=0.9)
    for bars in (b1, b2):
        for b in bars:
            v = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, v + (0.6 if v >= 0 else -1.5),
                    f"{v:+.1f}B", ha="center", va="bottom" if v >= 0 else "top", fontsize=7.5, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(labs)
    ax.set_ylabel("Net Present Value (Billion COP 2026)")
    ax.set_title("(A) NPV Across Chocó Supply Ladder (v16)")
    ax.legend(fontsize=7.8)
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Revenue Composition by Product in Open Market S1 -> S3b
    ax = axes[1]
    prod_keys = [
        ("wine_bot", "Bottled Wine 8.33%", "#1B365D"),
        ("vin_bot", "Bottled Vinegar 5%", "#0F766E"),
        ("vin_bulk", "Bulk Vinegar 5%", "#0284C7"),
        ("flour", "Dietary Fiber Flour", "#D97706"),
        ("bromelain", "Bromelain", "#6D28D9"),
        ("citric", "Citric Acid", "#DC2626"),
        ("xanthan", "Xanthan Gum", "#EA580C"),
        ("etoh_yeast", "Leaf Ethanol + Yeast", "#15803D"),
        ("ro_hub", "20 Brix RO Hub Conc.", "#64748B"),
    ]
    bottom = np.zeros(len(open_rows))
    for k, plab, col in prod_keys:
        vals = np.array([r["rev_breakdown_MM"].get(k, 0.0) / 1000.0 for r in open_rows])
        if vals.sum() > 0.05:
            ax.bar(x, vals, 0.54, bottom=bottom, label=plab, color=col)
            bottom += vals
    ax.set_xticks(x); ax.set_xticklabels(labs)
    ax.set_ylabel("Gross Annual Revenue (Billion COP/yr)")
    ax.set_title("(B) Endogenous Portfolio Selection (Open Market)")
    ax.legend(fontsize=7.0, loc="upper left")
    ax.grid(axis="y", alpha=0.25)

    # Panel C: S2 (6,146 t) Key Sensitivities (Freight, 2026 Fiscal Shock, Bromelain, Xanthan)
    ax = axes[2]
    slabs = [r["scenario"].replace("S2: ", "") for r in sens_rows]
    svals = [r["NPV_MM"] / 1000.0 for r in sens_rows]
    cols = ["#0F766E" if v >= 0 else "#B91C1C" for v in svals]
    y_p = np.arange(len(slabs))
    ax.barh(y_p, svals, color=cols, height=0.6)
    ax.axvline(0, color="black", lw=0.9)
    for i, v in enumerate(svals):
        ax.text(v + (0.4 if v >= 0 else -0.4), i, f"{v:+.1f}B", va="center",
                ha="left" if v >= 0 else "right", fontsize=7.6, fontweight="bold")
    ax.set_yticks(y_p); ax.set_yticklabels(slabs, fontsize=7.8)
    ax.set_xlabel("Net Present Value (Billion COP 2026)")
    ax.set_title("(C) S2 (6,146 t) Structural Sensitivities")
    ax.grid(axis="x", alpha=0.25)

    fig.suptitle("Reformulated v16 Superstructure (100% Real Products, Zero Leaf Vinegar, Zero Panela, Mandatory Freight)",
                 fontsize=10.8, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(OUT_PNG, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved comparative figure -> {OUT_PNG}", flush=True)


def main():
    t0 = time.time()
    print("=== [1] CHOCÓ PUBLIC POLICY SUPPLY LADDER — OPEN MARKET (MILP CHOOSES PORTFOLIO FREELY) ===", flush=True)
    ladder = [
        ("S1: Reject 25% (1,536 t | 40 t/ha)", 1536.0, 40.0),
        ("S2: Chocó EVA 2022 (6,146 t | 80 t/ha)", 6146.0, 80.0),
        ("S3a: Public Policy 2x (12,292 t | 100)", 12292.0, 100.0),
        ("S3b: Regional Pole 3.5x (21,856 t|125)", 21856.0, 125.0),
    ]
    open_rows = []
    for lab, f_t, l_d in ladder:
        s = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=f_t, leaf_density_t_ha=l_d, freight_L=250.0, freight_kg=250.0,
            time_limit=22.0, gap=0.015, solver="highs",
        ))
        r = _summarize(lab, s)
        open_rows.append(r)
        _print_row(r)

    print("\n=== [2] CHOCÓ SUPPLY LADDER — DEMAND-CAPPED LOCAL MARKET (500k Wine, 500 m3 VBot, 3000 m3 VBulk) ===", flush=True)
    cap_rows = []
    for lab, f_t, l_d in ladder:
        s = mv16.build_and_solve_v16(mv16.V16Config(
            fruit_supply_t=f_t, leaf_density_t_ha=l_d, freight_L=250.0, freight_kg=250.0,
            wine_demand_bottles=500_000.0, vin_bot_demand_m3=500.0, vin_bulk_demand_m3=3000.0,
            time_limit=22.0, gap=0.015, solver="highs",
        ))
        r = _summarize(lab + " [Cap]", s)
        cap_rows.append(r)
        _print_row(r)

    print("\n=== [3] S2 (6,146 t) CRITICAL SENSITIVITIES (FREIGHT, FISCAL SHOCK, LEAVES, BROMELAIN, XANTHAN) ===", flush=True)
    sens_specs = [
        ("S2: Freight 0 COP/L (ex-plant)", mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, freight_L=0.0, freight_kg=0.0, freight_barge_kg=0.0, time_limit=18.0, gap=0.015)),
        ("S2: Freight 250 COP/L (base)", mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, freight_L=250.0, freight_kg=250.0, time_limit=18.0, gap=0.015)),
        ("S2: Freight 450 COP/L (high)", mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, freight_L=450.0, freight_kg=450.0, freight_barge_kg=200.0, time_limit=18.0, gap=0.015)),
        ("S2: 2026 Fiscal Shock (wine tax)", mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, fiscal_regime="bill_2026", freight_L=250.0, freight_kg=250.0, time_limit=18.0, gap=0.015)),
        ("S2: Only Bulk Vinegar (no VBot)", mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, vin_bot_demand_m3=0.0, freight_L=250.0, freight_kg=250.0, time_limit=18.0, gap=0.015)),
        ("S2: Free Leaf Sugars (27 g/L)", mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, leaf_sugar_basis="free", freight_L=250.0, freight_kg=250.0, time_limit=18.0, gap=0.015)),
        ("S2: Bromelain 500k COP/kg", mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, bromelain_price_kg=500_000.0, freight_L=250.0, freight_kg=250.0, time_limit=18.0, gap=0.015)),
        ("S2: Xanthan 0.60 g/g (glucose ref)", mv16.V16Config(fruit_supply_t=6146.0, leaf_density_t_ha=80.0, xanthan_yield_g_g=0.60, freight_L=250.0, freight_kg=250.0, time_limit=18.0, gap=0.015)),
    ]
    sens_rows = []
    for lab, cfg in sens_specs:
        s = mv16.build_and_solve_v16(cfg)
        r = _summarize(lab, s)
        sens_rows.append(r)
        _print_row(r)

    plot_results(open_rows, cap_rows, sens_rows)
    out = dict(
        open_market_ladder=open_rows,
        capped_market_ladder=cap_rows,
        s2_sensitivities=sens_rows,
        elapsed_s=round(time.time() - t0, 1),
    )
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)
    print(f"\n[PASS] v16 Supply Ladder & Sensitivity Campaign finished in {time.time()-t0:.1f} s -> {OUT_JSON}", flush=True)


if __name__ == "__main__":
    main()
