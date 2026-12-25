"""Uncertainty layer: the uncertainty model of the v15 analyses (modelo.py) and the identifiability and collinearity
audits of the kinetic models (identificabilidad.py, colinealidad.py, formerly in uncertainty/).

biopro_sim/uncertainty/ keeps the v5 to v6.4 Monte Carlo and tornado, which run on the older TEA of
biopro_sim/evaluation/ and have no driver left in this repository."""
from .modelo import Modelo, Parametro, ppf_pert, ppf_triangular
