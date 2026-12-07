from dataclasses import dataclass
from typing import Dict, List


# Heinzle, Biwer & Cooney (2006, Ch. 4.3) ABC Weighting Tables
ABC_MV_WEIGHTS = {"A": 1.0, "B": 0.3, "C": 0.0}
ABC_MULT_WEIGHTS = {"A": 4.0, "B": 1.3, "C": 1.0}


@dataclass
class HeinzleStreamEntry:
    side: str                   # 'IN' or 'OUT'
    name: str
    mass_t_yr: float
    group_classes: Dict[str, str]   # 4 groups: IN=(Resources, Grey_Input, Comp_Risk, Organisms); OUT=(Comp_Risk, Organisms, Air, Water_Soil)
    is_water: bool = False
    source_note: str = ""

    @property
    def ef_mv(self) -> float:
        vals = [ABC_MV_WEIGHTS[c] for c in self.group_classes.values()]
        return sum(vals) / len(vals)

    @property
    def ef_mv_shifted(self) -> float:
        return self.ef_mv + 1.0

    @property
    def ef_mult(self) -> float:
        prod = 1.0
        for c in self.group_classes.values():
            prod *= ABC_MULT_WEIGHTS[c]
        return prod

    @property
    def has_class_a(self) -> bool:
        return "A" in self.group_classes.values()


@dataclass
class HeinzleResult:
    total_products_t_yr: float
    entries_table: List[Dict]
    mi_in_total: float
    mi_out_total: float
    ei_in_mult: float
    ei_out_mult: float
    gei_in_mult: float
    gei_out_mult: float
    ei_in_no_water_mult: float
    ei_out_no_water_mult: float
    gei_in_no_water_mult: float
    gei_out_no_water_mult: float
    class_a_alerts: List[str]


@dataclass
class LCAResult:
    process_gwp_breakdown_t: Dict[str, float]
    total_process_gwp_t_yr: float
    gwp_per_t_fruit_kg: float
    unconditional_reductions_t_yr: Dict[str, float]
    total_unconditional_reductions_t_yr: float
    conditional_diversion_credit_t_yr: float
    conditional_diversion_uncertainty_t_yr: float
    net_gwp_unconditional_only_t_yr: float
    net_gwp_with_conditional_t_yr: float


def run_heinzle_abc_assessment(sim_res: Dict, n_batches: int = 265) -> HeinzleResult:
    """
    Implements Heinzle, Biwer & Cooney (2006, Ch. 4.3) early environmental screening
    (MI, EF_Mv, EF_Mult, EI, GEI) strictly on the biopro_sim mass & energy balance.
    """
    smap = {s.id: s for s in sim_res["streams"]}
    es = sim_res["energy_summary"]

    # Total commercial bioproducts [t/yr]: Wine + Vinegar + Flour + Bromelain powder
    prod_t_yr = (
        smap["S-207"].annual_mass_t(n_batches)
        + smap["S-405"].annual_mass_t(n_batches)
        + smap["S-503"].annual_mass_t(n_batches)
        + smap["S-308"].annual_mass_t(n_batches)
    )

    # Convert utilities to physical mass flows [t/yr]
    # Diesel: 35.9 MJ/L, 33% ef -> 1 kWh = 3.6 / (0.33 * 35.9) = 0.3039 L diesel -> * 0.84 kg/L = 0.255 kg diesel/kWh
    diesel_t_yr = es["total_elec_mwh_yr"] * 1000.0 * 0.255 / 1000.0
    # LPG: 46 MJ/kg, 85% ef -> 1 GJ heat = 1000 / (46 * 0.85) = 25.58 kg LPG/GJ
    lpg_t_yr = es["lpg_backup_gj_yr"] * 25.58 / 1000.0
    # Glass bottles (750 mL ~ 0.45 kg glass/bottle)
    bottles_yr = smap["S-207"].annual_volume_m3(n_batches) * 1000.0 / 0.75
    glass_t_yr = bottles_yr * 0.45 / 1000.0
    # Process water (wash + CIP + vinegar dilution ~ 4,600 t/yr)
    water_in_t_yr = 4500.0 + (smap["S-405"].annual_mass_t(n_batches) - smap["S-404F"].annual_mass_t(n_batches))
    # Enzymes + DAP + Yeast
    enz_t_yr = smap["S-201"].annual_mass_t(n_batches) * 0.00025
    dap_t_yr = (smap["S-205"].annual_volume_m3(n_batches) + smap["S-309"].annual_volume_m3(n_batches)) * 0.00020

    # Outputs (non-product streams)
    # Biogenic CO2 + flue gas (neutral, Class C)
    biogenic_gas_t_yr = 550.0  # Fermentation CO2 + boiler flue
    fossil_flue_t_yr = diesel_t_yr * 3.15 + lpg_t_yr * 3.00  # Combustion CO2e/exhaust from diesel + LPG
    vapor_dryer_t_yr = smap["S-504"].annual_mass_t(n_batches)
    treated_effluent_t_yr = 4050.0  # Treated water leaving PTAR (97% COD removed -> Class B/C!)
    sludge_compost_t_yr = 400.0     # Organic lees/retentates to compost

    entries = [
        # INPUTS (Resources, Grey_Input, Comp_Risk, Organisms)
        HeinzleStreamEntry("IN", "Piña fresca de rechazo (biomasa)", smap["S-101"].annual_mass_t(n_batches),
                           {"Resources": "C", "Grey_Input": "C", "Comp_Risk": "C", "Organisms": "C"}, False, "Residuo renovable"),
        HeinzleStreamEntry("IN", "Agua de proceso, lavado y CIP", water_in_t_yr,
                           {"Resources": "C", "Grey_Input": "C", "Comp_Risk": "C", "Organisms": "C"}, True, "Zona alta pluviosidad Chocó"),
        HeinzleStreamEntry("IN", "Botellas de vidrio (750 mL)", glass_t_yr,
                           {"Resources": "B", "Grey_Input": "A", "Comp_Risk": "C", "Organisms": "C"}, False, "Alta energía gris de fundición"),
        HeinzleStreamEntry("IN", "Diésel planta eléctrica ZNI", diesel_t_yr,
                           {"Resources": "A", "Grey_Input": "B", "Comp_Risk": "A", "Organisms": "C"}, False, "Fósil no renovable + inflamable/tóxico"),
        HeinzleStreamEntry("IN", "GLP respaldo térmico secador", lpg_t_yr,
                           {"Resources": "A", "Grey_Input": "B", "Comp_Risk": "A", "Organisms": "C"}, False, "Fósil + riesgo térmico/inflamable"),
        HeinzleStreamEntry("IN", "Enzimas maceración (pectinasa/celulasa)", enz_t_yr,
                           {"Resources": "C", "Grey_Input": "A", "Comp_Risk": "B", "Organisms": "C"}, False, "Complejidad síntesis biotecnológica"),
        HeinzleStreamEntry("IN", "Nutriente DAP (fosfato diamónico)", dap_t_yr,
                           {"Resources": "B", "Grey_Input": "B", "Comp_Risk": "C", "Organisms": "C"}, False, "Fertilizante grado alimentario"),
        # OUTPUTS (Comp_Risk, Organisms, Air, Water_Soil)
        HeinzleStreamEntry("OUT", "Efluente tratado salida PTAR (97% rem.)", treated_effluent_t_yr,
                           {"Comp_Risk": "C", "Organisms": "C", "Air": "C", "Water_Soil": "B"}, True, "Mitigado de Clase A → B por PTAR"),
        HeinzleStreamEntry("OUT", "Vapor de agua secador (P-501)", vapor_dryer_t_yr,
                           {"Comp_Risk": "C", "Organisms": "C", "Air": "C", "Water_Soil": "C"}, True, "Inocuo"),
        HeinzleStreamEntry("OUT", "Gases combustión fósil (Diésel + GLP)", fossil_flue_t_yr,
                           {"Comp_Risk": "B", "Organisms": "C", "Air": "A", "Water_Soil": "C"}, False, "Emisiones GEI, NOx y PM"),
        HeinzleStreamEntry("OUT", "CO2 biogénico (ferm. + caldera coronas)", biogenic_gas_t_yr,
                           {"Comp_Risk": "C", "Organisms": "C", "Air": "C", "Water_Soil": "C"}, False, "Carbono biogénico ciclo corto"),
        HeinzleStreamEntry("OUT", "Lodos orgánicos/retenidos a compostaje", sludge_compost_t_yr,
                           {"Comp_Risk": "C", "Organisms": "C", "Air": "B", "Water_Soil": "B"}, False, "Estabilización controlada"),
    ]

    rows = []
    mi_in = mi_out = ei_in = ei_out = 0.0
    mi_in_nw = mi_out_nw = ei_in_nw = ei_out_nw = 0.0
    alerts = []

    for e in entries:
        mi = e.mass_t_yr / prod_t_yr
        ei_mult = mi * e.ef_mult
        ei_mv = mi * e.ef_mv_shifted
        if e.side == "IN":
            mi_in += mi; ei_in += ei_mult
            if not e.is_water:
                mi_in_nw += mi; ei_in_nw += ei_mult
        else:
            mi_out += mi; ei_out += ei_mult
            if not e.is_water:
                mi_out_nw += mi; ei_out_nw += ei_mult
        if e.has_class_a:
            a_groups = [g for g, cl in e.group_classes.items() if cl == "A"]
            alerts.append(f"[{e.side}] {e.name}: Clase A en {', '.join(a_groups)} (EF_Mult={e.ef_mult:.1f}, EI={ei_mult:.3f} IP/kg)")
        rows.append({
            "side": e.side, "name": e.name, "mass_t_yr": e.mass_t_yr,
            "is_water": e.is_water, "classes": "/".join(e.group_classes.values()),
            "mi_kg_kg": mi, "ef_mv": e.ef_mv, "ef_mult": e.ef_mult,
            "ei_mv": ei_mv, "ei_mult": ei_mult, "note": e.source_note,
        })

    # Add % share of EI_Mult within each side (excluding water for hotspot clarity)
    for r in rows:
        denom = ei_in if r["side"] == "IN" else ei_out
        r["ei_share_pct"] = (r["ei_mult"] / denom * 100.0) if denom > 0 else 0.0

    return HeinzleResult(
        total_products_t_yr=prod_t_yr,
        entries_table=rows,
        mi_in_total=mi_in,
        mi_out_total=mi_out,
        ei_in_mult=ei_in,
        ei_out_mult=ei_out,
        gei_in_mult=ei_in / mi_in if mi_in > 0 else 0.0,
        gei_out_mult=ei_out / mi_out if mi_out > 0 else 0.0,
        ei_in_no_water_mult=ei_in_nw,
        ei_out_no_water_mult=ei_out_nw,
        gei_in_no_water_mult=ei_in_nw / mi_in_nw if mi_in_nw > 0 else 0.0,
        gei_out_no_water_mult=ei_out_nw / mi_out_nw if mi_out_nw > 0 else 0.0,
        class_a_alerts=alerts,
    )


def run_cradle_to_gate_lca(sim_res: Dict, n_batches: int = 265, wine_bottles_factor: float = 1.0) -> LCAResult:
    """
    Cradle-to-gate LCA (IPCC AR6 GWP100) using exact thesis Appendix B factors,
    with strict separation of unconditional plant reductions vs. conditional diversion credits.
    """
    smap = {s.id: s for s in sim_res["streams"]}
    es = sim_res["energy_summary"]

    fruit_t_yr = smap["S-101"].annual_mass_t(n_batches)
    bottles_yr = (smap["S-207"].annual_volume_m3(n_batches) * 1000.0 / 0.75) * wine_bottles_factor

    # Process GWP100 breakdown [t CO2e/yr]
    gwp_elec = es["total_elec_mwh_yr"] * 1000.0 * 0.97 / 1000.0             # 0.97 kg CO2e/kWh diesel ZNI
    gwp_lpg = es["lpg_backup_gj_yr"] * 1000.0 * 0.071 / 1000.0              # 0.071 kg CO2e/MJ LPG
    gwp_bottles = bottles_yr * 0.50 / 1000.0                                # 0.50 kg CO2e/bottle [S]
    # Crown boiler non-CO2 (0.3 g CH4/MJ * 27 + 0.004 g N2O/MJ * 273 = 0.00919 kg CO2e/MJ fuel; fuel MJ = useful / 0.80)
    crown_fuel_mj = es["biomass_heat_gj_yr"] * 1000.0 / 0.80
    gwp_boiler_nonco2 = crown_fuel_mj * (0.0003 * 27.0 + 0.000004 * 273.0) / 1000.0
    # Transport fruit (34 km * 0.12 kg CO2e/t·km)
    gwp_transport = fruit_t_yr * 34.0 * 0.12 / 1000.0
    # Consumables (enzymes 8 kg/kg, DAP 1.5 kg/kg)
    enz_kg = smap["S-201"].annual_mass_t(n_batches) * 0.25
    dap_kg = (smap["S-205"].annual_volume_m3(n_batches) + smap["S-309"].annual_volume_m3(n_batches)) * 0.20
    gwp_chem = (enz_kg * 8.0 + dap_kg * 1.5) / 1000.0
    # PTAR wetland CH4 (21.26 kg CH4/yr * 27) + controlled composting of 400 t sludges (43 kg CO2e/t)
    gwp_ptar_compost = (21.26 * 27.0 + 400.0 * 43.0) / 1000.0

    breakdown = {
        "Botellas de vidrio (750 mL)": gwp_bottles,
        "Electricidad ZNI (planta diésel)": gwp_elec,
        "Respaldo térmico GLP": gwp_lpg,
        "Transporte de fruta (34 km)": gwp_transport,
        "Caldera coronas (CH4/N2O no-CO2)": gwp_boiler_nonco2,
        "PTAR (humedal CH4) y compostaje lodos": gwp_ptar_compost,
        "Insumos bioproceso (enzimas/DAP)": gwp_chem,
    }
    tot_process = sum(breakdown.values())

    # Unconditional Plant Reductions (direct fossil fuel displaced inside plant boundary)
    uncond_lpg_displaced = es["biomass_heat_gj_yr"] * 1000.0 * 0.071 / 1000.0  # Direct LPG avoided by crown boiler
    uncond_dict = {
        "Sustitución directa de GLP por caldera de coronas": uncond_lpg_displaced,
    }
    tot_uncond = sum(uncond_dict.values())

    # Conditional Diversion Credits (open-field decomposition avoided: 190 ± 100 kg CO2e/t, Hengsdijk et al. 2023)
    cond_credit = fruit_t_yr * 0.190
    cond_unc = fruit_t_yr * 0.100

    return LCAResult(
        process_gwp_breakdown_t=breakdown,
        total_process_gwp_t_yr=tot_process,
        gwp_per_t_fruit_kg=tot_process * 1000.0 / fruit_t_yr,
        unconditional_reductions_t_yr=uncond_dict,
        total_unconditional_reductions_t_yr=tot_uncond,
        conditional_diversion_credit_t_yr=cond_credit,
        conditional_diversion_uncertainty_t_yr=cond_unc,
        net_gwp_unconditional_only_t_yr=tot_process - tot_uncond,
        net_gwp_with_conditional_t_yr=tot_process - cond_credit,
    )
