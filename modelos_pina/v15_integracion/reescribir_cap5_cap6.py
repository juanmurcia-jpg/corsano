# -*- coding: utf-8 -*-
"""
Alineación de las secciones 5.1–5.11 y del capítulo 6 con el caso base reformulado (2026-12).

Se llama desde evolucionar_tesis_v3_completa.py justo antes de guardar el .docx. Solo cambia texto:
  * Cada sección 5.1–5.11 abre con una subsección «5.k.0 Primary base case ...» escrita con las
    cifras de results/v15/cifras_v15.json (A_core.central_no_spec y bloques I, L, N, R, H).
  * El texto heredado del diseño anterior (superestructura con vinagre de jugo de hoja) se conserva,
    rotulado como escenario de comparación: aviso al inicio, subtítulos y leyendas de tablas y figuras.
  * El capítulo 6 se reescribe sobre el caso base (6.1–6.3, 6.4.1, 6.4.2, 6.5, 6.6 y 6.7);
    la hoja de ruta (6.4.3 y Tabla 6.1) se conserva.
Toda cifra sale del JSON. Donde el caso base no tiene un resultado calculado se deja el marcador
visible PENDING_MARK, que la auditoría Gate 4 cuenta y reporta.
"""
import copy
import re

import hipotesis_textos as HT

PENDING_MARK = "⟦PENDING"


def _verificacion_independiente():
    """Verificación independiente del caso base (verificacion_independiente/verificar.py), o None si falta."""
    import json
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "v15",
                        "verificacion_independiente.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _layout_caso_base():
    """Distribución en planta del caso base (distribucion_planta/layout_caso_base_spec.py), o None si falta."""
    import json
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "v15", "layout_caso_base.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _f(x, d=1):
    s = f"{abs(x):,.{d}f}"
    return ("−" if x < 0 and float(s.replace(",", "")) != 0 else "") + s


def _s(x, d=1):
    s = f"{abs(x):,.{d}f}"
    if float(s.replace(",", "")) == 0:
        return s
    return ("+" if x > 0 else "−") + s


def _pend(what):
    return f"{PENDING_MARK}: {what}⟧"


class _Anchor:
    """Ancla mínima para DocInserter: solo usa ._p.addprevious()."""

    def __init__(self, el):
        self._p = el


def _style(p):
    try:
        return p.style.name or ""
    except Exception:
        return ""


def _is_heading(p, level=None):
    st = _style(p)
    if not st.startswith("Heading"):
        return False
    return level is None or st == f"Heading {level}"


def _remove_el(el):
    el.getparent().remove(el)


def _body_after_heading(doc, heading_p):
    """Elementos del cuerpo entre un encabezado y el siguiente encabezado de igual o mayor nivel."""
    lvl = int(_style(heading_p).split()[-1])
    out = []
    el = heading_p._p.getnext()
    pmap = {p._p: p for p in doc.paragraphs}
    while el is not None:
        p = pmap.get(el)
        if p is not None and _is_heading(p):
            plvl = int(_style(p).split()[-1])
            if plvl <= lvl:
                break
        out.append(el)
        el = el.getnext()
    return out


def _next_heading_anchor(doc, heading_p):
    """Ancla en el siguiente encabezado de igual o mayor nivel (para insertar al final de la sección)."""
    lvl = int(_style(heading_p).split()[-1])
    seen = False
    for p in doc.paragraphs:
        if p._p is heading_p._p:
            seen = True
            continue
        if seen and _is_heading(p) and int(_style(p).split()[-1]) <= lvl:
            return p
    raise ValueError("no next heading")


def _find(doc, prefix, style_prefix="Heading"):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix) and _style(p).startswith(style_prefix):
            return p
    raise ValueError(f"heading not found: {prefix!r}")


def _find_para(doc, start, after=None):
    seen = after is None
    for p in doc.paragraphs:
        if not seen:
            if p._p is after._p:
                seen = True
            continue
        if p.text.strip().startswith(start):
            return p
    return None


def _set_text_keep_first_run(p, text):
    """Reemplaza el texto del párrafo. Si empieza con un rótulo en negrita que el texto nuevo conserva,
    deja el rótulo en negrita y el resto en letra normal."""
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    pre = runs[0].text
    if runs[0].bold and len(runs) > 1 and pre.strip() and text.startswith(pre.strip()):
        rest = text[len(pre):] if text.startswith(pre) else text[len(pre.strip()):]
        runs[1].text = rest
        for r in runs[2:]:
            r.text = ""
        return
    runs[0].text = text
    for r in runs[1:]:
        r.text = ""


def _relabel_prefix(p, ident, label):
    """Cambia 'Table 5.1.1b.' por 'Table 5.1.1b (label).' conservando el formato del run."""
    old = ident + "."
    new = f"{ident} ({label})."
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new, 1)
            return
    _set_text_keep_first_run(p, p.text.replace(old, new, 1))


_TORNADO_LABELS = {
    "Product prices (mult)": ("Product prices", "×", "[S] registry"),
    "fruit": ("Fruit purchase price", "COP/kg", "UPRA (2023); DANE (2025)"),
    "CAPEX / FCI (mult)": ("Fixed capital", "×", "[S] registry"),
    "Production / demand (mult)": ("Production and demand", "×", "[S] registry"),
    "freight": ("Bulk vinegar freight", "COP/L", "Assumption [S]; no public tariff"),
    "bprice": ("Crude bromelain price", "COP/kg", "IndiaMART (2026); [S] registry"),
    "Discount rate r (real)": ("Real discount rate", "", "[S] registry"),
    "Feedstock & inputs (mult)": ("Feedstock and inputs", "×", "[S] registry"),
    "Tax / logistics cost (mult)": ("Tax and logistics", "×", "[S] registry"),
    "byield": ("Bromelain yield", "kg/t peel and core", "Banerjee et al. (2021); Campos et al. (2019)"),
    "ZNI electricity (COP/kWh)": ("Electricity", "COP/kWh", "[S] registry"),
    "LPG heat (COP/MJ)": ("LPG heat", "COP/MJ", "[S] registry"),
}


def _tv(key, v):
    """Formato de un valor de entrada del tornado."""
    if key == "Discount rate r (real)":
        return f"{v*100:.1f} %".replace(".0 %", " %")
    if key == "byield":
        return f"{v:.2f}".rstrip("0").rstrip(".") if v < 10 else _f(v, 0)
    if abs(v) < 10:
        return f"{v:.2f}".rstrip("0").rstrip(".")
    return _f(v, 0)


def _ins_tornado_base_case(ins, a, tt, mc, pend):
    """Sección 5.6.0: tornado del caso base con las cuatro hipótesis específicas (fruta, flete, bromelina)."""
    tr = {r["key"]: r for r in tt["tornado"]}
    fr_, fl_, by_, bp_ = tr["fruit"], tr["freight"], tr["byield"], tr["bprice"]
    mcx = tt["mc_extended_12"]
    comb = tt["combined_fixed"]
    ins.insert_p(
        a,
        "Table 5.6.0 moves aggregate multipliers. The four assumptions that carry the base case are varied one at "
        "a time in Table 5.6.0b and Figure 5.6.0, with the design fixed and the operation re-optimized by the "
        f"MILP. The fruit purchase price runs from {_f(fr_['low'], 0)} to {_f(fr_['high'], 0)} COP/kg: the upper "
        "value is the highest 2023 farm-gate production cost of four Colombian pineapple regions, 548 to 1,084 "
        "COP/kg (UPRA, 2023), below which first-grade fruit is not sold; wholesale prices were 1,722 to 3,933 "
        "COP/kg in September 2025 (DANE, 2025). Bulk vinegar freight from the Bajo Atrato runs from 0 to "
        f"{_f(fl_['high'], 0)} COP/L, the registry range for river freight; no public tariff for Atrato river "
        f"cargo was found, so this range is an assumption. The bromelain yield runs from {_tv('byield', by_['low'])} "
        f"kg/t, reported for fresh pineapple processing waste (Banerjee et al., 2021), to "
        f"{_tv('byield', by_['high'])} kg/t, the best value for carrageenan precipitation (Campos et al., 2019), "
        "which is also the base value, so its bar is one-sided. The price of crude bromelain runs from "
        f"{_f(bp_['low'], 0)} COP/kg, the median of public wholesale quotes for food-grade bromelain of 1,200 to "
        f"2,400 GDU/g (IndiaMART, 2026), to {_f(bp_['high'], 0)} COP/kg. The aggregate rows are evaluated in the "
        "TEA with flows fixed, as in Table 5.6.0.",
    )
    rows = []
    for r in tt["tornado"]:
        lab, unit, src = _TORNADO_LABELS.get(r["key"], (r["label"], r.get("unit", ""), "[S] registry"))
        u = f" {unit}" if unit and unit != "×" else ""
        pre = "×" if unit == "×" else ""
        rng = f"{pre}{_tv(r['key'], r['low'])} / {pre}{_tv(r['key'], r['base'])} / {pre}{_tv(r['key'], r['high'])}{u}"
        thr = r.get("zero_NPV_threshold")
        thr_s = (f"{pre}{_tv(r['key'], thr)}{u}" if thr is not None else "none in range")
        rows.append([f"{lab} ({rng})", _s(r["NPV_low_MM"], 0), _s(r["NPV_high_MM"], 0), thr_s, src])
    ins.insert_table(
        a,
        "Table 5.6.0b. Tornado of the base-case NPV: low, base and high value of each input, NPV at each "
        "extreme and value at which the NPV is zero (MM COP; specific inputs: MILP with the design fixed).",
        ["Input (low / base / high)", "NPV at low", "NPV at high", "NPV = 0 at", "Source of the range"],
        rows, right_align_cols=[1, 2])
    ins.insert_figure(
        a, "fig_v15_09_tornado_base_case.png",
        "Figure 5.6.0. Tornado of the primary base-case NPV (MM COP). Orange: low value of the input; blue: high "
        "value. Specific inputs evaluated in the MILP with the design fixed; aggregate inputs in the TEA with "
        "flows fixed.")
    ins.insert_p(
        a,
        f"The NPV is zero at a fruit price of {_f(fr_['zero_NPV_threshold'], 0)} COP/kg, a freight of "
        f"{_f(fl_['zero_NPV_threshold'], 0)} COP/L, a bromelain yield of {_tv('byield', by_['zero_NPV_threshold'])} "
        f"kg/t or a bromelain price of {_f(bp_['zero_NPV_threshold'], 0)} COP/kg. The fruit threshold is close to "
        "the lowest regional production cost (548 COP/kg in Alto Sinú) and below the other three, so the base case "
        "needs reject fruit bought near or below its production cost. The freight threshold is inside the registry "
        "range, and the low quotes for bromelain already put its price below its threshold in this design. In "
        "the fixed design "
        f"the fruit price swings the NPV by {_f(fr_['swing_MM'], 0)} MM COP, second only to product prices "
        f"({_f(tr['Product prices (mult)']['swing_MM'], 0)} MM COP).",
        bold_prefix="Thresholds. ",
    )
    reo = tt.get("reopt") or {}
    cv = comb["values"]
    ins.insert_p(
        a,
        f"With fruit at {_f(cv['fruit'], 0)} COP/kg, freight at {_f(cv['freight'], 0)} COP/L and bromelain at "
        f"{_f(cv['bprice'], 0)} COP/kg together, the fixed design loses money (NPV {_s(comb['NPV_MM'], 0)} MM COP, "
        f"margin {_s(comb['margin_MM'], 0)} MM COP/year) even after the MILP cuts the fruit bought to "
        f"{_f(comb['fruit_t'], 0)} t/year.",
        bold_prefix="Combined case. ",
    )
    need = ("fruit_high", "fruit_threshold", "freight_high", "freight_threshold", "bprice_low", "byield_low",
            "bprice_high", "combined")
    if all(k in reo for k in need):
        rf_h, rf_t, rl_h, rl_t = reo["fruit_high"], reo["fruit_threshold"], reo["freight_high"], reo["freight_threshold"]
        rb_l, ry_l, rb_h, rc = reo["bprice_low"], reo["byield_low"], reo["bprice_high"], reo["combined"]
        lim = tt.get("reopt_time_limit_s", 400)
        ins.insert_p(
            a,
            f"Each specific extreme, threshold and the combined case was re-solved with the design free (HiGHS, "
            f"{lim:.0f} s, gap below 0.5 %). For fruit price and freight the design barely changes: at "
            f"{_f(fr_['high'], 0)} COP/kg of fruit the NPV is {_s(rf_h['NPV_MM'], 0)} MM COP, at "
            f"{_f(fl_['high'], 0)} COP/L of freight {_s(rl_h['NPV_MM'], 0)} MM COP, and at both thresholds it stays "
            f"at zero ({_s(rf_t['NPV_MM'], 0)} and {_s(rl_t['NPV_MM'], 0)} MM COP), so these two thresholds do not "
            "depend on the design. Bromelain is different: at "
            f"{_f(bp_['low'], 0)} COP/kg or {_tv('byield', by_['low'])} kg/t the optimizer drops the bromelain "
            f"line, the FCI falls to {_f(rb_l['FCI_MM'])} MM COP and the NPV is {_s(rb_l['NPV_MM'], 0)} and "
            f"{_s(ry_l['NPV_MM'], 0)} MM COP. Without bromelain the plant still has a positive NPV, so the "
            "bromelain thresholds of Table 5.6.0b hold only for a plant that has already built the bromelain line. "
            f"At {_f(bp_['high'], 0)} COP/kg the optimizer adds lime pretreatment and freeze-drying and reaches "
            f"{_s(rb_h['NPV_MM'], 0)} MM COP. In the combined case the optimizer shuts every product line and the "
            f"best design found still has an NPV of {_s(rc['NPV_MM'], 0)} MM COP: no profitable plant exists "
            "with costly fruit, freight and cheap bromelain together.",
            bold_prefix="Re-optimized design. ",
        )
    else:
        ins.insert_p(a, pend("re-optimization of the base-case design at the tornado extremes not yet computed"))
    sp = mcx.get("spearman", {})
    ins.insert_p(
        a,
        "When these four inputs are added to the Monte Carlo sampling as PERT distributions over the ranges of "
        "Table 5.6.0b (modes of 400 COP/kg, 450 COP/L, which is the registry's central freight, 3 kg/t and "
        "300,000 COP/kg; "
        f"flows fixed at the base case, N = {mcx['n_iter']:,}), P(NPV > 0) falls from {mc['P_pos']*100:.1f} % to "
        f"{mcx['P_pos']*100:.1f} %, the mean NPV from {_s(mc['mean_MM'])} to {_s(mcx['mean_MM'])} MM COP, the "
        f"median to {_s(mcx['median_MM'])} MM COP and the CVaR at 5 % to {_s(mcx['CVaR5_MM'], 0)} MM COP. The "
        f"fruit price (Spearman {_s(sp.get('fruit', 0.0), 2)}) ranks with product prices "
        f"({_s(sp.get('Product prices (mult)', 0.0), 2)}); freight and the bromelain price follow "
        f"({_s(sp.get('freight', 0.0), 2)} and {_s(sp.get('bprice', 0.0), 2)}). These draws keep the design "
        "and the bromelain line fixed, so they overstate the bromelain downside that a re-designed plant would "
        "avoid. On present evidence the base case is viable only if fruit is bought near its production cost and "
        "vinegar leaves the Bajo Atrato at low cost; a peel bromelain trial and a price quote before the "
        "investment decide whether the bromelain line is built.",
        bold_prefix="Uncertainty of the four assumptions. ",
    )


def rewrite_chapters_5_6(doc, ins, db):
    c = db["A_core"]["central_no_spec"]
    pr, led, tea, fis, sz = c["products"], c["ledger"], c["tea"], c["fiscal"], c["sizes"]
    rb, vb = led["rev_breakdown_MM"], led["var_breakdown_MM"]
    mc = db["I_stochastic_mc_evei"]["mc_no_spec"]
    torn = {t["label"]: t for t in mc["tornado"]}
    n1 = db["N_revisor2_v4_campaign"]["N1_H1_non_strawman"]
    n2 = db["N_revisor2_v4_campaign"]["N2_freight_and_leaves"]
    n3 = db["N_revisor2_v4_campaign"]["N3_H2_flexibility"]
    n4 = db["N_revisor2_v4_campaign"]["N4_clean_carr_and_multiscale"]
    n5 = db["N_revisor2_v4_campaign"]["N5_mirr_and_des_conv"]
    HY = HT.build(db)
    mga = db["L_mga_social_summary"]["base_no_spec"]
    import correcciones_jurado_alcance as CJ     # observaciones M9 y M10 del jurado
    VA = CJ.cifras(db)
    pr = CJ.pr_corregido(pr, VA)
    mga = CJ.mga_corregido(mga, VA)
    m9 = VA["M9_acv"]
    h2 = db["H_stage2_dynamic"]["central_no_spec"]
    rv = {r["key"]: r for r in db["R_reformulation"]["variants"]}
    r1, r2 = rv["R1_leaf_vinegar_restored"], rv["R2_reject_supply_25pct"]
    gx = rv["R3_gasifier_capex_25pct_export"]
    core45, pw2 = rv["R4_core_bromelain_4p5"], rv["R4_powder_price_x2"]
    cfg = c["cfg"]
    fis_rows = db["C_fiscal"]

    fruit_share = pr["fruta_t"] / 6146.0 * 100.0
    gap_pct = c["gap"] * 100.0
    brom_share = rb["bromelain"] / led["margin_MM"] * 100.0
    fruit_price = vb["fruit"] / pr["fruta_t"] * 1000.0  # COP/kg (MM COP / t × 1e6 / 1e3)
    seq = n1["six_sequential_orders"]
    pulp_first = [r for r in seq if r["order"].startswith("pulp")]
    seq_best = max(seq, key=lambda r: r["NPV_MM"])
    expert = n1["expert_heuristic"]
    it2 = n1["iterative_2pass"]
    s_mkt, s_cap = n1["seasonality_regimes"]["market_limited"], n1["seasonality_regimes"]["capacity_limited"]
    fr = {round(x["freight_COP_L"]): x for x in n2.get("bulk_vinegar_freight", [])}
    tt = db.get("T_tornado_caso_base")
    ttr = {r["key"]: r for r in tt["tornado"]} if tt else {}
    mcx = tt["mc_extended_12"] if tt else None
    carr = {(x["yield_kg_tcc"], x["price_COP_kg"]): x for x in db["J_carr_multiscale_social"]["carrageenan_phase_map"]}
    stress = {x["scenario"].split(" (")[0]: x for x in n5["stress_base_no_spec"]}
    e2 = h2["certified_e2_tea"]
    des = {x["scenario"]: x for x in h2["des_peak_may"]}
    des_u = des.get("Unmitigated (No Peak-Shaving)")
    des_h = des.get("VBA Off-Peak + Holiday Shift")
    alt_reg = [r for r in fis_rows if r.get("regime") != "law_1816"]
    alt_npv = [r["no_spec_opt"]["NPV_MM"] for r in alt_reg if "no_spec_opt" in r]
    law_bib = next((r["no_spec_opt"] for r in fis_rows if r.get("regime") == "law_1816"), None)
    alt_wine = [r["no_spec_opt"].get("vino_bot_m3", 0.0) for r in alt_reg if "no_spec_opt" in r]
    exc_vs_net = ("more than the plant keeps" if fis["excise_bot"] > fis["net_bot"]
                  else "almost as much as the plant keeps" if fis["excise_bot"] > 0.8 * fis["net_bot"]
                  else "less than the plant keeps")

    pending = []

    def pend(what):
        pending.append(what)
        return _pend(what)

    # Closures of the pending marks (run_marcas_pendientes.py, block W of cifras_v15.json)
    WP = db.get("W_marcas_pendientes", {}).get("post", {})
    WK = db.get("W_marcas_pendientes", {}).get("kin")

    def _kin_cells(r):
        fx, fr = r.get("fixed", {}), r.get("free", {})
        c1 = _s(fx["NPV_MM"]) if fx.get("feasible") else "infeasible"
        c2 = (f"{_s(fr['NPV_MM'])} (gap {fr['gap_pct']:.2f} %)") if fr.get("feasible") else "infeasible"
        if fx.get("feasible") and fr.get("feasible"):
            eff = f"re-design gains ≤ {_f(max(fr['dual_MM'] - fx['margin_MM'], 0.0))} MM/yr of margin"
        else:
            eff = "—"
        return [c1, c2, eff]

    def _kin_txt(k):
        parts = []
        for key, f in (("kin_fast", k["f_min"]), ("kin_slow", k["f_max"])):
            r = k["rows"].get(key)
            if not r:
                continue
            fx, fr = r.get("fixed", {}), r.get("free", {})
            if fx.get("feasible") and fr.get("feasible"):
                parts.append(f"at f = {f:.2f} the base design keeps NPV {_s(fx['NPV_MM'])} MM COP and the "
                             f"re-optimized plant reaches {_s(fr['NPV_MM'])} MM COP (gap {fr['gap_pct']:.2f} %), so "
                             f"re-designing for that kinetics gains at most "
                             f"{_f(max(fr['dual_MM'] - fx['margin_MM'], 0.0))} MM COP/year of margin")
            elif fr.get("feasible"):
                parts.append(f"at f = {f:.2f} the base design cannot process the fruit and the re-optimized plant "
                             f"reaches {_s(fr['NPV_MM'])} MM COP (gap {fr['gap_pct']:.2f} %)")
            else:
                parts.append(f"at f = {f:.2f} no feasible design was found within the time limit")
        return ("Across the non-identifiable kinetic band (processing times multiplied by f), "
                + "; ".join(parts) + " (Table 5.11.0). "
                + ("The free solve returns the base design at both ends of the band, so the design holds across it "
                   "and only the NPV moves with the kinetics. "
                   if all(k["rows"][x]["free"].get("design") == k["rows"][x]["fixed"].get("design")
                          for x in k["rows"] if k["rows"][x]["free"].get("feasible")) else ""))

    def _h3c_txt(c):
        f1 = c["first"]
        eg = c["eps_gaps"]
        res = (f"Its bounds place the first segment between {_f(f1['mac_lo_COP_t'], 0)} and "
               f"{_f(f1['mac_hi_COP_t'], 0)} COP/t, so it is "
               + ("resolved against" if f1["resolved"] else "not resolved against")
               + " the 250,000 COP/t threshold (adopted as an assumption because no official source was found for "
               "it). ")
        return (f"The margin–net GWP front was re-optimized with that baseline, capping the fruit credit at the "
                f"{_f(c['cap_t'])} t of reject fruit (Table 5.9.0a, Figure 5.9.0). The net GWP runs from "
                f"{_s(c['g0'], 0)} t CO₂e/year at the economic optimum to {_s(c['gmin'], 0)} t at the minimum-GWP "
                f"design, which buys only reject fruit and all the leaves and has NPV "
                f"{_s(c['front'][-1]['NPV_MM'], 0)} MM COP. "
                + (f"The intermediate epsilon solves kept on the front closed with gaps of {min(eg):.1f}–{max(eg):.1f} %"
                   + (", so they bound the front rather than locate it" if c.get("loose") else "") + ". "
                   if eg else "")
                + (f"The epsilon point at {', '.join(f'{d['frac']*100:.0f}' for d in c['dropped'])} % of the range "
                   f"found no usable solution within the time limit and is left off the front. " if c.get("dropped") else "")
                + (pend("optimal intermediate points of the corrected H3 front: the epsilon solves closed only to "
                        + " and ".join(f"{d['gap_pct']:.1f} %" for d in c.get("loose", []))
                        + (", and one found no usable solution," if c.get("dropped") else "")
                        + " with HiGHS and SCIP in this environment") + " "
                   if (c.get("loose") or c.get("dropped")) else "")
                + f"The first segment abates {_f(f1['abated_cap_t'], 0)} t CO₂e/year at an incumbent cost of "
                f"{_f(f1['mac_margin_COP_t'], 0)} COP/t. " + res)
    pmap = WP.get("price_map_base", [])
    lca_c = WP.get("lca_contrib_base")
    soc_b = WP.get("social_base")
    hs_b = WP.get("hotspots_base")
    zom = WP.get("zomac_base")
    _sup = db.get("W_marcas_pendientes", {}).get("supply", {}).get("rows", [])
    sup_r = sorted([r for r in _sup if r.get("feasible")], key=lambda r: r["supply_mult"])
    sup_lo = sup_hi = None
    sup_mults = ", ".join(format(r["supply_mult"], "g") for r in sup_r)
    if sup_r:
        _all = sorted([(r["supply_mult"], r["NPV_MM"]) for r in sup_r] + [(1.0, tea["NPV_MM"])])
        for (x0, y0), (x1, y1) in zip(_all, _all[1:]):
            if y0 < 0 <= y1:
                sup_lo, sup_hi = x0, x1
                break

    def _zero_cross(pts):
        """Value of x at which the NPV crosses zero, by linear interpolation on sorted (x, NPV) points."""
        pts = sorted(pts)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if y0 == 0:
                return x0
            if y0 * y1 < 0:
                return x0 + (x1 - x0) * (-y0) / (y1 - y0)
        return None

    if pmap:
        _base_pt = min(pmap, key=lambda r: abs(r["NPV_MM"] - tea["NPV_MM"]))
        pm_w0, pm_v0 = _base_pt["wine_pvp"], _base_pt["vin_price"]
        pm_vin_be = _zero_cross([(r["vin_price"], r["NPV_MM"]) for r in pmap if r["wine_pvp"] == pm_w0])
        pm_wine_be = _zero_cross([(r["wine_pvp"], r["NPV_MM"]) for r in pmap if r["vin_price"] == pm_v0])

    EARLIER = "earlier design"
    comp_intro = (
        "Comparison scenario: earlier design. The rest of this section documents the earlier "
        "superstructure, which still converted leaf juice into vinegar with panela and bought about a fifth "
        "of the fruit (in its original evaluation 1,276 t/year of fruit, 3,746 t/year of leaves, an NPV of "
        "5,273 MM COP and an MIRR of 13.4 %). Re-evaluated with the current model (endogenous storage and "
        "the exact statutory excise), that design is variant R1 of Table 5.12.2, with "
        f"{_f(r1['fruit_t'], 0)} t/year of fruit, {_f(r1['leaves_t'], 0)} t/year of leaves and an NPV of "
        f"{_s(r1['NPV_MM'])} MM COP; it is no longer a candidate because pineapple-leaf vinegar has no market "
        "(Section 5.12.2). Its figures are kept for comparison and for the structural lessons on the pulp, "
        "peel and wine lines; they do not describe the primary base case."
    )

    # ------------------------------------------------------------------
    # 1. Introducción del capítulo 5: párrafos heredados de la versión 2
    # ------------------------------------------------------------------
    ch5 = _find(doc, "Chapter 5.")
    p = _find_para(doc, "**Leaf-juice yield and labels.**", ch5) or _find_para(doc, "Leaf-juice yield and labels.", ch5)
    if p is not None:
        _set_text_keep_first_run(
            p,
            "Leaf-juice yield and labels. The primary base case does not use leaf juice, so the leaf-juice "
            "ethanol yield (20.7 kg/t, range 6.5–21.8 kg/t; Section 2.2.5) does not change it: at 6.5 kg/t the "
            f"re-optimized base keeps the same equipment and an NPV of {_s(db['B_leaves'][0]['NPV_MM'])} MM COP. "
            "The yield matters only for the comparison scenario, whose figures computed at the former value are "
            "labelled «(at 21.8 kg/t)».",
        )
    p = _find_para(doc, "**Optimality.**", ch5) or _find_para(doc, "Optimality. The central optimum", ch5)
    if p is not None:
        _set_text_keep_first_run(
            p,
            f"Optimality. The primary base case is solved to a {gap_pct:.2f} % gap (margin "
            f"{_f(c['obj'], 1)} MM COP/year against a dual bound of {_f(c['dual_bound'], 1)}; HiGHS 1.16). The "
            "comparison scenario was certified within 1.5 % by the nesting arguments of Section 5.1.1. Every "
            "hypothesis test reports its dual bound beside the solution.",
        )

    # ------------------------------------------------------------------
    # 2. Secciones 5.1–5.11: subsección de caso base + rótulos de comparación
    # ------------------------------------------------------------------
    sec_heads = {}
    for k in range(1, 12):
        sec_heads[k] = _find(doc, f"5.{k} ", "Heading 3")
    h512 = _find(doc, "5.12 ", "Heading 3")

    def open_section(k, title):
        h = sec_heads[k]
        anchor = _Anchor(h._p.getnext())
        ins.insert_p(anchor, f"5.{k}.0 {title}", style="Heading 4")
        return anchor

    def close_base(anchor, k):
        ins.insert_p(anchor, comp_intro, style="Normal", italic=True)

    # ---- 5.1 ----
    a = open_section(1, "Primary base case: the optimum on the reformulated superstructure")
    ins.insert_p(
        a,
        f"On the reformulated superstructure of Section 5.12.2, without leaf-juice vinegar, without sales of "
        f"surplus power and without the exploratory specialties, the MILP finds a plant that earns an annual "
        f"margin of {_f(led['margin_MM'])} MM COP with a dual bound of {_f(c['dual_bound'])} MM COP, a gap of "
        f"{gap_pct:.2f} %. It buys {_f(pr['fruta_t'], 0)} t/year of fruit, {fruit_share:.0f} % of the 2022 "
        f"harvest of Chocó, and no leaves. Its products are {_f(pr['botellas_clasico'], 0)} bottles of wine "
        f"({_f(pr['vino_bot_m3'])} m³), {_f(pr['vinagre_granel_m3'], 0)} m³ of bulk 5 % vinegar, "
        f"{_f(pr['harina_vendida_t'])} t of peel flour and {_f(pr['enzima_kg'], 0)} kg of crude bromelain. "
        f"Of the {_f(pr['vino_total_m3'])} m³ of wine fermented, {_f(pr['vino_a_vinagre_m3'])} m³ go to the "
        f"acetifier together with {_f(pr['jugo_cascara_vin_t'])} t of peel juice and "
        f"{_f(pr['azucar_t'])} t of panela, so the vinegar is made from pineapple, not from leaves. Tables "
        f"5.1.0a and 5.1.0b give its equipment and its annual ledger.",
    )
    eq_rows = [
        ["Front end (washing, sorting, crushing)", sz["Frente"]],
        ["Press (shared by pulp and peel)", sz["Prensa"]],
        ["Clarification", sz["Clarificación"].replace("Flotación", "Flotation")],
        ["Stabilization", sz["Estabilización"].replace("SO2", "SO₂")],
        ["Must store", sz["Almacén de mosto"]],
        ["Pulp winery", sz["Bodega"]],
        ["Peel-juice winery", sz["Bodega cáscara"]],
        ["Peel pretreatment", "water"],
        ["Peel bromelain (carrageenan extraction, spray drying)", sz["Enzima cáscara"].replace("Carr+SD ", "").replace("1200 t/a", "1,200 t/year capacity")],
        ["Wine storage tanks", sz["Tanques vino"]],
        ["Bottling line", sz["Embotelladora"].replace("bot/h", "bottles/h")],
        ["Acetifier", sz["Acetificador"]],
        ["Vinegar storage tanks", sz["Tanques vinagre"]],
        ["Flour dryer", sz["Secador"].replace("kg agua/h", "kg water/h")],
        ["Crown boiler", sz["Caldera de corona"]],
        ["Not selected", "leaf extractor, ethanol distillation, digester and biogas engine, gasifier, heat pump, "
                         "citric acid, xanthan, core module, specialty modules, third shift"],
    ]
    ins.insert_table(a, "Table 5.1.0a. Equipment of the primary base case.", ["Section", "Selected unit"], eq_rows)
    led_rows = [
        ["Bottled wine", _f(rb["wine_bot"])],
        ["Bulk vinegar", _f(rb["v_bulk"])],
        ["Peel flour", _f(rb["flour"])],
        ["Crude bromelain", _f(rb["bromelain"])],
        ["**Revenue**", f"**{_f(led['rev_MM'])}**"],
        [f"Fruit ({_f(pr['fruta_t'], 0)} t at {_f(fruit_price, 0)} COP/kg)", _f(-vb["fruit"])],
        ["Wine excise and packaging", _f(-vb["wine_tax_pack"])],
        ["Utilities", _f(-vb["util"])],
        ["Chemicals and enzymes", _f(-vb["chem"])],
        ["Panela and waste", _f(-(vb["panela"] + vb["waste"]))],
        ["**Contribution**", f"**{_f(led['contrib_MM'])}**"],
        ["Annualized capital charge (MILP)", _f(-(led["contrib_MM"] - led["margin_MM"]))],
        ["**Annual margin (MILP objective)**", f"**{_f(led['margin_MM'])}**"],
    ]
    ins.insert_table(a, "Table 5.1.0b. Annual ledger of the primary base case (MM COP/year, 2026).",
                     ["Item", "MM COP/year"], led_rows, right_align_cols=[1])
    ins.insert_p(
        a,
        f"The TEA closes with the MILP to the last digit (FCI and contribution gaps below 10⁻¹⁰ %; "
        f"Section 3.14): fixed-capital investment "
        f"{_f(tea['FCI_MM'])} MM COP (equipment purchase {_f(tea['purchase_MM'])}), working capital "
        f"{_f(tea['WC_MM'])}, EBITDA {_f(tea['ebitda_MM'])} MM COP/year, NPV {_s(tea['NPV_MM'])} MM COP, MIRR "
        f"{tea['MIRR_pct']:.2f} %, payback {tea['payback_yr']:.1f} years ({tea['payback_disc_yr']:.1f} "
        f"discounted) and {tea['workers']} workers. The design is thin: crude bromelain sales "
        f"({_f(rb['bromelain'])} MM COP/year) equal {brom_share:.0f} % of the annual margin and rest on an "
        f"assumed yield of {cfg['carr_yield_kg_tcc']:.1f} kg/t and price of {_f(cfg['carr_price_kg'], 0)} "
        f"COP/kg [S] (Section 5.4.0).",
    )
    ins.insert_p(
        a,
        f"Alternatives it beats. The six sequential fraction orders, a two-pass iteration and an expert "
        f"heuristic are compared with it in Table 5.12.1b (Section 5.9.0). Restricting supply to reject fruit "
        f"(1,536 t/year) makes the plant lose money (margin {_f(r2['margin_MM'])} MM COP/year, NPV "
        f"{_s(r2['NPV_MM'])} MM COP; Table 5.12.2). Adding the core bromelain module pays only at a core yield "
        f"of 4.5 kg/t (NPV {_s(core45['NPV_MM'])} MM COP) or a powder price of 80,000 COP/kg (NPV "
        f"{_s(pw2['NPV_MM'])} MM COP). The earlier design with leaf-juice vinegar would earn more (NPV "
        f"{_s(r1['NPV_MM'])} MM COP) but sells a product that has no market. "
        + "Figure 5.1.0 shows the option the MILP chose in each equipment group against the catalogue alternatives.",
    )
    ins.insert_figure(a, "fig_v15_12_base_design.png",
                      "Figure 5.1.0. Primary base case: option chosen in each equipment group (teal) among the "
                      "alternatives of the MILP superstructure (grey).", width_in=6.0)
    close_base(a, 1)

    # ---- 5.2 ----
    a = open_section(2, "Primary base case: balances and annual schedule")
    ins.insert_p(
        a,
        f"Each year the base case receives {_f(pr['fruta_t'], 0)} t of fruit and no leaves, presses "
        f"{_f(pr['mosto_m3'])} m³ of must and ferments {_f(pr['vino_total_m3'])} m³ of wine. The crown "
        f"({_f(pr['corona_caldera_t'])} t/year) fires a 100 kWt boiler that supplies "
        f"{_f(pr['heat_boiler_MJ']/1000.0)} GJ/year of heat; LPG supplies {_f(pr['heat_glp_MJ']/1000.0)} "
        f"GJ/year more. Net electricity demand is {_f(pr['elec_net_kWh']/1000.0)} MWh/year, total fossil energy "
        f"{_f(pr['fossil_GJ'], 0)} GJ/year and process water {_f(pr['water_t'], 0)} t/year. Table 5.2.0 gives "
        f"the monthly schedule: fruit intake follows the two harvest peaks, wine is made every month, and "
        f"vinegar output ranges from {_f(min(m['vin_m3'] for m in c['monthly']), 0)} to "
        f"{_f(max(m['vin_m3'] for m in c['monthly']), 0)} m³/month, lowest in November and May.",
    )
    mrows = []
    for m in c["monthly"]:
        mrows.append([str(m["month"]), _f(m["fruit_t"]), _f(m["wine_m3"]), _f(m["vin_m3"])])
    mrows.append(["**Year**", f"**{_f(sum(m['fruit_t'] for m in c['monthly']), 0)}**",
                  f"**{_f(sum(m['wine_m3'] for m in c['monthly']))}**",
                  f"**{_f(sum(m['vin_m3'] for m in c['monthly']), 0)}**"])
    ins.insert_table(a, "Table 5.2.0. Monthly schedule of the primary base case.",
                     ["Month", "Fruit (t)", "Wine (m³)", "Vinegar (m³)"], mrows, right_align_cols=[1, 2, 3])
    _mf = sum(m["fruit_t"] for m in c["monthly"])
    _mw = sum(m["wine_m3"] for m in c["monthly"])
    if abs(c['products']['fruta_t'] - _mf) >= 0.05 or abs(c['products']['vino_total_m3'] - _mw) >= 0.05:
      ins.insert_p(
        a,
        f"The monthly rows come from the same run as the annual totals but sum to "
        f"{_f(c['products']['fruta_t'] - _mf)} t less fruit and {_f(c['products']['vino_total_m3'] - _mw)} m³ "
        f"less wine than the annual figures ({_f(c['products']['fruta_t'])} t; "
        f"{_f(c['products']['vino_total_m3'])} m³); the difference has not been traced.",
        italic=True,
    )
    ins.insert_p(
        a,
        "The dynamic and hourly checks of this schedule (thermal stability of the fermenters and the "
        "acetifier, aeration cuts, peak-May dispatch under the 95 kW genset cap) are reported in Section "
        "5.12.4. "
        + "Figure 5.2.0a gives the block flow diagram with the annual mass and energy balance, and Figure 5.2.0b "
        "the monthly reception and production.",
    )
    ins.insert_figure(a, "fig_v15_13_base_flows.png",
                      "Figure 5.2.0a. Primary base case: block flow diagram with the annual mass and energy balance "
                      "(MILP results).")
    ins.insert_figure(a, "fig_v15_14_base_schedule.png",
                      "Figure 5.2.0b. Primary base case: monthly fruit reception and wine and vinegar production "
                      "(annual schedule of the MILP, Table 5.2.0).")
    # Distribución en planta: v15_integracion/distribucion_planta/ (layout_caso_base.json, mismo caso base)
    lay = _layout_caso_base()
    if lay:
        lm, ll = lay["meta"], lay["lot"]
        z_area = sum(z["w"] * z["h"] for z in lay["zones"])
        wet = next((e for e in lay["equipment"] if e["kind"] == "wetland"), None)
        ins.insert_p(
            a,
            f"Figure 5.2.0c gives the conceptual plant layout of the base case, drawn to scale from the equipment "
            f"of Table 5.1.0a on a {ll['w']:g} × {ll['h']:g} m site ({_f(ll['w'] * ll['h'], 0)} m², of which "
            f"{_f(z_area, 0)} m² in {len(lay['zones'])} zones between two internal truck roads). Wet material "
            f"moves west to east without crossings (fruit reception, wet processing hall, wine cellar and "
            f"bottling, peel juice and vinegar); the peel juice passes the cold bromelain module before its "
            f"fermenters; the crown boiler sits next to the peel-cake dryer, its largest heat user; and the "
            f"acetifier, the cellar chillers and the genset with its UPS are close together, so that aeration and "
            f"cooling ride through a power cut. Storage follows the tank-size rule of the model: wine "
            f"{lm['guarda_vino']} and vinegar {lm['guarda_vinagre']}. Reception holds one peak day "
            f"({_f(lm['pico_fruta_t_dia'])} t/day) in crates and the finished-goods store one month of output. "
            f"The equipment footprints, separations, stores, roads, offices and parking are assumptions [S]"
            + (f"; the constructed wetland (about {_f(wet['w'] * wet['h'], 0)} m²) still has to be sized with "
               f"measured COD" if wet else "")
            + ", the LPG separation (at least 7.6 m under NFPA 58 [S]) checked against Colombian rules and the "
            "supplier, and the orientation set from the prevailing wind, so a site plan still needs the site and "
            "footprint data of the detailed engineering (WP8). It replaces, for the base case, the hand-drawn "
            "layout of the earlier design (Figure 5.5).",
        )
        ins.insert_figure(a, "fig_v15_17_base_layout.png",
                          "Figure 5.2.0c. Primary base case: conceptual plant layout (plan view, to scale). Numbers "
                          "identify the equipment listed below the plan; grey numbers and [S] mark assumed items or "
                          "footprints.")
    else:
        ins.insert_p(
            a,
            pend("plant layout of the base case: the conceptual layout was drawn by hand for an earlier design from "
                 "approximate footprints and has not been redrawn for the base-case equipment; a site layout needs "
                 "the footprint and site data of the detailed engineering (WP8)"),
        )
    close_base(a, 2)

    # ---- 5.3 ----
    a = open_section(3, "Primary base case: what changes with scale")
    ins.insert_p(
        a,
        f"The base case is limited by its markets, not by supply: it buys {fruit_share:.0f} % of the fruit "
        f"because 500,000 bottles and 3,000 m³ of vinegar are the binding caps, and the market-to-supply ratio "
        f"is R_mkt = {s_mkt['R_mkt_ratio']:.2f} (Section 5.12.1). With uncapped wine and 6,000 m³ of vinegar "
        f"(R_mkt = {s_cap['R_mkt_ratio']:.2f}) the margin rises to {_f(s_cap['sim_margin_MM'])} MM COP/year and "
        f"the NPV to {_s(s_cap['sim_NPV_MM'])} MM COP, so growth depends on demand. The multi-scale "
        f"numbering-up table of earlier versions is withdrawn (Section 5.12.7). "
        + (f"Re-optimizing the plant at {sup_mults} "
           f"times the registered supply (Figure 5.3.0; gaps at most {max(r['gap_pct'] for r in sup_r):.2f} %) gives an "
           f"NPV of {', '.join(_s(r['NPV_MM'], 0) for r in sup_r)} MM COP. The NPV turns positive between "
           f"{_f(sup_lo, 2)} and {_f(sup_hi, 2)} times the registered supply, and above 1× it barely rises "
           f"({_s(sup_r[-1]['NPV_MM'], 0)} MM COP at {sup_r[-1]['supply_mult']:g}×), because the markets bind first."
           if sup_r else pend("supply-scale sweep of the primary base case, equivalent to Figure 5.7, not yet computed")),
    )
    if sup_r:
        ins.insert_figure(a, "fig_v15_16_supply_sweep.png",
                          "Figure 5.3.0. Supply-scale sweep of the primary base case: NPV and fruit bought when the "
                          "registered Chocó supply is scaled from 0.25 to 1.25 times, each point re-optimized.")
    close_base(a, 3)

    # ---- 5.4 ----
    a = open_section(4, "Primary base case: prices, excise and markets")
    ins.insert_p(
        a,
        f"Under Law 1816 of 2016 a bottle sold at {_f(fis['pvp'], 0)} COP pays {_f(fis['excise_bot'], 0)} COP "
        f"of departmental excise (Eq. 3.34, on the retail price without VAT and without the excise itself) and "
        f"{_f(fis['pack_bot'], 0)} COP of packaging, which leaves {_f(fis['net_bot'], 0)} COP per bottle "
        f"({_f(fis['net_L'], 0)} COP/L): the excise takes {exc_vs_net}. Bottled wine brings {_f(rb['wine_bot'])} MM COP/year, "
        f"bulk vinegar {_f(rb['v_bulk'])}, flour {_f(rb['flour'])} and crude bromelain {_f(rb['bromelain'])}. "
        f"Prices carry the project: the NPV falls to zero if all product prices drop "
        f"{(1.0-mc['breakeven_price_mult'])*100:.1f} %, and at ±20 % it ranges from "
        f"{_s(torn['Product prices (mult)']['NPV_lo_MM'], 0)} to {_s(torn['Product prices (mult)']['NPV_hi_MM'], 0)} "
        f"MM COP (Section 5.6.0).",
    )
    ins.insert_p(
        a,
        f"Three assumptions sit under these revenues. First, the vinegar leaves the plant with no freight cost; "
        f"at 250 and 450 COP/L of river and road freight the NPV becomes "
        f"{_s(fr[250]['NPV_MM']) if 250 in fr else pend('NPV at 250 COP/L')} and "
        f"{_s(fr[450]['NPV_MM']) if 450 in fr else pend('NPV at 450 COP/L')} MM COP (Table 5.12.1c)"
        + (f", and it is zero at {_f(ttr['freight']['zero_NPV_threshold'], 0)} COP/L (Table 5.6.0b)" if ttr else "")
        + f". Second, "
        f"the crude bromelain is valued at {cfg['carr_yield_kg_tcc']:.1f} kg/t and "
        f"{_f(cfg['carr_price_kg'], 0)} COP/kg; at 2.0 kg/t and 150,000 COP/kg the NPV is "
        f"{_s(carr[(2.0, 150000)]['NPV_MM'])} MM COP and at 3.0 kg/t and 500,000 COP/kg "
        f"{_s(carr[(3.0, 500000)]['NPV_MM'])} MM COP (Table 5.12.11). Third, all fruit is bought at "
        f"{_f(fruit_price, 0)} COP/kg, a reject-fruit price, although the plant buys {fruit_share:.0f} % of "
        f"the harvest"
        + (f"; the NPV is zero at {_f(ttr['fruit']['zero_NPV_threshold'], 0)} COP/kg (Table 5.6.0b)" if ttr else "")
        + f". Under the stricter regimes of Table 5.12.3 (three times the specific rate, the annulled "
        f"Decree 1474 of 2025 and the 2026 bill) the "
        f"re-optimized plant without specialties "
        f"{'stops bottling wine' if alt_wine and max(alt_wine) < 1.0 else 'bottles between ' + _f(min(alt_wine) if alt_wine else 0.0, 0) + ' and ' + _f(max(alt_wine) if alt_wine else 0.0, 0) + ' m³ of wine'} "
        f"and its NPV falls to between "
        f"{_s(min(alt_npv), 0) if alt_npv else pend('NPV under the alternative regimes')} and "
        f"{_s(max(alt_npv), 0) if alt_npv else ''} MM COP. The base-case column of that table keeps the "
        f"primary base case without bag-in-box, so its Law 1816 row ({_s(law_bib['NPV_MM']) if law_bib else ''} "
        f"MM COP) is the base case itself; bag-in-box is a packaging sensitivity. "
        + (f"With the design fixed, the NPV is zero at a vinegar price of {_f(pm_vin_be, 0)} COP/L when wine "
           f"sells at {_f(pm_w0, 0)} COP/bottle, and at a wine price of {_f(pm_wine_be, 0)} COP/bottle when vinegar "
           f"sells at {_f(pm_v0, 0)} COP/L (Table 5.4.0a); the market-size sweep of the base case is the demand map "
           f"of Table 5.12.5 (Section 5.9)."
           if pmap and pm_vin_be and pm_wine_be else
           pend("wine-price × vinegar-price map and market-size sweep of the base case, equivalent to "
                "Figures 5.9–5.10, not yet computed")),
    )
    if pmap:
        _wp = sorted(set(r["wine_pvp"] for r in pmap))
        _vp = sorted(set(r["vin_price"] for r in pmap))
        _cell = {(r["wine_pvp"], r["vin_price"]): r["NPV_MM"] for r in pmap}
        ins.insert_table(
            a,
            "Table 5.4.0a. NPV of the primary base case (MM COP) against the wine selling price (rows, COP/bottle) "
            "and the bulk vinegar price (columns, COP/L), design fixed and operation re-optimized in the MILP.",
            ["Wine \\ vinegar"] + [_f(v, 0) for v in _vp],
            [[_f(w, 0)] + [_s(_cell[(w, v)], 0) for v in _vp] for w in _wp],
            right_align_cols=list(range(1, len(_vp) + 1)))
    close_base(a, 4)

    # ---- 5.5 ----
    a = open_section(5, "Primary base case: leaves and energy")
    ins.insert_p(
        a,
        f"Leaves do not enter the base case. With leaf-juice vinegar removed, leaf juice has no outlet that "
        f"pays: the base collects no leaves at a foliar density of 125, 80 or 40 t/ha (Table 5.12.1c) and at "
        f"any leaf-juice yield tested from 6.5 to 20.7 kg/t (Figure 5.23). Leaves return only in exploratory designs "
        f"that sell surplus power: with the gasifier at 25 % of its estimated capital and power exported at the "
        f"diesel tariff, the plant takes {_f(gx['leaves_t'], 0)} t/year of leaves and generates "
        f"{_f(gx['elec_gas_kWh']/1000.0, 0)} MWh/year, but the NPV falls to {_s(gx['NPV_MM'])} MM COP.",
    )
    ins.insert_p(
        a,
        f"Energy enters through heat, not power. The crown boiler covers {_f(pr['heat_boiler_MJ']/1000.0)} GJ/year "
        f"and LPG {_f(pr['heat_glp_MJ']/1000.0)} GJ/year; electricity ({_f(pr['elec_net_kWh']/1000.0)} MWh/year) "
        f"comes from diesel generation in the non-interconnected zone. Gasification, the digester, the heat pump "
        f"and the Pinch network are not selected. Full energy autonomy is priced in Section 5.9.0.",
    )
    close_base(a, 5)

    # ---- 5.6 ----
    a = open_section(6, "Primary base case: economic, environmental and social performance under uncertainty")
    _odds_sentence = (
        "Viability is therefore close to even odds: the deterministic NPV is positive, but the expected NPV is "
        "near zero and slightly negative." if mc['mean_MM'] <= 0 else
        f"Both the deterministic and the expected NPV are positive, but {100 - mc['P_pos']*100:.1f} % of the "
        f"draws lose money, so viability is likely but not secure.")
    ins.insert_p(
        a,
        f"Techno-economic result. The base case has FCI = {_f(tea['FCI_MM'])} MM COP, NPV = "
        f"{_s(tea['NPV_MM'])} MM COP and MIRR = {tea['MIRR_pct']:.2f} % at a 10 % real discount rate. Under "
        f"correlated Monte Carlo sampling of the [S] parameters (N = {mc['n_iter']:,}, Section 4.8), P(NPV > 0) "
        f"= {mc['P_pos']*100:.1f} %, the mean NPV is {_s(mc['mean_MM'])} MM COP, the median "
        f"{_s(mc['P50_MM'])} MM COP, the 5th and 95th percentiles {_s(mc['P5_MM'], 0)} and "
        f"{_s(mc['P95_MM'], 0)} MM COP and the CVaR at 5 % {_s(mc['CVaR5_MM'], 0)} MM COP. " + _odds_sentence + " Table 5.6.0 ranks what moves it.",
    )
    t_rows = []
    for lab, lab_en in (("Product prices (mult)", "Product prices (×0.8 / ×1.2)"),
                        ("CAPEX / FCI (mult)", "Fixed capital (×0.8 / ×1.3)"),
                        ("Production / demand (mult)", "Production and demand (×0.75 / ×1.1)"),
                        ("Discount rate r (real)", "Real discount rate (8 % / 14 %)"),
                        ("Tax / logistics cost (mult)", "Tax and logistics (×0.9 / ×1.25)"),
                        ("Feedstock & inputs (mult)", "Feedstock and inputs (×0.85 / ×1.25)"),
                        ("ZNI electricity (COP/kWh)", "Electricity (1,100 / 1,800 COP/kWh)"),
                        ("LPG heat (COP/MJ)", "LPG heat (120 / 210 COP/MJ)")):
        t = torn[lab]
        t_rows.append([lab_en, _s(t["NPV_lo_MM"], 0), _s(t["NPV_hi_MM"], 0), _s(mc["prcc"][lab], 2)])
    ins.insert_table(a, "Table 5.6.0. Sensitivity of the base-case NPV: one-at-a-time ranges and PRCC (MM COP).",
                     ["Parameter (low / high)", "NPV at low", "NPV at high", "PRCC"], t_rows,
                     right_align_cols=[1, 2, 3])
    if tt is not None:
        _ins_tornado_base_case(ins, a, tt, mc, pend)
    st_b, st12, st15 = stress.get("Base"), stress.get("PDET Risk"), stress.get("High ZNI WACC")
    ins.insert_p(
        a,
        f"Financing. With the Stage-2 operability upgrades (genset, chiller and holiday dispatch; Section 5.12.4) "
        f"the FCI rises to {_f(e2['FCI_E2_MM'])} MM COP and the NPV falls to {_s(e2['NPV_E2_MM'])} MM COP. At a "
        f"12 % real rate, typical of PDET financing, it is {_s(st12['NPV_E2_MM']) if st12 else pend('NPV at 12 %')} "
        f"MM COP, and at 15 % {_s(st15['NPV_E2_MM']) if st15 else pend('NPV at 15 %')} MM COP (Table 5.12.14).",
    )
    ins.insert_p(
        a,
        f"Environment. On the linear GWP of the MILP the base case emits {_f(pr['gwp_proc_t'])} t CO₂e/year in "
        f"process. The no-plant baseline credits decomposition avoided only for the reject fruit, at most "
        f"{_f(VA['M4_alcance']['rechazo_t']['piso_25'], 0)} t/year, and the leaves, because fresh-market fruit "
        f"would be eaten, not left in the field (Section 4.2.5): {_f(pr['gwp_base_t'])} t, so the base case "
        f"emits a net {_s(pr['gwp_net_t'])} t CO₂e/year ({_s(m9['net_corr_35_t'])} t at 35 % post-harvest "
        f"loss). The earlier baseline, which credited every tonne of fruit bought ({_f(pr['gwp_base_v3_t'])} "
        f"t), gave {_s(pr['gwp_net_v3_t'])} t, an apparent saving that came from buying fresh-market fruit "
        f"(Table 5.12.8). "
        + (f"By source (Table 5.6.0c), diesel electricity gives {lca_c['share_pct']['electricity']:.0f} % of the "
           f"process GWP, glass bottles {lca_c['share_pct']['bottles']:.0f} %, the decomposition of residues the plant "
           f"does not use {lca_c['share_pct']['residue_decomposition_rest']:.0f} % and LPG heat "
           f"{lca_c['share_pct']['lpg_heat']:.0f} %. With the field decomposition factor between "
           f"{_f(min(d['ef_kg_t'] for d in m9['decomp_sensibilidad']), 0)} and "
           f"{_f(max(d['ef_kg_t'] for d in m9['decomp_sensibilidad']), 0)} kg CO₂e/t, the net balance stays between "
           f"{_s(min(d['gwp_net_corr_t'] for d in m9['decomp_sensibilidad']), 0)} and "
           f"{_s(max(d['gwp_net_corr_t'] for d in m9['decomp_sensibilidad']), 0)} t CO₂e/year, so no factor in the "
           f"literature range makes the base case a net sink."
           if lca_c else
           pend("life-cycle inventory, contribution analysis and decomposition-factor sensitivity of the base case, "
                "equivalent to Tables 5.6.4a–b and Figure 5.12, not yet computed"))
        + f" The two-stage stochastic program of the base case (Table 5.12.9a) gives a value of the stochastic "
        f"solution of at least {_f(HY['st']['VSS_lb_margin_MM'])} MM COP/year.",
    )
    ins.insert_p(
        a,
        f"Social. The plant employs {tea['workers']} people (labour {_f(tea['labor_MM'])} MM COP/year) and pays "
        f"growers {_f(vb['fruit'])} MM COP/year for fruit. At the official 9 % social discount rate, with the "
        f"DNP accounting price ratios and the wine excise kept as a cost, its social NPV is "
        f"{_s(mga['vpns_MM'])} MM COP, social IRR {mga['tirs_pct']:.1f} % and benefit–cost ratio "
        f"{mga['rbc']:.2f} (Table 5.12.13b). Treating the excise of {_f(mga['excise_transfer_MM'])} MM COP/year "
        f"as a transfer would raise the social NPV to {_s(mga['vpns_transfer_MM'])} MM COP, but that gain is the "
        f"tax on the wine, not a benefit of the plant (Section 5.12.8). "
        + (f"Value retained in Riosucio and Carmen del Darién, counted as payments for fruit, local wages and "
           f"local purchases, is {_f(soc_b['value_retained_MM'])} MM COP/year "
           f"({_f(soc_b['value_per_t_fruit_COP'], 0)} COP per tonne of fruit): fruit {_f(soc_b['fruit_payments_MM'])}, "
           f"wages {_f(soc_b['local_wages_MM'])} and purchases {_f(soc_b['local_purchases_MM'])} MM COP/year."
           if soc_b else pend("value retained in the territory for the base case, not yet computed")),
    )
    if lca_c:
        _ef = lca_c["EF"]
        _act = dict(electricity=("Diesel electricity", lca_c["parts_t"]["electricity"] / _ef["kWh"], "MWh",
                                 f"{_ef['kWh']:.3f} kg/kWh"),
                    bottles=("Glass bottles", lca_c["parts_t"]["bottles"] / _ef["bottle"] * 1000.0, "bottles",
                             f"{_ef['bottle']:.2f} kg/bottle"),
                    residue_decomposition_rest=("Unused residues left to decompose", None, "", "field factor"),
                    lpg_heat=("LPG heat", lca_c["parts_t"]["lpg_heat"] / _ef["lpg_MJ"], "GJ", f"{_ef['lpg_MJ']:.4f} kg/MJ"),
                    fruit_transport=("Fruit transport", lca_c["parts_t"]["fruit_transport"] / _ef["fruit_t"] * 1000.0,
                                     "t fruit", f"{_ef['fruit_t']:.2f} kg/t"),
                    biomass_boiler=("Crown biomass boiler", lca_c["parts_t"]["biomass_boiler"] / _ef["bio_MJ"], "GJ",
                                    f"{_ef['bio_MJ']:.4f} kg/MJ"),
                    panela=("Panela", None, "", "—"), effluent=("Effluent treatment", None, "", "—"))
        _rows = []
        for k, (lab, amt, un, efs) in sorted(_act.items(), key=lambda kv: -lca_c["parts_t"][kv[0]]):
            _rows.append([lab, (f"{_f(amt, 0)} {un}" if amt is not None else "—"), efs,
                          _f(lca_c["parts_t"][k]), f"{lca_c['share_pct'][k]:.1f} %"])
        _rows.append(["**Total process GWP**", "", "", f"**{_f(lca_c['total_t'])}**", "**100 %**"])
        ins.insert_table(
            a,
            "Table 5.6.0c. Contribution of each source to the process GWP of the primary base case (t CO₂e/year; "
            "activity amounts are annual and the emission factors are those of Section 4.2.5).",
            ["Source", "Activity", "Emission factor", "t CO₂e/year", "Share"], _rows, right_align_cols=[1, 3, 4])
    close_base(a, 6)

    # ---- 5.7 ----
    a = open_section(7, "Primary base case: hot spots")
    ins.insert_p(
        a,
        f"In the base case the largest variable costs are the wine excise and packaging "
        f"({_f(vb['wine_tax_pack'])} MM COP/year), fruit ({_f(vb['fruit'])}), utilities ({_f(vb['util'])}) and "
        f"chemicals and enzymes ({_f(vb['chem'])}); annualized capital takes "
        f"{_f(led['contrib_MM'] - led['margin_MM'])} MM COP/year of a {_f(led['contrib_MM'])} MM COP "
        f"contribution. The section-level hot-spot analysis of Table 5.12.13 covers the exploratory portfolio. "
        + ("Table 5.7.0 gives the same decomposition for the base case. Vinegar is the largest section by every "
           "measure, and the front end and the crown boiler use capital and power without selling anything, as "
           "expected for shared services."
           if hs_b else pend("hot spots of the base case by plant section, equivalent to Figure 5.17, not yet computed")),
    )
    if hs_b:
        ins.insert_table(
            a,
            "Table 5.7.0. Hot spots of the primary base case by plant section: annualized capital, electricity and "
            "revenue, with each section's share of the plant total.",
            ["Section", "Annualized capital (MM COP/yr)", "Electricity (MWh/yr)", "Revenue (MM COP/yr)"],
            [[k, f"{_f(v['capex_ann_MM'])} ({v['frac_capex']*100:.0f} %)", f"{_f(v['elec_MWh'])} ({v['frac_elec']*100:.0f} %)",
              f"{_f(v['revenue_MM'])} ({v['frac_rev']*100:.0f} %)"] for k, v in hs_b.items()],
            right_align_cols=[1, 2, 3])
    close_base(a, 7)

    # ---- 5.8 ----
    a = open_section(8, "Primary base case: verification")
    vi = _verificacion_independiente()
    _ledger = (f"For the base case, the MILP and the TEA share one ledger: FCI {_f(tea['reconciliation']['FCI_MILP_MM'])} "
               f"MM COP in both, and contributions of {_f(tea['reconciliation']['contrib_MILP_MM'])} MM COP/year that "
               f"agree to 10⁻¹² MM COP (Section 3.14). The SuperPro Designer package of Appendix E.2 was generated for "
               f"the exploratory design, not for the base case. ")
    if vi is None:
        ins.insert_p(a, _ledger + pend("independent verification of the base case (verificacion_independiente/verificar.py "
                                       "not yet run)"))
    else:
        bal = {r["variable"]: r for r in vi["balances"]}
        esc = vi["economia"]["escenarios"]
        cr = vi["compras"]["resumen"]
        ratios = [f["turton"] / f["principal"] for f in vi["compras"]["filas"] if not f["clase"].startswith("sin")]
        mass_keys = ["Mosto (m3/año)", "Vino total (m3/año)", "Ácido acético (kg/año)", "Harina (t/año)",
                     "Bromelaína (kg/año)", "Corona a caldera (t/año)", "Agua evaporada en secador (t/año)"]
        mass_dev = max(abs(bal[k]["diferencia"]) for k in mass_keys) * 100
        el = bal["Electricidad (MWh/año)"]["diferencia"] * 100
        heat = bal["Demanda de calor (GJ/año)"]["diferencia"] * 100
        heat76 = bal["Demanda de calor, secador al 76 % (GJ/año)"]["diferencia"] * 100
        fac0 = vi["economia"]["factor_compras_vpn_cero"]
        ins.insert_p(
            a,
            _ledger
            + "In its place, the base case was checked with an independent model written for that purpose in Python "
            "(modelos_pina/verificacion_independiente/, Appendix E.1). The code imports nothing from the main model; "
            "it takes the same design basis (the parameter registry, the selected capacities and the prices) and "
            "recomputes the mass and energy balances from stoichiometry and heats of formation, the peak-month load "
            "on each unit, purchase costs with textbook correlations (Turton et al., 2018; Seider et al., 2017; "
            "Towler and Sinnott, 2022) and the discounted cash flow. It is an in-house cross-check, not a commercial "
            "simulator: it carries no third-party property data or unit models, and it repeats the quantities and "
            "prices marked [S] instead of testing them.",
        )
        ins.insert_p(
            a,
            f"Table 5.8.0 gives the result. Mass flows and products agree within {mass_dev:.1f} %. Electricity is "
            f"{abs(el):.0f} % {'lower' if el < 0 else 'higher'}, inside a ±25 % tolerance for consumptions taken from "
            f"the literature. Heat demand is {heat:.0f} % higher because the thesis's 3.2 MJ per kg of water "
            f"evaporated implies a dryer efficiency of 76 %, against 60 % assumed in the check (at 76 % the "
            f"difference is {heat76:+.0f} %); the extra LPG costs about 140 MM COP/year and moves NPV by less than "
            f"1 %. With the thesis's quantities, purchase costs and conventions the independent cash flow gives an "
            f"NPV of {_s(esc['0_reproduccion']['VPN_MM'])} MM COP against {_s(tea['NPV_MM'])}, and "
            f"{_s(esc['1_balances_propios']['VPN_MM'])} MM COP with its own balances. Two slower technology "
            f"assumptions lower it but keep it positive: the acetifier at 40 kg/(m³·day), the low end of the range "
            f"of Emde (2017), needs 12.5 m³ instead of 10 m³ ({_s(esc['2_acetificador_40']['VPN_MM'])} MM COP), and "
            f"a 72-h fermentation needs a third fermenter ({_s(esc['3_fermentacion_72h']['VPN_MM'])} MM COP).",
        )
        ins.insert_p(
            a,
            f"The textbook correlations do not confirm the purchase cost item by item. They are fitted to industrial "
            f"chemical equipment, and at the sizes of this plant their ratio to the thesis's quotes runs from "
            f"{min(ratios):.1f} to {max(ratios):.0f} depending on the item. Where the size lies inside a "
            f"correlation's range, Turton and Seider put the purchase cost at {_f(cr['pec_turton_rango'])} MM COP "
            f"against {_f(cr['principal_total'])}, "
            f"{(cr['pec_turton_rango'] / cr['principal_total'] - 1) * 100:.0f} % more, at the upper edge of the "
            f"study class (±30 %) of Section 4.1; at that cost the NPV is "
            f"{_s(esc['4_compras_turton']['VPN_MM'])} MM COP, in line with the tornado of Section 5.6.0"
            + (f", where 30 % more capital gives {_s(ttr['CAPEX / FCI (mult)']['NPV_high_MM'])} MM COP and the NPV "
               f"is zero at {(ttr['CAPEX / FCI (mult)']['zero_NPV_threshold'] - 1) * 100:.0f} % more"
               if 'CAPEX / FCI (mult)' in ttr else "")
            + f". With the slower acetifier and fermentation the NPV of the check is zero with purchase costs "
            f"{(fac0 - 1) * 100:.0f} % above the thesis's. The timing convention also matters: the thesis spends 70 % of the capital in Year 1 while the "
            f"plant already runs at 50 %; with two construction years before any output (Peters et al., 2003) the NPV "
            f"of the thesis's own figures is {_s(esc['0_reproduccion']['VPN_libro_MM'])} MM COP. The check therefore "
            f"supports the balances, the sizing and the cash-flow arithmetic of the base case and the sign of its "
            f"deterministic NPV under the thesis's capital estimate; it does not narrow the capital uncertainty, "
            f"which needs vendor quotations (WP8).",
        )
        _rows = [
            ["Must (m³/year)", _f(bal["Mosto (m3/año)"]["tesis"]), _f(bal["Mosto (m3/año)"]["independiente"]),
             f"{bal['Mosto (m3/año)']['diferencia'] * 100:+.1f} %"],
            ["Acetic acid in vinegar (t/year)", _f(bal["Ácido acético (kg/año)"]["tesis"] / 1e3),
             _f(bal["Ácido acético (kg/año)"]["independiente"] / 1e3), f"{bal['Ácido acético (kg/año)']['diferencia'] * 100:+.1f} %"],
            ["Peel flour (t/year)", _f(bal["Harina (t/año)"]["tesis"]), _f(bal["Harina (t/año)"]["independiente"]),
             f"{bal['Harina (t/año)']['diferencia'] * 100:+.1f} %"],
            ["Bromelain (kg/year)", _f(bal["Bromelaína (kg/año)"]["tesis"], 0), _f(bal["Bromelaína (kg/año)"]["independiente"], 0),
             f"{bal['Bromelaína (kg/año)']['diferencia'] * 100:+.1f} %"],
            ["Heat demand (GJ/year)", _f(bal["Demanda de calor (GJ/año)"]["tesis"], 0),
             _f(bal["Demanda de calor (GJ/año)"]["independiente"], 0), f"{heat:+.1f} %"],
            ["Crown boiler heat (GJ/year)", _f(bal["Calor de la caldera de corona (GJ/año)"]["tesis"], 0),
             _f(bal["Calor de la caldera de corona (GJ/año)"]["independiente"], 0),
             f"{bal['Calor de la caldera de corona (GJ/año)']['diferencia'] * 100:+.1f} %"],
            ["Electricity (MWh/year)", _f(bal["Electricidad (MWh/año)"]["tesis"]), _f(bal["Electricidad (MWh/año)"]["independiente"]),
             f"{el:+.1f} %"],
            ["Purchased equipment (MM COP)", _f(cr["principal_total"]), f"{_f(cr['pec_turton_rango'])} (textbook, in range)",
             f"{(cr['pec_turton_rango'] / cr['principal_total'] - 1) * 100:+.0f} %"],
            ["NPV, same inputs (MM COP)", _s(tea["NPV_MM"]), _s(esc["0_reproduccion"]["VPN_MM"]),
             f"{(esc['0_reproduccion']['VPN_MM'] / tea['NPV_MM'] - 1) * 100:+.1f} %"],
            ["NPV, own balances (MM COP)", _s(tea["NPV_MM"]), _s(esc["1_balances_propios"]["VPN_MM"]),
             f"{(esc['1_balances_propios']['VPN_MM'] / tea['NPV_MM'] - 1) * 100:+.1f} %"],
            ["NPV, acetifier 40 kg/(m³·d) and 72-h fermentation (MM COP)", _s(tea["NPV_MM"]),
             _s(esc["3_fermentacion_72h"]["VPN_MM"]), f"{(esc['3_fermentacion_72h']['VPN_MM'] / tea['NPV_MM'] - 1) * 100:+.0f} %"],
        ]
        ins.insert_table(
            a,
            "Table 5.8.0. Independent Python check of the primary base case against the thesis model "
            "(verificacion_independiente/verificar.py; full comparison in VERIFICACION.md of that folder).",
            ["Quantity", "Thesis model", "Independent check", "Difference"], _rows, right_align_cols=[1, 2, 3])
    close_base(a, 8)

    # ---- 5.9 ----
    a = open_section(9, "Primary base case: hypothesis tests")
    _h1 = HY["h1"]
    ins.insert_p(
        a,
        f"H1, simultaneous against sequential design. As first stated, H1 claimed that the simultaneous design "
        f"outperforms all six sequential orders. On the base case {_h1['n_within']} of the six orders {'reaches' if _h1['n_within'] == 1 else 'reach'} the "
        f"simultaneous margin within its {_h1['gap']:.2f} % optimality gap; the best order "
        f"({_h1['best'].replace(' -> ', ', ')}) is {_h1['best_diff']:.3f} % below it, a difference the gap cannot "
        f"resolve, so that statement is not supported (Table 5.12.1b). What the results do support is the refined "
        f"H1 of Section 1.4, declared as a refinement made after the first results: the outcome of a sequential "
        f"design depends on the order. The two orders that start with the pulp earn "
        f"{_f(min(r['margin_MM'] for r in pulp_first))}–{_f(max(r['margin_MM'] for r in pulp_first))} MM COP/year "
        f"and end with {'negative NPV' if max(r['NPV_MM'] for r in pulp_first) < 0 else 'a lower NPV'} "
        f"({_s(min(r['NPV_MM'] for r in pulp_first))} and {_s(max(r['NPV_MM'] for r in pulp_first))} MM COP), "
        f"with FCI of up to {_f(max(r['FCI_MM'] for r in pulp_first))} MM COP, and an expert heuristic ends at "
        f"{_s(expert['NPV_MM'])} MM COP; which order is good is only known once the whole plant has been solved. "
        f"Ignoring seasonality costs {s_mkt['loss_pct']:.2f} % of margin at the base R_mkt = "
        f"{s_mkt['R_mkt_ratio']:.2f} and {s_cap['loss_pct']:.2f} % when capacity binds.",
    )
    _h2 = HY["h2"]
    _a2 = _h2["auto"]
    ins.insert_p(
        a,
        f"H2, energy autonomy. Capping fossil energy from {_f(_h2['base_GJ'], 0)} GJ/year to zero (Table 5.12.6) "
        + (f"gives a full-autonomy NPV of {_s(_a2['NPV_MM'])} MM COP (FCI {_f(_a2['FCI_MM'])} MM COP, gap "
           f"{_a2['gap_pct']:.2f} %) against {_s(tea['NPV_MM'])} MM COP for the base case. " if _a2.get("feasible")
           else "becomes infeasible before full autonomy. ")
        + (f"The bounds resolve the price: autonomy costs at least {_f(_h2['pen_lb'])} MM COP/year of margin. "
           if _h2["resolved"] else "The margin difference is within the gaps, so the price is not resolved. ")
        + f"With the flexibility index defined without truncation, {_h2['f_txt']}. "
        + (f"{_h2['why_f']}. " if _h2.get("why_f") else "")
        + f"Verdict: {HT.lc(_h2['verdict'])}.",
    )
    _h3 = HY["h3"]
    _fs = _h3["first"]
    ins.insert_p(
        a,
        f"H3, net GWP. With the corrected baseline (reject fruit and leaves only) the economic optimum is a net "
        f"emitter ({_s(pr['gwp_net_t'])} t CO₂e/year). "
        + (_h3c_txt(_h3["corr"]) if _h3.get("corr") else
           f"The front of Table 5.12.7 was optimized with the earlier "
           f"baseline, on which the optimum was net negative ({_s(_h3['g0'], 0)} t) and the minimum-GWP design "
           f"reached {_s(_h3['gmin'], 0)} t CO₂e/year; re-scored with the corrected baseline its end points are "
           f"{_s(_h3['g0_corr'], 0)} and {_s(_h3['gmin_corr'], 0)} t. "
           + pend("margin–net GWP front re-optimized with the corrected baseline"))
        + f"Verdict: {HT.lc(_h3['verdict'])}.",
    )
    if _h3.get("corr"):
        _c = _h3["corr"]
        _sb = {sg["to"]: sg for sg in _c["segs"]}
        _lab = lambda f: "Maximum margin" if f <= 0 else ("Minimum GWP" if f >= 1 else f"ε = {f*100:.0f} %")
        _rows = []
        for r in _c["front"]:
            sg = _sb.get(r["frac"])
            _rows.append([_lab(r["frac"]), _s(r["gwp_net_t"], 0), _f(r["ledger_margin_MM"]),
                          (_f(r["dual_MM"]) if r["frac"] < 1 else "—"), f"{r['gap_pct']:.2f} %",
                          _s(r["NPV_MM"], 0), _f(r["fruit_t"], 0), _f(r["leaves_t"], 0),
                          (f"{_f(sg['mac_lo_COP_t'], 0)}–{_f(sg['mac_hi_COP_t'], 0)}" if sg else "—")])
        ins.insert_table(a, "Table 5.9.0a. H3 on the primary base case: margin–net GWP front re-optimized with the "
                         "corrected baseline (fruit credit capped at the reject fruit). The last column bounds the "
                         "marginal abatement cost of the segment that ends at each point.",
                         ["Point", "Net GWP (t CO₂e/yr)", "Margin (MM/yr)", "Dual bound (MM/yr)", "MIP gap",
                          "NPV (MM)", "Fruit (t/yr)", "Leaves (t/yr)", "Segment cost (COP/t)"],
                         _rows, right_align_cols=[1, 2, 3, 4, 5, 6, 7, 8])
        ins.insert_figure(a, "fig_v15_15_h3_front.png",
                          "Figure 5.9.0. H3 on the primary base case: margin–net GWP front with the corrected "
                          "baseline; vertical bars run from the incumbent margin to the dual bound of each "
                          "epsilon solve.", width_in=6.0)
    _h4 = HY["h4"]
    ins.insert_p(
        a,
        f"H4, demand against technology. On the 4 × 4 demand map of the base case (Table 5.12.5) the NPV spans "
        f"{_f(_h4['span_dem'], 0)} MM COP and is positive in {_h4['n_pos']} of {_h4['n']} cells; the excise regimes "
        f"span {_f(_h4['span_fis'], 0)} MM COP; the technology options are not selected at central prices and could add at most "
        f"{_f(_h4['tech_bound'], 0)} MM COP of NPV by the dual bound of the base solve. Production "
        f"or demand 25 % lower gives an NPV of {_s(torn['Production / demand (mult)']['NPV_lo_MM'], 0)} MM COP. "
        + (f"The sign of the NPV is not resolved by the bound in {len(_h4['unres'])} cell(s). " if _h4["unres"] else "")
        + f"Verdict: {HT.lc(_h4['verdict'])}.",
    )
    _st = HY["st"]
    ins.insert_p(
        a,
        f"Two-stage stochastic program. With scenarios on fruit price, vinegar freight and bromelain price, "
        f"{_st['n_moved']} of five scenario optima change the design; the value of the stochastic solution is at "
        f"least {_f(_st['VSS_lb_margin_MM'])} MM COP/year and the expected value of perfect information at most "
        f"{_f(_st['EVPI_ub_margin_MM'])} MM COP/year (Table 5.12.9a). By margin the base design is the stochastic "
        f"choice; by expected NPV the {HT.lc(_st['best_npv_lab'])} is better by {_f(_st['npv_gain'])} MM COP. "
        + ("All candidates have a negative expected NPV because the scenario set is one-sided (four adverse "
           "scenarios, none favourable), so it works as a downside stress test." if _st["all_neg"] else ""),
    )
    close_base(a, 9)

    # ---- 5.10 ----
    a = open_section(10, "Primary base case: verdicts on H1–H4")
    vrows = [
        ["H1 as first stated: simultaneous design outperforms all six sequential orders",
         _h1["verdict_orig"], _h1["evidence"]],
        ["H1 refined: the sequential result depends on the order, which is unknown before the simultaneous solve",
         _h1["verdict_new"], _h1["evidence"]],
        ["H2. Autonomy has a price larger than the gap and lowers F",
         _h2["verdict"],
         (f"Full autonomy NPV {_s(_a2['NPV_MM'], 0)} against {_s(tea['NPV_MM'], 0)} MM COP; " if _a2.get("feasible") else "")
         + f"F = {_h2['Fd']:.2f} (diesel) and {_h2['Fa']:.2f} (autonomy)"],
        ["H3. The front abates GHG below 250,000 COP/t CO₂e [S]",
         _h3["verdict"],
         (f"Front with the corrected baseline: first-segment cost {_f(_h3['corr']['first']['mac_lo_COP_t'], 0)} "
          f"to {_f(_h3['corr']['first']['mac_hi_COP_t'], 0)} COP/t; optimum {_s(_h3['corr']['g0'], 0)}, minimum "
          f"{_s(_h3['corr']['gmin'], 0)} t CO₂e/year" if _h3.get("corr") else
          f"Earlier front: first-segment cost {_f(_h3['first']['mac_margin_COP_t'], 0)} COP/t at the incumbent, bounds {_f(_h3['first']['mac_lo_COP_t'], 0)} to {_f(_h3['first']['mac_hi_COP_t'], 0)}; optimum {_s(_h3['g0'], 0)}, minimum "
          f"{_s(_h3['gmin'], 0)} t CO₂e/year; corrected baseline {_s(_h3['g0_corr'], 0)} and {_s(_h3['gmin_corr'], 0)} t (front to be re-optimized)")],
        ["H4. Demand and excise govern bankability more than technology",
         _h4["verdict"],
         f"Demand map span {_f(_h4['span_dem'], 0)}, excise span {_f(_h4['span_fis'], 0)} MM COP; "
         f"NPV > 0 in {_h4['n_pos']} of {_h4['n']} cells; P(NPV > 0) = {mc['P_pos']*100:.1f} %"],
    ]
    ins.insert_table(a, "Table 5.10.0. Verdicts on the hypotheses for the primary base case.",
                     ["Hypothesis", "Verdict", "Evidence"], vrows)
    close_base(a, 10)

    # ---- 5.11 ----
    a = open_section(11, "Primary base case: multiscale couplings")
    ins.insert_p(
        a,
        f"The multiscale couplings were re-measured on the base case. Seasonal against flat sizing costs "
        f"{s_mkt['loss_pct']:.2f} % of the margin (NPV {_s(s_mkt['flat_eval_NPV_MM'])} against "
        f"{_s(s_mkt['sim_NPV_MM'])} MM COP). In the hourly simulation of the peak month, off-peak dispatch with "
        f"holiday shifting cuts fruit spoilage from {_f(des_u['spoilage_t'])} to {_f(des_h['spoilage_t'])} "
        f"± {_f(des_h['spoilage_ci95'])} t, with a 95th-percentile power peak of {_f(des_h['peak_kw_p95'])} kW "
        f"and {des_h['hours_above_95']:.2f} h above the 95 kW genset cap (Section 5.12.4). The kinetics–train coupling is a property of the fermentation train and "
        f"carries over (Section 5.11.3). "
        + (_kin_txt(WK) if WK else
           pend("kinetic band, plant–week and plant–territory couplings of the base case, equivalent to "
                "Table 5.1 and Figure 5.20, not yet computed"))
        + f"The plant–territory coupling of the exploratory scenario, leaf collection, does not arise: the base "
        f"case buys {_f(pr.get('hojas_t', 0.0), 0)} t of leaves. The coupling between fractions is H1 (Section 5.9).",
    )
    if WK:
        _kr = [WK["rows"][k] for k in ("kin_fast", "kin_slow") if k in WK["rows"]]
        _rows = [["Kinetics → plant (fast end)", f"f = {WK['f_min']:.2f}"] + _kin_cells(_kr[0])] if _kr else []
        if len(_kr) > 1:
            _rows.append(["Kinetics → plant (slow end)", f"f = {WK['f_max']:.2f}"] + _kin_cells(_kr[1]))
        _rows.append(["Plant ↔ harvest season", "flat sizing", f"{_s(s_mkt['flat_eval_NPV_MM'])}", "—",
                      f"{s_mkt['loss_pct']:.2f} % of margin"])
        _rows.append(["Plant → peak week (hourly DES)", "off-peak + holiday shift",
                      f"{_f(des_h['spoilage_t'])} t spoiled", "—",
                      f"P95 {_f(des_h['peak_kw_p95'])} kW, {des_h['hours_above_95']:.2f} h > 95 kW"])
        ins.insert_table(a, "Table 5.11.0. Multiscale couplings measured on the primary base case.",
                         ["Coupling", "Test", "NPV fixed design (MM) / result", "NPV re-optimized (MM)",
                          "Effect"], _rows, right_align_cols=[2, 3])
    close_base(a, 11)

    # Subtítulos y leyendas del diseño anterior dentro de 5.1–5.11
    in_range = False
    cap_re = re.compile(r"^\*?((?:Table|Figure|Figures) 5\.(?:[1-9]|1[01])(?:\.\d+[a-z]?)?(?:–5\.\d+)?)\.")
    for p in doc.paragraphs:
        if p._p is sec_heads[1]._p:
            in_range = True
            continue
        if p._p is h512._p:
            break
        if not in_range:
            continue
        txt = p.text.strip()
        if _is_heading(p, 4) and re.match(r"^5\.\d+\.\d+ ", txt) and not re.match(r"^5\.\d+\.0 ", txt):
            p.add_run(f" ({EARLIER})")
            continue
        m = cap_re.match(txt)
        if m and not txt.startswith("Table 5.1.0") and not re.match(r"^(?:Table|Figure) 5\.\d+\.0[a-z]?[ .]", txt):
            _relabel_prefix(p, m.group(1), EARLIER)

    # ------------------------------------------------------------------
    # 3. Capítulo 6
    # ------------------------------------------------------------------
    ch6 = _find(doc, "Chapter 6.")
    # Intro del capítulo
    first = _find_para(doc, "The simultaneous model changed the answer", ch6)
    if first is not None:
        _set_text_keep_first_run(
            first,
            "The value of a Bajo Atrato biorefinery lies in bottled wine, in vinegar fermented from wine and peel "
            "juice, in peel flour and in crude bromelain; not in a sugar hub, not in an energy island and not in "
            "the leaves. The plant is sized by two markets that have no data yet, and its viability is "
            f"{'close to even odds' if mc['mean_MM'] <= 0 else 'likely but not secure'} (P(NPV > 0) = {mc['P_pos']*100:.1f} %)"
            + (f", and unlikely once the fruit price, vinegar freight and bromelain are uncertain too "
               f"(P(NPV > 0) = {mcx['P_pos']*100:.1f} %)" if mcx else "")
            + ". This chapter discusses why, what it means for "
            "design methodology and for policy in non-interconnected zones, and what remains to be done.",
        )

    def replace_body(prefix, paragraphs, keep_first=0):
        """Sustituye el cuerpo de una sección por párrafos nuevos; conserva los primeros keep_first."""
        h = _find(doc, prefix)
        body = _body_after_heading(doc, h)
        anchor = _next_heading_anchor(doc, h)
        # solo cuerpo directo (no subsecciones): body ya se detiene en el primer encabezado
        for el in body[keep_first:]:
            _remove_el(el)
        for item in paragraphs:
            if isinstance(item, tuple):
                bold, txt = item
                ins.insert_p(anchor, txt, bold_prefix=bold)
            else:
                ins.insert_p(anchor, item)

    # 6.1
    p_train = None
    h61 = _find(doc, "6.1 ")
    for el in _body_after_heading(doc, h61):
        pp = next((q for q in doc.paragraphs if q._p is el), None)
        if pp is not None and pp.text.startswith("At the level of a fermentation train"):
            p_train = pp.text
    replace_body("6.1 ", [
        "The gain from deciding synthesis, sizing and operation together appears at two levels, and at each it "
        "has a different cause.",
        p_train or "At the level of a fermentation train, fixing the kinetics before sizing costs 7.1 to 9.0 % "
                   "of the total annualized cost (Section 2.8.2).",
        f"At the level of the plant, the primary base case gives a more nuanced answer than the earlier design. "
        f"With the superstructure and parameters fixed, the two sequential orders that start with the pulp end "
        f"with {'negative NPV' if max(r['NPV_MM'] for r in pulp_first) < 0 else 'a lower NPV'} ({_s(min(r['NPV_MM'] for r in pulp_first), 0)} and "
        f"{_s(max(r['NPV_MM'] for r in pulp_first), 0)} MM COP against {_s(tea['NPV_MM'])}), and an expert "
        f"heuristic loses money ({_s(expert['NPV_MM'], 0)} MM COP); but the best of the six orders and a "
        f"two-pass iteration find the simultaneous plant within the optimality gap (Section 5.9.0). The value "
        f"of simultaneous design is therefore insurance: it removes the risk of choosing the wrong order, a "
        f"risk worth about {_f(tea['NPV_MM'] - min(r['NPV_MM'] for r in pulp_first), 0)} MM COP of NPV here. "
        f"In the earlier design, where peel juice and leaf juice competed for one acetifier, the sequential "
        f"design lost 42.6 % of the margin; removing leaf-juice vinegar removed most of that competition.",
        f"Seasonality behaves as the dimensionless ratio R_mkt predicts: designing with average flows costs "
        f"{s_mkt['loss_pct']:.2f} % of the margin at the base R_mkt = {s_mkt['R_mkt_ratio']:.2f} and "
        f"{s_cap['loss_pct']:.2f} % when capacity binds (R_mkt = {s_cap['R_mkt_ratio']:.2f}), against 0.05 % in "
        f"the earlier design, which bought a fifth of the fruit. The more of the harvest the plant takes, the "
        f"more the seasonal model is worth.",
        f"The price of simultaneity is an MILP gap. For the base case it is small ({gap_pct:.2f} %, dual bound "
        f"{_f(c['dual_bound'])} MM COP/year), and every verdict reports its bound. Other runs, the exploratory "
        f"sweeps among them, keep weak bounds and are reported as best designs found. The alternative, a "
        f"nonconvex MINLP solved locally, would have offered no bound at all.",
    ])

    # 6.2
    replace_body("6.2 ", [
        ("The sugar hub. ",
         "The hub was the organizing idea of the earlier formulation. It does not enter the base case, and it "
         "does not enter even at three times the current citric-acid and xanthan prices (Table 5.12.2). The "
         "reasons are those found earlier: pineapple residue juices are dilute (60–110 g/L of sugar), which "
         "removes the benefit of vinasse recycle and puts hub ethanol above its price (Section 2.8.5); xanthan "
         "yields on pineapple residue are low; and the juices have a better use, as vinegar substrate and, for "
         "the peel, as the source of bromelain. The hub would return with concentrated sugar streams or a "
         "higher-value product."),
        ("Gasification. ",
         "Gasification is not selected in the base case even with its capital at 25 % of the estimate. With "
         f"surplus power sold at the diesel tariff it enters, takes {_f(gx['leaves_t'], 0)} t/year of leaves "
         f"and generates {_f(gx['elec_gas_kWh']/1000.0, 0)} MWh/year, but the NPV falls to "
         f"{_s(gx['NPV_MM'])} MM COP. The energy need of the plant is heat for drying and fermentation, which "
         f"a 100 kWt crown boiler covers ({_f(pr['heat_boiler_MJ']/1000.0)} GJ/year)."),
        ("What the off-grid condition does. ",
         f"The absent grid still shapes the design through the cost and emissions of diesel electricity "
         f"({_f(pr['elec_net_kWh']/1000.0)} MWh/year) and through operability: the Stage-2 analysis adds a "
         f"genset, a chiller and holiday dispatch that lower the NPV to {_s(e2['NPV_E2_MM'])} MM COP "
         f"(Section 5.12.4). Full autonomy costs {_f(tea['NPV_MM'] - n3['autonomy_100pct_base_NPV_MM'], 0)} "
         f"MM COP of NPV, so it is a policy choice, not an engineering default."),
    ])

    # 6.3
    replace_body("6.3 ", [
        ("Value density, revisited. ",
         "The optimization corrects the a priori ranking of fractions by value density twice. First, the "
         "binding constraint is the market of the product, not the fraction: once 500,000 bottles and 3,000 m³ "
         f"of vinegar are sold, more fruit has no value. Second, removing a product changes which residue is "
         f"worth collecting: without leaf-juice vinegar the leaves drop out and the plant buys "
         f"{fruit_share:.0f} % of the fruit instead of a fifth, making its vinegar from diverted wine and peel "
         f"juice. Value density is a property of a product in a market, not of a fraction."),
        ("Markets. ",
         f"The plant is limited by its markets and carried by its prices. The NPV is zero if prices fall "
         f"{(1.0-mc['breakeven_price_mult'])*100:.1f} %, crude bromelain sales equal {brom_share:.0f} % of the "
         f"margin on assumed yield and price, "
         + (f"and the NPV is also zero at a vinegar freight of {_f(ttr['freight']['zero_NPV_threshold'], 0)} COP/L, "
            f"a fruit price of {_f(ttr['fruit']['zero_NPV_threshold'], 0)} COP/kg or, once the bromelain line "
            f"is built, a bromelain price of {_f(ttr['bprice']['zero_NPV_threshold'], 0)} COP/kg (Table 5.6.0b). " if ttr else
            f"and vinegar freight of 250 and 450 COP/L "
            f"lowers the NPV to {_s(fr[250]['NPV_MM']) if 250 in fr else pend('NPV at 250 COP/L')} and "
            f"{_s(fr[450]['NPV_MM']) if 450 in fr else pend('NPV at 450 COP/L')} MM COP. ")
         + f"The excise takes "
         f"{_f(fis['excise_bot'], 0)} COP of a {_f(fis['pvp'], 0)} COP bottle, {exc_vs_net} "
         f"({_f(fis['net_bot'], 0)} COP), and under the stricter regimes tested the re-optimized plant without "
         f"specialties loses money (NPV {_s(min(alt_npv), 0) if alt_npv else ''} to {_s(max(alt_npv), 0) if alt_npv else ''} MM COP). All of these are assumptions today: the modelling consequence is to "
         f"replace demand caps by demand curves, and the practical one is that market, freight and bromelain "
         f"data come before further process modelling."),
        ("Transferability. ",
         "The method transfers to other seasonal tropical fruits in off-grid regions, mango, guava or passion "
         "fruit for example, with three requirements: a catalogue of TRL-9 alternatives for each fraction, "
         "with costs; a monthly supply profile; and demand caps or curves for each product. The result that "
         "markets bind before feedstock should be expected wherever the main product is a niche consumer good. "
         "The specific design does not transfer: it depends on the Chocó registry, the Colombian wine excise "
         "and the bromelain market."),
    ])

    # 6.4.1: última frase
    p = _find_para(doc, "Colombia's national bioeconomy strategy", ch6)
    if p is not None and "The optimal plant would retain" in p.text:
        head = p.text.split("The optimal plant would retain")[0]
        _set_text_keep_first_run(
            p,
            head + f"The base-case plant would employ {tea['workers']} people and pay growers "
            f"{_f(vb['fruit'])} MM COP/year for {_f(pr['fruta_t'], 0)} t of fruit, {fruit_share:.0f} % of the "
            f"department's harvest, most of it fruit that could be sold fresh; its social NPV at the official 9 % "
            f"rate, with DNP accounting prices and the wine excise kept as a cost, is {_s(mga['vpns_MM'])} MM COP. "
            + (f"It would retain {_f(soc_b['value_retained_MM'])} MM COP/year in the territory through fruit "
               f"payments, local wages and local purchases (Section 5.6)." if soc_b else
               pend("value retained in the territory for the base case not yet computed")),
        )
    # 6.4.2: viñetas con cifras del diseño anterior
    p = _find_para(doc, "**Excise on fruit wines.**", ch6) or _find_para(doc, "Excise on fruit wines.", ch6)
    if p is not None:
        _set_text_keep_first_run(
            p,
            p.text.replace("takes almost as much per bottle as the plant keeps",
                           f"takes {_f(fis['excise_bot'], 0)} COP per bottle, {exc_vs_net} "
                           f"({_f(fis['net_bot'], 0)} COP)")
            .replace("at its rates the best design makes no wine", "at its rates the re-optimized plant bottles no wine"),
        )
    p = _find_para(doc, "**Income tax and works for taxes.**", ch6) or _find_para(doc, "Income tax and works for taxes.", ch6)
    if p is not None:
        _set_text_keep_first_run(
            p,
            p.text.replace("would add about 1,600 MM COP of NPV",
                           "added about 1,600 MM COP of NPV to the earlier design "
                           + (f"and would add {_s(zom['dNPV_MM'])} MM COP to the base case (NPV {_s(zom['NPV_law_MM'])} to "
                              f"{_s(zom['NPV_extension_MM'])} MM COP, MIRR {zom['MIRR_law_pct']:.2f} % to "
                              f"{zom['MIRR_extension_pct']:.2f} %), if the ZOMAC rate of {zom['rate_extension']*100:.0f} % of "
                              f"the general rate for a {dict(mediana='medium', pequena='small', micro='micro').get(zom['size_class'], zom['size_class'])}-sized firm were extended to "
                              f"{zom['years_reduced'][-1]}, as bill PL 435/2025 proposes [S]; under the law in force the "
                              f"reduced rate ends before the plant would start in {zom['start_year']}"
                              if zom else pend("effect on the base case not yet computed")))
            .replace("such as roads for leaf collection", "such as the river pier and roads for fruit collection"),
        )

    # 6.5: objetivos 3–6 se reescriben; 1 y 2 se conservan con una precisión
    h65 = _find(doc, "6.5 ")
    body = _body_after_heading(doc, h65)
    pmap = {q._p: q for q in doc.paragraphs}
    start = None
    for i, el in enumerate(body):
        q = pmap.get(el)
        if q is not None and q.text.startswith("Objective 3"):
            start = i
            break
        if q is not None and q.text.startswith("**Objective 3"):
            start = i
            break
    for el in body:
        q = pmap.get(el)
        if q is not None and q.text.startswith("Objective 2") and "At the wine flow of the optimum" in q.text:
            _set_text_keep_first_run(q, q.text.replace("At the wine flow of the optimum",
                                                       "At the wine flow of the earlier design"))
        elif q is not None and "At the wine flow of the optimum" in q.text:
            for r in q.runs:
                if "At the wine flow of the optimum" in r.text:
                    r.text = r.text.replace("At the wine flow of the optimum", "At the wine flow of the earlier design")
    if start is not None:
        for el in body[start:]:
            _remove_el(el)
    anchor = _next_heading_anchor(doc, h65)
    ins.insert_p(anchor,
                 "The design problem was reformulated exactly as an MILP, except for the kinetics, with catalogue "
                 "disjunctions, exact size × hours products, a 24-period seasonal grid, Moresi's winery in linear "
                 "form with a filling-time rule, perishable buffers, blending, added sugar, market demand and, in "
                 "the reformulated superstructure, endogenous wine and vinegar storage that closes exactly with the "
                 f"TEA. The primary base case is solved to a {gap_pct:.2f} % gap; exploratory sweeps keep weaker "
                 "bounds and are reported as best designs found.",
                 bold_prefix="Objective 3: the simultaneous MILP. ")
    ins.insert_p(anchor,
                 f"The base case has an NPV of {_s(tea['NPV_MM'])} MM COP and an MIRR of {tea['MIRR_pct']:.2f} %, "
                 f"but under the [S] uncertainties P(NPV > 0) = {mc['P_pos']*100:.1f} % and the mean NPV is "
                 f"{_s(mc['mean_MM'])} MM COP: viability is {'close to even odds' if mc['mean_MM'] <= 0 else 'likely but not secure'}. The NPV is zero if prices fall "
                 f"{(1.0-mc['breakeven_price_mult'])*100:.1f} %; product prices, capital and volume dominate (PRCC "
                 f"{_s(mc['prcc']['Product prices (mult)'], 2)}, {_s(mc['prcc']['CAPEX / FCI (mult)'], 2)} and "
                 f"{_s(mc['prcc']['Production / demand (mult)'], 2)}). Three assumptions carry the result: crude "
                 f"bromelain ({brom_share:.0f} % of the margin), zero vinegar freight and fruit at "
                 f"{_f(fruit_price, 0)} COP/kg"
                 + (f"; the NPV is zero at {_f(ttr['fruit']['zero_NPV_threshold'], 0)} COP/kg of fruit or "
                    f"{_f(ttr['freight']['zero_NPV_threshold'], 0)} COP/L of freight, and with these assumptions "
                    f"uncertain too P(NPV > 0) = {mcx['P_pos']*100:.1f} % (Table 5.6.0b)" if ttr else "")
                 + f". Once only reject fruit and leaves are credited in the no-plant baseline, the plant is a net "
                 f"emitter ({_s(pr['gwp_net_t'])} t CO₂e/year); it employs {tea['workers']} people and has a social "
                 f"NPV of {_s(mga['vpns_MM'])} MM COP at 9 % with DNP accounting prices and the excise kept as a cost.",
                 bold_prefix="Objective 4: assessment under uncertainty. ")
    ins.insert_p(anchor,
                 f"The optimal plant buys {_f(pr['fruta_t'], 0)} t/year of fruit ({fruit_share:.0f} % of the "
                 f"2022 harvest) and no leaves, and sells {_f(pr['botellas_clasico'], 0)} bottles of wine, "
                 f"{_f(pr['vinagre_granel_m3'], 0)} m³ of vinegar made from wine and peel juice, "
                 f"{_f(pr['harina_vendida_t'])} t of peel flour and {_f(pr['enzima_kg'], 0)} kg of crude "
                 f"bromelain, with FCI = {_f(tea['FCI_MM'])} MM COP. Its equipment is a 2 t/h front end and one "
                 f"shared press, flotation and SO₂, two 10 m³ wineries for pulp and peel juice, a 500 bottles/h "
                 f"line, a 10 m³ acetifier, carrageenan bromelain extraction, a flour dryer and a 100 kWt crown "
                 f"boiler. On this base case the hypotheses come out as follows: H1 as first stated is not supported "
                 f"(the best sequential order matches the simultaneous plant within the gap), while the refined H1 "
                 f"is supported (the sequential result depends on the order, from {_s(HY['h1']['npv_min'], 0)} to "
                 f"{_s(HY['h1']['npv_max'], 0)} MM COP of NPV); H2 {HT.lc(HY['h2']['verdict'])}; H3 "
                 f"{HT.lc(HY['h3']['verdict'])}; H4 {HT.lc(HY['h4']['verdict'])} (Table 5.10.0).",
                 bold_prefix="Objective 5: the Bajo Atrato biorefinery. ")
    ins.insert_p(anchor,
                 "Markets, the wine excise, vinegar freight and the bromelain yield and price now limit the "
                 "project, not feedstock or technology. The order of work is therefore: a study of bulk vinegar "
                 "demand and freight; a peel bromelain trial with the Chocó cultivars and a price for crude "
                 "bromelain; a fruit-purchase agreement that fixes price and volume for most of the harvest; and "
                 "a study of the volume and price of bottled fruit wine (Table 6.1). The policy levers are demand, "
                 "a stable and differentiated excise for small regional fruit-wine producers, river logistics and "
                 "renewable electricity.",
                 bold_prefix="Objective 6: rules and policy. ")

    # 6.6 Limitaciones: viñetas del diseño anterior
    h66 = _find(doc, "6.6 ")
    lim_body = _body_after_heading(doc, h66)
    for el in lim_body:
        q = pmap.get(el) or next((x for x in doc.paragraphs if x._p is el), None)
        if q is None:
            continue
        t = q.text
        if t.startswith("Optimality.") or t.startswith("**Optimality.**"):
            _set_text_keep_first_run(q, f"Optimality. The primary base case is solved to a {gap_pct:.2f} % gap; "
                                        "the exploratory sweeps, the margin–GWP front among them, keep weak dual "
                                        "bounds and report the best design found. Polishing guarantees a local "
                                        "optimum among catalogue neighbours, not a global optimum.")
        elif t.startswith("Margin and NPV.") or t.startswith("**Margin and NPV.**"):
            _set_text_keep_first_run(q, t.replace(
                "the design with 500,000 bottles and no vinegar earns 184 MM COP/year and has an NPV of −5,409 MM COP (Section 5.9.2)",
                f"the expert-heuristic design earns {_f(expert['margin_MM'])} MM COP/year and has an NPV of "
                f"{_s(expert['NPV_MM'])} MM COP (Table 5.12.1b)"))
        elif "at the flow of the optimum" in t:
            _set_text_keep_first_run(q, t.replace("at the flow of the optimum", "at the flow of the earlier design"))
        elif "at which the margin of the optimum falls" in t:
            _set_text_keep_first_run(q, t.replace("at which the margin of the optimum falls",
                                                  "at which the margin of the earlier design falls"))
        elif t.startswith("Field-return accounting.") or t.startswith("**Field-return accounting.**"):
            _set_text_keep_first_run(q, t + " The base case collects no leaves, so this applies only to the "
                                            "comparison and exploratory designs.")
    anchor66 = _next_heading_anchor(doc, h66)
    lim_tpl = None
    for el in _body_after_heading(doc, h66):
        q = next((x for x in doc.paragraphs if x._p is el), None)
        if q is not None and q.text.startswith("Optimality.") and len(q.runs) > 1:
            lim_tpl = q
    for bold, txt in (
        ("Viability. ", f"P(NPV > 0) = {mc['P_pos']*100:.1f} % and the mean NPV is {_s(mc['mean_MM'])} MM COP; "
                        "the deterministic NPV is positive but the base case is not robustly viable under the "
                        "present [S] distributions"
                        + (f", and with the fruit price, freight and bromelain also uncertain P(NPV > 0) = "
                           f"{mcx['P_pos']*100:.1f} % and the mean NPV is {_s(mcx['mean_MM'])} MM COP." if mcx else ".")),
        ("Bromelain. ", f"Crude bromelain sales ({_f(rb['bromelain'])} MM COP/year) equal {brom_share:.0f} % of "
                        f"the margin and rest on an assumed yield of {cfg['carr_yield_kg_tcc']:.1f} kg/t and a "
                        f"price of {_f(cfg['carr_price_kg'], 0)} COP/kg [S] (Table 5.12.11)"
                        + (f"; the NPV is zero at {_tv('byield', ttr['byield']['zero_NPV_threshold'])} kg/t or "
                           f"{_f(ttr['bprice']['zero_NPV_threshold'], 0)} COP/kg, and public wholesale quotes for "
                           f"food-grade bromelain are near {_f(ttr['bprice']['low'], 0)} COP/kg (Table 5.6.0b)"
                           + (f"; at that price the re-optimized design drops the bromelain line and keeps an NPV "
                              f"of {_s(tt['reopt']['bprice_low']['NPV_MM'], 0)} MM COP." if tt.get("reopt", {}).get("bprice_low") else ".")
                           if ttr else ".")),
        ("Vinegar freight. ", "The base case carries no freight for 3,000 m³ of bulk vinegar; "
                              + (f"its NPV is zero at {_f(ttr['freight']['zero_NPV_threshold'], 0)} COP/L and no "
                                 "public tariff for Atrato river cargo was found (Table 5.6.0b)." if ttr else
                                 f"at 250 COP/L its NPV is "
                                 f"{_s(fr[250]['NPV_MM']) if 250 in fr else pend('NPV at 250 COP/L')} MM COP.")),
        ("Fruit price and supply. ", f"All fruit is priced at {_f(fruit_price, 0)} COP/kg, a reject-fruit price, "
                                     f"although the plant buys {fruit_share:.0f} % of the harvest; buying that "
                                     "share needs purchase agreements whose price is not yet known"
                                     + (f"; the NPV is zero at {_f(ttr['fruit']['zero_NPV_threshold'], 0)} COP/kg, "
                                        "against regional production costs of 548 to 1,084 COP/kg (UPRA, 2023)."
                                        if ttr else ".")),
        ("Base-case checks still open. ", ("One result is still marked in Chapter 5: the intermediate optimal "
                                           "points of the margin–GWP front (H3), which with the corrected baseline "
                                           "are only bounded. The base case was verified with an independent Python "
                                           "model, not a commercial simulator (Section 5.8.0); it confirms the "
                                           "balances and the cash flow but cannot confirm purchase costs item by "
                                           "item. "
                                           if _verificacion_independiente() is not None else
                                           "Two results are still marked in Chapter 5: the verification of the base "
                                           "case and the intermediate optimal points of the margin–GWP front (H3), "
                                           "which with the corrected baseline are only bounded. ")
                                          + "The plant layout of Figure 5.2.0c is conceptual: footprints, "
                                          "separations and site data are assumptions until the detailed "
                                          "engineering (WP8)."),
    ):
        if lim_tpl is not None:
            new_el = copy.deepcopy(lim_tpl._p)
            anchor66._p.addprevious(new_el)
            newp = next(x for x in doc.paragraphs if x._p is new_el)
            newp.runs[0].text = bold.strip()
            newp.runs[1].text = " " + txt
            for r in newp.runs[2:]:
                r.text = ""
        else:
            ins.insert_p(anchor66, txt, bold_prefix=bold)

    # 6.7 Trabajo futuro: primer punto nuevo con el mismo formato de lista
    h67 = _find(doc, "6.7 ")
    fw = [pmap.get(el) or next((x for x in doc.paragraphs if x._p is el), None) for el in _body_after_heading(doc, h67)]
    fw = [q for q in fw if q is not None and q.text.strip()]
    if fw:
        new_el = copy.deepcopy(fw[0]._p)
        fw[0]._p.addprevious(new_el)
        newp = next(x for x in doc.paragraphs if x._p is new_el)
        runs = newp.runs
        if runs:
            runs[0].text = "Base-case evidence. "
            runs[0].bold = True
            for r in runs[1:]:
                r.text = ""
            r2 = newp.add_run(
                "A peel bromelain trial with Chocó cultivars and a price for crude bromelain; freight quotes and "
                "off-take terms for bulk vinegar; a fruit-purchase agreement for most of the harvest; and the "
                "base-case analyses still marked as pending in Sections 5.1–5.11.")
            r2.bold = False

    return pending
