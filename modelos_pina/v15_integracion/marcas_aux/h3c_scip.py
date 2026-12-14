import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import run_marcas_pendientes as M
_orig = M.base_cfg
def base_cfg(**kw):
    c = _orig(**kw)
    if "gwp_max_t" in kw:
        c["solver"] = "scip"
    return c
M.base_cfg = base_cfg
M.NPROC = 3
M.phase_h3c()
print("h3c done", flush=True)
