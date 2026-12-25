"""Tests of the phase-1 layers of biopro_sim v7: registro, termo and corrientes.

The regression suite (test_regresion_caso_base.py) checks that the thesis figures do not move; this file checks
the contracts of the new layers: one shared registry, the old entry points returning the same objects, the
property models against reference values, the per-hour views of a stream, and the import order between layers.
"""
import ast
import math
import os

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
PAQUETE = os.path.join(os.path.dirname(AQUI), "biopro_sim")


# ----------------------------------------------------------------------------- registro
def test_datos_y_registro_comparten_el_mismo_diccionario():
    import datos as DT
    from biopro_sim import registro as R
    assert DT.registro() is R.registro()
    clave = "precio_fruta_kg"
    original = DT.registro()[clave]["valor"]
    try:
        R.set_val(clave, 555.0)
        assert DT.val(clave) == 555.0
    finally:
        DT.registro()[clave]["valor"] = original
    assert DT.val(clave) == float(original)


def test_params_es_la_base_de_diseno_del_registro():
    import params
    from biopro_sim.registro import base_diseno
    assert params is base_diseno
    assert params.H == 7500.0 and params.T_REF == 12.5


def test_vista_tipada_de_un_parametro():
    from biopro_sim.registro import parametro, parametros, tri
    p = parametro("oferta_fruta_t")
    assert (p.minimo, p.moda, p.maximo) == tri("oferta_fruta_t") == (4302.2, 6146.0, 7989.8)
    assert p.tiene_rango and p.unidad == "t/año" and p.procedencia == ("L",)
    assert not parametro("area_sembrada_ha").tiene_rango
    assert len(parametros()) == 210


# ----------------------------------------------------------------------------- termo
def test_nombres_en_espanol_son_los_mismos_objetos():
    from biopro_sim import termo, corrientes
    assert termo.Componente is termo.Component and termo.PaqueteComponentes is termo.ComponentRegistry
    assert corrientes.Corriente is corrientes.Stream and corrientes.Reaccion is corrientes.Reaction
    assert len(termo.crear_componentes_pina().names()) == 14


def test_modelos_de_propiedades_contra_valores_de_referencia():
    from biopro_sim.termo import propiedades as P
    # Choi & Okos: water near 4.18 kJ/(kg K) and 995-998 kg/m3 at 25 °C
    assert P.cp_clase("agua", 25.0) == pytest.approx(4.18, abs=0.01)
    assert P.densidad_clase("agua", 25.0) == pytest.approx(997.0, rel=0.005)
    # sucrose solutions at 20 °C (ICUMSA tables: 1046.5 kg/m3 at 12 °Brix, 1319.0 kg/m3 at 65 °Brix)
    assert P.densidad_jugo_brix(12.0) == pytest.approx(1046.5, rel=0.01)
    assert P.densidad_jugo_brix(65.0) == pytest.approx(1319.0, rel=0.01)
    # Norrish water activity: about 0.99 at 12 % and 0.86 at 65 % sucrose
    assert P.actividad_agua({"Water": 88.0, "Sucrose": 12.0}) == pytest.approx(0.992, abs=0.003)
    assert P.actividad_agua({"Water": 35.0, "Sucrose": 65.0}) == pytest.approx(0.86, abs=0.02)
    # moist solid: between dry matter and water
    assert P.cp_clase("carbohidrato", 25.0) < P.cp_por_humedad(0.8) < P.cp_clase("agua", 25.0)


def test_pci_igual_a_la_caldera_de_biomasa():
    from biopro_sim.termo import propiedades as P
    from biopro_sim.termo import build_pineapple_registry
    from biopro_sim.corrientes import Stream
    from biopro_sim.unidades.termicas import BiomassBoiler
    reg = build_pineapple_registry()
    corona = Stream("C", "Corona", reg, {"Water": 500.0, "Cellulose": 480.0, "Ash": 20.0})
    cal = BiomassBoiler("B", "Caldera", "600", use_rigorous_lhv=True)
    cal.run(corona, "A", "F")
    util = cal.boiler_efficiency * P.pci_humedo(cal.hhv_dry_mj_kg, 0.5, cal.hydrogen_dry_frac)
    assert cal.biomass_heat_supplied_gj_batch == pytest.approx(corona.total_mass_kg * util / 1000.0, rel=1e-12)


# ----------------------------------------------------------------------------- corrientes
def test_vistas_por_hora_y_propiedades_de_una_corriente():
    from biopro_sim.termo import build_pineapple_registry
    from biopro_sim.corrientes import Stream
    reg = build_pineapple_registry()
    jugo = Stream("J", "Jugo", reg, {"Water": 880.0, "Sucrose": 60.0, "Glucose": 30.0, "Fructose": 30.0})
    assert jugo.flujo_kg_h(4.0) == pytest.approx(250.0)
    assert sum(jugo.masas_kg_h(4.0).values()) == pytest.approx(jugo.flujo_kg_h(4.0))
    assert jugo.flujo_m3_h(4.0) == pytest.approx(jugo.volume_m3 / 4.0)
    assert jugo.brix == pytest.approx(12.0) and jugo.solidos_solubles_kg == pytest.approx(120.0)
    assert 3.7 < jugo.cp_kj_kg_k() < 4.0
    assert 0.98 < jugo.actividad_agua() < 1.0
    vinagre = Stream("V", "Vinagre", reg, {"Water": 960.0, "Acetic Acid": 40.0}, density_override_kg_m3=1000.0)
    assert vinagre.acidez_g_L == pytest.approx(40.0)
    with pytest.raises(ValueError):
        jugo.flujo_kg_h(0.0)


# ----------------------------------------------------------------------------- layer order
ORDEN = ["registro", "termo", "corrientes", "fenomenos", "unidades", "operacion", "evaluacion", "sistema", "cad", "incertidumbre", "optimizacion"]


def _imports_del_paquete(carpeta):
    usados = set()
    for raiz, _, archivos in os.walk(os.path.join(PAQUETE, carpeta)):
        for f in archivos:
            if not f.endswith(".py"):
                continue
            arbol = ast.parse(open(os.path.join(raiz, f), encoding="utf-8").read())
            for n in ast.walk(arbol):
                if isinstance(n, ast.ImportFrom) and n.level >= 1 and n.module:
                    if n.level == 2 or (n.level == 1 and raiz == PAQUETE):
                        usados.add(n.module.split(".")[0])
                elif isinstance(n, ast.ImportFrom) and n.level == 0 and (n.module or "").startswith("biopro_sim."):
                    usados.add(n.module.split(".")[1])
    return usados


@pytest.mark.parametrize("capa", ORDEN)
def test_cada_capa_usa_solo_las_de_abajo(capa):
    permitidas = set(ORDEN[:ORDEN.index(capa)])
    assert _imports_del_paquete(capa) <= permitidas, (capa, _imports_del_paquete(capa))
