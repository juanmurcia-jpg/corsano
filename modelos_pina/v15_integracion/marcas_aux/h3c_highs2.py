import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import run_marcas_pendientes as M
f = float(sys.argv[1])
base = M.RH._base(); hint_b = M.RH._design(base)
mm = M._db()["U_hipotesis_caso_base"]["H3"]["front"][0]
cred = min(mm["fruit_t"], M.CRED_CAP) + mm["leaves_t"]
g_hi = mm["gwp_proc_t"] - base["cfg"]["decomp_factor"] / 1000.0 * cred
import json
g_lo = json.load(open(os.path.join(M.PIECES, "jobs", "h3c_min_gwp.json")))["gwp_net_t"]
common = dict(allow_hp=True, allow_pinch=True, credit_fruit_cap_t=M.CRED_CAP, gwp_net_mode=True)
M._job((f"h3c_eps_{int(f*100)}_h", M.base_cfg(gwp_max_t=g_hi - f * (g_hi - g_lo), **common), hint_b, 900.0))
