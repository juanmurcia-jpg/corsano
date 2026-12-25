from dataclasses import dataclass, replace
from itertools import combinations
from typing import Callable, Dict, List, Tuple
import numpy as np

from ..fenomenos.acetification_ode import AcetificationODEParams, solve_acetification_ode
from ..fenomenos.membrane_fouling import MembraneFoulingParams, UF2_10KDA_DEFAULTS, solve_membrane_fouling_ode
from ..fenomenos.microfiltration_ode import MicrofiltrationODEParams, MF_MUST_02UM_DEFAULTS, solve_microfiltration_ode


@dataclass
class CollinearityAuditResult:
    unit_id: str
    model_name: str
    param_names: List[str]
    delta_msqr: Dict[str, float]             # Overall normalized sensitivity importance (Brun delta_msqr)
    full_subset_gamma: float                 # Collinearity index gamma_K for ALL parameters jointly
    identifiable_max_k: int                  # Largest subset size K with gamma_K <= 15.0
    best_identifiable_subset: List[str]
    best_subset_gamma: float
    worst_pair: Tuple[str, str]
    worst_pair_gamma: float
    experimental_doe_recommendation: str


def _compute_brun_metrics(
    param_names: List[str],
    theta0: np.ndarray,
    eval_fn: Callable[[np.ndarray], np.ndarray],
    rel_step: float = 0.02,
    gamma_threshold: float = 15.0,
) -> Tuple[Dict[str, float], float, int, List[str], float, Tuple[str, str], float]:
    """
    Computes dimensionless local sensitivity matrix S_ij = (theta_j / scale_i) * dy_i/dtheta_j,
    Brun sensitivity importance delta_msqr, and collinearity index gamma_K = 1 / sqrt(lambda_min(S_tilde^T S_tilde)).
    """
    y0 = eval_fn(theta0)
    m = len(y0)
    p = len(theta0)
    scales = np.maximum(np.abs(y0), 1e-3 * np.max(np.abs(y0)) + 1e-9)

    S = np.zeros((m, p), dtype=float)
    for j in range(p):
        h = max(abs(theta0[j]) * rel_step, 1e-9)
        t_plus = theta0.copy(); t_plus[j] += h
        t_minus = theta0.copy(); t_minus[j] = max(1e-12, theta0[j] - h)
        yp = eval_fn(t_plus)
        ym = eval_fn(t_minus)
        dy_dth = (yp - ym) / (t_plus[j] - t_minus[j])
        S[:, j] = dy_dth * (theta0[j] / scales)

    # Normalized sensitivity importance delta_msqr
    col_norms = np.linalg.norm(S, axis=0)
    delta_msqr = {param_names[j]: float(col_norms[j] / np.sqrt(m)) for j in range(p)}

    # Normalized columns S_tilde (guard: insensitive params with delta_msqr < 1e-3 are unidentifiable!)
    S_tilde = np.zeros_like(S)
    for j in range(p):
        if delta_msqr[param_names[j]] >= 1e-3 and col_norms[j] > 1e-12:
            S_tilde[:, j] = S[:, j] / col_norms[j]

    def _gamma_for_indices(idxs: Tuple[int, ...]) -> float:
        for i in idxs:
            if delta_msqr[param_names[i]] < 1e-3:
                return 1e6  # Practically unidentifiable (zero local sensitivity)
        sub = S_tilde[:, list(idxs)]
        gram = sub.T @ sub
        eigs = np.linalg.eigvalsh(gram)
        lmin = float(max(eigs[0], 1e-12))
        return float(1.0 / np.sqrt(lmin))

    full_gamma = _gamma_for_indices(tuple(range(p)))

    # Worst pairwise collinearity
    worst_pair = (param_names[0], param_names[1])
    worst_pair_g = 0.0
    for i, j in combinations(range(p), 2):
        g = _gamma_for_indices((i, j))
        if g > worst_pair_g:
            worst_pair_g = g
            worst_pair = (param_names[i], param_names[j])

    # Largest identifiable subset (gamma_K <= threshold) with highest total sensitivity
    best_k = 1
    best_sub = [max(delta_msqr, key=delta_msqr.get)]
    best_g = 1.0
    for k in range(2, p + 1):
        cand_best_score = -1.0
        cand_sub = None
        cand_g = 999.0
        for idxs in combinations(range(p), k):
            g = _gamma_for_indices(idxs)
            if g <= gamma_threshold:
                score = sum(delta_msqr[param_names[i]] for i in idxs)
                if score > cand_best_score:
                    cand_best_score = score
                    cand_sub = [param_names[i] for i in idxs]
                    cand_g = g
        if cand_sub is not None:
            best_k = k
            best_sub = cand_sub
            best_g = cand_g

    return delta_msqr, full_gamma, best_k, best_sub, best_g, worst_pair, worst_pair_g


def run_practical_identifiability_audit() -> List[CollinearityAuditResult]:
    """
    Reviewer 2 Major Fix #1: Practical identifiability & Brun collinearity audit (gamma_K)
    for P-404 (6-EDO Acetifier), P-204 (4-Resistance MF), and P-305 (UF-2 Fouling).
    """
    results: List[CollinearityAuditResult] = []

    # 1. P-404 Submerged Acetifier 6-EDO (measured outputs: E(t), A(t), O(t) at 10 sampling times)
    p404_names = ["qE_max", "KE_gL", "Yx_e", "kLa_h", "kd_anox"]
    p404_base = AcetificationODEParams()
    th404 = np.array([p404_base.qE_max, p404_base.KE_gL, p404_base.Yx_e, p404_base.kLa_h, p404_base.kd_anox])
    t_obs_404 = np.linspace(2.0, 20.0, 10)

    def eval_p404(th):
        pp = replace(p404_base, qE_max=th[0], KE_gL=th[1], Yx_e=th[2], kLa_h=th[3], kd_anox=th[4])
        sol = solve_acetification_ode(E0_gL=34.4, A0_gL=14.9, working_volume_m3=4.8, params=pp, outage_duration_s=0.0, t_max_h=28.0)
        e_s = np.interp(t_obs_404, sol.t_h, sol.E_gL)
        a_s = np.interp(t_obs_404, sol.t_h, sol.A_gL)
        o_s = np.interp(t_obs_404, sol.t_h, sol.O_mgL)
        return np.concatenate([e_s, a_s, o_s])

    dm, fg, bk, bs, bg, wp, wg = _compute_brun_metrics(p404_names, th404, eval_p404)
    results.append(CollinearityAuditResult(
        unit_id="P-404", model_name="Acetificador Sumergido 6-EDO",
        param_names=p404_names, delta_msqr=dm, full_subset_gamma=fg,
        identifiable_max_k=bk, best_identifiable_subset=bs, best_subset_gamma=bg,
        worst_pair=wp, worst_pair_gamma=wg,
        experimental_doe_recommendation=(
            "Medir E(t), A(t) y OD(t) en ciclo normal identifica qE_max, Yx_e y kLa; "
            "kd_anox tiene sensibilidad nula sin hipoxia y exige un ensayo dedicado de corte de aire controlado (15–45 s)."
        ),
    ))

    # 2. P-204 Must MF 0.2 um 4-Resistance Model (single-CFV batch flux J(t) at 12 times)
    p204_names = ["Rm", "alpha0_cake", "k_shear", "k_ex_irrev", "k_in_pore", "R_in_max"]
    p204_base = MF_MUST_02UM_DEFAULTS
    th204 = np.array([p204_base.Rm, p204_base.alpha0_cake, p204_base.k_shear, p204_base.k_ex_irrev, p204_base.k_in_pore, p204_base.R_in_max])
    t_obs_204 = np.linspace(0.25, 4.5, 12)

    def eval_p204(th):
        pp = replace(p204_base, Rm=th[0], alpha0_cake=th[1], k_shear=th[2], k_ex_irrev=th[3], k_in_pore=th[4], R_in_max=th[5])
        sol = solve_microfiltration_ode(7696.0, 35.0, 20.0, 1.0, 6.4, 0.50, params=pp)
        return np.interp(t_obs_204, sol.t_h, sol.J_lmh)

    dm, fg, bk, bs, bg, wp, wg = _compute_brun_metrics(p204_names, th204, eval_p204)
    results.append(CollinearityAuditResult(
        unit_id="P-204", model_name="MF 0,2 µm Mosto (4 Resistencias)",
        param_names=p204_names, delta_msqr=dm, full_subset_gamma=fg,
        identifiable_max_k=bk, best_identifiable_subset=bs, best_subset_gamma=bg,
        worst_pair=wp, worst_pair_gamma=wg,
        experimental_doe_recommendation=(
            "Una sola corrida de flujo J(t) es altamente colineal. Se requiere protocolo de 3 pasos de Laorko: "
            "(1) flujo de agua limpia (fija Rm), (2) barrido a 2–3 CFV (separa alpha0 de k_shear), y "
            "(3) lavado con agua + CIP NaOH/NaOCl (separa Rrf, Rif-ex y Rif-in)."
        ),
    ))

    # 3. P-305 UF-2 10 kDa Fouling Model (batch flux J(t) at 12 times)
    p305_names = ["Rm", "alpha_cake", "k_shear", "beta_irrev"]
    p305_base = UF2_10KDA_DEFAULTS
    th305 = np.array([p305_base.Rm, p305_base.alpha_cake, p305_base.k_shear, p305_base.beta_irrev])
    t_obs_305 = np.linspace(0.25, 5.5, 12)

    def eval_p305(th):
        pp = replace(p305_base, Rm=th[0], alpha_cake=th[1], k_shear=th[2], beta_irrev=th[3])
        sol = solve_membrane_fouling_ode(4104.0, 35.0, 10.0, 1.8, 12.2, 0.96, params=pp)
        return np.interp(t_obs_305, sol.t_h, sol.J_lmh)

    dm, fg, bk, bs, bg, wp, wg = _compute_brun_metrics(p305_names, th305, eval_p305)
    results.append(CollinearityAuditResult(
        unit_id="P-305", model_name="UF-2 Cerámica 10 kDa (Fouling)",
        param_names=p305_names, delta_msqr=dm, full_subset_gamma=fg,
        identifiable_max_k=bk, best_identifiable_subset=bs, best_subset_gamma=bg,
        worst_pair=wp, worst_pair_gamma=wg,
        experimental_doe_recommendation=(
            "Medir permeabilidad de agua limpia pre-lote (fija Rm) y post-lavado con agua (fija beta_irrev), "
            "reduciendo el ajuste dinámico en línea únicamente a (alpha_cake, k_shear) con gamma < 5."
        ),
    ))

    return results
