"""Tests of the phase-4 evaluation layer: one Burk TEA engine, the Colombian rules in one place, and the TEA of the
system. The rules moved, not changed: every value is compared with the one computed by the old code."""
import json
import os

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))


def _ref():
    with open(os.path.join(AQUI, "referencia", "fiscal_y_renta.json"), encoding="utf-8") as fh:
        return json.load(fh)


def test_tea_burk_es_el_motor_del_paquete():
    import tea_burk
    from biopro_sim.evaluacion import tea
    assert tea_burk is tea and tea_burk.COMMON is tea.COMMON


def test_milp_usa_las_reglas_fiscales_del_paquete():
    from biopro_sim.sistema.motor_v15 import milp
    from biopro_sim.evaluacion import tea_colombia as tc
    mv = milp()
    assert mv.wine_fiscal is tc.fiscal_vino and mv.FISCAL_REGIMES is tc.REGIMENES_FISCALES


def test_impuesto_al_vino_igual_al_de_antes():
    from biopro_sim.evaluacion import fiscal_vino
    ref = _ref()
    for regimen, viejo in ref["fiscal"].items():
        assert fiscal_vino(regimen) == pytest.approx(viejo, rel=1e-12), regimen
    assert fiscal_vino("law_1816", pvp=20000.0, dist_margin=0.30, pack_bot=2000.0) == \
        pytest.approx(ref["fiscal_pvp20000"], rel=1e-12)
    assert round(fiscal_vino("law_1816")["excise_bot"]) == 4220      # Eq. 3.34 corrected (Law 1816, arts. 19-20)


def test_tamano_y_renta_por_anio_iguales_a_los_de_antes():
    from biopro_sim.evaluacion import tamano_empresa, tarifas_renta
    ref = _ref()
    for ingreso, t in ref["size"].items():
        assert tamano_empresa(float(ingreso)) == t
    for clave, tasas in ref["zomac"].items():
        tam, pro = clave.split("|")
        assert tarifas_renta(tam, prorroga=pro == "True") == pytest.approx(tasas, rel=1e-12), clave


@pytest.fixture(scope="module")
def sistema():
    pytest.importorskip("pyscipopt")
    from biopro_sim.sistema import Configuracion, Sistema
    s = Sistema.desde_configuracion(Configuracion.caso_guardado())
    s.simular()
    return s


def test_tea_del_sistema(sistema):
    from biopro_sim.evaluacion import TEAColombia
    t = sistema.tea()
    assert t.vpn_mm() == pytest.approx(sistema.resultado.vpn_mm, rel=1e-12)      # base case: no V2/V3 inventory
    assert t.evaluar()["MIRR"] * 100 == pytest.approx(sistema.resultado.tirm_pct, rel=1e-12)
    # start-up in 2030: no ZOMAC benefit, so the by-year rates give the same NPV as the flat 35 %
    assert TEAColombia(t.caso).evaluar()["NPV"] / 1e6 == pytest.approx(t.vpn_mm(), rel=1e-12)
    assert TEAColombia(t.caso, prorroga_zomac=True).evaluar()["NPV"] > t.evaluar()["NPV"]


def test_indicadores_ambientales_del_sistema(sistema):
    i = sistema.indicadores_ambientales()
    assert i["gwp_net_t"] == pytest.approx(i["gwp_proc_t"] - i["gwp_base_t"], rel=1e-9)
    assert i["gwp_net_t"] == pytest.approx(-144.5, abs=0.5)
