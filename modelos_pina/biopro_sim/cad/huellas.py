"""Footprints and layout metrics read from the plant-layout specification.

The layout specification (especificacion.py) places every piece of equipment with its footprint; this module turns
those entries into unidades.Huella objects grouped by the MILP unit they belong to (the 'tag' of each element), and
measures the layout: lot, built area by zone and length of the material-flow routes.

These metrics are not fed into the TEA: civil works and installation stay as the Burk factors on ISBL, so the
thesis figures do not move. Feeding them back is a modelling decision left for after the thesis.
"""
import math
from collections import defaultdict
from typing import Dict, List

from ..unidades.base import Huella

# tag of a layout element -> MILP unit of the system layer (elements without a match stay under their own tag)
ETIQUETA_A_UNIDAD = {
    "frente": "Frente", "prensa": "Prensa", "clar": "Clarificación", "bodega": "Bodega", "secador": "Secador",
    "pulmon_mosto": "Almacén de mosto", "embot": "Embotelladora", "bodega_c": "Bodega cáscara",
    "acet": "Acetificador", "caldera": "Caldera de corona", "vino": "Tanques vino", "vinagre": "Tanques vinagre",
    "enzima": "Enzima cáscara",
}


def huella_de(elemento: dict, holgura_m: float = 1.0) -> Huella:
    """Footprint of one layout element: boxes by length x width, tanks by their diameter."""
    if elemento["kind"] == "tank":
        return Huella(elemento["D"], elemento["D"], elemento["H"], holgura_m)
    return Huella(elemento["w"], elemento["h"], elemento["alto"], holgura_m)


def huellas_por_unidad(layout: dict, holgura_m: float = 1.0) -> Dict[str, List[Huella]]:
    out = defaultdict(list)
    for e in layout["equipment"]:
        out[ETIQUETA_A_UNIDAD.get(e["tag"], e["tag"])].append(huella_de(e, holgura_m))
    return dict(out)


def _largo(pts) -> float:
    return sum(math.dist(a, b) for a, b in zip(pts[:-1], pts[1:]))


def metricas(layout: dict) -> Dict[str, float]:
    """Lot area, built area (sum of zones), equipment footprint and length of the material-flow routes [m, m2]."""
    zonas = {z["id"]: z["w"] * z["h"] for z in layout["zones"]}
    equipos = sum(huella_de(e).area_m2 if e["kind"] != "tank" else math.pi * e["D"] ** 2 / 4
                  for e in layout["equipment"])
    return dict(lote_m2=layout["lot"]["w"] * layout["lot"]["h"], zonas_m2=sum(zonas.values()),
                huella_equipos_m2=equipos, flujos_m=sum(_largo(f["pts"]) for f in layout["flows"]),
                n_equipos=len(layout["equipment"]), n_zonas=len(zonas))
