"""Evaluation layer (v7).

- tea.py: the Burk TEA engine behind every v15 figure (formerly modelos_pina/tea_burk.py, moved unchanged) and an
  object view, TEA.
- tea_colombia.py: wine excise and VAT regimes, company size, income tax by year (ZOMAC); TEAColombia.

The older biopro_sim/evaluation/ package (v5 to v6.4 DCF, Heinzle LCA, pinch, EVEI) is kept as it is: its TEA has no
driver left in this repository and does not take part in the v15 figures. The independent verification keeps its
own economics on purpose (verificacion_independiente/economia.py).
"""
from . import tea, tea_colombia
from .tea import COMMON, TEA
from .tea_colombia import REGIMENES_FISCALES, TEAColombia, fiscal_vino, tamano_empresa, tarifas_renta
