"""Independent Python cross-check of the thesis base case (open mark #9).

The package recomputes the base case from the design basis (datos/parametros.csv plus the base-case
design decisions) with first-principles balances and textbook cost correlations. It does not import any
module of the main model; only extraer_referencia.py reads the main model, to list the figures to compare.
"""
