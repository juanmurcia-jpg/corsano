"""Entry point kept for existing scripts: the design basis now lives in biopro_sim/registro/base_diseno.py.

`import params as p` returns that same module object, so every script reads (and, if it ever did, writes)
one set of constants.
"""
import sys

from biopro_sim.registro import base_diseno as _base_diseno

sys.modules[__name__] = _base_diseno
