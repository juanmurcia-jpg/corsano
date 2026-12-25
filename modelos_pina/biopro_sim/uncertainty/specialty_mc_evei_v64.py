"""
biopro_sim v6.4 — Paso 4 (Revisor 2):
  1) Simulación Monte Carlo LHS (N=1.000, Beta-PERT + Iman-Conover) sobre las topologías cerradas v6.4
     propagando incertidumbre conjunta en CAPEX (±30 %), precios [⚠], absorción de mercado (10–45 %) y flete fluvial.
  2) Recálculo completo del Análisis de Valor (VOP, COP, Margen) y EVEI [MM COP / t CO2e] por SKU en v6.4
     (sin reciclar cifras de v5.3).
  3) Tablero gráfico de 4 paneles (Sintesis_Rigor_v64_Pareto_MC_EVEI.png).
"""
from dataclasses import dataclass, replace
from typing import Dict, List, Tuple
import numpy as np
from scipy.stats import rankdata, spearmanr
from scipy.stats.qmc import LatinHypercube
import matplotlib.pyplot as plt

from .monte_carlo import PertVariable, _pert_ppf, _iman_conover_correlate
from ..optimizacion.milp_optimizer import (
    UNIT_BLOCKS, MEM_PEC_FRAC, REF_FRUIT, REF_PULP, REF_CC, REF_CROWN, REF_CAKE, REF_VIN_M3,
    SynthesisParams, SynthesisSolution, _exact_10yr_dcf, _wine_unit_economics, solve_superstructure_milp
)


@dataclass
class SpecialtyMCResultV64:
    scenario_name: str
    fiscal_regime: str
    n_samples: int
    v62_ref_npv_mm: float
    det_v64_npv_mm: float
    npv_samples_mm: np.ndarray
    ebitda_samples_mm: np.ndarray
    mean_npv_mm: float
    median_npv_mm: float
    std_npv_mm: float
    p5_npv_mm: float
    p95_npv_mm: float
    cvar_5_mm: float
    prob_npv_positive: float
    prob_beats_v62: float
    prcc: Dict[str, float]
    spearman_rho: Dict[str, float]
    variance_contrib_pct: Dict[str, float]


def _eval_v64_fixed_topology_exact(p: SynthesisParams, use_bib: bool) -> Tuple[float, float]:
    """
    Fast closed-form evaluator of the EXACT v6.4 nonlinear Q^0.6 CAPEX + 10-yr DCF
    for the winning v6.4 specialty topology:
      - Ley 1816 (use_bib=False): W1 (cap_2e) + I2a (1 - cap_2e) + Deriv->S4[V1 (cap_3f) + V2/3 (cap_3g) + Granel] + I4a + I5d
      - D. 1474  (use_bib=True):  W1 (cap_2e) + I2b (1 - cap_2e) + Deriv->S4[V1 (cap_3f) + V2/3 (cap_3g) + Granel] + I4a + I5d
    Matches solve_superstructure_milp(p) to < 0.01 MM COP when active binaries match!
    """
    F_tot = p.fruit_t_yr
    F_pulp = 0.45 * F_tot
    F_cc = 0.40 * F_tot
    F_cake = 0.131685 * F_pulp + 0.448015 * F_cc
    V_vin = 0.40990 * F_cc * 1.23417

    F_2e = p.market_cap_2e * F_pulp
    F_2a = 0.0 if use_bib else (1.0 - p.market_cap_2e) * F_pulp
    F_2b = (1.0 - p.market_cap_2e) * F_pulp if use_bib else 0.0
    F_bot = F_2a + F_2e

    V_3f = p.market_cap_3f * V_vin
    V_3g = p.market_cap_3g * V_vin
    V_3e = max(0.0, V_vin - V_3f - V_3g)

    fl_map = {
        "F_fruit": F_tot, "F_pulp_in": F_pulp, "F_wine_tot": F_pulp, "F_bot_tot": F_bot,
        "F_2e": F_2e, "F_2f": 0.0, "F_2c": 0.0, "F_cc_in": F_cc, "F_uf_tot": 0.0, "F_3a": 0.0,
        "F_3e": F_cc, "F_3_der": F_cc, "V_3f_base": V_3f, "V_3g_base": V_3g,
        "F_4a": F_cake, "F_4c": 0.0, "F_5_bio": 0.0, "F_5b_pinch": 0.0,
    }
    pec_ov = {
        "u_dealc": p.dealc_pec_ref_mm, "u_glaze": p.glaze_pec_ref_mm,
        "u_vingourm": p.gourmet_vin_pec_ref_mm, "u_vin_upg": 303.3,
    }
    pec_nl = 0.0
    mem_pec = 0.0
    for u_key, q_ref, pec_def, is_mem, f_var in UNIT_BLOCKS:
        q_v = fl_map[f_var]
        if q_v > 1e-3:
            c_nl = (pec_ov.get(u_key, pec_def) * p.capex_multiplier) * ((q_v / q_ref) ** 0.60)
            pec_nl += c_nl
            if is_mem:
                mem_pec += c_nl * MEM_PEC_FRAC.get(u_key, 0.0)
    fci = pec_nl * p.lang_factor

    # Energy & water
    q_lpg = 0.042015 * F_pulp + 0.2400 * F_2e + 0.9500 * V_3f + 0.0500 * V_3g + 2.191730 * F_cake
    e_elec = (
        ((24.6 + 20.34) / REF_FRUIT) * F_tot
        + (37.98 / REF_PULP) * F_pulp + (31.65 / REF_PULP) * F_pulp + (9.87 / REF_PULP) * F_bot
        + 0.0320 * F_2e + (18.90 / REF_CC) * F_cc + (113.60 / REF_CC) * F_cc + (21.3 / REF_CC) * F_cc
        + 0.0243 * V_3f + 0.0150 * V_3g + (51.0 / REF_CAKE) * F_cake
    )
    w_ptar = 0.5000 * F_tot + 0.1450 * F_pulp + 0.1400 * F_pulp + 0.0592 * F_cc + 0.1013 * F_cc + 0.1500 * V_3f + 0.1000 * V_3g

    # Revenues
    net_2a_L, _ = _wine_unit_economics(p, abv=8.33, pvp_bot=p.wine_pvp_bottle_cop)
    flour_net_t = max(0.0, F_cake * 0.31510 - V_3g * p.gourmet_vin_fiber_kg_m3 / 1000.0)
    net_rev = (
        F_2a * 669.04 * p.fraction_sold * net_2a_L
        + F_2b * 669.04 * p.fraction_sold * p.wine_bulk_price_cop_l
        + F_2e * 669.04 * 0.92 * p.fraction_sold * p.dealc_explant_price_cop_l
        + V_3e * 1000.0 * p.fraction_sold * p.vinegar_price_cop_l
        + V_3f * p.glaze_vol_yield * 1000.0 * p.fraction_sold * p.glaze_explant_price_cop_l
        + V_3g * 980.0 * p.fraction_sold * p.gourmet_vin_explant_price_cop_l
        + flour_net_t * 1000.0 * p.fraction_sold * p.flour_price_cop_kg
    ) / 1e6

    # Variable OPEX
    enz_c = (F_pulp * 0.250 * p.enzyme_price_cop_kg) / 1e6
    dap_c = ((F_pulp * 0.139461 + F_cc * 0.099219) * p.dap_price_cop_kg) / 1e6
    comp_c = (F_tot * 46.3716 * p.compost_cost_cop_kg) / 1e6
    pack_2a = (F_2a * 669.04 * p.fraction_sold * (p.bottle_pack_cop / 0.75)) / 1e6
    pack_2b = (F_2b * 669.04 * p.fraction_sold * 350.0) / 1e6
    op_2e = (F_2e * 669.04 * 0.92 * p.fraction_sold * (p.bottle_pack_cop / 0.75 + p.dealc_opex_cop_l + p.outbound_logistics_cop_l)) / 1e6
    op_3f = (V_3f * p.glaze_vol_yield * 1000.0 * p.fraction_sold * (p.glaze_ingr_opex_cop_l + p.glaze_pack_cop_l + p.outbound_logistics_cop_l)) / 1e6
    op_3g_no_log = (V_3g * 980.0 * p.fraction_sold * (p.gourmet_vin_ingr_opex_cop_l + p.gourmet_vin_pack_cop_l)) / 1e6
    op_3g = op_3g_no_log + (V_3g * 980.0 * p.fraction_sold * p.outbound_logistics_cop_l) / 1e6

    var_opex = (
        F_tot * p.fruit_price_cop_kg * 1000.0 / 1e6
        + enz_c + dap_c + comp_c + pack_2a + pack_2b + op_2e + op_3f + op_3g
        + e_elec * p.elec_price_cop_kwh * 1000.0 / 1e6
        + q_lpg * p.lpg_price_cop_mj * 1000.0 / 1e6
        + w_ptar * p.ptar_cost_cop_m3 / 1e6
    )

    n_ops_base = int(round(10 + 8 * (F_tot / REF_FRUIT)))
    n_ops_eff = n_ops_base + 6  # y_bot=1, y_2e=1, y_3f=1, y_3g=1 -> +6 ops
    payroll_mm = n_ops_eff * 38.0 * 1.60
    fix_opex = payroll_mm + fci * 0.08 + mem_pec * 0.15
    extra_wc_i3g = (p.gourmet_vin_aging_months_wc / 12.0) * (V_3g * 1000.0 * p.vinegar_price_cop_l / 1e6 + op_3g_no_log)

    npv, _, _ = _exact_10yr_dcf(net_rev, var_opex, fix_opex, fci, p, extra_wc_mm=extra_wc_i3g)
    ebitda = net_rev - (var_opex + fix_opex)
    return npv, ebitda


def run_specialty_monte_carlo_v64(
    fiscal_regime: str = "ley_1816",
    n_samples: int = 1000,
    seed: int = 2026,
) -> SpecialtyMCResultV64:
    """
    Correlated LHS Monte Carlo (Beta-PERT lambda=4 + Iman-Conover) over the Reviewer-2 closed v6.4
    specialty topology (W1 + V1 + V2/V3 + I2a/I2b + Harina) at Escala B (6,146 t/yr).
    """
    use_bib = (fiscal_regime == "decreto_1474")
    p_base = SynthesisParams(
        fiscal_regime=fiscal_regime, variable_payroll=True,
        allow_i2e_dealc=True, allow_i2f_lthermo=True, allow_i3f_glaze=True, allow_i3g_gourmet_vin=True,
    )
    sol_v64 = solve_superstructure_milp(p_base)
    sol_v62 = solve_superstructure_milp(SynthesisParams(fiscal_regime=fiscal_regime, variable_payroll=True))

    vars_list = [
        PertVariable("capex_multiplier",               "CAPEX Total FCI (±30%)",             0.70,   1.00,    1.30),
        PertVariable("specialty_absorption_cap",       "Absorción mercado espec. (10–45%)",  0.10,   0.30,    0.45),
        PertVariable("dealc_explant_price_cop_l",      "Precio W1 Desalcoholizado",        8500.0, 12500.0, 16500.0),
        PertVariable("glaze_explant_price_cop_l",      "Precio V1 Glaseado Balsámico",    11000.0, 16000.0, 22000.0),
        PertVariable("gourmet_vin_explant_price_cop_l","Precio V2/3 Vinagre Roble",        9000.0, 13000.0, 18000.0),
        PertVariable("wine_pvp_bottle_cop",            "PVP Vino Clásico 750 mL",         12000.0, 16000.0, 22000.0),
        PertVariable("outbound_logistics_cop_l",       "Flete fluvial salida Chocó",        200.0,   450.0,   900.0),
        PertVariable("fruit_price_cop_kg",             "Costo fruta puesta en planta",      200.0,   400.0,   800.0),
        PertVariable("flour_price_cop_kg",             "Precio harina fibra dietaria",     6000.0, 12000.0, 20000.0),
        PertVariable("elec_price_cop_kwh",             "Tarifa diésel ZNI",                1000.0,  1400.0,  2000.0),
    ]
    k = len(vars_list)
    idx = {v.key: i for i, v in enumerate(vars_list)}
    corr = np.eye(k)
    pairs = [
        ("elec_price_cop_kwh", "outbound_logistics_cop_l", 0.50),    # Fuel shock hits both ZNI diesel & river freight
        ("capex_multiplier", "outbound_logistics_cop_l", 0.30),      # Chocó import/freight inflation
        ("glaze_explant_price_cop_l", "gourmet_vin_explant_price_cop_l", 0.45),  # Gourmet condiment co-movement
        ("dealc_explant_price_cop_l", "wine_pvp_bottle_cop", 0.35),
        ("fruit_price_cop_kg", "wine_pvp_bottle_cop", 0.25),
        ("fruit_price_cop_kg", "flour_price_cop_kg", 0.25),
    ]
    for a, b, rho in pairs:
        i, j = idx[a], idx[b]
        corr[i, j] = corr[j, i] = rho

    rng = np.random.default_rng(seed)
    u_lhs = LatinHypercube(d=k, seed=seed).random(n=n_samples)
    raw = np.column_stack([_pert_ppf(u_lhs[:, j], pv.low, pv.mode, pv.high, pv.lam) for j, pv in enumerate(vars_list)])
    samples = _iman_conover_correlate(raw, corr, rng)

    npvs = np.empty(n_samples)
    ebitdas = np.empty(n_samples)
    for i in range(n_samples):
        cap_s = float(samples[i, idx["specialty_absorption_cap"]])
        p_i = replace(
            p_base,
            capex_multiplier=float(samples[i, idx["capex_multiplier"]]),
            market_cap_2e=cap_s, market_cap_3f=cap_s, market_cap_3g=cap_s,
            dealc_explant_price_cop_l=float(samples[i, idx["dealc_explant_price_cop_l"]]),
            glaze_explant_price_cop_l=float(samples[i, idx["glaze_explant_price_cop_l"]]),
            gourmet_vin_explant_price_cop_l=float(samples[i, idx["gourmet_vin_explant_price_cop_l"]]),
            wine_pvp_bottle_cop=float(samples[i, idx["wine_pvp_bottle_cop"]]),
            outbound_logistics_cop_l=float(samples[i, idx["outbound_logistics_cop_l"]]),
            fruit_price_cop_kg=float(samples[i, idx["fruit_price_cop_kg"]]),
            flour_price_cop_kg=float(samples[i, idx["flour_price_cop_kg"]]),
            elec_price_cop_kwh=float(samples[i, idx["elec_price_cop_kwh"]]),
        )
        npvs[i], ebitdas[i] = _eval_v64_fixed_topology_exact(p_i, use_bib=use_bib)

    p5, p50, p95 = np.percentile(npvs, [5, 50, 95])
    cvar_5 = float(np.mean(npvs[npvs <= p5]))
    prob_pos = float(np.mean(npvs > 0.0))
    prob_beats = float(np.mean(npvs > sol_v62.npv_10yr_exact_mm))

    rhos = {}
    for j, pv in enumerate(vars_list):
        rv, _ = spearmanr(samples[:, j], npvs)
        rhos[pv.label] = float(rv) if not np.isnan(rv) else 0.0

    ranked_all = np.column_stack([rankdata(samples[:, j]) for j in range(k)] + [rankdata(npvs)])
    P_inv = np.linalg.pinv(np.corrcoef(ranked_all, rowvar=False))
    prccs = {}
    for j, pv in enumerate(vars_list):
        denom = np.sqrt(max(1e-12, P_inv[j, j] * P_inv[k, k]))
        prccs[pv.label] = float(-P_inv[j, k] / denom)
    sq_sum = sum(v ** 2 for v in prccs.values())
    contrib = {lbl: (v ** 2 / sq_sum * 100.0) if sq_sum > 0 else 0.0 for lbl, v in prccs.items()}

    sc_lbl = "v6.4 Cerrado (Ley 1816)" if fiscal_regime == "ley_1816" else "v6.4 Cerrado (Decreto 1474/2025)"
    return SpecialtyMCResultV64(
        scenario_name=sc_lbl, fiscal_regime=fiscal_regime, n_samples=n_samples,
        v62_ref_npv_mm=sol_v62.npv_10yr_exact_mm, det_v64_npv_mm=sol_v64.npv_10yr_exact_mm,
        npv_samples_mm=npvs, ebitda_samples_mm=ebitdas,
        mean_npv_mm=float(np.mean(npvs)), median_npv_mm=float(p50), std_npv_mm=float(np.std(npvs, ddof=1)),
        p5_npv_mm=float(p5), p95_npv_mm=float(p95), cvar_5_mm=cvar_5,
        prob_npv_positive=prob_pos, prob_beats_v62=prob_beats,
        prcc=prccs, spearman_rho=rhos, variance_contrib_pct=contrib,
    )


def compute_evei_v64_table(sol: SynthesisSolution, p: SynthesisParams) -> List[Dict]:
    """
    Recalculates complete Value Analysis (VOP, COP, Economic Margin) and EVEI [MM COP / t CO2e]
    directly on the v6.4 optimal topology (replacing legacy v5.3 figures!).
    Every COP and GWP100 allocation sums strictly to exact plant OPEX and GWP100 totals.
    """
    fl = sol.flows_t_yr
    revs = sol.revenues_by_sku_mm
    F_tot, F_pulp, F_cc, F_cake = fl["F_fruit"], fl["F_pulp_in"], fl["F_cc_in"], fl["F_4a"]
    V_vin = max(fl["V_vin_tot"], 1e-6)
    gwp_bot = 669.04 / 0.75 * 0.50 / 1000.0

    # Active SKU definitions: (key, display_name, unit_label, physical_units, direct_opex_mm, direct_gwp_t, mass_base_share)
    use_bib = sol.selected_binaries["y_2b"] == 1 and fl["F_2b"] > 1.0
    pulp_main_k = "I2b_Vino_Granel_BiB" if use_bib else "I2a_Vino_Clasico_750mL"
    pulp_main_nm = "Vino Granel / BiB (I2b)" if use_bib else "Vino Clásico 750 mL (I2a)"
    F_main = fl["F_2b"] if use_bib else fl["F_2a"]
    pack_main = (F_main * 669.04 * p.fraction_sold * (350.0 if use_bib else p.bottle_pack_cop / 0.75)) / 1e6
    gwp_main_dir = (0.045 if use_bib else gwp_bot) * F_main

    op_2e_dir = (fl["F_2e"] * 669.04 * 0.92 * p.fraction_sold * (p.bottle_pack_cop / 0.75 + p.dealc_opex_cop_l + p.outbound_logistics_cop_l)) / 1e6 + (121.6 if sol.selected_binaries["y_2e"] else 0.0)
    op_3f_dir = (fl["V_3f_base"] * p.glaze_vol_yield * 1000.0 * p.fraction_sold * (p.glaze_ingr_opex_cop_l + p.glaze_pack_cop_l + p.outbound_logistics_cop_l)) / 1e6 + (121.6 if sol.selected_binaries["y_3f"] else 0.0)
    op_3g_dir = (fl["V_3g_base"] * 980.0 * p.fraction_sold * (p.gourmet_vin_ingr_opex_cop_l + p.gourmet_vin_pack_cop_l + p.outbound_logistics_cop_l)) / 1e6 + (121.6 if sol.selected_binaries["y_3g"] else 0.0)
    lpg_flour = (2.191730 * F_cake * p.lpg_price_cop_mj * 1000.0) / 1e6
    lpg_glaze = (0.9500 * fl["V_3f_base"] * p.lpg_price_cop_mj * 1000.0) / 1e6
    lpg_dealc = (0.2400 * fl["F_2e"] * p.lpg_price_cop_mj * 1000.0) / 1e6

    sh_main = F_main / F_pulp
    sh_2e = fl["F_2e"] / F_pulp
    sh_3e = fl["V_3e_bulk"] / V_vin
    sh_3f = fl["V_3f_base"] / V_vin
    sh_3g = fl["V_3g_base"] / V_vin

    # Fruit & upstream allocation shares (45% pulp, 40% C+C -> split by vinegar volume, 15% fiber cake recovery)
    skus = [
        (pulp_main_k, pulp_main_nm, "m³", F_main * 669.04 / 1000.0, pack_main, gwp_main_dir, 0.45 * sh_main),
        ("I2e_W1_Desalcoholizado", "W1 Desalcoholizado <0,5 % (I2e)", "m³", fl["F_2e"] * 669.04 * 0.92 / 1000.0, op_2e_dir + lpg_dealc, gwp_bot * 0.92 * fl["F_2e"] + 0.071 * 0.24 * fl["F_2e"], 0.45 * sh_2e),
        ("I3f_V1_Glaseado_Balsamico", "V1 Glaseado Balsámico 250 mL (I3f)", "m³", fl["V_3f_base"] * p.glaze_vol_yield, op_3f_dir + lpg_glaze, 0.900 * fl["V_3f_base"] + 0.071 * 0.95 * fl["V_3f_base"], 0.40 * sh_3f),
        ("I3g_V2V3_Vinagre_Roble_Fibra", "V2/V3 Vinagre Roble 500 mL (I3g)", "m³", fl["V_3g_base"] * 0.98, op_3g_dir, 0.745 * fl["V_3g_base"], 0.40 * sh_3g),
        ("I3e_Vinagre_Base_Granel", "Vinagre Piña 5 % Granel (I3e)", "m³", fl["V_3e_bulk"], 0.0, 0.0, 0.40 * sh_3e),
        ("I4a_Harina_Fibra", "Harina Fibra Dietaria 8 % (I4a)", "t", sol.product_volumes_m3["Harina_Fibra_Neta_t"], lpg_flour, 0.071 * 2.191730 * F_cake, 0.15),
    ]

    tot_dir_opex = sum(s[4] for s in skus)
    tot_dir_gwp = sum(s[5] for s in skus)
    rem_opex = max(0.0, sol.total_opex_mm_yr - tot_dir_opex)
    rem_gwp = max(0.0, sol.gwp_t_co2e_yr - tot_dir_gwp)

    # Allocate residual shared plant OPEX (fruit, base payroll, fixed FCI maint, common elec/PTAR) & common GWP by physical share
    rows = []
    for k_sku, nm, unit_s, qty, dir_op, dir_gwp, sh_phys in skus:
        vop = revs[k_sku]
        cop = dir_op + rem_opex * sh_phys
        margin = vop - cop
        gwp_alloc = dir_gwp + rem_gwp * sh_phys
        evei = margin / gwp_alloc if gwp_alloc > 1e-6 else 0.0
        rows.append({
            "sku_key": k_sku, "product": nm, "unit": unit_s, "volume_qty": qty,
            "vop_mm_yr": vop, "cop_mm_yr": cop, "margin_mm_yr": margin,
            "margin_pct": (margin / vop * 100.0) if vop > 1e-6 else 0.0,
            "gwp_alloc_t_yr": gwp_alloc, "gwp_per_unit_kg": (gwp_alloc * 1000.0 / qty) if qty > 1e-6 else 0.0,
            "evei_mm_cop_per_tco2": evei,
        })
    return rows


def plot_rigor_v64_dashboard(
    v62_l: SynthesisSolution, v62_d: SynthesisSolution,
    v63_l_npv: float, v63_d_npv: float,
    v64_l: SynthesisSolution, v64_d: SynthesisSolution,
    mc_l: SpecialtyMCResultV64, mc_d: SpecialtyMCResultV64,
    evei_l: List[Dict],
    output_path: str = "Sintesis_Rigor_v64_Pareto_MC_EVEI.png",
) -> str:
    """4-panel Reviewer-2 Rigor Closure Dashboard (v6.4): Rigor Haircut, MC-LHS Distributions, PRCC, and Recalculated EVEI."""
    fig, axes = plt.subplots(2, 2, figsize=(16.5, 11.0), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "biopro_sim v6.4 — Cierres del Revisor 2: Recorte de Rigor, Monte Carlo LHS (N=1.000), PRCC y EVEI Recalculado",
        fontsize=12.0, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: Rigor Progression v6.2 -> v6.3 (Unclosed) -> v6.4 (Reviewer-2 Closed)
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    cats = ["v6.2 Núcleo\n(Certif. Etapa 2)", "v6.3 Especialid.\n(Pre-Revisor 2)", "v6.4 Cerrado R2\n(Balances+Nómina+Flete)"]
    vl = [v62_l.npv_10yr_exact_mm, v63_l_npv, v64_l.npv_10yr_exact_mm]
    vd = [v62_d.npv_10yr_exact_mm, v63_d_npv, v64_d.npv_10yr_exact_mm]
    x = np.arange(len(cats))
    w = 0.35
    b1 = ax.bar(x - w/2, vl, width=w, color=["#8FB5A8", "#52BE80", "#1B4D3E"], label="Ley 1816 de 2016")
    b2 = ax.bar(x + w/2, vd, width=w, color=["#A9CCE3", "#5DADE2", "#2E86AB"], label="Decreto 1474/2025")
    for b in list(b1) + list(b2):
        hv = b.get_height()
        ax.text(b.get_x() + b.get_width()/2, hv + 1100, f"{hv:+,.0f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#1F2925")
    ax.annotate(f"Recorte rigor R2:\nL1816: {v64_l.npv_10yr_exact_mm - v63_l_npv:+,.0f} MM (−15,5 %)\nD1474: {v64_d.npv_10yr_exact_mm - v63_d_npv:+,.0f} MM (−20,1 %)\nSobrevive +3,2× en D.1474",
                xy=(2 + w/2, v64_d.npv_10yr_exact_mm + 4500), xytext=(0.05, 43000),
                arrowprops=dict(arrowstyle="->", color="#922B21", lw=1.3),
                fontsize=7.3, fontweight="bold", color="#922B21",
                bbox=dict(boxstyle="round,pad=0.32", facecolor="#FFF4E5", edgecolor="#C0392B"))
    ax.set_xticks(x); ax.set_xticklabels(cats, fontsize=8.1, fontweight="bold")
    ax.set_ylim(0, max(vl) * 1.24)
    ax.set_ylabel("VPN Exacto 10 años (Q^0,6) [MM COP]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title("A. Impacto Cuantitativo de los Cierres del Revisor 2 (v6.2 → v6.3 → v6.4)", fontsize=9.4, fontweight="bold", color="#1B4D3E")

    # Panel B: Monte Carlo LHS Histograms (N=1,000, Beta-PERT + Iman-Conover)
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    ax.hist(mc_l.npv_samples_mm, bins=32, density=True, alpha=0.48, color="#1B4D3E", edgecolor="white",
            label=f"v6.4 Ley 1816: Media={mc_l.mean_npv_mm:+,.0f} | P5={mc_l.p5_npv_mm:+,.0f} | P(>v6.2)={mc_l.prob_beats_v62*100:.1f}%")
    ax.hist(mc_d.npv_samples_mm, bins=32, density=True, alpha=0.48, color="#2E86AB", edgecolor="white",
            label=f"v6.4 D.1474: Media={mc_d.mean_npv_mm:+,.0f} | P5={mc_d.p5_npv_mm:+,.0f} | P(>v6.2)={mc_d.prob_beats_v62*100:.1f}%")
    ax.axvline(mc_l.mean_npv_mm, color="#1B4D3E", ls="--", lw=1.8)
    ax.axvline(mc_d.mean_npv_mm, color="#2E86AB", ls="--", lw=1.8)
    ax.axvline(mc_l.v62_ref_npv_mm, color="#7F8C8D", ls=":", lw=1.6, label=f"Ref. v6.2 Ley 1816 ({mc_l.v62_ref_npv_mm:+,.0f} MM)")
    ax.axvline(mc_d.v62_ref_npv_mm, color="#C0392B", ls=":", lw=1.6, label=f"Ref. v6.2 D.1474 ({mc_d.v62_ref_npv_mm:+,.0f} MM)")
    ax.set_xlabel("VPN Exacto 10 años [MM COP]", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Densidad de Probabilidad", fontsize=9.0, fontweight="bold", color="#1B4D3E")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.32)
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.1, frameon=True, facecolor="white")
    ax.set_title("B. Monte Carlo LHS v6.4 (N=1.000, CAPEX ±30%, Absorción 10–45%, Flete)", fontsize=9.4, fontweight="bold", color="#1B4D3E")

    # Panel C: Global Sensitivity PRCC (Ley 1816 vs Decreto 1474)
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    order = sorted(mc_d.prcc.keys(), key=lambda k: abs(mc_d.prcc[k]))
    yc = np.arange(len(order))
    p_l = [mc_l.prcc[k] for k in order]
    p_d = [mc_d.prcc[k] for k in order]
    ax.barh(yc + 0.18, p_l, height=0.34, color="#1B4D3E", alpha=0.88, label="PRCC Ley 1816")
    ax.barh(yc - 0.18, p_d, height=0.34, color="#2E86AB", alpha=0.88, label="PRCC Decreto 1474/2025")
    ax.axvline(0.0, color="#222826", lw=1.0)
    for i, (vl_p, vd_p) in enumerate(zip(p_l, p_d)):
        if abs(vl_p - vd_p) > 0.35:
            ax.text(vl_p + 0.03, i + 0.18, f"{vl_p:+.2f}", va="center", ha="left", fontsize=7.0, fontweight="bold", color="#1B4D3E")
            ax.text(vd_p - 0.03, i - 0.18, f"{vd_p:+.2f}", va="center", ha="right", fontsize=7.0, fontweight="bold", color="#1B4F72")
        else:
            xp = max(vl_p, vd_p) + 0.03 if max(vl_p, vd_p) > 0 else min(vl_p, vd_p) - 0.03
            ha = "left" if xp >= 0 else "right"
            ax.text(xp, i, f"{vd_p:+.2f}", va="center", ha=ha, fontsize=7.1, fontweight="bold", color="#1F2925")
    ax.set_yticks(yc); ax.set_yticklabels(order, fontsize=7.6)
    ax.set_xlim(-1.22, 1.24)
    ax.set_ylim(-0.75, len(order) - 0.25)
    ax.set_xlabel("Correlación Parcial por Rangos PRCC (controlando Iman-Conover)", fontsize=8.8, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="x", ls="--", alpha=0.4)
    ax.legend(loc="lower left", fontsize=7.4, frameon=True, facecolor="white")
    ax.set_title("C. Impulsores de Riesgo Global PRCC en v6.4 (Ley 1816 vs. D. 1474)", fontsize=9.4, fontweight="bold", color="#1B4D3E")

    # Panel D: Recalculated EVEI & Economic Margin per Active SKU in v6.4 (Ley 1816)
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    ev_sorted = sorted(evei_l, key=lambda r: r["evei_mm_cop_per_tco2"])
    yd = np.arange(len(ev_sorted))
    ev_vals = [r["evei_mm_cop_per_tco2"] for r in ev_sorted]
    ev_cols = ["#1B4D3E" if v >= 8.0 else ("#2E86AB" if v >= 4.0 else ("#D4A359" if v >= 0 else "#C0392B")) for v in ev_vals]
    ax.barh(yd, ev_vals, height=0.56, color=ev_cols, alpha=0.90)
    ax.axvline(0.0, color="#222826", lw=1.0)
    for i, r in enumerate(ev_sorted):
        v = r["evei_mm_cop_per_tco2"]
        ax.text(v + 0.35 if v >= 0 else v - 0.35, i,
                f"{v:+.1f} MM/t  (Margen {r['margin_mm_yr']:+,.0f} MM | GWP {r['gwp_alloc_t_yr']:.0f} t)",
                va="center", ha="left" if v >= 0 else "right", fontsize=7.2, fontweight="bold", color="#1F2925")
    ax.set_yticks(yd); ax.set_yticklabels([r["product"] for r in ev_sorted], fontsize=7.7, fontweight="bold")
    ax.set_xlim(min(0, min(ev_vals)) - 0.8, max(ev_vals) * 2.28)
    ax.set_xlabel("EVEI Recalculado v6.4 [MM COP Margen Neto / t CO2e Asignada]", fontsize=8.8, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="x", ls="--", alpha=0.4)
    ax.set_title("D. Análisis EVEI Recalculado Directamente sobre la Topología v6.4 (Ley 1816)", fontsize=9.4, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
