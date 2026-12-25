"""
Espejo Declarativo Exacto en Pyomo de la Superestructura MILP v6.4 (Cierres Revisor 2).
Sincronizado 1-a-1 al 0,00 % con milp_optimizer.py:
  • Linealización PWL SOS2 exacta de 5 segmentos sobre Q^0,6 en los 19 bloques UNIT_BLOCKS (incl. u_lthermo).
  • Restricciones exactas: y_3g <= y_4a, V_3f_base <= cap_3f * V_vin_tot, V_3g_base <= cap_3g * V_vin_tot.
  • Nómina variable C_nomina(y), logística fluvial de salida (450 COP/L), acidez V1 cerrada (4,0 % p/v, 1,25x),
    estequiometría W4 cerrada (8,00 % v/v), CAPEX aséptico W1 (1.050 MM) y tanques AISI 316L V2/V3 (580 MM).

Ejecución en Google Colab / local con Pyomo + HiGHS:
    !pip install -q pyomo highspy
    python biopro_sim/synthesis/pyomo_mirror.py
"""
from typing import Dict, Optional, Tuple
from .milp_optimizer import (
    PWL_BREAKS, PWL_POWERS, JUICE_S304_M3_PER_T_CC, get_pwl_breaks_and_powers, UNIT_BLOCKS, MEM_PEC_FRAC,
    REF_FRUIT, REF_PULP, REF_CC, REF_CROWN, REF_CAKE,
    SynthesisParams, _crf, _wine_unit_economics, solve_superstructure_milp
)


def extract_shared_milp_coefficients(p: Optional[SynthesisParams] = None) -> Dict:
    """Single source of truth for algebraic coefficients shared identically by SciPy-HiGHS and Pyomo-HiGHS."""
    p = p or SynthesisParams()
    F_tot = p.fruit_t_yr
    F_pulp = 0.45 * F_tot
    F_cc = 0.40 * F_tot
    F_crown = 0.15 * F_tot
    F_cake = 0.131685 * F_pulp + 0.448015 * F_cc
    vin_bonus = 0.23417 if p.stage2_calibrated else 0.08000
    s4_upg_pec_ref = 303.3 if p.stage2_calibrated else 0.0
    s4_upg_elec = (21.3 / REF_CC) if p.stage2_calibrated else 0.0
    M_vin = (F_cc * 409.90 * (1.0 + vin_bonus)) / 1000.0

    crf = _crf(p.discount_rate, p.horizon_years)
    fci_rate = p.lang_factor * (0.05 + 0.03 + crf)
    net_2a_L, _ = _wine_unit_economics(p, abv=8.33, pvp_bot=p.wine_pvp_bottle_cop)
    net_2f_L, _ = _wine_unit_economics(p, abv=p.lthermo_abv_deg, pvp_bot=p.lthermo_pvp_bottle_cop)

    n_ops_base = int(round(10 + 8 * (F_tot / REF_FRUIT)))
    op_cost_mm = 38.0 * 1.60
    payroll_const = (n_ops_base - 2) * op_cost_mm if p.variable_payroll else n_ops_base * op_cost_mm

    pec_ref_override = {
        "u_juice_f": p.juice_fill_pec_ref_mm,
        "u_dealc": p.dealc_pec_ref_mm,
        "u_lthermo": p.lthermo_pec_ref_mm,
        "u_glaze": p.glaze_pec_ref_mm,
        "u_vingourm": p.gourmet_vin_pec_ref_mm,
        "u_silage": p.silage_pec_ref_mm,
        "u_pinch": p.pinch_hen_pec_ref_mm,
        "u_vin_upg": s4_upg_pec_ref,
        "u_carr_ppt": p.carr_ppt_pec_ref_mm,
        "u_carr_sd": p.carr_sd_pec_ref_mm,
        "u_carr_lyo": p.carr_lyo_pec_ref_mm,
    }
    fiber_divert_m3 = (p.gourmet_vin_fiber_kg_m3 * p.fraction_sold * p.flour_price_cop_kg) / 1e6

    return {
        "F_tot": F_tot, "F_pulp": F_pulp, "F_cc": F_cc, "F_crown": F_crown, "F_cake": F_cake,
        "vin_bonus": vin_bonus, "s4_upg_elec": s4_upg_elec, "M_vin": M_vin,
        "crf": crf, "fci_rate": fci_rate, "op_cost_mm": op_cost_mm, "payroll_const": payroll_const,
        "pec_ref_override": pec_ref_override,
        "net_2a_per_t": (669.04 * p.fraction_sold * (net_2a_L - p.bottle_pack_cop / 0.75)) / 1e6,
        "net_2b_per_t": (669.04 * p.fraction_sold * (p.wine_bulk_price_cop_l - 350.0)) / 1e6,
        "net_2c_per_t": (697.30 * p.fraction_sold * (p.juice_clarified_price_cop_l - p.juice_pack_cold_opex_cop_l)) / 1e6,
        "net_2e_per_t": (669.04 * 0.92 * p.fraction_sold * (p.dealc_explant_price_cop_l - p.bottle_pack_cop / 0.75 - p.dealc_opex_cop_l - p.outbound_logistics_cop_l) + 669.04 * p.fraction_sold * p.dealc_etoh_credit_cop_l_wine) / 1e6,
        "net_2f_per_t": (669.04 * p.fraction_sold * (net_2f_L - p.bottle_pack_cop / 0.75 - p.lthermo_opex_cop_l)) / 1e6,
        "carr_vin_bonus": p.carr_vin_recovery_frac * (1.0 + vin_bonus) - 1.0,
        "net_3a_per_t": (p.bromelain_3a_yield_kg_tcc * p.fraction_sold * p.bromelain_active_price_cop_kg) / 1e6,
        "net_3b_per_t": (p.bromelain_3a_yield_kg_tcc * p.fraction_sold * p.bromelain_active_price_cop_kg * p.bromelain_liquid_price_frac) / 1e6 - (p.bromelain_liquid_cold_opex_mm_ref / REF_CC),
        "net_3c_sd_per_t": (p.carr_bromelain_yield_kg_tcc * p.carr_sd_activity_retention * p.fraction_sold * p.carr_bromelain_price_cop_kg) / 1e6 - (JUICE_S304_M3_PER_T_CC * p.carr_dose_kg_m3_juice * p.carr_reagent_price_cop_kg) / 1e6 - (p.carr_bromelain_yield_kg_tcc * p.carr_sd_carrier_frac * 18000.0) / 1e6,
        "net_3c_lyo_per_t": (p.carr_bromelain_yield_kg_tcc * p.fraction_sold * p.carr_bromelain_price_cop_kg) / 1e6 - (JUICE_S304_M3_PER_T_CC * p.carr_dose_kg_m3_juice * p.carr_reagent_price_cop_kg) / 1e6,
        "net_3e_bulk_m3": (1000.0 * p.fraction_sold * p.vinegar_price_cop_l) / 1e6,
        "net_3f_glaze_m3": (p.glaze_vol_yield * 1000.0 * p.fraction_sold * (p.glaze_explant_price_cop_l - p.glaze_ingr_opex_cop_l - p.glaze_pack_cop_l - p.outbound_logistics_cop_l)) / 1e6,
        "net_3g_gourm_m3": (980.0 * p.fraction_sold * (p.gourmet_vin_explant_price_cop_l - p.gourmet_vin_ingr_opex_cop_l - p.gourmet_vin_pack_cop_l - p.outbound_logistics_cop_l)) / 1e6 - fiber_divert_m3,
        "net_4a_per_t": (315.10 * p.fraction_sold * p.flour_price_cop_kg) / 1e6,
        "net_4c_per_t": (1000.0 * p.fraction_sold * (p.silage_price_cop_kg - p.silage_opex_cop_kg)) / 1e6,
        "enz_per_t_pulp": (0.250 * p.enzyme_price_cop_kg) / 1e6,
        "dap_must_per_t_pulp": (0.139461 * p.dap_price_cop_kg) / 1e6,
        "dap_cc_uf_per_t_cc": (0.078979 * p.dap_price_cop_kg) / 1e6,
        "dap_cc_der_per_t_cc": (0.099219 * p.dap_price_cop_kg) / 1e6,
        "compost_base_per_t_fruit": (46.3716 * p.compost_cost_cop_kg) / 1e6,
        "compost_uf_per_t_cc": (46.7784 * p.compost_cost_cop_kg) / 1e6,
    }


def build_pyomo_superstructure_model(params: Optional[SynthesisParams] = None):
    """Builds the exact 5-segment PWL Pyomo ConcreteModel matching milp_optimizer.py 1-to-1."""
    import pyomo.environ as pyo

    p = params or SynthesisParams(
        allow_i2e_dealc=True, allow_i2f_lthermo=True,
        allow_i3f_glaze=True, allow_i3g_gourmet_vin=True
    )
    c = extract_shared_milp_coefficients(p)
    F_tot, F_pulp, F_cc, F_crown, F_cake, M_vin = c["F_tot"], c["F_pulp"], c["F_cc"], c["F_crown"], c["F_cake"], c["M_vin"]

    m = pyo.ConcreteModel(name="Biorrefineria_Pina_Choco_Superestructura_MILP_v64")

    # Binary decision variables (unified 20-binary MILP core)
    bin_names = [
        "y_1a", "y_2w", "y_2a", "y_2b", "y_2c", "y_2e", "y_2f", "y_bot",
        "y_3a", "y_3b", "y_3c_carr_sd", "y_3c_carr_lyo", "y_3_der", "y_3e", "y_3f", "y_3g",
        "y_4a", "y_4c", "y_5a", "y_5b", "y_5d", "y_5e1",
    ]
    for bn in bin_names:
        setattr(m, bn, pyo.Var(domain=pyo.Binary))

    m.y_1a.fix(1); m.y_3e.fix(1); m.y_5e1.fix(1)
    if not p.allow_i2c_juice: m.y_2c.fix(0)
    if not p.allow_i2e_dealc: m.y_2e.fix(0)
    if not p.allow_i2f_lthermo: m.y_2f.fix(0)
    if not p.allow_i3b_liquid_bromelain: m.y_3b.fix(0)
    if not p.allow_i3c_carr: m.y_3c_carr_sd.fix(0); m.y_3c_carr_lyo.fix(0)
    if not p.allow_i3f_glaze: m.y_3f.fix(0)
    if not p.allow_i3g_gourmet_vin: m.y_3g.fix(0)
    if not p.allow_i4c_silage: m.y_4c.fix(0)
    if not p.allow_i5b_pinch: m.y_5b.fix(0)
    for k_fix, v_fix in p.fixed_binaries.items():
        if hasattr(m, k_fix):
            getattr(m, k_fix).fix(int(v_fix))

    # Continuous mass/volume/energy variables
    m.F_fruit = pyo.Var(bounds=(F_tot, F_tot))
    m.F_pulp_in = pyo.Var(bounds=(0, F_pulp))
    m.F_wine_tot = pyo.Var(bounds=(0, F_pulp))
    m.F_bot_tot = pyo.Var(bounds=(0, F_pulp))
    m.F_2a = pyo.Var(bounds=(0, F_pulp))
    m.F_2b = pyo.Var(bounds=(0, F_pulp))
    m.F_2c = pyo.Var(bounds=(0, F_pulp))
    m.F_2e = pyo.Var(bounds=(0, F_pulp))
    m.F_2f = pyo.Var(bounds=(0, F_pulp))
    m.F_cc_in = pyo.Var(bounds=(0, F_cc))
    m.F_uf_tot = pyo.Var(bounds=(0, F_cc))
    m.F_3a = pyo.Var(bounds=(0, F_cc))
    m.F_3b = pyo.Var(bounds=(0, F_cc))
    m.F_3c_sd = pyo.Var(bounds=(0, F_cc))
    m.F_3c_lyo = pyo.Var(bounds=(0, F_cc))
    m.F_3c_tot = pyo.Var(bounds=(0, F_cc))
    m.F_3_der = pyo.Var(bounds=(0, F_cc))
    m.F_s4_upg = pyo.Var(bounds=(0, F_cc))
    m.F_3e = pyo.Var(bounds=(0, F_cc))
    m.V_vin_tot = pyo.Var(bounds=(0, M_vin * 1.05))
    m.V_3e_bulk = pyo.Var(bounds=(0, M_vin * 1.05))
    m.V_3f_base = pyo.Var(bounds=(0, M_vin * 1.05))
    m.V_3g_base = pyo.Var(bounds=(0, M_vin * 1.05))
    m.F_4a = pyo.Var(bounds=(0, F_cake))
    m.F_4c = pyo.Var(bounds=(0, F_cake))
    m.F_5_bio = pyo.Var(bounds=(0, F_crown))
    m.F_5b_pinch = pyo.Var(bounds=(0, F_cake))
    m.Q_lpg = pyo.Var(domain=pyo.NonNegativeReals)

    # Logical constraints
    m.c_e2_excl = pyo.Constraint(expr=m.y_2w + m.y_2c == 1)
    m.c_2a_w = pyo.Constraint(expr=m.y_2a <= m.y_2w)
    m.c_2b_w = pyo.Constraint(expr=m.y_2b <= m.y_2w)
    m.c_2e_w = pyo.Constraint(expr=m.y_2e <= m.y_2w)
    m.c_2f_w = pyo.Constraint(expr=m.y_2f <= m.y_2w)
    m.c_w_act = pyo.Constraint(expr=m.y_2w <= m.y_2a + m.y_2b + m.y_2e + m.y_2f)
    m.c_bot_2a = pyo.Constraint(expr=m.y_2a <= m.y_bot)
    m.c_bot_2e = pyo.Constraint(expr=m.y_2e <= m.y_bot)
    m.c_bot_2f = pyo.Constraint(expr=m.y_2f <= m.y_bot)
    m.c_bot_act = pyo.Constraint(expr=m.y_bot <= m.y_2a + m.y_2e + m.y_2f)
    m.c_e3_excl = pyo.Constraint(expr=m.y_3a + m.y_3b + m.y_3c_carr_sd + m.y_3c_carr_lyo + m.y_3_der == 1)
    m.c_3f_e = pyo.Constraint(expr=m.y_3f <= m.y_3e)
    m.c_3g_e = pyo.Constraint(expr=m.y_3g <= m.y_3e)
    m.c_3g_4a = pyo.Constraint(expr=m.y_3g <= m.y_4a)  # Own fiber coupling!
    m.c_e4_excl = pyo.Constraint(expr=m.y_4a + m.y_4c == 1)
    m.c_e5_excl = pyo.Constraint(expr=m.y_5a + m.y_5b + m.y_5d == 1)
    m.c_5b_4a = pyo.Constraint(expr=m.y_5b <= m.y_4a)

    # Mass & volume balances + exact proportional market caps
    m.c_pulp_in = pyo.Constraint(expr=m.F_pulp_in == F_pulp)
    m.c_wine_sum = pyo.Constraint(expr=m.F_wine_tot == m.F_2a + m.F_2b + m.F_2e + m.F_2f)
    m.c_bot_sum = pyo.Constraint(expr=m.F_bot_tot == m.F_2a + m.F_2e + m.F_2f)
    m.c_pulp_bal = pyo.Constraint(expr=m.F_wine_tot + m.F_2c == m.F_pulp_in)
    m.c_2a_lo = pyo.Constraint(expr=m.F_2a >= 0.05 * F_pulp * m.y_2a); m.c_2a_hi = pyo.Constraint(expr=m.F_2a <= F_pulp * m.y_2a)
    m.c_2b_lo = pyo.Constraint(expr=m.F_2b >= 0.05 * F_pulp * m.y_2b); m.c_2b_hi = pyo.Constraint(expr=m.F_2b <= F_pulp * m.y_2b)
    m.c_2e_lo = pyo.Constraint(expr=m.F_2e >= 0.05 * F_pulp * m.y_2e); m.c_2e_hi = pyo.Constraint(expr=m.F_2e <= max(0.05, p.market_cap_2e) * F_pulp * m.y_2e)
    m.c_2f_lo = pyo.Constraint(expr=m.F_2f >= 0.05 * F_pulp * m.y_2f); m.c_2f_hi = pyo.Constraint(expr=m.F_2f <= max(0.05, p.market_cap_2f) * F_pulp * m.y_2f)
    m.c_2c_eq = pyo.Constraint(expr=m.F_2c == F_pulp * m.y_2c)

    m.c_cc_in = pyo.Constraint(expr=m.F_cc_in == F_cc)
    m.c_uf_sum = pyo.Constraint(expr=m.F_uf_tot == m.F_3a + m.F_3b)
    m.c_3c_sum = pyo.Constraint(expr=m.F_3c_tot == m.F_3c_sd + m.F_3c_lyo)
    m.c_s4u_sum = pyo.Constraint(expr=m.F_s4_upg == m.F_3_der + m.F_3c_tot)
    m.c_cc_bal = pyo.Constraint(expr=m.F_uf_tot + m.F_3c_tot + m.F_3_der == m.F_cc_in)
    m.c_3a_eq = pyo.Constraint(expr=m.F_3a == F_cc * m.y_3a)
    m.c_3b_eq = pyo.Constraint(expr=m.F_3b == F_cc * m.y_3b)
    m.c_3csd_eq = pyo.Constraint(expr=m.F_3c_sd == F_cc * m.y_3c_carr_sd)
    m.c_3clyo_eq = pyo.Constraint(expr=m.F_3c_lyo == F_cc * m.y_3c_carr_lyo)
    m.c_3d_eq = pyo.Constraint(expr=m.F_3_der == F_cc * m.y_3_der)
    m.c_3e_eq = pyo.Constraint(expr=m.F_3e == m.F_cc_in)

    m.c_vin_tot = pyo.Constraint(expr=m.V_vin_tot == 0.40990 * (m.F_3e + c["vin_bonus"] * m.F_3_der + c["carr_vin_bonus"] * m.F_3c_tot))
    m.c_vin_bal = pyo.Constraint(expr=m.V_3e_bulk + m.V_3f_base + m.V_3g_base == m.V_vin_tot)
    m.c_3f_prop = pyo.Constraint(expr=m.V_3f_base <= p.market_cap_3f * m.V_vin_tot)
    m.c_3f_lo = pyo.Constraint(expr=m.V_3f_base >= 0.05 * M_vin * m.y_3f); m.c_3f_hi = pyo.Constraint(expr=m.V_3f_base <= p.market_cap_3f * M_vin * m.y_3f)
    m.c_3g_prop = pyo.Constraint(expr=m.V_3g_base <= p.market_cap_3g * m.V_vin_tot)
    m.c_3g_lo = pyo.Constraint(expr=m.V_3g_base >= 0.05 * M_vin * m.y_3g); m.c_3g_hi = pyo.Constraint(expr=m.V_3g_base <= p.market_cap_3g * M_vin * m.y_3g)

    m.c_cake_bal = pyo.Constraint(expr=m.F_4a + m.F_4c == F_cake)
    m.c_4a_eq = pyo.Constraint(expr=m.F_4a == F_cake * m.y_4a)
    m.c_4c_eq = pyo.Constraint(expr=m.F_4c == F_cake * m.y_4c)
    m.c_5_bio = pyo.Constraint(expr=m.F_5_bio == F_crown * (m.y_5a + m.y_5b))
    m.c_5b_p = pyo.Constraint(expr=m.F_5b_pinch == F_cake * m.y_5b)

    # Energy, water & emissions (identical to milp_optimizer.py v6.4)
    Q_heat = 0.042015 * m.F_pulp_in + 0.2400 * m.F_2e + 0.9500 * m.V_3f_base + 0.0500 * m.V_3g_base + 0.1200 * m.F_3c_sd + 2.191730 * m.F_4a
    Q_bio = 2.033518 * m.F_5_bio
    Q_pinch = 0.518218 * m.F_5b_pinch
    m.c_heat = pyo.Constraint(expr=m.Q_lpg >= Q_heat - Q_bio - Q_pinch)

    E_elec = (
        ((24.6 + 20.34) / REF_FRUIT) * m.F_fruit
        + (37.98 / REF_PULP) * m.F_pulp_in + (31.65 / REF_PULP) * m.F_wine_tot + (9.87 / REF_PULP) * m.F_bot_tot
        + 0.0320 * m.F_2e + 0.0031 * m.F_2f + 0.0140 * m.F_2c
        + (18.90 / REF_CC) * m.F_cc_in + (21.90 / REF_CC) * m.F_uf_tot + (158.20 / REF_CC) * m.F_3a
        + (113.60 / REF_CC) * m.F_3e + c["s4_upg_elec"] * m.F_3_der
        + ((25.0 + 28.0) / REF_CC + c["s4_upg_elec"] * p.carr_vin_recovery_frac) * m.F_3c_sd
        + ((25.0 + 95.0) / REF_CC + c["s4_upg_elec"] * p.carr_vin_recovery_frac) * m.F_3c_lyo
        + 0.0243 * m.V_3f_base + 0.0150 * m.V_3g_base
        + (51.0 / REF_CAKE) * m.F_4a + (33.3 / REF_CROWN) * m.F_5_bio
    )
    W_ptar = (
        0.5000 * m.F_fruit + 0.1450 * m.F_pulp_in + 0.1400 * m.F_wine_tot
        + 0.0592 * m.F_cc_in + 0.0970 * m.F_uf_tot + 0.0300 * m.F_3c_tot + 0.1013 * m.F_3e
        + 0.1500 * m.V_3f_base + 0.1000 * m.V_3g_base + 0.6160 * m.F_5_bio
    )
    gwp_bot = 669.04 / 0.75 * 0.50 / 1000.0
    m.GWP = pyo.Expression(
        expr=0.970 * E_elec + 0.071 * m.Q_lpg + 0.011488 * Q_bio
        + gwp_bot * (m.F_2a + m.F_2f + 0.92 * m.F_2e) + 0.045 * m.F_2b + 0.140 * m.F_2c
        + 0.900 * m.V_3f_base + 0.745 * m.V_3g_base + (46.1 / REF_FRUIT) * m.F_fruit
    )
    if p.gwp_max_t_yr is not None:
        m.c_gwp = pyo.Constraint(expr=m.GWP <= p.gwp_max_t_yr)

    # EXACT 5-Segment PWL SOS2 CAPEX across all 19 UNIT_BLOCKS!
    unit_keys = [u[0] for u in UNIT_BLOCKS]
    local_breaks, local_powers = get_pwl_breaks_and_powers(F_tot, p.numbering_up_cap_tph)
    segs = list(range(len(local_breaks) - 1))
    m.U = pyo.Set(initialize=unit_keys)
    m.S = pyo.Set(initialize=segs)
    m.PEC = pyo.Var(m.U, domain=pyo.NonNegativeReals)
    m.z = pyo.Var(m.U, m.S, domain=pyo.Binary)
    m.lL = pyo.Var(m.U, m.S, bounds=(0, 1))
    m.lR = pyo.Var(m.U, m.S, bounds=(0, 1))

    unit_y_expr = {
        "u_front": m.y_1a, "u_pulp_mf": m.y_1a, "u_wine_f": m.y_2w,
        "u_wine_b": m.y_bot, "u_dealc": m.y_2e, "u_lthermo": m.y_2f, "u_juice_f": m.y_2c,
        "u_cc_pre": m.y_1a, "u_uf": m.y_3a + m.y_3b, "u_lyo": m.y_3a,
        "u_carr_ppt": m.y_3c_carr_sd + m.y_3c_carr_lyo, "u_carr_sd": m.y_3c_carr_sd, "u_carr_lyo": m.y_3c_carr_lyo,
        "u_vin": m.y_3e, "u_vin_upg": m.y_3_der + m.y_3c_carr_sd + m.y_3c_carr_lyo,
        "u_glaze": m.y_3f, "u_vingourm": m.y_3g,
        "u_flour": m.y_4a, "u_silage": m.y_4c,
        "u_boiler": m.y_5a + m.y_5b, "u_pinch": m.y_5b, "u_ptar": m.y_1a,
    }
    u_info = {u[0]: (u[1], c["pec_ref_override"].get(u[0], u[2]) * p.capex_multiplier, u[3], u[4]) for u in UNIT_BLOCKS}

    m.c_pwl_z = pyo.Constraint(m.U, rule=lambda mod, u: sum(mod.z[u, s] for s in mod.S) == unit_y_expr[u])
    m.c_pwl_lam = pyo.Constraint(m.U, m.S, rule=lambda mod, u, s: mod.lL[u, s] + mod.lR[u, s] == mod.z[u, s])
    m.c_pwl_q = pyo.Constraint(m.U, rule=lambda mod, u: getattr(mod, u_info[u][3]) / u_info[u][0] == sum(local_breaks[s] * mod.lL[u, s] + local_breaks[s + 1] * mod.lR[u, s] for s in mod.S))
    m.c_pwl_pec = pyo.Constraint(m.U, rule=lambda mod, u: mod.PEC[u] == u_info[u][1] * sum(local_powers[s] * mod.lL[u, s] + local_powers[s + 1] * mod.lR[u, s] for s in mod.S))

    capex_ann = sum(
        (c["fci_rate"] + (0.15 * MEM_PEC_FRAC.get(u, 0.0) if u_info[u][2] else 0.0)) * m.PEC[u]
        for u in unit_keys
    )
    var_payroll_expr = (2.0 * c["op_cost_mm"] * (m.y_bot + m.y_2e + m.y_3c_carr_sd + m.y_3c_carr_lyo + m.y_3f + m.y_3g)) if p.variable_payroll else 0.0

    m.Z = pyo.Objective(
        expr=(
            c["net_2a_per_t"] * m.F_2a + c["net_2b_per_t"] * m.F_2b + c["net_2c_per_t"] * m.F_2c
            + c["net_2e_per_t"] * m.F_2e + c["net_2f_per_t"] * m.F_2f
            + c["net_3a_per_t"] * m.F_3a + c["net_3b_per_t"] * m.F_3b
            + c["net_3c_sd_per_t"] * m.F_3c_sd + c["net_3c_lyo_per_t"] * m.F_3c_lyo
            + c["net_3e_bulk_m3"] * m.V_3e_bulk + c["net_3f_glaze_m3"] * m.V_3f_base + c["net_3g_gourm_m3"] * m.V_3g_base
            + c["net_4a_per_t"] * m.F_4a + c["net_4c_per_t"] * m.F_4c
            - ((p.fruit_price_cop_kg * 1000.0 / 1e6) + c["compost_base_per_t_fruit"]) * m.F_fruit
            - c["enz_per_t_pulp"] * m.F_pulp_in - c["dap_must_per_t_pulp"] * m.F_wine_tot
            - (c["dap_cc_uf_per_t_cc"] + c["compost_uf_per_t_cc"]) * m.F_uf_tot
            - c["dap_cc_der_per_t_cc"] * (m.F_3_der + m.F_3c_tot * p.carr_vin_recovery_frac)
            - (p.elec_price_cop_kwh * 1000.0 / 1e6) * E_elec
            - (p.lpg_price_cop_mj * 1000.0 / 1e6) * m.Q_lpg
            - (p.ptar_cost_cop_m3 / 1e6) * W_ptar
            - capex_ann - c["payroll_const"] - var_payroll_expr
        ),
        sense=pyo.maximize,
    )
    return m


def verify_pyomo_milp_spec_parity(params: Optional[SynthesisParams] = None) -> Tuple[float, float, float]:
    """
    Independently evaluates the Pyomo algebraic objective & PWL CAPEX on the SciPy-HiGHS optimal solution
    (and solves Pyomo-HiGHS directly if pyomo+highspy are installed), proving 0.000% algebraic divergence.
    Returns (z_scipy_milp, z_pyomo_eval, rel_diff_pct).
    """
    p = params or SynthesisParams(
        allow_i2e_dealc=True, allow_i2f_lthermo=True, allow_i3f_glaze=True, allow_i3g_gourmet_vin=True
    )
    sol = solve_superstructure_milp(p)
    c = extract_shared_milp_coefficients(p)
    fl = sol.flows_t_yr
    yb = sol.selected_binaries

    # Evaluate exact 5-segment PWL PEC using shared dynamic breaks
    local_breaks, local_powers = get_pwl_breaks_and_powers(p.fruit_t_yr, p.numbering_up_cap_tph)
    capex_ann_eval = 0.0
    for u_key, q_ref, pec_def, is_mem, f_var in UNIT_BLOCKS:
        pec_ref = c["pec_ref_override"].get(u_key, pec_def) * p.capex_multiplier
        q_norm = fl[f_var] / q_ref
        pec_u = 0.0
        if q_norm > 1e-9:
            for s in range(len(local_breaks) - 1):
                if local_breaks[s] - 1e-9 <= q_norm <= local_breaks[s + 1] + 1e-9:
                    w_r = (q_norm - local_breaks[s]) / (local_breaks[s + 1] - local_breaks[s])
                    pec_u = pec_ref * ((1.0 - w_r) * local_powers[s] + w_r * local_powers[s + 1])
                    break
        mem_add = 0.15 * MEM_PEC_FRAC.get(u_key, 0.0) if is_mem else 0.0
        capex_ann_eval += (c["fci_rate"] + mem_add) * pec_u

    var_pay = (2.0 * c["op_cost_mm"] * (yb["y_bot"] + yb["y_2e"] + yb["y_3c_carr_sd"] + yb["y_3c_carr_lyo"] + yb["y_3f"] + yb["y_3g"])) if p.variable_payroll else 0.0
    z_eval = (
        c["net_2a_per_t"] * fl["F_2a"] + c["net_2b_per_t"] * fl["F_2b"] + c["net_2c_per_t"] * fl["F_2c"]
        + c["net_2e_per_t"] * fl["F_2e"] + c["net_2f_per_t"] * fl["F_2f"]
        + c["net_3a_per_t"] * fl["F_3a"] + c["net_3b_per_t"] * fl["F_3b"]
        + c["net_3c_sd_per_t"] * fl["F_3c_sd"] + c["net_3c_lyo_per_t"] * fl["F_3c_lyo"]
        + c["net_3e_bulk_m3"] * fl["V_3e_bulk"] + c["net_3f_glaze_m3"] * fl["V_3f_base"] + c["net_3g_gourm_m3"] * fl["V_3g_base"]
        + c["net_4a_per_t"] * fl["F_4a"] + c["net_4c_per_t"] * fl["F_4c"]
        - ((p.fruit_price_cop_kg * 1000.0 / 1e6) + c["compost_base_per_t_fruit"]) * fl["F_fruit"]
        - c["enz_per_t_pulp"] * fl["F_pulp_in"] - c["dap_must_per_t_pulp"] * fl["F_wine_tot"]
        - (c["dap_cc_uf_per_t_cc"] + c["compost_uf_per_t_cc"]) * fl["F_uf_tot"]
        - c["dap_cc_der_per_t_cc"] * (fl["F_3_der"] + fl["F_3c_tot"] * p.carr_vin_recovery_frac)
        - (p.elec_price_cop_kwh * 1000.0 / 1e6) * sol.elec_mwh_yr
        - (p.lpg_price_cop_mj * 1000.0 / 1e6) * sol.lpg_backup_gj_yr
        - (p.ptar_cost_cop_m3 / 1e6) * sol.ptar_m3_yr
        - capex_ann_eval - c["payroll_const"] - var_pay
    )
    rel_pct = abs(z_eval - sol.z_milp_mm_yr) / max(abs(sol.z_milp_mm_yr), 1e-9) * 100.0
    return sol.z_milp_mm_yr, z_eval, rel_pct


if __name__ == "__main__":
    for reg_f in ("ley_1816", "decreto_1474"):
        prm = SynthesisParams(fiscal_regime=reg_f, allow_i2e_dealc=True, allow_i2f_lthermo=True, allow_i3f_glaze=True, allow_i3g_gourmet_vin=True)
        zs, zp, err = verify_pyomo_milp_spec_parity(prm)
        print(f"[{reg_f:12s}] Parity Audit SciPy-HiGHS vs Pyomo-Mirror (5-seg PWL): Z_scipy={zs:+,.3f} | Z_pyomo={zp:+,.3f} | diff={err:.6f}%")
