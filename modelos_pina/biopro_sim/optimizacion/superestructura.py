"""Design optimisation of the superstructure on the system layer: the MILP v15 with the design free.

optimizar() hands a Configuracion to the MILP v15 without fixing the design and returns the configuration the MILP
chooses, ready to build a Sistema from it. This is how the thesis base case was obtained (A_core.central_no_spec:
HiGHS, 0.5 % gap). The v6.4 synthesis MILP and its Pyomo mirror (milp_optimizer.py, pyomo_mirror.py) live in this
same layer, unchanged.
"""
from typing import Optional, Tuple

from ..sistema import Configuracion, ResultadoSistema, Sistema
from ..sistema.motor_v15 import milp


def optimizar(conf: Configuracion, limite_s: float = 600.0, brecha: float = 0.005, solver: str = "highs",
              pista: Optional[dict] = None) -> Tuple[Configuracion, ResultadoSistema]:
    """Free-design MILP v15 for the case parameters of conf. pista: a design to warm-start from (e.g. conf's own)."""
    r = milp().build_and_solve_v15(conf.v15config(False, limite_s, brecha, solver), hint=pista)
    elegida = Configuracion(dict(conf.parametros), dict(r["sizes"]), int(r["turno3"]), conf.nombre + " (optimizada)")
    res = ResultadoSistema(estado=r["status"], brecha=r.get("gap", 0.0), diseno=r["sizes"], turno3=r["turno3"],
                           flujos=r["products"], libro=r["ledger"], mensual=r["monthly"], fiscal=r["fiscal"],
                           tea=r["tea"], crudo=r)
    return elegida, res


def diferencias_de_diseno(a: Configuracion, b: Configuracion) -> dict:
    """Units whose option differs between two configurations, as {unit: (a, b)}."""
    d = {u: (a.diseno.get(u), b.diseno.get(u)) for u in set(a.diseno) | set(b.diseno)
         if a.diseno.get(u) != b.diseno.get(u)}
    if a.turno3 != b.turno3:
        d["turno3"] = (a.turno3, b.turno3)
    return d
