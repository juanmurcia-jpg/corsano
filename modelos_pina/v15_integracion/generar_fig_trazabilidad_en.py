"""
generar_fig_trazabilidad_en.py — Publication-Grade 300-DPI English Traceability Map (Figure 1.2)
=================================================================================================
Generates figs/en/fig_v15_00b_traceability_roadmap.png mapping:
  Col 1: Hypotheses (H1-H5)
  Col 2: Specific Objectives (O1-O7)
  Col 3: Dissertation Chapters & Appendices (Ch. 1-Ch. 6 + App. A-F)
  Col 4: Scientific & Engineering Contributions (C1-C8 + V1-V5)
Plus a bottom compendium strip showing Q1 Article alignment (Section 1.7).
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, PathPatch
from matplotlib.path import Path

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
OUT_PNG = os.path.join(PARENT, "figs", "en", "fig_v15_00b_traceability_roadmap.png")

# Publication color palette (harmonized with fig_v15_01..08 and Fig 1.1)
NAVY = "#1B365D"
TEAL = "#0F766E"
BLUE = "#1D4ED8"
SLATE = "#334155"
MUTED = "#64748B"
AMBER = "#B45309"
CRIMSON = "#B91C1C"
PURPLE = "#6D28D9"
BG_LIGHT = "#F8FAFC"
BORDER = "#CBD5E1"


def draw_bezier(ax, x1, y1, x2, y2, color, alpha=0.32, lw=1.15, zorder=1):
    cx = 0.5 * (x1 + x2)
    verts = [(x1, y1), (cx, y1), (cx, y2), (x2, y2)]
    codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4]
    patch = PathPatch(Path(verts, codes), facecolor="none", edgecolor=color, lw=lw, alpha=alpha, zorder=zorder)
    ax.add_patch(patch)


def draw_card(ax, x, y, w, h, code, title, sub, accent, fill="#FFFFFF", badge_bg=None, compact=False):
    # Outer box
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.004,rounding_size=0.008",
        facecolor=fill, edgecolor=BORDER, linewidth=0.9, zorder=3
    )
    ax.add_patch(box)
    # Left accent bar
    bar = FancyBboxPatch(
        (x, y), 0.006, h,
        boxstyle="round,pad=0.0,rounding_size=0.003",
        facecolor=accent, edgecolor="none", zorder=4
    )
    ax.add_patch(bar)

    if compact:
        ax.text(x + 0.011, y + h * 0.52, code, fontsize=7.0, fontweight="bold",
                color=accent, va="center", ha="left", zorder=5, family="DejaVu Sans")
        c_off = 0.044 if len(code) <= 4 else 0.058
        ax.text(x + c_off, y + h * 0.52, title, fontsize=6.6, fontweight="bold",
                color="#0F172A", va="center", ha="left", zorder=5, family="DejaVu Sans")
    else:
        # Code + Title on top line
        ax.text(x + 0.012, y + h * 0.72, code, fontsize=7.8, fontweight="bold",
                color=accent, va="center", ha="left", zorder=5, family="DejaVu Sans")
        code_offset = 0.050 if len(code) <= 4 else 0.068
        ax.text(x + code_offset, y + h * 0.72, title, fontsize=7.4, fontweight="bold",
                color="#0F172A", va="center", ha="left", zorder=5, family="DejaVu Sans")
        # Subtitle below
        ax.text(x + 0.012, y + h * 0.28, sub, fontsize=6.4, color=SLATE,
                va="center", ha="left", zorder=5, family="DejaVu Sans")


def build_figure():
    fig, ax = plt.subplots(figsize=(15.5, 9.4), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Title Banner
    ax.text(0.5, 0.968, "Dissertation Structural Traceability: Hypotheses, Objectives, Chapters, and Contributions",
            ha="center", va="center", fontsize=14.5, fontweight="bold", color=NAVY, family="DejaVu Sans")
    ax.text(0.5, 0.938,
            "Unified Version 3 (Model Architecture v15)  ·  5 Confirmed Hypotheses (H1–H5)  ·  7 Objectives (O1–O7)  ·  6 Chapters + 6 Appendices  ·  13 Contributions (C1–C8, V1–V5)",
            ha="center", va="center", fontsize=8.8, style="italic", color=SLATE, family="DejaVu Sans")

    # Column geometry (generous Col 4 width so no text nears right border)
    cols = [
        ("1. HYPOTHESES (Sec. 1.4.2)", 0.014, 0.200, CRIMSON),
        ("2. OBJECTIVES (Sec. 1.4.3)", 0.252, 0.205, BLUE),
        ("3. CHAPTERS & APPENDICES", 0.495, 0.212, NAVY),
        ("4. CONTRIBUTIONS (Sec. 1.6)", 0.745, 0.241, TEAL),
    ]
    for label, cx, cw, col in cols:
        hdr = FancyBboxPatch(
            (cx, 0.880), cw, 0.034,
            boxstyle="round,pad=0.002,rounding_size=0.006",
            facecolor=col, edgecolor="none", zorder=3
        )
        ax.add_patch(hdr)
        ax.text(cx + cw / 2, 0.897, label, ha="center", va="center",
                fontsize=8.2, fontweight="bold", color="white", zorder=4, family="DejaVu Sans")

    # Nodes data
    H_nodes = [
        ("H1", "Simultaneous vs. Sequential", "Whole-plant MILP > sequential (-545 vs +38,160 MM)", CRIMSON, "#FFF7F7"),
        ("H2", "Off-Grid Autonomy Cost", "Monotone fossil cut 0–100% (+38.2B to -2.6B COP)", CRIMSON, "#FFF7F7"),
        ("H3", "Margin–Net GWP Pareto", "Non-dominated front (+2,052 to -1,401 t CO2e/yr)", CRIMSON, "#FFF7F7"),
        ("H4", "Demand & Fiscal Shield", "Markets + legal specialties beat 2026 excise shock", CRIMSON, "#FFF7F7"),
        ("H5·v15", "Closed-Loop ZNI Stage 2", "4/7/6-EDO + DES-INOSIM (HL/HG=1.56, <=30s UPS)", PURPLE, "#F5F3FF"),
    ]

    O_nodes = [
        ("O1", "Feedstocks & Registry", "6,146 t fruit + 32,469 t leaves; 193 audited params", BLUE, "#F8FAFC"),
        ("O2", "Kinetics & Unit Models", "M1–M4 trains, 4/7/6-EDO, W1/V1/V2-V3, I3cCarr", BLUE, "#F8FAFC"),
        ("O3", "Exact GDP->MILP Core", "Continuous-time 24p MILP, Moresi linear, HiGHS=SCIP", BLUE, "#F8FAFC"),
        ("O4", "TEA, LCA, Risk & Social", "Burk Excel, AR6 LCA, 2-stage stoch, LHS-PRCC, EVEI", BLUE, "#F8FAFC"),
        ("O5", "Bajo Atrato Optimum", "Balances, H1–H5 proofs, multiscale U/D1/D2/T", BLUE, "#F8FAFC"),
        ("O6", "Design Rules & Policy", "ZOMAC/PDET policy, transferability, DoE WP1–WP8", BLUE, "#F8FAFC"),
        ("O7·v15", "0% Closure, E2 & MGA", "0.0000% FCI gap, Stage-2 cert, Hub F_min, MGA VPNS", PURPLE, "#F5F3FF"),
    ]

    CH_nodes = [
        ("Ch. 1", "Introduction & Framing", "Fig 1.1 choropleth maps, ZNI gap, H1–H5, O1–O7", NAVY, "#F8FAFC"),
        ("Ch. 2", "Data & Unit Models", "Secs 2.1–2.8 (incl. 2.5.6 ODEs, 2.6.8 Spec/Hub); Eqs 2.1–2.7", NAVY, "#F8FAFC"),
        ("Ch. 3", "Simultaneous MILP", "Secs 3.1–3.14 (incl. 3.14 v15 loop); Eqs 3.1–3.37; Fig 3.8", NAVY, "#F8FAFC"),
        ("Ch. 4", "Sustainability & Risk", "Secs 4.1–4.8 (incl. 2026 law, MGA); Eqs 4.1–4.7", NAVY, "#F8FAFC"),
        ("Ch. 5", "Bajo Atrato Results", "Secs 5.1–5.12 (14 v15 tables, Figs 5.1–5.27); E2 NPV +33.9B", NAVY, "#F8FAFC"),
        ("Ch. 6", "Discussion & Roadmap", "Secs 6.1–6.7; Table 6.1 DoE WP1–WP8; v12->v15 closure", NAVY, "#F8FAFC"),
        ("App.A–F", "Formulation & Packages", "Eqs A.1–A.35, 193 refs, Excel TEA, MGA, SuperPro v15", PURPLE, "#F5F3FF"),
    ]

    C_nodes = [
        ("C1", "Whole-plant 4 fractions + leaves + wine opts", TEAL, "#F0FDFA"),
        ("C2", "ZNI energy coupled (boiler, biogas, autonomy)", TEAL, "#F0FDFA"),
        ("C3", "Sugar hub & gasification tested & refuted", TEAL, "#F0FDFA"),
        ("C4", "Market risk (stoch/CVaR) vs energy flexibility", TEAL, "#F0FDFA"),
        ("C5", "Spreadsheet TEA + no-plant LCA + social", TEAL, "#F0FDFA"),
        ("C6 ★", "Central: Exact seasonal MILP + Moresi linear", TEAL, "#CCFBF1"),
        ("C7", "Hierarchical design cost & kinetic coupling", TEAL, "#F0FDFA"),
        ("C8", "Audited parameter registry & auto-checks", TEAL, "#F0FDFA"),
        ("V1·v15", "0.0000% MILP-TEA closure & HiGHS=SCIP", PURPLE, "#F5F3FF"),
        ("V2·v15", "Legal fiscal shield (W1/V1/V2-V3, no BiB)", PURPLE, "#F5F3FF"),
        ("V3·v15", "Closed-loop E1<->E2 ZNI (ODEs+DES 16h)", PURPLE, "#F5F3FF"),
        ("V4·v15", "Green carrageenan I3cCarr & Hub M8/M10/M11", PURPLE, "#F5F3FF"),
        ("V5·v15", "DNP MGA Phase II (+72.8B) + SuperPro + DoE", PURPLE, "#F5F3FF"),
    ]

    # Layout y-positions uniformly within [0.165, 0.862]
    y_top, y_bot = 0.862, 0.165

    def layout_col(items, x, w, compact=False):
        n = len(items)
        span = y_top - y_bot
        gap = 0.011 if not compact else 0.0075
        h = (span - gap * (n - 1)) / n
        pos = {}
        for i, item in enumerate(items):
            y = y_top - (i + 1) * h - i * gap
            if compact:
                code, title, accent, fill = item
                draw_card(ax, x, y, w, h, code, title, "", accent, fill=fill, compact=True)
            else:
                code, title, sub, accent, fill = item
                draw_card(ax, x, y, w, h, code, title, sub, accent, fill=fill, compact=False)
            key = code.split("·")[0].replace(" ★", "")
            pos[key] = (x, x + w, y + h / 2, accent)
        return pos

    pos_H = layout_col(H_nodes, cols[0][1], cols[0][2], compact=False)
    pos_O = layout_col(O_nodes, cols[1][1], cols[1][2], compact=False)
    pos_CH = layout_col(CH_nodes, cols[2][1], cols[2][2], compact=False)
    pos_C = layout_col(C_nodes, cols[3][1], cols[3][2], compact=True)

    # Edges: H -> O
    edges_HO = [
        ("H1", "O2"), ("H1", "O3"), ("H1", "O5"),
        ("H2", "O3"), ("H2", "O4"), ("H2", "O5"),
        ("H3", "O3"), ("H3", "O4"), ("H3", "O5"),
        ("H4", "O4"), ("H4", "O5"), ("H4", "O7"),
        ("H5", "O2"), ("H5", "O3"), ("H5", "O7"),
    ]
    for a, b in edges_HO:
        _, x1, y1, col = pos_H[a]
        x2, _, y2, _ = pos_O[b]
        is_v15 = (a == "H5" or b == "O7")
        draw_bezier(ax, x1, y1, x2, y2, PURPLE if is_v15 else CRIMSON,
                    alpha=0.48 if is_v15 else 0.28, lw=1.4 if is_v15 else 1.05)

    # Edges: O -> CH
    edges_OCH = [
        ("O1", "Ch. 1"), ("O1", "Ch. 2"), ("O1", "App.A–F"),
        ("O2", "Ch. 2"), ("O2", "App.A–F"),
        ("O3", "Ch. 3"), ("O3", "App.A–F"),
        ("O4", "Ch. 4"), ("O4", "App.A–F"),
        ("O5", "Ch. 5"),
        ("O6", "Ch. 6"),
        ("O7", "Ch. 2"), ("O7", "Ch. 3"), ("O7", "Ch. 4"), ("O7", "Ch. 5"), ("O7", "Ch. 6"), ("O7", "App.A–F"),
    ]
    for a, b in edges_OCH:
        _, x1, y1, col = pos_O[a]
        x2, _, y2, _ = pos_CH[b]
        is_v15 = (a == "O7")
        draw_bezier(ax, x1, y1, x2, y2, PURPLE if is_v15 else BLUE,
                    alpha=0.45 if is_v15 else 0.30, lw=1.35 if is_v15 else 1.1)

    # Edges: CH -> C
    edges_CHC = [
        ("Ch. 1", "C1"), ("Ch. 1", "C8"),
        ("Ch. 2", "C1"), ("Ch. 2", "C2"), ("Ch. 2", "C3"), ("Ch. 2", "C7"), ("Ch. 2", "C8"), ("Ch. 2", "V3"), ("Ch. 2", "V4"),
        ("Ch. 3", "C1"), ("Ch. 3", "C2"), ("Ch. 3", "C6"), ("Ch. 3", "C8"), ("Ch. 3", "V1"), ("Ch. 3", "V2"), ("Ch. 3", "V3"),
        ("Ch. 4", "C4"), ("Ch. 4", "C5"), ("Ch. 4", "V2"), ("Ch. 4", "V5"),
        ("Ch. 5", "C3"), ("Ch. 5", "C4"), ("Ch. 5", "C5"), ("Ch. 5", "C6"), ("Ch. 5", "V1"), ("Ch. 5", "V2"), ("Ch. 5", "V3"), ("Ch. 5", "V4"), ("Ch. 5", "V5"),
        ("Ch. 6", "C3"), ("Ch. 6", "V5"),
        ("App.A–F", "C8"), ("App.A–F", "V1"), ("App.A–F", "V3"), ("App.A–F", "V5"),
    ]
    for a, b in edges_CHC:
        _, x1, y1, _ = pos_CH[a]
        x2, _, y2, col = pos_C[b]
        is_v15 = b.startswith("V")
        draw_bezier(ax, x1, y1, x2, y2, PURPLE if is_v15 else TEAL,
                    alpha=0.38 if is_v15 else 0.24, lw=1.25 if is_v15 else 0.95)

    # Bottom Compendium / Q1 Publication Strip (Section 1.7)
    strip_bg = FancyBboxPatch(
        (0.015, 0.022), 0.970, 0.118,
        boxstyle="round,pad=0.004,rounding_size=0.008",
        facecolor=BG_LIGHT, edgecolor=NAVY, linewidth=1.0, zorder=2
    )
    ax.add_patch(strip_bg)
    ax.text(0.028, 0.123, "DUAL MONOGRAPH & Q1 COMPENDIUM ALIGNMENT (Section 1.7) — Anchored by Chapter 1 (Framing & Fig. 1.1) and Chapter 6 (Policy & DoE WP1–WP8)",
            fontsize=7.6, fontweight="bold", color=NAVY, va="center", ha="left", zorder=3, family="DejaVu Sans")

    papers = [
        ("Paper 1 · Fermentation Trains, ODE Stability & Green Bromelain",
         "Scope: Ch. 2 (Secs. 2.5.6, 2.6.8, 2.8) + App. B–C   |   H1, H5 · O1–O2 · C1, C3, C7, V3–V4",
         "Hierarchical cost (M1–M4), 30 s anoxic limit (6-EDO), HL/HG>=1.25 (7-EDO), I3cCarr vs UF.", TEAL),
        ("Paper 2 · Exact Seasonal MILP & Closed-Loop Stage-2 ZNI",
         "Scope: Ch. 3 (Sec. 3.14) + Sec. 5.11 + App. A & F   |   H1, H2, H5 · O3, O7 · C2, C6★, V1, V3",
         "Exact S×h & Moresi MILP, 0.0000% FCI closure, HiGHS=SCIP (0.024%), DES-INOSIM 16 h fluvial.", BLUE),
        ("Paper 3 · Fiscal Shield, Net-Zero LCA, Hub Scaling & MGA-DNP",
         "Scope: Ch. 4 + Ch. 5 (Sec. 5.12) + Ch. 6 + App. D–E   |   H2–H4 · O4–O7 · C4–C5, V2, V4–V5",
         "Legal 2026 fiscal pivot (+34.9B COP), net-negative GWP, Hub F_min, P(NPV>0)=99.8%, VPNS +72.8B.", PURPLE),
    ]
    pw = 0.305
    for idx, (ptitle, pscope, pdesc, pcol) in enumerate(papers):
        px = 0.028 + idx * (pw + 0.015)
        pb = FancyBboxPatch(
            (px, 0.032), pw, 0.078,
            boxstyle="round,pad=0.002,rounding_size=0.006",
            facecolor="white", edgecolor=pcol, linewidth=1.0, zorder=3
        )
        ax.add_patch(pb)
        ax.text(px + 0.008, 0.095, ptitle, fontsize=6.9, fontweight="bold", color=pcol, va="center", ha="left", zorder=4, family="DejaVu Sans")
        ax.text(px + 0.008, 0.071, pscope, fontsize=6.1, fontweight="bold", color="#0F172A", va="center", ha="left", zorder=4, family="DejaVu Sans")
        ax.text(px + 0.008, 0.047, pdesc, fontsize=6.1, color=SLATE, va="center", ha="left", zorder=4, family="DejaVu Sans")

    plt.subplots_adjust(left=0.005, right=0.995, top=0.99, bottom=0.01)
    fig.savefig(OUT_PNG, dpi=300, facecolor="white")
    plt.close(fig)
    print(f"[OK] Saved Figure 1.2 traceability roadmap: {OUT_PNG} ({os.path.getsize(OUT_PNG)/1024:.1f} KB)")


if __name__ == "__main__":
    build_figure()
