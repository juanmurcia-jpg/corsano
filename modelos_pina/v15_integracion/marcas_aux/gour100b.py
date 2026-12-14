import os, sys, json
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import run_marcas_pendientes as M
db = M._db(); ex = db["A_core"]["central_v15"]
c0 = dict(ex["cfg"]); c0.update(fix=None, gap=0.005, solver="highs", spec_abs_cap_m3=100.0)
h = json.load(open(os.path.join(M.PIECES, "jobs", "gourmet_250.json")))["design"]
print(M._job(("gourmet_100b", c0, h, 1800.0))[1]["gap_pct"])
