"""Adapter to the MILP v15 model (v15_integracion/milp_v15.py), the engine of the base-case balances.

Juan's decision for phase 3 (25 Dec 2026): the base-case balances keep coming from the MILP v15 with the design
fixed, so the thesis figures do not move; the unit library stays as a separate check. milp_v15 lives among the
scripts and imports root modules (capacidad, planta_trl9, tea_burk, ...), so the package reaches it only through
this adapter, which puts those folders on the import path the first time it is needed. Phases 4 and 6 move the
TEA and the optimisation into the package; then this adapter goes away.
"""
import importlib
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # modelos_pina/
V15 = os.path.join(RAIZ, "v15_integracion")
CIFRAS = os.path.join(RAIZ, "results", "v15", "cifras_v15.json")


def milp():
    """The milp_v15 module (imported once)."""
    for p in (RAIZ, V15):
        if p not in sys.path:
            sys.path.append(p)
    return importlib.import_module("milp_v15")
