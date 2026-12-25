"""Contract of the phenomena layer.

A Fenomeno is a kinetic or transport model that does not know which equipment it runs in. A unit holds one in its
`modelo` attribute; with a model the unit is in phenomenological mode (batch time, conversion and utility profiles
come from the model), without one it is in yield mode (fixed conversions and times).

Every concrete Fenomeno wraps a solver that already exists in this folder and returns that solver's own result
object in Trayectoria.crudo, untouched, so a unit that moves from calling the solver directly to calling the
Fenomeno computes exactly the same numbers.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, fields, is_dataclass, replace
from typing import Any, Dict, Mapping, Optional, Tuple

import numpy as np


@dataclass
class Trayectoria:
    """Time course of a phenomenon: time grid, named states, scalar summary and the solver's raw result."""
    t_h: np.ndarray
    estados: Dict[str, np.ndarray]
    duracion_h: float
    resumen: Dict[str, float] = field(default_factory=dict)
    crudo: Any = None

    def final(self, estado: str) -> float:
        return float(self.estados[estado][-1])


class Fenomeno(ABC):
    """Base class. Subclasses set `nombre`, `estados`, `clase_parametros` and `parametros`, and implement resolver().

    parametros maps each field of the parameter dataclass to its key in datos/parametros.csv, or to None when the
    value is the model's own default and is not in the registry yet.
    """
    nombre: str = ""
    estados: Tuple[str, ...] = ()
    clase_parametros: Optional[type] = None
    parametros: Mapping[str, Optional[str]] = {}

    def __init__(self, params: Any = None):
        # None is kept as None: the solver then applies its own defaults, as it did before the wrapper existed
        self.params = params

    def parametros_efectivos(self) -> Any:
        """The parameter dataclass actually used (the solver's defaults when params is None)."""
        if self.params is not None:
            return self.params
        return self.clase_parametros() if self.clase_parametros is not None else None

    @abstractmethod
    def resolver(self, x0: Mapping[str, float], condiciones: Mapping[str, Any]) -> Trayectoria:
        """Integrates the model from initial state x0 under the given operating conditions."""

    def derivadas(self, t: float, x: np.ndarray, condiciones: Mapping[str, Any]) -> np.ndarray:
        """Right-hand side of the ODE system. The wrapped solvers keep their right-hand sides inside the solver;
        a subclass that exposes its own implements this so a unit's _dynamics() can use it."""
        raise NotImplementedError(f"{type(self).__name__} does not expose its right-hand side yet")

    def sensibilidades(self, x0: Mapping[str, float], condiciones: Mapping[str, Any], salida: str = "duracion_h",
                       paso_rel: float = 0.01, campos: Optional[Tuple[str, ...]] = None) -> Dict[str, float]:
        """Normalised local sensitivities d ln(salida) / d ln(theta) by central differences on the parameter
        dataclass, for identifiability and collinearity checks. `salida` is 'duracion_h' or a key of resumen."""
        base = self.parametros_efectivos()
        if base is None or not is_dataclass(base):
            raise ValueError(f"{type(self).__name__} has no parameter dataclass to perturb")
        nombres = campos or tuple(f.name for f in fields(base)
                                  if isinstance(getattr(base, f.name), (int, float))
                                  and not isinstance(getattr(base, f.name), bool) and getattr(base, f.name) != 0)

        def y(params):
            tr = type(self)(params).resolver(x0, condiciones)
            return tr.duracion_h if salida == "duracion_h" else tr.resumen[salida]

        y0 = y(base)
        out = {}
        for n in nombres:
            v = getattr(base, n)
            hi, lo = y(replace(base, **{n: v * (1 + paso_rel)})), y(replace(base, **{n: v * (1 - paso_rel)}))
            out[n] = (hi - lo) / (2 * paso_rel * y0) if y0 else float("nan")
        return out
