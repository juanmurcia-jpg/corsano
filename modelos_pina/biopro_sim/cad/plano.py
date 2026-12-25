"""
Plano de distribución en planta del caso base (vista superior a escala) a partir de layout_caso_base.json.
Uso: python3 plano_caso_base.py layout_caso_base.json CARPETA_SALIDA [en|es ...]
Salidas: fig_v15_17_base_layout_<idioma>.png / .svg / .pdf  (estilo de las figuras v15 de la tesis).
"""
import json
import math
import textwrap
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.titlesize": 10.5,
                     "axes.titleweight": "bold", "figure.facecolor": "white", "savefig.dpi": 300,
                     "savefig.bbox": "tight"})
NAVY, SLATE = "#1B365D", "#475569"
ZONE_COL = {   # (relleno de zona, color de equipo / borde)
    "fruit": ("#FEF3C7", "#B45309"), "pulp": ("#FFEDD5", "#C2410C"), "wine": ("#EDE9FE", "#6D28D9"),
    "vinegar": ("#FDE8D8", "#9A3412"), "crown": ("#DCFCE7", "#15803D"), "flour": ("#FEF9C3", "#A16207"),
    "enzyme": ("#E0F2FE", "#0369A1"), "util": ("#E2E8F0", "#334155"), "store": ("#F1F5F9", "#475569"),
    "compost": ("#ECFCCB", "#4D7C0F"), "neutral": ("#F8FAFC", "#64748B"), "lpg": ("#FEE2E2", "#B91C1C"),
    "water": ("#CFFAFE", "#0E7490"),
}
FLOW_COL = {"fruit": "#B45309", "pulp": "#C2410C", "wine": "#6D28D9", "vinegar": "#9A3412", "peel": "#D97706",
            "cake": "#A16207", "flour": "#A16207", "crown": "#15803D", "enzyme": "#0369A1", "heat": "#B91C1C",
            "waste": "#4D7C0F", "water": "#0E7490", "dispatch": NAVY}
TXT = {
    "en": dict(title="Primary base case: conceptual plant layout (plan view, to scale)",
               sub="Equipment of Table 5.1.0a; footprints, separations, stores and roads are assumptions [S] "
                   "(conceptual layout, not detailed engineering; site layout needs WP8 data).",
               eqlist="Equipment and items (number on the plan; [S] = assumed item or footprint)", zones="Zones", total="Zones (without roads)", lot="Site", legend_s="grey number = assumed item [S]; tank circles = diameter to scale",
               crit="Layout criteria",
               notes=["Wet material moves west to east without crossings: reception → wet hall → cellar → vinegar.",
                      "Peel juice passes the cold bromelain module before the peel-juice fermenters.",
                      "Boiler next to the dryer, its main heat user; crown store at the west edge.",
                      "Acetifier, cellar and utilities close together: aeration and chillers on genset + UPS.",
                      "Bulk vinegar loads from the tanks onto the truck road; cased wine and flour dispatch east.",
                      "LPG fenced and separated; compost and effluent to the south (check prevailing wind)."],
               north="N"),
    "es": dict(title="Caso base primario: distribución conceptual en planta (vista superior, a escala)",
               sub="Equipos de la Tabla 5.1.0a; huellas, separaciones, bodegas y vías son supuestos [S] "
                   "(distribución conceptual, no ingeniería de detalle; el plano de sitio requiere datos del WP8).",
               eqlist="Equipos y elementos (número en el plano; [S] = elemento o huella supuesta)", zones="Zonas", total="Zonas (sin vías)", lot="Lote", legend_s="número gris = elemento supuesto [S]; los círculos de tanque tienen su diámetro a escala",
               crit="Criterios de distribución",
               notes=["El material húmedo avanza de oeste a este sin cruces: recepción → nave → bodega → vinagre.",
                      "El jugo de cáscara pasa por el módulo frío de bromelaína antes de sus fermentadores.",
                      "La caldera queda junto al secador, su mayor usuario de calor; la corona al borde oeste.",
                      "Acetificador, bodega y servicios juntos: aireación y chillers con grupo + UPS.",
                      "El vinagre a granel se carga desde los tanques a la vía; vino en cajas y harina salen al este.",
                      "GLP cercado y separado; compostaje y efluentes al sur (verificar el viento dominante)."],
               north="N"),
}


def fmt(v):
    return f"{v:,.0f}".replace(",", " ")


def draw_panel(fig, T, zone_area, W, H):
    # panel derecho
    px = fig.add_axes([0.71, 0.33, 0.28, 0.62])
    px.axis("off")
    px.set_xlim(0, 1)
    px.set_ylim(1, 0)
    # norte y escala
    px.add_patch(Polygon([(0.08, 0.02), (0.11, 0.10), (0.08, 0.085), (0.05, 0.10)], closed=True, fc=NAVY))
    px.text(0.08, 0.125, T["north"], ha="center", fontsize=11, weight="bold", color=NAVY)
    y = 0.17
    px.text(0, y, T["zones"], fontsize=10, weight="bold", color=NAVY)
    tot = 0
    for name, a, key in zone_area:
        y += 0.031
        fill, edge = ZONE_COL[key]
        px.add_patch(Rectangle((0, y - 0.011), 0.04, 0.02, fc=fill, ec=edge, lw=0.9))
        px.text(0.06, y, name, fontsize=7.6, va="center")
        px.text(1.0, y, f"{fmt(a)} m²", fontsize=7.6, va="center", ha="right")
        tot += a
    y += 0.03
    px.plot([0, 1], [y - 0.012] * 2, color="#9CA3AF", lw=0.8)
    px.text(0.06, y + 0.005, T["total"], fontsize=7.8, weight="bold", va="center")
    px.text(1.0, y + 0.005, f"{fmt(tot)} m²", fontsize=7.8, weight="bold", va="center", ha="right")
    y += 0.03
    px.text(0.06, y, T["lot"], fontsize=7.8, weight="bold", va="center")
    px.text(1.0, y, f"{fmt(W * H)} m² ({W:g} × {H:g} m)", fontsize=7.8, weight="bold", va="center", ha="right")
    y += 0.06
    px.text(0, y, T["crit"], fontsize=10, weight="bold", color=NAVY)
    y += 0.025
    for n in T["notes"]:
        lines = textwrap.wrap("• " + n, 70)
        px.text(0, y, "\n".join(lines), fontsize=7.2, va="top", color="#334155", linespacing=1.25)
        y += 0.0205 * len(lines) + 0.011
    y += 0.02


def draw(spec, lang, outdir, thesis=False):
    """thesis=True: versión vertical para la tesis (6,5 in de ancho), sin título ni panel de criterios."""
    T = TXT[lang]
    fs = 1.15 if thesis else 1.0
    L = spec["lot"]
    W, H = L["w"], L["h"]
    if thesis:
        fig = plt.figure(figsize=(9.0, 10.6))
        ax = fig.add_axes([0.0, 0.43, 1.0, 0.56])
    else:
        fig = plt.figure(figsize=(16.5, 13.2))
        ax = fig.add_axes([0.03, 0.33, 0.66, 0.62])
    ax.set_xlim(-6, W + 4)
    ax.set_ylim(H + 3.5, -5.5)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Rectangle((0, 0), W, H, fc="white", ec=NAVY, lw=1.8, zorder=0))
    for ri, r in enumerate(L["roads"]):
        ax.add_patch(Rectangle((0, r["y"]), W, r["h"], fc="#E5E7EB", ec="none", zorder=1))
        ax.plot([0.5, W - 0.5], [r["y"] + r["h"] / 2] * 2, ls=(0, (6, 5)), color="#9CA3AF", lw=1.0, zorder=1)
        ax.text(r.get("lab_x", (40, 52)[ri % 2]), r["y"] + r["h"] / 2 + 0.35, r[lang], ha="center", fontsize=7.5 * fs, color="#6B7280",
                zorder=2, style="italic")
        ax.plot([0, 0], [r["y"] + 0.4, r["y"] + r["h"] - 0.4], color="white", lw=4, zorder=2)
    zfs = 7.4 if not thesis else 7.6
    ptm = ax.get_position().width * fig.get_figwidth() * 72 / 84.0     # puntos por metro en el plano
    zone_area = []
    zmap = {z["id"]: z for z in spec["zones"]}
    for z in spec["zones"]:
        fill, edge = ZONE_COL[z["color"]]
        ax.add_patch(Rectangle((z["x"], z["y"]), z["w"], z["h"], fc=fill, ec=edge, lw=1.3, alpha=0.75, zorder=2))
        nm = "\n".join(textwrap.wrap(z["name_" + lang], max(8, int(z["w"] * ptm / (0.64 * zfs)))))
        ax.text(z["x"] + 0.35, z["y"] + 0.35, nm, fontsize=zfs, weight="bold", color=edge, zorder=10,
                va="top", linespacing=0.95,
                bbox=dict(boxstyle="square,pad=0.12", fc=fill, ec="none", alpha=0.9))
        zone_area.append((z["name_" + lang], z["w"] * z["h"], z["color"]))
    tags = {}
    for e in spec["equipment"]:
        fill, edge = ZONE_COL[zmap[e["zone"]]["color"]]
        assumed = e["src"] == "S"
        if e["kind"] == "tank":
            ax.add_patch(Circle((e["cx"], e["cy"]), e["D"] / 2, fc="white", ec=edge, lw=1.2, zorder=4))
            ax.add_patch(Circle((e["cx"], e["cy"]), e["D"] / 2 * 0.82, fc=fill, ec="none", zorder=4))
            x, y, lab_y = e["cx"], e["cy"], e["cy"] + e["D"] / 2 + 0.55
        else:
            fc = {"pallet": "#FFFFFF", "pile": fill, "wetland": "#BBF7D0", "stall": "none", "room": "#FFFFFF"}.get(
                e["kind"], "white")
            hatch = {"pile": "////", "wetland": "..."}.get(e["kind"])
            ax.add_patch(Rectangle((e["x"], e["y"]), e["w"], e["h"], fc=fc, ec=edge, lw=0.9 if e["kind"] == "pallet"
                                   else 1.1, hatch=hatch, zorder=4))
            x, y = e["x"] + e["w"] / 2, e["y"] + e["h"] / 2
            lab_y = None
        key = (e["label_" + lang], e["kind"]) if e["kind"] in ("pallet", "pile", "stall") else e["id"]
        if key not in tags:
            tags[key] = (len(tags) + 1, e)
            n = tags[key][0]
            small = (e["kind"] == "tank" and e["D"] < 1.2) or (e["kind"] != "tank" and min(e["w"], e["h"]) < 1.1)
            if e["kind"] in ("pallet", "pile", "stall"):
                tx, ty = e["x"] - 0.15, e["y"] - 0.15
            elif small:
                tx, ty = (x + e["D"] / 2 + 0.45, y) if e["kind"] == "tank" else (e["x"] + e["w"] + 0.45, y)
            else:
                tx, ty = x, y
            ax.text(tx, ty, str(n), fontsize=5.8 * fs, ha="center", va="center", zorder=11,
                    color="#6B7280" if assumed else "black", weight="bold",
                    bbox=dict(boxstyle="circle,pad=0.18", fc="white", ec=edge, lw=0.6))
    for f in spec["flows"]:
        pts = f["pts"]
        c = FLOW_COL[f["key"]]
        xs, ys = zip(*pts)
        ax.plot(xs[:-1] + (xs[-1],), ys[:-1] + (ys[-1],), color=c, lw=1.6, alpha=0.9,
                ls=(0, (4, 3)) if f["dash"] else "-", zorder=5, solid_capstyle="round")
        ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=11, color=c, lw=0,
                                     zorder=5))
        if f["label_" + lang]:
            segs = [(a, b, math.dist(a, b)) for a, b in zip(pts[:-1], pts[1:])]
            t = f["at"] * sum(s[2] for s in segs)
            for a, b, Ls in segs:
                if t <= Ls:
                    px, py = a[0] + (b[0] - a[0]) * t / max(Ls, 1e-9), a[1] + (b[1] - a[1]) * t / max(Ls, 1e-9)
                    break
                t -= Ls
            ax.text(px, py, f["label_" + lang], fontsize=6.4 * fs, color=c, ha="center", va="center", zorder=8,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    # cotas
    ax.annotate("", xy=(W, -2.2), xytext=(0, -2.2), arrowprops=dict(arrowstyle="<->", color=SLATE, lw=0.9))
    ax.text(W / 2, -2.7, f"{W:g} m", ha="center", fontsize=8 * fs, color=SLATE)
    ax.annotate("", xy=(-2.4, H), xytext=(-2.4, 0), arrowprops=dict(arrowstyle="<->", color=SLATE, lw=0.9))
    ax.text(-3.0, H / 2, f"{H:g} m", ha="center", va="center", rotation=90, fontsize=8 * fs, color=SLATE)
    if not thesis:
        ax.set_title(T["title"], loc="left", fontsize=12, color=NAVY, pad=18)
        ax.text(0, -4.3, T["sub"], fontsize=7.8, color=SLATE)
    else:                                            # norte dentro del plano, a la derecha del lote
        ax.add_patch(Polygon([(W + 2.2, -4.6), (W + 3.2, -1.6), (W + 2.2, -2.1), (W + 1.2, -1.6)], closed=True,
                             fc=NAVY, zorder=6))
        ax.text(W + 2.2, -0.6, T["north"], ha="center", va="center", fontsize=9, weight="bold", color=NAVY)
    tot = sum(a_ for _, a_, _ in zone_area)
    if not thesis:
        draw_panel(fig, T, zone_area, W, H)
    # escala exacta: barra de 20 m dibujada en el plano, bajo la cota norte
    ax.plot([W - 20, W], [H + 2.2] * 2, color=NAVY, lw=2.5)
    for xx in (W - 20, W - 10, W):
        ax.plot([xx, xx], [H + 1.7, H + 2.7], color=NAVY, lw=1)
    ax.text(W - 20, H + 3.3, "0", fontsize=7 * fs, ha="center")
    ax.text(W, H + 3.3, "20 m", fontsize=7 * fs, ha="center")
    ncol = 4 if thesis else 5
    lx = fig.add_axes([0.01, 0.0, 0.98, 0.41] if thesis else [0.03, 0.01, 0.95, 0.30])
    lx.axis("off")
    lx.set_xlim(0, ncol)
    lx.set_ylim(1, 0)
    m = spec["meta"]
    if lang == "en":
        basis = (f"Basis: {fmt(m['fruta_t'])} t/yr fruit (peak {m['pico_fruta_t_dia']} t/day), "
                 f"{fmt(m['botellas'])} bottles, {fmt(m['vinagre_m3'])} m³ bulk vinegar, {m['harina_t']} t flour, "
                 f"{fmt(m['bromelaina_kg'])} kg crude bromelain; storage tanks wine {m['guarda_vino']}, "
                 f"vinegar {m['guarda_vinagre']}.")
    else:
        basis = (f"Base: {fmt(m['fruta_t'])} t/año de fruta (pico {str(m['pico_fruta_t_dia']).replace('.', ',')} t/día), "
                 f"{fmt(m['botellas'])} botellas, {fmt(m['vinagre_m3'])} m³ de vinagre a granel, {str(m['harina_t']).replace('.', ',')} t "
                 f"de harina, {fmt(m['bromelaina_kg'])} kg de bromelaína cruda; guarda de vino {m['guarda_vino']}, "
                 f"de vinagre {m['guarda_vinagre']}.")
    if thesis:
        basis = "\n".join(textwrap.wrap(basis, 125))
    lfs = 1.18 if thesis else 1.0
    lx.text(0, 0.0, T["eqlist"], fontsize=10, weight="bold", color=NAVY, va="top")
    lx.text(0, 0.05, basis, fontsize=7.4 * lfs, va="top", color="#334155")
    lx.text(0, 0.135 if thesis else 0.11, T["legend_s"], fontsize=7.2 * lfs, va="top", color="#6B7280", style="italic")
    items = sorted(tags.values(), key=lambda t: t[0])
    colw = lx.get_position().width * fig.get_figwidth() / ncol         # pulgadas por columna
    noff, loff = 0.07 / colw, 0.17 / colw
    y0 = 0.22 if thesis else 0.18
    if thesis:                                       # 3 columnas de equipos + columna de zonas
        per = math.ceil(len(items) / 3)
        zx = 3.0
        lx.text(zx + 0.02, y0 - 0.01, T["zones"], fontsize=8.4, weight="bold", color=NAVY, va="center")
        zy = y0 + 0.035
        for name, a_, key in zone_area:
            fill, edge = ZONE_COL[key]
            lx.add_patch(Rectangle((zx + 0.02, zy - 0.009), 0.06, 0.018, fc=fill, ec=edge, lw=0.7))
            lx.text(zx + 0.11, zy, name, fontsize=6.6, va="center")
            lx.text(zx + 0.99, zy, f"{fmt(a_)} m²", fontsize=6.6, va="center", ha="right")
            zy += 0.043
        lx.plot([zx + 0.02, zx + 0.99], [zy - 0.022] * 2, color="#9CA3AF", lw=0.6)
        lx.text(zx + 0.11, zy, T["total"], fontsize=6.8, weight="bold", va="center")
        lx.text(zx + 0.99, zy, f"{fmt(tot)} m²", fontsize=6.8, weight="bold", va="center", ha="right")
        zy += 0.04
        lx.text(zx + 0.11, zy, T["lot"], fontsize=6.8, weight="bold", va="center")
        lx.text(zx + 0.99, zy, f"{fmt(W * H)} m²", fontsize=6.8, weight="bold", va="center", ha="right")
    else:
        per = math.ceil(len(items) / 5)
    for i, (n, e) in enumerate(items):
        col, row = divmod(i, per)
        yy = y0 + row * ((0.99 - y0) / per)
        fill, edge = ZONE_COL[zmap[e["zone"]]["color"]]
        lx.text(col + noff, yy, str(n), fontsize=6.4 * lfs, ha="center", va="center", weight="bold",
                color="#6B7280" if e["src"] == "S" else "black",
                bbox=dict(boxstyle="circle,pad=0.15", fc="white", ec=edge, lw=0.6))
        lab = e["label_" + lang] + (" [S]" if e["src"] == "S" else "")
        lx.text(col + loff, yy, lab, fontsize=6.6 * lfs, va="center",
                color="#6B7280" if e["src"] == "S" else "black")
    base = os.path.join(outdir, "fig_v15_17_base_layout" if thesis else f"fig_v15_17_base_layout_{lang}")
    for ext in ("png", "svg", "pdf"):
        fig.savefig(f"{base}.{ext}")
    plt.close(fig)
    return base, tot


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for lang in (sys.argv[3:] or ["en", "es"]):
        if lang == "tesis":                          # figura de la tesis (en inglés, sin sufijo de idioma)
            print(draw(spec, "en", out, thesis=True))
        else:
            print(draw(spec, lang, out))
