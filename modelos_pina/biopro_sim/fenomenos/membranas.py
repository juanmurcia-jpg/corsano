"""Cross-flow membranes: UF fouling with reversible and irreversible resistances (membrane_fouling.py) and
0.2 µm MF with four resistances and backflush (microfiltration_ode.py)."""
from typing import Any, Mapping

from .base import Fenomeno, Trayectoria
from .membrane_fouling import MembraneFoulingParams, solve_membrane_fouling_ode
from .microfiltration_ode import MicrofiltrationODEParams, solve_microfiltration_ode

_X0 = "x0: V0_L, Cb0_gL (foulant). condiciones: area_m2, factor_concentracion, ptm_bar, rechazo_soluto."


class EnsuciamientoUF(Fenomeno):
    __doc__ = "Ultrafiltration with fouling. " + _X0
    nombre = "Ultrafiltración con ensuciamiento"
    estados = ("Vp_L", "J_lmh", "Cb_gL", "R_rev", "R_irr")
    clase_parametros = MembraneFoulingParams
    parametros = {}

    def resolver(self, x0: Mapping[str, float], condiciones: Mapping[str, Any]) -> Trayectoria:
        r = solve_membrane_fouling_ode(V0_L=x0["V0_L"], area_m2=condiciones["area_m2"],
                                       concentration_factor=condiciones["factor_concentracion"],
                                       tmp_bar=condiciones["ptm_bar"], Cb0_gL=x0["Cb0_gL"],
                                       R_solute=condiciones["rechazo_soluto"], params=self.params)
        return Trayectoria(
            t_h=r.t_h, estados={"Vp_L": r.Vp_L, "J_lmh": r.J_lmh, "Cb_gL": r.Cb_gL, "R_rev": r.R_rev,
                                "R_irr": r.R_irr, "power_kw": r.power_kw},
            duracion_h=r.duration_h,
            resumen=dict(flux_inicial_lmh=r.j_initial_lmh, flux_final_lmh=r.j_final_lmh, flux_medio_lmh=r.j_avg_lmh,
                         cip_anticipado=float(r.early_cip_triggered)),
            crudo=r)


class Microfiltracion4R(Fenomeno):
    __doc__ = "Microfiltration, four resistances and backflush. " + _X0
    nombre = "Microfiltración de cuatro resistencias con retrolavado"
    estados = ("Vp_L", "J_lmh", "R_rf", "R_if_ex", "R_if_in")
    clase_parametros = MicrofiltrationODEParams
    parametros = {}

    def parametros_efectivos(self):
        from .microfiltration_ode import MF_MUST_02UM_DEFAULTS
        return self.params if self.params is not None else MF_MUST_02UM_DEFAULTS

    def resolver(self, x0: Mapping[str, float], condiciones: Mapping[str, Any]) -> Trayectoria:
        r = solve_microfiltration_ode(V0_L=x0["V0_L"], area_m2=condiciones["area_m2"],
                                      concentration_factor=condiciones["factor_concentracion"],
                                      tmp_bar=condiciones["ptm_bar"], Cb0_gL=x0["Cb0_gL"],
                                      R_solute=condiciones["rechazo_soluto"], params=self.params)
        return Trayectoria(
            t_h=r.t_h, estados={"Vp_L": r.Vp_L, "J_lmh": r.J_lmh, "R_rf": r.R_rf, "R_if_ex": r.R_if_ex,
                                "R_if_in": r.R_if_in, "power_kw": r.power_kw},
            duracion_h=r.duration_h,
            resumen=dict(flux_inicial_lmh=r.j_initial_lmh, flux_final_lmh=r.j_final_lmh, flux_medio_lmh=r.j_avg_lmh,
                         retrolavados=float(r.n_backflushes), cip_anticipado=float(r.early_cip_triggered)),
            crudo=r)
