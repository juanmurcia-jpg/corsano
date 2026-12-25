"""Uncertainty model: parameters with ranges and distributions, one indicator, Latin-hypercube sampling with an
optional rank correlation between two parameters, and the summary statistics the thesis reports.

This is the one sampler of the v15 analyses: the tornado and Monte Carlo of the base case
(run_tornado_caso_base.py) and the campaign Monte Carlo (run_v15_campaign.py) both draw their samples here, with
the algorithm they used before (scipy LHS with the given seed; PERT by the beta quantile with lambda = 4 and
u clipped to [1e-6, 1 - 1e-6]; the two correlated columns re-ordered by the ranks of two normal vectors with
correlation rho drawn from numpy's default_rng(seed)).
"""
import math
from dataclasses import dataclass
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from scipy.stats import beta as _beta
from scipy.stats import qmc

from ..registro import parametro as _parametro_registro


def ppf_pert(u, lo: float, mo: float, hi: float, lam: float = 4.0):
    """Quantile of the Beta-PERT distribution on [lo, hi] with mode mo."""
    if hi <= lo:
        return np.full_like(np.asarray(u, dtype=float), lo)
    a = 1.0 + lam * (mo - lo) / (hi - lo)
    b = 1.0 + lam * (hi - mo) / (hi - lo)
    return lo + (hi - lo) * _beta.ppf(np.clip(u, 1e-6, 1 - 1e-6), a, b)


def ppf_triangular(u, lo: float, mo: float, hi: float):
    u = np.asarray(u, dtype=float)
    if hi <= lo:
        return np.full_like(u, lo)
    fc = (mo - lo) / (hi - lo)
    return np.where(u < fc, lo + np.sqrt(u * (hi - lo) * (mo - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mo)))


@dataclass(frozen=True)
class Parametro:
    nombre: str
    minimo: float
    moda: float
    maximo: float
    distribucion: str = "PERT"          # 'PERT', 'triangular' or 'uniforme'
    lam: float = 4.0

    def ppf(self, u):
        d = self.distribucion.lower()
        if d == "pert":
            return ppf_pert(u, self.minimo, self.moda, self.maximo, self.lam)
        if d == "triangular":
            return ppf_triangular(u, self.minimo, self.moda, self.maximo)
        if d == "uniforme":
            return self.minimo + (self.maximo - self.minimo) * np.asarray(u, dtype=float)
        raise ValueError(f"unknown distribution '{self.distribucion}'")

    @classmethod
    def desde_registro(cls, clave: str, nombre: Optional[str] = None) -> "Parametro":
        """Range and distribution of a registry parameter (no distribution in the registry: PERT)."""
        p = _parametro_registro(clave)
        d = {"triangular": "triangular", "PERT": "PERT"}.get(p.distribucion, "PERT")
        return cls(nombre or clave, p.minimo, p.moda, p.maximo, d)


class Modelo:
    """evaluador: callable({parameter name: value}) -> indicator value (e.g. NPV in MM COP)."""

    def __init__(self, evaluador: Callable[[Dict[str, float]], float], parametros: Sequence[Parametro],
                 correlacion_par: Optional[Tuple[int, int, float]] = None, indicador: str = "VPN_MM"):
        self.evaluador = evaluador
        self.parametros = list(parametros)
        self.correlacion_par = correlacion_par
        self.indicador = indicador
        self.X: Optional[np.ndarray] = None
        self.y: Optional[np.ndarray] = None

    @property
    def nombres(self) -> List[str]:
        return [p.nombre for p in self.parametros]

    def muestra(self, n: int, seed: int) -> np.ndarray:
        U = qmc.LatinHypercube(d=len(self.parametros), seed=seed).random(n=n)
        if self.correlacion_par is not None:
            i, j, rho = self.correlacion_par
            rng = np.random.default_rng(seed)
            z0 = rng.standard_normal(n)
            z1 = rho * z0 + math.sqrt(1.0 - rho ** 2) * rng.standard_normal(n)
            U[:, i] = np.sort(U[:, i])[np.argsort(np.argsort(z0))]
            U[:, j] = np.sort(U[:, j])[np.argsort(np.argsort(z1))]
        return np.column_stack([p.ppf(U[:, k]) for k, p in enumerate(self.parametros)])

    def evaluar(self, n: int = 1000, seed: int = 2026) -> Dict[str, object]:
        """Samples, evaluates and summarises (unconditional P > 0: every draw counts)."""
        X = self.muestra(n, seed)
        y = np.array([self.evaluador({self.parametros[j].nombre: X[k, j] for j in range(len(self.parametros))})
                      for k in range(n)])
        self.X, self.y = X, y
        srt = np.sort(y)
        rk = lambda a: np.argsort(np.argsort(a)).astype(float)
        return dict(n_iter=n, seed=seed, params=self.nombres,
                    mean_MM=round(float(y.mean()), 1), median_MM=round(float(np.median(y)), 1),
                    std_MM=round(float(y.std(ddof=1)), 1), P_pos=round(float((y > 0).mean()), 4),
                    P5_MM=round(float(np.percentile(y, 5)), 1), P95_MM=round(float(np.percentile(y, 95)), 1),
                    CVaR5_MM=round(float(srt[:max(1, int(0.05 * n))].mean()), 1),
                    spearman={self.parametros[j].nombre: round(float(np.corrcoef(rk(X[:, j]), rk(y))[0, 1]), 3)
                              for j in range(len(self.parametros))})
