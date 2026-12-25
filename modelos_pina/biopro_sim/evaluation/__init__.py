"""Heinzle ABC screening and cradle-to-gate LCA (v5) and pinch analysis of the Escala B streams.

The v5 to v6.4 TEA, coupled DES-TEA, EVEI and their dashboards were retired in phase 7 (Juan's go-ahead,
25 Dec 2026); they are in the Git history. The live TEA is biopro_sim/evaluacion/."""
from .heinzle_lca import HeinzleStreamEntry, HeinzleResult, LCAResult, run_heinzle_abc_assessment, run_cradle_to_gate_lca
from .pinch import ThermalStream, PinchAnalysisResult, extract_escala_b_thermal_streams, run_pinch_analysis
