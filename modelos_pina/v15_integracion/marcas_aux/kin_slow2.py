import os, sys, json
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import run_marcas_pendientes as M
mv, RH = M.mv, M.RH
U = json.load(open(os.path.join(M.PARENT, "results", "v14", "U.json"), encoding="utf-8"))["band"]
f = U["f_max"]
T0p, T0c = 12.5 + 2.5, mv.DT.val("t_proc_jugo_cascara")
mv.T_PROC, mv.T_PEEL = T0p * f, T0c * f
try:
    base = RH._base()
    r = M._job(("kin_slow_free2", M.base_cfg(), RH._design(base), 1500.0))[1]
finally:
    mv.T_PROC, mv.T_PEEL = T0p, T0c
print("done", r["gap_pct"], flush=True)
