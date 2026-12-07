from dataclasses import dataclass, replace
from typing import Dict, List, Optional, Tuple
import numpy as np
from scipy.stats import beta as beta_dist, norm, rankdata, spearmanr
from scipy.stats.qmc import LatinHypercube
from ..evaluation.tea import EquipmentCostItem, TEAParameters, build_escala_b_catalog, run_tea_analysis


@dataclass
class PertVariable:
    key: str
    label: str
    low: float
    mode: float
    high: float
    lam: float = 4.0      # Standard Beta-PERT shape weight (lambda = 4)


@dataclass
class MonteCarloScenarioResult:
    scenario_name: str
    fiscal_regime: str
    n_samples: int
    npv_samples_mm: np.ndarray
    ebitda_samples_mm: np.ndarray
    mean_npv_mm: float
    median_npv_mm: float
    std_npv_mm: float
    p5_npv_mm: float
    p10_npv_mm: float
    p90_npv_mm: float
    p95_npv_mm: float
    prob_npv_positive: float
    cvar_5_mm: float                          # Expected NPV in worst 5% tail
    spearman_rho: Dict[str, float]            # Marginal Spearman rank correlation with NPV
    prcc: Dict[str, float]                    # Partial Rank Correlation Coefficient (controls for Iman-Conover)
    variance_contrib_pct: Dict[str, float]    # Normalized PRCC^2 contribution to NPV variance
    sample_inputs: Dict[str, np.ndarray]


def _pert_ppf(u: np.ndarray, low: float, mode: float, high: float, lam: float = 4.0) -> np.ndarray:
    """Inverse CDF of Beta-PERT distribution (lambda=4) for LHS quantiles u in (0,1)."""
    if high <= low:
        return np.full_like(u, mode, dtype=float)
    alpha = 1.0 + lam * (mode - low) / (high - low)
    beta_p = 1.0 + lam * (high - mode) / (high - low)
    return low + (high - low) * beta_dist.ppf(np.clip(u, 1e-6, 1.0 - 1e-6), alpha, beta_p)


def _iman_conover_correlate(samples: np.ndarray, target_corr: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """
    Applies exact Iman-Conover (1982) rank correlation inducement to an (N, K) LHS matrix
    without altering the exact marginal Beta-PERT distributions of each column.
    """
    n, k = samples.shape
    # 1. Generate normal scores matrix with exact van der Waerden ranks
    ranks = np.column_stack([rng.permutation(n) + 1 for _ in range(k)])
    R_mat = norm.ppf(ranks / (n + 1.0))

    # 2. Cholesky decomposition of target correlation C and sample correlation T
    P = np.linalg.cholesky(target_corr)
    T = np.corrcoef(R_mat, rowvar=False)
    Q = np.linalg.cholesky(T)

    # 3. Transform R* = R * (Q^-1)^T * P^T
    R_star = R_mat @ np.linalg.inv(Q).T @ P.T

    # 4. Re-order each marginal column of 'samples' to match ranks of R_star
    out = np.empty_like(samples)
    for j in range(k):
        sorted_col = np.sort(samples[:, j])
        order = np.argsort(R_star[:, j])
        out[order, j] = sorted_col
    return out


def default_pert_variables(p0: TEAParameters) -> Tuple[List[PertVariable], np.ndarray]:
    """
    10 uncertain economic/technical variables with Beta-PERT (lambda=4) ranges from
    Appendix B + physically grounded Iman-Conover rank correlation matrix:
      - Fruit cost & product prices co-move modestly (+0.35 inflation/regional market pass-through)
      - Diesel & LPG ZNI tariffs co-move (+0.55 hydrocarbon shock)
      - FCI & glass bottle packaging co-move (+0.30 import/FX/freight shock in Chocó)
    """
    vars_list = [
        PertVariable("wine_pvp_bottle_cop",           "Precio PVP botella vino",     10000.0, p0.wine_pvp_bottle_cop,           25000.0),
        PertVariable("bottle_pack_cop",               "Empaque botella vidrio",       1600.0, p0.bottle_pack_cop,                3500.0),
        PertVariable("fci_multiplier",                "Capital FCI (±30%)",             0.70, 1.00,                                1.30),
        PertVariable("fruit_price_cop_kg",            "Costo fruta rechazo",           200.0, p0.fruit_price_cop_kg,              800.0),
        PertVariable("flour_price_cop_kg",            "Precio harina de fibra",       6000.0, p0.flour_price_cop_kg,            20000.0),
        PertVariable("vinegar_price_cop_l",           "Precio vinagre 5%",            1500.0, p0.vinegar_price_cop_l,            4000.0),
        PertVariable("bromelain_active_price_cop_kg", "Precio bromelina activa",    120000.0, p0.bromelain_active_price_cop_kg, 600000.0),
        PertVariable("fraction_sold",                 "Fracción producción vendida",    0.80, p0.fraction_sold,                    1.00),
        PertVariable("elec_price_cop_kwh",            "Tarifa diésel ZNI",            1000.0, p0.elec_price_cop_kwh,             2000.0),
        PertVariable("lpg_price_cop_mj",              "Tarifa GLP respaldo",           110.0, p0.lpg_price_cop_mj,                220.0),
    ]
    k = len(vars_list)
    corr = np.eye(k)
    idx = {v.key: i for i, v in enumerate(vars_list)}
    pairs = [
        ("elec_price_cop_kwh", "lpg_price_cop_mj", 0.55),
        ("fci_multiplier", "bottle_pack_cop", 0.30),
        ("fruit_price_cop_kg", "wine_pvp_bottle_cop", 0.30),
        ("fruit_price_cop_kg", "flour_price_cop_kg", 0.25),
        ("fruit_price_cop_kg", "vinegar_price_cop_l", 0.25),
        ("wine_pvp_bottle_cop", "vinegar_price_cop_l", 0.30),
    ]
    for a, b, rho in pairs:
        i, j = idx[a], idx[b]
        corr[i, j] = corr[j, i] = rho
    return vars_list, corr


def run_monte_carlo_lhs(
    sim_res: Dict,
    base_params: Optional[TEAParameters] = None,
    base_catalog: Optional[List[EquipmentCostItem]] = None,
    scenario_name: str = "Base Escala B (Ley 1816)",
    fiscal_regime: str = "ley_1816",
    wine_bottled_share: float = 1.0,
    n_samples: int = 1000,
    seed: int = 2026,
    pert_vars: Optional[List[PertVariable]] = None,
    corr_matrix: Optional[np.ndarray] = None,
) -> MonteCarloScenarioResult:
    """
    Correlated Latin Hypercube Sampling (LHS) Monte Carlo simulation with Beta-PERT
    marginals and Iman-Conover rank correlation over the verified biopro_sim v3.1 balance.
    """
    p0 = base_params or TEAParameters()
    c0 = base_catalog or build_escala_b_catalog()
    if pert_vars is None or corr_matrix is None:
        pert_vars, corr_matrix = default_pert_variables(p0)

    k = len(pert_vars)
    rng = np.random.default_rng(seed)
    sampler = LatinHypercube(d=k, seed=seed)
    u_lhs = sampler.random(n=n_samples)

    raw_samples = np.empty((n_samples, k), dtype=float)
    for j, pv in enumerate(pert_vars):
        raw_samples[:, j] = _pert_ppf(u_lhs[:, j], pv.low, pv.mode, pv.high, pv.lam)

    corr_samples = _iman_conover_correlate(raw_samples, corr_matrix, rng)

    npvs = np.empty(n_samples, dtype=float)
    ebitdas = np.empty(n_samples, dtype=float)

    for i in range(n_samples):
        kw = {}
        fci_mult = 1.0
        for j, pv in enumerate(pert_vars):
            if pv.key == "fci_multiplier":
                fci_mult = float(corr_samples[i, j])
            else:
                kw[pv.key] = float(corr_samples[i, j])
        p_i = replace(p0, **kw)
        c_i = [replace(it, pec_mm_cop=it.pec_mm_cop * fci_mult) for it in c0]
        res_i = run_tea_analysis(
            sim_res, p_i, c_i,
            scenario_name="MC", fiscal_regime=fiscal_regime, wine_bottled_share=wine_bottled_share
        )
        npvs[i] = res_i.npv_mm_cop
        ebitdas[i] = res_i.ebitda_mm_cop

    # Summary statistics & risk metrics
    p5, p10, p50, p90, p95 = np.percentile(npvs, [5, 10, 50, 90, 95])
    tail_5 = npvs[npvs <= p5]
    cvar_5 = float(np.mean(tail_5)) if len(tail_5) > 0 else float(p5)
    prob_pos = float(np.mean(npvs > 0.0))

    # Marginal Spearman rank correlation + Exact Partial Rank Correlation Coefficient (PRCC)
    # PRCC removes confounding from Iman-Conover input correlations so costs stay negative and prices positive!
    rhos: Dict[str, float] = {}
    for j, pv in enumerate(pert_vars):
        rho_val, _ = spearmanr(corr_samples[:, j], npvs)
        rhos[pv.label] = float(rho_val) if not np.isnan(rho_val) else 0.0

    # Compute exact PRCC via precision matrix of ranked [X, Y]
    ranked_all = np.column_stack([rankdata(corr_samples[:, j]) for j in range(k)] + [rankdata(npvs)])
    C_rank = np.corrcoef(ranked_all, rowvar=False)
    P_inv = np.linalg.pinv(C_rank)
    prccs: Dict[str, float] = {}
    for j, pv in enumerate(pert_vars):
        denom = np.sqrt(max(1e-12, P_inv[j, j] * P_inv[k, k]))
        prccs[pv.label] = float(-P_inv[j, k] / denom)

    prcc_sq_sum = sum(v ** 2 for v in prccs.values())
    contrib = {lbl: (v ** 2 / prcc_sq_sum * 100.0) if prcc_sq_sum > 0 else 0.0 for lbl, v in prccs.items()}

    sample_dict = {pv.key: corr_samples[:, j] for j, pv in enumerate(pert_vars)}

    return MonteCarloScenarioResult(
        scenario_name=scenario_name,
        fiscal_regime=fiscal_regime,
        n_samples=n_samples,
        npv_samples_mm=npvs,
        ebitda_samples_mm=ebitdas,
        mean_npv_mm=float(np.mean(npvs)),
        median_npv_mm=float(p50),
        std_npv_mm=float(np.std(npvs, ddof=1)),
        p5_npv_mm=float(p5),
        p10_npv_mm=float(p10),
        p90_npv_mm=float(p90),
        p95_npv_mm=float(p95),
        prob_npv_positive=prob_pos,
        cvar_5_mm=cvar_5,
        spearman_rho=rhos,
        prcc=prccs,
        variance_contrib_pct=contrib,
        sample_inputs=sample_dict,
    )
