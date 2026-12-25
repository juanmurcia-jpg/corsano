"""Command-line entry kept for the README: the layout specification now lives in biopro_sim/cad/especificacion.py.

Usage:  python3 layout_caso_base_spec.py RUTA/cifras_v15.json SALIDA.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # modelos_pina/
from biopro_sim.cad.especificacion import build, diam, pick  # noqa: E402,F401

if __name__ == "__main__":
    db = json.load(open(sys.argv[1], encoding="utf-8"))
    out = build(db)
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out["meta"], ensure_ascii=False, indent=1))
