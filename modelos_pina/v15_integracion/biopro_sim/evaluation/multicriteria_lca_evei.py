from dataclasses import dataclass
from typing import Dict, List
import numpy as np

from .heinzle_lca import run_cradle_to_gate_lca
from .tea import TEAParameters, TEAScenarioResult


@dataclass
class MulticriteriaLCAResult:
    functional_unit: str
    # Plant-level totals (Cradle-to-Gate, Boundary II)
    gwp_t_co2e_yr: float
    pm25_kg_yr: float
    acidification_kg_so2e_yr: float
    eutrophication_kg_po4e_yr: float
    net_water_footprint_m3_yr: float
    # Breakdown by source for each category
    pm25_breakdown_kg: Dict[str, float]
    acidif_breakdown_kg: Dict[str, float]
    eutroph_breakdown_kg: Dict[str, float]
    # ISO 14044 Allocation table across 4 coproducts (Economic vs Mass)
    allocation_table: List[Dict]
    # EVEI / Value Analysis per product stream (Sadhukhan et al., 2014)
    evei_table: List[Dict]


def run_multicriteria_lca_and_evei(
    sim_v52: Dict,
    tea_v52: TEAScenarioResult,
    params: TEAParameters = None,
    n_batches: int = 265,
) -> MulticriteriaLCAResult:
    """
    Reviewer 2 Major Fix #3:
    - Multicriteria ISO 14044 Cradle-to-Gate LCA (GWP100, PM2.5, Acidification, Eutrophication, Water)
      exposing local air-quality burden-shifting from biomass boiler + ZNI diesel.
    - Dual Multifunctional Allocation (Economic vs. Mass) across Wine, Flour, Vinegar, Bromelain.
    - Value Analysis (VOP, COP, Economic Margin) + EVEI ratio (MM COP net value per t CO2e).
    """
    p = params or TEAParameters()
    smap = {s.id: s for s in sim_v52["streams"]}
    pmap = {u.id: u for u in sim_v52["procedures"]}
    es = sim_v52["energy_summary"]

    lca_gwp = run_cradle_to_gate_lca(sim_v52, n_batches=n_batches)
    gwp_tot = lca_gwp.total_process_gwp_t_yr

    elec_kwh = es["total_elec_mwh_yr"] * 1000.0
    lpg_gj = es["lpg_backup_gj_yr"]
    bio_fuel_gj = es["biomass_heat_gj_yr"] / 0.80  # Fuel thermal input [GJ/yr]
    bottles_yr = smap["S-207"].annual_volume_m3(n_batches) * 1000.0 / 0.75
    cod_final_kg_yr = pmap["P-505"].cod_out_kg_batch * n_batches
    dap_kg_yr = (smap["S-205"].annual_volume_m3(n_batches) + smap["S-309"].annual_volume_m3(n_batches)) * 0.20

    # 1. Particulate Matter PM2.5 [kg PM2.5e/yr] (EPA AP-42 / Ecoinvent midpoint [L/S])
    #   - Diesel genset ZNI: 0.42 g PM2.5/kWh [L]
    #   - Biomass grate boiler (with multicyclone): 0.085 kg PM2.5/GJ fuel [L]
    #   - Glass bottles (0.45 g PM2.5/bottle upstream) [S]
    #   - LPG combustion: 0.002 kg/GJ [L]
    pm25_brk = {
        "Planta diésel ZNI (motores)": elec_kwh * 0.00042,
        "Caldera biomasa coronas (P-503)": bio_fuel_gj * 0.085,
        "Botellas vidrio (cadena aguas arriba)": bottles_yr * 0.00045,
        "Respaldo térmico GLP": lpg_gj * 0.002,
    }
    pm25_tot = sum(pm25_brk.values())

    # 2. Terrestrial Acidification [kg SO2e/yr] (TRACI/ReCiPe midpoint [L/S])
    #   - Diesel ZNI (NOx + SO2): 4.8 g SO2e/kWh [L]
    #   - Biomass boiler (NOx): 0.14 kg SO2e/GJ fuel [L]
    #   - Glass bottles (furnace NOx/SOx): 2.6 g SO2e/bottle [S]
    #   - LPG: 0.045 kg SO2e/GJ [L]
    acid_brk = {
        "Botellas vidrio (horno vidrio)": bottles_yr * 0.0026,
        "Planta diésel ZNI (NOx + SO2)": elec_kwh * 0.0048,
        "Caldera biomasa coronas (NOx)": bio_fuel_gj * 0.14,
        "Respaldo térmico GLP": lpg_gj * 0.045,
    }
    acid_tot = sum(acid_brk.values())

    # 3. Freshwater Eutrophication [kg PO4^3-e/yr] (CML/ReCiPe [L/S])
    #   - Residual COD in PTAR effluent (0.022 kg PO4e / kg COD) [L]
    #   - Upstream DAP nutrient + bottle manufacturing [S]
    eut_brk = {
        "Botellas vidrio + energía aguas arriba": bottles_yr * 0.00025 + elec_kwh * 0.00018,
        "Descarga remanente PTAR (P-505)": cod_final_kg_yr * 0.022,
        "Nutriente DAP (producción fósforo)": dap_kg_yr * 0.040,
    }
    eut_tot = sum(eut_brk.values())

    # 4. Net Water Footprint [m3/yr] (Freshwater intake minus freeze-dryer clean condensate reuse)
    wb = es["water_balance"]
    dil_water_m3 = max(0.0, smap["S-405"].annual_mass_t(n_batches) - smap["S-404F"].annual_mass_t(n_batches))
    fresh_intake = wb["wash_p101_m3_yr"] + wb["cip_units_m3_yr"] + dil_water_m3
    net_water_m3 = max(0.0, fresh_intake - wb["condensate_reusable_m3_yr"])

    # 5. ISO 14044 Multifunctional Allocation (Economic vs. Mass) across the 4 products
    fruit_t_yr = smap["S-101"].annual_mass_t(n_batches)
    revs = tea_v52.revenues_by_product_mm
    tot_rev = sum(revs.values())

    prod_specs = [
        ("Vino de Piña (8,33 % v/v)", "Vino de Piña (neto imp.)", smap["S-207"].annual_mass_t(n_batches), bottles_yr, "botella 750 mL"),
        ("Harina de Fibra Dietaria",  "Harina de Fibra Dietaria", smap["S-503"].annual_mass_t(n_batches), smap["S-503"].annual_mass_t(n_batches) * 1000.0, "kg harina"),
        ("Vinagre de Piña 5 %",       "Vinagre de Piña 5% (UF-2)", smap["S-405"].annual_mass_t(n_batches), smap["S-405"].annual_volume_m3(n_batches) * 1000.0, "L vinagre"),
        ("Bromelina Activa Eq.",      "Bromelina Activa Eq. (UF)", smap["S-308"].annual_mass_t(n_batches), fruit_t_yr * p.bromelain_active_kg_per_t_fruit, "kg brom. act."),
    ]
    tot_mass_prod = sum(x[2] for x in prod_specs)

    alloc_table = []
    evei_table = []
    # Direct section OPEX + allocated overhead to estimate COP per product for EVEI/Value Analysis
    ob = tea_v52.opex_breakdown_mm
    # Section-attributable direct costs + share of common FCI/fixed costs
    sec_pec = {"S2_Vino": 2369.0, "S3_Bromelina_UF": 3140.0, "S4_Vinagre_Secuencial": 1710.0, "S5_Harina_Servicios": 1545.0}
    tot_sec_pec = sum(sec_pec.values())
    common_fixed = ob["Nómina planta + supervisión"] + ob["Mantenimiento (5% FCI)"] + ob["Seguros e impuestos locales (3% FCI)"] + ob["Reposición membranas (15%/año)"] + ob["Electricidad ZNI (diésel)"] + ob["PTAR y compostaje lodos"]
    fruit_cost = ob["Materia prima (piña rechazo)"]

    sec_map_p = ["S2_Vino", "S5_Harina_Servicios", "S4_Vinagre_Secuencial", "S3_Bromelina_UF"]
    fruit_share_p = [0.45, 0.15, 0.20, 0.20]  # Physical pulp/peel-core mass partition
    direct_extra_p = [
        ob["Empaque botellas vino (750 mL)"] + ob["Insumos bioproceso (enzimas/DAP)"] * 0.85,
        ob["Calor respaldo GLP"],
        ob["Insumos bioproceso (enzimas/DAP)"] * 0.15,
        0.0,
    ]

    for idx, (pname, rev_key, mass_t, units_qty, u_lbl) in enumerate(prod_specs):
        rev_mm = revs[rev_key]
        econ_sh = rev_mm / tot_rev if tot_rev > 0 else 0.0
        mass_sh = mass_t / tot_mass_prod if tot_mass_prod > 0 else 0.0

        gwp_econ_per_u = (gwp_tot * 1000.0 * econ_sh) / units_qty
        gwp_mass_per_u = (gwp_tot * 1000.0 * mass_sh) / units_qty
        pm_econ_g_per_u = (pm25_tot * 1000.0 * econ_sh) / units_qty

        alloc_table.append({
            "product": pname, "unit": u_lbl, "annual_units": units_qty,
            "econ_share_pct": econ_sh * 100.0, "mass_share_pct": mass_sh * 100.0,
            "gwp_econ_kg_per_unit": gwp_econ_per_u, "gwp_mass_kg_per_unit": gwp_mass_per_u,
            "pm25_econ_g_per_unit": pm_econ_g_per_u,
        })

        # Value Analysis (VOP / COP / Margin / EVEI)
        cop_mm = fruit_cost * fruit_share_p[idx] + direct_extra_p[idx] + common_fixed * (sec_pec[sec_map_p[idx]] / tot_sec_pec)
        vop_mm = rev_mm
        margin_mm = vop_mm - cop_mm
        gwp_alloc_t = gwp_tot * econ_sh
        evei_mm_per_tco2 = margin_mm / gwp_alloc_t if gwp_alloc_t > 0 else 0.0

        evei_table.append({
            "product": pname, "section": sec_map_p[idx],
            "vop_mm_yr": vop_mm, "cop_mm_yr": cop_mm, "margin_mm_yr": margin_mm,
            "margin_pct": (margin_mm / vop_mm * 100.0) if vop_mm > 0 else 0.0,
            "gwp_alloc_t_yr": gwp_alloc_t, "evei_mm_cop_per_tco2": evei_mm_per_tco2,
        })

    return MulticriteriaLCAResult(
        functional_unit="Procesamiento integral de 6.146 t/año de piña de rechazo (Escala B, cuna-a-puerta)",
        gwp_t_co2e_yr=gwp_tot,
        pm25_kg_yr=pm25_tot,
        acidification_kg_so2e_yr=acid_tot,
        eutrophication_kg_po4e_yr=eut_tot,
        net_water_footprint_m3_yr=net_water_m3,
        pm25_breakdown_kg=pm25_brk,
        acidif_breakdown_kg=acid_brk,
        eutroph_breakdown_kg=eut_brk,
        allocation_table=alloc_table,
        evei_table=evei_table,
    )
