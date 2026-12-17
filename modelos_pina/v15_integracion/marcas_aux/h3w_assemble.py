"""Arma el frente corregido de H3 con puntos soportados (suma ponderada margen − precio·GWP neto).

Toma el máximo margen y el mínimo GWP de la pieza h3c actual, y para cada precio el mejor solve de jobs/h3w_<precio>_*.json
con brecha ≤ H3W_MAXGAP (5 %). Un punto repetido (mismo GWP neto ±1 t) se guarda una vez, con todos sus precios. Para un punto
de suma ponderada la cota dual del margen a su GWP es D + precio·GWP (ninguna solución con GWP ≤ el suyo puede tener más
margen), y se guarda en dual_MM con la misma semántica que la de un solve ε. Los solves ε anteriores pasan a eps_superseded."""
import os, sys, json, glob, re
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import run_marcas_pendientes as M
P = M.load_piece("h3c")
J = os.path.join(M.PIECES, "jobs")
MAXGAP = float(os.environ.get("H3W_MAXGAP", "5.0"))
old = P.get("eps_superseded") or [r for r in P["front"] if 0 < r["frac"] < 1]
mm = [r for r in P["front"] if r["frac"] == 0.0][0]
mn = [r for r in P["front"] if r["frac"] == 1.0][0]
g_hi, g_lo = mm["gwp_net_t"], mn["gwp_net_t"]
mm.pop("prices_COP_t", None); mn.pop("prices_COP_t", None)      # se recalculan (el script puede correr varias veces)
best = {}
for p in glob.glob(os.path.join(J, "h3w_*.json")):
    lam = float(re.match(r"h3w_(\d+)_", os.path.basename(p)).group(1))
    r = json.load(open(p))
    if not r.get("feasible") or r["gap_pct"] > MAXGAP:
        continue
    if lam not in best or r["gap_pct"] < best[lam]["gap_pct"]:
        best[lam] = dict(r, hint=os.path.basename(p)[:-5].split("_", 2)[2])
pts = []
for lam in sorted(best):
    r = best[lam]
    rec = dict(r, kind="carbon", price_COP_t=lam, obj_MM=r["margin_MM"], obj_dual_MM=r["dual_MM"],
               margin_MM=r["ledger_margin_MM"], dual_MM=round(r["dual_MM"] + lam / 1e6 * r["gwp_net_t"], 2),
               gwp_cap_t=r["gwp_net_t"])
    if abs(r["gwp_net_t"] - g_hi) <= 1.0:          # el precio no mueve el diseño: es el óptimo económico
        mm.setdefault("prices_COP_t", []).append(lam); continue
    if abs(r["gwp_net_t"] - g_lo) <= 1.0:
        mn.setdefault("prices_COP_t", []).append(lam); continue
    dup = [q for q in pts if abs(q["gwp_net_t"] - r["gwp_net_t"]) <= 1.0]
    if dup:
        q = dup[0]; q["prices_COP_t"].append(lam)
        if r["gap_pct"] < q["gap_pct"]:
            pr = q["prices_COP_t"]; q.clear(); q.update(rec, prices_COP_t=pr)
        continue
    pts.append(dict(rec, prices_COP_t=[lam]))
for q in pts:
    q["frac"] = round((g_hi - q["gwp_net_t"]) / (g_hi - g_lo), 4)
mm["kind"], mn["kind"] = "max_margin", "min_gwp"
front = [mm] + sorted(pts, key=lambda q: q["frac"]) + [mn]
crf = P["crf"]
def _mdual(r):
    return r["dual_MM"] if r["frac"] < 1.0 else min(x["dual_MM"] for x in front if x["frac"] < 1.0)
seg = []
for a, b in zip(front[:-1], front[1:]):
    dg = a["gwp_net_t"] - b["gwp_net_t"]
    lo = (a["ledger_margin_MM"] - _mdual(b)) * 1e6 / dg
    hi = (_mdual(a) - b["ledger_margin_MM"]) * 1e6 / dg
    seg.append(dict(frm=a["frac"], to=b["frac"], abated_t=round(dg, 1),
                    mac_margin_COP_t=round((a["ledger_margin_MM"] - b["ledger_margin_MM"]) * 1e6 / dg, 0),
                    mac_lo_COP_t=round(max(lo, 0.0), 0), mac_hi_COP_t=round(hi, 0),
                    mac_npv_COP_t=round((a["NPV_MM"] - b["NPV_MM"]) * crf * 1e6 / dg, 0),
                    gap_pct_max=max(a["gap_pct"], b["gap_pct"])))
# Verificación dicotómica (NISE): un solve al precio igual a la pendiente de un tramo que devuelve uno de sus extremos
# prueba que no hay otro punto soportado en ese tramo.
nise = {}
for i, sg in enumerate(seg):
    lam = [x for x in best if abs(x - sg["mac_margin_COP_t"]) <= 0.01 * sg["mac_margin_COP_t"]]
    a, b = front[i], front[i + 1]
    for x in lam:
        g = best[x]["gwp_net_t"]
        if abs(g - a["gwp_net_t"]) <= 1.0 or abs(g - b["gwp_net_t"]) <= 1.0:
            nise[i] = x
P.update(nise_checked_segments={str(k): v for k, v in nise.items()}, nise_first_COP_t=nise.get(0))
P.update(front=front, segments=seg, method="weighted_sum", eps_superseded=old, dropped_eps=[], loose_eps=[],
         max_gap_kept_pct=MAXGAP, prices_COP_t=sorted(best))
M.save_piece("h3c", P)
for r in front:
    print(r["kind"], r.get("prices_COP_t"), r["frac"], r["gap_pct"], r["ledger_margin_MM"], r.get("dual_MM"), r["gwp_net_t"], r["NPV_MM"], r["leaves_t"])
for s in seg: print(s)
