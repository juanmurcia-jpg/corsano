"""Regression suite for the layered migration of biopro_sim (phase 0 of the plan).

Every phase of the migration must pass this file unchanged. It pins the primary base case of the thesis
(bottled wine without Bag-in-Box, Law 1816 excise with Eq. 3.34 corrected, A_core.central_no_spec in
results/v15/cifras_v15.json) and the independent verification of PR #10:

  1. the parameter registry datos/parametros.csv is byte-for-byte the same;
  2. the TEA of the saved base-case solution gives NPV +3,436.3 MM COP and MIRR 11.82 %;
  3. the MILP with the base design fixed re-optimises the operation to the same flows, NPV and MIRR;
  4. the 8-parameter Monte Carlo (LHS, N = 1,000, seed 2026) gives P(NPV > 0) = 61.5 %;
  5. the purchase-cost reference that the main model hands to the verification is unchanged, and the
     independent verification gives the same numbers against its tolerances (±3 % mass, ±15 % energy),
     with the same three rows outside them that VERIFICACION.md explains (panela, heat demand, LPG);
  6. the datos.py coherence and stoichiometry checks pass;
  7. the unit library (components, streams, reactions, units, dynamic models) returns the same numbers on
     the mini flowsheet of tests/flujograma_referencia.py as before the migration.

Run from modelos_pina/:  python -m pytest -q tests
"""
import hashlib
import importlib
import json
import math
import os
import shutil
import sys

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
V15 = os.path.join(RAIZ, "v15_integracion")
RES = os.path.join(RAIZ, "results", "v15")
VERIF = os.path.join(RAIZ, "verificacion_independiente")

# figures the committee reviewed (cifras_v15.json, A_core.central_no_spec and T_tornado_caso_base)
NPV_MM = 3436.324065063356
MIRR_PCT = 11.820072693509399
FCI_MM = 21036.185498448634
P_NPV_POS = 0.615
SHA_PARAMETROS = "c1ece956a8dfe7a6a35a38e741775080189e70f0148d8687c6b011189c5adc26"
FLUJOS = ("fruta_t", "mosto_m3", "vino_total_m3", "vino_bot_m3", "vino_a_vinagre_m3", "botellas_clasico",
          "vinagre_granel_m3", "acido_kg", "jugo_cascara_vin_t", "corona_caldera_t", "harina_vendida_t",
          "enzima_kg", "elec_net_kWh", "heat_glp_MJ", "heat_boiler_MJ", "water_t", "gwp_net_t")


def _caso_guardado():
    with open(os.path.join(RES, "cifras_v15.json"), encoding="utf-8") as fh:
        return json.load(fh)["A_core"]["central_no_spec"]


def _cerca(a, b, rel=1e-9, abs_=1e-9):
    return math.isclose(float(a), float(b), rel_tol=rel, abs_tol=abs_)


def _comparar(nuevo, viejo, ruta="", rel=1e-9, ignorar=()):
    """Recursive numeric comparison; returns a list of differences."""
    dif = []
    if isinstance(viejo, dict):
        if set(nuevo) != set(viejo):
            dif.append(f"{ruta}: claves {sorted(set(nuevo) ^ set(viejo))}")
        for k in viejo:
            if k in ignorar or k not in nuevo:
                continue
            dif += _comparar(nuevo[k], viejo[k], f"{ruta}/{k}", rel, ignorar)
    elif isinstance(viejo, list):
        if len(nuevo) != len(viejo):
            return [f"{ruta}: largo {len(nuevo)} vs {len(viejo)}"]
        for i, (a, b) in enumerate(zip(nuevo, viejo)):
            dif += _comparar(a, b, f"{ruta}[{i}]", rel, ignorar)
    elif isinstance(viejo, bool) or viejo is None or isinstance(viejo, str):
        if nuevo != viejo:
            dif.append(f"{ruta}: {nuevo!r} vs {viejo!r}")
    elif isinstance(viejo, (int, float)):
        if not (isinstance(nuevo, (int, float)) and _cerca(nuevo, viejo, rel)):
            dif.append(f"{ruta}: {nuevo!r} vs {viejo!r}")
    return dif


# ----------------------------------------------------------------------------- 1. registry
def test_registro_de_parametros_sin_cambios():
    with open(os.path.join(RAIZ, "datos", "parametros.csv"), "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == SHA_PARAMETROS
    import datos as DT
    assert len(DT.registro()) == 210


# ----------------------------------------------------------------------------- 2-4. main model
@pytest.fixture(scope="module")
def mv():
    os.chdir(V15)
    return importlib.import_module("milp_v15")


def test_tea_del_caso_base_guardado(mv):
    ev = mv.evaluate_tea_v15(_caso_guardado())
    assert _cerca(ev["NPV_MM"], NPV_MM), ev["NPV_MM"]
    assert _cerca(ev["MIRR_pct"], MIRR_PCT), ev["MIRR_pct"]
    assert _cerca(ev["FCI_MM"], FCI_MM), ev["FCI_MM"]
    assert round(ev["NPV_MM"], 1) == 3436.3 and round(ev["MIRR_pct"], 2) == 11.82


@pytest.fixture(scope="module")
def milp_fijo(mv):
    pytest.importorskip("pyscipopt")
    rt = importlib.import_module("run_tornado_caso_base")
    return rt.solve({}, fixed=True)


def test_milp_con_diseno_fijo_reproduce_el_caso_base(milp_fijo):
    s, r = _caso_guardado(), milp_fijo
    assert r["sizes"] == s["sizes"] and r["turno3"] == s["turno3"]
    # the solver stops at a 0.1 % gap: flows and NPV agree to well inside that
    for k in FLUJOS:
        assert _cerca(r["products"][k], s["products"][k], rel=1e-3, abs_=1e-6), (k, r["products"][k], s["products"][k])
    assert abs(r["tea"]["NPV_MM"] - NPV_MM) < 1.0, r["tea"]["NPV_MM"]
    assert abs(r["tea"]["MIRR_pct"] - MIRR_PCT) < 0.01, r["tea"]["MIRR_pct"]
    assert _cerca(r["tea"]["FCI_MM"], FCI_MM, rel=1e-9)


def test_monte_carlo_p_vpn_positivo(milp_fijo):
    rt = importlib.import_module("run_tornado_caso_base")
    mc = rt.monte_carlo(milp_fijo["tea"]["case"], milp_fijo["products"]["enzima_kg"], extended=False)
    assert mc["P_pos"] == pytest.approx(P_NPV_POS, abs=0.0015), mc["P_pos"]
    assert mc["mean_MM"] == pytest.approx(1505.4, abs=2.0), mc["mean_MM"]


# ----------------------------------------------------------------------------- 5. independent verification
def test_referencia_para_la_verificacion_sin_cambios(mv, tmp_path):
    sys.path.insert(0, VERIF)
    try:
        er = importlib.import_module("extraer_referencia")
        er.SALIDA = str(tmp_path / "referencia.json")
        nuevo = json.loads(json.dumps(er.extraer(), default=float))
    finally:
        sys.path.remove(VERIF)
    with open(os.path.join(RES, "referencia_modelo_principal.json"), encoding="utf-8") as fh:
        viejo = json.load(fh)
    dif = _comparar(nuevo, viejo, rel=1e-9)
    assert not dif, "\n".join(dif[:20])


def test_verificacion_independiente_igual_y_dentro_de_tolerancias(tmp_path):
    shutil.copy(os.path.join(RES, "referencia_modelo_principal.json"), tmp_path)
    sys.path.insert(0, VERIF)
    try:
        vf = importlib.import_module("verificar")
        vf.RES = str(tmp_path)
        vf.AQUI = str(tmp_path)          # informe() writes VERIFICACION.md there
        nuevo = json.loads(json.dumps(vf.main(), default=float))
    finally:
        sys.path.remove(VERIF)
    with open(os.path.join(RES, "verificacion_independiente.json"), encoding="utf-8") as fh:
        viejo = json.load(fh)
    dif = _comparar(nuevo, viejo, rel=1e-9, ignorar=("fecha",))
    assert not dif, "\n".join(dif[:20])
    # the same rows as in PR #10 fall outside tolerance, for the reasons VERIFICACION.md explains
    fuera = sorted(f["variable"] for f in nuevo["balances"] if not f["dentro"])
    assert fuera == ["Demanda de calor (GJ/año)", "GLP (GJ/año)", "Panela (t/año)"], fuera


def test_verificacion_no_importa_el_modelo_principal():
    sys.path.insert(0, VERIF)
    try:
        ti = importlib.import_module("test_independencia")
        caso = ti.Independencia()
        caso.test_sin_importar_el_modelo_principal()
        caso.test_no_lee_resultados_salvo_la_referencia()
    finally:
        sys.path.remove(VERIF)


# ----------------------------------------------------------------------------- 6. registry coherence
def test_coherencia_del_registro_y_estequiometria():
    import datos as DT
    assert DT.check(verbose=False) == []


# ----------------------------------------------------------------------------- 7. unit library
def test_biblioteca_de_unidades_igual_a_la_referencia():
    import flujograma_referencia as FR
    with open(FR.REF, encoding="utf-8") as fh:
        viejo = json.load(fh)
    dif = _comparar(FR.construir(), viejo, rel=1e-9)
    assert not dif, "\n".join(dif[:20])
