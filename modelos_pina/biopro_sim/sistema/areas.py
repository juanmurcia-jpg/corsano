"""The plant areas of the superstructure (numbering of the thesis flowsheet) and the MILP units in each one.

Inputs and outputs are names of the MILP product ledger (results 'products'), in t, m3, kg, kWh or MJ per year.
Area 600 holds the utilities (BioSTEAM's Facility): in the MILP they are sized together with the rest.
"""
from .fabrica import fabrica_de_sistema

fabrica_de_sistema(
    "100", "Recepción y extracción", ["Frente", "Prensa", "Decantadora", "Prensa cáscara"],
    entradas=("fruta_t", "hojas_t"), salidas=("mosto_m3", "jugo_cascara_vin_t", "jugo_corazon_t"))
fabrica_de_sistema(
    "200", "Vino", ["Clarificación", "MF lías", "Estabilización", "Bodega", "Almacén de mosto", "Embotelladora",
                    "Tanques vino", "Módulo W1"],
    entradas=("mosto_m3", "azucar_t"),
    salidas=("vino_total_m3", "vino_bot_m3", "vino_bib_m3", "botellas_clasico", "vino_a_vinagre_m3", "w1_out_m3"))
fabrica_de_sistema(
    "300", "Vinagre", ["Pretratamiento cáscara", "Bodega cáscara", "Acetificador", "Tanques vinagre", "Módulo V1",
                       "Módulo V2/V3"],
    entradas=("vino_a_vinagre_m3", "jugo_cascara_vin_t"),
    salidas=("vinagre_base_m3", "vinagre_granel_m3", "acido_kg", "v1_out_m3", "v23_out_m3"))
fabrica_de_sistema(
    "400", "Bromelina", ["Enzima cáscara", "Módulo corazón"],
    entradas=("enzima_jugo_t", "jugo_corazon_t"), salidas=("enzima_kg", "bromelaina_corazon_kg", "polvo_t"))
fabrica_de_sistema(
    "500", "Harina", ["Secador", "Secador bagazo"],
    entradas=(), salidas=("harina_prod_t", "harina_vendida_t"))
fabrica_de_sistema(
    "600", "Energía y servicios", ["Caldera de corona", "Gasificador CHP", "Digestor", "Motor biogás", "Red Pinch",
                                   "Bomba de calor"],
    entradas=("corona_caldera_t", "pulpa_hojas_caldera_t", "bagazo_gasif_t", "jugo_hojas_dig_t"),
    salidas=("heat_boiler_MJ", "heat_glp_MJ", "heat_pinch_MJ", "heat_hp_MJ", "elec_net_kWh", "elec_bio_kWh",
             "elec_gas_kWh", "water_t", "fossil_GJ"),
    servicio=True)
fabrica_de_sistema(
    "700", "Hub de azúcares", ["Extractora hojas", "Bodega etanol", "Destilación", "Ácido cítrico", "Xantana"],
    entradas=("hojas_extraidas_t", "jugo_hojas_etoh_t"), salidas=("etanol_kg", "citrico_kg", "xantana_kg"))
