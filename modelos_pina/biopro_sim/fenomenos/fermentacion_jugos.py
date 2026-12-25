"""Glucose-xylose fermentation of peel and leaf juices (Krishnan et al., 1999), formerly in cinetica_jugos.py.

Substrate and product inhibition, as presented in example 8.1 of the source used by the thesis:
    mu_g = mu_m,g G / (Ks,g + G + G^2/Ki,g) (1 - (P/Pm,g)^beta_g)          (growth on glucose; same on xylose)
    (1/X) dX/dt = G/(G+Xy) mu_g + Xy/(G+Xy) mu_x
    nu_g = nu_m,g G / (K's,g + G + G^2/K'i,g) (1 - (P/P'm,g)^gamma_g)      (ethanol production)
    (1/X) dP/dt = nu_g + nu_x ;  -dG/dt = nu_g X / Yps,g ;  -dXy/dt = nu_x X / Yps,x
The 26 parameters are read from datos/parametros.csv (group 'cinetica', keys kin_<name>_glu / kin_<name>_xil), once,
when the Fenomeno is created; this is the first model of the package whose parameters all live in the registry.
"""
from typing import Any, Dict, Mapping, Optional

import numpy as np
from scipy.integrate import solve_ivp

from ..registro import val
from .base import Fenomeno, Trayectoria

NOMBRES = ("mu_m", "nu_m", "Ks", "Ks_p", "Ki", "Ki_p", "Pm", "Pm_p", "beta", "gamma", "m", "Yps", "Yxs")


def parametros_registro(sustrato: str) -> Dict[str, float]:
    """Kinetic parameters of one substrate ('glu' or 'xil') from the registry."""
    return {k: val(f"kin_{k}_{sustrato}") for k in NOMBRES}


class FermentacionGlucosaXilosa(Fenomeno):
    """x0: G0_gL (glucose or hexose equivalent), Xy0_gL (xylose), X0_gL (inoculum, default 1.0).
    condiciones: t_fin_h (default 96 h). Batch time is the time to consume 95 % of the sugar."""
    nombre = "Fermentación glucosa-xilosa de jugos (Krishnan et al., 1999)"
    estados = ("X_gL", "G_gL", "Xy_gL", "P_gL")
    parametros = {f"{k}_{s}": f"kin_{k}_{s}" for s in ("glu", "xil") for k in NOMBRES}

    def __init__(self, params: Optional[Mapping[str, Dict[str, float]]] = None):
        super().__init__(params)
        p = params or {"glu": parametros_registro("glu"), "xil": parametros_registro("xil")}
        self.PG, self.PX = dict(p["glu"]), dict(p["xil"])

    def derivadas(self, t: float, y, condiciones: Optional[Mapping[str, Any]] = None):
        PG, PX = self.PG, self.PX
        X, G, Xy, P = (max(v, 0.0) for v in y)
        inh = lambda p_, Pm, e: max(0.0, 1 - (p_ / Pm) ** e) if p_ < Pm else 0.0
        mu = lambda S, q: q["mu_m"] * S / (q["Ks"] + S + S * S / q["Ki"]) * inh(P, q["Pm"], q["beta"])
        nu = lambda S, q: q["nu_m"] * S / (q["Ks_p"] + S + S * S / q["Ki_p"]) * inh(P, q["Pm_p"], q["gamma"])
        tot = G + Xy
        wg, wx = (G / tot, Xy / tot) if tot > 1e-9 else (0.0, 0.0)
        mu_t = wg * mu(G, PG) + wx * mu(Xy, PX)
        ng, nx = nu(G, PG), nu(Xy, PX)
        return [mu_t * X, -ng * X / PG["Yps"], -nx * X / PX["Yps"], (ng + nx) * X]

    def lote(self, G0: float, X0y: float, X0: float = 1.0, t_end: float = 96.0) -> dict:
        """Batch integration with the output dictionary of the former cinetica_jugos.batch()."""
        sol = solve_ivp(lambda t, y: self.derivadas(t, y), (0, t_end), [X0, G0, X0y, 0.0], method="LSODA",
                        max_step=0.25, dense_output=True, rtol=1e-7, atol=1e-9)
        t = np.linspace(0, t_end, 961)
        Y = sol.sol(t)
        S0 = G0 + X0y
        left = Y[1] + Y[2]
        i95 = int(np.argmax(left <= 0.05 * S0)) if np.any(left <= 0.05 * S0) else len(t) - 1
        return dict(t=t, X=Y[0], G=Y[1], Xy=Y[2], P=Y[3], t95=float(t[i95]), P95=float(Y[3][i95]),
                    Y_model=float(Y[3][i95] / (S0 - left[i95])) if S0 - left[i95] > 0 else 0.0, S0=S0)

    def resolver(self, x0: Mapping[str, float], condiciones: Mapping[str, Any]) -> Trayectoria:
        r = self.lote(x0["G0_gL"], x0.get("Xy0_gL", 0.0), X0=x0.get("X0_gL", 1.0),
                      t_end=condiciones.get("t_fin_h", 96.0))
        return Trayectoria(t_h=r["t"], estados={"X_gL": r["X"], "G_gL": r["G"], "Xy_gL": r["Xy"], "P_gL": r["P"]},
                           duracion_h=r["t95"], resumen=dict(t95_h=r["t95"], P95_gL=r["P95"], Y_modelo=r["Y_model"]),
                           crudo=r)

    def sensibilidades(self, x0, condiciones, salida="duracion_h", paso_rel=0.01, campos=None):
        """Same as Fenomeno.sensibilidades, on the registry parameters (names like 'mu_m_glu')."""
        nombres = campos or tuple(self.parametros)

        def y(pg, px):
            tr = FermentacionGlucosaXilosa({"glu": pg, "xil": px}).resolver(x0, condiciones)
            return tr.duracion_h if salida == "duracion_h" else tr.resumen[salida]

        y0 = y(self.PG, self.PX)
        out = {}
        for n in nombres:
            k, s = n.rsplit("_", 1)
            res = []
            for f in (1 + paso_rel, 1 - paso_rel):
                pg, px = dict(self.PG), dict(self.PX)
                (pg if s == "glu" else px)[k] *= f
                res.append(y(pg, px))
            out[n] = (res[0] - res[1]) / (2 * paso_rel * y0) if y0 else float("nan")
        return out
