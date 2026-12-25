"""Command-line entry kept for the README: the 2D plan now lives in biopro_sim/cad/plano.py.

Usage:  python3 plano_caso_base.py RUTA/layout_caso_base.json SALIDA [tesis] [es] [en]
"""
import os
import runpy
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # modelos_pina/

if __name__ == "__main__":
    runpy.run_module("biopro_sim.cad.plano", run_name="__main__")
