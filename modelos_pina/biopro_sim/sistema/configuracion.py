"""Configuration of the superstructure: which option (size or technology) each MILP unit takes, plus the case
parameters (prices, demands, fiscal regime and switches of V15Config). A Configuracion is all a case needs."""
import json
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from .motor_v15 import CIFRAS, milp

NO = "no"


@dataclass
class Configuracion:
    parametros: Dict[str, Any]           # fields of milp_v15.V15Config (without fix/time_limit/gap/solver)
    diseno: Dict[str, str]               # MILP unit -> option label ('no' = not built)
    turno3: int = 0                      # third shift (0/1)
    nombre: str = ""

    @classmethod
    def caso_guardado(cls, clave: str = "central_no_spec", seccion: str = "A_core",
                      archivo: str = CIFRAS) -> "Configuracion":
        """Configuration of a solved case stored in cifras_v15.json (default: the primary base case)."""
        with open(archivo, encoding="utf-8") as fh:
            s = json.load(fh)[seccion][clave]
        p = {k: v for k, v in s["cfg"].items() if k not in ("fix", "time_limit", "gap", "solver")}
        return cls(parametros=p, diseno=dict(s["sizes"]), turno3=int(s["turno3"]), nombre=f"{seccion}.{clave}")

    def seleccionados(self) -> Dict[str, str]:
        """Units that are built, with their option."""
        return {u: lab for u, lab in self.diseno.items() if lab != NO}

    def binarias(self) -> Dict[str, int]:
        return {u: int(lab != NO) for u, lab in self.diseno.items()}

    def con(self, **cambios) -> "Configuracion":
        """Copy with some case parameters changed (e.g. vin_price_L=2000)."""
        p = dict(self.parametros)
        desconocidos = set(cambios) - set(p)
        if desconocidos:
            raise KeyError(f"unknown V15Config fields: {sorted(desconocidos)}")
        p.update(cambios)
        return Configuracion(p, dict(self.diseno), self.turno3, self.nombre + "*")

    def v15config(self, fijar_diseno: bool = True, limite_s: float = 60.0, brecha: float = 0.001,
                  solver: str = "scip"):
        """The milp_v15.V15Config that runs this configuration (design fixed, operation re-optimised)."""
        mv = milp()
        c = dict(self.parametros)
        c.update(fix=dict(self.diseno, turno3=self.turno3) if fijar_diseno else None,
                 time_limit=limite_s, gap=brecha, solver=solver)
        return mv.V15Config(**c)

    def opciones(self) -> Dict[str, Dict[str, Any]]:
        """The MILP option record (cost, capacity, ...) chosen for every unit, built or not."""
        O = milp().options_v15(self.v15config())
        return {u: next(o for o in O[u] if o["lab"] == lab) for u, lab in self.diseno.items()}
