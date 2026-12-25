"""Alcoholic fermentation: Monod growth with linear ethanol inhibition and cell death (fermentation_ode.py)."""
from typing import Any, Mapping

from .base import Fenomeno, Trayectoria
from .fermentation_ode import MonodKineticParams, solve_alcoholic_fermentation_ode


class FermentacionAlcoholica(Fenomeno):
    """x0: S0_gL (hexose-equivalent sugar). condiciones: volumen_m3."""
    nombre = "Fermentación alcohólica (Monod con inhibición por etanol)"
    estados = ("X_gL", "S_gL", "P_gL")
    clase_parametros = MonodKineticParams
    parametros = {"mu_max": None, "Ks": None, "P_max": None, "X0": None, "Y_xs": None, "Y_ps": None, "kd": None,
                  "target_conversion": None}

    def resolver(self, x0: Mapping[str, float], condiciones: Mapping[str, Any]) -> Trayectoria:
        r = solve_alcoholic_fermentation_ode(x0["S0_gL"], condiciones["volumen_m3"], params=self.params)
        return Trayectoria(
            t_h=r.t_h, estados={"X_gL": r.X_gL, "S_gL": r.S_gL, "P_gL": r.P_gL, "q_cool_kw": r.q_cool_kw},
            duracion_h=r.duration_h,
            resumen=dict(conversion=r.conversion_achieved, etanol_final_gL=r.final_ethanol_gL,
                         azucar_final_gL=r.final_sugar_gL, frio_total_gj=r.total_cooling_gj,
                         frio_pico_kw=r.peak_cooling_kw, frio_medio_kw=r.avg_cooling_kw),
            crudo=r)
