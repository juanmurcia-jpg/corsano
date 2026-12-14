import os, sys, json
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import run_marcas_pendientes as M
P = json.load(open(os.path.join(M.PIECES, "h3c_scip_raw.json")))
J = os.path.join(M.PIECES, "jobs")
MAXGAP = float(os.environ.get("H3C_MAXGAP", "5.0"))
front = [P["front"][0]]
dropped = []
loose = []
for r in P["front"][1:-1]:
    f = r["frac"]
    cands = [dict(r, solver="scip")]
    hp = os.path.join(J, f"h3c_eps_{int(f*100)}_h.json")
    if os.path.exists(hp):
        h = json.load(open(hp)); cands.append(dict(h, frac=f, gwp_cap_t=r["gwp_cap_t"], solver="highs"))
    ok = [c for c in cands if c.get("feasible") and c["gap_pct"] <= 100.0]
    if ok:
        best = min(ok, key=lambda c: c["gap_pct"])
        front.append(best)
        if best["gap_pct"] > MAXGAP:
            loose.append(dict(frac=f, gap_pct=best["gap_pct"], solver=best["solver"]))
    else:
        dropped.append(dict(frac=f, gaps={c["solver"]: c.get("gap_pct") for c in cands}))
front.append(P["front"][-1])
crf = P["crf"]
seg = []
def _mdual(r):
    # cota superior del margen: la dual del propio solve si maximiza margen; si minimiza GWP, la menor dual de los
    # solves de margen con tope más holgado (el margen al tope más estricto no puede superarlas)
    if r["frac"] < 1.0:
        return r["dual_MM"]
    return min(x["dual_MM"] for x in front if x["frac"] < 1.0)
for a, b in zip(front[:-1], front[1:]):
    dg = a["gwp_net_t"] - b["gwp_net_t"]
    if dg <= 1e-6:
        continue
    lo = (a["ledger_margin_MM"] - _mdual(b)) * 1e6 / dg
    hi = (_mdual(a) - b["ledger_margin_MM"]) * 1e6 / dg
    seg.append(dict(frm=a["frac"], to=b["frac"], abated_t=round(dg, 1),
                    mac_margin_COP_t=round((a["ledger_margin_MM"] - b["ledger_margin_MM"]) * 1e6 / dg, 0),
                    mac_lo_COP_t=round(max(lo, 0.0), 0), mac_hi_COP_t=round(hi, 0),
                    mac_npv_COP_t=round((a["NPV_MM"] - b["NPV_MM"]) * crf * 1e6 / dg, 0),
                    gap_pct_max=max(a["gap_pct"], b["gap_pct"])))
P.update(front=front, segments=seg, dropped_eps=dropped, loose_eps=loose, max_gap_kept_pct=MAXGAP)
json.dump(P, open(os.path.join(M.PIECES, "h3c.json"), "w"), indent=1, default=float, ensure_ascii=False)
for r in front: print(r["frac"], r.get("solver",""), r["gap_pct"], r["ledger_margin_MM"], r.get("dual_MM"), r["gwp_net_t"], r["NPV_MM"])
print("dropped", dropped); print(seg)
