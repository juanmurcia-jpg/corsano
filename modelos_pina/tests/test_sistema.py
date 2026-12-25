"""Tests of the phase-3 system layer: configuration, areas and the system simulated by the MILP v15.

Juan's decision for phase 3: the base-case balances come from the MILP v15 with the design fixed, so the system must
give the thesis figures; the independent verification keeps checking those balances from the outside.
"""
import json
import math
import os

import pytest

from biopro_sim.sistema import Configuracion, Sistema, fabricas

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(RAIZ, "results", "v15")


def _guardado():
    with open(os.path.join(RES, "cifras_v15.json"), encoding="utf-8") as fh:
        return json.load(fh)["A_core"]["central_no_spec"]


@pytest.fixture(scope="module")
def sistema():
    import importlib
    import sys
    sys.path.insert(0, RAIZ)
    caso = importlib.import_module("casos.caso_base")
    return caso.sistema()


def test_cada_unidad_del_milp_tiene_un_area(sistema):
    unidades = [u for f in fabricas() for u in f.unidades]
    assert len(unidades) == len(set(unidades))
    assert set(unidades) == set(sistema.configuracion.diseno)


def test_la_configuracion_es_la_del_caso_base(sistema):
    s = _guardado()
    assert sistema.configuracion.diseno == s["sizes"] and sistema.configuracion.turno3 == s["turno3"]
    assert sistema.configuracion.seleccionados()["Acetificador"] == "10 m³"
    assert sistema.configuracion.con(vin_price_L=2000.0).parametros["vin_price_L"] == 2000.0
    with pytest.raises(KeyError):
        sistema.configuracion.con(precio_inventado=1.0)


def test_compras_por_area_suman_la_compra_del_milp(sistema):
    total = sum(sistema.compras_por_area_mm().values()) + sistema.compras_auxiliares_mm()
    assert math.isclose(total, _guardado()["ledger"]["purchase_MM"], rel_tol=1e-9)
    activas = {a.codigo for a in sistema.areas if a.activa}
    assert activas == {"100", "200", "300", "400", "500", "600"}      # base case: no sugar hub


@pytest.fixture(scope="module")
def simulado(sistema):
    pytest.importorskip("pyscipopt")
    sistema.simular()
    return sistema


def test_el_sistema_reproduce_el_caso_base(simulado):
    s, r = _guardado(), simulado.resultado
    assert r.diseno == s["sizes"]
    for k, v in s["products"].items():
        assert math.isclose(r.flujos[k], v, rel_tol=1e-3, abs_tol=1e-6), (k, r.flujos[k], v)
    assert abs(r.vpn_mm - 3436.324065063356) < 1.0 and abs(r.tirm_pct - 11.820072693509399) < 0.01
    assert round(r.vpn_mm, 1) in (3436.2, 3436.3, 3436.4)


def test_balances_por_area(simulado):
    b = simulado.balances()
    assert b["300"]["salidas"]["vinagre_granel_m3"] == pytest.approx(3000.0, rel=1e-6)
    assert b["200"]["salidas"]["vino_a_vinagre_m3"] == pytest.approx(b["300"]["entradas"]["vino_a_vinagre_m3"])
    assert simulado.servicios()["heat_boiler_MJ"] > 0


def test_la_verificacion_independiente_sigue_comprobando_los_balances(simulado):
    """The same mass rows as PR #10's verification, with the system's flows in the 'thesis' column."""
    with open(os.path.join(RES, "verificacion_independiente.json"), encoding="utf-8") as fh:
        v = json.load(fh)
    claves = {"Mosto (m3/año)": "mosto_m3", "Vino total (m3/año)": "vino_total_m3",
              "Vino a vinagre (m3/año)": "vino_a_vinagre_m3", "Ácido acético (kg/año)": "acido_kg",
              "Jugo de cáscara a vinagre (t/año)": "jugo_cascara_vin_t", "Harina (t/año)": "harina_prod_t",
              "Bromelaína (kg/año)": "enzima_kg", "Corona a caldera (t/año)": "corona_caldera_t"}
    filas = {f["variable"]: f for f in v["balances"]}
    for etiqueta, clave in claves.items():
        f = filas[etiqueta]
        dif = (f["independiente"] - simulado.resultado.flujos[clave]) / simulado.resultado.flujos[clave]
        assert abs(dif) <= f["tolerancia"], (etiqueta, dif)
