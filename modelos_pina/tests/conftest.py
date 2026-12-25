"""Shared setup for the regression suite: puts modelos_pina/ and v15_integracion/ on the import path."""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (RAIZ, os.path.join(RAIZ, "v15_integracion")):
    if p not in sys.path:
        sys.path.append(p)
