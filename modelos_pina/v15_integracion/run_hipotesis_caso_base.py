"""
run_hipotesis_caso_base.py — H1 to H4 and the two-stage stochastic program on the primary base case (v15)
========================================================================================================
Answers jury observations M5 and M6: until now H2, H3, H4 and the stochastic program were evaluated on the
exploratory-specialties portfolio. This runner re-evaluates them on the primary base case (A_core.central_no_spec:
bottled wine, no Bag-in-Box, no specialties, Law 1816 excise with Eq. 3.34 corrected) and stores the dual bound
and the optimality gap of every solve, so that no conclusion is drawn where the gap exceeds the difference read.

  H1  Already re-run on this base case by run_revisor2_v4_campaign (N1); this runner adds the bound comparison.
  H2  Fossil-energy cut sweep 0-100 % (design free, heat pump and pinch network allowed) and a Swaney-Grossmann
      flexibility index that is not truncated: the search runs to a full loss of supply, and feasibility means the
      fixed design still delivers the nominal product slate (>= 99 % of wine, vinegar, flour and bromelain).
  H3  Epsilon-constraint front margin vs net GWP (5 points), marginal abatement cost per segment, and the field
      decomposition / open-burning counterfactuals with the base design fixed.
  H4  Market demand map: wine cap x bulk-vinegar cap (4 x 4), no specialties.
  ST  Two-stage stochastic program: five scenarios that move the design (fruit price, vinegar freight, bromelain
      price; ranges from T_tornado_caso_base). First stage = equipment sizes, second stage = operation. Reports WS,
      EEV and RP over a candidate set of first-stage designs (all scenario optima, the mean-value design and the base
      design). RP over a candidate set is a lower bound on the true RP, so VSS is a lower bound and EVPI an upper bound.

Results go to results/v15/cifras_v15.json under "U_hipotesis_caso_base".
Usage:  python run_hipotesis_caso_base.py [h2|h3|h4|st|flex|merge|all]   (V15_HYP_S sets the free-solve time limit)
"""
import os
import sys
import json
import math
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
for p in (HERE, PARENT):
    if p not in sys.path:
        sys.path.insert(0, p)

import datos as DT
import milp_v15 as mv

OUT_JSON = os.path.join(PARENT, "results", "v15", "cifras_v15.json")
PIECES = os.environ.get("V15_HYP_PIECES", os.path.join(PARENT, "results", "v15", "_hyp_pieces"))
KEY = "U_hipotesis_caso_base"
FREE_S = float(os.environ.get("V15_HYP_S", "300"))
NPROC = int(os.environ.get("V15_HYP_PROCS", "2"))
VIN_PRICE = 2200.0

# Stochastic scenarios. Parameter values are the tornado ranges (T_tornado_caso_base.ranges); the probabilities are
# an assumption of this thesis [S] and are reported as such.
SCENARIOS = [
    ("S1 Central", 0.40, dict()),
    ("S2 High fruit price (1,100 COP/kg)", 0.15, dict(fruit=1100.0)),
    ("S3 Bulk vinegar freight 450 COP/L", 0.20, dict(freight=450.0)),
    ("S4 Low bromelain price (70,000 COP/kg)", 0.15, dict(bprice=70_000.0)),
    ("S5 Adverse (fruit 1,100; freight 450; bromelain 70,000)", 0.10, dict(fruit=1100.0, freight=450.0, bprice=70_000.0)),
]


# ----------------------------------------------------------------------------------------------------------------
def _db():
    return json.load(open(OUT_JSON, encoding="utf-8"))


def _base():
    return _db()["A_core"]["central_no_spec"]


def _design(s):
    return dict(s["sizes"], turno3=s["turno3"])


def _set_fruit(price):
    DT.registro()["precio_fruta_kg"]["valor"] = repr(float(price))


def _cfg(over=None, fix=None, free_s=None, **extra):
    over = over or {}
    c = dict(_base()["cfg"])
    c["vin_price_L"] = VIN_PRICE - over.get("freight", 0.0)
    c["carr_yield_kg_tcc"] = over.get("byield", 3.0)
    c["carr_price_kg"] = over.get("bprice", 300_000.0)
    if fix is not None:
        c.update(fix=fix, time_limit=90, gap=0.001, solver="highs")
    else:
        c.update(fix=None, time_limit=free_s or FREE_S, gap=0.005, solver="highs")
    c.update(extra)
    return mv.V15Config(**c)


def _solve(over=None, fix=None, hint=None, **extra):
    _set_fruit((over or {}).get("fruit", 400.0))
    try:
        return mv.build_and_solve_v15(_cfg(over, fix, **extra), hint=hint)
    finally:
        _set_fruit(400.0)


def _row(r, base=None):
    """Compact record of a solve, with the dual bound and the gap."""
    ok = "tea" in r and r.get("status") in ("optimal", "timelimit")
    out = dict(status=r.get("status"), feasible=ok)
    if not ok:
        return out
    pr, led, tea = r["products"], r["ledger"], r["tea"]
    out.update(
        margin_MM=round(r["obj"], 2) if r.get("obj") is not None else None,
        ledger_margin_MM=round(led["margin_MM"], 2),
        dual_MM=round(r.get("dual_bound", float("nan")), 2),
        gap_pct=round(100.0 * r.get("gap", 0.0), 3),
        FCI_MM=round(tea["FCI_MM"], 1), NPV_MM=round(tea["NPV_MM"], 1),
        MIRR_pct=round(tea["MIRR_pct"], 2) if tea["MIRR_pct"] == tea["MIRR_pct"] else None,
        fruit_t=round(pr["fruta_t"], 1), leaves_t=round(pr["hojas_t"], 1),
        wine_m3=round(pr["vino_bot_m3"], 1), vinegar_m3=round(pr["vinagre_granel_m3"], 1),
        flour_t=round(pr["harina_vendida_t"], 1), bromelain_kg=round(pr["enzima_kg"], 1),
        fossil_GJ=round(pr["fossil_GJ"], 1),
        gwp_proc_t=round(pr["gwp_proc_t"], 1), gwp_base_t=round(pr["gwp_base_t"], 1),
        gwp_net_t=round(pr["gwp_net_t"], 1),
        sizes={k: v for k, v in r["sizes"].items() if v != "no"}, turno3=r["turno3"],
    )
    if base is not None:
        out["design_changes"] = {u: [base["sizes"].get(u), lab] for u, lab in r["sizes"].items()
                                 if base["sizes"].get(u) != lab}
    return out


def _save_piece(name, obj):
    os.makedirs(PIECES, exist_ok=True)
    with open(os.path.join(PIECES, name + ".json"), "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, default=float, ensure_ascii=False)


def _load_piece(name):
    p = os.path.join(PIECES, name + ".json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


# ---- generic job runner (one process per job; HiGHS uses 2 threads) ---------------------------------------------
def _job(job):
    name, kind, kw = job
    cache = None
    if kw.get("fix") is None:                      # free solves are cached so that a stopped campaign can resume
        cache = os.path.join(PIECES, "jobs", f"{kind}_{name}.json")
        if os.path.exists(cache):
            rec = json.load(open(cache, encoding="utf-8"))
            if rec.get("time_limit_s", 0) >= FREE_S or rec.get("status") == "optimal":
                print(f"  [{kind}] {name}: cached ({rec.get('status')}, gap {rec.get('gap_pct')}%)", flush=True)
                return name, rec
    t0 = time.time()
    base = _base()
    hint = _design(base) if kw.pop("hint_base", True) and kw.get("fix") is None else None
    if kw.get("hint") is not None:
        hint = kw.pop("hint")
    keep_design = kw.pop("keep_design", False)
    r = _solve(hint=hint, **kw)
    rec = _row(r, base)
    rec["elapsed_s"] = round(time.time() - t0, 1)
    if (keep_design or cache) and rec["feasible"]:
        rec["design"] = _design(r)
    if cache:
        rec["time_limit_s"] = FREE_S
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        with open(cache, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=1, default=float, ensure_ascii=False)
    print(f"  [{kind}] {name}: {rec.get('status')} margin={rec.get('margin_MM')} dual={rec.get('dual_MM')} "
          f"gap={rec.get('gap_pct')}% NPV={rec.get('NPV_MM')} ({rec['elapsed_s']} s)", flush=True)
    return name, rec


def _run(jobs):
    if NPROC <= 1:
        return dict(_job(j) for j in jobs)
    with Pool(NPROC) as pool:
        return dict(pool.map(_job, jobs, chunksize=1))


# ---- H2: fossil cut sweep ---------------------------------------------------------------------------------------
def phase_h2():
    print("\n=== H2 fossil-energy cut sweep on the base case ===", flush=True)
    base = _base()
    f0 = base["products"]["fossil_GJ"]
    jobs = [("cut_0", "H2", dict(allow_hp=True, allow_pinch=True))]
    for cut in (25, 50, 75, 90, 100):
        jobs.append((f"cut_{cut}", "H2", dict(allow_hp=True, allow_pinch=True,
                                             fossil_max_gj=max(f0 * (1 - cut / 100.0), 0.0),
                                             keep_design=(cut == 100))))
    res = _run(jobs)
    sweep = []
    for cut in (0, 25, 50, 75, 90, 100):
        rec = res[f"cut_{cut}"]
        rec.update(fossil_cut_pct=cut, cap_GJ=round(f0 * (1 - cut / 100.0), 1))
        sweep.append(rec)
    _save_piece("h2", dict(baseline_fossil_GJ=round(f0, 1), sweep=sweep))


# ---- H2: Swaney-Grossmann flexibility index without truncation ---------------------------------------------------
def _slate(r):
    pr = r["products"]
    return dict(wine=pr["vino_bot_m3"], vinegar=pr["vinagre_granel_m3"], flour=pr["harina_vendida_t"],
                bromelain=pr["enzima_kg"])


def _flex(design, nominal, fossil_cap, d_nom=0.20, d_max=5.0, tol=0.99, iters=7):
    """Largest delta (in units of the nominal +/-20 % supply deviation) for which the fixed design still delivers
    tol x the nominal product slate at both vertices. d_max = 5 means a 100 % loss of supply: no truncation at 1."""
    log = []

    def feas(d):
        for sm in (max(1.0 - d_nom * d, 0.0), 1.0 + d_nom * d):
            r = _solve(fix=design, supply_mult=sm, fossil_max_gj=fossil_cap,
                       allow_hp=(fossil_cap is not None), allow_pinch=True)
            ok = "tea" in r and r["status"] in ("optimal", "timelimit")
            short = None
            if ok:
                sl = _slate(r)
                short = {k: (sl[k] / v if v > 1e-6 else 1.0) for k, v in nominal.items()}
                ok = min(short.values()) >= tol
                if fossil_cap is not None and r["products"]["fossil_GJ"] > fossil_cap + 1.0:
                    ok = False
            log.append(dict(delta=round(d, 4), supply_mult=round(sm, 4), ok=ok,
                            slate_ratio={k: round(v, 4) for k, v in (short or {}).items()}))
            if not ok:
                return False
        return True

    if not feas(0.0):
        return 0.0, log
    lo, hi = 0.0, d_max
    if feas(d_max):
        return d_max, log
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if feas(mid):
            lo = mid
        else:
            hi = mid
    return round(lo, 3), log


def _flex_job(arg):
    label, design, fossil_cap = arg
    nom = _solve(fix=design, fossil_max_gj=fossil_cap, allow_hp=(fossil_cap is not None), allow_pinch=True)
    nominal = _slate(nom)
    F, log = _flex(design, nominal, fossil_cap)
    print(f"  [FLEX] {label}: F = {F} (max supply loss {F*20:.1f} %)", flush=True)
    return label, dict(F=F, max_supply_loss_pct=round(F * 20.0, 1), nominal_slate={k: round(v, 1) for k, v in nominal.items()},
                       nominal_NPV_MM=round(nom["tea"]["NPV_MM"], 1), log=log)


def phase_flex():
    print("\n=== H2 Swaney-Grossmann flexibility (untruncated) ===", flush=True)
    h2 = _load_piece("h2")
    base = _base()
    jobs = [("diesel_backup", _design(base), None)]
    auto = next((r for r in (h2 or {}).get("sweep", []) if r["fossil_cut_pct"] == 100 and r.get("feasible")), None)
    if auto and auto.get("design"):
        jobs.append(("autonomy_100", auto["design"], 0.0))
    if NPROC <= 1:
        res = dict(_flex_job(j) for j in jobs)
    else:
        with Pool(min(NPROC, len(jobs))) as pool:
            res = dict(pool.map(_flex_job, jobs, chunksize=1))
    _save_piece("flex", dict(definition=(
        "F = largest delta such that, for supply multipliers 1 -/+ 0.20 delta, the fixed design delivers at least "
        "99 % of its nominal wine, bulk vinegar, flour and bromelain; delta searched in [0, 5] (5 = total supply loss)."),
        **res))


# ---- H3: margin vs net GWP front ---------------------------------------------------------------------------------
def phase_h3():
    print("\n=== H3 margin vs net GWP front on the base case ===", flush=True)
    base = _base()
    ext = _run([("max_margin", "H3", dict(allow_hp=True, allow_pinch=True)),
                ("min_gwp", "H3", dict(allow_hp=True, allow_pinch=True, objective="gwp"))])
    g_hi, g_lo = ext["max_margin"]["gwp_net_t"], ext["min_gwp"]["gwp_net_t"]
    jobs = [(f"eps_{int(f*100)}", "H3", dict(allow_hp=True, allow_pinch=True, gwp_max_t=g_hi - f * (g_hi - g_lo),
                                             gwp_net_mode=True)) for f in (0.25, 0.50, 0.75)]
    jobs += [(f"decomp_{int(ef)}", "H3d", dict(fix=_design(base), decomp_factor=ef)) for ef in (90.0, 189.9, 290.0, 115.0)]
    res = _run(jobs)
    front = [dict(frac=0.0, **ext["max_margin"])]
    front += [dict(frac=f, gwp_cap_t=round(g_hi - f * (g_hi - g_lo), 1), **res[f"eps_{int(f*100)}"]) for f in (0.25, 0.50, 0.75)]
    front.append(dict(frac=1.0, **ext["min_gwp"]))
    # Marginal abatement cost per segment, from the MILP margin (annual) and from the TEA NPV (annualized at r = 10 %, N = 10)
    crf = 0.10 / (1 - 1.10 ** -10)
    seg = []
    for a, b in zip(front[:-1], front[1:]):
        if not (a.get("feasible") and b.get("feasible")):
            continue
        dg = a["gwp_net_t"] - b["gwp_net_t"]
        if dg <= 1e-6:
            continue
        seg.append(dict(frm=a["frac"], to=b["frac"], abated_t=round(dg, 1),
                        mac_margin_COP_t=round((a["ledger_margin_MM"] - b["ledger_margin_MM"]) * 1e6 / dg, 0),
                        mac_npv_COP_t=round((a["NPV_MM"] - b["NPV_MM"]) * crf * 1e6 / dg, 0),
                        gap_pct_max=max(a["gap_pct"], b["gap_pct"])))
    labels = {90: "Low anaerobic fraction (90 kg/t)", 189: "Central field decomposition (190 kg/t)",
              290: "High wet-tropical anaerobic (290 kg/t)", 115: "Open-burning counterfactual (115 kg/t non-CO2)"}
    decomp = [dict(label=labels[int(ef)], ef_kg_t=ef, **{k: res[f"decomp_{int(ef)}"][k] for k in
                                                       ("gwp_proc_t", "gwp_base_t", "gwp_net_t")})
              for ef in (90.0, 189.9, 290.0, 115.0)]
    _save_piece("h3", dict(front=front, segments=seg, crf=round(crf, 5), decomp_sensitivity=decomp))


# ---- H4: market demand map ---------------------------------------------------------------------------------------
def phase_h4():
    print("\n=== H4 market demand map on the base case (no specialties) ===", flush=True)
    jobs = []
    for wb in (250_000, 500_000, 1_000_000, 2_000_000):
        for vm in (0, 1500, 3000, 6000):
            if wb == 500_000 and vm == 3000:
                continue
            jobs.append((f"w{wb}_v{vm}", "H4", dict(wine_demand_bottles=float(wb), vin_demand_m3=float(vm))))
    res = _run(jobs)
    base = _base()
    grid = []
    for wb in (250_000, 500_000, 1_000_000, 2_000_000):
        for vm in (0, 1500, 3000, 6000):
            if wb == 500_000 and vm == 3000:
                rec = dict(_row(base), status=base["status"], elapsed_s=None, base_case=True)
            else:
                rec = res[f"w{wb}_v{vm}"]
            grid.append(dict(wine_bottles=wb, vin_m3=vm, **rec))
    _save_piece("h4", dict(grid=grid))


# ---- Two-stage stochastic program -------------------------------------------------------------------------------
def phase_st():
    print("\n=== Two-stage stochastic program on the base case ===", flush=True)
    base = _base()
    ev_over = {}
    for k in ("fruit", "freight", "bprice"):
        dflt = dict(fruit=400.0, freight=0.0, bprice=300_000.0)[k]
        ev_over[k] = sum(p * o.get(k, dflt) for _, p, o in SCENARIOS)
    jobs = [(f"ws_{i}", "ST-WS", dict(over=o, keep_design=True)) for i, (_, _, o) in enumerate(SCENARIOS)]
    jobs.append(("ev", "ST-EV", dict(over=ev_over, keep_design=True)))
    first = _run(jobs)
    designs = {"Base case design": _design(base), "Mean-value (EV) design": first["ev"]["design"]}
    for i, (nm, _, _) in enumerate(SCENARIOS):
        if first[f"ws_{i}"].get("feasible"):
            designs[f"Optimum of {nm.split(' ', 1)[0]}"] = first[f"ws_{i}"]["design"]
    # de-duplicate identical designs
    uniq = {}
    for lab, d in designs.items():
        key = json.dumps(d, sort_keys=True)
        uniq.setdefault(key, []).append(lab)
    cand = {" = ".join(labs): json.loads(k) for k, labs in uniq.items()}
    jobs = []
    for ci, (lab, d) in enumerate(cand.items()):
        for si, (_, _, o) in enumerate(SCENARIOS):
            jobs.append((f"c{ci}_s{si}", "ST-eval", dict(over=o, fix=d)))
    ev = _run(jobs)
    evals = {}
    for ci, (lab, d) in enumerate(cand.items()):
        rows = []
        for si, (nm, p, _) in enumerate(SCENARIOS):
            r = ev[f"c{ci}_s{si}"]
            rows.append(dict(scenario=nm, p=p, margin_MM=r.get("ledger_margin_MM"), NPV_MM=r.get("NPV_MM")))
        evals[lab] = dict(
            exp_margin_MM=round(sum(x["p"] * x["margin_MM"] for x in rows), 2),
            exp_NPV_MM=round(sum(x["p"] * x["NPV_MM"] for x in rows), 1),
            worst_NPV_MM=min(x["NPV_MM"] for x in rows),
            design={k: v for k, v in d.items() if v != "no"},
            by_scen=rows)
    ws_rows = [dict(scenario=nm, p=p, margin_MM=first[f"ws_{i}"]["ledger_margin_MM"],
                    NPV_MM=first[f"ws_{i}"]["NPV_MM"], gap_pct=first[f"ws_{i}"]["gap_pct"],
                    dual_MM=first[f"ws_{i}"]["dual_MM"],
                    design_changes=first[f"ws_{i}"].get("design_changes"))
               for i, (nm, p, _) in enumerate(SCENARIOS)]
    WS = sum(x["p"] * x["margin_MM"] for x in ws_rows)
    WS_npv = sum(x["p"] * x["NPV_MM"] for x in ws_rows)
    WS_ub = sum(x["p"] * x["dual_MM"] for x in ws_rows)
    ev_lab = next(l for l in evals if "Mean-value" in l)
    EEV, EEV_npv = evals[ev_lab]["exp_margin_MM"], evals[ev_lab]["exp_NPV_MM"]
    rp_lab = max(evals, key=lambda l: evals[l]["exp_margin_MM"])
    RP, RP_npv = evals[rp_lab]["exp_margin_MM"], evals[rp_lab]["exp_NPV_MM"]
    _save_piece("st", dict(
        scenarios=[dict(name=nm, p=p, **o) for nm, p, o in SCENARIOS],
        ev_parameters={k: round(v, 1) for k, v in ev_over.items()},
        ev_design_solve={k: first["ev"][k] for k in ("margin_MM", "NPV_MM", "gap_pct", "design_changes")},
        ws_by_scenario=ws_rows, candidate_designs=evals,
        WS_margin_MM=round(WS, 2), WS_dual_margin_MM=round(WS_ub, 2), WS_NPV_MM=round(WS_npv, 1),
        EEV_margin_MM=EEV, EEV_NPV_MM=EEV_npv, EV_design=ev_lab,
        RP_margin_MM=RP, RP_NPV_MM=RP_npv, RP_design=rp_lab,
        VSS_lb_margin_MM=round(RP - EEV, 2), EVPI_ub_margin_MM=round(WS_ub - RP, 2),
        VSS_lb_NPV_MM=round(RP_npv - EEV_npv, 1), EVPI_NPV_MM=round(WS_npv - RP_npv, 1),
        note=("RP is taken over the candidate first-stage designs (scenario optima, mean-value design, base design); "
              "it is a lower bound on the true RP, so VSS is a lower bound and EVPI (with the WS dual bounds) an upper "
              "bound. Scenario probabilities are an assumption [S]."),
    ))


# ---- H1: bound comparison (data already in N1) -------------------------------------------------------------------
def h1_summary(db):
    n1 = db["N_revisor2_v4_campaign"]["N1_H1_non_strawman"]
    base = db["A_core"]["central_no_spec"]
    sim_lb, sim_ub = base["obj"], base["dual_bound"]
    rows = []
    for r in n1["six_sequential_orders"]:
        diff = sim_lb - r["margin_MM"]
        rows.append(dict(order=r["order"], margin_MM=r["margin_MM"], NPV_MM=r["NPV_MM"], gap_pct=r["gap_pct"],
                         diff_vs_sim_MM=round(diff, 2), diff_pct=round(100 * diff / sim_lb, 3),
                         within_sim_gap=bool(r["margin_MM"] >= sim_lb * (1 - base["gap"]))))
    best = max(rows, key=lambda x: x["margin_MM"])
    return dict(sim_margin_MM=round(sim_lb, 2), sim_dual_MM=round(sim_ub, 2), sim_gap_pct=round(100 * base["gap"], 3),
                orders=rows, n_within_gap=sum(r["within_sim_gap"] for r in rows), best_order=best["order"],
                best_diff_pct=best["diff_pct"],
                pulp_first_NPV_MM=[r["NPV_MM"] for r in rows if r["order"].startswith("pulp")],
                expert_NPV_MM=n1["expert_heuristic"]["NPV_MM"], iterative_NPV_MM=n1["iterative_2pass"]["NPV_MM"])


def phase_merge():
    db = _db()
    out = dict(meta=dict(base="A_core.central_no_spec", free_time_limit_s=FREE_S, gap_target=0.005, solver="HiGHS"),
               H1=h1_summary(db))
    for k in ("h2", "flex", "h3", "h4", "st"):
        pc = _load_piece(k)
        if pc is not None:
            out[k.upper() if k != "flex" else "H2_flex"] = pc
    db[KEY] = out
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(db, fh, indent=2, default=float, ensure_ascii=False)
    print(f"Merged {sorted(out)} into {KEY}", flush=True)


# ---- Figures (Pillow; matplotlib is not used in this campaign) ----------------------------------------------------
PVF = (1 - 1.10 ** -10) / 0.10      # present-value factor, r = 10 %, N = 10


def npv_upper(rec):
    """Conservative NPV upper bound of a cell: incumbent NPV plus the margin gap (dual - incumbent) valued over the
    project life without tax. Used only to decide whether the sign of the NPV is resolved."""
    if not rec.get("feasible"):
        return None
    dm = max((rec.get("dual_MM") or rec["margin_MM"]) - rec["margin_MM"], 0.0)
    return rec["NPV_MM"] + dm * PVF


def _fonts():
    from PIL import ImageFont
    fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return (ImageFont.truetype(fp.replace(".ttf", "-Bold.ttf"), 34), ImageFont.truetype(fp, 27),
            ImageFont.truetype(fp, 22))


def _fmt(v, nd=0):
    return f"{v:,.{nd}f}".replace(",", " ")


def _axes(d, box, xr, yr, xlab, ylab, fs, xticks, yticks):
    x0, y0, x1, y1 = box
    X = lambda v: x0 + (x1 - x0) * (v - xr[0]) / (xr[1] - xr[0])
    Y = lambda v: y1 - (y1 - y0) * (v - yr[0]) / (yr[1] - yr[0])
    for t in yticks:
        d.line([(x0, Y(t)), (x1, Y(t))], fill=(228, 228, 228), width=2)
        lab = _fmt(t)
        d.text((x0 - 12 - d.textlength(lab, font=fs), Y(t) - 12), lab, font=fs, fill=(80, 80, 80))
    for t in xticks:
        lab = _fmt(t)
        d.text((X(t) - d.textlength(lab, font=fs) / 2, y1 + 10), lab, font=fs, fill=(80, 80, 80))
    d.rectangle(box, outline=(120, 120, 120), width=2)
    d.text(((x0 + x1) / 2 - d.textlength(xlab, font=fs) / 2, y1 + 44), xlab, font=fs, fill="black")
    d.text((x0, y0 - 36), ylab, font=fs, fill="black")
    return X, Y


def _ticks(lo, hi, n=6):
    span = hi - lo
    step = next(s for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000, 20000)
                if span / s <= n)
    t = math.floor(lo / step) * step         # outer ticks enclose every point
    end = math.ceil(hi / step) * step
    out = []
    while t <= end + 1e-9:
        out.append(t)
        t += step
    return out


def draw_figures(U, fig_dir):
    from PIL import Image, ImageDraw
    fb, fn, fs = _fonts()
    os.makedirs(fig_dir, exist_ok=True)
    paths = {}
    # -- Figure 5.23: H4 demand map
    grid = U["H4"]["grid"]
    wbs = sorted({g["wine_bottles"] for g in grid}); vms = sorted({g["vin_m3"] for g in grid})
    W, H = 2000, 1250
    img = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(img)
    d.text((40, 30), "H4 on the primary base case: NPV (MM COP 2026) by wine and bulk-vinegar demand caps", font=fb, fill="black")
    x0, y0, cw, ch = 420, 190, 360, 210
    for j, vm in enumerate(vms):
        lab = f"{_fmt(vm)} m³/yr"
        d.text((x0 + j * cw + cw / 2 - d.textlength(lab, font=fn) / 2, y0 - 48), lab, font=fn, fill="black")
    d.text((x0, y0 - 100), "Bulk vinegar cap", font=fn, fill=(80, 80, 80))
    d.text((40, y0 - 100), "Wine cap (bottles/yr)", font=fn, fill=(80, 80, 80))
    for i, wb in enumerate(wbs):
        lab = _fmt(wb)
        d.text((40, y0 + i * ch + ch / 2 - 16), lab, font=fn, fill="black")
        for j, vm in enumerate(vms):
            g = next(x for x in grid if x["wine_bottles"] == wb and x["vin_m3"] == vm)
            box = [x0 + j * cw, y0 + i * ch, x0 + (j + 1) * cw - 6, y0 + (i + 1) * ch - 6]
            if not g.get("feasible"):
                d.rectangle(box, fill=(235, 235, 235)); d.text((box[0] + 20, box[1] + 20), "no solution", font=fs, fill="black")
                continue
            npv, ub = g["NPV_MM"], npv_upper(g)
            unresolved = npv < 0 < (ub or npv)
            col = (198, 228, 196) if npv > 0 else ((250, 236, 200) if unresolved else (244, 199, 195))
            d.rectangle(box, fill=col, outline=(0, 0, 0) if g.get("base_case") else None, width=5 if g.get("base_case") else 1)
            d.text((box[0] + 20, box[1] + 22), f"NPV {_fmt(npv)}", font=fn, fill="black")
            d.text((box[0] + 20, box[1] + 70), f"gap {g['gap_pct']:.1f} %", font=fs, fill=(70, 70, 70))
            if unresolved:
                d.text((box[0] + 20, box[1] + 110), "sign not resolved", font=fs, fill=(150, 90, 0))
            if g.get("base_case"):
                d.text((box[0] + 20, box[1] + 150), "base case", font=fs, fill="black")
    yl = y0 + len(wbs) * ch + 40
    for k, (col, lab) in enumerate([((198, 228, 196), "NPV > 0"), ((244, 199, 195), "NPV < 0 even at the dual bound"),
                                    ((250, 236, 200), "NPV < 0 at the incumbent, sign not resolved")]):
        d.rectangle([40 + k * 600, yl, 80 + k * 600, yl + 28], fill=col)
        d.text((92 + k * 600, yl), lab, font=fs, fill="black")
    d.text((40, yl + 50), "No specialties; design and operation re-optimized in each cell (HiGHS); gap = MILP optimality gap of the cell.", font=fs, fill=(90, 90, 90))
    p = os.path.join(fig_dir, "fig_v15_10_h4_demand_base_case.png"); img.save(p, dpi=(300, 300)); paths["h4"] = p
    # -- Figure 5.24: H2 sweep and H3 front
    W, H = 2200, 1050
    img = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(img)
    d.text((40, 30), "H2 and H3 on the primary base case", font=fb, fill="black")
    sw = [r for r in U["H2"]["sweep"] if r.get("feasible")]
    ys = [r["NPV_MM"] for r in sw] + [0.0]
    yt = _ticks(min(ys) * 1.1 if min(ys) < 0 else 0, max(ys) * 1.1)
    X, Y = _axes(d, (180, 190, 1020, 860), (0, 100), (yt[0], yt[-1]), "Fossil-energy cut (%)", "NPV (MM COP)", fs,
                 [0, 25, 50, 75, 90, 100], yt)
    d.text((180, 110), "(a) H2: NPV against the fossil-energy cut", font=fn, fill="black")
    d.line([(X(0), Y(0)), (X(100), Y(0))], fill=(200, 30, 30), width=2)
    pts = [(X(r["fossil_cut_pct"]), Y(r["NPV_MM"])) for r in sw]
    d.line(pts, fill=(66, 103, 172), width=4)
    for (px, py), r in zip(pts, sw):
        d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(66, 103, 172))
        d.text((px + 10, py - 34), f"{r['gap_pct']:.1f} %", font=fs, fill=(90, 90, 90))
    fr = [r for r in U["H3"]["front"] if r.get("feasible")]
    gx = [r["gwp_net_t"] for r in fr]; my = [r["ledger_margin_MM"] for r in fr]
    xt = _ticks(min(gx) - 0.05 * abs(min(gx) or 1), max(gx) + 0.05 * abs(max(gx) or 1), 5)
    yt2 = _ticks(min(my) - 0.05 * abs(min(my) or 1), max(my) + 0.05 * abs(max(my) or 1), 6)
    X2, Y2 = _axes(d, (1300, 190, 2140, 860), (xt[0], xt[-1]), (yt2[0], yt2[-1]), "Net GWP (t CO2e/yr)",
                   "Annual margin (MM COP/yr)", fs, xt, yt2)
    d.text((1300, 110), "(b) H3: margin against net GWP (epsilon constraint)", font=fn, fill="black")
    pts = [(X2(g), Y2(m)) for g, m in zip(gx, my)]
    d.line(pts, fill=(214, 120, 46), width=4)
    for (px, py), r in zip(pts, fr):
        d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(214, 120, 46))
        d.text((px + 10, py + 6), f"{int(r['frac']*100)} %", font=fs, fill=(90, 90, 90))
    d.text((40, 960), "Labels: (a) MILP optimality gap of each point; (b) share of the GWP range imposed by the epsilon constraint.", font=fs, fill=(90, 90, 90))
    p = os.path.join(fig_dir, "fig_v15_11_h2_h3_base_case.png"); img.save(p, dpi=(300, 300)); paths["h2h3"] = p
    return paths


def phase_fig():
    U = _db()[KEY]
    print(draw_figures(U, os.path.join(PARENT, "figs", "en")), flush=True)


def main(phase="all"):
    t0 = time.time()
    order = ["h2", "h3", "h4", "st", "flex", "merge", "fig"] if phase == "all" else [phase]
    for ph in order:
        globals()[f"phase_{ph}"]()
    print(f"done in {time.time()-t0:.0f} s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
