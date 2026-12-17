"""
generar_figuras_marcas_en.py — Figures that close pending marks of Thesis v3 (primary base case, block W)
=========================================================================================================
Reads results/v15/cifras_v15.json and draws, for the primary base case (A_core.central_no_spec):
  fig_v15_12_base_design.png     equipment chosen in each group against the catalogue alternatives (Fig. 5.1 equiv.)
  fig_v15_13_base_flows.png      block flow diagram with the annual mass and energy balance (Figs. 5.2–5.4 equiv.)
  fig_v15_14_base_schedule.png   monthly fruit reception and production (annual schedule, Fig. 5.6 equiv.)
  fig_v15_15_h3_front.png        margin–net GWP front re-optimized with the corrected LCA baseline (block W.h3c)
  fig_v15_16_supply_sweep.png    supply-scale sweep of the base case (block W.supply)
Figures 15 and 16 are drawn only when their results exist.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from generar_figuras_v15_en import PAL, RES_JSON, _save  # noqa: E402  (same style and output folder)
import milp_v15 as mv  # noqa: E402


EN = {"Acetificador": "Acetifier", "Almacén de mosto": "Must storage", "Bodega": "Winery fermenters",
      "Bodega cáscara": "Peel-juice fermenters", "Caldera de corona": "Crown boiler", "Clarificación": "Clarification",
      "Embotelladora": "Bottling line", "Enzima cáscara": "Peel bromelain module", "Estabilización": "Stabilization",
      "Frente": "Front end (wash/peel/core)", "Prensa": "Pulp press", "Pretratamiento cáscara": "Peel pretreatment",
      "Secador": "Peel-cake dryer", "Tanques vinagre": "Vinegar tanks", "Tanques vino": "Wine tanks",
      "Bodega etanol": "Ethanol fermenters", "Bomba de calor": "Heat pump", "Decantadora": "Decanter",
      "Destilación": "Distillation", "Digestor": "Digester", "Extractora hojas": "Leaf extractor",
      "Gasificador CHP": "Gasifier CHP", "MF lías": "Lees microfiltration", "Motor biogás": "Biogas engine",
      "Módulo V1": "V1 glaze module", "Módulo V2/V3": "V2/V3 oak module", "Módulo W1": "W1 dealcoholized module",
      "Módulo corazón": "Core module", "Prensa cáscara": "Peel press", "Red Pinch": "Pinch heat network",
      "Secador bagazo": "Bagasse dryer", "Xantana": "Xanthan", "Ácido cítrico": "Citric acid"}
LAB = {"agua": "water", "Flotación 1 m³/h": "Flotation 1 m³/h", "100 kg agua/h": "100 kg water/h"}


def fig_12_base_design(db):
    c = db["A_core"]["central_no_spec"]
    O = mv.options_v15(mv.V15Config(**{k: v for k, v in c["cfg"].items() if k in mv.V15Config.__dataclass_fields__}))
    groups = [g for g in O if g in c["sizes"] or any(o["lab"] == "no" for o in O[g]) is False]
    groups = [g for g in O if len(O[g]) > 0]
    chosen = {g: c["sizes"].get(g, "no") for g in groups}
    groups = sorted(groups, key=lambda g: (chosen[g] == "no", g))
    fig, ax = plt.subplots(figsize=(10.5, 0.30 * len(groups) + 1.4))
    for i, g in enumerate(groups):
        labs = ["no"] + [o["lab"] for o in O[g] if o["lab"] != "no"]
        for j, lab in enumerate(labs):
            sel = (lab == chosen[g])
            ax.scatter(j, i, s=70 if sel else 22, color=(PAL["teal"] if sel and lab != "no" else
                                                         PAL["slate"] if sel else "#CBD5E1"), zorder=3)
            if sel:
                ax.annotate(LAB.get(lab, lab), (j, i), xytext=(6, 0), textcoords="offset points", va="center",
                            fontsize=7.6, fontweight="bold", color=PAL["navy"],
                            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9), zorder=4)
        ax.plot([0, len(labs) - 1], [i, i], color="#E2E8F0", lw=0.8, zorder=1)
    ax.set_yticks(range(len(groups)))
    ax.set_yticklabels([EN.get(g, g) for g in groups], fontsize=7.8)
    ax.set_xlabel("Catalogue option index (0 = not installed; groups without dots have no option in this superstructure)")
    ax.set_ylim(-0.8, len(groups) - 0.2)
    ax.grid(False)
    ax.invert_yaxis()
    ax.set_title(f"Primary base case: option chosen in each equipment group (teal) among the "
                 f"MILP alternatives (grey); {sum(1 for g in groups if chosen[g] != 'no')} of {len(groups)} groups installed")
    _save(fig, "fig_v15_12_base_design.png")


def _box(ax, x, y, w, h, txt, col):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=col, ec=PAL["navy"], lw=1.0, alpha=0.9))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=7.6, color="black")


def _arrow(ax, x0, y0, x1, y1, lab=""):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=PAL["slate"], lw=1.1))
    if lab:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.12, lab, ha="center", va="bottom", fontsize=7.0, color=PAL["navy"])


def fig_13_base_flows(db):
    c = db["A_core"]["central_no_spec"]
    pr = c["products"]
    f = lambda x, d=0: f"{x:,.{d}f}"
    fig, ax = plt.subplots(figsize=(12.5, 6.2))
    ax.set_xlim(0, 13)
    ax.set_ylim(-0.2, 7)
    ax.axis("off")
    L, B, G, Y = "#E0F2FE", "#DCFCE7", "#FEF3C7", "#F1F5F9"
    _box(ax, 0.2, 3.0, 1.9, 1.0, f"Fruit received\n{f(pr['fruta_t'])} t/yr", L)
    _box(ax, 2.8, 3.0, 1.9, 1.0, "Washing, peeling,\ncoring (front end)", Y)
    _box(ax, 5.4, 5.2, 1.9, 1.0, f"Press + fermentation\nmust {f(pr['mosto_m3'])} m³", Y)
    _box(ax, 8.0, 5.2, 1.9, 1.0, f"Wine\n{f(pr['vino_total_m3'])} m³/yr", L)
    _box(ax, 10.7, 5.9, 2.1, 0.9, f"Bottled wine\n{f(pr['vino_bot_m3'])} m³ ({f(pr['botellas_clasico'] / 1e3)} k bottles)", B)
    _box(ax, 10.7, 3.6, 2.1, 1.0, f"Bulk vinegar 5 %\n{f(pr['vinagre_granel_m3'])} m³/yr", B)
    _box(ax, 8.0, 3.6, 1.9, 1.0, f"Acetification\n+ panela {f(pr['azucar_t'], 1)} t", Y)
    _box(ax, 5.4, 2.6, 1.9, 1.0, f"Peel press\njuice {f(pr['jugo_cascara_vin_t'])} t", Y)
    _box(ax, 8.0, 1.7, 1.9, 1.0, "Carrageenan\nbromelain recovery", Y)
    _box(ax, 10.7, 1.9, 2.1, 0.9, f"Crude bromelain\n{f(pr['enzima_kg'])} kg/yr", B)
    _box(ax, 5.4, 0.6, 1.9, 1.0, "Peel cake drying", Y)
    _box(ax, 10.7, 0.5, 2.1, 0.9, f"Dietary flour\n{f(pr['harina_vendida_t'], 1)} t/yr", B)
    _box(ax, 2.8, 0.8, 1.9, 1.0, f"Crown boiler\n{f(pr['corona_caldera_t'])} t crown", G)
    _arrow(ax, 2.1, 3.5, 2.8, 3.5)
    _arrow(ax, 4.7, 3.8, 5.4, 5.6, "pulp")
    _arrow(ax, 4.7, 3.3, 5.4, 3.1, "peel")
    _arrow(ax, 3.75, 3.0, 3.75, 1.8, "crown")
    _arrow(ax, 7.3, 5.7, 8.0, 5.7)
    _arrow(ax, 9.9, 5.9, 10.7, 6.3)
    _arrow(ax, 8.95, 5.2, 8.95, 4.6)
    ax.text(9.05, 4.85, f"{f(pr['vino_a_vinagre_m3'])} m³ to vinegar", fontsize=7.0, color=PAL["navy"], va="center")
    _arrow(ax, 7.3, 3.2, 8.0, 3.9, "juice")
    _arrow(ax, 9.9, 4.1, 10.7, 4.1)
    _arrow(ax, 7.3, 2.9, 8.0, 2.3, "enzyme stream")
    _arrow(ax, 9.9, 2.3, 10.7, 2.3)
    _arrow(ax, 6.35, 2.6, 6.35, 1.6, "cake")
    _arrow(ax, 7.3, 1.0, 10.7, 1.0)
    _arrow(ax, 4.7, 1.3, 5.4, 1.1, "heat")
    ax.text(0.2, 0.05,
            f"Annual energy and water: diesel electricity {f(pr['elec_net_kWh'] / 1e3)} MWh; LPG heat "
            f"{f(pr['heat_glp_MJ'] / 1e3)} GJ; crown-boiler heat {f(pr['heat_boiler_MJ'] / 1e3)} GJ; fossil energy "
            f"{f(pr['fossil_GJ'])} GJ; water {f(pr['water_t'])} t. Process GWP {f(pr['gwp_proc_t'])} t CO₂e/yr.",
            fontsize=8.2, color=PAL["navy"])
    ax.set_title("Primary base case: block flow diagram with the annual mass and energy balance (MILP results)",
                 loc="left")
    _save(fig, "fig_v15_13_base_flows.png")


def fig_14_base_schedule(db):
    c = db["A_core"]["central_no_spec"]
    m = c["monthly"]
    x = [r["month"] for r in m]
    fig, ax = plt.subplots(figsize=(9.5, 3.8))
    ax.bar([i - 0.2 for i in x], [r["fruit_t"] for r in m], 0.4, color=PAL["amber"], label="Fruit received (t)")
    ax.set_ylabel("Fruit (t/month)")
    ax2 = ax.twinx()
    ax2.plot(x, [r["wine_m3"] for r in m], "o-", color=PAL["navy"], label="Wine made (m³)")
    ax2.plot(x, [r["vin_m3"] for r in m], "s-", color=PAL["teal"], label="Vinegar made (m³)")
    ax2.set_ylabel("Wine and vinegar (m³/month)")
    ax2.spines["right"].set_visible(True)
    ax.set_xticks(x)
    ax.set_xticklabels(["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=7.8, loc="upper left", ncol=3)
    ax.set_title("Primary base case: monthly reception and production (annual schedule from the MILP)")
    _save(fig, "fig_v15_14_base_schedule.png")


def fig_15_h3_front(db):
    h = db.get("W_marcas_pendientes", {}).get("h3c")
    if not h:
        return
    pts = [p for p in h["front"] if p.get("feasible", True)]
    if h.get("method") != "weighted_sum":
        fig, ax = plt.subplots(figsize=(7.2, 4.4))
        ax.plot([p["gwp_net_t"] for p in pts], [p["ledger_margin_MM"] for p in pts], "o-", color=PAL["teal"], lw=1.8)
        for p in pts:
            f = p.get("frac", 0.0)
            if 0 < f < 1:
                ax.plot([p["gwp_net_t"]] * 2, [p["ledger_margin_MM"], p["dual_MM"]], color=PAL["teal"], lw=0.9)
            lab = "Max. margin" if f <= 0 else ("Min. GWP" if f >= 1 else f"ε {f*100:.0f} %")
            ax.annotate(f"{lab}\nNPV {p['NPV_MM']:+,.0f}\ngap {p['gap_pct']:.2f} %",
                        (p["gwp_net_t"], p["ledger_margin_MM"]), xytext=(6, -34 if 0 < f < 1 else -4),
                        textcoords="offset points", fontsize=7.0)
        ax.set_xlabel("Net GWP with the corrected baseline (t CO₂e/yr)")
        ax.set_ylabel("Annual margin (MM COP/yr)")
        _save(fig, "fig_v15_15_h3_front.png")
        return
    # Puntos soportados: (a) frente completo con los puntos numerados como en la Tabla 5.9.0a; (b) primer tramo.
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.6, 4.3), gridspec_kw=dict(width_ratios=[1.7, 1.0]))
    xs = [p["gwp_net_t"] for p in pts]
    ys = [p["ledger_margin_MM"] for p in pts]
    ax.plot(xs, ys, "o-", color=PAL["teal"], lw=1.8, ms=5)
    for k, p in enumerate(pts, 1):
        if p.get("frac", 0) < 1:
            ax.plot([p["gwp_net_t"]] * 2, [p["ledger_margin_MM"], p["dual_MM"]], color=PAL["teal"], lw=0.9,
                    alpha=0.6)
        dy = 10 if k % 2 else -16
        ax.annotate(str(k), (p["gwp_net_t"], p["ledger_margin_MM"]), xytext=(5, dy), textcoords="offset points",
                    fontsize=8.5, fontweight="bold")
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel("Net GWP with the corrected baseline (t CO₂e/yr)")
    ax.set_ylabel("Annual margin (MM COP/yr)")
    ax.set_title("(a) Front: 1 = max. margin, " + str(len(pts)) + " = min. GWP\n(numbers as in Table 5.9.0a)",
                 fontsize=9.5)
    a0, a1 = pts[0], pts[1]
    bx.plot([a1["gwp_net_t"], a0["gwp_net_t"]], [a1["ledger_margin_MM"], a0["ledger_margin_MM"]], "o-",
            color=PAL["teal"], lw=1.8, ms=6)
    for p in (a0, a1):
        bx.plot([p["gwp_net_t"]] * 2, [p["ledger_margin_MM"], p["dual_MM"]], color=PAL["teal"], lw=1.0, alpha=0.6)
    g0 = a0["gwp_net_t"]
    xx = [a1["gwp_net_t"] - 15, g0 + 10]
    bx.plot(xx, [a0["ledger_margin_MM"] - 0.25 * (g0 - x) for x in xx], "--", color=PAL["amber"], lw=1.2,
            label="slope 250,000 COP/t")
    bx.annotate(f"1: NPV {a0['NPV_MM']:+,.0f}", (g0, a0["ledger_margin_MM"]), xytext=(-62, -24),
                textcoords="offset points", fontsize=8)
    bx.annotate(f"2: NPV {a1['NPV_MM']:+,.0f}", (a1["gwp_net_t"], a1["ledger_margin_MM"]), xytext=(6, -22),
                textcoords="offset points", fontsize=8)
    sg = h["segments"][0]
    bx.text(0.04, 0.95, f"{sg['abated_t']:,.0f} t at {sg['mac_lo_COP_t']:,.0f}–{sg['mac_hi_COP_t']:,.0f} COP/t\n"
                        f"on the margin; {sg['mac_npv_COP_t']:,.0f} COP/t on the NPV",
            transform=bx.transAxes, fontsize=7.8, va="top")
    bx.legend(fontsize=7.5, loc="lower right")
    bx.set_xlabel("Net GWP (t CO₂e/yr)")
    bx.set_title("(b) First segment", fontsize=9.5)
    fig.tight_layout()
    _save(fig, "fig_v15_15_h3_front.png")


def fig_16_supply_sweep(db):
    s = db.get("W_marcas_pendientes", {}).get("supply")
    if not s:
        return
    c = db["A_core"]["central_no_spec"]
    rows = sorted(s["rows"] + [dict(supply_mult=1.0, NPV_MM=c["tea"]["NPV_MM"], fruit_t=c["products"]["fruta_t"])],
                  key=lambda r: r["supply_mult"])
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    x = [r["supply_mult"] for r in rows]
    ax.plot(x, [r["NPV_MM"] for r in rows], "o-", color=PAL["navy"], label="NPV (MM COP)")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xlabel("Fruit supply relative to the 2022 Chocó registry (×)")
    ax.set_ylabel("NPV (MM COP)")
    ax2 = ax.twinx()
    ax2.plot(x, [r["fruit_t"] for r in rows], "s--", color=PAL["amber"], label="Fruit bought (t/yr)")
    ax2.set_ylabel("Fruit bought (t/yr)")
    ax2.spines["right"].set_visible(True)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=7.8, loc="lower right")
    ax.set_title("Primary base case: supply-scale sweep (each point re-optimized)")
    _save(fig, "fig_v15_16_supply_sweep.png")


if __name__ == "__main__":
    db = json.load(open(RES_JSON, encoding="utf-8"))
    fig_12_base_design(db)
    fig_13_base_flows(db)
    fig_14_base_schedule(db)
    fig_15_h3_front(db)
    fig_16_supply_sweep(db)
