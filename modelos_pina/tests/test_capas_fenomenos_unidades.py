"""Tests of the phase-2 layers of biopro_sim v7: fenomenos (Fenomeno contract) and unidades (Unidad contract).

Plan criterion for phase 2: in yield mode the numbers stay the same (the unit-library reference in
test_regresion_caso_base.py, which now also pins the dynamic fermentor, acetifier, MF and UF); in phenomenological
mode the differences come from the kinetics. Here: the wrappers return exactly what the solvers return, the
fermentation model reproduces the calibration point of the thesis, and every unit honours the contract.
"""
import inspect

import numpy as np
import pytest

from biopro_sim import fenomenos as F
from biopro_sim import unidades as U
from biopro_sim.corrientes import Stream
from biopro_sim.termo import build_pineapple_registry


# ----------------------------------------------------------------------------- fenomenos
def test_el_envoltorio_devuelve_lo_mismo_que_el_solver():
    from biopro_sim.fenomenos.fermentation_ode import solve_alcoholic_fermentation_ode
    from biopro_sim.fenomenos.acetification_ode import solve_acetification_ode
    d = solve_alcoholic_fermentation_ode(140.0, 8.0)
    t = F.FermentacionAlcoholica().resolver({"S0_gL": 140.0}, {"volumen_m3": 8.0})
    assert t.duracion_h == d.duration_h and np.array_equal(t.estados["P_gL"], d.P_gL)
    assert t.resumen["conversion"] == d.conversion_achieved
    a = solve_acetification_ode(E0_gL=40.0, A0_gL=12.0, working_volume_m3=6.0)
    ta = F.Acetificacion().resolver({"E0_gL": 40.0, "A0_gL": 12.0}, {"volumen_trabajo_m3": 6.0})
    assert ta.duracion_h == a.duration_h and np.array_equal(ta.estados["A_gL"], a.A_gL)


def test_fermentacion_reproduce_la_calibracion_de_la_tesis():
    # thesis §4.2.3: 65.31 g/L ethanol in 12.5 h at 30 °C from 158.83 g/L fermentable sugar (Murcia Palacios, 2013)
    t = F.FermentacionAlcoholica().resolver({"S0_gL": 158.83}, {"volumen_m3": 8.0})
    assert t.duracion_h == pytest.approx(12.5, rel=0.005)
    assert t.resumen["conversion"] == pytest.approx(0.97, abs=1e-6)
    assert t.final("P_gL") == pytest.approx(158.83 * 0.97 * 0.4227, rel=0.01)


def test_sensibilidades_tienen_el_signo_de_la_cinetica():
    s = F.FermentacionAlcoholica().sensibilidades({"S0_gL": 158.83}, {"volumen_m3": 8.0},
                                                   campos=("mu_max", "X0", "P_max"))
    assert s["mu_max"] < 0 and s["X0"] < 0          # faster growth or more inoculum: shorter batch
    assert all(np.isfinite(v) for v in s.values())


def test_estabilidad_termica_del_fermentador():
    t = F.EstabilidadTermica("P-206").resolver({}, {})
    assert t.resumen["estable"] == 1.0 and t.resumen["razon_HL_HG"] > 1.0
    with pytest.raises(ValueError):
        F.EstabilidadTermica("P-999")


# ----------------------------------------------------------------------------- unidades
CLASES = [c for _, c in inspect.getmembers(U, inspect.isclass) if issubclass(c, U.Unidad) and c is not U.Unidad]


@pytest.mark.parametrize("clase", CLASES, ids=lambda c: c.__name__)
def test_cada_unidad_cumple_el_contrato(clase):
    assert "_run" in {n for k in clase.__mro__ if k is not U.Unidad for n in vars(k)}, clase
    assert clase.run is U.Unidad.run                  # the public entry point is the base one


def _jugo(reg):
    return Stream("J", "Mosto", reg, {"Water": 4000.0, "Sucrose": 150.0, "Glucose": 250.0, "Fructose": 250.0})


def test_modo_rendimiento_y_modo_fenomenologico():
    reg = build_pineapple_registry()
    est = U.BatchFermentor("F1", "Fermentador", "200", vessel_volume_m3=10.0)
    din = U.BatchFermentor("F2", "Fermentador", "200", vessel_volume_m3=10.0, model_mode="dynamic")
    assert est.modo == "rendimiento" and est.modelo is None
    assert din.modo == "fenomenologico" and isinstance(din.modelo, F.FermentacionAlcoholica)
    from biopro_sim.corrientes import Reaction
    rx = [Reaction("G", {"Glucose": 180.1559}, {"Ethanol": 92.1368, "CO2": 88.0191}, "Glucose", 0.95),
          Reaction("Fr", {"Fructose": 180.1559}, {"Ethanol": 92.1368, "CO2": 88.0191}, "Fructose", 0.95)]
    est.run(_jugo(reg), rx, "B1", "Vino", "V1", "Venteo")
    din.run(_jugo(reg), rx, "B2", "Vino", "V2", "Venteo")
    t_est = next(o.duration_h for o in est.receta() if o.op_type == "PROC")
    t_din = next(o.duration_h for o in din.receta() if o.op_type == "PROC")
    assert t_est == 12.5                               # yield mode: the measured batch time
    assert t_din == pytest.approx(din.dynamic_result.duration_h)   # phenomenological: the ODE's time
    assert t_din != t_est
    with pytest.raises(RuntimeError):
        est._dynamics(0.0, np.zeros(3))
    with pytest.raises(NotImplementedError):
        din._dynamics(0.0, np.zeros(3))


def test_run_llama_a_diseno_y_costo():
    llamadas = []

    class Molino(U.Grinder):
        def _design(self):
            llamadas.append("design")

        def _cost(self):
            llamadas.append("cost")
            self.costo_compra_cop = 1.0

    reg = build_pineapple_registry()
    m = Molino("M", "Molino", "200", capacity_kg_h=1000.0)
    out = m.run(Stream("P", "Pulpa", reg, {"Water": 900.0, "Cellulose": 100.0}), "S", "Pulpa triturada")
    assert llamadas == ["design", "cost"] and m.costo_compra_cop == 1.0
    assert out.total_mass_kg == pytest.approx(1000.0)


def test_huella_de_un_equipo():
    m = U.Grinder("M", "Molino", "200", capacity_kg_h=1000.0)
    assert m.huella() is None
    m.fijar_huella(U.Huella(2.0, 1.5, 1.8, holgura_m=0.8))
    assert m.huella().area_m2 == pytest.approx(3.0)
    assert m.huella().area_con_holgura_m2 == pytest.approx(3.6 * 3.1)


def test_cinetica_de_jugos_igual_a_la_de_antes():
    import json
    import os
    import cinetica_jugos as cj
    from biopro_sim.fenomenos.fermentacion_jugos import FermentacionGlucosaXilosa
    ref = json.load(open(os.path.join(os.path.dirname(__file__), "referencia", "cinetica_jugos.json")))
    for caso, r in ref.items():
        g, xy, x0 = r["entrada"]
        n = cj.batch(g, xy, X0=x0)
        assert n["t95"] == r["t95"] and n["P95"] == r["P95"] and n["Y_model"] == r["Y_model"], caso
        for e in ("X", "G", "Xy", "P"):       # the peel case leaves the solver's range late in the run (NaN both times)
            assert np.array_equal(n[e][::40], np.array(r[e], dtype=float), equal_nan=True), (caso, e)
    t = FermentacionGlucosaXilosa().resolver({"G0_gL": 30.0, "Xy0_gL": 15.0, "X0_gL": 0.5}, {})
    assert t.duracion_h == ref["mezcla"]["t95"]
    assert set(FermentacionGlucosaXilosa.parametros.values()) <= set(__import__("datos").registro())
