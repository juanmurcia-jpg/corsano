"""System factories: one per plant area, each declaring its MILP units and its named inputs and outputs."""
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Tuple

_FABRICAS: Dict[str, "Fabrica"] = {}


@dataclass
class Area:
    codigo: str
    nombre: str
    equipos: Dict[str, Dict[str, Any]]      # MILP unit -> chosen option record
    entradas: Tuple[str, ...]
    salidas: Tuple[str, ...]
    servicio: bool = False

    @property
    def construidos(self) -> Dict[str, str]:
        return {u: o["lab"] for u, o in self.equipos.items() if o["lab"] != "no"}

    @property
    def activa(self) -> bool:
        return bool(self.construidos)

    @property
    def compra_cop(self) -> float:
        """Purchase cost of the area's equipment [COP], as the MILP counts it."""
        return sum(o["cost"] for o in self.equipos.values())


@dataclass(frozen=True)
class Fabrica:
    codigo: str
    nombre: str
    unidades: Tuple[str, ...]
    entradas: Tuple[str, ...]
    salidas: Tuple[str, ...]
    servicio: bool

    def __call__(self, opciones: Dict[str, Dict[str, Any]]) -> Area:
        return Area(self.codigo, self.nombre, {u: opciones[u] for u in self.unidades if u in opciones},
                    self.entradas, self.salidas, self.servicio)


def fabrica_de_sistema(codigo: str, nombre: str, unidades, entradas=(), salidas=(), servicio: bool = False) -> Fabrica:
    """Registers the factory of one area; the order of registration is the order of the system."""
    if codigo in _FABRICAS:
        raise ValueError(f"area {codigo} already registered")
    f = Fabrica(codigo, nombre, tuple(unidades), tuple(entradas), tuple(salidas), servicio)
    _FABRICAS[codigo] = f
    return f


def fabricas() -> List[Fabrica]:
    return list(_FABRICAS.values())
