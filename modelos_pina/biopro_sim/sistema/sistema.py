"""System of the biorefinery: the areas built from a Configuracion, simulated by the MILP v15 with the design fixed.

simular() re-optimises the operation (monthly flows, campaign split, third shift) for the fixed design, exactly as
the tornado of the base case does, and keeps the MILP's own ledger, monthly plan, fiscal block and TEA.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from . import areas as _areas          # registers the factories  # noqa: F401
from .configuracion import Configuracion
from .fabrica import Area, fabricas
from .motor_v15 import milp


@dataclass
class ResultadoSistema:
    estado: str
    brecha: float
    diseno: Dict[str, str]
    turno3: int
    flujos: Dict[str, float]
    libro: Dict[str, Any]
    mensual: List[Dict[str, float]]
    fiscal: Dict[str, Any]
    tea: Dict[str, Any]
    crudo: Dict[str, Any] = field(repr=False, default_factory=dict)

    @property
    def vpn_mm(self) -> float:
        return self.tea["NPV_MM"]

    @property
    def tirm_pct(self) -> float:
        return self.tea["MIRR_pct"]


class Sistema:
    def __init__(self, configuracion: Configuracion, areas: List[Area]):
        self.configuracion = configuracion
        self.areas = areas
        self.resultado: Optional[ResultadoSistema] = None

    @classmethod
    def desde_configuracion(cls, conf: Configuracion) -> "Sistema":
        opciones = conf.opciones()
        sin_area = set(opciones) - {u for f in fabricas() for u in f.unidades}
        if sin_area:
            raise ValueError(f"MILP units without an area: {sorted(sin_area)}")
        return cls(conf, [f(opciones) for f in fabricas()])

    def area(self, codigo: str) -> Area:
        return next(a for a in self.areas if a.codigo == codigo)

    # ------------------------------------------------------------------ simulation
    def simular(self, limite_s: float = 60.0, brecha: float = 0.001, solver: str = "scip") -> ResultadoSistema:
        r = milp().build_and_solve_v15(self.configuracion.v15config(True, limite_s, brecha, solver))
        self.resultado = ResultadoSistema(estado=r["status"], brecha=r.get("gap", 0.0), diseno=r["sizes"],
                                          turno3=r["turno3"], flujos=r["products"], libro=r["ledger"],
                                          mensual=r["monthly"], fiscal=r["fiscal"], tea=r["tea"], crudo=r)
        if r["sizes"] != self.configuracion.diseno:
            raise RuntimeError("the MILP changed the fixed design")
        return self.resultado

    def _r(self) -> ResultadoSistema:
        if self.resultado is None:
            raise RuntimeError("call simular() first")
        return self.resultado

    # ------------------------------------------------------------------ views
    def compras_por_area_mm(self) -> Dict[str, float]:
        """Purchase cost per area [MM COP]; the MILP adds the fixed auxiliaries (compras_auxiliares_mm) on top."""
        return {a.codigo: a.compra_cop / 1e6 for a in self.areas}

    @staticmethod
    def compras_auxiliares_mm() -> float:
        return milp().FIXED_AUX_PURCHASE / 1e6

    def balances(self) -> Dict[str, Dict[str, Dict[str, float]]]:
        """Per area, its named inputs and outputs [per year] from the simulated flows."""
        f = self._r().flujos
        return {a.codigo: dict(entradas={k: f[k] for k in a.entradas if k in f},
                               salidas={k: f[k] for k in a.salidas if k in f}) for a in self.areas}

    def tea(self):
        """The Burk TEA of the simulated system, bound to the case the MILP handed to it (evaluacion.TEA)."""
        from ..evaluacion import TEA
        return TEA(self._r().tea["case"])

    def indicadores_ambientales(self) -> Dict[str, float]:
        """Cradle-to-gate indicators the MILP computes from the same flows [per year]."""
        f = self._r().flujos
        return {k: f[k] for k in ("gwp_proc_t", "gwp_base_t", "gwp_net_t", "fossil_GJ", "water_t") if k in f}

    def servicios(self) -> Dict[str, float]:
        """Utility demand and supply of the plant [per year], area 600."""
        f = self._r().flujos
        return {k: f[k] for k in self.area("600").salidas if k in f}
