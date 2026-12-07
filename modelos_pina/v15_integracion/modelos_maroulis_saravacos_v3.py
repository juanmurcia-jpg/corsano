"""
modelos_maroulis_saravacos_biorrefineria_v3.py
==============================================
Suite modular y validada de los Modelos 1 al 11 para diseno conceptual,
evaluacion tecnico-economica (TEA), optimizacion estructural, analisis de riesgo
Monte Carlo (LHS) y umbrales de escala de biorrefinerias agroindustriales en cascada.

Fuentes bibliograficas validadas:
  - Maroulis, Z. B., & Saravacos, G. D. (2008). Food Plant Economics. CRC Press.
  - Maroulis, Z. B., & Saravacos, G. D. (2003). Food Process Design. Marcel Dekker.
  - Lo, Y.-M., Yang, S.-T., & Min, D. B. (1996). Journal of Membrane Science, 117, 237-249.
  - Lo, Y.-M., Yang, S.-T., & Min, D. B. (1997). Journal of Food Engineering, 31, 219-236.
  - Synder Filtration (LX MAX PES 300 kDa, aplicacion Xanthan Gum Concentration).
  - Reingenieria de Acido Citrico: BMED (BP-C-BP), Extraccion Reactiva TOA (Wang et al., 2020)
    y SSF + SMB sobre residuos de pina (conflicto energetico con gasificacion CHP).

Modelos incluidos:
  M1.  Costos de servicios industriales (utilities) y escalamiento de equipos (Guthrie)
  M2.  TEA integral de planta frutal en cascada (Naranja + aceite + cascara seca)
  M3.  Optimizacion de extraccion liquido-liquido (recuperacion de solutos)
  M4.  Diseno detallado y optimizacion TAC de intercambiador de coraza y tubos
  M5.  Cinetica termica: esterilidad comercial vs. retencion de enzimas y nutrientes
  M6.  TEA de planta de vino con microfiltracion esteril (sin SO2)
  M7.  Diseno de ultrafiltracion / microfiltracion en fibra hueca (Cheryan)
  M8.  Diseno de osmosis inversa (RO) con polarizacion de concentracion (Sourirajan)
  M9.  Diseno y optimizacion de destilacion de etanol (metodo FUG + vapor vivo)
  M10. UF reologica de caldo de goma xantana (Lo, Yang & Min 1996/1997 + Synder LX MAX)
  M11. Reingenieria topologica de acido citrico (C0 Cal, C1 TOA, C2 BMED Liq 50%, C3a/C3b SSF+SMB)

Modulos de integracion de biorrefineria de pina (Bajo Atrato, Choco):
  - eval_pineapple_superstructure : Optimizacion estructural (E0, E1, E2, E2b, E2c)
  - run_montecarlo_lhs            : Simulacion estocastica LHS (N=1,000) + Spearman
  - eval_bioproduct_scale_module  : Evaluacion marginal por escala (Xantana T0-T3 y Citrico)
  - find_min_scale_threshold      : Umbral minimo F_min (t/h pina) para NPV_modulo = 0
  - eval_citric_topology          : Evaluacion detallada de topologias de acido citrico (C0-C3b)
  - find_citric_min_scale_threshold: Umbral minimo F_min (t/h pina) para acido citrico (C0-C3b)
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.optimize import brentq, minimize_scalar
from scipy.stats import qmc, spearmanr, triang

# Constantes globales
MACRS_7Y = np.array([0.1429, 0.2449, 0.1749, 0.1249, 0.0893, 0.0892, 0.0893, 0.0446])
CEPCI_1997, CEPCI_2005, CEPCI_2026 = 387.0, 457.0, 800.0
F_I_05_26 = CEPCI_2026 / CEPCI_2005  # 1.7505
F_I_97_26 = CEPCI_2026 / CEPCI_1997  # 2.0672

# Datos reologicos digitalizados de Lo, Yang & Min (1997), Fig. 5 (K en Pa*s^n, n adim.)
XANTHAN_C_PTS = np.array([0.0, 9.0, 18.0, 27.0, 36.0, 52.0, 87.0, 103.0, 134.0, 150.0])
XANTHAN_K_PA  = np.array([0.01, 22.0, 125.0, 360.0, 750.0, 1100.0, 1450.0, 1550.0, 1650.0, 1700.0]) * 0.1
XANTHAN_N_PTS = np.array([1.00, 0.28, 0.20, 0.15, 0.12, 0.12, 0.11, 0.11, 0.11, 0.11])

# Geometria cartucho de referencia Lo et al. (1996, 1997): Koch 0720199 PS 500 kDa
LO_R0_M = 2.69e-3 / 2.0
LO_L_M = 0.40
LO_M_FIBERS = 18
LO_A_CART_M2 = 0.065

# Azucares fermentables en 100% del permeado UF por tonelada de pina entera [SUPUESTO]
SUGAR_KG_PER_T_PINEAPPLE = 0.45 * 0.50 * 0.96 * 1000.0 * 0.08  # 17.28 kg/t pina


def capital_recovery_factor(i: float, n_years: float) -> float:
    """Factor de recuperacion de capital CRF(i, N) (Eq. 4.22 FPE)."""
    if i == 0.0:
        return 1.0 / n_years
    return i / (1.0 - (1.0 + i) ** (-n_years))


# ==============================================================================
# MODELO 1: SERVICIOS INDUSTRIALES (UTILITIES) Y ESCALAMIENTO GUTHRIE
# ==============================================================================
def utilities_cost_model(
    Cb: float = 67.0,
    eta_e: float = 0.804,
    eta_b: float = 0.90,
    eta_r: float = 0.25,
    T_w_C: float = 25.0,
    dT_min: float = 5.0,
    c_pr: float = 0.100,
) -> dict[str, float]:
    """Estima costos unitarios de utilities ($/kWh) a partir del precio del crudo Cb ($/bbl)."""
    Cf = 8.37e-4 * Cb + 1.23e-2
    Cg = 0.652 * Cf - 0.009
    Ce = 0.425 * Cf + 0.076
    Ce_self = Cf / eta_e
    Cs_ref = Cf / eta_b
    Cs_P = {P: (0.20 * np.log(P) + 0.25) * Cs_ref for P in (40, 10, 5, 1)}
    Cw = c_pr * Ce
    Cr_T = {}
    for T_r_C in (5, -20, -50):
        Te = (T_r_C - dT_min) + 273.15
        Tc = (T_w_C + dT_min) + 273.15
        cop = Te / (Tc - Te)
        Cr_T[T_r_C] = (1.0 / (eta_r * cop)) * Ce + (1.0 + 1.0 / (eta_r * cop)) * Cw
    return {
        "Cb": Cb, "Cf": Cf, "Cg": Cg, "Ce": Ce, "Ce_self": Ce_self,
        "Cs_40bar": Cs_P[40], "Cs_10bar": Cs_P[10], "Cs_5bar": Cs_P[5], "Cs_1bar": Cs_P[1],
        "Cw": Cw, "Cr_5C": Cr_T[5], "Cr_m20C": Cr_T[-20], "Cr_m50C": Cr_T[-50],
    }


def equipment_cost_guthrie(
    C0: float, A: float, A0: float, n: float,
    material_ratio: float = 1.0, eps_mat: float = 0.5,
    P_bar: float = 1.0, cep_target: float = 400.0, cep_base: float = 400.0,
) -> float:
    """Costo de equipo escalado por Guthrie corregido por inflacion, material y presion (Eq. 5-2 FPE)."""
    f_I = cep_target / cep_base
    f_M = 1.0 if material_ratio == 1.0 else eps_mat * material_ratio
    f_P = np.exp((P_bar - 1.0) / 75.0)
    return float(f_I * f_M * f_P * C0 * (A / A0) ** n)


def _run_dcf_macrs(
    C_F: float, C_T: float, P_G: float,
    tax_rate: float = 0.35, ntp: int = 1,
    leverage: float = 0.50, i_L: float = 0.05, N_L: int = 15,
    i_disc: float = 0.07, N_life: int = 27,
) -> dict:
    """Motor comun de flujo de caja descontado con MACRS 7 anos y servicio de deuda (FPE Cap. 4)."""
    C_L = leverage * C_T
    C_O = (1.0 - leverage) * C_T
    b = capital_recovery_factor(i_L, N_L) if (N_L > 0 and C_L > 0) else 0.0

    ccf, npv = -C_O, -C_O
    cfs = [-C_O]
    rows = []

    for n in range(1, N_life + 1):
        d_n = MACRS_7Y[n - 1] if n <= len(MACRS_7Y) else 0.0
        if n <= N_L and C_L > 0:
            L_prev = (1.0 - (1.0 + i_L) ** ((n - 1) - N_L)) / (1.0 - (1.0 + i_L) ** (-N_L))
            int_n = i_L * L_prev * C_L
            loan_n = b * C_L
        else:
            int_n, loan_n = 0.0, 0.0

        P_Tn = P_G - d_n * C_F - int_n
        T_Xn = tax_rate * P_Tn if ntp == 1 else max(0.0, tax_rate * P_Tn)
        P_n = P_G - T_Xn - loan_n
        ccf += P_n
        npv += P_n / ((1.0 + i_disc) ** n)
        cfs.append(P_n)
        rows.append({
            "Year": n, "GrossProfit": P_G, "Depreciation": d_n * C_F,
            "Interest": int_n, "TaxableIncome": P_Tn, "Tax": T_Xn,
            "LoanPayment": loan_n, "NetCashFlow": P_n, "CCF": ccf, "NPV_cum": npv,
        })

    df_cf = pd.DataFrame(rows)
    CRR = npv / C_O if C_O > 0 else np.nan
    try:
        IRR = brentq(
            lambda r: -C_O + sum(cfs[k] / ((1.0 + r) ** k) for k in range(1, N_life + 1)),
            -0.8, 5.0,
        )
    except ValueError:
        IRR = np.nan

    def _payback(series_vals: np.ndarray) -> float:
        vals = np.concatenate(([-C_O], series_vals))
        idx = np.where(vals >= 0.0)[0]
        if len(idx) == 0:
            return np.nan
        k = int(idx[0])
        if k == 0:
            return 0.0
        return (k - 1) + (0.0 - vals[k - 1]) / (vals[k] - vals[k - 1])

    return {
        "C_O": C_O, "C_L": C_L, "NPV": npv, "CRR": CRR, "IRR": IRR,
        "SPB": _payback(df_cf["CCF"].to_numpy()),
        "DPB": _payback(df_cf["NPV_cum"].to_numpy()),
        "df_cf": df_cf,
    }


# ==============================================================================
# MODELO 2: TEA INTEGRAL DE PLANTA FRUTAL EN CASCADA (NARANJA + SUBPRODUCTOS)
# ==============================================================================
def evaluate_cascade_fruit_plant_tea(
    PR: float = 1.00, wpy: float = 16.0, dpw: float = 5.0, spd: float = 2.0, hps: float = 8.0,
    C_eq: float = 1.62, f_L: float = 3.00, f_W: float = 0.25,
    f_raw: float = 10.85, kg_per_pack: float = 230.0, f_water: float = 1.93,
    f_elec: float = 0.12, f_steam: float = 3.18, f_cw: float = 3.33,
    f_refrig: float = 0.00, f_fuel: float = 3.15, f_waste: float = 10.85,
    manpower_h_per_t: float = 15.0, Cp_prod: float = 3.60, Cr_raw: float = 0.12,
    Cg_pack: float = 20.00, Cb: float = 67.0, Cw_unit: float = 0.50, Cj_unit: float = 5.00,
    CL_rate: float = 15.0, f_Lab: float = 2.50, f_MF: float = 0.10, f_Over: float = 0.05,
    off_grid: bool = False, tax_rate: float = 0.35, ntp: int = 1,
    leverage: float = 0.50, i_L: float = 0.05, N_L: int = 15, i_disc: float = 0.07, N_life: int = 27,
) -> dict:
    """Evaluacion TEA completa de planta frutal multiproducto en cascada (FPE Cap. 7 Sec. II)."""
    ty = wpy * dpw * spd * hps
    APR = PR * ty
    util = utilities_cost_model(Cb=Cb)
    Ce_u = util["Ce_self"] if off_grid else util["Ce"]

    C_F = f_L * C_eq
    C_W = f_W * C_F
    C_T = C_F + C_W

    S = (APR * 1000.0 * Cp_prod) / 1e6
    C_mat = (APR * f_raw * 1000.0 * Cr_raw) / 1e6
    C_pack = ((APR * 1000.0 / kg_per_pack) * Cg_pack) / 1e6
    C_util = (
        APR * f_water * Cw_unit
        + APR * 1000.0 * (f_elec * Ce_u + f_steam * util["Cs_40bar"] + f_cw * util["Cw"]
                          + f_refrig * util["Cr_m20C"] + f_fuel * util["Cf"])
    ) / 1e6
    C_wst = (APR * f_waste * Cj_unit) / 1e6
    C_lab = (ty * (manpower_h_per_t * PR) * CL_rate * f_Lab) / 1e6

    C_mv = C_mat + C_pack + C_util + C_wst + C_lab
    C_mf = f_MF * C_F
    C_over = f_Over * S
    C_M = C_mv + C_mf + C_over

    e_crf = capital_recovery_factor(i_disc, N_life)
    CapCharge = e_crf * C_T
    TAC = C_M + CapCharge
    P_G = S - C_M
    dcf = _run_dcf_macrs(C_F, C_T, P_G, tax_rate, ntp, leverage, i_L, N_L, i_disc, N_life)
    return {
        "ty": ty, "APR": APR, "C_F": C_F, "C_W": C_W, "C_T": C_T,
        "S": S, "C_mat": C_mat, "C_pack": C_pack, "C_util": C_util,
        "C_wst": C_wst, "C_lab": C_lab, "C_mv": C_mv, "C_mf": C_mf,
        "C_over": C_over, "C_M": C_M, "CapCharge": CapCharge, "TAC": TAC, "P_G": P_G, **dcf,
    }


# ==============================================================================
# MODELO 3: OPTIMIZACION DE EXTRACCION LIQUIDO-LIQUIDO
# ==============================================================================
def optimize_ll_extraction(
    W: float = 1.0, Xo: float = 1.0, Yo: float = 0.0,
    m: float = 4.0, Cs: float = 1.0, Cp: float = 1.0,
) -> dict[str, float]:
    """Maximiza el beneficio economico P ($/s) en extraccion liquido-liquido (FPD Cap. 3)."""
    def eval_point(X: float) -> tuple[float, float, float]:
        Y = m * X
        S = W * (Xo - X) / (Y - Yo)
        P = Y * S * Cp - S * Cs
        return S, Y, P

    res = minimize_scalar(lambda x: -eval_point(x)[2], bounds=(1e-6, Xo - 1e-6), method="bounded")
    X_opt = float(res.x)
    S_opt, Y_opt, P_opt = eval_point(X_opt)
    X_analytical = float(np.sqrt((Cs * Xo) / (m * Cp))) if Yo == 0.0 else np.nan
    return {
        "X_opt": X_opt, "X_analytical": X_analytical, "S_opt": float(S_opt),
        "Y_opt": float(Y_opt), "P_opt": float(P_opt),
        "Recovery_pct": float((1.0 - X_opt / Xo) * 100.0),
    }


# ==============================================================================
# MODELO 4: INTERCAMBIADOR DE CORAZA Y TUBOS (FPD Cap. 4)
# ==============================================================================
def design_shell_and_tube_hx(
    u: float = 1.0, d: float = 0.01, n: int = 4,
    F: float = 1.0, T1: float = 50.0, T2: float = 100.0, Ts: float = 120.0,
    rho: float = 1130.0, lam: float = 0.55, eta: float = 0.27, Cp: float = 3.50, dHs: float = 2200.0,
    eta_pump: float = 1.0, Cs: float = 0.04, Ce: float = 0.10,
    Cexc: float = 3000.0, nexc: float = 0.65, ty: float = 1400.0, ir: float = 0.09, lf: float = 5.0,
) -> dict[str, float]:
    """Dimensionamiento detallado de intercambiador coraza y tubos con optimizacion TAC."""
    Q = F * Cp * (T2 - T1)
    Fs = Q / dHs
    dTm = ((Ts - T1) - (Ts - T2)) / np.log((Ts - T1) / (Ts - T2))

    N = (4.0 * n * F) / (np.pi * rho * u * d ** 2)
    D = d * (N / 0.319) ** (1.0 / 2.142)
    ho = 2750.0 * (N * d / Fs) ** (1.0 / 3.0)
    Re = rho * d * u / eta
    Pr = (Cp * 1000.0 * eta) / lam

    U = 500.0
    for _ in range(100):
        A = (Q * 1000.0) / (U * dTm)
        L = A / (N * np.pi * d)
        if Re < 2100.0:
            hi = (lam / d) * 1.86 * (Re * Pr * (d / L)) ** (1.0 / 3.0)
        else:
            hi = (lam / d) * 0.023 * (Re ** 0.8) * (Pr ** (1.0 / 3.0))
        U_new = 1.0 / (1.0 / hi + 1.0 / ho)
        if abs(U_new - U) < 1e-6:
            U = U_new
            break
        U = U_new

    A = (Q * 1000.0) / (U * dTm)
    L = A / (N * np.pi * d)
    f_fric = (16.0 / Re) if Re < 2100.0 else (0.08 * Re ** (-0.25))
    dp = n * (4.0 * f_fric * (L / d) + 2.5) * (rho * u ** 2 / 2.0)
    E_kW = (F / rho) * dp / (eta_pump * 1000.0)

    e_crf = capital_recovery_factor(ir, lf)
    Ceq = Cexc * (A ** nexc)
    Cop = (Cs * Q + Ce * E_kW) * ty
    TAC = e_crf * Ceq + Cop

    return {
        "u": u, "d": d, "n": n, "Re": Re, "Q_kW": Q, "Fs_kgs": Fs,
        "dTm_C": dTm, "hi_Wm2K": hi, "ho_Wm2K": ho, "U_Wm2K": U,
        "A_m2": A, "N_tubes": N, "L_m": L, "D_m": D,
        "dp_kPa": dp / 1000.0, "E_kW": E_kW,
        "Ceq_kUSD": Ceq / 1000.0, "Cop_kUSD_y": Cop / 1000.0, "TAC_kUSD_y": TAC / 1000.0,
    }


# ==============================================================================
# MODELO 5: CINETICA TERMICA (FPD Cap. 1)
# ==============================================================================
def thermal_kinetics_sterilization(
    temps_C: np.ndarray | list[float] = (110, 115, 121, 125, 130, 135, 140),
    F0_target_min: float = 12.0, T_ref: float = 121.0,
    D_spore_ref: float = 1.0, z_spore: float = 10.0,
    D_enz_ref: float = 10.0, z_enz: float = 30.0,
    D_thi_ref: float = 150.0, z_thi: float = 45.0,
) -> pd.DataFrame:
    """Evalua tiempo para 12D de esporas y retencion de enzimas/tiamina (Tabla 1.2 FPD)."""
    rows = []
    for T in temps_C:
        D_sp = D_spore_ref * 10.0 ** ((T_ref - T) / z_spore)
        D_en = D_enz_ref * 10.0 ** ((T_ref - T) / z_enz)
        D_th = D_thi_ref * 10.0 ** ((T_ref - T) / z_thi)
        t_req = (F0_target_min / D_spore_ref) * D_sp
        rows.append({
            "T_C": float(T), "D_spores_min": D_sp, "t_req_min": t_req, "t_req_s": t_req * 60.0,
            "Ret_Enzyme_pct": 100.0 * 10.0 ** (-t_req / D_en),
            "Ret_Thiamin_pct": 100.0 * 10.0 ** (-t_req / D_th),
        })
    return pd.DataFrame(rows)


# ==============================================================================
# MODELO 6: TEA DE PLANTA DE VINO CON MICROFILTRACION ESTERIL (FPE Cap. 8)
# ==============================================================================
def evaluate_wine_plant_tea(
    PR: float = 5.00, wpy: float = 4.0, ty: float = 320.0,
    C_eq: float = 3.00, f_L: float = 3.00, f_W_sales: float = 0.25,
    f_raw: float = 1.54, bottle_kg: float = 0.75, f_elec: float = 0.05,
    f_refrig: float = 0.13, f_water: float = 0.00, f_waste: float = 0.00,
    manpower_h_per_t: float = 6.4, Cp_prod: float = 4.00, Cr_raw: float = 0.50,
    Cg_pack: float = 0.10, f_sales_adj: float = 1.0 / 1.19, f_mat_adj: float = 1.19,
    Ce_u: float = 0.105, Cz_u: float = 0.11, Cw_u: float = 0.50, Cj_u: float = 0.05,
    CL_rate: float = 15.0, f_Lab: float = 2.50, f_L2: float = 1.50, f_L3: float = 2.00,
    f_MF: float = 0.10, f_Over: float = 0.05, tax_rate: float = 0.35, ntp: int = 1,
    leverage: float = 0.50, i_L: float = 0.05, N_L: int = 15, i_disc: float = 0.07, N_life: int = 27,
) -> dict:
    """Evaluacion TEA de planta de vino con microfiltracion esteril (FPE Cap. 8 Sec. III)."""
    APR = PR * ty
    h_wk = ty / wpy
    if h_wk <= 40.0: eff_h = h_wk
    elif h_wk <= 80.0: eff_h = 40.0 + (h_wk - 40.0) * f_L2
    elif h_wk <= 120.0: eff_h = 40.0 + 40.0 * f_L2 + (h_wk - 80.0) * f_L3
    else: eff_h = 40.0 + 40.0 * f_L2 + 40.0 * f_L3 + (h_wk - 120.0) * 2.5
    shift_mult = eff_h / h_wk if h_wk > 0 else 1.0

    S = (APR * 1000.0 * Cp_prod * f_sales_adj) / 1e6
    C_F = f_L * C_eq
    C_W = f_W_sales * S
    C_T = C_F + C_W

    C_mat = (APR * f_raw * 1000.0 * Cr_raw * f_mat_adj) / 1e6
    C_pack = ((APR * 1000.0 / bottle_kg) * Cg_pack) / 1e6
    C_util = (APR * f_water * Cw_u + APR * 1000.0 * (f_elec * Ce_u + f_refrig * Cz_u)) / 1e6
    C_wst = (APR * f_waste * Cj_u) / 1e6
    C_lab = (ty * (manpower_h_per_t * PR) * CL_rate * f_Lab * shift_mult) / 1e6

    C_mv = C_mat + C_pack + C_util + C_wst + C_lab
    C_mf = f_MF * C_F
    C_over = f_Over * S
    C_M = C_mv + C_mf + C_over

    e_crf = capital_recovery_factor(i_disc, N_life)
    CapCharge = e_crf * C_T
    TAC = C_M + CapCharge
    P_G = S - C_M
    dcf = _run_dcf_macrs(C_F, C_T, P_G, tax_rate, ntp, leverage, i_L, N_L, i_disc, N_life)
    return {
        "ty": ty, "APR": APR, "shift_mult": shift_mult,
        "C_F": C_F, "C_W": C_W, "C_T": C_T, "S": S,
        "C_mat": C_mat, "C_pack": C_pack, "C_util": C_util,
        "C_wst": C_wst, "C_lab": C_lab, "C_mv": C_mv, "C_mf": C_mf,
        "C_over": C_over, "C_M": C_M, "CapCharge": CapCharge, "TAC": TAC, "P_G": P_G, **dcf,
    }


# ==============================================================================
# MODELO 7: ULTRAFILTRACION / MICROFILTRACION EN FIBRA HUECA (CHERYAN, FPD Cap. 10)
# ==============================================================================
def design_uf_membrane(
    VF_th: float = 5.00, VR_th: float = 0.10,
    CF: dict[str, float] | None = None, R: dict[str, float] | None = None,
    A_perm: float = 5e-6, f_fric: float = 0.10, rho: float = 1000.0, PA: float = 1.0,
    d: float = 0.001, L: float = 2.0, u: float = 0.5, PF: float = 3.0,
    Cm: float = 1000.0, Cp: float = 500.0, np_exp: float = 0.65,
    Ce: float = 0.10, Cr: float = 250.0, ty: float = 5000.0, ir: float = 0.08, lf: float = 10.0,
) -> dict:
    """Disena unidad de UF/MF en fibra hueca (FPD Cap. 10 Sec. V.1)."""
    if CF is None:
        CF = {"fat": 0.10, "protein": 0.60, "lactose": 5.00, "salts": 0.60}
    if R is None:
        R = {"fat": 1.00, "protein": 0.99, "lactose": 0.01, "salts": 0.00}

    VF = VF_th * 1000.0 / 3600.0
    VR = VR_th * 1000.0 / 3600.0
    VP = VF - VR
    VCR = VF / VR

    CR = {j: CF[j] * (VCR ** R[j]) for j in CF}
    CP = {j: (VF * CF[j] - VR * CR[j]) / VP for j in CF}
    J_P = A_perm * (PF - PA)
    S = (VP / rho) / J_P
    N = S / (np.pi * d * L)
    V_rec = N * (np.pi * d ** 2 / 4.0) * u * rho
    dP_Pa = 4.0 * f_fric * (L / d) * (rho * u ** 2 / 2.0)

    ER_kW = (V_rec * dP_Pa / rho) / 1000.0
    EF_kW = (VF * (PF - PA) * 1e5 / rho) / 1000.0
    e_crf = capital_recovery_factor(ir, lf)
    Ceq = Cm * S + Cp * (ER_kW ** np_exp) + Cp * (EF_kW ** np_exp)
    Cop = Ce * (ER_kW + EF_kW) * ty + Cr * S
    TAC = e_crf * Ceq + Cop

    return {
        "VP_th": VP * 3.6, "J_LMH": J_P * 3.6e6, "S_m2": S, "N_fibers": N,
        "V_rec_kgs": V_rec, "dP_bar": dP_Pa / 1e5, "EF_kW": EF_kW, "ER_kW": ER_kW,
        "CR_pct": CR, "CP_pct": CP,
        "Ceq_kUSD": Ceq / 1000.0, "Cop_kUSD_y": Cop / 1000.0, "TAC_kUSD_y": TAC / 1000.0,
    }


# ==============================================================================
# MODELO 8: OSMOSIS INVERSA (RO) CON POLARIZACION (SOURIRAJAN, FPD Cap. 10)
# ==============================================================================
def design_ro_membrane(
    VF_th: float = 5.00, CF_s: float = 5.0, CR_s: float = 20.0, PA: float = 1.0,
    A_perm: float = 5e-7, B_s: float = 5e-7, k_s: float = 5e-5, p_osm: float = 1.23,
    f_fric: float = 0.10, rho: float = 1000.0,
    d: float = 0.001, L: float = 2.0, u: float = 0.5, PF: float = 60.0,
    Cm: float = 1000.0, Cp: float = 500.0, np_exp: float = 0.65,
    Ce: float = 0.10, Cr: float = 350.0, ty: float = 5000.0, ir: float = 0.08, lf: float = 10.0,
) -> dict[str, float]:
    """Disena unidad RO reduciendo el sistema de Sourirajan a 1D (convergencia exacta)."""
    VF = VF_th * 1000.0 / 3600.0

    def residual_Jp(Jp: float) -> float:
        ex = np.exp(Jp / k_s)
        CP = CR_s * ex / (Jp / B_s + ex)
        Po = p_osm * ((Jp / B_s) * CP)
        return Jp - A_perm * (PF - Po)

    Jp = brentq(residual_Jp, 1e-12, A_perm * PF, xtol=1e-14)
    ex = np.exp(Jp / k_s)
    CP = CR_s * ex / (Jp / B_s + ex)
    CW = CP + (Jp / B_s) * CP
    Po = p_osm * (CW - CP)

    VR = VF * (CF_s - CP) / (CR_s - CP)
    VP = VF - VR
    S = VP / (Jp * rho)
    N = S / (np.pi * d * L)
    V_rec = N * (np.pi * d ** 2 / 4.0) * u * rho
    dP_Pa = 4.0 * f_fric * (L / d) * (rho * u ** 2 / 2.0)

    ER_kW = (V_rec * dP_Pa / rho) / 1000.0
    EF_kW = (VF * (PF - PA) * 1e5 / rho) / 1000.0
    e_crf = capital_recovery_factor(ir, lf)
    Ceq = Cm * S + Cp * (ER_kW ** np_exp) + Cp * (EF_kW ** np_exp)
    Cop = Ce * (ER_kW + EF_kW) * ty + Cr * S
    TAC = e_crf * Ceq + Cop

    return {
        "VR_th": VR * 3.6, "VP_th": VP * 3.6, "CW_pct": CW, "CP_pct": CP,
        "Po_bar": Po, "Jp_LMH": Jp * 3.6e6, "S_m2": S, "N_fibers": N,
        "dP_bar": dP_Pa / 1e5, "EF_kW": EF_kW, "ER_kW": ER_kW,
        "Ceq_kUSD": Ceq / 1000.0, "Cop_kUSD_y": Cop / 1000.0, "TAC_kUSD_y": TAC / 1000.0,
    }


# ==============================================================================
# MODELO 9: DESTILACION DE ETANOL (METODO FUG + VAPOR VIVO, FPD Cap. 9)
# ==============================================================================
def design_ethanol_distillation(
    R_ratio: float = 1.20, q: float = 1.0, alpha: float = 2.253,
    F: float = 0.143, XF: float = 0.05, XD: float = 0.75, XB: float = 0.01, P: float = 1.0,
    TS: float = 160.0, Tw1: float = 15.0, Tw2: float = 45.0, To: float = 20.0,
    H1: float = 0.75, H0_ratio: float = 3.0, u_flood: float = 1.10,
    dHo_LC: float = 40.5e3, dHo_HC: float = 44.8e3,
    CpL_LC: float = 96.7, CpL_HC: float = 75.3, CpV_LC: float = 73.9, CpV_HC: float = 34.2,
    TD: float = 81.9, TD_dew: float = 85.2, TB: float = 99.5, TB_dew: float = 99.7,
    TF: float = 98.2, TF_dew: float = 99.1,
    UB: float = 1.50, UF: float = 1.25, UD: float = 1.00, UBC: float = 0.75, UDC: float = 0.75,
    CW_cost: float = 0.004, CS_cost: float = 0.040, C1Sh: float = 10.0, C1trs: float = 1.0,
    C1exc: float = 5.0, ty: float = 2000.0, ir: float = 0.08, lf: float = 5.0, year: int = 2005,
    live_steam_no_reboiler: bool = False,
) -> dict[str, float]:
    """Diseno FUG, dimensionamiento y costeo Guthrie de columna de destilacion etanol/agua."""
    SF = (XD / (1.0 - XD)) * ((1.0 - XB) / XB)
    N_min = np.log(SF) / np.log(alpha)
    theta = brentq(
        lambda th: alpha * XF / (alpha - th) + (1.0 - XF) / (1.0 - th) - (1.0 - q),
        1.0 + 1e-6, alpha - 1e-6,
    )
    R_min = alpha * XD / (alpha - theta) + (1.0 - XD) / (1.0 - theta) - 1.0
    R = R_ratio * R_min
    phi = 0.75 * (1.0 - ((R - R_min) / (R + 1.0)) ** 0.57)
    N_theo = (N_min + phi) / (1.0 - phi)

    D_mol = F * (XF - XB) / (XD - XB)
    B_mol = F - D_mol
    L = R * D_mol
    V = L + D_mol
    Lp = L + q * F
    Vp = Lp - B_mol

    def H_liq(X: float, T: float) -> float: return X * CpL_LC * T + (1.0 - X) * CpL_HC * T
    def H_vap(X: float, T: float) -> float: return X * (dHo_LC + CpV_LC * T) + (1.0 - X) * (dHo_HC + CpV_HC * T)

    TF_star = TF if np.isclose(q, 1.0) else TF_dew
    XFL = XF if np.isclose(q, 1.0) else 0.02
    XFV = 0.11 if np.isclose(q, 1.0) else XF

    QF = F * (q * H_liq(XFL, TF_star) + (1.0 - q) * H_vap(XFV, TF_star) - H_liq(XF, To)) / 1000.0
    QB = Vp * (H_vap(XB, TB_dew) - H_liq(XB, TB)) / 1000.0
    QBC = B_mol * (H_liq(XB, TB) - H_liq(XB, To)) / 1000.0
    QD = V * (H_vap(XD, TD_dew) - H_liq(XD, TD)) / 1000.0
    QDC = D_mol * (H_liq(XD, TD) - H_liq(XD, To)) / 1000.0

    Eo = 0.50 / ((0.30 * alpha) ** 0.25)
    N_act = N_theo / Eo
    H0 = H0_ratio * H1
    H_tot = H0 + N_act * H1

    ratio_ND_NB = ((B_mol / D_mol) * ((1.0 - XF) / XF) * (XB / (1.0 - XD)) ** 2) ** 0.206
    NB = N_act / (1.0 + ratio_ND_NB)
    ND = N_act - NB
    H_rect, H_strip = H0 / 2.0 + ND * H1, H0 / 2.0 + NB * H1

    R_gas = 0.08314
    rho_V = P / (R_gas * (TD + 273.15))
    rho_Vp = P / (R_gas * (TF + 273.15))
    D_rect = np.sqrt(4.0 * V / (np.pi * 0.6 * rho_V * u_flood))
    D_strip = np.sqrt(4.0 * Vp / (np.pi * 0.6 * rho_Vp * u_flood))

    def lmtd(dt1: float, dt2: float) -> float:
        return dt1 if np.isclose(dt1, dt2) else (dt1 - dt2) / np.log(dt1 / dt2)

    AF = (QF * 1000.0) / (UF * lmtd(TS - To, TS - TF_star))
    AB = 0.0 if live_steam_no_reboiler else (QB * 1000.0) / (UB * (TS - TB))
    ABC = (QBC * 1000.0) / (UBC * lmtd(TB - Tw2, To - Tw1))
    AD = (QD * 1000.0) / (UD * lmtd(TD - Tw2, TD - Tw1))
    ADC = (QDC * 1000.0) / (UDC * lmtd(TD - Tw2, To - Tw1))

    f_cep = np.exp(0.02 * (year - 2000))
    f_col = 0.85 * np.exp((TB + 273.15) / 1000.0) * 0.98 * np.exp(P / 50.0) * f_cep
    C_Sh = f_col * C1Sh * (D_rect * (H_rect ** 0.8) + D_strip * (H_strip ** 0.8))
    C_trs = f_col * C1trs * ((D_rect ** 1.5) * H_rect + (D_strip ** 1.5) * H_strip)
    C_hx = f_cep * C1exc * (AF ** 0.65 + (0.0 if AB == 0 else AB ** 0.65) + AD ** 0.65 + ABC ** 0.65 + ADC ** 0.65)
    C_eq = C_Sh + C_trs + C_hx

    C_op = (CS_cost * (QF + QB) + CW_cost * (QD + QDC + QBC)) * ty
    e_crf = capital_recovery_factor(ir, lf)
    TAC = e_crf * C_eq + C_op

    return {
        "q": q, "SF": SF, "N_min": N_min, "R_min": R_min, "R": R,
        "N_theo": N_theo, "Eo": Eo, "N_act": N_act, "ND": ND, "NB": NB,
        "D_rect": D_rect, "D_strip": D_strip, "H_tot": H_tot,
        "QF_MW": QF, "QB_MW": QB, "QBC_MW": QBC, "QD_MW": QD, "QDC_MW": QDC,
        "AF_m2": AF, "AB_m2": AB, "ABC_m2": ABC, "AD_m2": AD, "ADC_m2": ADC,
        "C_Sh_kUSD": C_Sh, "C_trs_kUSD": C_trs, "C_hx_kUSD": C_hx, "C_eq_kUSD": C_eq,
        "C_op_kUSD_y": C_op, "crf_Ceq_kUSD_y": e_crf * C_eq, "TAC_kUSD_y": TAC,
    }


# ==============================================================================
# MODELO 10: UF REOLOGICA DE CALDO DE GOMA XANTANA (LO, YANG & MIN 1996/1997 + SYNDER LX MAX)
# Referencias:
#   - Lo, Yang & Min (1996), J. Membrane Sci. 117: 237-249 (Eq. 1-5, Figs. 2-13)
#   - Lo, Yang & Min (1997), J. Food Eng. 31: 219-236 (Eq. 1-13, Figs. 4-15)
#   - Synder Filtration LX MAX (PES 300 kDa, operacion hasta 70 psi y alta temp.)
# ==============================================================================
def get_xanthan_rheology(C_gL: float, temp_flux_mult: float = 1.0) -> tuple[float, float]:
    """Retorna parametros Power-Law (K [Pa*s^n], n [-]) de Lo et al. (1997) Fig. 5."""
    K = float(np.interp(C_gL, XANTHAN_C_PTS, XANTHAN_K_PA)) / (temp_flux_mult ** 0.5)
    n = float(np.interp(C_gL, XANTHAN_C_PTS, XANTHAN_N_PTS))
    return K, n


def xanthan_uf_flux_si(
    C_gL: float, dPm_Pa: float, gamma_s: float, temp_flux_mult: float = 1.0
) -> float:
    """
    Flux volumetrico J_v [m3/(m2 s)] en UF de caldo de xantana (Eq. 4 de Lo et al. 1997
    corregida dimensionalmente a SI: 1.19e-7, validada contra Eq. 3 de Lo et al. 1996 y Fig. 6).
    Valida en gamma in [80, 500] s^-1.
    """
    return float(1.19e-7 * (dPm_Pa ** 0.25) * (C_gL ** -0.64) * (gamma_s ** 0.32) * temp_flux_mult)


def xanthan_tube_pressure_drop(
    C_gL: float, gamma_s: float, r0: float = LO_R0_M, L: float = LO_L_M, temp_flux_mult: float = 1.0
) -> tuple[float, float, float]:
    """
    Calcula caida de presion laminar Power-Law dP_t [Pa] (Eq. 8 Lo et al. 1997),
    flujo por tubo Qi [m3/s] (Eq. 5) y viscosidad aparente eta_wall [Pa*s].
    """
    K, n = get_xanthan_rheology(C_gL, temp_flux_mult)
    Qi = gamma_s * np.pi * (r0 ** 3) / 4.0
    dPt = 2.0 * K * L * (((3.0 * n + 1.0) / (n * np.pi)) * Qi * (r0 ** (-(3.0 * n + 1.0) / n))) ** n
    eta_wall = K * (gamma_s ** (n - 1.0))
    return float(dPt), float(Qi), float(eta_wall)


def design_xanthan_uf_rheological(
    Q_xan_kgh: float = 168.75,     # 1,350 kg/dia a 8 h/dia (escala ref. Lo et al. 1997)
    C0_gL: float = 25.0,           # 2.5% (w/v) salida fermentador
    C1_gL: float = 150.0,          # 15% (w/v) retentado concentrado
    dPm_psi: float = 70.0,         # 70 psig (4.83 bar, elementos espiral Synder LX MAX)
    gamma_s: float = 160.0,        # tasa de cizalladura en pared (optimo ~153-180 s^-1)
    diafiltration_vols: float = 0.0,
    temp_flux_mult: float = 1.0,   # 1.0 a 30C (Lo 1997); ~1.6 a 55-60C (Synder LX MAX caliente)
    industrial_pump_mult: float = 2.5,  # factor dPm + perdidas en modulos espirales industriales
    eta_pump: float = 0.70,
    cip_safety_factor: float = 1.20,
    steps: int = 150,
) -> dict[str, float]:
    """
    Dimensiona el sistema UF reologico para concentracion de caldo de goma xantana
    (integracion escalonada Eqs. 4, 5, 8-13 de Lo, Yang & Min 1997).
    """
    dPm_Pa = dPm_psi * 6894.76
    Cs = np.linspace(C0_gL, C1_gL, steps + 1)
    E_J_per_kg = 0.0
    A_s_per_kg = 0.0
    dPt_max_psi = 0.0

    for i in range(steps):
        cm = 0.5 * (Cs[i] + Cs[i + 1])
        dV = (1.0 / Cs[i]) - (1.0 / Cs[i + 1])  # m3 agua / kg xantana
        Jv = xanthan_uf_flux_si(cm, dPm_Pa, gamma_s, temp_flux_mult)
        dPt, Qi, _ = xanthan_tube_pressure_drop(cm, gamma_s, LO_R0_M, LO_L_M, temp_flux_mult)
        dPt_max_psi = max(dPt_max_psi, dPt / 6894.76)
        P_cart_W = (LO_M_FIBERS * Qi) * dPt
        A_s = dV / Jv
        A_s_per_kg += A_s
        E_J_per_kg += (P_cart_W / LO_A_CART_M2) * A_s

    # Diafiltracion opcional en punto intermedio (min(C1, 75 g/L)) para lavado de sales/impurezas
    vol_df = 0.0
    if diafiltration_vols > 0.0:
        C_df = min(C1_gL, 75.0)
        vol_df = diafiltration_vols / C_df
        Jv_df = xanthan_uf_flux_si(C_df, dPm_Pa, gamma_s, temp_flux_mult)
        dPt_df, Qi_df, _ = xanthan_tube_pressure_drop(C_df, gamma_s, LO_R0_M, LO_L_M, temp_flux_mult)
        P_df_W = (LO_M_FIBERS * Qi_df) * dPt_df
        A_s_df = vol_df / Jv_df
        A_s_per_kg += A_s_df
        E_J_per_kg += (P_df_W / LO_A_CART_M2) * A_s_df

    E_elec_kJ_kg = (E_J_per_kg * industrial_pump_mult / eta_pump) / 1000.0
    E_elec_kWh_kg = E_elec_kJ_kg / 3600.0
    S_m2 = (A_s_per_kg / 3600.0) * Q_xan_kgh * cip_safety_factor
    vol_tot_L_kg = ((1.0 / C0_gL - 1.0 / C1_gL) + vol_df) * 1000.0
    J_avg_LMH = vol_tot_L_kg / (A_s_per_kg / 3600.0) if A_s_per_kg > 0 else 0.0

    # Energia destilacion IPA si se usa precipitacion posterior (Lo et al. 1997: 925.2 MJ/kg a 25 g/L)
    E_dist_MJ_kg = 925.2 * (C0_gL / C1_gL)
    energy_saving_pct = (1.0 - (E_dist_MJ_kg + E_elec_kJ_kg / 1000.0) / 925.2) * 100.0

    return {
        "C0_gL": C0_gL, "C1_gL": C1_gL, "VCR": C1_gL / C0_gL,
        "S_m2": S_m2, "J_avg_LMH": J_avg_LMH, "dPt_max_psi": dPt_max_psi,
        "E_uf_kJ_kg": E_elec_kJ_kg, "E_uf_kWh_kg": E_elec_kWh_kg,
        "P_uf_kW": E_elec_kWh_kg * Q_xan_kgh,
        "E_dist_ipa_MJ_kg": E_dist_MJ_kg,
        "Energy_Saving_vs_IPA_pct": energy_saving_pct,
    }


# ==============================================================================
# MODULO INTEGRADO A: OPTIMIZACION ESTRUCTURAL DE LA BIORREFINERIA DE PINA
# Topologias: E0_Etanol | E1_Vinagre | E2_Xantana_Conv | E2b_Xantana_UF_Polvo | E2c_Xantana_UF_Gel
# ==============================================================================
def eval_pineapple_superstructure(
    topology: str = "E1_Vinagre",
    energy_mode: str = "gasif_offgrid",
    F_raw_h: float = 3.00,
    ty: float = 2000.0,
    f_L: float = 2.60,
    f_W_sales: float = 0.18,
    TRM: float = 4150.0,
    p_juice: float = 1.05,
    p_wine_gross: float = 2.60,
    ley1816_rate: float = 0.22,
    p_vinegar: float = 1.35,
    p_vinegar_gourmet: float = 2.10,
    p_bromelain: float = 38.0,
    p_ethanol: float = 0.85,
    p_xanthan: float = 6.50,
    c_pineapple: float = 0.095,
    c_sugar: float = 0.90,
    c_pack_wine_bot: float = 0.38,
    c_pack_juice_kg: float = 0.16,
    c_pack_vin_kg: float = 0.18,
    c_pack_brom_kg: float = 0.60,
    wage_col_hr: float = 3.50,
    f_Lab_col: float = 2.20,
    tax_rate: float = 0.35, leverage: float = 0.40, i_L: float = 0.12, N_L: int = 10,
    i_disc: float = 0.15, N_life: int = 15,
    capex_mult: float = 1.0, price_mult: float = 1.0, raw_mult: float = 1.0,
    labor_mult: float = 1.0, fuel_mult: float = 1.0,
) -> dict:
    """Evalua una configuracion estructural completa de la biorrefineria de pina en cascada."""
    wpy = 50.0
    F_raw_juice = 0.55 * F_raw_h
    F_solid_res = 0.45 * F_raw_h

    # Bloques comunes aguas arriba (M7 MF jugo, MF vino sin SO2, UF bromelina)
    mf_juice = design_uf_membrane(
        VF_th=F_raw_juice, VR_th=0.04 * F_raw_juice,
        CF={"solids": 2.50, "microbes": 0.50, "sugars": 13.0},
        R={"solids": 1.00, "microbes": 0.999, "sugars": 0.00},
        A_perm=1.5e-5, PF=3.0, PA=1.0, d=0.003, L=1.5, u=1.5, f_fric=0.05,
        Cm=1500.0 * F_I_05_26, Cr=300.0 * F_I_05_26, Cp=500.0 * F_I_05_26, Ce=0.20, ty=ty, ir=i_disc, lf=10.0,
    )
    F_juice_perm = mf_juice["VP_th"]
    F_mf_ret = 0.04 * F_raw_juice
    F_juice_prod = 0.50 * F_juice_perm
    F_must_juice = 0.50 * F_juice_perm
    F_sugar_add = 0.11 * F_must_juice
    F_wine_raw = (F_must_juice + F_sugar_add) * (1.0 - 0.095 - 0.025)

    mf_wine = design_uf_membrane(
        VF_th=F_wine_raw, VR_th=0.015 * F_wine_raw,
        CF={"yeast": 0.20, "ethanol": 11.5}, R={"yeast": 1.00, "ethanol": 0.00},
        A_perm=2.0e-5, PF=2.5, PA=1.0, d=0.001, L=1.5, u=0.5, f_fric=0.08,
        Cm=1200.0 * F_I_05_26, Cr=250.0 * F_I_05_26, Cp=500.0 * F_I_05_26, Ce=0.20, ty=ty, ir=i_disc, lf=10.0,
    )
    F_wine_final = mf_wine["VP_th"]

    F_press_liq = 0.50 * F_solid_res
    F_bagasse = 0.50 * F_solid_res + F_mf_ret
    uf_brom = design_uf_membrane(
        VF_th=F_press_liq, VR_th=F_press_liq / 25.0,
        CF={"bromelain": 0.35, "sugars": 8.00, "salts": 0.50},
        R={"bromelain": 0.98, "sugars": 0.01, "salts": 0.00},
        A_perm=5.0e-6, PF=4.0, PA=1.0, d=0.001, L=2.0, u=0.5, f_fric=0.10,
        Cm=1000.0 * F_I_05_26, Cr=250.0 * F_I_05_26, Cp=500.0 * F_I_05_26, Ce=0.20, ty=ty, ir=i_disc, lf=10.0,
    )
    F_brom_powder_h = ((F_press_liq / 25.0) * (uf_brom["CR_pct"]["bromelain"] / 100.0)) / 0.25
    F_uf_perm = uf_brom["VP_th"]

    # Oferta energetica CHP de bagazo (35% TS, LHV=16.5 MJ/kg seco)
    P_biom_th_kW = (F_bagasse * 0.35 * 1000.0 / 3600.0) * 16500.0
    P_chp_elec_kW = 0.18 * P_biom_th_kW
    P_chp_th_kW = 0.48 * P_biom_th_kW

    # Equipos base comunes (escalados a F_raw_h/3.0 si cambia escala)
    sc_r = (F_raw_h / 3.0) ** 0.62
    C_eq_common_kUSD = (
        (140.0 + 120.0 + 320.0 + 250.0 + 150.0 + 125.0) * F_I_05_26 * sc_r
        + mf_juice["Ceq_kUSD"] + mf_wine["Ceq_kUSD"] + uf_brom["Ceq_kUSD"]
    )
    E_mem_kW = (mf_juice["EF_kW"] + mf_juice["ER_kW"] + mf_wine["EF_kW"] + mf_wine["ER_kW"]
                + uf_brom["EF_kW"] + uf_brom["ER_kW"])

    # Rama variable de la superestructura (valorizacion del permeado UF)
    F_vin_std_h = F_vin_gour_h = F_eth_h = F_xan_h = 0.0
    C_chem_extra_h = 0.0
    C_xan_mem_repl_M = 0.0
    c_pack_xan_kg = 0.30
    S_xan_uf_m2 = 0.0

    if topology == "E0_Etanol":
        F_vin_std_h = 0.90 * (0.50 * F_uf_perm)
        F_eth_feed_th = 0.50 * F_uf_perm
        MW_f = 0.025 * 46.1 + 0.975 * 18.0
        F_eth_kmols = (F_eth_feed_th * 1000.0 / 3600.0) / MW_f
        eth_col = design_ethanol_distillation(
            R_ratio=1.10, q=1.0, alpha=2.253, F=F_eth_kmols, XF=0.025, XD=0.75, XB=0.003,
            P=1.0, TS=140.0, Tw1=25.0, Tw2=42.0, To=28.0, H1=0.45, H0_ratio=3.0,
            ty=ty, ir=i_disc, lf=10.0, year=2026, live_steam_no_reboiler=True,
        )
        D_mol = F_eth_kmols * (0.025 - 0.003) / (0.75 - 0.003)
        F_eth_h = D_mol * (0.75 * 46.1 + 0.25 * 18.0) * 3.6
        C_eq_branch_kUSD = 120.0 * F_I_05_26 * sc_r + eth_col["C_eq_kUSD"]
        E_demand_kW = (55.0 + 65.0 + 45.0) * (F_raw_h / 3.0) + E_mem_kW
        Q_demand_kW = (eth_col["QF_MW"] + eth_col["QB_MW"]) * 1000.0 + (170.0 + 75.0) * (F_raw_h / 3.0)
        n_workers = 26.0

    elif topology == "E1_Vinagre":
        F_vin_std_h = 0.90 * (0.50 * F_uf_perm)
        F_vin_gour_h = 0.80 * (0.50 * F_uf_perm)
        C_eq_branch_kUSD = (120.0 * (2.0 ** 0.60) + 35.0) * F_I_05_26 * sc_r
        E_demand_kW = (55.0 + 65.0 + 40.0) * (F_raw_h / 3.0) + E_mem_kW
        Q_demand_kW = (170.0 + 75.0 + 35.0) * (F_raw_h / 3.0)
        n_workers = 25.0

    elif topology in ("E2_Xantana_Conv", "E2b_Xantana_UF_Polvo", "E2c_Xantana_UF_Gel"):
        F_vin_std_h = 0.90 * (0.50 * F_uf_perm)
        F_sugar_xan_kgh = (0.50 * F_uf_perm * 1000.0) * 0.08
        Q0_ref = 13.8309
        if topology == "E2_Xantana_Conv":
            F_xan_h = (F_sugar_xan_kgh * 0.58 * 0.92) / 1000.0
            Q_x_kgh = F_xan_h * 1000.0
            C_eq_xan = (180.0 + 390.0) * F_I_05_26 * (Q_x_kgh / Q0_ref) ** 0.62
            E_xan_kW = Q_x_kgh * 3.47
            Q_xan_kW = Q_x_kgh * 71.90
            C_chem_extra_h = Q_x_kgh * (0.88 + 0.45)
            n_workers = 29.0
        elif topology == "E2b_Xantana_UF_Polvo":
            F_xan_h = (F_sugar_xan_kgh * 0.58 * 0.97) / 1000.0
            Q_x_kgh = F_xan_h * 1000.0
            uf_x = design_xanthan_uf_rheological(Q_x_kgh, C0_gL=25.0, C1_gL=150.0, dPm_psi=70.0,
                                                 gamma_s=160.0, diafiltration_vols=1.5, temp_flux_mult=1.6)
            S_xan_uf_m2 = uf_x["S_m2"]
            C_eq_xan = ((180.0 + 96.0) * F_I_05_26 * (Q_x_kgh / Q0_ref) ** 0.62
                        + 0.90 * S_xan_uf_m2 + 30.0 * (Q_x_kgh / Q0_ref) ** 0.55)
            C_xan_mem_repl_M = (360.0 * S_xan_uf_m2) / 1e6
            E_xan_kW = Q_x_kgh * (2.80 + uf_x["E_uf_kWh_kg"] + 0.20)
            Q_xan_kW = Q_x_kgh * 5.56
            C_chem_extra_h = Q_x_kgh * 0.34
            n_workers = 27.5
        else:  # E2c_Xantana_UF_Gel
            F_xan_h = (F_sugar_xan_kgh * 0.58 * 0.97) / 1000.0
            Q_x_kgh = F_xan_h * 1000.0
            uf_x = design_xanthan_uf_rheological(Q_x_kgh, C0_gL=25.0, C1_gL=150.0, dPm_psi=70.0,
                                                 gamma_s=160.0, diafiltration_vols=1.5, temp_flux_mult=1.6)
            S_xan_uf_m2 = uf_x["S_m2"]
            C_eq_xan = ((180.0 * F_I_05_26) * (Q_x_kgh / Q0_ref) ** 0.62
                        + 0.90 * S_xan_uf_m2 + (30.0 + 25.0 * F_I_05_26) * (Q_x_kgh / Q0_ref) ** 0.55)
            C_xan_mem_repl_M = (360.0 * S_xan_uf_m2) / 1e6
            E_xan_kW = Q_x_kgh * (2.80 + uf_x["E_uf_kWh_kg"] + 0.05)
            Q_xan_kW = Q_x_kgh * 1.20
            C_chem_extra_h = Q_x_kgh * 0.34
            c_pack_xan_kg = 0.67
            n_workers = 27.0
        C_eq_branch_kUSD = 120.0 * F_I_05_26 * sc_r + C_eq_xan
        E_demand_kW = (55.0 + 65.0 + 45.0) * (F_raw_h / 3.0) + E_mem_kW + E_xan_kW
        Q_demand_kW = (170.0 + 75.0) * (F_raw_h / 3.0) + Q_xan_kW
    else:
        raise ValueError(f"Topologia desconocida: {topology}")

    C_eq_core_tot = C_eq_common_kUSD + C_eq_branch_kUSD

    # Bloque energetico
    if energy_mode == "gasif_offgrid":
        C_eq_en_kUSD = 620.0 * sc_r
        E_dsl = 0.10 * min(E_demand_kW, P_chp_elec_kW) + max(0.0, E_demand_kW - P_chp_elec_kW)
        Q_dsl = 0.05 * min(Q_demand_kW, P_chp_th_kW) + max(0.0, Q_demand_kW - P_chp_th_kW)
        C_en_y = (E_dsl * ty * 0.42 + Q_dsl * ty * 0.125) * fuel_mult / 1e6
        om_en_M = 0.055 * (F_raw_h / 3.0)
    elif energy_mode == "diesel_offgrid":
        C_eq_en_kUSD = 185.0 * sc_r
        C_en_y = (E_demand_kW * ty * 0.42 + Q_demand_kW * ty * 0.125) * fuel_mult / 1e6
        om_en_M = 0.025 * (F_raw_h / 3.0)
    else:  # grid_glp
        C_eq_en_kUSD = 80.0 * sc_r
        C_en_y = (E_demand_kW * ty * 0.22 + Q_demand_kW * ty * 0.095) * fuel_mult / 1e6
        om_en_M = 0.010 * (F_raw_h / 3.0)

    C_eq_M = (C_eq_core_tot + C_eq_en_kUSD) * capex_mult / 1000.0

    # Ingresos
    p_wine_net = p_wine_gross * (1.0 - ley1816_rate)
    rev_juice = (F_juice_prod * ty * 1000.0 * p_juice * price_mult) / 1e6
    rev_wine = (F_wine_final * ty * 1000.0 * p_wine_net * price_mult) / 1e6
    rev_vin = ((F_vin_std_h * p_vinegar + F_vin_gour_h * p_vinegar_gourmet) * ty * 1000.0 * price_mult) / 1e6
    rev_brom = (F_brom_powder_h * ty * 1000.0 * p_bromelain * price_mult) / 1e6
    rev_eth = (F_eth_h * ty * 1000.0 * p_ethanol * price_mult) / 1e6
    rev_xan = (F_xan_h * ty * 1000.0 * p_xanthan * price_mult) / 1e6
    S = rev_juice + rev_wine + rev_vin + rev_brom + rev_eth + rev_xan

    C_F = f_L * C_eq_M
    C_W = f_W_sales * S
    C_T = C_F + C_W

    C_mat = ((F_raw_h * ty * 1000.0 * c_pineapple + F_sugar_add * ty * 1000.0 * c_sugar) * raw_mult
             + C_chem_extra_h * ty) / 1e6
    C_pack = (
        (F_wine_final * ty * 1000.0 / 0.75) * c_pack_wine_bot
        + F_juice_prod * ty * 1000.0 * c_pack_juice_kg
        + (F_vin_std_h + F_vin_gour_h) * ty * 1000.0 * c_pack_vin_kg
        + F_brom_powder_h * ty * 1000.0 * c_pack_brom_kg
        + F_xan_h * ty * 1000.0 * c_pack_xan_kg
    ) / 1e6

    C_mem_repl = (300.0 * F_I_05_26 * mf_juice["S_m2"] + 250.0 * F_I_05_26 * mf_wine["S_m2"]
                  + 250.0 * F_I_05_26 * uf_brom["S_m2"]) / 1e6 + C_xan_mem_repl_M
    C_water = (F_raw_h * ty * 4.0 * 0.50) / 1e6
    C_util = C_en_y + C_water + C_mem_repl + om_en_M
    C_wst = (F_raw_h * ty * 3.5 * 1.80) / 1e6

    h_wk = ty / wpy
    sh_m = 1.0 if h_wk <= 40.0 else (40.0 + (h_wk - 40.0) * 1.35) / h_wk
    C_lab = (ty * n_workers * wage_col_hr * f_Lab_col * sh_m * labor_mult) / 1e6

    C_mf = 0.08 * C_F
    C_over = 0.12 * S
    C_M = C_mat + C_pack + C_util + C_wst + C_lab + C_mf + C_over
    P_G = S - C_M

    dcf = _run_dcf_macrs(C_F, C_T, P_G, tax_rate, 0, leverage, i_L, N_L, i_disc, N_life)
    return {
        "topology": topology, "energy_mode": energy_mode,
        "C_eq_M": C_eq_M, "C_F": C_F, "C_F_MMCOP": C_F * TRM,
        "S": S, "C_M": C_M, "P_G": P_G, "C_util": C_util, "S_xan_uf_m2": S_xan_uf_m2,
        "E_dem_kW": E_demand_kW, "Q_dem_kW": Q_demand_kW,
        "E_cov_pct": P_chp_elec_kW / E_demand_kW * 100.0,
        "Q_cov_pct": P_chp_th_kW / Q_demand_kW * 100.0,
        "NPV_MUSD": dcf["NPV"], "NPV_MMCOP": dcf["NPV"] * TRM,
        "IRR_pct": dcf["IRR"] * 100.0 if not np.isnan(dcf["IRR"]) else np.nan,
        "CRR": dcf["CRR"], "SPB": dcf["SPB"], "DPB": dcf["DPB"],
    }


# ==============================================================================
# MODULO INTEGRADO B: SIMULACION MONTE CARLO CON LATIN HYPERCUBE SAMPLING (LHS)
# ==============================================================================
def run_montecarlo_lhs(
    topologies: tuple[str, ...] = ("E0_Etanol", "E1_Vinagre", "E2_Xantana_Conv", "E2b_Xantana_UF_Polvo"),
    n_iter: int = 1000,
    seed: int = 42,
) -> tuple[pd.DataFrame, dict[str, pd.DataFrame], pd.DataFrame, pd.DataFrame]:
    """Ejecuta Monte Carlo LHS (N=1,000) sobre 7 variables inciertas y retorna inputs, resultados, resumen y Spearman."""
    sampler = qmc.LatinHypercube(d=7, seed=seed)
    u = sampler.random(n=n_iter)

    def _tri(u_col, low, mode, high):
        return triang.ppf(u_col, (mode - low) / (high - low), loc=low, scale=high - low)

    df_in = pd.DataFrame({
        "Precios_venta_mult": _tri(u[:, 0], 0.78, 1.00, 1.18),
        "Horas_operativas_ty": _tri(u[:, 1], 1450.0, 2000.0, 2300.0),
        "CAPEX_mult": _tri(u[:, 2], 0.85, 1.00, 1.30),
        "WACC": _tri(u[:, 3], 0.13, 0.15, 0.19),
        "Materia_prima_mult": _tri(u[:, 4], 0.80, 1.00, 1.30),
        "Mano_obra_mult": _tri(u[:, 5], 0.90, 1.00, 1.20),
        "Diesel_respaldo_mult": _tri(u[:, 6], 0.85, 1.00, 1.35),
    })

    results = {}
    sum_rows = []
    spearman_dict = {}

    for topo in topologies:
        npvs, irrs = np.zeros(n_iter), np.zeros(n_iter)
        for k in range(n_iter):
            r = eval_pineapple_superstructure(
                topology=topo,
                price_mult=float(df_in.iat[k, 0]),
                ty=float(df_in.iat[k, 1]),
                capex_mult=float(df_in.iat[k, 2]),
                i_disc=float(df_in.iat[k, 3]),
                raw_mult=float(df_in.iat[k, 4]),
                labor_mult=float(df_in.iat[k, 5]),
                fuel_mult=float(df_in.iat[k, 6]),
            )
            npvs[k] = r["NPV_MUSD"]
            irrs[k] = r["IRR_pct"]
        results[topo] = pd.DataFrame({"NPV_MUSD": npvs, "IRR_pct": irrs})
        sum_rows.append({
            "Topologia": topo,
            "NPV_Medio_MUSD": float(np.mean(npvs)),
            "NPV_Std_MUSD": float(np.std(npvs, ddof=1)),
            "P10_MUSD": float(np.percentile(npvs, 10)),
            "P50_MUSD": float(np.percentile(npvs, 50)),
            "P90_MUSD": float(np.percentile(npvs, 90)),
            "Prob_NPV_gt_0_pct": float(np.mean(npvs > 0.0) * 100.0),
            "IRR_P50_pct": float(np.nanpercentile(irrs, 50)),
        })
        spearman_dict[topo] = {col: float(spearmanr(df_in[col], npvs).statistic) for col in df_in.columns}

    return df_in, results, pd.DataFrame(sum_rows), pd.DataFrame(spearman_dict)


# ==============================================================================
# MODULO INTEGRADO C: UMBRALES DE ESCALA MINIMA (XANTANA T0-T3 Y ACIDO CITRICO)
# ==============================================================================
def eval_bioproduct_scale_module(
    mode: str = "T2_UF_SinSolvente",  # T0_Conv_IPA | T1_Hibrida_UF_IPA | T2_UF_SinSolvente | T3_UF_Caliente_Liquido | Citrico
    F_pineapple_th: float = 3.0,
    ty_frontend: float = 4000.0,
    ty_ferm: float = 7200.0,
    perm_share: float = 1.00,
    price_kg: float = 6.50,
    f_L: float = 2.60,
    f_W_sales: float = 0.18,
    include_ro_buffer: bool = True,
    wage_col_hr: float = 3.50, f_Lab_col: float = 2.20,
    f_MF: float = 0.08, f_Over: float = 0.12,
    tax_rate: float = 0.35, leverage: float = 0.40, i_L: float = 0.12, N_L: int = 10,
    i_disc: float = 0.15, N_life: int = 15,
) -> dict[str, float]:
    """Evalua rentabilidad marginal y TAC ($/kg) de un modulo de bioproducto a escala F_pineapple_th (t/h)."""
    F_pina_yr = F_pineapple_th * ty_frontend
    F_sugar_yr = F_pina_yr * SUGAR_KG_PER_T_PINEAPPLE * perm_share
    Q0_xan, Q0_cit = 13.8309, 16.4229

    C_mem_repl_M = 0.0
    S_uf_m2 = 0.0

    if mode == "Citrico":
        y_net = 0.72 * 0.88
        Q_prod_yr_kg = F_sugar_yr * y_net
        Q_ferm_kgh = Q_prod_yr_kg / ty_ferm
        C_eq_ferm_down = (380.0 * F_I_05_26) * (Q_ferm_kgh / Q0_cit) ** 0.62
        c_chem_kg, c_pack_kg = 0.55, 0.15
        e_kWh_kg, q_kWh_kg = 1.60, 6.50
        M0_shift, Q0_lab, wst_f = 3.5, Q0_cit, 1.0
    else:
        y_map = {"T0_Conv_IPA": 0.58 * 0.92, "T1_Hibrida_UF_IPA": 0.58 * 0.94,
                 "T2_UF_SinSolvente": 0.58 * 0.97, "T3_UF_Caliente_Liquido": 0.58 * 0.97}
        Q_prod_yr_kg = F_sugar_yr * y_map[mode]
        Q_ferm_kgh = Q_prod_yr_kg / ty_ferm
        C_eq_ferm = (180.0 * F_I_05_26) * (Q_ferm_kgh / Q0_xan) ** 0.62
        Q0_lab = Q0_xan

        if mode == "T0_Conv_IPA":
            C_eq_down = (390.0 * F_I_05_26) * (Q_ferm_kgh / Q0_xan) ** 0.62
            c_chem_kg, c_pack_kg, e_kWh_kg, q_kWh_kg, M0_shift, wst_f = 1.33, 0.30, 3.47, 71.90, 4.0, 1.0
        elif mode == "T1_Hibrida_UF_IPA":
            uf = design_xanthan_uf_rheological(Q_ferm_kgh, 25.0, 100.0, 70.0, 160.0, 0.0, 1.5)
            S_uf_m2 = uf["S_m2"]
            C_eq_down = (0.90 * S_uf_m2 + 25.0 * (Q_ferm_kgh / Q0_xan) ** 0.55
                         + (320.0 * F_I_05_26) * ((Q_ferm_kgh / Q0_xan) / 4.0) ** 0.62
                         + (70.0 * F_I_05_26) * (Q_ferm_kgh / Q0_xan) ** 0.62)
            C_mem_repl_M = (360.0 * S_uf_m2) / 1e6
            c_chem_kg, c_pack_kg = 0.88 / 4.0 + 0.34, 0.30
            e_kWh_kg, q_kWh_kg, M0_shift, wst_f = 2.80 + uf["E_uf_kWh_kg"] + 0.25, 69.4 / 4.0 + 2.5, 3.5, 0.40
        elif mode == "T2_UF_SinSolvente":
            uf = design_xanthan_uf_rheological(Q_ferm_kgh, 25.0, 150.0, 70.0, 160.0, 1.5, 1.6)
            S_uf_m2 = uf["S_m2"]
            C_eq_down = (0.90 * S_uf_m2 + 30.0 * (Q_ferm_kgh / Q0_xan) ** 0.55
                         + (96.0 * F_I_05_26) * (Q_ferm_kgh / Q0_xan) ** 0.62)
            C_mem_repl_M = (360.0 * S_uf_m2) / 1e6
            c_chem_kg, c_pack_kg = 0.34, 0.30
            e_kWh_kg, q_kWh_kg, M0_shift, wst_f = 2.80 + uf["E_uf_kWh_kg"] + 0.20, 5.56, 2.5, 0.40
        else:  # T3_UF_Caliente_Liquido
            uf = design_xanthan_uf_rheological(Q_ferm_kgh, 25.0, 150.0, 70.0, 160.0, 1.5, 1.6)
            S_uf_m2 = uf["S_m2"]
            C_eq_down = (0.90 * S_uf_m2 + (30.0 + 25.0 * F_I_05_26) * (Q_ferm_kgh / Q0_xan) ** 0.55)
            C_mem_repl_M = (360.0 * S_uf_m2) / 1e6
            c_chem_kg, c_pack_kg = 0.34, 0.67
            e_kWh_kg, q_kWh_kg, M0_shift, wst_f = 2.80 + uf["E_uf_kWh_kg"] + 0.05, 1.20, 2.0, 0.40
        C_eq_ferm_down = C_eq_ferm + C_eq_down

    # Preconcentracion RO (Modelo 8) + tanque pulmon si desacoplado
    if include_ro_buffer and ty_ferm > ty_frontend:
        ro_u = design_ro_membrane(
            VF_th=F_pineapple_th * 0.216 * perm_share, CF_s=8.0, CR_s=20.0, PF=60.0,
            Cm=1000.0 * F_I_05_26, Cr=350.0 * F_I_05_26, Cp=500.0 * F_I_05_26,
            Ce=0.20, ty=ty_frontend, ir=i_disc, lf=10.0,
        )
        V_buf = max(5.0, ro_u["VR_th"] * (ty_frontend / 250.0) * 5.0)
        C_eq_ro = ro_u["Ceq_kUSD"] + 5.0 * F_I_05_26 * (V_buf ** 0.45) * 2.5
        C_ro_op_M = ro_u["Cop_kUSD_y"] / 1000.0
    else:
        C_eq_ro, C_ro_op_M = 0.0, 0.0

    C_eq_M = (C_eq_ferm_down + C_eq_ro) / 1000.0
    C_F = f_L * C_eq_M
    S = (Q_prod_yr_kg * price_kg) / 1e6
    C_W = f_W_sales * S
    C_T = C_F + C_W

    C_chem = (Q_prod_yr_kg * c_chem_kg) / 1e6
    C_pack = (Q_prod_yr_kg * c_pack_kg) / 1e6
    E_mod = (Q_prod_yr_kg * e_kWh_kg) / 1000.0
    Q_mod = (Q_prod_yr_kg * q_kWh_kg) / 1000.0
    E_avail = (17.5 * F_pineapple_th * ty_frontend) / 1000.0
    Q_avail = (96.9 * F_pineapple_th * ty_frontend) / 1000.0

    E_dsl = 0.10 * min(E_mod, E_avail) + max(0.0, E_mod - E_avail)
    Q_dsl = 0.05 * min(Q_mod, Q_avail) + max(0.0, Q_mod - Q_avail)
    C_en = (E_dsl * 1000.0 * 0.42 + Q_dsl * 1000.0 * 0.125) / 1e6
    C_wst = (F_pina_yr * 0.216 * perm_share * 1.80 * wst_f) / 1e6

    M_sh = M0_shift * (Q_ferm_kgh / Q0_lab) ** 0.35
    h_wk = ty_ferm / 50.0
    if h_wk <= 40.0: sh_m = 1.0
    elif h_wk <= 80.0: sh_m = (40.0 + (h_wk - 40.0) * 1.35) / h_wk
    elif h_wk <= 120.0: sh_m = (40.0 + 40.0 * 1.35 + (h_wk - 80.0) * 1.75) / h_wk
    else: sh_m = (40.0 + 40.0 * 1.35 + 40.0 * 1.75 + (h_wk - 120.0) * 2.00) / h_wk
    C_lab = (ty_ferm * M_sh * wage_col_hr * f_Lab_col * sh_m) / 1e6

    C_M = C_chem + C_pack + C_en + C_mem_repl_M + C_ro_op_M + C_wst + C_lab + f_MF * C_F + f_Over * S
    P_G = S - C_M
    TAC = C_M + capital_recovery_factor(i_disc, N_life) * C_T
    dcf = _run_dcf_macrs(C_F, C_T, P_G, tax_rate, 0, leverage, i_L, N_L, i_disc, N_life)

    return {
        "Mode": mode, "F_pina_th": F_pineapple_th, "Q_prod_ty": Q_prod_yr_kg / 1000.0,
        "S_uf_m2": S_uf_m2, "C_F_M": C_F, "S_M": S, "C_M": C_M, "P_G": P_G,
        "Q_kWh_kg": q_kWh_kg, "Q_cov_pct": min(999.0, Q_avail / Q_mod * 100.0),
        "C_en_kg": (C_en * 1e6) / Q_prod_yr_kg, "TAC_kg": (TAC * 1e6) / Q_prod_yr_kg,
        "NPV_M": dcf["NPV"], "IRR_pct": dcf["IRR"] * 100.0 if not np.isnan(dcf["IRR"]) else np.nan,
    }


def find_min_scale_threshold(
    mode: str, ty_frontend: float = 4000.0, ty_ferm: float = 7200.0,
    price_kg: float = 6.50, include_ro: bool = True, max_F: float = 600.0,
) -> float:
    """Encuentra el umbral minimo de escala F_min (t/h pina) donde NPV_modulo = 0."""
    f1 = eval_bioproduct_scale_module(mode, 0.5, ty_frontend, ty_ferm, 1.0, price_kg, include_ro_buffer=include_ro)["NPV_M"]
    f2 = eval_bioproduct_scale_module(mode, max_F, ty_frontend, ty_ferm, 1.0, price_kg, include_ro_buffer=include_ro)["NPV_M"]
    if f1 >= 0.0: return 0.5
    if f2 <= 0.0: return np.nan
    return float(brentq(
        lambda F: eval_bioproduct_scale_module(mode, F, ty_frontend, ty_ferm, 1.0, price_kg, include_ro_buffer=include_ro)["NPV_M"],
        0.5, max_F, xtol=1e-3,
    ))



# ==============================================================================
# MODELO 11: REINGENIERIA TOPOLOGICA DE ACIDO CITRICO (C0, C1, C2 BMED, C3a/C3b SSF)
# Referencias:
#   - C0: Precipitacion clasica Ca(OH)2 / H2SO4 + cristalizacion
#   - C1: Extraccion reactiva con aminas terciarias (TOA / Alamine 336, -21.3% CAPEX, Wang et al. 2020)
#   - C2: UF clarificacion + Electrodialisis Membranas Bipolares (BMED BP-C-BP) -> Acido Citrico Liquido 50%
#   - C3a/C3b: Fermentacion en Estado Solido (SSF) sobre bagazo + SMB (con Red vs. Off-Grid con penalizacion CHP)
# ==============================================================================
def design_citric_bmed_electrochem(
    Q_ca_kgh: float = 18.87,       # kg/h acido citrico base anhidra equivalente
    mw_ca_kg_mol: float = 192.12e-3,
    z_val: float = 3.0,            # acido triprotico (citrato trisodico -> H3Cit)
    eta_curr: float = 0.80,        # eficiencia de corriente (~80%)
    v_cell: float = 2.0,           # V por par/triplete celular BP-C-BP
    i_dens_Am2: float = 400.0,     # densidad de corriente (A/m2)
    eta_rect: float = 0.92,        # eficiencia rectificador AC/DC
    pump_kWh_kg: float = 0.16,     # bombeo de recirculacion de celdas
    area_margin: float = 1.15,     # margen de diseno de membrana (+15%)
) -> dict[str, float]:
    """Dimensionamiento electroquimico faradaico del stack BMED (BP-C-BP) para acido citrico."""
    F_const = 96485.0  # C/mol
    Q_charge_C_kg = (z_val * F_const) / (mw_ca_kg_mol * eta_curr)
    Ah_per_kg = Q_charge_C_kg / 3600.0
    E_dc_kWh_kg = (Q_charge_C_kg * v_cell) / (3.6e6 * eta_rect)
    E_tot_kWh_kg = E_dc_kWh_kg + pump_kWh_kg
    S_spec_m2_per_kgh = (Ah_per_kg / i_dens_Am2) * area_margin
    S_bmed_m2 = S_spec_m2_per_kgh * Q_ca_kgh
    P_bmed_kW = E_tot_kWh_kg * Q_ca_kgh
    return {
        "Q_ca_kgh": Q_ca_kgh,
        "Ah_per_kg": float(Ah_per_kg),
        "E_dc_kWh_kg": float(E_dc_kWh_kg),
        "E_tot_kWh_kg": float(E_tot_kWh_kg),
        "S_spec_m2_per_kgh": float(S_spec_m2_per_kgh),
        "S_bmed_m2": float(S_bmed_m2),
        "P_bmed_kW": float(P_bmed_kW),
    }


def eval_citric_topology(
    topology: str = "C2_BMED_Liq50",  # C0_Conv_Cal | C1_Extr_TOA | C2_BMED_Liq50 | C3a_SSF_SMB_Red | C3b_SSF_SMB_OffGrid
    F_pineapple_th: float = 3.0,
    ty_frontend: float = 4000.0,      # 2 turnos front-end
    ty_ferm: float = 7200.0,          # 24/7 fermentacion desacoplada
    perm_share: float = 1.00,
    price_kg: float = 2.20,           # $/kg CA base seca eq. (2.20 commodity | 3.20 organico)
    f_L: float = 2.60,
    f_W_sales: float = 0.18,
    include_ro_buffer: bool = True,
    wage_col_hr: float = 3.50,
    f_Lab_col: float = 2.20,
    f_MF: float = 0.08,
    f_Over: float = 0.12,
    tax_rate: float = 0.35, leverage: float = 0.40, i_L: float = 0.12, N_L: int = 10,
    i_disc: float = 0.15, N_life: int = 15,
) -> dict[str, float]:
    """
    Evalua rentabilidad marginal (NPV_modulo), costo nivelado TAC ($/kg) y balance energetico
    de las 5 topologias de acido citrico (C0-C3b) acopladas a la biorrefineria de pina.
    """
    F_pina_yr = F_pineapple_th * ty_frontend
    Q0_cit = 16.4229  # kg/h escala referencia (3 t/h pina, 50% perm)

    C_mem_repl_M = 0.0
    S_bmed_m2 = 0.0
    C_opp_bagasse_M = 0.0
    use_ro = include_ro_buffer and (ty_ferm > ty_frontend)

    if topology == "C0_Conv_Cal":
        F_sugar_yr = F_pina_yr * SUGAR_KG_PER_T_PINEAPPLE * perm_share
        Q_prod_yr_kg = F_sugar_yr * (0.72 * 0.88)
        Q_ferm_kgh = Q_prod_yr_kg / ty_ferm
        C_eq_core_kUSD = (380.0 * F_I_05_26) * (Q_ferm_kgh / Q0_cit) ** 0.62
        c_chem_kg, c_pack_kg = 0.55, 0.15
        e_kWh_kg, q_kWh_kg = 1.60, 6.50
        M0_shift, wst_f = 3.5, 1.00
        energy_grid = False

    elif topology == "C1_Extr_TOA":
        # Extraccion reactiva aminas terciarias (Wang et al., 2020: -21.3% CAPEX equipos vs C0)
        F_sugar_yr = F_pina_yr * SUGAR_KG_PER_T_PINEAPPLE * perm_share
        Q_prod_yr_kg = F_sugar_yr * (0.72 * 0.92)
        Q_ferm_kgh = Q_prod_yr_kg / ty_ferm
        C_eq_core_kUSD = (380.0 * (1.0 - 0.213) * F_I_05_26) * (Q_ferm_kgh / Q0_cit) ** 0.62
        c_chem_kg, c_pack_kg = 0.22, 0.15
        e_kWh_kg, q_kWh_kg = 1.45, 5.20
        M0_shift, wst_f = 3.2, 0.45
        energy_grid = False

    elif topology == "C2_BMED_Liq50":
        # UF clarificacion + BMED (BP-C-BP) + evap. suave -> Acido Citrico Liquido 50% (sin cristalizador/secador)
        F_sugar_yr = F_pina_yr * SUGAR_KG_PER_T_PINEAPPLE * perm_share
        Q_prod_yr_kg = F_sugar_yr * (0.72 * 0.91)
        Q_ferm_kgh = Q_prod_yr_kg / ty_ferm

        bmed = design_citric_bmed_electrochem(Q_ca_kgh=Q_ferm_kgh)
        S_bmed_m2 = bmed["S_bmed_m2"]
        C_eq_ferm = (145.0 * F_I_05_26) * (Q_ferm_kgh / Q0_cit) ** 0.62
        C_eq_bmed = 1.50 * S_bmed_m2 + 15.0 * (Q_ferm_kgh / Q0_cit) ** 0.50
        C_eq_fill = (40.0 * F_I_05_26) * (Q_ferm_kgh / Q0_cit) ** 0.55
        C_eq_core_kUSD = C_eq_ferm + C_eq_bmed + C_eq_fill

        C_mem_repl_M = (300.0 * S_bmed_m2) / 1e6
        c_chem_kg, c_pack_kg = 0.16, 0.22
        e_kWh_kg, q_kWh_kg = 1.20 + bmed["E_tot_kWh_kg"], 1.80
        M0_shift, wst_f = 2.2, 0.30
        energy_grid = False

    elif topology in ("C3a_SSF_SMB_Red", "C3b_SSF_SMB_OffGrid"):
        # SSF directa sobre bagazo + permeado UF + purificacion SMB (-15.4% CAPEX vs C0)
        F_sugar_yr = F_pina_yr * (SUGAR_KG_PER_T_PINEAPPLE + 0.18 * 86.45) * perm_share
        Q_prod_yr_kg = F_sugar_yr * (0.65 * 0.85)
        Q_ferm_kgh = Q_prod_yr_kg / ty_ferm
        use_ro = False
        C_eq_core_kUSD = (380.0 * (1.0 - 0.154) * F_I_05_26) * (Q_ferm_kgh / Q0_cit) ** 0.62
        c_chem_kg, c_pack_kg = 0.28, 0.15
        e_kWh_kg, q_kWh_kg = 1.15, 5.80
        M0_shift, wst_f = 3.8, 0.50
        energy_grid = (topology == "C3a_SSF_SMB_Red")

        # Costo de oportunidad energetico en Off-Grid: desviar bagazo de gasificacion CHP obliga a diesel ZNI
        if topology == "C3b_SSF_SMB_OffGrid":
            E_lost_MWh = (53.8 * F_pineapple_th * ty_frontend * 0.70) / 1000.0
            Q_lost_MWh = (93.3 * F_pineapple_th * ty_frontend * 0.70) / 1000.0
            C_opp_bagasse_M = (E_lost_MWh * 1000.0 * (0.42 * 0.90) + Q_lost_MWh * 1000.0 * (0.125 * 0.95)) / 1e6
    else:
        raise ValueError(f"Topologia de acido citrico desconocida: {topology}")

    if use_ro:
        ro_u = design_ro_membrane(
            VF_th=F_pineapple_th * 0.216 * perm_share, CF_s=8.0, CR_s=20.0, PF=60.0,
            Cm=1000.0 * F_I_05_26, Cr=350.0 * F_I_05_26, Cp=500.0 * F_I_05_26,
            Ce=0.20, ty=ty_frontend, ir=i_disc, lf=10.0,
        )
        V_buf = max(5.0, ro_u["VR_th"] * (ty_frontend / 250.0) * 5.0)
        C_eq_ro = ro_u["Ceq_kUSD"] + 5.0 * F_I_05_26 * (V_buf ** 0.45) * 2.5
        C_ro_op_M = ro_u["Cop_kUSD_y"] / 1000.0
    else:
        C_eq_ro, C_ro_op_M = 0.0, 0.0

    C_eq_M = (C_eq_core_kUSD + C_eq_ro) / 1000.0
    C_F = f_L * C_eq_M
    S = (Q_prod_yr_kg * price_kg) / 1e6
    C_W = f_W_sales * S
    C_T = C_F + C_W

    C_chem = (Q_prod_yr_kg * c_chem_kg) / 1e6
    C_pack = (Q_prod_yr_kg * c_pack_kg) / 1e6

    E_mod_MWh = (Q_prod_yr_kg * e_kWh_kg) / 1000.0
    Q_mod_MWh = (Q_prod_yr_kg * q_kWh_kg) / 1000.0
    if energy_grid:
        C_en = (E_mod_MWh * 1000.0 * 0.14 + Q_mod_MWh * 1000.0 * 0.06) / 1e6
        e_cov, q_cov = 100.0, 100.0
    elif topology == "C3b_SSF_SMB_OffGrid":
        C_en = (E_mod_MWh * 1000.0 * 0.42 + Q_mod_MWh * 1000.0 * 0.125) / 1e6
        e_cov, q_cov = 0.0, 0.0
    else:
        E_avail = (17.5 * F_pineapple_th * ty_frontend) / 1000.0
        Q_avail = (96.9 * F_pineapple_th * ty_frontend) / 1000.0
        E_dsl = 0.10 * min(E_mod_MWh, E_avail) + max(0.0, E_mod_MWh - E_avail)
        Q_dsl = 0.05 * min(Q_mod_MWh, Q_avail) + max(0.0, Q_mod_MWh - Q_avail)
        C_en = (E_dsl * 1000.0 * 0.42 + Q_dsl * 1000.0 * 0.125) / 1e6
        e_cov = min(999.0, E_avail / E_mod_MWh * 100.0)
        q_cov = min(999.0, Q_avail / Q_mod_MWh * 100.0)

    C_wst = (F_pina_yr * 0.216 * perm_share * 1.80 * wst_f) / 1e6

    M_sh = M0_shift * (Q_ferm_kgh / Q0_cit) ** 0.35
    h_wk = ty_ferm / 50.0
    if h_wk <= 40.0: sh_m = 1.0
    elif h_wk <= 80.0: sh_m = (40.0 + (h_wk - 40.0) * 1.35) / h_wk
    elif h_wk <= 120.0: sh_m = (40.0 + 40.0 * 1.35 + (h_wk - 80.0) * 1.75) / h_wk
    else: sh_m = (40.0 + 40.0 * 1.35 + 40.0 * 1.75 + (h_wk - 120.0) * 2.00) / h_wk
    C_lab = (ty_ferm * M_sh * wage_col_hr * f_Lab_col * sh_m) / 1e6

    C_M = (C_chem + C_pack + C_en + C_mem_repl_M + C_ro_op_M + C_wst + C_lab
           + C_opp_bagasse_M + f_MF * C_F + f_Over * S)
    P_G = S - C_M
    TAC = C_M + capital_recovery_factor(i_disc, N_life) * C_T
    dcf = _run_dcf_macrs(C_F, C_T, P_G, tax_rate, 0, leverage, i_L, N_L, i_disc, N_life)

    return {
        "Topology": topology, "F_pina_th": F_pineapple_th, "Q_prod_ty": Q_prod_yr_kg / 1000.0,
        "S_bmed_m2": S_bmed_m2, "C_F_M": C_F, "S_M": S, "C_M": C_M, "P_G": P_G,
        "E_kWh_kg": e_kWh_kg, "Q_kWh_kg": q_kWh_kg, "E_cov_pct": e_cov, "Q_cov_pct": q_cov,
        "C_en_kg": (C_en * 1e6) / Q_prod_yr_kg, "C_opp_kg": (C_opp_bagasse_M * 1e6) / Q_prod_yr_kg,
        "TAC_kg": (TAC * 1e6) / Q_prod_yr_kg, "NPV_M": dcf["NPV"],
        "IRR_pct": dcf["IRR"] * 100.0 if not np.isnan(dcf["IRR"]) else np.nan,
    }


def find_citric_min_scale_threshold(
    topology: str = "C2_BMED_Liq50",
    price_kg: float = 2.20,
    ty_frontend: float = 4000.0,
    ty_ferm: float = 7200.0,
    max_F: float = 1000.0,
) -> float:
    """Encuentra el umbral minimo de escala F_min (t/h pina) donde NPV_modulo = 0 para acido citrico."""
    f1 = eval_citric_topology(topology, 0.5, ty_frontend, ty_ferm, 1.0, price_kg)["NPV_M"]
    f2 = eval_citric_topology(topology, max_F, ty_frontend, ty_ferm, 1.0, price_kg)["NPV_M"]
    if f1 >= 0.0: return 0.5
    if f2 <= 0.0: return np.nan
    return float(brentq(
        lambda F: eval_citric_topology(topology, F, ty_frontend, ty_ferm, 1.0, price_kg)["NPV_M"],
        0.5, max_F, xtol=1e-3,
    ))


def run_validation_suite() -> pd.DataFrame:
    """Ejecuta la auditoria completa de los 11 modelos validados contra la literatura."""
    u67 = utilities_cost_model(67.0)
    m2 = evaluate_cascade_fruit_plant_tea()
    m3 = optimize_ll_extraction()
    m4_lam = design_shell_and_tube_hx(u=1.0, d=0.01, n=4)
    m5 = thermal_kinetics_sterilization(temps_C=[121.0, 135.0])
    m6 = evaluate_wine_plant_tea()
    m7 = design_uf_membrane()
    m8 = design_ro_membrane()
    m9 = design_ethanol_distillation(R_ratio=1.20, q=1.0)
    m10 = design_xanthan_uf_rheological(Q_xan_kgh=168.75, C0_gL=25.0, C1_gL=150.0, dPm_psi=70.0, gamma_s=153.0)
    m11_ec = design_citric_bmed_electrochem(Q_ca_kgh=18.87)
    m11_c2 = eval_citric_topology("C2_BMED_Liq50", F_pineapple_th=3.0, ty_frontend=4000.0, ty_ferm=7200.0, price_kg=2.20)

    summary = [
        ("M1",  "Utilities (Cb=67 $/bbl)",        "Elec. red / autogen. ($/kWh)",      f"{u67['Ce']:.4f} / {u67['Ce_self']:.4f}", "0.105 / 0.085 (FPE Fig 6.14)"),
        ("M2",  "TEA Cascada Frutal (Naranja)",   "NPV (M$) / IRR (%) / CRR",          f"{m2['NPV']:.3f} / {m2['IRR']*100:.1f}% / {m2['CRR']:.2f}", "1.30 / 12.0% / 0.43 (FPE T7.2f)"),
        ("M3",  "Extraccion Liquido-Liquido",     "X* / S* (kg/s) / P* ($/s)",         f"{m3['X_opt']:.2f} / {m3['S_opt']:.2f} / {m3['P_opt']:.2f}", "0.50 / 0.25 / 0.25 (FPD F3.7)"),
        ("M4",  "Intercambiador Coraza-Tubos",    "Area laminar A (m2)",               f"{m4_lam['A_m2']:.2f} m2", "~9.0-10.1 m2 (FPD T4.15)"),
        ("M5",  "Cinetica Termica (12D)",         "Ret. Enzima 121C vs 135C (%)",      f"{m5.iloc[0]['Ret_Enzyme_pct']:.1f}% vs {m5.iloc[1]['Ret_Enzyme_pct']:.1f}%", "Ventaja HTST/UHT (FPD T1.2)"),
        ("M6",  "TEA Planta de Vino + MF",        "NPV (M$) / IRR (%) / CRR",          f"{m6['NPV']:.2f} / {m6['IRR']*100:.1f}% / {m6['CRR']:.2f}", "9.11 / 25.0% / 1.76 (FPE T8.3f)"),
        ("M7",  "Ultrafiltracion Fibra Hueca",    "S (m2) / Ceq (k$) / TAC (k$/y)",    f"{m7['S_m2']:.1f} / {m7['Ceq_kUSD']:.1f} / {m7['TAC_kUSD_y']:.1f}", "136 / 137 / 55 (FPD T10.9)"),
        ("M8",  "Osmosis Inversa (60 bar)",       "S (m2) / Po (bar) / TAC (k$/y)",    f"{m8['S_m2']:.1f} / {m8['Po_bar']:.1f} / {m8['TAC_kUSD_y']:.1f}", "76.8 / 31.6 / 43.3 (FPD T10.15)"),
        ("M9",  "Destilacion Etanol FUG (q=1)",   "Nact / TAC_1.2 (k$/y)",             f"{m9['N_act']:.1f} / {m9['TAC_kUSD_y']:.0f}", "27 / 699 (FPD T9.25-26)"),
        ("M10", "UF Reologica Xantana (Lo 96/97)","Ahorro Energ. (%) / E_UF (kJ/kg)",   f"{m10['Energy_Saving_vs_IPA_pct']:.1f}% / {m10['E_uf_kJ_kg']:.0f}", ">80% / ~1000-1600 (Lo 1997)"),
        ("M11", "Reing. Acido Citrico (BMED C2)", "E_DC (kWh/kg) / TAC_3th ($/kg)",    f"{m11_ec['E_dc_kWh_kg']:.2f} / ${m11_c2['TAC_kg']:.2f}", "~1.1-1.3 kWh/kg | -31.5% vs C0"),
    ]
    return pd.DataFrame(summary, columns=["ID", "Modelo", "Metricas Clave", "Resultado Python", "Referencia Literatura"])


if __name__ == "__main__":
    print(run_validation_suite().to_string(index=False))
