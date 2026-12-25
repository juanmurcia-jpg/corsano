"""Phenomena layer: kinetic and transport models, independent of the equipment that uses them.

The Fenomeno classes (base.py) are the contract units use; each wraps one of the solvers below, which stay as they
were so results do not move.
"""
from .base import Fenomeno, Trayectoria
from .fermentacion import FermentacionAlcoholica
from .fermentacion_jugos import FermentacionGlucosaXilosa
from .acetificacion import Acetificacion
from .membranas import EnsuciamientoUF, Microfiltracion4R
from .degradacion_termica import EstabilidadTermica, auditoria_i2f
from .fermentation_ode import MonodKineticParams, FermentationODEResult, solve_alcoholic_fermentation_ode
from .acetification_ode import AcetificationODEParams, AcetificationODEResult, solve_acetification_ode, simulate_zni_power_outage_suite
from .membrane_fouling import MembraneFoulingParams, MembraneODEResult, UF1_75KDA_DEFAULTS, UF2_10KDA_DEFAULTS, solve_membrane_fouling_ode
from .microfiltration_ode import (
    MicrofiltrationODEParams, MicrofiltrationODEResult,
    MF_MUST_02UM_DEFAULTS, MF_VINEGAR_02UM_DEFAULTS,
    solve_microfiltration_ode, simulate_mf_parametric_study, plot_microfiltration_dynamics
)
from .thermal_stability import (
    ThermalStabilityResult, solve_p206_thermal_stability, solve_p404_thermal_stability,
    run_thermal_stability_suite, solve_i2f_17c_thermal_audit, plot_critical_fix1_dashboard
)
from .dyn_plots import plot_dynamic_unit_curves, plot_v2_vs_v3_zni_comparison
