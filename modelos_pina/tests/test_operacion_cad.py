"""Tests of the phase-5 layers: operacion (discrete events and scheduling) and cad (plant layout).

Plan criterion: peak-month loads unchanged and the base-case plan unchanged. The DES and the layout specification
moved without changes; the references were taken before the move."""
import json
import os

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)


def test_des_del_mes_pico_igual_al_de_antes():
    import des_referencia as D
    with open(D.REF, encoding="utf-8") as fh:
        viejo = json.load(fh)
    assert D.construir() == viejo


def test_programador_lee_la_receta_de_cada_unidad():
    from biopro_sim.operacion import BatchScheduler
    from biopro_sim.unidades import BatchFermentor, Grinder
    from biopro_sim.corrientes import Reaction, Stream
    from biopro_sim.termo import build_pineapple_registry
    reg = build_pineapple_registry()
    m = Grinder("P-102", "Trituradora", "200", capacity_kg_h=2000.0)
    m.run(Stream("S", "Pulpa", reg, {"Water": 900.0, "Cellulose": 100.0}), "S2", "Triturada")
    f = BatchFermentor("P-201", "Fermentador", "200", vessel_volume_m3=10.0)
    f.run(Stream("M", "Mosto", reg, {"Water": 4000.0, "Glucose": 400.0}),
          [Reaction("G", {"Glucose": 180.1559}, {"Ethanol": 92.1368, "CO2": 88.0191}, "Glucose", 0.95)],
          "B", "Vino", "V", "Venteo")
    eventos, cuello = BatchScheduler([m, f]).build_schedule({"P-201": ("P-102", 0.0)}, n_display_batches=2)
    hechos = [(e.op_name, round(e.end_h - e.start_h, 9)) for e in eventos if e.proc_id == "P-201" and e.batch_num == 1]
    assert hechos == [(o.name, round(o.duration_h, 9)) for o in f.receta()]


@pytest.fixture(scope="module")
def layout_ref():
    with open(os.path.join(RAIZ, "results", "v15", "layout_caso_base.json"), encoding="utf-8") as fh:
        return json.load(fh)


def test_especificacion_reproduce_el_plano_del_caso_base(layout_ref):
    from biopro_sim.cad import build
    with open(os.path.join(RAIZ, "results", "v15", "cifras_v15.json"), encoding="utf-8") as fh:
        db = json.load(fh)
    assert json.loads(json.dumps(build(db), ensure_ascii=False)) == layout_ref


def test_plano_desde_el_sistema(layout_ref):
    pytest.importorskip("pyscipopt")
    from biopro_sim import cad
    from biopro_sim.sistema import Configuracion, Sistema
    s = Sistema.desde_configuracion(Configuracion.caso_guardado())
    s.simular()
    nuevo = cad.desde_sistema(s)
    # same zones and equipment; positions and sizes identical, the MILP's 0.03 % gap only reaches printed totals
    assert [z["id"] for z in nuevo["zones"]] == [z["id"] for z in layout_ref["zones"]]
    assert [(e["id"], e.get("x", e.get("cx")), e.get("w", e.get("D"))) for e in nuevo["equipment"]] == \
           [(e["id"], e.get("x", e.get("cx")), e.get("w", e.get("D"))) for e in layout_ref["equipment"]]


def test_huellas_y_metricas(layout_ref):
    from biopro_sim import cad
    h = cad.huellas_por_unidad(layout_ref)
    milp = {"Frente", "Prensa", "Clarificación", "Bodega", "Secador", "Almacén de mosto", "Embotelladora",
            "Bodega cáscara", "Acetificador", "Caldera de corona", "Tanques vino", "Tanques vinagre",
            "Enzima cáscara"}
    assert milp <= set(h)
    assert len(h["Tanques vinagre"]) == 3 and h["Tanques vino"][0].largo_m == pytest.approx(4.4, abs=0.1)
    m = cad.metricas(layout_ref)
    assert m["lote_m2"] == 74 * 46 and m["n_equipos"] == 150 and m["n_zonas"] == 14
    assert 0 < m["huella_equipos_m2"] < m["zonas_m2"] <= m["lote_m2"]
