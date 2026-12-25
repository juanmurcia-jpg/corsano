"""Registry layer: the single place where parameters are read.

- parametros: reader of datos/parametros.csv (210 parameters with range, distribution and provenance).
- base_diseno: design basis of the Corsano-type models (formerly modelos_pina/params.py, unchanged).

modelos_pina/datos.py and modelos_pina/params.py remain as thin entry points so that existing scripts keep working.
"""
from .parametros import (RUTA_PARAMETROS, Parametro, fuente, parametro, parametros, recargar, registro, set_val,
                         tabla, tri, val)
from . import base_diseno

__all__ = ["RUTA_PARAMETROS", "Parametro", "fuente", "parametro", "parametros", "recargar", "registro", "set_val",
           "tabla", "tri", "val", "base_diseno"]
