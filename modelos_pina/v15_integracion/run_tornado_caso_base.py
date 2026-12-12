"""
run_tornado_caso_base.py — Tornado, zero-NPV thresholds and Monte Carlo of the primary base case (v15)
=====================================================================================================
Answers jury observations M2 and M3 on the primary base case (bottled wine, no Bag-in-Box, Law 1816 excise
with Eq. 3.34 corrected; A_core.central_no_spec in cifras_v15.json).

1. Tornado on the four assumptions the base case rests on, each with a sourced range (see RANGES):
     fruit purchase price, bulk-vinegar outbound freight, carrageenan-bromelain yield and bromelain price.
   Each extreme is evaluated (a) with the design fixed and the operation re-optimized (MILP, fixed sizes) and
   (b) with the design re-optimized (free MILP, hint = base design).
   The eight aggregate parameters of the existing tornado (run_v15_campaign._tea_mc_prcc_tornado) are added at
   TEA level with the same ranges as that routine.
2. Zero-NPV threshold of every variable (design fixed), and a re-optimized check at each threshold.
3. Monte Carlo (LHS, N = 1,000, seed 2026): (i) the existing 8-parameter run, (ii) an extended 12-parameter run that
   adds the four assumptions above as PERT distributions. Reports mean, median, P(NPV > 0) (unconditional: all draws
   count) and CVaR5.

Results go to results/v15/cifras_v15.json under "T_tornado_caso_base"; the tornado figure is drawn with Pillow.
Usage:  python run_tornado_caso_base.py [fixed|reopt|fig|all]   (V15_REOPT_S sets the re-optimization time limit)
"""
import os
import sys
import json
import math
import time
from multiprocessing import Pool

import numpy as np
from scipy.optimize import brentq
from scipy.stats import qmc, beta as beta_dist

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
for p in (HERE, PARENT):
    if p not in sys.path:
        sys.path.insert(0, p)

import datos as DT
import tea_burk as tb
import milp_v15 as mv

OUT_JSON = os.path.join(PARENT, "results", "v15", "cifras_v15.json")
FIG_DIR = os.path.join(PARENT, "figs", "en")
FIG_PATH = os.path.join(FIG_DIR, "fig_v15_09_tornado_base_case.png")
KEY = "T_tornado_caso_base"
REOPT_S = float(os.environ.get("V15_REOPT_S", "400"))

VIN_PRICE = 2200.0
# (key, label, low, base, high, unit, source)
RANGES = [
    ("fruit", "Fruit purchase price", 200.0, 400.0, 1100.0, "COP/kg",
     "Low: registry minimum [S]. Base: reject-fruit price [S]. High: highest 2023 farm-gate production cost of "
     "four Colombian pineapple regions (UPRA 2023: 548-1,084 COP/kg); first-grade fruit is not sold below cost. "
     "Cross-check: SIPSA wholesale 1,722-3,933 COP/kg (DANE, 16 Sep 2025)."),
    ("freight", "Bulk vinegar freight", 0.0, 0.0, 900.0, "COP/L",
     "Base: no freight [S]. High: upper end of the registry range for river freight of packaged products from the "
     "Bajo Atrato (200-900 COP/L) [S]; no public tariff for Atrato river cargo was found."),
    ("byield", "Bromelain yield (carrageenan)", 1.0, 3.0, 3.0, "kg/t peel+core",
     "Low: ~1 kg/t of fresh pineapple processing waste (Banerjee et al., 2021, Waste Biomass Valor.). Base and "
     "high: 0.3 g/100 g by carrageenan precipitation (Campos et al., 2019, Food Hydrocoll.), the best value "
     "reported for this route."),
    ("bprice", "Bromelain price", 70_000.0, 300_000.0, 600_000.0, "COP/kg",
     "Low: median of public wholesale quotes for food-grade bromelain (1,200-2,400 GDU/g), 650-4,000 INR/kg "
     "on IndiaMart (Dec 2026), at ~47 COP/INR [S]. Base and high: registry [S] (tea_lineas.M)."),
]
AGG = [   # identical to run_v15_campaign._tea_mc_prcc_tornado
    ("Product prices (mult)", 0.80, 1.00, 1.20),
    ("Feedstock & inputs (mult)", 0.85, 1.00, 1.25),
    ("CAPEX / FCI (mult)", 0.80, 1.00, 1.30),
    ("ZNI electricity (COP/kWh)", 1100.0, 1400.0, 1800.0),
    ("LPG heat (COP/MJ)", 120.0, 159.0, 210.0),
    ("Production / demand (mult)", 0.75, 1.00, 1.10),
    ("Discount rate r (real)", 0.08, 0.10, 0.14),
    ("Tax / logistics cost (mult)", 0.90, 1.00, 1.25),
]
# PERT modes for the extended Monte Carlo (freight mode at the registry central value, not at the base case's zero)
MC_EXTRA = [("fruit", 200.0, 400.0, 1100.0), ("freight", 0.0, 450.0, 900.0),
            ("byield", 1.0, 3.0, 3.0), ("bprice", 70_000.0, 300_000.0, 600_000.0)]


def _db():
    return json.load(open(OUT_JSON, encoding="utf-8"))


def _base_saved():
    return _db()["A_core"]["central_no_spec"]


def _set_fruit(price):
    DT.registro()["precio_fruta_kg"]["valor"] = repr(float(price))


def _cfg(over, fixed=True, saved=None):
    s = saved or _base_saved()
    c = dict(s["cfg"])
    c["vin_price_L"] = VIN_PRICE - over.get("freight", 0.0)
    c["carr_yield_kg_tcc"] = over.get("byield", 3.0)
    c["carr_price_kg"] = over.get("bprice", 300_000.0)
    if fixed:
        c.update(fix=dict(s["sizes"], turno3=s["turno3"]), time_limit=60, gap=0.001, solver="scip")
    else:
        c.update(fix=None, time_limit=REOPT_S, gap=0.005, solver="highs")
    return mv.V15Config(**c)


def solve(over, fixed=True):
    """MILP with the design fixed (operation re-optimized) or free (design re-optimized)."""
    s = _base_saved()
    _set_fruit(over.get("fruit", 400.0))
    hint = None if fixed else dict(s["sizes"], turno3=s["turno3"])
    r = mv.build_and_solve_v15(_cfg(over, fixed, s), hint=hint)
    _set_fruit(400.0)
    return r


def summary(r, s=None):
    s = s or _base_saved()
    pr, led, tea = r["products"], r["ledger"], r["tea"]
    changes = {u: [s["sizes"][u], lab] for u, lab in r["sizes"].items() if s["sizes"].get(u) != lab}
    if r["turno3"] != s["turno3"]:
        changes["turno3"] = [s["turno3"], r["turno3"]]
    return dict(status=r["status"], gap_pct=round(100 * r.get("gap", 0.0), 3),
                NPV_MM=round(tea["NPV_MM"], 1), MIRR_pct=round(tea["MIRR_pct"], 2), FCI_MM=round(tea["FCI_MM"], 1),
                margin_MM=round(led["margin_MM"], 1), fruit_t=round(pr["fruta_t"], 1),
                bromelain_kg=round(pr["enzima_kg"], 1), vinegar_m3=round(pr["vinagre_granel_m3"], 1),
                wine_m3=round(pr["vino_bot_m3"], 1), flour_t=round(pr["harina_vendida_t"], 1),
                rev_MM={k: round(v, 1) for k, v in led["rev_breakdown_MM"].items() if abs(v) > 1e-6},
                design_changes=changes)


# ----------------------------------------------------------------------------- TEA-level evaluation (MC, aggregates)
def _tea_eval(case, base_brom_kg, v):
    """v: dict with the 8 aggregate values (by label) and optional fruit/freight/byield/bprice (fixed flows)."""
    C = mv.C
    pm = v.get("Product prices (mult)", 1.0)
    rm = v.get("Feedstock & inputs (mult)", 1.0)
    cm = v.get("CAPEX / FCI (mult)", 1.0)
    tm = v.get("Tax / logistics cost (mult)", 1.0)
    extended = "bprice" in v
    c = dict(case)
    c["product"] = dict(case["product"], price=case["product"]["price"] * pm - v.get("freight", 0.0))
    bps = []
    for bp in case["byproducts"]:
        if bp["name"] == "bromelaina" and extended:
            bps.append(dict(bp, qty_year=base_brom_kg * v["byield"] / 3.0, price=v["bprice"]))
        else:
            bps.append(dict(bp, price=bp["price"] * pm))
    c["byproducts"] = bps
    raw = []
    for rw in case["raw"]:
        n = rw["name"].lower()
        if "impuesto" in n or "flete" in n:
            raw.append(dict(rw, price=rw["price"] * tm))
        elif rw.get("main") and "fruit" in v:
            raw.append(dict(rw, price=v["fruit"]))          # fruit sampled on its own: no input multiplier on top
        else:
            raw.append(dict(rw, price=rw["price"] * rm))
    c["raw"] = raw
    c["equipment"] = [dict(eq, ref_USD=eq["ref_USD"] * cm) for eq in case["equipment"]]
    C_loc = dict(C, elec_COP_kWh=v.get("ZNI electricity (COP/kWh)", C["elec_COP_kWh"]),
                 calor_COP_MJ=v.get("LPG heat (COP/MJ)", C["calor_COP_MJ"]),
                 tasa=v.get("Discount rate r (real)", C["tasa"]))
    ev = tb.evaluate(c, C_loc, overrides=dict(f_prod=v.get("Production / demand (mult)", 1.0)))
    return ev["NPV"] / 1e6, ev["MIRR"] * 100.0


def _pert(u, lo, mo, hi, lam=4.0):
    if hi <= lo:
        return np.full_like(u, lo)
    a = 1.0 + lam * (mo - lo) / (hi - lo)
    b = 1.0 + lam * (hi - mo) / (hi - lo)
    return lo + (hi - lo) * beta_dist.ppf(np.clip(u, 1e-6, 1 - 1e-6), a, b)


def monte_carlo(case, base_brom_kg, extended, n_iter=1000, seed=2026):
    specs = [(lab, lo, mo, hi) for lab, lo, mo, hi in AGG]
    if extended:
        specs += [(k, lo, mo, hi) for k, lo, mo, hi in MC_EXTRA]
    U = qmc.LatinHypercube(d=len(specs), seed=seed).random(n=n_iter)
    rng = np.random.default_rng(seed)                      # Iman-Conover rho = 0.45 on prices/inputs, as before
    z0 = rng.standard_normal(n_iter)
    z1 = 0.45 * z0 + math.sqrt(1.0 - 0.45 ** 2) * rng.standard_normal(n_iter)
    U[:, 0] = np.sort(U[:, 0])[np.argsort(np.argsort(z0))]
    U[:, 1] = np.sort(U[:, 1])[np.argsort(np.argsort(z1))]
    X = np.column_stack([_pert(U[:, j], lo, mo, hi) for j, (_, lo, mo, hi) in enumerate(specs)])
    npv = np.array([_tea_eval(case, base_brom_kg, {specs[j][0]: X[k, j] for j in range(len(specs))})[0]
                    for k in range(n_iter)])
    srt = np.sort(npv)
    # rank correlation of NPV with each input (Spearman), to rank the drivers of the spread
    rk = lambda a: np.argsort(np.argsort(a)).astype(float)
    rho = {specs[j][0]: round(float(np.corrcoef(rk(X[:, j]), rk(npv))[0, 1]), 3) for j in range(len(specs))}
    return dict(n_iter=n_iter, seed=seed, params=[s[0] for s in specs],
                mean_MM=round(float(npv.mean()), 1), median_MM=round(float(np.median(npv)), 1),
                std_MM=round(float(npv.std(ddof=1)), 1), P_pos=round(float((npv > 0).mean()), 4),
                P5_MM=round(float(np.percentile(npv, 5)), 1), P95_MM=round(float(np.percentile(npv, 95)), 1),
                CVaR5_MM=round(float(srt[:max(1, int(0.05 * n_iter))].mean()), 1), spearman=rho)


# ----------------------------------------------------------------------------- phases
def phase_fixed(db):
    s = db["A_core"]["central_no_spec"]
    r0 = solve({})
    case = r0["tea"]["case"]
    brom0 = r0["products"]["enzima_kg"]
    out = dict(base=summary(r0, s), ranges=[dict(key=k, label=l, low=lo, base=b, high=hi, unit=u, source=src)
                                            for k, l, lo, b, hi, u, src in RANGES])
    # 1. Specific assumptions: fixed design, operation re-optimized
    rows = []
    for k, lab, lo, b, hi, unit, _ in RANGES:
        f = lambda x: solve({k: x})["tea"]["NPV_MM"]
        n_lo, n_hi = f(lo), f(hi)
        # zero-NPV threshold in the direction that lowers NPV
        bad = lo if n_lo < n_hi else hi
        far = {"fruit": 6000.0, "freight": 2200.0, "byield": 0.0, "bprice": 0.0}[k]
        thr, note = None, ""
        try:
            if f(far) < 0:
                thr = brentq(lambda x: f(x), b if k != "freight" else 0.0, far, xtol=1e-3 * max(1.0, abs(b)))
            else:
                note = "NPV stays positive over the whole admissible range"
        except Exception as e:  # pragma: no cover
            note = f"threshold search failed: {e}"
        rows.append(dict(key=k, label=lab, unit=unit, low=lo, base=b, high=hi,
                         NPV_low_MM=round(n_lo, 1), NPV_high_MM=round(n_hi, 1),
                         swing_MM=round(abs(n_hi - n_lo), 1),
                         zero_NPV_threshold=None if thr is None else round(thr, 4), threshold_note=note,
                         kind="specific (MILP, design fixed)"))
        print(f"  {lab}: {lo}->{n_lo:.1f} | {hi}->{n_hi:.1f} | NPV=0 at {thr}", flush=True)
    # bromelain revenue threshold (yield x price) at fixed flows
    brom_rev = r0["ledger"]["rev_breakdown_MM"]["bromelain"]
    # 2. Aggregate parameters (TEA level, flows fixed), same ranges as the existing tornado
    base_v = {lab: mo for lab, lo, mo, hi in AGG}
    for lab, lo, mo, hi in AGG:
        g = lambda x: _tea_eval(case, brom0, dict(base_v, **{lab: x}))[0]
        n_lo, n_hi = g(lo), g(hi)
        thr, note = None, ""
        bad_dir = lo if n_lo < n_hi else hi
        span = (hi - lo)
        far = mo - 10 * span if bad_dir == lo else mo + 10 * span
        if "mult" in lab and far < 0:
            far = 0.0
        try:
            if g(far) < 0:
                thr = brentq(g, mo, far, xtol=1e-6 * max(1.0, abs(mo)))
            else:
                note = "NPV stays positive over a range ten times wider"
        except Exception as e:  # pragma: no cover
            note = f"threshold search failed: {e}"
        rows.append(dict(key=lab, label=lab, unit="", low=lo, base=mo, high=hi,
                         NPV_low_MM=round(n_lo, 1), NPV_high_MM=round(n_hi, 1), swing_MM=round(abs(n_hi - n_lo), 1),
                         zero_NPV_threshold=None if thr is None else round(thr, 4), threshold_note=note,
                         kind="aggregate (TEA, flows fixed)"))
    rows.sort(key=lambda x: -x["swing_MM"])
    out["tornado"] = rows
    out["bromelain"] = dict(revenue_MM=round(brom_rev, 1), share_of_margin_pct=round(100 * brom_rev / r0["ledger"]["margin_MM"], 1),
                            share_of_revenue_pct=round(100 * brom_rev / r0["ledger"]["rev_MM"], 1), kg=round(brom0, 1))
    # 3. Combined scenario: the three assumptions at their sourced values at once (design fixed)
    comb = dict(fruit=1100.0, freight=450.0, bprice=70_000.0)
    out["combined_fixed"] = dict(values=comb, **summary(solve(comb), s))
    # 4. Monte Carlo
    out["mc_existing_8"] = monte_carlo(case, brom0, extended=False)
    out["mc_extended_12"] = monte_carlo(case, brom0, extended=True)
    out["mc_extended_12"]["modes"] = {k: [lo, mo, hi] for k, lo, mo, hi in MC_EXTRA}
    print("  MC 8 :", {k: out["mc_existing_8"][k] for k in ("mean_MM", "median_MM", "P_pos", "CVaR5_MM")}, flush=True)
    print("  MC 12:", {k: out["mc_extended_12"][k] for k in ("mean_MM", "median_MM", "P_pos", "CVaR5_MM")}, flush=True)
    return out


def _reopt_job(job):
    name, over = job
    t0 = time.time()
    r = solve(over, fixed=False)
    res = dict(name=name, values=over, elapsed_s=round(time.time() - t0, 1), **summary(r))
    print(f"  [reopt] {name}: NPV {res['NPV_MM']} (gap {res['gap_pct']} %, {res['elapsed_s']} s) changes={list(res['design_changes'])}", flush=True)
    return res


def phase_reopt(T):
    jobs = []
    for row in T["tornado"]:
        if not row["kind"].startswith("specific"):
            continue
        k = row["key"]
        for side in ("low", "high"):
            if row[side] != row["base"]:
                jobs.append((f"{k}_{side}", {k: row[side]}))
        if row["zero_NPV_threshold"] is not None:
            jobs.append((f"{k}_threshold", {k: row["zero_NPV_threshold"]}))
    jobs.append(("combined", dict(T["combined_fixed"]["values"])))
    with Pool(2) as pool:
        res = pool.map(_reopt_job, jobs, chunksize=1)
    return {r["name"]: r for r in res}


# ----------------------------------------------------------------------------- figure (Pillow; matplotlib not used)
def draw_figure(T, path=FIG_PATH):
    from PIL import Image, ImageDraw, ImageFont
    rows = T["tornado"][:12]
    base = T["base"]["NPV_MM"]
    W, rowh, top, left, right = 2000, 92, 150, 760, 90
    H = top + rowh * len(rows) + 170
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    fpath = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    fb = ImageFont.truetype(fpath.replace(".ttf", "-Bold.ttf"), 34)
    fn = ImageFont.truetype(fpath, 27)
    fs = ImageFont.truetype(fpath, 23)
    vals = [v for r in rows for v in (r["NPV_low_MM"], r["NPV_high_MM"])] + [base, 0.0]
    lo_v, hi_v = min(vals), max(vals)
    pad = 0.06 * (hi_v - lo_v)
    lo_v, hi_v = lo_v - pad, hi_v + pad
    X = lambda v: left + (W - left - right) * (v - lo_v) / (hi_v - lo_v)
    d.text((40, 30), "Tornado of the primary base case NPV (MM COP 2026); bars: low and high value of each input", font=fb, fill="black")
    step = next(s_ for s_ in (500, 1000, 2000, 4000, 5000, 10000) if (hi_v - lo_v) / s_ <= 8)
    t = math.ceil(lo_v / step) * step
    while t <= hi_v:
        x = X(t)
        d.line([(x, top - 20), (x, top + rowh * len(rows))], fill=(225, 225, 225), width=2)
        lab = f"{t:,.0f}".replace(",", " ")
        d.text((x - d.textlength(lab, font=fs) / 2, top + rowh * len(rows) + 12), lab, font=fs, fill=(80, 80, 80))
        t += step
    for i, r in enumerate(rows):
        y0 = top + i * rowh + 14
        y1 = y0 + rowh - 28
        lab = r["label"]
        unit = f" {r['unit']}" if r["unit"] else ""
        fmt = lambda v: (f"{v:,.0f}" if abs(v) >= 100 else f"{v:g}").replace(",", " ")
        rng = f"[{fmt(r['low'])} / {fmt(r['high'])}{unit}]"
        d.text((40, y0), lab, font=fn, fill="black")
        d.text((40, y0 + 32), rng, font=fs, fill=(90, 90, 90))
        for v, side in ((r["NPV_low_MM"], "low"), (r["NPV_high_MM"], "high")):
            col = (66, 103, 172) if side == "high" else (214, 120, 46)
            xa, xb = sorted((X(base), X(v)))
            if xb - xa < 2:
                continue
            d.rectangle([xa, y0, xb, y1], fill=col)
    d.line([(X(base), top - 25), (X(base), top + rowh * len(rows))], fill="black", width=3)
    d.line([(X(0), top - 25), (X(0), top + rowh * len(rows))], fill=(200, 30, 30), width=3)
    d.text((X(base) + 8, top - 48), f"base {base:,.1f}".replace(",", " "), font=fs, fill="black")
    d.text((X(0) + 8, top - 48), "NPV = 0", font=fs, fill=(200, 30, 30))
    yl = top + rowh * len(rows) + 60
    d.rectangle([left, yl, left + 40, yl + 26], fill=(214, 120, 46)); d.text((left + 52, yl - 2), "low value of the input", font=fs, fill="black")
    d.rectangle([left + 420, yl, left + 460, yl + 26], fill=(66, 103, 172)); d.text((left + 472, yl - 2), "high value of the input", font=fs, fill="black")
    d.text((40, yl + 50), "Specific assumptions: MILP with the design fixed and the operation re-optimized; aggregate parameters: TEA with flows fixed.", font=fs, fill=(90, 90, 90))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, dpi=(300, 300))
    return path


def main(phase="all"):
    db = _db()
    T = db.get(KEY, {})
    if phase in ("fixed", "all"):
        print("=== Tornado, thresholds and Monte Carlo (design fixed) ===", flush=True)
        T.update(phase_fixed(db))
        db = _db(); db[KEY] = T
        json.dump(db, open(OUT_JSON, "w", encoding="utf-8"), indent=2, default=float, ensure_ascii=False)
    if phase in ("reopt", "all"):
        print(f"=== Re-optimized design at the extremes ({REOPT_S:.0f} s each) ===", flush=True)
        T["reopt"] = phase_reopt(T)
        T["reopt_time_limit_s"] = REOPT_S
        db = _db(); db[KEY] = T
        json.dump(db, open(OUT_JSON, "w", encoding="utf-8"), indent=2, default=float, ensure_ascii=False)
    if phase in ("fig", "all", "fixed"):
        print("  figure:", draw_figure(T), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
