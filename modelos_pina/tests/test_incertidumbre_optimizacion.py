"""Tests of the phase-6 layers: incertidumbre (one sampler for the v15 analyses) and optimizacion (design
optimisation on the system layer). Plan criterion: P(NPV > 0) of the base case stays at 61.5 %, and the
optimiser chooses the base-case design."""
import json
import math
import os

import numpy as np
import pytest
from scipy.stats import beta as beta_dist
from scipy.stats import qmc

from biopro_sim.incertidumbre import Modelo, Parametro

AQUI = os.path.dirname(os.path.abspath(__file__))


def _muestra_anterior(specs, n, seed):
    """The sampling block that run_tornado_caso_base.py and run_v15_campaign.py had before phase 6."""
    def pert(u, lo, mo, hi, lam=4.0):
        if hi <= lo:
            return np.full_like(u, lo)
        a = 1.0 + lam * (mo - lo) / (hi - lo)
        b = 1.0 + lam * (hi - mo) / (hi - lo)
        return lo + (hi - lo) * beta_dist.ppf(np.clip(u, 1e-6, 1 - 1e-6), a, b)
    U = qmc.LatinHypercube(d=len(specs), seed=seed).random(n=n)
    rng = np.random.default_rng(seed)
    z0 = rng.standard_normal(n)
    z1 = 0.45 * z0 + math.sqrt(1.0 - 0.45 ** 2) * rng.standard_normal(n)
    U[:, 0] = np.sort(U[:, 0])[np.argsort(np.argsort(z0))]
    U[:, 1] = np.sort(U[:, 1])[np.argsort(np.argsort(z1))]
    return np.column_stack([pert(U[:, j], lo, mo, hi) for j, (_, lo, mo, hi) in enumerate(specs)])


def test_el_muestreo_es_el_de_antes():
    import run_tornado_caso_base as rt
    for specs in (rt.AGG, rt.AGG + rt.MC_EXTRA):
        for n, seed in ((1000, 2026), (137, 7)):
            nuevo = Modelo(None, [Parametro(*s) for s in specs], correlacion_par=(0, 1, 0.45)).muestra(n, seed)
            assert np.array_equal(nuevo, _muestra_anterior(specs, n, seed))


def test_parametro_desde_el_registro():
    p = Parametro.desde_registro("precio_fruta_kg")
    assert (p.minimo, p.moda, p.maximo, p.distribucion) == (200.0, 400.0, 800.0, "PERT")
    x = p.ppf(np.linspace(0.01, 0.99, 50))
    assert x.min() >= 200.0 and x.max() <= 800.0


@pytest.fixture(scope="module")
def caso():
    pytest.importorskip("pyscipopt")
    import run_tornado_caso_base as rt
    r = rt.solve({}, fixed=True)
    return rt, r["tea"]["case"], r["products"]["enzima_kg"]


def test_monte_carlo_del_caso_base_igual_al_de_antes(caso):
    rt, case, brom = caso
    with open(os.path.join(AQUI, "referencia", "mc_caso_base.json"), encoding="utf-8") as fh:
        ref = json.load(fh)
    assert rt.monte_carlo(case, brom, extended=False) == ref["mc8"]
    assert rt.monte_carlo(case, brom, extended=True) == ref["mc12"]
    assert rt.monte_carlo(case, brom, extended=False, n_iter=200, seed=7) == ref["mc8_n200_s7"]
    assert ref["mc8"]["P_pos"] == 0.615


@pytest.mark.skipif(not os.environ.get("BIOPRO_LENTO"), reason="free-design MILP takes minutes; BIOPRO_LENTO=1")
def test_el_optimizador_elige_el_caso_base():
    from biopro_sim.optimizacion import diferencias_de_diseno, optimizar
    from biopro_sim.sistema import Configuracion
    conf = Configuracion.caso_guardado()
    elegida, res = optimizar(conf, limite_s=400.0)
    assert diferencias_de_diseno(conf, elegida) == {}
    assert abs(res.vpn_mm - 3436.3) < 5.0
