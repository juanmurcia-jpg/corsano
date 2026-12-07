"""Módulo de Diagramación Formal de Superestructura v6.2 (Dos Láminas 100 % Español Técnico + Nomenclatura Unificada)."""

SUPERSTRUCTURE_MERMAID = 'flowchart LR\n    classDef feed fill:#E8F5E9,stroke:#1B4D3E,stroke-width:2.2px,color:#1F2925\n    classDef opt fill:#D9F2E6,stroke:#1B4D3E,stroke-width:2.6px,color:#1F2925\n    classDef fisc fill:#E3EFF7,stroke:#2E86AB,stroke-width:2.4px,color:#1F2925\n    classDef ok fill:#F4F8F6,stroke:#1B4D3E,stroke-width:1.6px,color:#1F2925\n    classDef alert fill:#FFF4E5,stroke:#C0392B,stroke-width:1.8px,stroke-dasharray:5 3,color:#1F2925\n    classDef prod fill:#E3EFF7,stroke:#2E86AB,stroke-width:1.6px,color:#1F2925\n    classDef waste fill:#ECEFF1,stroke:#546E7A,stroke-width:1.5px,stroke-dasharray:4 2,color:#263238\n    classDef zond fill:#FBF8F1,stroke:#D4A359,stroke-width:1.8px,color:#1F2925\n\n    S0(["<b>S-101 Piña de Rechazo</b><br/>F_IN = 6.146 t/año (Escala B)<br/>81,2 % H2O | 10,2 % Azúc. | 6,8 % Fib.<br/>[EVA 2022; Murcia 2013]"]):::feed\n\n    subgraph E1["ETAPA 1 — Fraccionamiento (y_1a + y_1b = 1)"]\n        direction TB\n        I1a["<b>I1a: Pelado y Descorazonado (P-101) ★</b><br/>y_1a = 1 | 45 % Pulpa / 40 % C+C / 15 % Cor.<br/>R: Agua lavado (0,5 m³/t) | SW: Efluente"]:::opt\n        I1b["<b>I1b: Prensado Integral sin Pelado</b><br/>y_1b ∈ {0,1} | Anexo extendido"]:::ok\n    end\n\n    subgraph E2["ETAPA 2 — Ruta Pulpa 45 % (y_2w + y_2c + y_2d = y_1a)"]\n        direction TB\n        I2a["<b>I2a: Vino Embotellado 750 mL (sin SO2) ★</b><br/>y_2a = 1 (Ley 1816) | MF 0,2 µm + P-206 + P-209<br/>R: Enz., DAP, vidrio | SW: CO2, lías, CIP"]:::opt\n        I2b["<b>I2b: Vino a Granel / Bag-in-Box ◆</b><br/>y_2b = 1 (D. 1474) | Derivación de P-209<br/>R: Enz., DAP, bolsa BiB | −61 % GWP"]:::fisc\n        I2c["<b>I2c: Jugo Clarificado Frío (MF/UF)</b><br/>y_2c ∈ {0,1} | ⚠ Umbral: ≥3.589 (D.1474) / ≥6.673 COP/L"]:::alert\n        I2d["<b>I2d: Bioetanol de Jugo (DF + Dest.)</b><br/>y_2d ∈ {0,1} | ⚠ Anexo: CAPEX destilación y precio"]:::alert\n    end\n\n    subgraph E3["ETAPA 3 — Cáscara + Corazón 40 % (Punto Crítico EVEI)"]\n        direction TB\n        I3_der["<b>I3_der: Derivación Directa sin UF ★◆</b><br/>y_3_der = 1 | S-304 (4.602 L/lote) → S4 (8 m³)<br/>Lazo E2→E1: +303 MM PEC, +23,4 % vinagre"]:::opt\n        I3e["<b>I3e: Vinagre 5,0 % p/v (P-402→P-405) ★◆</b><br/>y_3e = 1 | 1.243,7 m³/año | P-404 8 m³ (UA=2,2)<br/>R: DAP, aire, dilución | SW: Gas, lías"]:::opt\n        I3a["<b>I3a: UF 2 Etapas + Liofilizador P-306</b><br/>y_3a = 0 (EVEI −37,2) | Umbral: ≥1,53 MM COP/kg"]:::ok\n        I3b["<b>I3b: UF 2 Etapas → Conc. Líquido</b><br/>y_3b ∈ {0,1} | ⚠ Umbral: ≥777 mil COP/kg act."]:::alert\n        I3c["<b>I3c: Micelas Inversas (RME) / Precip.</b><br/>y_3c ∈ {0,1} | ⚠ Anexo: CAPEX RME y solvente"]:::alert\n        I3d["<b>I3d: Fenoles + Secado por Atomización</b><br/>y_3d ∈ {0,1} | ⚠ Anexo: CAPEX atomizador y precio"]:::alert\n    end\n\n    subgraph E4["ETAPA 4 — Tortas Fibrosas (y_4a + y_4b + y_4c = 1)"]\n        direction TB\n        I4a["<b>I4a: Harina Fibra Dietaria (8 % hum.) ★◆</b><br/>y_4a = 1 | P-501 + P-502 (EVEI +9,4 líder)<br/>R: Vapor 3,2 MJ/kg | SW: Vaho húmedo"]:::opt\n        I4c["<b>I4c: Alimento Animal / Ensilaje Húmedo</b><br/>y_4c ∈ {0,1} | ⚠ Umbral: ≥3.026 COP/kg"]:::alert\n        I4b["<b>I4b: SSF Torta Húmeda → Bioetanol</b><br/>y_4b ∈ {0,1} | ⚠ Anexo: costo celulasas y dest."]:::alert\n    end\n\n    subgraph E5["ETAPA 5 — Coronas 15 % y Servicios ZNI (Σ y_5T = 1; y_5e1+y_5e2 = 1)"]\n        direction TB\n        I5d["<b>I5d: Calefacción 100 % GLP ★◆</b><br/>y_5d = 1 (Óptimo costo) | Sin caldera coronas"]:::opt\n        I5a["<b>I5a: Prensa P-503P + Caldera PCI_ar + GLP</b><br/>y_5a ∈ {0,1} | Equilibrio costo si GLP ≥223 COP/MJ"]:::ok\n        I5b["<b>I5b: Caldera PCI_ar + Red Pinch</b><br/>y_5b ∈ {0,1} | ⚠ Entra en Pareto (PEC ≤158 MM)"]:::alert\n        I5c["<b>I5c: Biometanización → Biogás CHP</b><br/>y_5c ∈ {0,1} | ⚠ Anexo: Nm³ CH4/t SV y CAPEX"]:::alert\n        I5e1["<b>I5e1: Generación 100 % Diésel ZNI ★◆</b><br/>y_5e1 = 1 | Pico DES 89,7 kWe (<95 kWe)"]:::opt\n        I5e2["<b>I5e2: Microrred Solar PV + BESS</b><br/>y_5e2 ∈ {0,1} | ⚠ Anexo: CAPEX PV/BESS Chocó"]:::alert\n    end\n\n    subgraph PROD["PRODUCTOS Y GESTIÓN DE EFLUENTES"]\n        direction TB\n        P1(["Vino 750 mL ★ / BiB ◆"]):::prod\n        P4(["Vinagre 5,0 % p/v (1.244 m³)"]):::prod\n        P5(["Harina de Fibra (462 t/año)"]):::prod\n        P2(["Alternativos: Jugo / Bioact. / EtOH"]):::prod\n        PTAR(["PTAR Cerrada (P-504+P-505)<br/>97 % rem. DQO + Compost (285 t)"]):::waste\n    end\n\n    subgraph ZOND["NIVEL 2 — MICROARQUITECTURA INTERNA INTERVALO DE ZONDERVAN (kk)"]\n        direction LR\n        ZM["<b>1. Mezcla de Entrada</b><br/>f_i^kk = Σ F_i^(k,kk) + R_i^kk"]:::zond\n        ZR["<b>2. Reacción</b><br/>f̄_i^kk = f_i^kk + Σ γ·θ·f_key"]:::zond\n        ZS["<b>3. Separación y Reparto</b><br/>f̄̄_i^kk = S_i^kk · f̄_i^kk"]:::zond\n        ZW["<b>4. Residuo y Purga</b><br/>W_i^kk = SW_i^kk · f̄_i^kk"]:::waste\n        ZM --> ZR --> ZS\n        ZR -.-> ZW\n    end\n\n    S0 ==> I1a\n    S0 -.-> I1b\n    I1a ==>|"Pulpa 45 %"| I2a\n    I1a -->|"D. 1474"| I2b\n    I1a -.-> I2c\n    I1a ==>|"C+C 40 %"| I3_der ==> I3e\n    I1a -.-> I3a -.-> I3e\n    I1a -.-> I3b -.-> I3e\n    I2a ==> P1\n    I2b --> P1\n    I3e ==> P4\n    I2a -.-> I4a\n    I3e -.-> I4a\n    I4a ==> P5\n    I5d ==> I4a\n    I1a -.->|"Coronas 15 %"| I5a\n    I1a -.-> I5b\n    I1a -.-> PTAR\n    I3e -.-> PTAR\n'

SUPERSTRUCTURE_DOT = 'digraph Superestructura_Pina_Choco_v62 {\n    graph [\n        rankdir=LR, dpi=300, fontname="DejaVu Sans", fontsize=11, bgcolor="white",\n        splines=ortho, nodesep=0.28, ranksep=0.58, pad="0.25",\n        label=<<B><FONT POINT-SIZE="15" COLOR="#1B4D3E">Superestructura de Biorrefinería Descentralizada de Piña (Bajo Atrato, Chocó — biopro_sim v6.2)</FONT></B><BR/><FONT POINT-SIZE="10" COLOR="#5A6662">Síntesis MILP en Lazo Cerrado (Etapa 1 ↔ Etapa 2 EDO+DES) | Intervalos de Zondervan (kk) | Nomenclatura Unificada y<SUB>k</SUB></FONT>>,\n        labelloc="t"\n    ];\n    node [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=8.5, margin="0.10,0.06"];\n    edge [fontname="DejaVu Sans", fontsize=7.5, color="#2C6E58", arrowsize=0.7];\n\n    S0 [label=<<B>S-101 Piña de Rechazo</B><BR/>F<SUB>IN</SUB> = 6.146 t/año (Escala B)<BR/>81,2 % H<SUB>2</SUB>O | 10,2 % Azúc. | 6,8 % Fibra>, fillcolor="#E8F5E9", color="#1B4D3E", penwidth=2.0];\n\n    subgraph cluster_E1 {\n        label=<<B>ETAPA 1 — Fraccionamiento</B><BR/><FONT POINT-SIZE="8">y<SUB>1a</SUB> + y<SUB>1b</SUB> = 1</FONT>>;\n        style="rounded,filled"; fillcolor="#F5FAF8"; color="#1B4D3E";\n        I1a [label=<<B>I1a: Pelado y Descorazonado (P-101) ★</B><BR/>y<SUB>1a</SUB> = 1 | 45 % Pulpa / 40 % C+C / 15 % Cor.<BR/>R: Agua lavado (3.073 m³/año)>, fillcolor="#D9F2E6", color="#1B4D3E", penwidth=2.2];\n        I1b [label=<<B>I1b: Prensado Integral sin Pelado</B><BR/>y<SUB>1b</SUB> ∈ {0,1} | Anexo extendido>, fillcolor="#FFFFFF", color="#546E7A", style="rounded,filled,dashed"];\n    }\n\n    subgraph cluster_E2 {\n        label=<<B>ETAPA 2 — Ruta Pulpa (45 %)</B><BR/><FONT POINT-SIZE="8">y<SUB>2w</SUB> + y<SUB>2c</SUB> + y<SUB>2d</SUB> = y<SUB>1a</SUB></FONT>>;\n        style="rounded,filled"; fillcolor="#F4F8FB"; color="#2E86AB";\n        I2a [label=<<B>I2a: Vino Embotellado 750 mL (sin SO<SUB>2</SUB>) ★</B><BR/>y<SUB>2a</SUB> = 1 (Ley 1816) | 1.850 m³/año<BR/>R: Enz. 691 kg, DAP 386 kg, vidrio>, fillcolor="#D9F2E6", color="#1B4D3E", penwidth=2.2];\n        I2b [label=<<B>I2b: Vino a Granel / Bag-in-Box ◆</B><BR/>y<SUB>2b</SUB> = 1 (D. 1474) | Derivación P-209<BR/>VPN +8.485 MM | −61 % GWP>, fillcolor="#E3EFF7", color="#2E86AB", penwidth=2.0];\n        I2c [label=<<B>I2c: Jugo Clarificado Frío (MF/UF)</B><BR/>y<SUB>2c</SUB> ∈ {0,1}<BR/><FONT COLOR="#C0392B"><B>⚠ Umbral:</B> ≥3.589 (D.1474) / ≥6.673 COP/L</FONT>>, fillcolor="#FFF4E5", color="#C0392B", style="rounded,filled,dashed"];\n    }\n\n    subgraph cluster_E3 {\n        label=<<B>ETAPA 3 — Cáscara + Corazón (40 %)</B><BR/><FONT POINT-SIZE="8">y<SUB>3a</SUB> + y<SUB>3b</SUB> + y<SUB>3_der</SUB> = 1 ; y<SUB>3e</SUB> = 1</FONT>>;\n        style="rounded,filled"; fillcolor="#FBF8F1"; color="#B7791F";\n        I3_der [label=<<B>I3_der: Derivación Directa sin UF ★◆</B><BR/>y<SUB>3_der</SUB> = 1 | S-304 (4.602 L/lote)<BR/>Lazo E2→E1: +303 MM PEC, +23,4 % vin.>, fillcolor="#D9F2E6", color="#1B4D3E", penwidth=2.2];\n        I3e [label=<<B>I3e: Vinagre 5,0 % p/v (S4 Redim.) ★◆</B><BR/>y<SUB>3e</SUB> = 1 | P-402 2×6 m³, P-404 8 m³ (UA=2,2)<BR/>1.243,7 m³/año | R: DAP 244 kg>, fillcolor="#D9F2E6", color="#1B4D3E", penwidth=2.2];\n        I3a [label=<<B>I3a: UF 2 Etapas + Liofilizador P-306</B><BR/>y<SUB>3a</SUB> = 0 (EVEI −37,2)<BR/>Umbral entrada: ≥1,53 MM COP/kg>, fillcolor="#FFFFFF", color="#546E7A"];\n        I3b [label=<<B>I3b: UF 2 Etapas → Conc. Líquido</B><BR/>y<SUB>3b</SUB> ∈ {0,1}<BR/><FONT COLOR="#C0392B"><B>⚠ Umbral:</B> ≥777 mil COP/kg act.</FONT>>, fillcolor="#FFF4E5", color="#C0392B", style="rounded,filled,dashed"];\n    }\n\n    subgraph cluster_E4 {\n        label=<<B>ETAPA 4 — Tortas Fibrosas</B><BR/><FONT POINT-SIZE="8">y<SUB>4a</SUB> + y<SUB>4c</SUB> = 1</FONT>>;\n        style="rounded,filled"; fillcolor="#F5FAF8"; color="#2C6E58";\n        I4a [label=<<B>I4a: Harina de Fibra Dietaria (8 %) ★◆</B><BR/>y<SUB>4a</SUB> = 1 | 461,8 t/año (EVEI +9,4)<BR/>P-501 + P-502>, fillcolor="#D9F2E6", color="#1B4D3E", penwidth=2.2];\n        I4c [label=<<B>I4c: Ensilaje Húmedo / Alimento Animal</B><BR/>y<SUB>4c</SUB> ∈ {0,1}<BR/><FONT COLOR="#C0392B"><B>⚠ Umbral:</B> ≥3.026 COP/kg húm.</FONT>>, fillcolor="#FFF4E5", color="#C0392B", style="rounded,filled,dashed"];\n    }\n\n    subgraph cluster_E5 {\n        label=<<B>ETAPA 5 — Coronas y Servicios ZNI</B><BR/><FONT POINT-SIZE="8">y<SUB>5a</SUB> + y<SUB>5b</SUB> + y<SUB>5d</SUB> = 1 ; y<SUB>5e1</SUB> = 1</FONT>>;\n        style="rounded,filled"; fillcolor="#F4F6F7"; color="#546E7A";\n        I5d [label=<<B>I5d: Calefacción 100 % GLP ★◆</B><BR/>y<SUB>5d</SUB> = 1 (Óptimo económico)>, fillcolor="#D9F2E6", color="#1B4D3E", penwidth=2.2];\n        I5a [label=<<B>I5a: Prensa P-503P + Caldera PCI<SUB>ar</SUB></B><BR/>y<SUB>5a</SUB> ∈ {0,1} | Equil.: GLP ≥223 COP/MJ>, fillcolor="#FFFFFF", color="#1B4D3E"];\n        I5b [label=<<B>I5b: Caldera PCI<SUB>ar</SUB> + Red Pinch</B><BR/>y<SUB>5b</SUB> ∈ {0,1} | Pareto (−133 t CO<SUB>2</SUB>e)<BR/><FONT COLOR="#C0392B"><B>⚠ Umbral:</B> PEC HEN ≤158 MM COP</FONT>>, fillcolor="#FFF4E5", color="#C0392B", style="rounded,filled,dashed"];\n        I5e1 [label=<<B>I5e1: Generación 100 % Diésel ZNI ★◆</B><BR/>y<SUB>5e1</SUB> = 1 | Pico DES 89,7 kWe>, fillcolor="#D9F2E6", color="#1B4D3E", penwidth=2.0];\n    }\n\n    S0 -> I1a [penwidth=2.2, color="#1B4D3E"];\n    I1a -> I2a [penwidth=2.2, color="#1B4D3E"];\n    I1a -> I2b [penwidth=1.8, color="#2E86AB"];\n    I1a -> I3_der [penwidth=2.2, color="#1B4D3E"];\n    I3_der -> I3e [penwidth=2.2, color="#1B4D3E"];\n    I2a -> I4a [style=dotted]; I3e -> I4a [style=dotted];\n    I5d -> I4a [penwidth=1.8, color="#1B4D3E"];\n}\n'

import os
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch


def render_graphviz_superstructure(base_name: str = "Superestructura_Biorrefineria_Pina_Choco_v62"):
    """
    Compila el código Graphviz DOT en Google Colab / Jupyter / Local con Graphviz instalado:
      !apt-get -qq install graphviz && pip install -q graphviz
    Exporta automáticamente en PDF vectorial (LaTeX/Overleaf), SVG y PNG (300 dpi).
    """
    from graphviz import Source
    grafico = Source(SUPERSTRUCTURE_DOT)
    for fmt in ("pdf", "svg", "png"):
        grafico.render(filename=base_name, format=fmt, cleanup=True)
    try:
        from IPython.display import display
        display(grafico)
    except Exception:
        pass
    return grafico


def _make_helpers(ax):
    def draw_stage(x, y, w, h, title, constraint, fc, ec, t_fs=9.6, c_fs=8.0):
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.30,rounding_size=0.80",
                             facecolor=fc, edgecolor=ec, linewidth=1.7, zorder=1)
        ax.add_patch(box)
        ax.text(x + w/2, y + h - 0.85, title, ha="center", va="top",
                fontsize=t_fs, fontweight="bold", color=ec, family="DejaVu Sans", zorder=2)
        if constraint:
            ax.text(x + w/2, y + h - 2.45, constraint, ha="center", va="top",
                    fontsize=c_fs, style="italic", color="#1F2925", family="DejaVu Sans", zorder=2)

    def draw_card(x, y, w, h, title, line1, line2, ref="", kind="ok", t_fs=8.2, b_fs=7.3, r_fs=6.5):
        styles = {
            "feed":   ("#E8F5E9", "#1B4D3E", "-",  2.2, "#1B4D3E"),
            "opt":    ("#D9F2E6", "#1B4D3E", "-",  2.5, "#143D30"),
            "fisc":   ("#E3EFF7", "#2E86AB", "-",  2.2, "#1B4F72"),
            "ok":     ("#FFFFFF", "#455A64", "-",  1.4, "#263238"),
            "alert":  ("#FFF4E5", "#C0392B", "--", 1.8, "#922B21"),
            "prod":   ("#EDF4F8", "#2E86AB", "-",  1.6, "#1B4F72"),
            "waste":  ("#ECEFF1", "#546E7A", "--", 1.5, "#37474F"),
            "zond":   ("#FFFFFF", "#C68B2C", "-",  1.6, "#7E5109"),
        }
        fc, ec, ls, lw, tc = styles[kind]
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.16,rounding_size=0.50",
                             facecolor=fc, edgecolor=ec, linestyle=ls, linewidth=lw, zorder=4)
        ax.add_patch(box)
        cy = y + h - min(0.55, h * 0.12)
        dy1 = min(1.50, h * 0.30)
        dy2 = min(2.85, h * 0.58)
        ax.text(x + w/2, cy, title, ha="center", va="top",
                fontsize=t_fs, fontweight="bold", color=tc, family="DejaVu Sans", zorder=5)
        if line1:
            ax.text(x + w/2, cy - dy1, line1, ha="center", va="top",
                    fontsize=b_fs, color="#1F2925", family="DejaVu Sans", zorder=5)
        if line2:
            ax.text(x + w/2, cy - dy2, line2, ha="center", va="top",
                    fontsize=b_fs - 0.2, color="#B03A2E" if kind == "alert" else "#37474F",
                    fontweight="bold" if kind in ("alert", "opt", "fisc") else "normal",
                    family="DejaVu Sans", zorder=5)
        if ref:
            ax.text(x + w/2, y + 0.35, ref, ha="center", va="bottom",
                    fontsize=r_fs, style="italic", color="#5A6662", family="DejaVu Sans", zorder=5)
        return {"L": (x, y + h/2), "R": (x + w, y + h/2), "T": (x + w/2, y + h), "B": (x + w/2, y)}

    def arrow(p1, p2, col="#2C6E58", ls="-", lw=1.4, rad=0.0, lbl="", lbl_pos=0.5, lbl_dy=0.5, fs=7.0):
        arr = FancyArrowPatch(
            p1, p2, connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>,head_length=6.0,head_width=3.6",
            color=col, linestyle=ls, linewidth=lw, zorder=3
        )
        ax.add_patch(arr)
        if lbl:
            mx = p1[0] + (p2[0] - p1[0]) * lbl_pos
            my = p1[1] + (p2[1] - p1[1]) * lbl_pos + lbl_dy
            ax.text(mx, my, lbl, ha="center", va="center", fontsize=fs, fontweight="bold",
                    color=col, family="DejaVu Sans",
                    bbox=dict(boxstyle="round,pad=0.16", facecolor="white", edgecolor="none", alpha=0.92), zorder=6)

    def poly_arrow(pts, col="#2C6E58", ls="-", lw=1.4, lbl="", lbl_xy=None, fs=7.0):
        if len(pts) >= 2:
            ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]],
                    color=col, linestyle=ls, linewidth=lw, zorder=3, solid_capstyle="round")
            arr = FancyArrowPatch(
                pts[-2], pts[-1], arrowstyle="-|>,head_length=6.0,head_width=3.6",
                color=col, linestyle=ls, linewidth=lw, zorder=3
            )
            ax.add_patch(arr)
        if lbl and lbl_xy is not None:
            ax.text(lbl_xy[0], lbl_xy[1], lbl, ha="center", va="center", fontsize=fs, fontweight="bold",
                    color=col, family="DejaVu Sans",
                    bbox=dict(boxstyle="round,pad=0.16", facecolor="white", edgecolor="none", alpha=0.92), zorder=6)

    return draw_stage, draw_card, arrow, poly_arrow


def render_executive_superstructure_plate(base_name: str = "Superestructura_Ejecutiva_v62"):
    """
    LÁMINA 1 (Cuerpo Principal de Tesis / Artículo Q1 — 100 % en Español Técnico, Tipografía >= 9 pt en A4):
    Representa el núcleo evaluado en el MILP en Lazo Cerrado (biopro_sim v6.2) resaltando:
      - Ruta Óptima Certificada Ley 1816 (y*_L1816, trazo verde bosque)
      - Ruta de Contingencia Fiscal Decreto 1474 (y*_D1474, trazo azul acero)
      - Microarquitectura de 4 operadores de Zondervan y cuadro de convergencia Etapa 2 → Etapa 1.
    """
    fig, ax = plt.subplots(figsize=(18.5, 11.8), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 68)
    ax.axis("off")

    draw_stage, draw_card, arrow, poly_arrow = _make_helpers(ax)

    # Encabezado académico
    ax.text(50, 66.3, "Superestructura Ejecutiva de Biorrefinería de Piña — Síntesis MILP en Lazo Cerrado (biopro_sim v6.2)",
            ha="center", va="center", fontsize=14.0, fontweight="bold", color="#1B4D3E", family="DejaVu Sans")
    ax.text(50, 64.1, "Bajo Atrato, Chocó (Escala B: 6.146 t/año) | Nomenclatura Unificada y_k | Rutas Óptimas Certificadas en Etapa 2 (EDO + Estabilidad dT/dt + DES N=30)",
            ha="center", va="center", fontsize=9.4, color="#4A5551", family="DejaVu Sans")

    # Materia prima
    n_S0 = draw_card(0.8, 37.5, 11.2, 9.2, "S-101 Piña de Rechazo",
                     "6.146 t/año (base húmeda)\n81,2 % H2O | 10,2 % Azúc.",
                     "6,8 % Fibra | 0,43 % Brom.", "[EVA 2022; Murcia 2013]", kind="feed", t_fs=8.4, b_fs=7.4)

    # Etapa 1
    draw_stage(13.8, 33.5, 13.4, 17.0, "ETAPA 1 — Fraccionamiento", r"$y_{1a} = 1$ (Núcleo MILP)", "#F5FAF8", "#1B4D3E", t_fs=8.8, c_fs=7.6)
    n_I1a = draw_card(14.6, 35.8, 11.8, 10.6, "I1a: Pelado y Descoraz. ★◆",
                      r"$y_{1a} = 1$ (P-101)" + "\n45% Pulpa / 40% C+C / 15% Cor.",
                      "R: Agua lav. (3.073 m³/año)", "[Campos 2020; v5.3]", kind="opt", t_fs=7.8, b_fs=6.9)

    # Etapa 2: Pulpa
    draw_stage(29.4, 42.5, 25.0, 19.6, "ETAPA 2 — Ruta Pulpa (45 %)", r"$y_{2w} + y_{2c} = y_{1a}$ ; $y_{2a}, y_{2b} \leq y_{2w}$", "#F4F8FB", "#2E86AB", t_fs=8.8, c_fs=7.6)
    n_I2a = draw_card(30.3, 52.8, 23.2, 5.4, "I2a: Vino Embotellado 750 mL (sin SO2) ★ [Ópt. Ley 1816]",
                      r"$y_{2a} = 1$ | MF 0,2 µm + P-206 + P-209 (1.850 m³/año)",
                      "R: Enz. 691 kg, DAP 386 kg, vidrio | VPN +28.715 MM", "", kind="opt", t_fs=7.9, b_fs=7.1)
    n_I2b = draw_card(30.3, 46.9, 23.2, 5.2, "I2b: Vino a Granel / Bag-in-Box ◆ [Ópt. Decreto 1474]",
                      r"$y_{2b} = 1$ | Derivación de P-209 (sin impuesto al consumo)",
                      "VPN +8.485 MM (+52.773 MM rescate) | −61 % GWP", "", kind="fisc", t_fs=7.9, b_fs=7.1)
    n_I2c = draw_card(30.3, 43.0, 23.2, 3.4, "I2c: Jugo Clarificado Frío (MF 0,2 µm) [Paramétrica]",
                      r"$y_{2c} \in \{0,1\}$ | ⚠ Umbral: ≥ 3.589 (D.1474) / ≥ 6.673 COP/L (L.1816)",
                      "", "", kind="alert", t_fs=7.5, b_fs=6.6)

    # Etapa 3: Cáscara + Corazón
    draw_stage(29.4, 18.8, 25.0, 21.8, "ETAPA 3 — Cáscara + Corazón (40 %)", r"$y_{3a} + y_{3b} + y_{3\_der} = 1$ ; $y_{3e} = 1$", "#FBF8F1", "#B7791F", t_fs=8.8, c_fs=7.6)
    n_I3a = draw_card(30.3, 33.4, 11.2, 3.6, "I3a: UF + Liofiliz. P-306",
                      r"$y_{3a} = 0$ (EVEI −37,2)", "Umbral ≥ 1,53 MM/kg", "", kind="ok", t_fs=7.4, b_fs=6.7)
    n_I3b = draw_card(42.3, 33.4, 11.2, 3.6, "I3b: UF → Líquido",
                      r"$y_{3b} \in \{0,1\}$ (sin P-306)", "⚠ ≥ 777 mil COP/kg", "", kind="alert", t_fs=7.4, b_fs=6.7)
    n_I3der = draw_card(30.3, 26.8, 23.2, 5.6, "I3_der: Derivación Directa sin UF ★◆ [Lazo E2 → E1]",
                        r"$y_{3\_der} = 1$ | S-304 (4.602 L/lote) directo a S4 redimensionada",
                        "Redim. S4: +303 MM PEC, +21 MWh → +23,4 % vinagre real", "", kind="opt", t_fs=7.9, b_fs=7.0)
    n_I3e = draw_card(30.3, 19.8, 23.2, 5.6, "I3e: Vinagre de Piña 5,0 % p/v (S4 Redimensionada) ★◆",
                      r"$y_{3e} = 1$ | P-402 (2×6 m³) → P-404 (8 m³, UA=2,2) → P-405",
                      "1.243,7 m³/año | R: DAP 244 kg, aire, dilución 220 m³", "", kind="opt", t_fs=7.9, b_fs=7.0)

    # Etapa 4: Tortas Fibrosas
    draw_stage(57.4, 42.5, 20.6, 19.6, "ETAPA 4 — Tortas Fibrosas", r"$y_{4a} + y_{4c} = 1$", "#F5FAF8", "#2C6E58", t_fs=8.8, c_fs=7.6)
    n_I4a = draw_card(58.3, 49.4, 18.8, 8.6, "I4a: Harina de Fibra Dietaria ★◆",
                      r"$y_{4a} = 1$ | Secador P-501 + Molino" + "\n461,8 t/año (8 % hum.)",
                      "Líder eco-eficiencia (EVEI +9,4)\nR: Vapor 3,2 MJ/kg agua", "", kind="opt", t_fs=8.0, b_fs=7.1)
    n_I4c = draw_card(58.3, 43.4, 18.8, 4.9, "I4c: Ensilaje Húmedo [Param.]",
                      r"$y_{4c} \in \{0,1\}$ (cero secado térmico)", "⚠ Umbral: ≥ 3.026 COP/kg húm.", "", kind="alert", t_fs=7.6, b_fs=6.9)

    # Etapa 5: Coronas y Servicios ZNI
    draw_stage(57.4, 18.8, 20.6, 21.8, "ETAPA 5 — Servicios ZNI", r"$y_{5a}+y_{5b}+y_{5d}=1$ ; $y_{5e1}=1$", "#F4F6F7", "#546E7A", t_fs=8.8, c_fs=7.6)
    n_I5d = draw_card(58.3, 32.8, 18.8, 4.4, "I5d: Calefacción 100 % GLP ★◆",
                      r"$y_{5d} = 1$ (Óptimo económico puro)", "Sin inversión en caldera coronas", "", kind="opt", t_fs=7.8, b_fs=6.9)
    n_I5a = draw_card(58.3, 28.0, 18.8, 4.1, "I5a: Prensa P-503P + Caldera PCI_ar",
                      r"$y_{5a} \in \{0,1\}$ | 1.875 GJ/año", "Equilibrio costo: GLP ≥ 223 COP/MJ", "", kind="ok", t_fs=7.5, b_fs=6.8)
    n_I5b = draw_card(58.3, 23.5, 18.8, 3.9, "I5b: Caldera + Red Pinch (Pareto)",
                      r"$y_{5b} \in \{0,1\}$ | −133 t CO2e/año", "⚠ Costo puro si PEC HEN ≤ 158 MM", "", kind="alert", t_fs=7.5, b_fs=6.7)
    n_I5e1 = draw_card(58.3, 19.5, 18.8, 3.4, "I5e1: Generación Diésel ZNI ★◆",
                       r"$y_{5e1} = 1$ | Pico DES: 89,7 kWe (<95 kWe)", "", "", kind="opt", t_fs=7.6, b_fs=6.8)

    # Columna Derecha: Productos y Gestión de Efluentes (100 % Español, sin "Sinks"!)
    draw_stage(80.6, 18.8, 18.6, 43.3, "PRODUCTOS Y EFLUENTES", "Salidas Certificadas (Escala B)", "#EDF4F8", "#2E86AB", t_fs=8.6, c_fs=7.4)
    n_P1 = draw_card(81.4, 52.0, 17.0, 6.2, "Vino de Piña (8,33 % v/v)", "1.850 m³/año (ρ = 0,992 kg/L)", "Botella 750 mL ★ / BiB ◆", "", kind="prod", t_fs=8.0, b_fs=7.1)
    n_P2 = draw_card(81.4, 44.2, 17.0, 6.2, "Harina de Fibra Dietaria", "461,8 t/año (8 % humedad)", "Ingreso: 5.263 MM COP/año", "", kind="prod", t_fs=8.0, b_fs=7.1)
    n_P3 = draw_card(81.4, 36.4, 17.0, 6.2, "Vinagre de Piña 5,0 % p/v", "1.243,7 m³/año (+23,4 % real)", "Estable en Mayo (121 m³/mes)", "", kind="prod", t_fs=8.0, b_fs=7.1)
    n_P4 = draw_card(81.4, 28.6, 17.0, 6.0, "Servicios Planta ZNI", "Vapor 3.328 GJ/año (GLP/Pinch)", "Electricidad 359 MWh/año", "", kind="feed", t_fs=8.0, b_fs=7.1)
    n_PTAR = draw_card(81.4, 19.8, 17.0, 7.2, "PTAR Cerrada y Compost", "P-504 + P-505 (97 % rem. DQO)", "Efluente: 4.217 m³/año\nCompost lodos: 285 t/año", "", kind="waste", t_fs=8.0, b_fs=7.0)

    # Flechas limpias por corredores (sin cruces sobre tarjetas!)
    arrow(n_S0["R"], n_I1a["L"], col="#1B4D3E", lw=2.4, lbl=r"$F_{IN}$", lbl_dy=0.9, fs=7.6)
    arrow(n_I1a["R"], (29.4, 55.2), col="#1B4D3E", lw=2.3, rad=-0.06, lbl="Pulpa 45 %", lbl_pos=0.55, lbl_dy=1.6, fs=7.0)
    arrow(n_I1a["R"], (29.4, 49.5), col="#2E86AB", lw=1.9, rad=-0.02)
    arrow(n_I1a["R"], (29.4, 29.6), col="#1B4D3E", lw=2.3, rad=0.06, lbl="C+C (40 %)", lbl_pos=0.50, lbl_dy=-1.3, fs=7.2)
    poly_arrow([(26.4, 36.5), (27.8, 36.5), (27.8, 17.6), (56.0, 17.6), (56.0, 30.0), (57.4, 30.0)],
               col="#546E7A", ls="-.", lw=1.4, lbl="Coronas (15 %)", lbl_xy=(42.0, 17.6), fs=7.0)

    # Cascada interna Etapa 3: Derivación directa -> Vinagre
    arrow(n_I3der["B"], n_I3e["T"], col="#1B4D3E", lw=2.4)
    ax.text(n_I3der["B"][0] + 4.8, 0.5*(n_I3der["B"][1]+n_I3e["T"][1]), "S-304 (4.602 L/lote)", ha="left", va="center", fontsize=6.8, fontweight="bold", color="#1B4D3E", family="DejaVu Sans", bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.92), zorder=6)

    # Tortas hacia Etapa 4
    arrow((54.4, 53.0), (57.4, 53.0), col="#1B4D3E", ls=":", lw=1.8, lbl="Tortas", lbl_dy=0.85, fs=7.0)
    poly_arrow([(54.4, 27.5), (55.9, 27.5), (55.9, 51.0), (57.4, 51.0)], col="#1B4D3E", ls=":", lw=1.6)

    # Productos hacia la columna derecha (corredores superior y central)
    poly_arrow([(54.4, 56.0), (55.8, 56.0), (55.8, 63.0), (79.2, 63.0), (79.2, 55.8), (81.4, 55.8)],
               col="#1B4D3E", lw=2.3, lbl="Vino 750 mL ★ (Ley 1816)", lbl_xy=(67.8, 63.0), fs=7.2)
    poly_arrow([(54.4, 49.5), (55.4, 49.5), (55.4, 41.6), (78.8, 41.6), (78.8, 54.0), (81.4, 54.0)],
               col="#2E86AB", lw=1.9, lbl="Vino BiB ◆ (D. 1474)", lbl_xy=(67.5, 41.6), fs=7.1)
    poly_arrow([(54.4, 22.4), (56.4, 22.4), (56.4, 41.0), (79.4, 41.0), (79.4, 39.5), (81.4, 39.5)],
               col="#1B4D3E", lw=2.2)
    poly_arrow([(78.0, 53.5), (79.6, 53.5), (79.6, 47.3), (81.4, 47.3)], col="#1B4D3E", lw=2.2)
    arrow((78.0, 31.6), n_P4["L"], col="#1B4D3E", lw=1.8)
    arrow((78.0, 22.8), n_PTAR["L"], col="#546E7A", ls="--", lw=1.4, lbl=r"$SW_i$", lbl_dy=0.75, fs=7.0)

    # ---------------- NIVEL 2: MICROARQUITECTURA ZONDERVAN + LEYENDA Y LAZO CERRADO ----------------
    draw_stage(0.8, 0.8, 47.6, 15.6, "NIVEL 2A — Microarquitectura del Intervalo de Zondervan ($kk$)",
               "Cuatro operadores acoplados a la variable binaria $y_{kk} \\in \\{0,1\\}$", "#FBF8F1", "#C68B2C", t_fs=8.8, c_fs=7.6)
    z1 = draw_card(1.8, 3.8, 10.3, 7.6, "1. Mezcla de Entrada", r"$f_i^{kk} = \sum_k F_i^{k,kk} + R_i^{kk}$",
                   r"$R_i^{kk}$ desagregados", r"Big-M: $\sum f_i^{kk} \leq M\,y_{kk}$", kind="zond", t_fs=7.5, b_fs=6.8, r_fs=6.2)
    z2 = draw_card(13.6, 3.8, 10.4, 7.6, "2. Reacción", r"$\bar{f}_i^{kk} = f_i^{kk} + \sum_r \gamma\,\theta\,f_{key}$",
                   "Principal + Secundaria", r"Techo SAT $\leq 0{,}511$ g/g", kind="zond", t_fs=7.5, b_fs=6.8, r_fs=6.2)
    z3 = draw_card(25.5, 3.8, 10.4, 7.6, "3. Separación y Reparto", r"$\overline{\bar{f}}_i^{kk} = S_i^{kk}\,\bar{f}_i^{kk}$",
                   r"$F_i^{kk,k'} = \varepsilon\,\overline{\bar{f}}_i^{kk}$", r"Envío a etapa $j+1$", kind="zond", t_fs=7.5, b_fs=6.8, r_fs=6.2)
    z4 = draw_card(37.4, 3.8, 9.9, 7.6, "4. Residuo y Purga", r"$W_i^{kk} = SW_i^{kk}\,\bar{f}_i^{kk}$",
                   "Efluentes → PTAR", "Lodos → Compostaje", kind="waste", t_fs=7.5, b_fs=6.8, r_fs=6.2)
    arrow(z1["R"], z2["L"], col="#B7791F", lw=1.6)
    arrow(z2["R"], z3["L"], col="#B7791F", lw=1.6)
    arrow(z3["R"], z4["L"], col="#546E7A", ls="--", lw=1.4)

    draw_stage(50.0, 0.8, 49.2, 15.6, "NIVEL 2B — Leyenda, Formulación MILP y Convergencia en Lazo Cerrado",
               "Etapa 1 (HiGHS PWL Q^0,6, error < 0,6 %) ↔ Etapa 2 (EDO + 7-EDO dT/dt + DES N=30 CRN)", "#F8FAF9", "#1B4D3E", t_fs=8.8, c_fs=7.5)
    leg_txt = (
        "★ Ruta Óptima Certificada Ley 1816 (verde): I1a → I2a + I3_der→I3e(8 m³) + I4a + I5d | FCI = 19.789 MM | VPN = +28.715 MM (MILP) / +27.975 MM (DES).\n"
        "◆ Ruta Contingencia Decreto 1474 (azul): sustituye I2a por I2b (Vino a granel/BiB) | FCI = 17.842 MM | VPN = +8.485 MM (MILP) / +7.908 MM (DES) | −61 % GWP.\n"
        "⚠ Borde rojo punteado: rutas paramétricas con vacíos de precio/CAPEX; se reporta el umbral exacto de entrada sin inventar valores puntuales.\n"
        "• Retroalimentación Etapa 2 → Etapa 1: la derivación I3_der eleva +25,6 % el volumen en S4; el redimensionamiento (+303 MM PEC, UA=2,2 kW/K) rescata\n"
        "  +23,4 % de vinagre (1.243,7 m³/año) y estabiliza el margen térmico (HL/HG = 1,63), convergiendo Iteración 1 → Iteración 2 con error determinístico de +0,11 %."
    )
    ax.text(51.2, 11.8, leg_txt, ha="left", va="top", fontsize=7.0, color="#1F2925", family="DejaVu Sans", linespacing=1.48, zorder=4)

    plt.tight_layout(pad=0.2)
    paths = {}
    for fmt in ("pdf", "svg", "png"):
        out_p = f"{base_name}.{fmt}"
        plt.savefig(out_p, dpi=300 if fmt == "png" else None, bbox_inches="tight")
        paths[fmt] = out_p
    plt.close(fig)
    return paths


def render_extended_superstructure_plate(base_name: str = "Superestructura_Extendida_19_Intervalos_v62"):
    """
    LÁMINA 2 (Anexo Apaisado de Tesis — 100 % en Español Técnico, Espacio Completo de Búsqueda):
    Incluye las 21 alternativas/intervalos unificados (MASTER_BINARY_REGISTRY) con umbrales exactos
    de entrada recalibrados (v6.2) anotados directamente en cada tarjeta de alerta [⚠].
    """
    fig, ax = plt.subplots(figsize=(22.0, 14.4), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 70)
    ax.axis("off")

    draw_stage, draw_card, arrow, poly_arrow = _make_helpers(ax)

    ax.text(50, 68.3, "Anexo — Superestructura Extendida Completa (21 Variables Unificadas y_k, Umbrales Recalibrados v6.2)",
            ha="center", va="center", fontsize=14.0, fontweight="bold", color="#1B4D3E", family="DejaVu Sans")
    ax.text(50, 66.2, "Espacio de búsqueda completo (5 Etapas + PTAR Cerrada) | 100 % Español Técnico | Nomenclatura armonizada con MILP (HiGHS), Pyomo y biopro_sim v6.2",
            ha="center", va="center", fontsize=9.1, color="#4A5551", family="DejaVu Sans")

    n_S0 = draw_card(0.8, 37.8, 10.4, 8.4, "S-101 Piña de Rechazo", "6.146 t/año (Escala B)\n81,2 % H2O | 10,2 % Azúc.", "6,8 % Fibra | 0,43 % Brom.", "[EVA 2022; Murcia 2013]", kind="feed", t_fs=7.2, b_fs=6.4, r_fs=5.7)

    # Etapa 1
    draw_stage(13.2, 27.2, 12.8, 29.5, "ETAPA 1 — Fraccionamiento", r"$y_{1a} + y_{1b} = 1$", "#F5FAF8", "#1B4D3E", t_fs=8.4, c_fs=7.2)
    n_I1a = draw_card(13.9, 42.2, 11.4, 7.6, "I1a: Pelado/Descoraz. ★◆", r"$y_{1a} = 1$ | 45/40/15 %", "R: Agua lavado (3.073 m³)", "[Campos 2020; v5.3]", kind="opt", t_fs=7.1, b_fs=6.3, r_fs=5.6)
    n_I1b = draw_card(13.9, 30.0, 11.4, 7.6, "I1b: Prensado Integral", r"$y_{1b} \in \{0,1\}$ | Sin pelado", "Licor integral + Torta", "[Seguí & Fito 2018]", kind="ok", t_fs=7.1, b_fs=6.3, r_fs=5.6)

    # Etapa 2
    draw_stage(28.4, 45.2, 27.4, 17.6, "ETAPA 2 — Ruta Pulpa (45 %)", r"$y_{2w} + y_{2c} + y_{2d} \leq y_{1a}$ ; $y_{2a}, y_{2b} \leq y_{2w}$", "#F4F8FB", "#2E86AB", t_fs=8.4, c_fs=7.2)
    n_I2a = draw_card(29.1, 53.2, 12.5, 5.4, "I2a: Vino 750 mL (sin SO2) ★", r"$y_{2a} = 1$ (Ley 1816) | 1.850 m³", "R: Enz., DAP, vidrio", "[Murcia 2013; L. 1816]", kind="opt", t_fs=7.0, b_fs=6.2, r_fs=5.5)
    n_I2b = draw_card(42.6, 53.2, 12.5, 5.4, "I2b: Vino a Granel / BiB ◆", r"$y_{2b} = 1$ (D. 1474) | Sin P-209", "VPN +8.485 MM | −61 % GWP", "[biopro_sim v6.2]", kind="fisc", t_fs=7.0, b_fs=6.2, r_fs=5.5)
    n_I2c = draw_card(29.1, 46.3, 12.5, 5.6, "I2c: Jugo Clarificado Frío", r"$y_{2c} \in \{0,1\}$ | 28 d a 8 °C", "⚠ ≥3.589 (D.1474) / ≥6.673 COP/L", "[Carneiro 2002; Vaillant]", kind="alert", t_fs=7.0, b_fs=6.1, r_fs=5.5)
    n_I2d = draw_card(42.6, 46.3, 12.5, 5.6, "I2d: Bioetanol de Jugo", r"$y_{2d} \in \{0,1\}$ | Ferm. directa", "⚠ Falta CAPEX dest./tamiz", "[Murcia 2013; Seguí]", kind="alert", t_fs=7.0, b_fs=6.1, r_fs=5.5)

    # Etapa 3
    draw_stage(28.4, 21.8, 27.4, 21.2, "ETAPA 3 — Cáscara + Corazón (40 %) [Punto Crítico EVEI]", r"$y_{3a}+y_{3b}+y_{3c}+y_{3d}+y_{3\_der} = 1$ ; $y_{3e} = 1$", "#FBF8F1", "#B7791F", t_fs=8.0, c_fs=7.0)
    n_I3c = draw_card(29.1, 34.4, 12.5, 4.8, "I3c: Micelas Inversas (RME)", r"$y_{3c} \in \{0,1\}$ | Recup. 78,9 %", "⚠ Falta CAPEX RME/solvente", "[Chaurasiya 2013]", kind="alert", t_fs=6.9, b_fs=6.1, r_fs=5.5)
    n_I3d = draw_card(42.6, 34.4, 12.5, 4.8, "I3d: Fenoles + Atomización", r"$y_{3d} \in \{0,1\}$ | 150 °C, 5 % MD", "⚠ Falta CAPEX atomizador", "[Lourenço et al. 2021]", kind="alert", t_fs=6.9, b_fs=6.1, r_fs=5.5)
    n_I3a = draw_card(29.1, 28.0, 8.0, 5.2, "I3a: UF + P-306", r"$y_{3a} = 0$ (EVEI −37)", "≥1,53 MM/kg", "[Nor 2016]", kind="ok", t_fs=6.8, b_fs=6.0, r_fs=5.3)
    n_I3b = draw_card(37.6, 28.0, 8.2, 5.2, "I3b: UF Líquido", r"$y_{3b} \in \{0,1\}$", "⚠ ≥777 mil/kg", "[Seguí 2018]", kind="alert", t_fs=6.8, b_fs=6.0, r_fs=5.3)
    n_I3der = draw_card(46.3, 28.0, 8.8, 5.2, "I3_der: Deriv. ★◆", r"$y_{3\_der} = 1$", "+23,4 % vinagre", "[Lazo E2→E1]", kind="opt", t_fs=6.8, b_fs=6.0, r_fs=5.3)
    n_I3e = draw_card(29.4, 22.4, 25.4, 3.0, "I3e: Vinagre de Piña 5,0 % p/v (P-402 2×6 m³ → P-404 8 m³, UA=2,2 → P-405) ★◆",
                      r"$y_{3e} = 1$ | 1.243,7 m³/año | R: DAP 244 kg, aire, agua dilución | [Emde 2017; Bekatorou 2020; v6.2]", "", "", kind="opt", t_fs=6.9, b_fs=6.1)

    # Etapa 4
    draw_stage(58.8, 42.6, 18.6, 20.2, "ETAPA 4 — Tortas Fibrosas", r"$y_{4a} + y_{4b} + y_{4c} = 1$", "#F5FAF8", "#2C6E58", t_fs=8.4, c_fs=7.2)
    n_I4a = draw_card(59.6, 53.7, 17.0, 5.1, "I4a: Harina de Fibra (8 %) ★◆", r"$y_{4a} = 1$ | 461,8 t/año (EVEI +9,4)", "R: Vapor 3,2 MJ/kg | SW: Vaho", "[Campos 2020; v5.3]", kind="opt", t_fs=7.0, b_fs=6.2, r_fs=5.5)
    n_I4b = draw_card(59.6, 48.2, 17.0, 4.9, "I4b: SSF Torta → Bioetanol", r"$y_{4b} \in \{0,1\}$ | 5,4 % v/v (0,425 g/g)", "⚠ Falta costo celulasas y dest.", "[Seguí & Fito 2018]", kind="alert", t_fs=7.0, b_fs=6.1, r_fs=5.5)
    n_I4c = draw_card(59.6, 43.2, 17.0, 4.4, "I4c: Ensilaje Húmedo", r"$y_{4c} \in \{0,1\}$ | Cero secado", "⚠ Umbral: ≥ 3.026 COP/kg húm.", "[Chaudhary 2019]", kind="alert", t_fs=7.0, b_fs=6.1, r_fs=5.5)

    # Etapa 5
    draw_stage(58.8, 18.2, 18.6, 21.8, "ETAPA 5 — Coronas y ZNI", r"$y_{5a}+y_{5b}+y_{5c}+y_{5d}=1$ ; $y_{5e1}+y_{5e2}=1$", "#F4F6F7", "#546E7A", t_fs=8.2, c_fs=6.8)
    n_I5d = draw_card(59.6, 33.4, 8.2, 3.4, "I5d: 100 % GLP ★◆", r"$y_{5d} = 1$", "Óptimo costo", "", kind="opt", t_fs=6.8, b_fs=6.0)
    n_I5a = draw_card(68.4, 33.4, 8.2, 3.4, "I5a: Caldera PCI", r"$y_{5a} \in \{0,1\}$", "GLP≥223/MJ", "", kind="ok", t_fs=6.8, b_fs=6.0)
    n_I5b = draw_card(59.6, 28.6, 17.0, 3.9, "I5b: Caldera PCI_ar + Red Pinch", r"$y_{5b} \in \{0,1\}$ | Q_rec = 759 GJ/año", "⚠ Umbral costo: PEC HEN ≤ 158 MM", "", kind="alert", t_fs=6.9, b_fs=6.1)
    n_I5c = draw_card(59.6, 24.0, 17.0, 3.9, "I5c: Biometanización → Biogás CHP", r"$y_{5c} \in \{0,1\}$ | Coronas + S-501W", "⚠ Falta Nm³ CH4/t SV y CAPEX CHP", "", kind="alert", t_fs=6.9, b_fs=6.1)
    n_I5e1 = draw_card(59.6, 19.3, 8.2, 3.8, "I5e1: Diésel ZNI ★◆", r"$y_{5e1} = 1$", "89,7 kWe DES", "", kind="opt", t_fs=6.8, b_fs=6.0)
    n_I5e2 = draw_card(68.4, 19.3, 8.2, 3.8, "I5e2: Solar PV+BESS", r"$y_{5e2} \in \{0,1\}$", "⚠ Sin datos ZNI", "", kind="alert", t_fs=6.8, b_fs=6.0)

    # Productos y Gestión de Efluentes
    draw_stage(80.6, 18.2, 18.4, 44.6, "PRODUCTOS Y EFLUENTES", "Salidas Comerciales y PTAR Cerrada", "#EDF4F8", "#2E86AB", t_fs=8.2, c_fs=7.0)
    n_PVino = draw_card(81.3, 54.4, 17.0, 4.2, "Vino 750 mL ★ / BiB ◆", "S-207 (1.850 m³/año)", "Ley 1816 vs. D. 1474/2025", "", kind="prod", t_fs=7.0, b_fs=6.2)
    n_PJugo = draw_card(81.3, 48.8, 17.0, 4.2, "Jugo Frío / Bioetanol", "Alternativas paramétricas", "Sujeto a precio/CAPEX", "", kind="prod", t_fs=7.0, b_fs=6.2)
    n_PBrom = draw_card(81.3, 43.2, 17.0, 4.2, "Bromelina / Fenoles", "Polvo, concentrado líquido", "o micropartículas fenólicas", "", kind="prod", t_fs=7.0, b_fs=6.2)
    n_PVin = draw_card(81.3, 37.6, 17.0, 4.2, "Vinagre de Piña 5,0 % ★◆", "S-405 (1.243,7 m³/año)", "Clarificado MF 0,2 µm", "", kind="prod", t_fs=7.0, b_fs=6.2)
    n_PFib = draw_card(81.3, 32.0, 17.0, 4.2, "Harina Fibra ★◆ / Ensilaje", "S-503 (461,8 t/año, 8 %)", "EVEI líder (+9,4 MM/t)", "", kind="prod", t_fs=7.0, b_fs=6.2)
    n_UServ = draw_card(81.3, 25.8, 17.0, 4.6, "Servicios Térmicos + ZNI", "Vapor 3.328 GJ/año", "Electricidad 359 MWh/año", "", kind="feed", t_fs=7.0, b_fs=6.2)
    n_PTAR = draw_card(81.3, 19.0, 17.0, 5.2, "PTAR Cerrada (P-504+P-505)", "97 % rem. DQO + Compost", "4.217 m³/año | 285 t lodos", "", kind="waste", t_fs=7.0, b_fs=6.2)

    # Conectores por corredores (cero cruces)
    arrow(n_S0["R"], n_I1a["L"], col="#1B4D3E", lw=2.0, lbl=r"$F_{IN}$", lbl_dy=0.75, fs=6.4)
    arrow(n_S0["R"], n_I1b["L"], col="#546E7A", ls="--", lw=1.2, rad=0.10)
    arrow(n_I1a["R"], (28.4, 54.0), col="#1B4D3E", lw=2.0, rad=-0.06, lbl="Pulpa 45 %", lbl_pos=0.45, lbl_dy=1.2, fs=6.3)
    arrow(n_I1a["R"], (28.4, 31.0), col="#1B4D3E", lw=2.0, rad=0.05, lbl="C+C 40 %", lbl_pos=0.52, lbl_dy=0.9, fs=6.3)
    poly_arrow([(25.3, 42.6), (27.2, 42.6), (27.2, 20.0), (57.3, 20.0), (57.3, 30.2), (58.8, 30.2)],
               col="#546E7A", ls="-.", lw=1.4, lbl="Coronas 15 %", lbl_xy=(42.0, 20.0), fs=6.3)
    arrow(n_I1b["R"], (28.4, 24.5), col="#7F8C8D", ls="--", lw=1.1, rad=0.08, lbl="Licor/torta", lbl_pos=0.50, lbl_dy=-0.9, fs=6.1)
    arrow(n_I3a["B"], (33.1, 25.4), col="#546E7A", lw=1.2, ls="--")
    arrow(n_I3b["B"], (41.7, 25.4), col="#C0392B", lw=1.2, ls="--")
    arrow(n_I3der["B"], (50.7, 25.4), col="#1B4D3E", lw=2.0, lbl="S-304", lbl_dy=0.0, fs=6.0)
    arrow((55.8, 53.0), (58.8, 53.0), col="#2C6E58", ls=":", lw=1.6, lbl="Tortas", lbl_dy=0.8, fs=6.2)
    poly_arrow([(55.8, 40.0), (57.3, 40.0), (57.3, 50.5), (58.8, 50.5)], col="#2C6E58", ls=":", lw=1.4)
    poly_arrow([(55.8, 57.0), (57.2, 57.0), (57.2, 63.8), (79.0, 63.8), (79.0, 56.5), (81.3, 56.5)], col="#1B4D3E", lw=1.8, lbl="Vino ★ / ◆", lbl_xy=(68.2, 63.8), fs=6.3)
    poly_arrow([(55.8, 46.8), (57.6, 46.8), (57.6, 41.5), (78.8, 41.5), (78.8, 50.9), (81.3, 50.9)], col="#C0392B", ls="--", lw=1.1)
    poly_arrow([(55.8, 35.0), (57.9, 35.0), (57.9, 41.0), (79.3, 41.0), (79.3, 45.3), (81.3, 45.3)], col="#B7791F", lw=1.2, ls="--")
    poly_arrow([(55.8, 24.0), (57.7, 24.0), (57.7, 40.4), (79.6, 40.4), (79.6, 39.7), (81.3, 39.7)], col="#1B4D3E", lw=1.8, lbl="Vinagre ★◆", lbl_xy=(68.2, 40.4), fs=6.3)
    poly_arrow([(77.4, 55.5), (78.4, 55.5), (78.4, 34.1), (81.3, 34.1)], col="#1B4D3E", lw=1.8)
    arrow((77.4, 50.6), n_PJugo["L"], col="#C0392B", ls="--", lw=1.1)
    arrow((77.4, 28.1), n_UServ["L"], col="#1B4D3E", lw=1.6)
    arrow((77.4, 21.6), n_PTAR["L"], col="#546E7A", ls="--", lw=1.4, lbl=r"$SW_i$", lbl_dy=0.75, fs=6.2)

    # Nivel 2 (100 % Español)
    draw_stage(0.8, 1.0, 48.2, 15.0, "NIVEL 2A — Microarquitectura del Intervalo de Zondervan ($kk$)",
               "Cuatro operadores acoplados a la variable binaria $y_{kk} \\in \\{0,1\\}$", "#FBF8F1", "#C68B2C", t_fs=8.4, c_fs=7.2)
    z1 = draw_card(1.8, 4.1, 10.4, 6.8, "1. Mezcla de Entrada", r"$f_i^{kk} = \sum_k F_i^{k,kk} + R_i^{kk}$", r"$R_i^{kk}$ desagregados", r"Big-M: $\sum f_i^{kk} \leq M\,y_{kk}$", kind="zond", t_fs=7.0, b_fs=6.3, r_fs=5.7)
    z2 = draw_card(13.8, 4.1, 10.6, 6.8, "2. Reacción", r"$\bar{f}_i^{kk} = f_i^{kk} + \sum_r \gamma_{i,r}\,\theta_r\,f_{key}$", "Principal + Secundaria", r"Techo SAT: $Y_{P/S} \leq 0{,}511$ g/g", kind="zond", t_fs=7.0, b_fs=6.3, r_fs=5.7)
    z3 = draw_card(26.0, 4.1, 10.4, 6.8, "3. Separación y Reparto", r"$\overline{\bar{f}}_i^{kk} = S_i^{kk}\,\bar{f}_i^{kk}$", r"$F_i^{kk,k'} = \varepsilon_i^{kk,k'}\,\overline{\bar{f}}_i^{kk}$", r"Envío a etapa $j+1$", kind="zond", t_fs=7.0, b_fs=6.3, r_fs=5.7)
    z4 = draw_card(38.0, 4.1, 9.9, 6.8, "4. Residuo y Purga", r"$W_i^{kk} = SW_i^{kk}\,\bar{f}_i^{kk}$", "Efluentes → PTAR", "Lodos → Compostaje", kind="waste", t_fs=7.0, b_fs=6.3, r_fs=5.7)
    arrow(z1["R"], z2["L"], col="#B7791F", lw=1.5)
    arrow(z2["R"], z3["L"], col="#B7791F", lw=1.5)
    arrow(z3["R"], z4["L"], col="#546E7A", ls="--", lw=1.3)

    draw_stage(50.6, 1.0, 48.4, 15.0, "NIVEL 2B — Nomenclatura Unificada, Auditoría y Umbrales Recalibrados (v6.2)",
               "Registro maestro de 21 variables binarias y_k sincronizado con MILP (HiGHS), Pyomo y Excel v6.2", "#F8FAF9", "#1B4D3E", t_fs=8.4, c_fs=7.1)
    notes_txt = (
        "• Formulación: Max Z = Ingresos Netos − Materia Prima − Reactivos R_i^kk − Servicios ZNI − PTAR − FCI·CRF (CAPEX Q^0,6 linealizado en 4 tramos).\n"
        "• Leyenda: [Verde ★] = Ruta óptima certificada Ley 1816 | [Azul ◆] = Ruta contingencia D. 1474 | [Rojo punteado ⚠] = Vacíos de datos (con umbral exacto).\n"
        "• Homologación Dimensional: base húmeda 6.146 t/año; ρ_vino=0,992 kg/L (8,33 % v/v = 6,62 % p/p); ρ_vinagre=1,010 kg/L (5,0 % p/v = 4,95 % p/p).\n"
        "• Descarte Auditado: PCT no térmico (50 MPa) excluido por POD residual 77–90 % y −1,2 log microbiano (Vollmer et al., 2020).\n"
        "• Lazo Cerrado E2→E1: I3_der acopla el redimensionamiento obligatorio de S4 (2×6 m³, 8 m³, UA=2,2 kW/K) y +23,4 % vinagre real (1.243,7 m³/año)."
    )
    ax.text(51.7, 11.7, notes_txt, ha="left", va="top", fontsize=6.6, color="#1F2925", family="DejaVu Sans", linespacing=1.45, zorder=4)

    plt.tight_layout(pad=0.2)
    paths = {}
    for fmt in ("pdf", "svg", "png"):
        out_p = f"{base_name}.{fmt}"
        plt.savefig(out_p, dpi=300 if fmt == "png" else None, bbox_inches="tight")
        paths[fmt] = out_p
    plt.close(fig)
    return paths


def render_superstructure_matplotlib(base_name: str = "Superestructura_Ejecutiva_v62"):
    """Alias backward-compatible hacia la Lámina 1 ejecutiva."""
    return render_executive_superstructure_plate(base_name)


if __name__ == "__main__":
    p1 = render_executive_superstructure_plate("Superestructura_Ejecutiva_v62")
    p2 = render_extended_superstructure_plate("Superestructura_Extendida_19_Intervalos_v62")
    for lbl, d in [("Lámina 1 Ejecutiva", p1), ("Lámina 2 Extendida", p2)]:
        for k, v in d.items():
            print(f"{lbl} [{k.upper()}]: {v} ({os.path.getsize(v):,} bytes)")
