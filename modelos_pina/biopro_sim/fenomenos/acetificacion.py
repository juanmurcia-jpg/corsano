"""Submerged acetification: stiff 6-ODE system [Xv, Xd, E, A, O, V] with aeration outages (acetification_ode.py)."""
from typing import Any, Mapping

from .base import Fenomeno, Trayectoria
from .acetification_ode import AcetificationODEParams, solve_acetification_ode


class Acetificacion(Fenomeno):
    """x0: E0_gL, A0_gL. condiciones: volumen_trabajo_m3, apagon_s (aeration outage length, 0 = none)."""
    nombre = "Acetificación sumergida"
    estados = ("Xv_gL", "Xd_gL", "E_gL", "A_gL", "O_mgL", "V_L")
    clase_parametros = AcetificationODEParams
    parametros = {}

    def resolver(self, x0: Mapping[str, float], condiciones: Mapping[str, Any]) -> Trayectoria:
        r = solve_acetification_ode(E0_gL=x0["E0_gL"], A0_gL=x0["A0_gL"],
                                    working_volume_m3=condiciones["volumen_trabajo_m3"], params=self.params,
                                    outage_duration_s=condiciones.get("apagon_s", 0.0))
        return Trayectoria(
            t_h=r.t_h, estados={"Xv_gL": r.Xv_gL, "Xd_gL": r.Xd_gL, "E_gL": r.E_gL, "A_gL": r.A_gL,
                                "O_mgL": r.O_mgL, "V_L": r.V_L, "q_cool_kw": r.q_cool_kw},
            duracion_h=r.duration_h,
            resumen=dict(completado=float(r.completed), supervivencia_pct=r.survival_pct_post_outage,
                         O_min_mgL=r.min_O_mgL, etanol_final_gL=r.final_E_gL, acido_final_gL=r.final_A_gL,
                         frio_total_gj=r.total_cooling_gj, frio_pico_kw=r.peak_cooling_kw),
            crudo=r)
