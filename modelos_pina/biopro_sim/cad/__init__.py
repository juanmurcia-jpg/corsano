"""CAD layer: the plant-layout specification of the base case (Figure 5.2.0c), its 2D plan, and the footprints and
layout metrics read from it. The 3D scene stays in v15_integracion/distribucion_planta/ because it runs inside
Blender. Formerly v15_integracion/distribucion_planta/layout_caso_base_spec.py and plano_caso_base.py."""
from .especificacion import build
from .huellas import ETIQUETA_A_UNIDAD, huella_de, huellas_por_unidad, metricas


def desde_sistema(sistema) -> dict:
    """Layout specification of a simulated system (sizes, flows and monthly plan of its MILP run)."""
    r = sistema.resultado
    if r is None:
        raise RuntimeError("call sistema.simular() first")
    caso = dict(sizes=r.diseno, products=r.flujos, monthly=r.mensual)
    return build({"A_core": {"central_no_spec": caso}})
