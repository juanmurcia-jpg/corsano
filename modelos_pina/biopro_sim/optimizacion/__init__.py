"""Optimisation layer: design optimisation of the v15 superstructure on the system layer (superestructura.py), and
the v6.4 synthesis MILP with its Pyomo mirror and diagrams (formerly biopro_sim/synthesis/, moved unchanged)."""
from .superstructure_diagram import (
    SUPERSTRUCTURE_MERMAID, SUPERSTRUCTURE_DOT,
    render_graphviz_superstructure, render_executive_superstructure_plate,
    render_extended_superstructure_plate, render_superstructure_matplotlib
)
from .milp_optimizer import (
    MASTER_BINARY_REGISTRY, DIMENSIONAL_HOMOLOGATION_TABLE,
    SynthesisParams, SynthesisSolution,
    solve_superstructure_milp, find_top_k_certified_topologies,
    compute_pareto_front_gwp, compute_alert_route_thresholds
)
from .synth_plots import plot_superstructure_milp_dashboard
from .val_plots_v61 import plot_stage2_validation_dashboard
from .specialty_plots_v63 import plot_specialty_v63_dashboard
from .superestructura import diferencias_de_diseno, optimizar
