"""
hipotesis_textos.py — Verdicts and prose for H1-H4 and the two-stage stochastic program on the primary base case.

Reads results/v15/cifras_v15.json["U_hipotesis_caso_base"] (run_hipotesis_caso_base.py) and returns numbers, verdicts
and English sentences that evolucionar_tesis_v3_completa.py and reescribir_cap5_cap6.py insert in Chapters 1, 5 and 6.
Rule applied throughout (jury observation M6): a difference is interpreted only when it exceeds the optimality gap of
the solves being compared; otherwise the text says the comparison is not resolved.
"""
PVF = (1 - 1.10 ** -10) / 0.10          # r = 10 %, N = 10 (TEA basis)
CO2_THRESHOLD = 250_000.0               # COP/t CO2e; criterion stated in Chapter 1, source not found [S]


def lc(t):
    """Lower-case the first letter only (keeps COP, EV, GWP)."""
    return t[:1].lower() + t[1:]


def _f(v, nd=1):
    return f"{v:,.{nd}f}"


def _s(v, nd=1):
    return f"{v:+,.{nd}f}".replace("+-", "−").replace("-", "−")


def npv_upper(rec):
    if not rec.get("feasible"):
        return None
    dm = max((rec.get("dual_MM") or rec["margin_MM"]) - rec["margin_MM"], 0.0)
    return rec["NPV_MM"] + dm * PVF


def build(db):
    U = db.get("U_hipotesis_caso_base")
    if not U:
        return None
    base = db["A_core"]["central_no_spec"]
    tea = base["tea"]
    out = {"U": U}

    # ---------------- H1
    h1 = U["H1"]
    pf = sorted(h1["pulp_first_NPV_MM"])
    npvs = [o["NPV_MM"] for o in h1["orders"]]
    out["h1"] = dict(
        n_within=h1["n_within_gap"], gap=h1["sim_gap_pct"], best=h1["best_order"], best_diff=h1["best_diff_pct"],
        pf=pf, expert=h1["expert_NPV_MM"], npv_min=min(npvs), npv_max=max(npvs),
        statement=("The result of a sequential, fraction-by-fraction design depends on the order in which the fractions "
                   "are sized, and the good order cannot be known before the whole plant is solved simultaneously; "
                   "an expert-heuristic design does not recover the simultaneous plant either"),
        verdict_orig="Not supported as first stated",
        verdict_new="Supported",
        evidence=(f"{h1['n_within_gap']} of six orders {'reaches' if h1['n_within_gap'] == 1 else 'reach'} the simultaneous margin within its {h1['sim_gap_pct']:.2f} % "
                  f"gap (best order {h1['best_order'].replace(' -> ', ', ')}, {h1['best_diff_pct']:.3f} % below); "
                  f"sequential NPV ranges from {_s(min(npvs), 0)} to {_s(max(npvs), 0)} MM COP; pulp-first orders "
                  f"{' and '.join(_s(v, 0) for v in pf)}; expert heuristic {_s(h1['expert_NPV_MM'], 0)} MM COP"),
    )

    # ---------------- H2
    H2 = U.get("H2")
    if H2:
        sw = {r["fossil_cut_pct"]: r for r in H2["sweep"]}
        a = sw.get(100, {})
        flex = U.get("H2_flex", {})
        Fd = flex.get("diesel_backup", {}).get("F")
        Fa = flex.get("autonomy_100", {}).get("F")
        if a.get("feasible"):
            pen_npv = tea["NPV_MM"] - a["NPV_MM"]
            pen_lb = base["obj"] - a["dual_MM"]          # certified lower bound on the margin penalty
            resolved = pen_lb > 0
        else:
            pen_npv = pen_lb = None
            resolved = False
        if Fd is not None and Fa is not None:
            f_txt = (f"Swaney–Grossmann index F = {Fd:.2f} with diesel backup and F = {Fa:.2f} under full autonomy "
                     f"(largest supply loss the fixed design absorbs while still delivering 99 % of its nominal "
                     f"products: {Fd*20:.0f} % and {Fa*20:.0f} %)")
            f_lower = Fa < Fd - 1e-3
        else:
            f_txt, f_lower = "flexibility index not computed", None
        if a.get("feasible") and resolved and f_lower:
            v = "Supported"
        elif a.get("feasible") and resolved:
            v = "Partly supported (autonomy has a resolved price; flexibility is not reduced)"
        elif a.get("feasible"):
            v = "Not resolved (the price of autonomy is smaller than the optimality gap)"
        else:
            v = "Not supported (full autonomy infeasible with the catalogue)"
        why_f = ""
        if f_lower is False:
            fd = flex.get("diesel_backup", {}).get("nominal_slate", {})
            fa = flex.get("autonomy_100", {}).get("nominal_slate", {})
            why_f = ("F does not fall with autonomy: the base design processes all the fruit residue it receives, so "
                     "any loss of supply cuts its flour and bromelain at once, whereas the autonomy design "
                     f"(bromelain {fa.get('bromelain', 0):,.0f} kg/yr against {fd.get('bromelain', 0):,.0f}) leaves "
                     "part of the residue unused and absorbs the loss with that spare feedstock; the index therefore "
                     "measures feedstock slack, not energy flexibility")
        out["h2"] = dict(why_f=why_f, sweep=H2["sweep"], base_GJ=H2["baseline_fossil_GJ"], auto=a, pen_npv=pen_npv, pen_lb=pen_lb,
                         resolved=resolved, Fd=Fd, Fa=Fa, f_txt=f_txt, f_lower=f_lower, verdict=v,
                         definition=flex.get("definition", ""))

    # ---------------- H3
    H3 = U.get("H3")
    if H3:
        def _eval(front, segs):
            fr = sorted([r for r in front if r.get("feasible")], key=lambda r: r["frac"])
            g_hi = fr[0]["gwp_net_t"]

            def _cap(r):
                return r.get("gwp_cap_t", r["gwp_net_t"])

            def _m_hi(f):        # upper bound on the best margin at cap fraction f: duals of every looser margin solve
                return min(r.get("dual_MM", r["margin_MM"]) for r in fr if r["frac"] <= f and r["frac"] < 1.0)

            def _m_lo(f):        # lower bound: any incumbent that meets this cap or a tighter one
                return max(r["ledger_margin_MM"] for r in fr if r["frac"] >= f)

            res_segs = []
            for sg in segs:
                a_ = next(r for r in fr if r["frac"] == sg["frm"])
                b_ = next(r for r in fr if r["frac"] == sg["to"])
                ab = (_cap(a_) if sg["frm"] > 0 else g_hi) - _cap(b_)          # abatement the cap guarantees
                d_lo = max(0.0, _m_lo(sg["frm"]) - _m_hi(sg["to"]))
                d_hi = max(0.0, _m_hi(sg["frm"]) - _m_lo(sg["to"]))
                lo = d_lo * 1e6 / ab if ab > 0 else None
                hi = d_hi * 1e6 / ab if ab > 0 else None
                res_segs.append(dict(sg, abated_cap_t=round(ab, 1), mac_lo_COP_t=lo, mac_hi_COP_t=hi,
                                     d_margin_MM=round(a_["ledger_margin_MM"] - b_["ledger_margin_MM"], 1),
                                     resolved=(hi is not None and (hi < CO2_THRESHOLD or lo > CO2_THRESHOLD))))
            # abatement whose marginal cost is certified below the threshold, from the economic optimum onwards
            run_t = 0.0
            for sg in res_segs:
                if sg["mac_hi_COP_t"] is not None and sg["mac_hi_COP_t"] < CO2_THRESHOLD:
                    run_t += sg["abated_cap_t"]
                else:
                    break
            return fr, res_segs, run_t

        fr, res_segs, run_t = _eval(H3["front"], H3["segments"])
        g0 = fr[0]["gwp_net_t"]; gmin = fr[-1]["gwp_net_t"]
        def _verdict(res_segs):
            f1 = res_segs[0] if res_segs else None
            if f1 and f1["mac_hi_COP_t"] < CO2_THRESHOLD:
                return "Supported"
            if f1 and f1["mac_lo_COP_t"] > CO2_THRESHOLD:
                return "Not supported"
            return (f"Not resolved (the bounds place the first segment between {f1['mac_lo_COP_t']:,.0f} and "
                    f"{f1['mac_hi_COP_t']:,.0f} COP/t)" if f1 else "Not resolved")
        v = _verdict(res_segs)
        # Frente re-optimizado con la línea base corregida (marcas pendientes, bloque W.h3c): manda sobre el anterior
        WH = (db.get("W_marcas_pendientes") or {}).get("h3c")
        h3c = None
        if WH:
            fr_c, segs_c, run_c = _eval(WH["front"], WH["segments"])
            if segs_c:
                h3c = dict(front=fr_c, segs=segs_c, run_t=run_c, verdict=_verdict(segs_c), first=segs_c[0],
                           g0=fr_c[0]["gwp_net_t"], gmin=fr_c[-1]["gwp_net_t"], cap_t=WH["credit_fruit_cap_t"],
                           eps_gaps=[r["gap_pct"] for r in fr_c if 0 < r["frac"] < 1],
                           dropped=WH.get("dropped_eps", []), loose=WH.get("loose_eps", []),
                           max_gap=WH.get("max_gap_kept_pct"), method=WH.get("method", "epsilon"),
                           prices=WH.get("prices_COP_t", []),
                           eps_old_gaps=[r["gap_pct"] for r in WH.get("eps_superseded", []) if r.get("feasible")],
                           npv_first=segs_c[0].get("mac_npv_COP_t"), nise_first=WH.get("nise_first_COP_t"))
                # La NPV de cada punto se calcula después con la TEA (Sección 3.12.3). H3 se juzga sobre la NPV
                # (decisión de Juan, 17 dic 2026): el costo de cada diseño del frente se mide contra el óptimo
                # económico, con la NPV anualizada por el factor de recuperación de capital.
                f1c = segs_c[0]
                crf = WH.get("crf")
                p0 = fr_c[0]
                npv_pts = [(r["gwp_net_t"], (p0["NPV_MM"] - r["NPV_MM"]) * crf * 1e6 / (p0["gwp_net_t"] - r["gwp_net_t"]))
                           for r in fr_c[1:] if crf and p0["gwp_net_t"] - r["gwp_net_t"] > 0]
                if npv_pts:
                    g_min, c_min = min(npv_pts, key=lambda t: t[1])
                    h3c.update(npv_min_COP_t=c_min, npv_min_gwp_t=g_min)
                    marg = (f"on the margin the first segment would cost {f1c['mac_lo_COP_t']:,.0f}–"
                            f"{f1c['mac_hi_COP_t']:,.0f} COP/t")
                    if c_min > CO2_THRESHOLD:
                        h3c["verdict"] = (f"Not supported on the NPV of the TEA, the basis adopted for H3 (the cheapest "
                                          f"design of the front costs {c_min:,.0f} COP/t; {marg})")
                    else:
                        h3c["verdict"] = (f"Supported on the NPV of the TEA, the basis adopted for H3 (the cheapest "
                                          f"design of the front costs {c_min:,.0f} COP/t; {marg})")
                v = h3c["verdict"]
        decomp = H3["decomp_sensitivity"]
        g0_corr = gmin_corr = None
        VA = db.get("V_alcance_acv_social")
        if VA:      # observación M9 del jurado: línea base con solo fruta de rechazo y hojas, mismos diseños
            m9 = VA["M9_acv"]
            byf = {round(r["frac"], 3): r for r in m9["h3_front_repuntuado"]}
            fr = [dict(r, gwp_base_corr_t=byf[round(r["frac"], 3)]["gwp_base_corr_t"],
                       gwp_net_corr_t=byf[round(r["frac"], 3)]["gwp_net_corr_t"]) for r in fr]
            byl = {r["label"]: r for r in m9["decomp_sensibilidad"]}
            decomp = [dict(r, gwp_base_corr_t=byl[r["label"]]["gwp_base_corr_t"],
                           gwp_net_corr_t=byl[r["label"]]["gwp_net_corr_t"]) for r in decomp]
            g0_corr, gmin_corr = fr[0]["gwp_net_corr_t"], fr[-1]["gwp_net_corr_t"]
        out["h3"] = dict(front=fr, segs=res_segs, run_t=run_t, g0=g0, gmin=gmin, verdict=v,
                         decomp=decomp, first=res_segs[0] if res_segs else None,
                         g0_corr=g0_corr, gmin_corr=gmin_corr, corr=h3c)

    # ---------------- H4
    H4 = U.get("H4")
    if H4:
        grid = H4["grid"]
        feas = [g for g in grid if g.get("feasible")]
        pos = [g for g in feas if g["NPV_MM"] > 0]
        unres = [g for g in feas if g["NPV_MM"] < 0 < (npv_upper(g) or 0)]
        big_gap = [g for g in feas if g["gap_pct"] > 1.0]
        fis = [r["no_spec_opt"]["NPV_MM"] for r in db["C_fiscal"]]
        span_dem = max(g["NPV_MM"] for g in feas) - min(g["NPV_MM"] for g in feas)
        span_fis = max(fis) - min(fis)
        min_viable = sorted(pos, key=lambda g: (g["wine_bottles"], g["vin_m3"]))
        # technology at central prices: the base solve includes every catalogue option, so its dual bound caps
        # what any unselected technology could add (jury M6: report the bound beside each "not selected")
        tech_bound = max(base.get("dual_bound", base["obj"]) - base["obj"], 0.0) * PVF
        tech_var = [v for v in db.get("R_reformulation", {}).get("variants", [])
                    if v["key"].startswith(("R3_", "R4_hub", "R4_core"))]
        tech_unres = [v for v in tech_var if v.get("gap_pct", 0) > 1.0]
        if span_dem > tech_bound and span_fis > tech_bound and 0 < len(pos) < len(feas):
            v = ("Supported at central prices; under favourable technology assumptions the comparison is not "
                 "resolved" if tech_unres else "Supported")
        else:
            v = "Not supported"
        out["h4"] = dict(grid=grid, n_pos=len(pos), n=len(feas), unres=unres, big_gap=big_gap, span_dem=span_dem,
                         span_fis=span_fis, fis_min=min(fis), fis_max=max(fis),
                         max_gap=max(g["gap_pct"] for g in feas), tech_bound=tech_bound,
                         tech_unres=tech_unres, verdict=v)

    # ---------------- Two-stage stochastic
    ST = U.get("ST")
    if ST:
        moved = [w for w in ST["ws_by_scenario"] if w.get("design_changes")]
        cand = ST["candidate_designs"]
        best_npv = max(cand, key=lambda k: cand[k]["exp_NPV_MM"])
        out["st"] = dict(ST, moved=moved, n_moved=len(moved), best_npv_lab=best_npv,
                         best_npv=cand[best_npv]["exp_NPV_MM"],
                         npv_gain=cand[best_npv]["exp_NPV_MM"] - ST["RP_NPV_MM"],
                         all_neg=all(v["exp_NPV_MM"] < 0 for v in cand.values()))
    return out
