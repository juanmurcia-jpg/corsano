from dataclasses import dataclass, field
from typing import Dict, List, Optional
import numpy as np


@dataclass
class EquipmentCostItem:
    proc_ids: str
    description: str
    section: str
    pec_mm_cop: float            # Purchased Equipment Cost [MM COP]
    is_membrane: bool = False    # True -> 15%/yr membrane replacement cost
    provenance: str = "[C]"      # [T], [C], [L], [S]


@dataclass
class TEAParameters:
    """
    Colombian TEA assumptions harmonized with Thesis Appendix B & Burk templates.
    All monetary values in COP or MM COP (millions of Colombian Pesos).
    """
    # Capital, Indexation (CEPCI / TRM) & Finance
    base_year: int = 2026                    # Base currency year [T]
    cepci_base: float = 800.0                # Chemical Engineering Plant Cost Index reference [L/S]
    trm_cop_usd: float = 4150.0              # Exchange rate reference [COP/USD] [T]
    lang_factor: float = 3.14                # Equivalent Lang factor (Sinnott & Towler / thesis) [L]
    working_capital_months: float = 1.0      # 1 month of cash OPEX [S]
    discount_rate: float = 0.10              # 10% real WACC/TMAR [S]
    horizon_years: int = 10                  # 10 operating years [S]
    year1_ramp_up: float = 0.50              # 50% capacity in Year 1 [S]
    fraction_sold: float = 0.95              # 95% of production sold [S]
    maintenance_frac_fci: float = 0.05       # 5% FCI/yr [L]
    insurance_local_tax_fci: float = 0.03    # 3% FCI/yr [L]
    membrane_repl_frac: float = 0.15         # 15%/yr of membrane module PEC [L]

    # Raw materials & Utilities
    fruit_price_cop_kg: float = 400.0        # Reject fruit delivered [S]
    elec_price_cop_kwh: float = 1400.0       # Off-grid diesel genset (33% ef.) [S]
    lpg_price_cop_mj: float = 159.0          # LPG backup heat (85% ef.) [S]
    ptar_cost_cop_m3: float = 2500.0         # Electrocoagulation + wetland [S]
    compost_cost_cop_kg: float = 30.0        # Unused sludges/retentates [S]
    enzyme_price_cop_kg: float = 120000.0    # Pectinase/cellulase prep [S]
    dap_price_cop_kg: float = 5500.0         # Diammonium phosphate [S]
    bottle_pack_cop: float = 2400.0          # 750 mL glass bottle + cap + label + case [S]

    # Product Market Prices
    wine_pvp_bottle_cop: float = 16000.0     # Retail price 750 mL bottle [S]
    wine_dist_margin: float = 0.35           # Distribution & retail margin on factory price [S]
    wine_abv_deg: float = 8.33               # Alcoholic degree (% v/v) [T]
    wine_bulk_price_cop_l: float = 3000.0    # Bulk wine fallback (no excise) [S]
    vinegar_price_cop_l: float = 2200.0      # Bulk 5% pineapple vinegar [S]
    flour_price_cop_kg: float = 12000.0      # Dietary fiber flour [S]
    bromelain_active_price_cop_kg: float = 300000.0  # Active bromelain equivalent [S]
    bromelain_active_kg_per_t_fruit: float = 0.30    # Thesis Table 2.1.3: 1,844 kg/6,146 t [L]

    # Taxes (Colombia)
    # Regime 1: Ley 1816 de 2016 (2026 rates)
    wine_excise_spec_ley1816: float = 243.0  # COP per degree per 750 mL [T]
    wine_excise_adv_ley1816: float = 0.20    # 20% ad valorem [T]
    wine_vat: float = 0.05                   # 5% VAT on wine [T]
    # Regime 2: Decreto 1474 de 2025 / Sentencia C-079 de 2026
    wine_excise_spec_d1474: float = 750.0    # COP per degree per 750 mL [T]
    wine_excise_adv_d1474: float = 0.35      # 35% ad valorem [T]
    income_tax_rate: float = 0.35            # Art. 240 ET (general corporate rate) [T]
    zomac_discount_factor: float = 1.00      # 1.0 = full 35%; 0.25 = ZOMAC MSME extension scenario

    # Payroll & Social (Colombian labor + full benefits ~1.52x base + supervision 0.6x)
    direct_operators_plant: int = 18         # 2 shifts S1-S3 + 24/7 S4-S5 + enzyme ops
    direct_jobs_collection: int = 4          # Fruit/logistics coordination in Bajo Atrato
    annual_cost_per_op_mm_cop: float = 38.0  # Loaded Colombian operator cost/yr [S]
    supervision_factor: float = 0.60         # Supervision = 0.6 x direct labor [L]
    frac_local_payroll: float = 0.90         # 90% hired in Bajo Atrato [S]
    frac_local_nonfruit_inputs: float = 0.30 # 30% local services/inputs [S]


@dataclass
class TEAScenarioResult:
    scenario_name: str
    fiscal_regime: str
    pec_mm_cop: float
    fci_mm_cop: float
    working_capital_mm_cop: float
    total_capex_mm_cop: float
    revenues_by_product_mm: Dict[str, float]
    gross_revenue_mm_cop: float
    wine_excise_mm_cop: float
    net_revenue_mm_cop: float
    opex_breakdown_mm: Dict[str, float]
    total_opex_mm_cop: float
    ebitda_mm_cop: float
    annual_margin_mm_cop: float
    npv_mm_cop: float
    irr_pct: float
    mirr_pct: float
    payback_years: float
    direct_jobs: int
    value_retained_territory_mm_cop: float
    cash_flows_mm: List[float]


def build_escala_b_catalog() -> List[EquipmentCostItem]:
    """
    Colombian TRL-9 Purchased Equipment Cost (PEC) catalog for Escala B (6,146 t/yr),
    anchored directly to Table 3.1 of the dissertation.
    """
    return [
        EquipmentCostItem("P-101", "Línea recepción, lavado, pelado y descorazonado (3 t/h)", "S1_FrontEnd", 350.0, False, "[C]"),
        EquipmentCostItem("P-201+P-202", "Macerador enzimático (3 m3) + Prensa banda pulpa (2 t/h)", "S2_Vino", 410.0, False, "[C]"),
        EquipmentCostItem("P-203", "Centrífuga de discos pre-clarificación mosto (2 m3/h)", "S2_Vino", 240.0, False, "[C]"),
        EquipmentCostItem("P-204", "Microfiltración tangencial cerámica 0,2 um (35 m2, sin SO2)", "S2_Vino", 520.0, True, "[C]"),
        EquipmentCostItem("P-205", "Tanque pulmón aséptico mosto (10 m3 + N2/bomba)", "S2_Vino", 55.0, False, "[C]"),
        EquipmentCostItem("P-206–P-208", "Bodega de vino (2x10 m3 Stagger + chiller + centríf. + filtro)", "S2_Vino", 534.0, False, "[C]"),
        EquipmentCostItem("P-209", "Línea de embotellado 750 mL (1.500 bot/h)", "S2_Vino", 620.0, False, "[C]"),
        EquipmentCostItem("P-301+P-302", "Triturador + Prensa banda dedicada Cáscara+Corazón (2 t/h)", "S3_Bromelina_UF", 290.0, False, "[C]"),
        EquipmentCostItem("P-303", "Centrífuga clarificación previa UF (1,5 m3/h)", "S3_Bromelina_UF", 210.0, False, "[C]"),
        EquipmentCostItem("P-304+P-305", "Módulo UF Cerámica 2 etapas (UF-1 25 m2 + UF-2 35 m2)", "S3_Bromelina_UF", 1150.0, True, "[C/L]"),
        EquipmentCostItem("P-306", "Liofilizador industrial de bromelina (500 L/lote)", "S3_Bromelina_UF", 1490.0, False, "[C/S]"),
        EquipmentCostItem("P-401–P-403", "Bodega de jugos permeado (6 m3 + 2x5 m3 Stagger + centríf.)", "S4_Vinagre_Secuencial", 260.0, False, "[C]"),
        EquipmentCostItem("P-404–P-406", "Acetificador sumergido 6 m3 (+ genset emerg., chiller, MF 6 m2, tanque)", "S4_Vinagre_Secuencial", 1450.0, False, "[C]"),
        EquipmentCostItem("P-501+P-502", "Secador de banda continuo (200 kg agua/h) + Molino harina", "S5_Harina_Servicios", 820.0, False, "[C]"),
        EquipmentCostItem("P-503", "Caldera de biomasa de coronas (180 kWt + astillador)", "S5_Harina_Servicios", 340.0, False, "[C]"),
        EquipmentCostItem("P-504+P-505", "PTAR (Electrocoagulación Al + Humedal subsuperficial híbrido)", "S5_Harina_Servicios", 240.0, False, "[S]"),
    ]


def _compute_irr(cfs: List[float]) -> float:
    """Robust Newton/bisection IRR solver returning decimal (or NaN if no sign change)."""
    arr = np.array(cfs, dtype=float)
    if np.all(arr >= 0) or np.all(arr <= 0):
        return float("nan")
    def npv_at(r):
        return sum(cf / ((1.0 + r) ** t) for t, cf in enumerate(arr))
    lo, hi = -0.80, 5.0
    f_lo, f_hi = npv_at(lo), npv_at(hi)
    if f_lo * f_hi > 0:
        return float("nan")
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        f_mid = npv_at(mid)
        if abs(f_mid) < 1e-6:
            return mid
        if f_lo * f_mid < 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return 0.5 * (lo + hi)


def _compute_mirr(cfs: List[float], finance_rate: float = 0.10, reinvest_rate: float = 0.10) -> float:
    n = len(cfs) - 1
    pv_neg = sum(-cf / ((1.0 + finance_rate) ** t) for t, cf in enumerate(cfs) if cf < 0)
    fv_pos = sum(cf * ((1.0 + reinvest_rate) ** (n - t)) for t, cf in enumerate(cfs) if cf > 0)
    if pv_neg <= 0 or fv_pos <= 0:
        return float("nan")
    return (fv_pos / pv_neg) ** (1.0 / n) - 1.0


def run_tea_analysis(
    sim_res: Dict,
    params: Optional[TEAParameters] = None,
    catalog: Optional[List[EquipmentCostItem]] = None,
    scenario_name: str = "Base Escala B (Ley 1816)",
    fiscal_regime: str = "ley_1816",          # 'ley_1816' or 'decreto_1474'
    wine_bottled_share: float = 1.0,          # 1.0 = 100% bottled; <1.0 = rest sold bulk (no excise)
    wine_bottle_cap: Optional[int] = None,    # Optional annual cap on bottled wine sales
    n_batches: int = 265,
) -> TEAScenarioResult:
    """
    Executes full Techno-Economic Assessment strictly over the mass & energy balance
    produced by biopro_sim (Heinzle single-balance principle).
    """
    p = params or TEAParameters()
    cat = catalog or build_escala_b_catalog()

    # Extract streams from biopro_sim result
    smap = {s.id: s for s in sim_res["streams"]}
    es = sim_res["energy_summary"]

    fruit_t_yr = smap["S-101"].annual_mass_t(n_batches)
    wine_m3_yr = smap["S-207"].annual_volume_m3(n_batches)
    total_bottles_prod = wine_m3_yr * 1000.0 / 0.75
    vinegar_m3_yr = smap["S-405"].annual_volume_m3(n_batches)
    flour_t_yr = smap["S-503"].annual_mass_t(n_batches)
    # Active bromelain equivalent grounded in Thesis Table 2.1.3 (0.30 kg active / t fruit = 1,844 kg/yr at 6,146 t)
    bromelain_active_kg_yr = fruit_t_yr * p.bromelain_active_kg_per_t_fruit

    # Capital Investment (CAPEX)
    pec_mm = sum(item.pec_mm_cop for item in cat)
    fci_mm = pec_mm * p.lang_factor
    mem_pec_mm = sum(item.pec_mm_cop for item in cat if item.is_membrane)

    # Wine sales split (bottled vs bulk)
    if wine_bottle_cap is not None:
        bottles_sold = min(total_bottles_prod * p.fraction_sold, float(wine_bottle_cap))
        bulk_wine_l_sold = max(0.0, (total_bottles_prod * p.fraction_sold - bottles_sold) * 0.75)
    else:
        bottles_sold = total_bottles_prod * p.fraction_sold * wine_bottled_share
        bulk_wine_l_sold = total_bottles_prod * p.fraction_sold * (1.0 - wine_bottled_share) * 0.75

    # Wine pricing & excise math (exact Colombian structure)
    # Retail PVP = Factory_Price * (1 + dist_margin) * (1 + VAT) -> approx factory ex-plant before excise = PVP / ((1+0.35)*(1+0.05))
    factory_price_bot = p.wine_pvp_bottle_cop / ((1.0 + p.wine_dist_margin) * (1.0 + p.wine_vat))
    if fiscal_regime == "ley_1816":
        excise_per_bot = p.wine_excise_spec_ley1816 * p.wine_abv_deg + p.wine_excise_adv_ley1816 * factory_price_bot
    elif fiscal_regime == "decreto_1474":
        excise_per_bot = p.wine_excise_spec_d1474 * p.wine_abv_deg + p.wine_excise_adv_d1474 * factory_price_bot
    else:
        raise ValueError(f"Unknown fiscal_regime '{fiscal_regime}'")

    # Annual Revenues (at 100% operating year, 95% sold) [MM COP]
    rev_wine_gross = (bottles_sold * factory_price_bot + bulk_wine_l_sold * p.wine_bulk_price_cop_l) / 1e6
    wine_excise_mm = (bottles_sold * excise_per_bot) / 1e6
    rev_wine_net = rev_wine_gross - wine_excise_mm

    rev_vinegar = (vinegar_m3_yr * 1000.0 * p.fraction_sold * p.vinegar_price_cop_l) / 1e6
    rev_flour = (flour_t_yr * 1000.0 * p.fraction_sold * p.flour_price_cop_kg) / 1e6
    rev_bromelain = (bromelain_active_kg_yr * p.fraction_sold * p.bromelain_active_price_cop_kg) / 1e6

    revs_by_prod = {
        "Vino de Piña (neto imp.)": rev_wine_net,
        "Harina de Fibra Dietaria": rev_flour,
        "Vinagre de Piña 5% (UF-2)": rev_vinegar,
        "Bromelina Activa Eq. (UF)": rev_bromelain,
    }
    gross_rev_mm = rev_wine_gross + rev_vinegar + rev_flour + rev_bromelain
    net_rev_mm = sum(revs_by_prod.values())

    # Annual OPEX [MM COP]
    opex_fruit = (fruit_t_yr * 1000.0 * p.fruit_price_cop_kg) / 1e6
    opex_pack = (bottles_sold * p.bottle_pack_cop) / 1e6
    opex_elec = (es["total_elec_mwh_yr"] * 1000.0 * p.elec_price_cop_kwh) / 1e6
    opex_lpg = (es["lpg_backup_gj_yr"] * 1000.0 * p.lpg_price_cop_mj) / 1e6
    # Enzymes (250 mg/kg on pulp) + DAP (200 mg/L on must & UF-2 permeate)
    enz_kg_yr = smap["S-201"].annual_mass_t(n_batches) * 0.25
    dap_kg_yr = (smap["S-205"].annual_volume_m3(n_batches) + smap["S-309"].annual_volume_m3(n_batches)) * 0.20
    opex_chem = (enz_kg_yr * p.enzyme_price_cop_kg + dap_kg_yr * p.dap_price_cop_kg) / 1e6
    # PTAR + composting of sludges/retentates (~400 t/yr)
    ptar_m3_yr = es.get("ptar_effluent_m3_yr", 4050.0)
    opex_ptar_waste = (ptar_m3_yr * p.ptar_cost_cop_m3 + 400000.0 * p.compost_cost_cop_kg) / 1e6

    opex_labor_direct = p.direct_operators_plant * p.annual_cost_per_op_mm_cop
    opex_supervision = opex_labor_direct * p.supervision_factor
    opex_payroll = opex_labor_direct + opex_supervision
    opex_maint = fci_mm * p.maintenance_frac_fci
    opex_ins_tax = fci_mm * p.insurance_local_tax_fci
    opex_membranes = mem_pec_mm * p.membrane_repl_frac

    opex_breakdown = {
        "Materia prima (piña rechazo)": opex_fruit,
        "Empaque botellas vino (750 mL)": opex_pack,
        "Electricidad ZNI (diésel)": opex_elec,
        "Calor respaldo GLP": opex_lpg,
        "Insumos bioproceso (enzimas/DAP)": opex_chem,
        "PTAR y compostaje lodos": opex_ptar_waste,
        "Nómina planta + supervisión": opex_payroll,
        "Mantenimiento (5% FCI)": opex_maint,
        "Seguros e impuestos locales (3% FCI)": opex_ins_tax,
        "Reposición membranas (15%/año)": opex_membranes,
    }
    total_opex_mm = sum(opex_breakdown.values())
    ebitda_mm = net_rev_mm - total_opex_mm

    # Capital charge margin (annualized equivalent)
    r = p.discount_rate
    n = p.horizon_years
    crf = (r * (1.0 + r) ** n) / ((1.0 + r) ** n - 1.0)
    annual_margin_mm = ebitda_mm - (fci_mm * crf)

    # Working capital (1 month of cash OPEX)
    wc_mm = total_opex_mm * (p.working_capital_months / 12.0)
    tot_capex_mm = fci_mm + wc_mm

    # 10-Year Discounted Cash Flow (Year 0 = investment; Years 1..10 = operation, Year 1 at 50% ramp-up)
    depr_yr = fci_mm / n
    eff_tax_rate = p.income_tax_rate * p.zomac_discount_factor
    cash_flows = [-tot_capex_mm]
    loss_carry = 0.0
    var_opex_mm = opex_fruit + opex_pack + opex_elec + opex_lpg + opex_chem + opex_ptar_waste
    fix_opex_mm = opex_payroll + opex_maint + opex_ins_tax + opex_membranes

    for yr in range(1, n + 1):
        load = p.year1_ramp_up if yr == 1 else 1.0
        rev_y = net_rev_mm * load
        opex_y = var_opex_mm * load + fix_opex_mm
        ebitda_y = rev_y - opex_y
        ebt = ebitda_y - depr_yr
        if ebt < 0:
            loss_carry += -ebt
            tax = 0.0
        else:
            used = min(loss_carry, ebt)
            loss_carry -= used
            tax = (ebt - used) * eff_tax_rate
        cf_y = ebitda_y - tax
        if yr == n:
            cf_y += wc_mm  # Working capital recovery at end of horizon
        cash_flows.append(cf_y)

    npv_mm = sum(cf / ((1.0 + r) ** t) for t, cf in enumerate(cash_flows))
    irr_val = _compute_irr(cash_flows)
    mirr_val = _compute_mirr(cash_flows, r, r)

    # Simple payback
    cum = cash_flows[0]
    payback = float("inf")
    for yr in range(1, n + 1):
        prev = cum
        cum += cash_flows[yr]
        if cum >= 0 and prev < 0:
            payback = (yr - 1) + (-prev / cash_flows[yr])
            break

    # Social Indicators (Heinzle Ch. 4.4 / Thesis Section 4.3 — same balance & payroll!)
    direct_jobs = p.direct_operators_plant + p.direct_jobs_collection
    val_retained_mm = (
        opex_fruit * 1.00
        + opex_payroll * p.frac_local_payroll
        + (opex_maint + opex_ptar_waste + opex_chem) * p.frac_local_nonfruit_inputs
    )

    return TEAScenarioResult(
        scenario_name=scenario_name,
        fiscal_regime=fiscal_regime,
        pec_mm_cop=pec_mm,
        fci_mm_cop=fci_mm,
        working_capital_mm_cop=wc_mm,
        total_capex_mm_cop=tot_capex_mm,
        revenues_by_product_mm=revs_by_prod,
        gross_revenue_mm_cop=gross_rev_mm,
        wine_excise_mm_cop=wine_excise_mm,
        net_revenue_mm_cop=net_rev_mm,
        opex_breakdown_mm=opex_breakdown,
        total_opex_mm_cop=total_opex_mm,
        ebitda_mm_cop=ebitda_mm,
        annual_margin_mm_cop=annual_margin_mm,
        npv_mm_cop=npv_mm,
        irr_pct=irr_val * 100.0 if not np.isnan(irr_val) else float("nan"),
        mirr_pct=mirr_val * 100.0 if not np.isnan(mirr_val) else float("nan"),
        payback_years=payback,
        direct_jobs=direct_jobs,
        value_retained_territory_mm_cop=val_retained_mm,
        cash_flows_mm=cash_flows,
    )
