"""Minor (m1-m20) and editorial corrections from the jury review of Tesis v3.

Applied as the last text pass of evolucionar_tesis_v3_completa.py (step 12d), after
correcciones_jurado_alcance.aplicar. Every targeted edit is counted; a targeted edit
that finds nothing raises, so a change in the upstream text cannot silently undo a fix.
"""
import copy
import csv
import os
import re
from collections import Counter

from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
W_T = qn("w:t")
W_P = qn("w:p")
W_R = qn("w:r")
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


# ---------------------------------------------------------------- helpers
def _paragraphs(doc):
    """Body and table-cell paragraphs, each once."""
    seen, out = set(), []
    for p in doc.paragraphs:
        if id(p._p) not in seen:
            seen.add(id(p._p))
            out.append(p)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    if id(p._p) not in seen:
                        seen.add(id(p._p))
                        out.append(p)
    return out


def _ts(p):
    return list(p._p.iter(W_T))


def _ptext(p):
    return "".join(t.text or "" for t in _ts(p))


def _rep(p, old, new):
    """Replace every occurrence of old in p across runs; keeps the format of the run
    where each match starts. Returns the number of replacements."""
    n = 0
    while True:
        ts = _ts(p)
        full = "".join(t.text or "" for t in ts)
        i = full.find(old)
        if i < 0:
            return n
        j = i + len(old)
        pos = 0
        first = True
        for t in ts:
            s = t.text or ""
            a, b = pos, pos + len(s)
            pos = b
            if b <= i or a >= j:
                continue
            lo, hi = max(i, a) - a, min(j, b) - a
            if first:
                t.text = s[:lo] + new + s[hi:]
                first = False
            else:
                t.text = s[:lo] + s[hi:]
            t.set(XML_SPACE, "preserve")
        n += 1
        if new and old in new:
            return n


def _set_text(p, text, bold_lead=None):
    """Replace a paragraph's text with one run (format of its first run), optionally
    with a bold lead run before it."""
    runs = p._p.findall(W_R)
    keep = runs[0] if runs else None
    for r in p._p.findall(W_R)[1:]:
        p._p.remove(r)
    for h in p._p.findall(qn("w:hyperlink")):
        p._p.remove(h)
    if keep is None:
        p.add_run(text)
        return
    for t in keep.findall(W_T)[1:]:
        keep.remove(t)
    t = keep.find(W_T)
    if t is None:
        t = keep.makeelement(W_T, {})
        keep.append(t)
    t.text = text
    t.set(XML_SPACE, "preserve")
    rpr = keep.find(qn("w:rPr"))
    if rpr is not None:
        for tag in ("w:b", "w:bCs"):
            el = rpr.find(qn(tag))
            if el is not None:
                rpr.remove(el)
    if bold_lead:
        lead = copy.deepcopy(keep)
        lead.find(W_T).text = bold_lead
        lrpr = lead.find(qn("w:rPr"))
        if lrpr is None:
            lrpr = lead.makeelement(qn("w:rPr"), {})
            lead.insert(0, lrpr)
        lrpr.insert(0, lrpr.makeelement(qn("w:b"), {}))
        keep.addprevious(lead)


def _find_p(doc, prefix):
    for p in doc.paragraphs:
        if _ptext(p).strip().startswith(prefix):
            return p
    return None


def _find_table(doc, header_first_cell, contains=None):
    for t in doc.tables:
        if t.rows and t.rows[0].cells[0].text.strip() == header_first_cell:
            if contains is None or any(contains in c.text for r in t.rows for c in r.cells):
                return t
    return None


def _set_cell(cell, text):
    p = cell.paragraphs[0]
    _set_text(p, text)
    for extra in cell.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)


# ---------------------------------------------------------------- the pass
def aplicar(doc, db):
    log = Counter()
    paras = _paragraphs(doc)

    def rep_all(old, new, need=1, tag=None):
        n = sum(_rep(p, old, new) for p in paras)
        log[tag or old[:40]] += n
        if n < need:
            raise ValueError(f"jury minor fix: anchor not found ({n} < {need}): {old[:90]!r}")
        return n

    reg = list(csv.DictReader(open(os.path.join(PARENT, "datos", "parametros.csv"), encoding="utf-8")))
    n_reg = len(reg)

    # m1  Sobol confidence intervals (Section 2.8.4)
    rep_all("(first-order index 0.955, total 0.942; ",
            "(first-order index 0.955 ± 0.294, total 0.942 ± 0.245, 95 % bootstrap intervals with "
            "N = 64; that the first-order index exceeds the total one is estimation noise; ", tag="m1")

    # m2  bound of the kinetics-outside-the-MILP error at the base-case scale
    rep_all("is worth 7–9 % of TAC. This is the bound used throughout Chapter 5 for keeping kinetics "
            "outside the plant-level MILP.",
            "is worth 7–9 % of TAC at the 7,830 m³ basis of the original project. At the 375 m³ of wine "
            "of the earlier design, close to the 369 m³ of the base case, the same comparison gives 3.8 % "
            "without a filling limit and 12.5 % with a 3 h limit (Section 5.11.3); that is the error that "
            "applies to the plant-level results of Chapter 5.", tag="m2")
    rep_all("This range is the bound on the error introduced by keeping kinetics outside the MILP, and it "
            "is reported with every result of Chapter 5.",
            "This range holds at the 7,830 m³ basis of the original project. At the wine flow of the plant "
            "(about 370 m³/yr) the same error is 3.8 % without a filling limit and 12.5 % with a 3 h limit "
            "(Section 5.11.3), and that is the bound that applies to the results of Chapter 5.", tag="m2")
    rep_all("it is also the bound on the error the plant-level MILP accepts.",
            "at the wine flow of the plant the same error is 3.8 % without a filling limit and 12.5 % with "
            "a 3 h limit (Section 5.11.3), which is the error the plant-level MILP accepts.", tag="m2")

    # m4  Section 4.6: the epsilon sweep and the flexibility index were run on the base case
    p = _find_p(doc, "The first part, the ε sweep on fossil energy")
    if p is None:
        raise ValueError("jury minor fix m4: Section 4.6 paragraph not found")
    _set_text(p, "Both parts are run on the primary base case. The ε sweep on fossil energy, with the heat "
                 "pump of Section 3.12.2 and the pinch module in the superstructure, is in Section 5.12.5 "
                 "(Table 5.12.6) and answers H2 together with the flexibility index. The Swaney–Grossmann "
                 "index F of the fixed design is in Section 5.12.1 (Table 5.12.1c): F = 0.08 with diesel "
                 "backup and F = 1.21 at full fossil autonomy, where the NPV falls to −517.9 MM COP "
                 "(23.56 % gap). Section 5.9.3 keeps the earlier sweep on the comparison design.")
    log["m4"] += 1

    # m6  sources of the proposed rates (Section 4.1.6) and the verification claims
    p = _find_p(doc, "The rates proposed.")
    if p is None:
        raise ValueError("jury minor fix m6: 'The rates proposed.' not found")
    _set_text(p, "The decree's rates are those of its articles 1 and 15 (Decree 1474 of 2025); the bill's "
                 "rates are as reported in the press (Portafolio, 30 October 2026):",
              bold_lead="The rates proposed. ")
    log["m6"] += 1
    rep_all("were verified directly against official texts (Section 4.1.6)",
            "were checked against the official texts linked in the References, except the 2026 bill, "
            "which is cited from the press (Section 4.1.6)", tag="m6")
    rep_all("have been deduplicated and verified against original publications, DOIs, and Colombian legal texts",
            "have been deduplicated and checked against original publications and DOIs; Colombian laws, "
            "decrees, rulings and DIAN opinions carry a link to their official text, and the 2026 bill is "
            "cited from the press", tag="m6")

    # m7  parameter registry: count, tag table and group table (Section 2.4.2)
    tags = Counter(r["etiqueta"] for r in reg)
    mixed = n_reg - tags["T"] - tags["L"] - tags["S"]
    t_tag = _find_table(doc, "Tag", contains="Mixed")
    if t_tag is None:
        raise ValueError("jury minor fix m7: tag table not found")
    for row in t_tag.rows[1:]:
        k = row.cells[0].text.strip().strip("[]\\")
        if k in ("T", "L", "S"):
            _set_cell(row.cells[2], str(tags[k]))
        elif k == "Mixed":
            _set_cell(row.cells[2], str(mixed))
    log["m7-tags"] += 1

    groups = Counter(r["grupo"] for r in reg)
    other = sum(groups[g] for g in ("finanzas", "vinagre", "energia", "social", "dinamica_zni", "bodega"))
    rows_new = [
        ("LCA factors", groups["acv"], None),
        ("Kinetics", groups["cinetica"], None),
        ("Leaves", groups["hojas"], None),
        ("Specialties", groups["especialidades"],
         "Exploratory W1, V1 and V2/V3 prices, yields, energy and river freight (all \\[S\\] or adapted \\[L\\])"),
        ("Prices", groups["precios"], None),
        ("Fruit", groups["fruta"], None),
        ("Hub", groups["hub"], None),
        ("Taxes", groups["impuestos"], None),
        ("Pre-proposal data", groups["anteproyecto"],
         "Native juice 12 °Brix; 88 % fermentable solids; leaf dry matter 20 %; bromelain 3 kg/t residue (all \\[S\\])"),
        ("Peel bromelain", groups["bromelaina"],
         "Carrageenan recovery 3 kg/t peel and core; 85 % activity retained; 2.5 kg/m³ dose"),
        ("Reformulation", groups["reformulacion"],
         "Gasifier 20 % electric and 35 % thermal efficiency; densification 40 kWh/t DM (all \\[S\\])"),
        ("Other", other,
         "Finance, vinegar, energy (heat pump, pinch), social, Stage-2 dynamics (anoxia limit 10 s), winery filling limit"),
    ]
    assert sum(r[1] for r in rows_new) == n_reg, (sum(r[1] for r in rows_new), n_reg)
    t_grp = _find_table(doc, "Group", contains="LCA factors")
    if t_grp is None:
        raise ValueError("jury minor fix m7: group table not found")
    old = {row.cells[0].text.strip(): row for row in t_grp.rows[1:]}
    template = t_grp.rows[1]._tr
    for row in t_grp.rows[1:]:
        t_grp._tbl.remove(row._tr)
    for name, cnt, ex in rows_new:
        src = old.get(name)
        tr = copy.deepcopy(src._tr if src is not None else template)
        t_grp._tbl.append(tr)
        row = t_grp.rows[-1]
        _set_cell(row.cells[0], name)
        _set_cell(row.cells[1], str(cnt))
        if ex is not None:
            _set_cell(row.cells[2], ex.replace("\\[", "[").replace("\\]", "]"))
    log["m7-groups"] += 1
    paras = _paragraphs(doc)

    # m15 (text side)  leaves no longer tested by foliar density in Table 5.12.1c
    rep_all("the base collects no leaves at a foliar density of 125, 80 or 40 t/ha (Table 5.12.1c) and at "
            "any leaf-juice yield",
            "the base collects no leaves at a foliar density of 125, 80 or 40 t/ha (Section 5.12.2) and at "
            "any leaf-juice yield", tag="m15")

    # m18  one name for the reject-fruit scenario
    rep_all("Chocó 2022 with 25 % post-harvest loss", "Reject fruit: 25 % post-harvest loss of the 2022 supply", tag="m18")
    rep_all("gives a scenario of 1,536 t at 25 % shrinkage.",
            "gives the reject-fruit scenario: 1,536 t/year, 25 % post-harvest loss of the 2022 supply.", tag="m18")
    rep_all("the 1,536 t of the 25 %-shrinkage scenario of Section 2.1.3",
            "the 1,536 t of the reject-fruit scenario of Section 2.1.3 (25 % post-harvest loss)", tag="m18")

    # m17  leaf-juice fermentation detail moves from Section 2.2.5 to Appendix B
    start = _find_p(doc, "Leaf juice. Extraction yields")
    end = _find_p(doc, "A fermentation of Chocó leaf juice that measures")
    appc = None
    for p in doc.paragraphs:
        if p.style.name.startswith("Heading") and _ptext(p).strip().startswith("Appendix C."):
            appc = p
            break
    if start is None or end is None or appc is None:
        raise ValueError("jury minor fix m17: 2.2.5 block or Appendix C heading not found")
    block, el = [], start._p
    while el is not None:
        block.append(el)
        if el is end._p:
            break
        el = el.getnext()
    if block[-1] is not end._p or len(block) > 40:
        raise ValueError("jury minor fix m17: 2.2.5 block not contiguous")
    summary = copy.deepcopy(start._p)
    start._p.addprevious(summary)
    from docx.text.paragraph import Paragraph
    sp = Paragraph(summary, start._parent)
    _set_text(sp, "Pressed leaves give 0.76 t of juice per tonne (Liao et al., 2026; 0.77 in Chen et al., "
                  "2020). The one fermentation reported, by Kluyveromyces marxianus, gives an ethanol "
                  "figure and a yeast figure that cannot both hold; this thesis takes 20.7 kg of ethanol "
                  "per tonne of juice as the design value, with a range of 6.5–20.7 kg/t (derivation in "
                  "Appendix B). In the reformulated superstructure leaf juice no longer feeds vinegar "
                  "(Section 5.12.2), so the yield affects only exploratory leaf-ethanol routes. A "
                  "fermentation of Chocó leaf juice that measures ethanol, residual sugars and biomass "
                  "together is asked for in Section 6.7.",
              bold_lead="Leaf juice. ")
    lead = copy.deepcopy(summary)
    appc._p.addprevious(lead)
    _set_text(Paragraph(lead, appc._parent),
              "The derivation summarized in Section 2.2.5 follows.",
              bold_lead="Leaf-juice ethanol yield (detail of Section 2.2.5). ")
    for e in block:
        appc._p.addprevious(e)
    log["m17"] += 1
    paras = _paragraphs(doc)
    # 6.6: merge the two leaf-juice limitation bullets into one
    p1 = _find_p(doc, "Leaf-juice ethanol. The acid potential of leaf juice")
    p2 = _find_p(doc, "Leaf-juice yield across sections.")
    if p1 is None or p2 is None:
        raise ValueError("jury minor fix m17: 6.6 bullets not found")
    txt1 = _ptext(p1)
    k = txt1.find("re-measurement of the undergraduate")
    tail = txt1[k:] if k >= 0 else ""
    _set_text(p1, "The leaf-juice yield rests on one source whose ethanol and yeast cannot both hold "
                  "(Section 2.2.5; range 6.5–20.7 kg/t). The comparison design of Sections 5.1–5.11 "
                  "turned leaf juice into vinegar; the primary base case does not, so the yield affects "
                  "only exploratory leaf-ethanol routes and is not a pre-investment requirement. "
                  + (tail[0].upper() + tail[1:] if tail else ""),
              bold_lead="Leaf-juice ethanol. ")
    p2._p.getparent().remove(p2._p)
    log["m17-6.6"] += 1
    paras = _paragraphs(doc)

    # Editorial: leaf-juice vinegar remnants of the earlier superstructure
    rep_all("in vinegar made from residue juices with added sugar",
            "in vinegar fermented from wine and peel juice", tag="ed-leafvin")
    rep_all("And alternatives that the screening did not foresee, such as leaf juice to vinegar, can be selected.",
            "And alternatives that the screening did not foresee can be selected: leaf juice to vinegar was "
            "selected in the earlier superstructure and then removed, because no such product is sold "
            "(Section 5.12.2).", tag="ed-leafvin")
    rep_all("The juice has four destinations: vinegar,",
            "In the earlier superstructure the juice had four destinations: vinegar,", tag="ed-leafvin")
    rep_all("or return to the field. The pulp can fire the biomass boiler",
            "or return to the field. The reformulated superstructure removes the vinegar destination, "
            "since no leaf-juice vinegar is sold, and the base case collects no leaves (Section 5.12.2). "
            "The pulp can fire the biomass boiler", tag="ed-leafvin")
    rep_all("Its substrates are wine diverted from bottling and the fermented peel and leaf juices.",
            "Its substrates are wine diverted from bottling and the fermented peel juice; fermented leaf "
            "juice was a substrate only in the earlier superstructure (Section 5.12.2).", tag="ed-leafvin")
    rep_all("Z_t the panela added (t) and A_t the acid produced (kg):",
            "Z_t the panela added (t) and A_t the acid produced (kg); in the reformulated superstructure "
            "J^h_t = 0 (Section 5.12.2):", tag="ed-leafvin")
    rep_all("Vinegar carries the plant. Without the vinegar routes",
            "In that earlier design, vinegar carries the plant. Without the vinegar routes", tag="ed-leafvin")

    # Editorial: Section 4.4 fragment
    rep_all("which tend to move together. With the design fixed",
            "which tend to move together because agricultural commodity prices and rural transport and "
            "input costs co-move. With the design fixed", tag="ed-4.4")
    rep_all(" (reflecting co-movement of agricultural commodity prices and rural transport/input inflation).",
            "", tag="ed-4.4")

    # Editorial: one name for the base case
    for a, b in [
        ("reconciled base-case optimal biorefinery for Bajo Atrato", "primary base case for Bajo Atrato"),
        ("primary Reconciled Commodity Base Case", "primary base case"),
        ("Primary Reconciled Commodity Base Case", "Primary Base Case"),
        ("Reconciled Commodity Base Case", "Primary Base Case"),
        ("Primary Commodity Base Case", "Primary Base Case"),
        ("Bounded Reconciled Base Case", "Bounded Primary Base Case"),
        ("the Reconciled Base Case", "the primary base case"),
        ("Reconciled Base Case", "Primary Base Case"),
        (" (Primary Optimum)", ""),
    ]:
        rep_all(a, b, need=0, tag="ed-name")

    # Editorial: false precision of the internal closure
    for a, b in [
        ("Exact 0.0000% internal", "Internal"),
        ("0.0000% / 0.0000%", "< 0.01 % / < 0.01 %"),
        ("**0.0000% / 0.0000%**", "**< 0.01 % / < 0.01 %**"),
        ("at 0.0000% internal", "within 0.01 % internal"),
        ("(0.0000% internal", "(< 0.01 % internal"),
        ("0.0000% internal", "< 0.01 % internal"),
        ("0.0000%", "< 0.01 %"),
        ("al 0,0000 %", "con un error menor que 0,01 %"),
        ("0,0000 %", "< 0,01 %"),
    ]:
        rep_all(a, b, need=0, tag="ed-precision")

    # Editorial: symbols (text runs only; equations are OMML and untouched)
    sym = [("<->", "↔"), ("<=", "≤"), (">=", "≥"), ("->", "→")]
    minus = re.compile(r"(?<=[\s(=/|:;,\[])-(?=\d)")
    for p in _paragraphs(doc):
        prev = " "
        for t in _ts(p):
            s = t.text or ""
            s2 = s
            for a, b in sym:
                s2 = s2.replace(a, b)
            s2 = minus.sub("−", prev + s2)[1:]
            if s2 != s:
                t.text = s2
                log["ed-symbols"] += 1
            if s2:
                prev = s2[-1]
    return dict(log)
