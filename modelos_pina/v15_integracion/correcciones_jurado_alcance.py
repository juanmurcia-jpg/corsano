"""
correcciones_jurado_alcance.py — texto de la tesis v3 para las observaciones mayores M4, M9 y M10 del jurado
=========================================================================================================
Lee el bloque V_alcance_acv_social de cifras_v15.json (lo escribe puente_social_acv.py) y:
  * cifras(db)            -> el bloque, con atajos.
  * pr_corregido(pr, V)   -> productos del MILP con la línea base corregida (solo fruta de rechazo + hojas).
  * mga_corregido(m, V)   -> resumen social del caso base desde el puente privado -> social.
  * aplicar(doc, ins, db) -> reescribe los párrafos que vienen intactos de la v2 (1.2, 1.2.1, 1.5, 2.1.1,
                             Figura 2.1, Tabla 2.1, 3.12.3, 4.2.5, 5.6.4) y deja el resto al generador.
"""
from reescribir_cap5_cap6 import PENDING_MARK


def _f(x, dec=1):
    return f"{x:,.{dec}f}"


def _s(x, dec=1):
    return f"{x:+,.{dec}f}".replace("-", "−")


def cifras(db):
    V = db.get("V_alcance_acv_social")
    if V is None:
        raise KeyError("V_alcance_acv_social missing: run puente_social_acv.py before the thesis generator")
    return V


def pr_corregido(pr, V):
    """Net GWP of any MILP solution with the corrected no-plant baseline: decomposition is credited only for the
    reject fruit (up to 25 % of the 2022 supply) and for the renewal leaves, never for fresh-market fruit."""
    m9, m4 = V["M9_acv"], V["M4_alcance"]
    ef = m9["ef_kg_t"] / 1000.0
    base = ef * (min(pr["fruta_t"], m4["rechazo_t"]["piso_25"]) + pr["hojas_t"])
    out = dict(pr)
    out["gwp_base_v3_t"] = pr["gwp_base_t"]
    out["gwp_net_v3_t"] = pr["gwp_net_t"]
    out["gwp_base_t"] = round(base, 1)
    out["gwp_net_t"] = round(pr["gwp_proc_t"] - base, 1)
    return out


def mga_corregido(mga_b, V):
    m10 = V["M10_puente_social"]
    rec = next(v for v in m10["variantes"] if v["variant"].startswith("Bridge, excise kept as a social cost"))
    trf = next(v for v in m10["variantes"] if v["variant"].startswith("Bridge, excise as a transfer"))
    out = dict(mga_b)
    out.update(vpns_MM=rec["NPV_MM"], tirs_pct=rec["IRR_pct"], rbc=rec["RBC"],
               vpns_transfer_MM=trf["NPV_MM"], tirs_transfer_pct=trf["IRR_pct"], rbc_transfer=trf["RBC"],
               vpns_v3_MM=mga_b["vpns_MM"], tirs_v3_pct=mga_b["tirs_pct"], rbc_v3=mga_b["rbc"],
               excise_transfer_MM=m10["excise_MM_anio"], carbon_ext_MM=m10["carbono_MM_anio"])
    return out


# ------------------------------------------------------------------------------------------- textos de la v2
def _set(p, text):
    """Replace a paragraph's text, keeping the style and the format of its first run."""
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def _find(doc, prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    return None


def aplicar(doc, ins, db):
    V = cifras(db)
    m4, m9, m10 = V["M4_alcance"], V["M9_acv"], V["M10_puente_social"]
    rej, rej35 = m4["rechazo_t"]["piso_25"], m4["rechazo_t"]["techo_35"]
    com25, com35 = m4["fruta_comercial_pct"]["con_rechazo_25"], m4["fruta_comercial_pct"]["con_rechazo_35"]
    hits = []

    def put(prefix, text):
        p = _find(doc, prefix)
        if p is None:
            raise ValueError(f"M4/M9 anchor not found: {prefix!r}")
        _set(p, text)
        hits.append(prefix)
        return p

    # ---- M4: 1.2 título y planteamiento
    put("1.2 Problem Statement: Whole-Plant Valorization",
        "1.2 Problem Statement: A Regional Biorefinery for Chocó Pineapple Fruit and Plant Residues")
    put("Given the seasonal supply of reject fruit in Chocó",
        "Given the seasonal regional supply of pineapple fruit in Chocó, both the reject that fails the "
        "fresh-market grade and fruit of commercial grade, offered at a purchase price and competing with the "
        "fresh market of Quibdó; the leaves left in the field at crop renewal; product and input prices and "
        "markets; a catalogue of technologies with their maturity (TRL); and the conditions of a ZNI (diesel "
        "electricity, no export of surplus power);")
    p = _find(doc, "Three features of the case make this a systems problem")
    if p is not None and "regional fruit biorefinery" not in p.text:
        _set(p, p.text + (
            f" The reformulated base case shows what the statement implies: the optimal plant buys "
            f"{_f(m4['compra_t'], 0)} t/year, {m4['cuota_compra_pct']:.0f} % of the department's 2022 harvest, so "
            f"it is a regional fruit biorefinery that also uses the residues of its own processing, not a plant "
            f"for discarded fruit. Between {com35:.0f} % and {com25:.0f} % of what it buys is fruit that could be "
            f"sold fresh (Section 2.1.2)."))
        hits.append("1.2 systems")

    # ---- M4: 1.5 alcance
    put("Case and scale. The design case is the reject fruit of Chocó",
        f"Case and scale. The design case is the pineapple fruit of Chocó at the 2022 supply (6,146 t/year), "
        f"reject and commercial grades together, plus the leaves of crop renewal; the optimizer decides how much "
        f"of it to buy. The base case buys {_f(m4['compra_t'], 0)} t/year ({m4['cuota_compra_pct']:.1f} %), of "
        f"which only {_f(rej, 0)}–{_f(rej35, 0)} t would be reject fruit at 25–35 % post-harvest loss. A plant "
        f"restricted to that reject floor is reported as a scenario (NPV = "
        f"{_s(m4['solo_rechazo']['NPV_MM'])} MM COP; Section 5.12.2). The original design basis, 78,300 hL/year "
        f"of wine, needs about 21,856 t/year of fruit, 3.6 times the department's production; it is kept as the "
        f"upper end of the scale sweep.")
    put("System boundary. From fruit and leaves at the farm",
        f"System boundary. From fruit and leaves at the farm to products at the plant gate. Fruit is bought at "
        f"a price ({_f(m4['precio_fruta_base_COP_kg'], 0)} COP/kg [S]) rather than entering burden-free, "
        f"because in Chocó it is whole fruit, partly reject and partly of fresh-market grade, not the residue "
        f"of an existing processor; leaves enter with their collection cost. Cultivation burdens are not "
        f"allocated to the plant. The no-plant baseline of the LCA credits avoided decomposition only for the "
        f"reject fruit and the leaves, because fresh-market fruit would be eaten, not left to rot (Section "
        f"4.2.5). Packaging enters only as the wine bottle; distribution and use are outside. The effect of the "
        f"purchase on the fresh-fruit market and on growers' prices is discussed (Section 2.1.2), not modelled.")

    # ---- M4: 2.1.1 corredor
    p = _find(doc, "Pineapple residue in Bajo Atrato differs from those supply sheds")
    if p is not None:
        _set(p, p.text.replace("Pineapple residue in Bajo Atrato", "Pineapple in Chocó").replace(
            "It is a co-product of fruit that is already grown, so the cultivation area is not a decision",
            "It is fruit that is already grown, so the cultivation area is not a decision"))
        hits.append("2.1.1")

    # ---- M4: Figura 2.1 y Tabla 2.1
    put("Figure 2.1. Monthly reject-fruit supply in Chocó",
        "Figure 2.1. Monthly pineapple supply in Chocó, EVA 2022 (t/month); the base case buys from this "
        "supply, reject and commercial grades together.")
    for t in doc.tables:
        hdr = [c.text.strip() for c in t.rows[0].cells]
        if hdr[:2] == ["Supply scenario", "Fruit (t/year)"] and not any(
                "Base case purchase" in r.cells[0].text for r in t.rows):
            tpl = t.rows[-1]._tr
            import copy
            new_tr = copy.deepcopy(tpl)
            tpl.addnext(new_tr)
            from docx.table import _Row
            row = _Row(new_tr, t)
            fr = m4["compra_t"]
            vals = [f"Base case purchase and products (optimizer, {m4['cuota_compra_pct']:.0f} % of 2022)", f"{fr:,.0f}",
                    f"{m4['vino_total_m3']*10:,.0f}", "162", "4,787",
                    f"{m4['vino_total_m3']*10/78300*100:.1f} %"]
            for cell, v in zip(row.cells, vals):
                for par in cell.paragraphs[1:]:
                    par._p.getparent().remove(par._p)
                _set(cell.paragraphs[0], v)
            hits.append("Table 2.1")
            break

    # ---- M9: 3.12.3 y 4.2.5
    p = _find(doc, "Net GWP subtracts from process GWP the emissions of the no-plant baseline")
    if p is not None:
        _set(p, "Net GWP subtracts from process GWP the emissions of the no-plant baseline for the reject fruit "
                "received (up to the post-harvest loss of the regional supply) and the leaves collected, which "
                "would otherwise decompose in the field, and adds the emissions of what the plant returns to the "
                "field (Section 4.2.5). Fruit of fresh-market grade carries no baseline credit:")
        hits.append("3.12.3")
    try:
        h4 = ins.find_heading("3.12.4")
    except ValueError:
        h4 = None
    if h4 is not None:
        ins.insert_p(h4, "H3 is judged on the NPV of the TEA, the same basis as H4. The cost of abating with a design of "
                         "the front is its loss of NPV against the economic optimum, annualized with the capital recovery "
                         "factor, per tonne of net GWP abated per year; the cost on the MILP margin, on which the front "
                         "is built, is reported alongside. This basis was fixed after the corrected front showed that "
                         "the margin and the NPV give opposite verdicts, and it is declared here rather than presented "
                         "as ex ante.")
        hits.append("3.12.3 H3 basis")
    p = _find(doc, "Biogenic CO₂ from short-cycle biomass")
    if p is not None:
        _set(p, p.text.replace(
            "reject fruit that is not processed decomposes in the field, and the leaves of crop renewal are either "
            "burned (Liao et al., 2026) or left to decompose.",
            "reject fruit that is not processed decomposes in the field, and the leaves of crop renewal are either "
            "burned (Liao et al., 2026) or left to decompose. Fruit of fresh-market grade would be sold and eaten "
            "without a plant, so it does not decompose in the field and earns no credit: the baseline covers "
            f"only the reject fruit, at most the 25 % post-harvest loss of the regional supply "
            f"({_f(rej, 0)} t/year; 35 %, {_f(rej35, 0)} t/year, as a sensitivity), and the leaves. Earlier "
            f"versions credited every tonne of fruit bought, which rewarded buying fresh-market fruit and turned "
            f"the base case into an apparent net saving of {_s(m9['net_v3_t'])} t CO₂e/year; with the corrected "
            f"baseline it is a net emitter of {_s(m9['net_corr_25_t'])} t CO₂e/year (Section 5.6.0)."))
        hits.append("4.2.5")
    p = _find(doc, "The supply premise. The baseline also assumes")
    if p is not None:
        _set(p, p.text + (
            f" Since the reformulation the base case buys {_f(m4['compra_t'], 0)} t/year, so the baseline of the "
            f"base case is now restricted to the reject fruit and the leaves (Section 4.2.5)."))
        hits.append("5.6.4 supply premise")
    return hits
