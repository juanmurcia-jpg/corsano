"""Thermal stability of jacketed batch vessels (heat generated vs heat removed), thermal_stability.py.

equipo selects the vessel model: 'P-206' (wine fermentor), 'P-404' (acetifier) or 'I2f' (17 °C low-temperature
fermentation audit). condiciones are passed to that solver as keyword arguments (scenario, UA, coolant, set point).
"""
from typing import Any, Mapping

import numpy as np

from .base import Fenomeno, Trayectoria
from .thermal_stability import solve_i2f_17c_thermal_audit, solve_p206_thermal_stability, solve_p404_thermal_stability

_SOLVERS = {"P-206": solve_p206_thermal_stability, "P-404": solve_p404_thermal_stability}


class EstabilidadTermica(Fenomeno):
    nombre = "Estabilidad térmica del recipiente encamisado"
    estados = ("T_c", "product_gL", "HG_kw", "HL_kw")

    def __init__(self, equipo: str = "P-206", params: Any = None):
        if equipo not in _SOLVERS:
            raise ValueError(f"equipo must be one of {sorted(_SOLVERS)}; use auditoria_i2f() for the I2f audit")
        super().__init__(params)
        self.equipo = equipo

    def resolver(self, x0: Mapping[str, float], condiciones: Mapping[str, Any]) -> Trayectoria:
        kw = dict(condiciones)
        kw.update(x0)
        r = _SOLVERS[self.equipo](**kw)
        return Trayectoria(
            t_h=r.t_h, estados={"T_c": r.T_c, "product_gL": r.product_gL, "HG_kw": r.HG_kw, "HL_kw": r.HL_kw},
            duracion_h=r.duration_h,
            resumen=dict(T_max_c=r.T_max_c, razon_HL_HG=r.stability_ratio_HL_HG, area_requerida_m2=r.area_required_m2,
                         estable=float(r.thermally_stable)),
            crudo=r)


def auditoria_i2f(**condiciones) -> dict:
    """The 17 °C I2f audit returns a summary dictionary, not a trajectory; passed through unchanged."""
    return solve_i2f_17c_thermal_audit(**condiciones)
