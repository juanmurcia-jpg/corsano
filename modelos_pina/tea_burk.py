"""Entry point kept for existing scripts: the Burk TEA engine now lives in biopro_sim/evaluacion/tea.py.

`import tea_burk as tb` returns that same module object (same COMMON dictionary, same functions), so scripts that
change tb.COMMON for a sweep keep changing the one engine.
"""
import sys

from biopro_sim.evaluacion import tea as _tea

sys.modules[__name__] = _tea
