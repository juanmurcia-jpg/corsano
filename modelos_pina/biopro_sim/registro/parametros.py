"""Single reader of the parameter registry datos/parametros.csv.

Each parameter has a central value, a range (minimum, mode, maximum), a distribution, a unit, a provenance label
([T] thesis, [C] Corsano, [L] literature, [S] assumption, and combinations such as T/S) and a source.

The in-memory registry is one shared dictionary: registro() returns the same object to every caller, so a
sensitivity sweep that changes a value with set_val() (or by writing into registro()[clave]["valor"], as the
tornado scripts do) is seen by every module that reads the registry. Nothing here writes the CSV.
"""
import csv
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

# biopro_sim/registro/ -> biopro_sim/ -> modelos_pina/ -> datos/parametros.csv
RUTA_PARAMETROS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                               "datos", "parametros.csv")
COLUMNAS = ("clave", "grupo", "valor", "minimo", "moda", "maximo", "distribucion", "unidad", "etiqueta", "fuente",
            "nota")
_REG: Optional[Dict[str, Dict[str, str]]] = None


def registro() -> Dict[str, Dict[str, str]]:
    """The registry as {clave: row}, rows as read from the CSV (strings). Read once and shared."""
    global _REG
    if _REG is None:
        with open(RUTA_PARAMETROS, encoding="utf-8") as fh:
            _REG = {r["clave"]: r for r in csv.DictReader(fh)}
    return _REG


def recargar() -> Dict[str, Dict[str, str]]:
    """Discards in-memory changes and reads the CSV again."""
    global _REG
    _REG = None
    return registro()


def val(clave: str) -> float:
    """Central value (float)."""
    return float(registro()[clave]["valor"])


def tri(clave: str) -> Tuple[float, float, float]:
    """(minimum, mode, maximum); without a range in the registry, the central value three times."""
    r = registro()[clave]
    v = float(r["valor"])
    f = lambda s, d: float(s) if s not in ("", None) else d
    return f(r["minimo"], v), f(r["moda"], v), f(r["maximo"], v)


def fuente(clave: str) -> str:
    r = registro()[clave]
    return f"[{r['etiqueta']}] {r['fuente']}"


def set_val(clave: str, v: float) -> None:
    """Changes a value in memory (sensitivity sweeps); does not write the file."""
    registro()[clave]["valor"] = str(v)


def tabla(grupo: Optional[str] = None) -> List[Dict[str, str]]:
    return [r for r in registro().values() if grupo is None or r["grupo"] == grupo]


@dataclass(frozen=True)
class Parametro:
    """Typed, read-only view of one registry row."""
    clave: str
    grupo: str
    valor: float
    minimo: float
    moda: float
    maximo: float
    distribucion: str
    unidad: str
    etiqueta: str
    fuente: str
    nota: str

    @property
    def tiene_rango(self) -> bool:
        return not (self.minimo == self.moda == self.maximo)

    @property
    def procedencia(self) -> Tuple[str, ...]:
        """Provenance labels, e.g. ('T', 'S') for 'T/S'."""
        return tuple(self.etiqueta.split("/")) if self.etiqueta else ()


def parametro(clave: str) -> Parametro:
    r = registro()[clave]
    mn, mo, mx = tri(clave)
    return Parametro(clave=clave, grupo=r["grupo"], valor=float(r["valor"]), minimo=mn, moda=mo, maximo=mx,
                     distribucion=r["distribucion"], unidad=r["unidad"], etiqueta=r["etiqueta"], fuente=r["fuente"],
                     nota=r.get("nota", "") or "")


def parametros(grupo: Optional[str] = None) -> List[Parametro]:
    return [parametro(r["clave"]) for r in tabla(grupo)]
