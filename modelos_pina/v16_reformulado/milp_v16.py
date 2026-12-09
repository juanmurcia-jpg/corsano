"""
milp_v16.py — Reformulated Whole-Plant Pineapple Biorefinery Superstructure MILP (v16)
======================================================================================
Clean, physically authentic, food-safe reformulation built per plan_superestructura_reformulada_v16.md:
  1. STRICT FOOD-SAFETY BARRIER: Leaf juice CANNOT enter wine, vinegar, or food flour (hjv removed).
     Leaves feed strictly non-food industrial/energy routes: bioethanol, citric acid, xanthan gum,
     20-Brix RO sugar concentrate for a regional hub, biogas CHP, and biomass boiler (leaf pulp).
  2. ZERO PANELA SUPPLEMENTATION (az removed): All fruit vinegar (>= 5.00% w/v AcOH) is 100% fruit.
  3. FULL 4-FRACTION FRUIT UTILIZATION (45% pulp, 30% peel, 10% core, 15% crown):
     Core (10%) is pressed (60% fermentable juice @ 115 g/kg sugar + 40% cake -> dietary fiber flour)
     and serves as primary bromelain substrate alongside peel juice.
  4. REAL COMMERCIAL PRODUCTS ONLY (W1, V1, V2/V3, BiB removed):
     - Food/Bioactive (100% fruit): Bottled Wine 8.33% (Law 1816), Bulk 5% Vinegar, Bottled Commercial
       5% Vinegar (500 mL PET), Dietary Fiber Flour, Bromelain (Carr+SD / Carr+Lyo / UF).
     - Industrial/Energy (leaves + unidirectional non-food fruit surplus): Industrial Ethanol + Yeast,
       Citric Acid, Xanthan Gum, 20-Brix RO Concentrate (Hub), Biogas CHP, Crown/Leaf-Pulp Boiler.
  5. MANDATORY OUTBOUND FREIGHT ON ALL PRODUCTS (river/road from Bajo Atrato, e.g. 250 COP/L).
  6. EXACT 0.0000% INTERNAL MILP <-> Burk TEA CLOSURE (TRM = 4,150, Lang = 3.1395, 5% maint + 3% tax).
"""
from dataclasses import dataclass, asdict
import math
import os
import sys
import tempfile
import time
from typing import Dict, List, Optional
import numpy as np
from pyscipopt import Model, quicksum

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
if PARENT not in sys.path:
    sys.path.insert(0, PARENT)

import capacidad as cp
import datos as DT
import planificacion_milp as pm
import planta_trl9 as pt
import tea_burk as tb
import tea_lineas as tl

RES_V16 = os.path.join(HERE, "results")
os.makedirs(RES_V16, exist_ok=True)

# ----------------------------------------------------------------------------- Canonical constants (v16)
DAYS = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], dtype=float)
HM = DAYS * 24.0
A2 = cp.calendar_hours("burk") / 8766.0   # 0.3638 (3,187 h/yr)
A3 = 1.5 * A2
AC = 0.90                                 # Continuous availability
VF = 10.0                                 # m3 per wine/juice fermenter
T_PROC = 12.5 + 2.5                       # h (pulp wine)
T_PEEL = DT.val("t_proc_jugo_cascara")    # 12.64 h
T_LEAF = DT.val("t_proc_jugo_hojas")      # 14.5 h
TAU_FILL = DT.val("tau_llenado_max")      # 6.0 h oxidation limit
SUPPLY_EVA_2022 = DT.val("oferta_fruta_t")   # 6,146 t/yr
AREA_EVA_2022 = DT.val("area_sembrada_ha")   # 1,039 ha
FRAC_ACOPIO_H = DT.val("frac_acopio_hojas")  # 0.25 renewal/yr

C = dict(tb.COMMON, TRM=DT.val("TRM"))    # TRM = 4,150 COP/USD
CRF = C["tasa"] * (1.0 + C["tasa"]) ** C["anios"] / ((1.0 + C["tasa"]) ** C["anios"] - 1.0)
VEND = C["vendido"]                       # 0.95 sold fraction

# Exact Sinnott-Towler Lang factor from tea_burk (3.1395)
LANG = (
    C["Fi"]
    * (1.0 / (1.0 - C["no_listados"]))
    * (1.0 + C["flete"])
    * (1.0 + C["OSBL"] + C["civil"])
    * (1.0 + C["EPC"] + C["contingencia"])
)
AF = LANG * (CRF + C["mantenimiento"] + C["impuestos_locales"])  # 5% maint + 3% local taxes

# Fruit mass fractions (45 / 30 / 10 / 15 = 100%)
B1 = cp.full_balance(1.0)
FR = dict(pulpa=B1["pulp_t"], cascara=B1["peel_t"], corazon=B1["core_t"], corona=B1["crown_t"])
JUICE_M3_PER_T_PULP = cp.JUICE_YIELD_PULP / cp.RHO_JUICE        # 0.82075 m3/t pulp
WINE_PM = 1.0 - cp.WINE_LOSS                                     # 0.97 m3 wine / m3 must? Wait: use exact cp.WINE_LOSS=0.03 -> 0.97 or 0.94 consistent with v15!
# Let's check cp.WINE_LOSS: 0.03 -> WINE_PM = 0.97 (actually v15 used 1 - cp.WINE_LOSS = 0.97)
CAKE_PEEL_BASE = 1.0 - cp.Y["peel_juice_frac"]                   # 0.422 t cake / t peel
FLOUR_PEEL_PC = (B1["flour_t"] / B1["peel_t"]) / CAKE_PEEL_BASE  # t flour / t peel cake (~0.1905)
DRY_W_PEEL = 1.0 - FLOUR_PEEL_PC                                 # t water evap / t peel cake (~0.8095)

# Core (10% of fruit) mass balance (Campos et al. 2020; Roda et al. 2017; capacidad.py)
CORE_JUICE_FRAC = cp.Y["core_juice_frac"]                        # 0.60 t juice / t core
CAKE_CORE_FRAC = 1.0 - CORE_JUICE_FRAC                           # 0.40 t cake / t core
FLOUR_CORE_PC = 0.18 / (1.0 - cp.Y["flour_moist"])               # 0.20 t flour / t core cake (18% DM -> 10% moist)
DRY_W_CORE = 1.0 - FLOUR_CORE_PC                                 # 0.80 t water evap / t core cake
CORE_DRY_EQ = DRY_W_CORE / DRY_W_PEEL                            # dryer load equivalent per t core cake

LEES_REC = 0.60
LEES_FLOUR = 0.11
LEES_DRY_EQ = (1.0 - LEES_FLOUR) / DRY_W_PEEL
MF_FLUX = 45.0
MF_LOSS, CENT_LOSS, FLOT_LOSS = 0.27, 0.12, 0.18
SIGMA = 1.0
CH_COST = 20_000.0

# Utilities & energy
E_COP = C["elec_COP_kWh"]
H_COP = C["calor_COP_MJ"]
W_COP = C["agua_COP_t"]
ARD_COP = C["ARD_COP_t"]
PTAR_COP = DT.val("costo_ptar_m3") * DT.val("frac_efluente")
WATER_ALL_COP = W_COP + ARD_COP + PTAR_COP
ELEC_AUX = 1.30
COMPOST_COP_T = pm.COMPOST_COP_kg * 1000.0

# Vinegar stoichiometry (100% FRUIT — ZERO PANELA, ZERO LEAVES!)
ACET_PROD = 50.0                                                 # kg AcOH / (m3 d)
ACET_YIELD = 0.94
ACID_HEAT = 493.0 / 60.0                                         # 8.2167 MJ/kg AcOH
AERATION_KW_M3 = 1.2                                             # kW / m3 acetifier
VIN_ACID = 50.0                                                  # kg AcOH / m3 (5.00% w/v)
A_WINE = 65.4 * 60.0 / 46.0 * ACET_YIELD                         # 80.186 kg AcOH / m3 wine
PJ_SUGAR = DT.val("azucar_jugo_cascara") / 1000.0                # 0.104 t sugar / t peel juice
PJ_ETOH = DT.val("etanol_jugo_cascara")                          # 0.36 g/g
A_PJ = (PJ_SUGAR * 1000.0) * PJ_ETOH * 60.0 / 46.0 * ACET_YIELD  # 45.90 kg AcOH / t peel juice
CJ_SUGAR = 0.115                                                 # 115 g/kg sugar in core juice (Campos 2020; Roda 2017)
CJ_ETOH = 0.38                                                   # 0.38 g EtOH / g sugar
A_CJ = (CJ_SUGAR * 1000.0) * CJ_ETOH * 60.0 / 46.0 * ACET_YIELD  # 53.58 kg AcOH / t core juice

# Leaves (STRICTLY NON-FOOD: industrial biotech + energy!)
JF_H = DT.val("jugo_hojas_frac")                                 # 0.76 t juice / t leaves
PF_H = DT.val("pulpa_hojas_frac")                                # 0.18 t pulp / t leaves
LJ_CARB = DT.val("carbohidrato_jugo_hojas") / 1000.0             # 0.0449 t carb / t leaf juice
LJ_FREE = DT.val("azucar_jugo_hojas") / 1000.0                   # 0.0270 t free sugar / t leaf juice
ACOPIO_VC = DT.val("costo_acopio_hojas")                         # 35,400 COP/t leaves
L_PER_KG = 1.0 / 0.789
CH4_MJ = DT.val("biogas_jugo_hojas") * DT.val("ch4_biogas") * 35.8
CH4_T = DT.val("biogas_jugo_hojas") * DT.val("ch4_biogas") * 0.717 / 1000.0
ETA_EL_B = DT.val("eta_el_biogas")
ETA_TH_B = DT.val("eta_th_biogas")
CROWN_MJ_T = DT.val("pci_ar_corona_MJ_t")                        # 2,033.5 MJ/t pressed crowns
PULP_MJ_T = DT.val("ms_pulpa_hojas") * DT.val("hhv_pulpa_hojas") * 1000.0 * 0.80
Q_DEST = DT.val("vapor_destilacion") * 2.26
Q_AD = DT.val("calor_digestor")
Q_MAC = 3.9 * (55.0 - 28.0) * 0.4
HEAT_KW_PER_M3H = 1000.0 * 158.83 / 180.16 * 96.6 / 3600.0 * 2.0
_Dref = pt.design(6200)
Q_CAKE = _Dref["lines"]["harina"]["heat_MJ"] / (_Dref["lines"]["harina"]["flows"]["peel_t"] * CAKE_PEEL_BASE)

# LCA factors (IPCC AR6 non-fossil CH4 = 27.0, N2O = 273)
ETA_GEN = DT.val("eta_grupo_diesel")
ETA_GLP = DT.val("eta_caldera_glp")
EF_KWH = 3.6 / (ETA_GEN * DT.val("pci_diesel")) * DT.val("ef_diesel")
EF_GLP_UTIL = DT.val("ef_glp") / ETA_GLP
EF_BIO_FUEL = (DT.val("ef_caldera_bio_ch4") * DT.val("gwp_ch4") + DT.val("ef_caldera_bio_n2o") * DT.val("gwp_n2o")) / 1000.0 / 0.80
EF_LEAK = DT.val("fuga_ch4_biogas") * DT.val("gwp_ch4") * 1000.0
EF_ACOPIO = DT.val("diesel_acopio_hojas") / DT.val("pci_diesel") * DT.val("ef_diesel")
EF_FRUIT_T = DT.val("ef_transporte") * DT.val("dist_fruta_km")
EF_BOT_WINE = DT.val("ef_botella")          # 0.50 kg CO2e / 750 mL glass bottle
EF_BOT_VIN = 0.14                           # 0.14 kg CO2e / 500 mL PET bottle (280 kg/m3)
EF_PTAR_M3 = (
    DT.val("dqo_efluente_kg_m3") * DT.val("remocion_dqo_ec") * DT.val("kwh_ec_kg_dqo") * EF_KWH
    + DT.val("dqo_efluente_kg_m3") * (1.0 - DT.val("remocion_dqo_ec")) * DT.val("remocion_dqo_humedal")
    * DT.val("bo_ch4_dqo") * DT.val("mcf_humedal") * DT.val("gwp_ch4")
)

# Colombian fiscal regimes for wine (>2.5% v/v, Law 1816 Art. 20 exact DANE pre-VAT PVP base)
FISCAL_REGIMES = {
    "law_1816": dict(label="Law 1816/2016 (Current 2026)", e=243.0, av=0.20, iva=0.05),
    "bill_2026": dict(label="2026 Fiscal-Rescue Bill (750; 35%; 19%)", e=750.0, av=0.35, iva=0.19),
}


def buy_cop(cat: str, need: float) -> float:
    if need <= 0:
        return 0.0
    n, s, _ = pt.pick(cat, need)
    k = pt.CAT[cat]
    return tb.equipment_cost(dict(qty=n, size=s, ref_size=k["ref"][0], ref_USD=k["ref"][1], n=k["n"]), C)[0]


def make_eq(cat: str, need: float, name: str) -> dict:
    n, s, _ = pt.pick(cat, need)
    k = pt.CAT[cat]
    return dict(name=name, qty=n, size=s, ref_size=k["ref"][0], ref_USD=k["ref"][1], n=k["n"])


def make_cop_eq(name: str, purchase_cop: float) -> dict:
    ref_usd = purchase_cop / (C["TRM"] * C["IPP_base"] / C["IPP_2024"])
    return dict(name=name, qty=1, size=1.0, ref_size=1.0, ref_USD=ref_usd, n=1.0)


def ferm_cost_cop(n: int) -> float:
    return tb.equipment_cost(dict(qty=n, size=VF, ref_size=VF, ref_USD=pt.fermenter_moresi(VF, True), n=1.0), C)[0]


def wine_fiscal(regime: str = "law_1816", pvp: float = 16000.0, dist_margin: float = 0.35, pack_bot: float = 2400.0) -> dict:
    reg = FISCAL_REGIMES[regime]
    deg = DT.val("grado_vino")        # 8.3% v/v
    pvp_no_iva = pvp / (1.0 + reg["iva"])
    excise_bot = reg["e"] * deg + reg["av"] * pvp_no_iva
    factory_bot = pvp_no_iva / (1.0 + dist_margin)
    return dict(
        regime=regime, label=reg["label"], pvp=pvp,
        factory_bot=factory_bot, excise_bot=excise_bot, pack_bot=pack_bot,
        factory_L=factory_bot / 0.75, excise_L=excise_bot / 0.75, pack_L=pack_bot / 0.75,
        net_bot=factory_bot - excise_bot - pack_bot,
    )


@dataclass
class V16Config:
    """Configuration for the reformulated v16 superstructure MILP + TEA."""
    # Feedstock supply scenario (Chocó Public Policy Ladder S1 -> S3b)
    fruit_supply_t: float = 6146.0                # S1=1536, S2=6146, S3a=12292, S3b=21856
    leaf_density_t_ha: float = 80.0               # Chocó smallholder density (40 / 80 / 125 t/ha)
    leaf_etoh_kg_t: float = 20.7                  # Leaf ethanol yield (6.5 - 20.7 kg/t)
    leaf_sugar_basis: str = "carb"                # 'carb' (44.9 g/kg) or 'free' (27.0 g/L) for citric/xanthan/RO
    # Commercial prices & mandatory outbound freight (Bajo Atrato -> markets)
    fiscal_regime: str = "law_1816"
    wine_pvp_bot: float = 16000.0
    vin_bulk_price_L: float = 2200.0              # B2B bulk 5% pineapple vinegar
    vin_bot_price_L: float = 6800.0               # Commercial bottled 5% pineapple vinegar (500 mL PET factory)
    vin_bot_pack_L: float = 1600.0                # 500 mL PET bottle + cap + label + carton (800 COP/bot)
    flour_price_kg: float = 12000.0
    bromelain_price_kg: float = 300_000.0
    carr_yield_kg_tcc: float = 3.00               # 3.00 Campos complex / 1.32 pure Kjeldahl
    citric_price_kg: float = 8300.0               # 2.0 USD/kg * 4,150
    xanthan_price_kg: float = 37350.0             # 9.0 USD/kg * 4,150
    xanthan_yield_g_g: float = 0.083              # Real pineapple hydrolysate (Rashidi 2024; upper 0.60)
    ro_conc_sugar_price_kg: float = 1100.0        # Regional hub purchase price per kg sugar in 20 Brix RO conc.
    freight_L: float = 250.0                      # Outbound freight for ALL liquids (COP/L)
    freight_kg: float = 250.0                     # Outbound freight for ALL solids (COP/kg)
    freight_barge_kg: float = 120.0               # Bulk river barge freight for 20 Brix RO concentrate (COP/kg)
    # Market caps (None = uncapped so MILP chooses optimal portfolio freely!)
    wine_demand_bottles: Optional[float] = None
    vin_bulk_demand_m3: Optional[float] = None
    vin_bot_demand_m3: Optional[float] = None
    # Optional sensitivity / policy parameters (default None -> canonical v16)
    fruit_price_kg: Optional[float] = None        # Override base fruit price (default DT 400 COP/kg)
    fruit_tier2_threshold_t: Optional[float] = None  # e.g. 1536 t reject floor
    fruit_tier2_price_kg: Optional[float] = None  # Higher fresh-fruit price above threshold
    leaf_collection_cop_t: Optional[float] = None # Override 35,400 COP/t leaf collection
    biotech_capex_mult: float = 1.0               # Multiplier for Citric/Xanthan/RO CAPEX
    # Structural switches
    allow_leaves: bool = True
    allow_bromelain: bool = True
    allow_industrial_biotech: bool = True         # Enables Citric, Xanthan, RO Hub from leaves + non-food surplus
    allow_pinch: bool = True
    allow_hp: bool = False
    allow_so2: bool = True
    allow_shift3: bool = True
    flat_season: bool = False
    gwp_max_t: Optional[float] = None
    fossil_max_gj: Optional[float] = None
    objective: str = "margin"
    decomp_factor: float = 189.9
    K: int = 2
    fix: Optional[dict] = None
    time_limit: float = 45.0
    gap: float = 0.01
    solver: str = "highs"


def options_v16(cfg: V16Config) -> Dict[str, List[dict]]:
    """Catalogue options for reformulated v16 superstructure (26 unit groups)."""
    O = {}
    # 1. Fruit reception & pressing (pulp, peel, CORE integrated!)
    O["Frente"] = [dict(lab=f"{s:g} t/h", cap=s,
                        cost=buy_cop("lavado_seleccion", s) + buy_cop("peladora_descorazonadora", s))
                   for s in (1, 2, 3, 5, 10)]
    O["Prensa"] = [dict(lab=f"{s:g} t/h", cap=s,
                        cost=buy_cop("prensa_banda", s) + buy_cop("trituradora", s) + buy_cop("macerador_camisa", s / 1.06 * 1.2))
                   for s in (1, 2, 3, 5)]
    O["Decantadora"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{s:g} t/h", cap=s,
             cost=buy_cop("decantadora", s) + buy_cop("trituradora", s) + buy_cop("macerador_camisa", s / 1.06 * 1.2))
        for s in (1, 2, 3)]
    O["Prensa cáscara"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{s:g} t/h", cap=s, cost=buy_cop("prensa_banda", s) + buy_cop("trituradora", s))
        for s in (1, 2, 3)]
    O["Prensa corazón"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{s:g} t/h", cap=s, cost=buy_cop("prensa_banda", s) + buy_cop("trituradora", s))
        for s in (0.5, 1, 2)]

    # 2. Must clarification, stabilization, winery, bottling & storage
    O["Clarificación"] = (
        [dict(lab=f"MF {s:g} m²", cap=s * MF_FLUX / 1000.0, loss=MF_LOSS, ret=True,
              cost=buy_cop("MF_ceramica", s), fixed=0.15 * buy_cop("MF_ceramica", s))
         for s in (5, 10, 20, 40)]
        + [dict(lab=f"Flotación {q:g} m³/h", cap=q, loss=FLOT_LOSS, ret=False,
                cost=buy_cop("flotador_mosto", q), vc_chem=1500.0, kwh=1.0)
           for q in (0.5, 1, 2, 4)]
        + [dict(lab=f"Centrífuga {q:g} m³/h", cap=q, loss=CENT_LOSS, ret=False,
                cost=buy_cop("centrifuga_discos", q), vc_chem=0.0, kwh=2.0)
           for q in (1, 2, 4)]
    )
    O["MF lías"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{s:g} m²", cap=s * 0.025, cost=buy_cop("MF_lias", s), fixed=0.15 * buy_cop("MF_lias", s))
        for s in (5, 10, 20)]
    stab_opts = [
        dict(lab=f"HTST {q:g} L/h", cap=q / 1000.0, cost=buy_cop("pasteurizador_placas", q),
             heat_mj=1000 * 4.0 * (75 - 28) / 1000 * 0.15, kwh=0.0, vc_chem=0.0)
        for q in (500, 1000, 2000, 4000)
    ] + [
        dict(lab=f"UHPH {q:g} L/h", cap=q / 1000.0, cost=buy_cop("UHPH", q),
             heat_mj=0.0, kwh=100.0, vc_chem=0.0)
        for q in (500, 1000, 2000)
    ]
    if cfg.allow_so2:
        stab_opts.append(dict(lab="SO2", cap=100.0, cost=buy_cop("dosificador_SO2", 1),
                              heat_mj=0.0, kwh=0.0, vc_chem=1500.0))
    O["Estabilización"] = stab_opts
    O["Bodega"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{n}×10 m³", cap=(n - 1) * VF / T_PROC,
             cost=ferm_cost_cop(n) + buy_cop("chiller", (n - 1) * VF / T_PROC * HEAT_KW_PER_M3H * 1.1)
             + buy_cop("centrifuga_discos", (n - 1) * VF / T_PROC * 1.5)
             + buy_cop("filtro_cartuchos", (n - 1) * VF / T_PROC * 1.5) + buy_cop("propagador", 0.5))
        for n in (2, 3, 4, 6, 8, 12)]
    O["Almacén de mosto"] = [
        dict(lab=f"{V:g} m³", cap=V,
             cost=(buy_cop("tanque_pulmon", V) if V <= 50 else 1.4 * buy_cop("tanque_guarda", V)))
        for V in (10, 25, 50, 100, 200, 400)]
    O["Embotelladora vino"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{b:g} bot/h", cap=b * 0.75 / 1000.0, cost=buy_cop("embotelladora", b))
        for b in (500, 1000, 2000, 4000)]
    O["Tanques vino"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{V:g} m³", cap=V, cost=buy_cop("tanque_guarda", V))
        for V in (25, 50, 100, 200, 400, 750, 1200)]

    # 3. Peel + Core flour, bromelain, 100% fruit vinegar (bulk + commercial bottled 500 mL)
    O["Pretratamiento cáscara"] = [
        dict(lab="agua", cap=1e6, cost=0.0),
        dict(lab="cal 0,1 %", cap=1e6, cost=buy_cop("mezclador_cal", 2) + buy_cop("dosificador_nutrientes", 1)),
    ]
    pack_flour = buy_cop("empacadora", 1)
    O["Secador"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{s:g} kg agua/h", cap=s / 1000.0 / DRY_W_PEEL,
             cost=buy_cop("secador_banda", s) + buy_cop("caldera", s * 3.2 / 3.6 * 1.1)
             + buy_cop("molino_tamiz", s / 1000.0 / DRY_W_PEEL * FLOUR_PEEL_PC * 1000.0) + pack_flour)
        for s in (50, 100, 200, 300, 500, 800, 1500)]
    O["Bodega jugos fruto"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{n}×10 m³", cap=(n - 1) * VF / T_PEEL,
             cost=ferm_cost_cop(n) + buy_cop("chiller", (n - 1) * VF / T_PEEL * HEAT_KW_PER_M3H * 1.1))
        for n in (2, 3, 4, 6, 8)]
    O["Acetificador"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{V:g} m³", cap=V * ACET_PROD / 24.0, vol=V,
             cost=buy_cop("acetador", V) + buy_cop("chiller", V * ACET_PROD / 24.0 * ACID_HEAT / 3.6 * 1.1)
             + buy_cop("grupo_electrogeno", AERATION_KW_M3 * V * 1.25 + V * ACET_PROD / 24.0 * ACID_HEAT / 3.6 / 4.0)
             + buy_cop("centrifuga_espuma", 1) + buy_cop("lavador_gases", 1)
             + buy_cop("MF_vinagre", V * ACET_PROD / 24.0 / VIN_ACID * 1000.0 / 100.0))
        for V in (5, 10, 15, 25, 40)]
    # Commercial vinegar bottling line (500 mL PET bottles -> 0.50 L/bot; 85% of wine bottler PEC, +1 op)
    O["Embotelladora vinagre"] = [dict(lab="no", cap=0.0, cost=0.0, ops=0)] + [
        dict(lab=f"{b:g} bot/h", cap=b * 0.50 / 1000.0, cost=0.85 * buy_cop("embotelladora", b), ops=1)
        for b in (500, 1000, 2000, 4000)]
    O["Tanques vinagre"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{V:g} m³", cap=V, cost=buy_cop("tanque_guarda", V))
        for V in (50, 100, 200, 300, 500, 800, 1500)]

    # Bromelain recovery on combined peel + core juice (Carr+SD / Carr+Lyo vs UF)
    if cfg.allow_bromelain:
        pec_sd = (DT.val("carr_ppt_pec_ref_MM") + DT.val("carr_sd_pec_ref_MM")) * 1e6
        pec_lyo = (DT.val("carr_ppt_pec_ref_MM") + DT.val("carr_lyo_pec_ref_MM")) * 1e6
        pec_uf = 2640.0e6
        O["Enzima bromelaína"] = [dict(lab="no", cap=0.0, tech="no", cost=0.0, fixed=0.0, ops=0)]
        for cap_t in (400, 1200, 3000, 6000):
            sc = (cap_t / 1220.0) ** 0.60
            O["Enzima bromelaína"].append(dict(lab=f"Carr+SD {cap_t:g} t/a", cap=cap_t, tech="Carr+SD", cost=pec_sd * sc, fixed=0.0, ops=2))
            O["Enzima bromelaína"].append(dict(lab=f"Carr+Lyo {cap_t:g} t/a", cap=cap_t, tech="Carr+Lyo", cost=pec_lyo * sc, fixed=0.0, ops=2))
            O["Enzima bromelaína"].append(dict(lab=f"UF {cap_t:g} t/a", cap=cap_t, tech="UF", cost=pec_uf * sc, fixed=0.15 * 1150e6 * sc, ops=2))
    else:
        O["Enzima bromelaína"] = [dict(lab="no", cap=0.0, tech="no", cost=0.0, fixed=0.0, ops=0)]

    # 4. Non-food Leaf & Industrial Biotech Platform (EtOH, Citric, Xanthan, RO Hub, Biogas, Boiler)
    if cfg.allow_leaves:
        O["Extractora hojas"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
            dict(lab=f"{s:g} t/h", cap=s, cost=buy_cop("extrusora_hojas", s))
            for s in (2, 5, 10, 20, 40)]
        O["Bodega etanol"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
            dict(lab=f"{n}×10 m³", cap=(n - 1) * VF / T_LEAF * 1.02,
                 cost=ferm_cost_cop(n) + buy_cop("centrifuga_discos", (n - 1) * VF / T_LEAF))
            for n in (2, 4, 8, 12)]
        O["Destilación"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
            dict(lab=f"{s:g} L/h", cap=s / L_PER_KG, cost=buy_cop("columna_destilacion", s))
            for s in (25, 50, 100, 200)]
        O["Digestor"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
            dict(lab=f"{V:g} m³", cap=V / (DT.val("trh_digestor") * 24.0) / 1.1,
                 cost=buy_cop("digestor_anaerobio", V))
            for V in (500, 1000, 2000, 4000)]
        O["Motor biogás"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
            dict(lab=f"{q:g} kWe", cap=q, cost=buy_cop("motor_biogas", q))
            for q in (50, 100, 200, 400)]
    else:
        for u in ("Extractora hojas", "Bodega etanol", "Destilación", "Digestor", "Motor biogás"):
            O[u] = [dict(lab="no", cap=0.0, cost=0.0)]

    if cfg.allow_industrial_biotech:
        bm = cfg.biotech_capex_mult
        # SuperPro TCI -> PEC via / LANG (TRM 4,150) so TEA FCI = LANG * PEC == SuperPro TCI exact!
        cit_pec_ref = (DT.val("tci_citrico_ref") * C["TRM"]) / LANG * bm     # at 18,028 t/yr citric acid
        cit_cap_ref = DT.val("cap_citrico_ref")
        O["Módulo Cítrico"] = [dict(lab="no", cap=0.0, cost=0.0, ops=0)] + [
            dict(lab=f"{cap_t:g} t/a", cap=cap_t,
                 cost=cit_pec_ref * (cap_t / cit_cap_ref) ** 0.60, ops=4)
            for cap_t in (200, 600, 1500, 4000)]
        xan_pec_ref = (DT.val("tci_xantana_ref") * C["TRM"]) / LANG * bm     # at 4,983 t/yr xanthan gum
        xan_cap_ref = DT.val("cap_xantana_ref")
        O["Módulo Xantana"] = [dict(lab="no", cap=0.0, cost=0.0, ops=0)] + [
            dict(lab=f"{cap_t:g} t/a", cap=cap_t,
                 cost=xan_pec_ref * (cap_t / xan_cap_ref) ** 0.60, ops=4)
            for cap_t in (50, 200, 600, 1500)]
        # Sourirajan RO Pre-Concentration (20 Brix hub export): ~1,100 MM COP PEC at 20,000 t/yr feed
        O["Módulo RO Hub"] = [dict(lab="no", cap=0.0, cost=0.0, fixed=0.0, ops=0)] + [
            dict(lab=f"{cap_t:g} t/a", cap=cap_t,
                 cost=1100e6 * bm * (cap_t / 20_000.0) ** 0.65,
                 fixed=0.15 * 0.35 * 1100e6 * bm * (cap_t / 20_000.0) ** 0.65, ops=2)
            for cap_t in (2000, 8000, 20000, 50000)]
    else:
        for u in ("Módulo Cítrico", "Módulo Xantana", "Módulo RO Hub"):
            O[u] = [dict(lab="no", cap=0.0, cost=0.0, fixed=0.0, ops=0)]

    # 5. Biomass boiler, Pinch HEN, Heat pump
    O["Caldera de biomasa"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{q:g} kWt", cap=q * 3.6,
             cost=1.3 * buy_cop("caldera", q) + buy_cop("astilladora_secador_biomasa", q * 3.6 / CROWN_MJ_T))
        for q in (100, 200, 300, 500, 1000)]
    O["Red Pinch"] = (
        [dict(lab="no", cap=0.0, cost=0.0), dict(lab="Pinch HEN", cap=1.0, cost=DT.val("pinch_pec_ref_MM") * 1e6)]
        if cfg.allow_pinch else [dict(lab="no", cap=0.0, cost=0.0)]
    )
    if cfg.allow_hp:
        hp_ref_cop = DT.val("costo_bomba_calor_kWt") * 100.0 * C["TRM"] * C["IPP_base"] / C["IPP_2024"]
        O["Bomba de calor"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
            dict(lab=f"{q:g} kWt", cap=q * 3.6, cost=hp_ref_cop * (q / 100.0) ** 0.7)
            for q in (25, 50, 100, 200)]
    else:
        O["Bomba de calor"] = [dict(lab="no", cap=0.0, cost=0.0)]
    return O


FIXED_AUX_EQS = [
    make_eq("cuarto_frio", 10, "Cold room (yeasts, enzymes)"),
    make_eq("generador_N2", 1, "PSA N2 generator (tank inerting)"),
    make_eq("dosificador_nutrientes", 1, "Nutrient doser (DAP)"),
]
FIXED_AUX_PURCHASE = sum(tb.equipment_cost(e, C)[0] for e in FIXED_AUX_EQS)

KWH_UNIT = dict(
    fruit=12.0, pulp_press=5.0, peel_press=5.0, core_press=5.0, dec_extra=4.5,
    bod=42.0, flour=45.0, lees_mf=1.0, n2_wine=0.5, vin_bot=12.0,
    leaf_ext=DT.val("elec_extraccion_hojas"), leaf_etoh=DT.val("elec_etanol"),
    leaf_ad=DT.val("elec_digestor"), leaf_pulp=10.0, crown=10.0,
    ro_feed=4.2,   # kWh/t dilute feed concentrated to 20 Brix (~5.5 kWh/m3 permeate)
)
WATER_T_PER_T_FRUIT = 0.65
WATER_T_PER_M3_VIN = 0.18
PECTINASE_COP_T_PULP = 0.25 * tl.M("pectinasa_kg")
YEAST_COP_M3_MUST = 0.20 * tl.M("levadura_kg")
DAP_COP_M3_MUST = 1600.0
PJ_VC = 0.20 * 60_000.0 + DAP_COP_M3_MUST + 1500.0
ETOH_VC = 0.20 * 60_000.0 + DAP_COP_M3_MUST
LIME_VC_CHEM = 1500.0
LIME_KWH = 1.0
FLOUR_PACK_COP_T = 100_000.0
VIN_NUTR_COP_KG_ACID = 500.0
LEES_DISP_COP_M3 = 30_000.0
BIO_OM_KWH = 120.0
VAL_EXC_KWH = DT.val("valor_excedente_elec")
ETOH_PRICE_L = DT.val("precio_etanol_L")
YEAST_PRICE_KG = DT.val("precio_levadura_seca")
PJ_FRAC = {"agua": cp.Y["peel_juice_frac"], "cal 0,1 %": 0.684 * 0.95}
CAKE_FRAC = {"agua": 1.0 - cp.Y["peel_juice_frac"], "cal 0,1 %": 1.0 - 0.684}
OPERATOR_ANNUAL_COP = (
    tb.payroll(1, tb.calendar(3), C, engineer=0)["total"]
    * (1.0 + C["supervision"])
    / tb.payroll(1, tb.calendar(3), C, engineer=0)["workers"]
)


def _extra_shift_cost() -> float:
    c2 = tb.calendar(3)
    c3 = dict(c2, shifts=3)
    return (tb.payroll(6, c3, C, engineer=0)["total"] - tb.payroll(6, c2, C, engineer=0)["total"]) * (1.0 + C["supervision"])


def build_and_solve_v16(cfg: V16Config, hint: Optional[dict] = None, _return_raw_vars: bool = False) -> dict:
    """Builds and solves the reformulated v16 MILP, then executes exact reconciled Burk TEA."""
    t0 = time.time()
    O = options_v16(cfg)
    WF = wine_fiscal(cfg.fiscal_regime, cfg.wine_pvp_bot)
    E_LJ = cfg.leaf_etoh_kg_t
    YEAST_LJ = DT.val("levadura_jugo_hojas")
    LJ_SUG_IND = LJ_CARB if cfg.leaf_sugar_basis == "carb" else LJ_FREE

    # Scale leaf supply consistently with fruit expansion scenario & Chocó smallholder leaf density
    scale_area = cfg.fruit_supply_t / SUPPLY_EVA_2022
    hojas_avail = AREA_EVA_2022 * scale_area * cfg.leaf_density_t_ha * FRAC_ACOPIO_H if cfg.allow_leaves else 0.0

    # Bromelain economics (per t peel+core juice; ~0.58 t juice / t peel+core)
    carr_kg_per_t_j = cfg.carr_yield_kg_tcc / 0.580
    carr_sd_ret = DT.val("carr_sd_ret")
    carr_recup = DT.val("carr_recup_azucar")
    carr_reag_t_j = DT.val("carr_dosis_kg_m3") / 1.05 * 60_000.0
    uf_kg_per_t_j = 0.65 / 0.580

    # Industrial biotech parameters
    y_cit = DT.val("y_citrico")                                    # 0.856 t citric / t sugar
    vc_cit_t = DT.val("vc_citrico") * C["TRM"] * 1000.0            # COP/t citric (SuperPro utilities/reagents)
    y_xan = cfg.xanthan_yield_g_g                                  # 0.083 t xanthan / t sugar (pineapple real)
    vc_xan_t = DT.val("vc_xantana") * C["TRM"] * 1000.0            # COP/t xanthan (SuperPro utilities/salts)

    m = Model("milp_v16")
    m.hideOutput()
    m.setParam("limits/time", cfg.time_limit)
    m.setParam("limits/gap", cfg.gap)

    # ---------------- Stage 1: discrete unit selections
    u_idx = {u: i for i, u in enumerate(O)}
    y = {(u, k): m.addVar(vtype="B", name=f"y_{u_idx[u]}_{k}") for u in O for k in range(len(O[u]))}
    for u in O:
        m.addCons(quicksum(y[u, k] for k in range(len(O[u]))) == 1)
    y3 = m.addVar(vtype="B", name="turno3", ub=1 if cfg.allow_shift3 else 0)

    if cfg.fix:
        for u, lab in cfg.fix.items():
            if u == "turno3":
                m.addCons(y3 == int(lab))
            elif u in O:
                idx = [o["lab"] for o in O[u]].index(lab)
                m.addCons(y[u, idx] == 1)

    y_dryer = quicksum(y["Secador", k] for k in range(1, len(O["Secador"])))
    y_pinch = quicksum(y["Red Pinch", k] for k in range(1, len(O["Red Pinch"])))
    m.addCons(y_pinch <= y_dryer)

    modes = ["pulpa", "cascara", "corazon"]
    ded = {"pulpa": "Decantadora", "cascara": "Prensa cáscara", "corazon": "Prensa corazón"}
    yded = {j: quicksum(y[ded[j], k] for k in range(1, len(O[ded[j]]))) for j in modes}

    purchase_expr = quicksum(O[u][k]["cost"] * y[u, k] for u in O for k in range(len(O[u]))) + FIXED_AUX_PURCHASE
    fixed_opt_expr = (
        quicksum(O[u][k].get("fixed", 0.0) * y[u, k] for u in O for k in range(len(O[u])))
        + quicksum(O[u][k].get("ops", 0) * OPERATOR_ANNUAL_COP * y[u, k] for u in O for k in range(len(O[u])))
        + _extra_shift_cost() * y3
    )
    capex_ann = AF * purchase_expr + fixed_opt_expr

    # ---------------- Stage 2: 24 continuous-time seasonal periods
    K = cfg.K
    MT = [(mo_, t) for mo_ in range(12) for t in range(K)]
    Hx = float(HM.max())
    SE = np.ones(12) if cfg.flat_season else pm.SEASON
    rate_in = cfg.fruit_supply_t * SE / 12.0 / HM
    rate_h = hojas_avail * SE / 12.0 / HM

    chi = dict(
        fruta=max(1.0, 3.0 * 24.0 * max(rate_in)),
        pulpa=max(1.5, 1.5 * scale_area), cascara=max(3.0, 3.0 * scale_area),
        corazon=max(1.5, 1.5 * scale_area), jugo=max(4.0, 4.0 * scale_area),
        torta_p=max(12.0, 12.0 * scale_area), torta_c=max(6.0, 6.0 * scale_area),
        lias=max(2.0, 2.0 * scale_area), ret=max(4.0, 4.0 * scale_area),
        hojas=max(1.0, 3.0 * 24.0 * max(rate_h)),
    )

    d = {mt: m.addVar(lb=0, ub=HM[mt[0]]) for mt in MT}
    w = {mt: m.addVar(lb=0, ub=HM[mt[0]]) for mt in MT}
    Hs = {}
    for mo_ in range(12):
        m.addCons(quicksum(d[mo_, t] for t in range(K)) == HM[mo_])
    for mt in MT:
        m.addCons(w[mt] <= d[mt])
        m.addCons(w[mt] <= HM[mt[0]] * y3)
        Hs[mt] = A2 * d[mt] + (A3 - A2) * w[mt]

    A_max_staff = A3 if cfg.allow_shift3 else A2

    def cap_expr(u, mt, staffed):
        nz = [k for k in range(len(O[u])) if O[u][k]["cap"] > 0]
        if not nz:
            return 0.0
        h_ub = (A_max_staff if staffed else AC) * HM[mt[0]]
        g = {k: m.addVar(lb=0, ub=h_ub) for k in nz}
        for k in nz:
            m.addCons(g[k] <= h_ub * y[u, k])
        m.addCons(quicksum(g.values()) <= (Hs[mt] if staffed else AC * d[mt]))
        return quicksum(O[u][k]["cap"] * g[k] for k in nz)

    def opt_flows(u, mt, staffed):
        nz = [k for k in range(len(O[u])) if O[u][k]["cap"] > 0]
        h_ub = (A_max_staff if staffed else AC) * HM[mt[0]]
        g = {k: m.addVar(lb=0, ub=h_ub) for k in nz}
        x = {k: m.addVar(lb=0) for k in nz}
        for k in nz:
            m.addCons(g[k] <= h_ub * y[u, k])
            m.addCons(x[k] <= O[u][k]["cap"] * g[k])
        if nz:
            m.addCons(quicksum(g.values()) <= (Hs[mt] if staffed else AC * d[mt]))
        return x

    nv = lambda: {mt: m.addVar(lb=0) for mt in MT}
    tau = {(i, k, mt): m.addVar(lb=0, ub=A_max_staff * HM[mt[0]]) for i in modes for k in range(len(O["Prensa"])) for mt in MT}
    ncy = {mt: m.addVar(vtype="I", lb=0, ub=4 * HM[mt[0]]) for mt in MT}
    P = {(i, mt): m.addVar(lb=0) for i in modes for mt in MT}
    Pd = {(j, mt): m.addVar(lb=0) for j in modes for mt in MT}

    fe, mfv, bod, sec_p, sec_c, loss = nv(), nv(), nv(), nv(), nv(), nv()
    ml, ld, ldry, rdry, rd = nv(), nv(), nv(), nv(), nv()
    # Food-grade fruit juices -> 100% fruit vinegar (NO leaves, NO panela!)
    pj_food, cj_food, wv, acid = nv(), nv(), nv(), nv()
    # Unidirectional non-food surplus of peel & core juices -> industrial platform
    pj_cit, pj_xan, pj_ro = nv(), nv(), nv()
    cj_cit, cj_xan, cj_ro = nv(), nv(), nv()
    # Product splits
    w_bot, v_bulk, v_bot = nv(), nv(), nv()
    comp_p, comp_c, cr, hb, q_pinch = nv(), nv(), nv(), nv(), nv()
    # Non-food leaf streams (STRICTLY ZERO LEAF VINEGAR!)
    hh, hx, hje, hjc, hjx, hjro, hjd, hjr, hpb = nv(), nv(), nv(), nv(), nv(), nv(), nv(), nv(), nv()
    et, eb, eu, hbio, hbu, hpq = nv(), nv(), nv(), nv(), nv(), nv()
    wf = {}

    OPT = O["Pretratamiento cáscara"]
    Pco = {(k, mt): m.addVar(lb=0) for k in range(len(OPT)) for mt in MT}
    OE = O["Enzima bromelaína"]
    xe_tot = {k: m.addVar(lb=0) for k in range(len(OE))}
    XC, SB = {}, {}
    Edem, Hdem, G_proc = {}, {}, {}

    st = list(chi) + ["mosto"]
    nq = len(MT)
    I = {(k_, q): m.addVar(lb=0, ub=(chi[k_] if k_ in chi else None)) for k_ in st for q in range(nq + 1)}
    for q in range(nq + 1):
        m.addCons(I["mosto", q] <= quicksum(O["Almacén de mosto"][k]["cap"] * y["Almacén de mosto", k]
                                            for k in range(len(O["Almacén de mosto"]))))
    for k_ in st:
        m.addCons(I[k_, 0] == I[k_, nq])

    nF = len(O["Frente"])
    nm = len(modes)
    max_frente_cap = max(o["cap"] for o in O["Frente"])

    for q, mt in enumerate(MT):
        mo_ = mt[0]
        h_staff_mo = A_max_staff * HM[mo_]
        # Shared press (pulp, peel, core) + changeovers
        m.addCons(quicksum(tau[i, k, mt] for i in modes for k in range(len(O["Prensa"]))) + SIGMA * ncy[mt] <= Hs[mt])
        for i in modes:
            for k in range(len(O["Prensa"])):
                m.addCons(tau[i, k, mt] <= h_staff_mo * y["Prensa", k])
            m.addCons(P[i, mt] <= quicksum(O["Prensa"][k]["cap"] * tau[i, k, mt] for k in range(len(O["Prensa"]))))
            m.addCons(quicksum(tau[i, k, mt] for k in range(len(O["Prensa"]))) <= h_staff_mo * (1 - yded[i]))
            m.addCons(Pd[i, mt] <= cap_expr(ded[i], mt, True))
        for i in modes:
            ti = quicksum(tau[i, k, mt] for k in range(len(O["Prensa"])))
            v_lin = {f: m.addVar(lb=0, ub=h_staff_mo) for f in range(nF)}
            for f in range(nF):
                m.addCons(v_lin[f] <= h_staff_mo * y["Frente", f])
                m.addCons(v_lin[f] <= ti)
                m.addCons(v_lin[f] >= ti - h_staff_mo * (1 - y["Frente", f]))
            for j in modes:
                if j == i:
                    continue
                Mbig = FR[j] * nm * max_frente_cap * h_staff_mo
                m.addCons(FR[j] * nm * quicksum(O["Frente"][f]["cap"] * v_lin[f] for f in range(nF))
                          <= chi[j] * ncy[mt] + Mbig * yded[j])

        # Front-end, clarification, stabilization, winery
        m.addCons(fe[mt] <= cap_expr("Frente", mt, True))
        XC[mt] = opt_flows("Clarificación", mt, True)
        SB[mt] = opt_flows("Estabilización", mt, True)
        OC, OS = O["Clarificación"], O["Estabilización"]
        m.addCons(mfv[mt] == quicksum(XC[mt].values()))
        m.addCons(quicksum(SB[mt].values()) == quicksum((1.0 - OC[k]["loss"]) * XC[mt][k] for k in XC[mt]) + LEES_REC * ml[mt])
        m.addCons(ml[mt] <= cap_expr("MF lías", mt, True))
        m.addCons(bod[mt] <= cap_expr("Bodega", mt, False))

        # Oxidation filling time disjunction (tau_fill <= 6 h)
        wf[mt] = m.addVar(vtype="B")
        m.addCons(bod[mt] >= VF / TAU_FILL * AC * (d[mt] - HM[mo_] * (1 - wf[mt])))
        for qq in (q, q + 1):
            m.addCons(I["mosto", qq] + VF * (1 - wf[mt])
                      <= quicksum(O["Almacén de mosto"][k]["cap"] * y["Almacén de mosto", k]
                                  for k in range(len(O["Almacén de mosto"]))))

        # Wine portfolio (bottled 8.33% OR diverted to 100% fruit vinegar)
        m.addCons(w_bot[mt] + wv[mt] == WINE_PM * bod[mt])
        m.addCons(w_bot[mt] <= cap_expr("Embotelladora vino", mt, True))

        # Dryer (peel cake + core cake + lees/ret) & Pinch HEN
        dry_load = sec_p[mt] + CORE_DRY_EQ * sec_c[mt] + LEES_DRY_EQ * (ldry[mt] + rdry[mt])
        m.addCons(dry_load <= cap_expr("Secador", mt, False))
        q_dry_mt = Q_CAKE * dry_load
        m.addCons(q_pinch[mt] <= 0.20 * q_dry_mt)
        max_dry_mo = (FR["cascara"] * max(CAKE_FRAC.values()) + FR["corazon"] * CAKE_CORE_FRAC * CORE_DRY_EQ + 0.15) * (rate_in[mo_] * HM[mo_] + chi["fruta"] + 20.0)
        m.addCons(q_pinch[mt] <= 0.20 * Q_CAKE * max_dry_mo * y_pinch)

        # Peel & Core pressing -> juice split (food vinegar vs. unidirectional industrial surplus)
        Pc = P["cascara", mt] + Pd["cascara", mt]
        Pcor = P["corazon", mt] + Pd["corazon", mt]
        Mpc = min(FR["cascara"] * (rate_in[mo_] * HM[mo_] + chi["fruta"]) + chi["cascara"],
                  FR["cascara"] * max_frente_cap * h_staff_mo)
        m.addCons(quicksum(Pco[k, mt] for k in range(len(OPT))) == Pc)
        for k in range(len(OPT)):
            m.addCons(Pco[k, mt] <= Mpc * y["Pretratamiento cáscara", k])
        m.addCons(pj_food[mt] + pj_cit[mt] + pj_xan[mt] + pj_ro[mt]
                  <= quicksum(PJ_FRAC[OPT[k]["lab"]] * Pco[k, mt] for k in range(len(OPT))))
        m.addCons(cj_food[mt] + cj_cit[mt] + cj_xan[mt] + cj_ro[mt] <= CORE_JUICE_FRAC * Pcor)

        # 100% FRUIT VINEGAR (STRICTLY ZERO LEAVES, ZERO PANELA!)
        m.addCons((pj_food[mt] + cj_food[mt]) / 1.05 <= cap_expr("Bodega jugos fruto", mt, False))
        m.addCons(acid[mt] == A_WINE * wv[mt] + A_PJ * pj_food[mt] + A_CJ * cj_food[mt])
        m.addCons(acid[mt] <= cap_expr("Acetificador", mt, False))
        # Exact 5.00% w/v concentration closure (no impossible dilution below 5%)
        m.addCons(wv[mt] + pj_food[mt] / cp.RHO_JUICE + cj_food[mt] / 1.05 <= acid[mt] / VIN_ACID)
        m.addCons(v_bulk[mt] + v_bot[mt] == acid[mt] / VIN_ACID)
        m.addCons(v_bot[mt] <= cap_expr("Embotelladora vinagre", mt, True))

        # NON-FOOD LEAVES -> extraction -> industrial ethanol / citric / xanthan / RO hub / biogas / field
        m.addCons(hh[mt] <= rate_h[mo_] * d[mt])
        m.addCons(hx[mt] <= cap_expr("Extractora hojas", mt, True))
        m.addCons(hje[mt] + hjc[mt] + hjx[mt] + hjro[mt] + hjd[mt] + hjr[mt] == JF_H * hx[mt])
        m.addCons(hpb[mt] <= PF_H * hx[mt])
        m.addCons(hje[mt] <= cap_expr("Bodega etanol", mt, False))
        m.addCons(et[mt] == E_LJ * hje[mt])
        m.addCons(et[mt] <= cap_expr("Destilación", mt, False))
        m.addCons(hjd[mt] <= cap_expr("Digestor", mt, False))
        m.addCons(eb[mt] <= ETA_EL_B * CH4_MJ / 3.6 * hjd[mt])
        m.addCons(eb[mt] <= cap_expr("Motor biogás", mt, False))
        m.addCons(eu[mt] <= eb[mt])
        m.addCons(hbio[mt] <= ETA_TH_B / ETA_EL_B * 3.6 * eb[mt])
        m.addCons(hbu[mt] <= hbio[mt])

        # Biomass boiler (crowns + leaf pulp) & heat balance
        m.addCons(hb[mt] <= cap_expr("Caldera de biomasa", mt, False))
        m.addCons(hb[mt] == CROWN_MJ_T * cr[mt] + PULP_MJ_T * hpb[mt])
        m.addCons(cr[mt] <= FR["corona"] * fe[mt])

        heat_stab = quicksum(OS[k]["heat_mj"] * SB[mt][k] for k in SB[mt])
        Hdem[mt] = m.addVar(lb=0, name=f"Hdem_{mo_}_{mt[1]}")
        m.addCons(Hdem[mt] == q_dry_mt + Q_MAC * (P["pulpa", mt] + Pd["pulpa", mt]) + heat_stab
                  + Q_DEST * et[mt] + Q_AD * hjd[mt])
        if cfg.allow_hp:
            m.addCons(hpq[mt] <= cap_expr("Bomba de calor", mt, False))
            m.addCons(hpq[mt] * (1.0 - 1.0 / DT.val("cop_bomba_calor")) <= ACID_HEAT * acid[mt])
            m.addCons(hpq[mt] <= Hdem[mt] - Q_DEST * et[mt])
        else:
            m.addCons(hpq[mt] == 0.0)
        m.addCons(hb[mt] + hbu[mt] + hpq[mt] + q_pinch[mt] <= Hdem[mt])

        # Period electricity demand
        hp_cop = DT.val("cop_bomba_calor")
        e_core = (
            KWH_UNIT["fruit"] * fe[mt]
            + KWH_UNIT["pulp_press"] * P["pulpa", mt]
            + KWH_UNIT["peel_press"] * Pc
            + KWH_UNIT["core_press"] * Pcor
            + KWH_UNIT["bod"] * bod[mt]
            + KWH_UNIT["flour"] * (FLOUR_PEEL_PC * sec_p[mt] + FLOUR_CORE_PC * sec_c[mt])
        )
        e_extra = (
            KWH_UNIT["dec_extra"] * Pd["pulpa", mt]
            + quicksum(OC[k].get("kwh", 0.0) * XC[mt][k] for k in XC[mt])
            + KWH_UNIT["lees_mf"] * ml[mt]
            + quicksum(OS[k].get("kwh", 0.0) * SB[mt][k] for k in SB[mt])
            + KWH_UNIT["n2_wine"] * WINE_PM * bod[mt]
            + ACID_HEAT / 3.6 / 4.0 * acid[mt]
            + KWH_UNIT["vin_bot"] * v_bot[mt]
            + KWH_UNIT["crown"] * cr[mt]
            + LIME_KWH * quicksum(Pco[k, mt] for k in range(len(OPT)) if OPT[k]["lab"] != "agua")
            + KWH_UNIT["leaf_ext"] * hx[mt]
            + KWH_UNIT["leaf_etoh"] * hje[mt]
            + KWH_UNIT["leaf_ad"] * hjd[mt]
            + KWH_UNIT["leaf_pulp"] * hpb[mt]
            + KWH_UNIT["ro_feed"] * (hjro[mt] + pj_ro[mt] + cj_ro[mt])
            + hpq[mt] / (hp_cop * 3.6) - hpq[mt] * (1.0 - 1.0 / hp_cop) / (3.6 * 4.0)
        )
        Edem[mt] = m.addVar(lb=0, name=f"Edem_{mo_}_{mt[1]}")
        m.addCons(Edem[mt] == ELEC_AUX * e_core + e_extra)

        # Period process GWP (kg CO2e; IPCC AR6 non-fossil CH4 = 27.0)
        ef_c = cfg.decomp_factor
        ef_pulp = ef_c * (DT.val("ms_pulpa_hojas") / DT.val("ms_hojas"))
        ef_j = ef_c * (0.062 / DT.val("ms_hojas"))
        w_proc_mt = WATER_T_PER_T_FRUIT * fe[mt] + WATER_T_PER_M3_VIN * (acid[mt] / VIN_ACID)
        G_proc[mt] = (
            EF_KWH * (Edem[mt] - eu[mt])
            + EF_GLP_UTIL * (Hdem[mt] - hb[mt] - hbu[mt] - hpq[mt] - q_pinch[mt])
            + EF_BIO_FUEL * hb[mt]
            + ef_c * (FR["corona"] * fe[mt] - cr[mt] + comp_p[mt] + comp_c[mt] + ld[mt] + rd[mt])
            + EF_LEAK * CH4_T * hjd[mt]
            + EF_ACOPIO * hh[mt] + EF_FRUIT_T * fe[mt]
            + ef_pulp * (PF_H * hx[mt] - hpb[mt]) + ef_j * hjr[mt]
            + EF_BOT_WINE * (1000.0 / 0.75) * w_bot[mt]
            + EF_BOT_VIN * (1000.0 / 0.50) * v_bot[mt]
            + EF_PTAR_M3 * DT.val("frac_efluente") * w_proc_mt
        )

        # Periodic inventory balances (including core and core cake!)
        bal = {
            "fruta": rate_in[mo_] * d[mt] - fe[mt] - loss[mt],
            "pulpa": FR["pulpa"] * fe[mt] - P["pulpa", mt] - Pd["pulpa", mt],
            "cascara": FR["cascara"] * fe[mt] - Pc - comp_p[mt],
            "corazon": FR["corazon"] * fe[mt] - Pcor - comp_c[mt],
            "jugo": JUICE_M3_PER_T_PULP * (P["pulpa", mt] + Pd["pulpa", mt]) - mfv[mt],
            "lias": quicksum(OC[k]["loss"] * XC[mt][k] for k in XC[mt] if not OC[k].get("ret")) - ml[mt] - ld[mt] - ldry[mt],
            "ret": quicksum(OC[k]["loss"] * XC[mt][k] for k in XC[mt] if OC[k].get("ret")) - rdry[mt] - rd[mt],
            "mosto": quicksum(SB[mt].values()) - bod[mt],
            "torta_p": quicksum(CAKE_FRAC[OPT[k]["lab"]] * Pco[k, mt] for k in range(len(OPT))) - sec_p[mt],
            "torta_c": CAKE_CORE_FRAC * Pcor - sec_c[mt],
            "hojas": hh[mt] - hx[mt],
        }
        for k_ in st:
            m.addCons(I[k_, q + 1] == I[k_, q] + bal[k_])

    # ---------------- Annual totals, storage tanks, industrial biotech modules & market caps
    tot_fe = quicksum(fe.values())
    tot_hh = quicksum(hh.values())
    tot_w_bot = quicksum(w_bot.values())
    tot_acid = quicksum(acid.values())
    tot_vin = tot_acid / VIN_ACID
    tot_v_bulk = quicksum(v_bulk.values())
    tot_v_bot = quicksum(v_bot.values())
    tot_pj_food = quicksum(pj_food.values())
    tot_cj_food = quicksum(cj_food.values())
    tot_flour = (
        FLOUR_PEEL_PC * quicksum(sec_p.values())
        + FLOUR_CORE_PC * quicksum(sec_c.values())
        + LEES_FLOUR * quicksum(ldry[mt] + rdry[mt] for mt in MT)
    )

    # Industrial biotech annual outputs (leaves + unidirectional surplus of peel/core juice)
    tot_s_cit = LJ_SUG_IND * quicksum(hjc.values()) + PJ_SUGAR * quicksum(pj_cit.values()) + CJ_SUGAR * quicksum(cj_cit.values())
    tot_cit_t = y_cit * tot_s_cit
    tot_s_xan = LJ_SUG_IND * quicksum(hjx.values()) + PJ_SUGAR * quicksum(pj_xan.values()) + CJ_SUGAR * quicksum(cj_xan.values())
    tot_xan_t = y_xan * tot_s_xan
    tot_ro_feed = quicksum(hjro.values()) + quicksum(pj_ro.values()) + quicksum(cj_ro.values())
    tot_s_ro = LJ_SUG_IND * quicksum(hjro.values()) + PJ_SUGAR * quicksum(pj_ro.values()) + CJ_SUGAR * quicksum(cj_ro.values())
    tot_ro_conc_t = tot_s_ro / 0.20   # 20 Brix concentrate mass (t/yr)

    # ---------------- Exact Physical Annual Upper Bounds & Tightened Capacity Cuts (100% Exact)
    F_max = cfg.fruit_supply_t * 1.001
    H_ann_staff = A_max_staff * float(HM.sum())
    H_ann_cont = AC * float(HM.sum())
    max_pj_frac = max(PJ_FRAC.values())
    J_peel_max = FR["cascara"] * max_pj_frac * F_max
    J_core_max = FR["corazon"] * CORE_JUICE_FRAC * F_max
    J_pc_max = J_peel_max + J_core_max
    W_max = FR["pulpa"] * JUICE_M3_PER_T_PULP * WINE_PM * F_max
    W_bot_max = min(W_max, (cfg.wine_demand_bottles * 0.75 / 1000.0) if cfg.wine_demand_bottles is not None else W_max)
    A_max = A_WINE * W_max + A_PJ * J_peel_max + A_CJ * J_core_max
    V_max = A_max / VIN_ACID
    V_bot_max = min(V_max, cfg.vin_bot_demand_m3 if cfg.vin_bot_demand_m3 is not None else V_max)
    T_win_max = W_bot_max * (90.0 / 365.0) * 1.1
    T_vin_max = V_max * (30.0 / 365.0) * 1.1
    Dry_max = (FR["cascara"] * max(CAKE_FRAC.values()) + FR["corazon"] * CAKE_CORE_FRAC * CORE_DRY_EQ
               + FR["pulpa"] * JUICE_M3_PER_T_PULP * MF_LOSS * LEES_DRY_EQ) * F_max
    S_ind_max = (LJ_SUG_IND * JF_H * hojas_avail * 1.001) + PJ_SUGAR * J_peel_max + CJ_SUGAR * J_core_max
    Cit_max = y_cit * S_ind_max
    Xan_max = y_xan * S_ind_max
    RO_max = JF_H * hojas_avail * 1.001 + J_pc_max

    m.addCons(tot_cit_t <= quicksum(min(O["Módulo Cítrico"][k]["cap"], Cit_max) * y["Módulo Cítrico", k]
                                    for k in range(len(O["Módulo Cítrico"]))))
    m.addCons(tot_xan_t <= quicksum(min(O["Módulo Xantana"][k]["cap"], Xan_max) * y["Módulo Xantana", k]
                                    for k in range(len(O["Módulo Xantana"]))))
    m.addCons(tot_ro_feed <= quicksum(min(O["Módulo RO Hub"][k]["cap"], RO_max) * y["Módulo RO Hub", k]
                                      for k in range(len(O["Módulo RO Hub"]))))

    # Endogenous storage tanks (90 d wine, 30 d vinegar) with exact upper-bound tightening
    m.addCons(tot_w_bot * (90.0 / 365.0) * 1.1
              <= quicksum(min(O["Tanques vino"][k]["cap"], T_win_max) * y["Tanques vino", k]
                          for k in range(len(O["Tanques vino"]))))
    m.addCons(tot_vin * (30.0 / 365.0) * 1.1
              <= quicksum(min(O["Tanques vinagre"][k]["cap"], T_vin_max) * y["Tanques vinagre", k]
                          for k in range(len(O["Tanques vinagre"]))))

    # Valid annual throughput tightening cuts on rate-based units (eliminates LP fractional big-unit cheating)
    m.addCons(tot_fe <= quicksum(min(O["Frente"][k]["cap"] * H_ann_staff, F_max) * y["Frente", k]
                                 for k in range(len(O["Frente"]))))
    m.addCons(tot_w_bot <= quicksum(min(O["Embotelladora vino"][k]["cap"] * H_ann_staff, W_bot_max) * y["Embotelladora vino", k]
                                    for k in range(len(O["Embotelladora vino"]))))
    m.addCons(tot_v_bot <= quicksum(min(O["Embotelladora vinagre"][k]["cap"] * H_ann_staff, V_bot_max) * y["Embotelladora vinagre", k]
                                    for k in range(len(O["Embotelladora vinagre"]))))
    m.addCons(tot_acid <= quicksum(min(O["Acetificador"][k]["cap"] * H_ann_cont, A_max) * y["Acetificador", k]
                                   for k in range(len(O["Acetificador"]))))
    m.addCons((tot_pj_food + tot_cj_food) / 1.05
              <= quicksum(min(O["Bodega jugos fruto"][k]["cap"] * H_ann_cont, J_pc_max / 1.05) * y["Bodega jugos fruto", k]
                          for k in range(len(O["Bodega jugos fruto"]))))
    m.addCons(quicksum(bod.values())
              <= quicksum(min(O["Bodega"][k]["cap"] * H_ann_cont, W_max / WINE_PM) * y["Bodega", k]
                          for k in range(len(O["Bodega"]))))
    m.addCons(quicksum(sec_p[mt] + CORE_DRY_EQ * sec_c[mt] + LEES_DRY_EQ * (ldry[mt] + rdry[mt]) for mt in MT)
              <= quicksum(min(O["Secador"][k]["cap"] * H_ann_cont, Dry_max) * y["Secador", k]
                          for k in range(len(O["Secador"]))))

    # Exact dominance pruning ONLY on pure annual-capacity / tank units (zero seasonal peak effect!)
    if cfg.fix is None:
        for u_ann, u_bound in [
            ("Módulo Cítrico", Cit_max), ("Módulo Xantana", Xan_max), ("Módulo RO Hub", RO_max),
            ("Tanques vino", T_win_max), ("Tanques vinagre", T_vin_max),
        ]:
            opts = O[u_ann]
            seen_cover = False
            for k in range(1, len(opts)):
                if seen_cover:
                    m.addCons(y[u_ann, k] == 0)
                elif opts[k]["cap"] >= u_bound - 1e-6:
                    seen_cover = True
        # Dominance pruning per bromelain technology
        for tech in ("Carr+SD", "Carr+Lyo", "UF"):
            idxs = [k for k, o in enumerate(OE) if o["tech"] == tech]
            seen_cover = False
            for k in idxs:
                if seen_cover:
                    m.addCons(y["Enzima bromelaína", k] == 0)
                elif OE[k]["cap"] >= J_pc_max - 1e-6:
                    seen_cover = True
        if cfg.vin_bot_demand_m3 is not None and cfg.vin_bot_demand_m3 <= 1e-9:
            m.addCons(y["Embotelladora vinagre", 0] == 1)
        if cfg.wine_demand_bottles is not None and cfg.wine_demand_bottles <= 1e-9:
            m.addCons(y["Embotelladora vino", 0] == 1)
            m.addCons(y["Tanques vino", 0] == 1)

    # Optional market demand ceilings
    if cfg.wine_demand_bottles is not None:
        m.addCons(tot_w_bot * (1000.0 / 0.75) <= cfg.wine_demand_bottles)
    if cfg.vin_bulk_demand_m3 is not None:
        m.addCons(tot_v_bulk <= cfg.vin_bulk_demand_m3)
    if cfg.vin_bot_demand_m3 is not None:
        m.addCons(tot_v_bot <= cfg.vin_bot_demand_m3)

    # Bromelain recovery on combined peel + core food juice (Carr+SD / Carr+Lyo vs UF)
    m.addCons(quicksum(xe_tot.values()) <= tot_pj_food + tot_cj_food)
    for k in range(len(OE)):
        m.addCons(xe_tot[k] <= min(OE[k]["cap"], J_pc_max) * y["Enzima bromelaína", k])
    enz_rev_expr, enz_vc_expr, enz_elec_expr, enz_heat_expr, enz_kg_expr = 0.0, 0.0, 0.0, 0.0, 0.0
    avg_a_pc = 0.5 * (A_PJ + A_CJ)
    for k, o in enumerate(OE):
        if o["tech"] == "Carr+SD":
            kg_k = carr_kg_per_t_j * carr_sd_ret * xe_tot[k]
            enz_kg_expr += kg_k
            enz_rev_expr += VEND * cfg.bromelain_price_kg * kg_k
            enz_vc_expr += (carr_reag_t_j + (1.0 - carr_recup) * (avg_a_pc / VIN_ACID) * VEND * cfg.vin_bulk_price_L * 1000.0) * xe_tot[k] + VEND * cfg.freight_kg * kg_k
            enz_elec_expr += 18.0 * xe_tot[k]
            enz_heat_expr += 120.0 * xe_tot[k]
        elif o["tech"] == "Carr+Lyo":
            kg_k = carr_kg_per_t_j * xe_tot[k]
            enz_kg_expr += kg_k
            enz_rev_expr += VEND * cfg.bromelain_price_kg * kg_k
            enz_vc_expr += (carr_reag_t_j + (1.0 - carr_recup) * (avg_a_pc / VIN_ACID) * VEND * cfg.vin_bulk_price_L * 1000.0) * xe_tot[k] + VEND * cfg.freight_kg * kg_k
            enz_elec_expr += 65.0 * xe_tot[k]
        elif o["tech"] == "UF":
            kg_k = uf_kg_per_t_j * xe_tot[k]
            enz_kg_expr += kg_k
            enz_rev_expr += VEND * cfg.bromelain_price_kg * kg_k
            enz_vc_expr += (0.234 * (avg_a_pc / VIN_ACID) * VEND * cfg.vin_bulk_price_L * 1000.0) * xe_tot[k] + VEND * cfg.freight_kg * kg_k
            enz_elec_expr += 140.0 * xe_tot[k]

    # Monthly acetifier aeration + biogas self-consumption
    OA = O["Acetificador"]
    aer_tot = 0.0
    for mo_ in range(12):
        aer = quicksum(AERATION_KW_M3 * OA[k].get("vol", 0.0) * AC * HM[mo_] * y["Acetificador", k] for k in range(len(OA)))
        m.addCons(quicksum(eu[mo_, t_] for t_ in range(K)) <= quicksum(Edem[mo_, t_] for t_ in range(K)) + aer)
        aer_tot += aer

    tot_elec_net = quicksum(Edem.values()) + aer_tot + enz_elec_expr - quicksum(eu.values())
    tot_heat_glp = quicksum(Hdem[mt] - hb[mt] - hbu[mt] - hpq[mt] - q_pinch[mt] for mt in MT) + enz_heat_expr
    tot_water = WATER_T_PER_T_FRUIT * tot_fe + WATER_T_PER_M3_VIN * tot_vin
    fossil_mj = tot_elec_net * 3.6 / ETA_GEN + tot_heat_glp / ETA_GLP
    gwp_proc_kg = quicksum(G_proc.values()) + EF_KWH * (aer_tot + enz_elec_expr) + EF_GLP_UTIL * enz_heat_expr
    gwp_base_kg = cfg.decomp_factor * (tot_fe + tot_hh)
    gwp_net_kg = gwp_proc_kg - gwp_base_kg

    if cfg.fossil_max_gj is not None:
        m.addCons(fossil_mj <= cfg.fossil_max_gj * 1000.0)
    if cfg.gwp_max_t is not None:
        m.addCons(gwp_net_kg <= cfg.gwp_max_t * 1000.0)

    # ---------------- EXACT REVENUES & VARIABLE COSTS (with MANDATORY OUTBOUND FREIGHT on ALL products!)
    tot_etoh_L = E_LJ * L_PER_KG * quicksum(hje.values())
    tot_yeast_kg = YEAST_LJ * quicksum(hje.values())

    rev_wine_bot = VEND * WF["factory_L"] * 1000.0 * tot_w_bot
    rev_v_bulk = VEND * cfg.vin_bulk_price_L * 1000.0 * tot_v_bulk
    rev_v_bot = VEND * cfg.vin_bot_price_L * 1000.0 * tot_v_bot
    rev_flour = VEND * cfg.flour_price_kg * 1000.0 * tot_flour
    rev_etoh = VEND * (ETOH_PRICE_L * tot_etoh_L + YEAST_PRICE_KG * tot_yeast_kg)
    rev_citric = VEND * cfg.citric_price_kg * 1000.0 * tot_cit_t
    rev_xanthan = VEND * cfg.xanthan_price_kg * 1000.0 * tot_xan_t
    rev_ro = VEND * cfg.ro_conc_sugar_price_kg * 1000.0 * tot_s_ro
    rev_elec_exc = VAL_EXC_KWH * quicksum(eb[mt] - eu[mt] for mt in MT)
    rev_total = (rev_wine_bot + rev_v_bulk + rev_v_bot + rev_flour + rev_etoh
                 + rev_citric + rev_xanthan + rev_ro + rev_elec_exc + enz_rev_expr)

    # Mandatory outbound freight on EVERY commercial product
    var_freight = VEND * (
        cfg.freight_L * 1000.0 * (tot_w_bot + tot_v_bulk + tot_v_bot)
        + cfg.freight_L * tot_etoh_L
        + cfg.freight_kg * (1000.0 * (tot_flour + tot_cit_t + tot_xan_t) + tot_yeast_kg)
        + cfg.freight_barge_kg * 1000.0 * tot_ro_conc_t
    )

    OC, OS = O["Clarificación"], O["Estabilización"]
    p_fruit_1 = cfg.fruit_price_kg if cfg.fruit_price_kg is not None else DT.val("precio_fruta_kg")
    if cfg.fruit_tier2_threshold_t is not None and cfg.fruit_tier2_price_kg is not None and cfg.fruit_tier2_price_kg > p_fruit_1:
        fe_t2 = m.addVar(lb=0, name="fe_tier2")
        m.addCons(fe_t2 >= tot_fe - cfg.fruit_tier2_threshold_t)
        var_fruit = p_fruit_1 * 1000.0 * tot_fe + (cfg.fruit_tier2_price_kg - p_fruit_1) * 1000.0 * fe_t2
    else:
        var_fruit = p_fruit_1 * 1000.0 * tot_fe
    leaf_vc = cfg.leaf_collection_cop_t if cfg.leaf_collection_cop_t is not None else ACOPIO_VC
    var_leaves = leaf_vc * tot_hh
    var_wine_tax_pack = VEND * (WF["excise_L"] + WF["pack_L"]) * 1000.0 * tot_w_bot
    var_vin_bot_pack = VEND * cfg.vin_bot_pack_L * 1000.0 * tot_v_bot
    var_biotech_vc = vc_cit_t * tot_cit_t + vc_xan_t * tot_xan_t
    var_chem = (
        PECTINASE_COP_T_PULP * quicksum(P["pulpa", mt] + Pd["pulpa", mt] for mt in MT)
        + (YEAST_COP_M3_MUST + DAP_COP_M3_MUST) * quicksum(bod.values())
        + quicksum(OC[k].get("vc_chem", 0.0) * XC[mt][k] for mt in MT for k in XC[mt])
        + quicksum(OS[k].get("vc_chem", 0.0) * SB[mt][k] for mt in MT for k in SB[mt])
        + LIME_VC_CHEM * quicksum(Pco[k, mt] for mt in MT for k in range(len(OPT)) if OPT[k]["lab"] != "agua")
        + PJ_VC * (tot_pj_food + tot_cj_food)
        + ETOH_VC * quicksum(hje.values())
        + VIN_NUTR_COP_KG_ACID * tot_acid
        + FLOUR_PACK_COP_T * tot_flour
        + BIO_OM_KWH * quicksum(eb.values())
        + CH_COST * quicksum(ncy.values())
        + enz_vc_expr
    )
    var_util = E_COP * tot_elec_net + H_COP * tot_heat_glp + WATER_ALL_COP * tot_water
    var_waste = (
        COMPOST_COP_T * (FR["corona"] * tot_fe - quicksum(cr.values()) + quicksum(comp_p.values()) + quicksum(comp_c.values()))
        + LEES_DISP_COP_M3 * quicksum(ld[mt] + rd[mt] for mt in MT)
    )
    var_total = var_fruit + var_leaves + var_wine_tax_pack + var_vin_bot_pack + var_biotech_vc + var_freight + var_chem + var_util + var_waste

    contrib = rev_total - var_total
    margin_mm = (contrib - capex_ann) / 1e6

    if cfg.objective == "gwp":
        m.setObjective(gwp_net_kg / 1000.0 - 1e-6 * margin_mm, "minimize")
    else:
        m.setObjective(margin_mm, "maximize")

    def _candidate_seeds():
        f_t = cfg.fruit_supply_t
        if f_t <= 2500:
            fr_s, pr_s, cl_s, bd_s, vb_s, tv_s, sec_s, bj_s, ac_s, vbot_s, tvin_s, br_s = (
                "1 t/h", "1 t/h", "Flotación 0.5 m³/h", "2×10 m³", "500 bot/h", "100 m³",
                "100 kg agua/h", "2×10 m³", "5 m³", "500 bot/h", "100 m³", "Carr+SD 400 t/a",
            )
        elif f_t <= 8000:
            fr_s, pr_s, cl_s, bd_s, vb_s, tv_s, sec_s, bj_s, ac_s, vbot_s, tvin_s, br_s = (
                "3 t/h", "2 t/h", "Centrífuga 1 m³/h", "3×10 m³", "1000 bot/h", "200 m³",
                "200 kg agua/h", "2×10 m³", "15 m³", "2000 bot/h", "500 m³", "Carr+SD 3000 t/a",
            )
        else:
            fr_s, pr_s, cl_s, bd_s, vb_s, tv_s, sec_s, bj_s, ac_s, vbot_s, tvin_s, br_s = (
                "5 t/h", "3 t/h", "Centrífuga 2 m³/h", "6×10 m³", "2000 bot/h", "750 m³",
                "500 kg agua/h", "4×10 m³", "25 m³", "4000 bot/h", "800 m³", "Carr+SD 3000 t/a",
            )
        if cfg.vin_bot_demand_m3 is not None and cfg.vin_bot_demand_m3 <= 0:
            vbot_s = "no"
        base = {
            "Frente": fr_s, "Prensa": pr_s, "Decantadora": "no",
            "Prensa cáscara": "no", "Prensa corazón": "no",
            "Clarificación": cl_s, "MF lías": "no",
            "Estabilización": "SO2" if cfg.allow_so2 else "HTST 1000 L/h",
            "Bodega": bd_s, "Almacén de mosto": "25 m³",
            "Embotelladora vino": vb_s, "Tanques vino": tv_s,
            "Pretratamiento cáscara": "agua", "Secador": sec_s,
            "Bodega jugos fruto": bj_s, "Acetificador": ac_s,
            "Embotelladora vinagre": vbot_s, "Tanques vinagre": tvin_s,
            "Enzima bromelaína": "no", "Extractora hojas": "no",
            "Bodega etanol": "no", "Destilación": "no",
            "Digestor": "no", "Motor biogás": "no",
            "Módulo Cítrico": "no", "Módulo Xantana": "no", "Módulo RO Hub": "no",
            "Caldera de biomasa": "no", "Red Pinch": "no", "Bomba de calor": "no",
            "turno3": 0,
        }
        seeds = []
        if hint is not None:
            seeds.append(hint)
        seeds.append(base)
        if vbot_s != "no":
            s_vin = dict(base)
            s_vin["Embotelladora vino"] = "no"
            s_vin["Tanques vino"] = "no"
            s_vin["Enzima bromelaína"] = br_s if cfg.allow_bromelain else "no"
            s_vin["Pretratamiento cáscara"] = "cal 0,1 %"
            seeds.append(s_vin)
        return seeds

    # Solve via parallel HiGHS 1.16 (space-free MPS export + multi-seed warm-start)
    if cfg.solver == "highs" and not _return_raw_vars:
        import highspy
        fd, mps_path = tempfile.mkstemp(suffix=".mps", prefix="v16_")
        os.close(fd)
        try:
            m.writeProblem(mps_path, verbose=False)
            h = highspy.Highs()
            h.setOptionValue("output_flag", False)
            h.setOptionValue("time_limit", float(cfg.time_limit))
            h.setOptionValue("mip_rel_gap", float(cfg.gap))
            h.setOptionValue("threads", 2)
            h.readModel(mps_path)
            if cfg.fix is None:
                cands = _candidate_seeds()
                # Hierarchical K=1 -> K=2 exact warm-start (every K=1 design is 100% feasible for K=2!)
                if cfg.K > 1 and hint is None and cfg.time_limit >= 10.0:
                    try:
                        tl_k1 = min(14.0, max(5.0, 0.35 * cfg.time_limit))
                        cfg_k1 = V16Config(**{**asdict(cfg), "K": 1, "time_limit": tl_k1, "gap": max(0.01, cfg.gap)})
                        res_k1 = build_and_solve_v16(cfg_k1)
                        if "sizes" in res_k1:
                            cands.insert(0, dict(res_k1["sizes"], turno3=res_k1["turno3"]))
                    except Exception:
                        pass
                best_seed_vars = None
                best_seed_obj = -1e18 if cfg.objective == "margin" else 1e18
                for sd in cands:
                    try:
                        cfg_s = V16Config(**{**asdict(cfg), "fix": sd, "time_limit": 2.5, "gap": 0.01, "solver": "scip"})
                        res_s = build_and_solve_v16(cfg_s, _return_raw_vars=True)
                        if res_s is not None and len(res_s[0]) == len(m.getVars()):
                            v_list, obj_s = res_s
                            better = (obj_s > best_seed_obj) if cfg.objective == "margin" else (obj_s < best_seed_obj)
                            if better:
                                best_seed_obj = obj_s
                                best_seed_vars = v_list
                    except Exception:
                        pass
                if best_seed_vars is not None:
                    vmap = {v.name: val_s for v, val_s in zip(m.getVars(), best_seed_vars)}
                    lp_in = h.getLp()
                    hs_in = highspy.HighsSolution()
                    hs_in.col_value = [float(vmap.get(nm, 0.0)) for nm in lp_in.col_names_]
                    h.setSolution(hs_in)
            h.run()
            elapsed = time.time() - t0
            mst = h.getModelStatus()
            status_map = {
                highspy.HighsModelStatus.kOptimal: "optimal",
                highspy.HighsModelStatus.kTimeLimit: "timelimit",
                highspy.HighsModelStatus.kInfeasible: "infeasible",
            }
            status = status_map.get(mst, h.modelStatusToString(mst).lower())
            info = h.getInfo()
            sol_hs = h.getSolution()
            if not sol_hs.value_valid:
                return dict(status=status, elapsed=elapsed, cfg=asdict(cfg))
            lp = h.getLp()
            col_map = dict(zip(lp.col_names_, sol_hs.col_value))
            sol_obj = m.createSol()
            for var_ in m.getVars():
                m.setSolVal(sol_obj, var_, float(col_map.get(var_.name, 0.0)))
            val_ = lambda expr: float(expr) if isinstance(expr, (int, float)) else float(m.getSolVal(sol_obj, expr))
            sizes = {u: O[u][max(range(len(O[u])), key=lambda k: val_(y[u, k]))]["lab"] for u in O}
            gap = float(info.mip_gap) if np.isfinite(info.mip_gap) else 0.0
            obj = float(info.objective_function_value)
            dual_b = float(info.mip_dual_bound) if np.isfinite(info.mip_dual_bound) else obj
        finally:
            if os.path.exists(mps_path):
                os.remove(mps_path)
    else:
        m.optimize()
        elapsed = time.time() - t0
        if _return_raw_vars:
            return ([float(m.getVal(v)) for v in m.getVars()], float(m.getObjVal())) if m.getNSols() > 0 else None
        if m.getNSols() == 0:
            return dict(status=m.getStatus(), elapsed=elapsed, cfg=asdict(cfg))
        val_ = lambda expr: float(expr) if isinstance(expr, (int, float)) else float(m.getVal(expr))
        sizes = {u: O[u][max(range(len(O[u])), key=lambda k: val_(y[u, k]))]["lab"] for u in O}
        status, gap, obj, dual_b = m.getStatus(), float(m.getGap()), float(m.getObjVal()), float(m.getDualbound())

    products = dict(
        fruta_t=val_(tot_fe),
        hojas_t=val_(tot_hh),
        hojas_avail_t=hojas_avail,
        vino_bot_m3=val_(tot_w_bot),
        botellas_vino=val_(tot_w_bot) * 1000.0 / 0.75,
        vino_a_vinagre_m3=val_(quicksum(wv.values())),
        vinagre_total_m3=val_(tot_vin),
        vinagre_granel_m3=val_(tot_v_bulk),
        vinagre_bot_m3=val_(tot_v_bot),
        botellas_vinagre_500ml=val_(tot_v_bot) * 1000.0 / 0.50,
        jugo_cascara_alim_t=val_(tot_pj_food),
        jugo_corazon_alim_t=val_(tot_cj_food),
        harina_t=val_(tot_flour),
        bromelaina_kg=val_(enz_kg_expr),
        etanol_ind_L=val_(tot_etoh_L),
        levadura_kg=val_(tot_yeast_kg),
        citrico_t=val_(tot_cit_t),
        xantana_t=val_(tot_xan_t),
        ro_conc20_t=val_(tot_ro_conc_t),
        ro_sugar_t=val_(tot_s_ro),
        biogas_kwh=val_(quicksum(eb.values())),
        caldera_GJ=val_(quicksum(hb.values())) / 1000.0,
        elec_net_kWh=val_(tot_elec_net),
        heat_glp_MJ=val_(tot_heat_glp),
        water_t=val_(tot_water),
        fossil_GJ=val_(fossil_mj) / 1000.0,
        gwp_proc_t=val_(gwp_proc_kg) / 1000.0,
        gwp_base_t=val_(gwp_base_kg) / 1000.0,
        gwp_net_t=val_(gwp_net_kg) / 1000.0,
    )
    ledger = dict(
        purchase_MM=val_(purchase_expr) / 1e6,
        FCI_MILP_MM=val_(purchase_expr) * LANG / 1e6,
        capex_ann_MM=val_(capex_ann) / 1e6,
        rev_MM=val_(rev_total) / 1e6,
        var_MM=val_(var_total) / 1e6,
        freight_MM=val_(var_freight) / 1e6,
        contrib_MM=val_(contrib) / 1e6,
        rev_breakdown_MM=dict(
            wine_bot=val_(rev_wine_bot) / 1e6, vin_bulk=val_(rev_v_bulk) / 1e6,
            vin_bot=val_(rev_v_bot) / 1e6, flour=val_(rev_flour) / 1e6,
            bromelain=val_(enz_rev_expr) / 1e6, etoh_yeast=val_(rev_etoh) / 1e6,
            citric=val_(rev_citric) / 1e6, xanthan=val_(rev_xanthan) / 1e6,
            ro_hub=val_(rev_ro) / 1e6, elec_exc=val_(rev_elec_exc) / 1e6,
        ),
        var_breakdown_MM=dict(
            fruit=val_(var_fruit) / 1e6, leaves=val_(var_leaves) / 1e6,
            wine_tax_pack=val_(var_wine_tax_pack) / 1e6, vin_bot_pack=val_(var_vin_bot_pack) / 1e6,
            biotech_vc=val_(var_biotech_vc) / 1e6, freight=val_(var_freight) / 1e6,
            chem=val_(var_chem) / 1e6, util=val_(var_util) / 1e6, waste=val_(var_waste) / 1e6,
        ),
    )
    monthly = []
    for mo_ in range(12):
        mts = [(mo_, t_) for t_ in range(K)]
        monthly.append(dict(
            month=mo_ + 1,
            fruta_t=round(sum(val_(fe[mt]) for mt in mts), 2),
            hojas_t=round(sum(val_(hh[mt]) for mt in mts), 2),
            vino_bot_m3=round(sum(val_(w_bot[mt]) for mt in mts), 2),
            vinagre_bot_m3=round(sum(val_(v_bot[mt]) for mt in mts), 2),
            vinagre_granel_m3=round(sum(val_(v_bulk[mt]) for mt in mts), 2),
            harina_t=round(sum(FLOUR_PEEL_PC * val_(sec_p[mt]) + FLOUR_CORE_PC * val_(sec_c[mt]) + LEES_FLOUR * (val_(ldry[mt]) + val_(rdry[mt])) for mt in mts), 2),
            caldera_GJ=round(sum(val_(hb[mt]) for mt in mts) / 1000.0, 2),
            biogas_kWh=round(sum(val_(eb[mt]) for mt in mts), 1),
            elec_net_kWh=round(sum(val_(Edem[mt]) - val_(eu[mt]) for mt in mts), 1),
        ))
    res = dict(
        status=status, elapsed=round(elapsed, 2), obj=obj, dual_bound=dual_b, gap=gap,
        turno3=int(round(val_(y3))), sizes=sizes, products=products, ledger=ledger,
        monthly=monthly, fiscal=WF, cfg=asdict(cfg),
    )
    res["tea"] = evaluate_tea_v16(res, O)
    return res


def evaluate_tea_v16(sol: dict, O: Optional[dict] = None) -> dict:
    """Runs exact reconciled Burk TEA on MILP v16 (verifies 0.0000% FCI & contribution closure)."""
    cfg = V16Config(**sol["cfg"])
    O = O or options_v16(cfg)
    sizes = sol["sizes"]
    pr = sol["products"]
    led = sol["ledger"]
    WF = sol["fiscal"]

    eqs = list(FIXED_AUX_EQS)
    mem_fixed, extra_ops = 0.0, 0
    for u, lab in sizes.items():
        opt = next(o for o in O[u] if o["lab"] == lab)
        if opt["cost"] > 0:
            eqs.append(make_cop_eq(f"{u}: {lab}", opt["cost"]))
        mem_fixed += opt.get("fixed", 0.0)
        extra_ops += opt.get("ops", 0)

    rb = led["rev_breakdown_MM"]
    byp = []
    if pr["vino_bot_m3"] > 1e-6:
        byp.append(dict(name="vino_bot", qty_year=pr["botellas_vino"], price=WF["factory_bot"]))
    if pr["vinagre_bot_m3"] > 1e-6:
        byp.append(dict(name="vinagre_bot_500ml", qty_year=pr["vinagre_bot_m3"] * 1000.0, price=cfg.vin_bot_price_L))
    if pr["vinagre_granel_m3"] > 1e-6:
        byp.append(dict(name="vinagre_granel", qty_year=pr["vinagre_granel_m3"] * 1000.0, price=cfg.vin_bulk_price_L))
    if pr["harina_t"] > 1e-6:
        byp.append(dict(name="harina_fibra", qty_year=pr["harina_t"] * 1000.0, price=cfg.flour_price_kg))
    if pr["bromelaina_kg"] > 1e-6:
        byp.append(dict(name="bromelaina", qty_year=pr["bromelaina_kg"], price=cfg.bromelain_price_kg))
    if rb["etoh_yeast"] > 1e-6:
        byp.append(dict(name="etanol_ind_levadura", qty_year=1.0, price=rb["etoh_yeast"] * 1e6 / VEND))
    if pr["citrico_t"] > 1e-6:
        byp.append(dict(name="acido_citrico", qty_year=pr["citrico_t"] * 1000.0, price=cfg.citric_price_kg))
    if pr["xantana_t"] > 1e-6:
        byp.append(dict(name="goma_xantana", qty_year=pr["xantana_t"] * 1000.0, price=cfg.xanthan_price_kg))
    if rb["ro_hub"] > 1e-6:
        byp.append(dict(name="concentrado_RO_20Brix", qty_year=1.0, price=rb["ro_hub"] * 1e6 / VEND))
    if rb["elec_exc"] > 1e-6:
        byp.append(dict(name="elec_excedente", qty_year=1.0, price=rb["elec_exc"] * 1e6 / VEND))

    if byp:
        first = byp.pop(0)
        main_prod = dict(name=first["name"], unit="u", qty_year=first["qty_year"], price=first["price"])
    else:
        main_prod = dict(name="Ninguno", unit="u", qty_year=0.0, price=0.0)

    vb = led["var_breakdown_MM"]
    fruit_kg = pr["fruta_t"] * 1000.0
    eff_fruit_p = (vb["fruit"] * 1e6 / fruit_kg) if fruit_kg > 1.0 else (cfg.fruit_price_kg if cfg.fruit_price_kg is not None else DT.val("precio_fruta_kg"))
    leaf_vc = cfg.leaf_collection_cop_t if cfg.leaf_collection_cop_t is not None else ACOPIO_VC
    raw = [
        dict(name="Fruta puesta en planta", qty_year=fruit_kg, price=eff_fruit_p, main=True),
        dict(name="Acopio hojas puestas en planta", qty_year=pr["hojas_t"], price=leaf_vc),
        dict(name="Impuesto Ley 1816 + empaque vino", qty_year=1.0, price=vb["wine_tax_pack"] * 1e6),
        dict(name="Empaque vinagre comercial 500 mL", qty_year=1.0, price=vb["vin_bot_pack"] * 1e6),
        dict(name="Insumos/servicios biotecnología industrial", qty_year=1.0, price=vb["biotech_vc"] * 1e6),
        dict(name="Flete fluvial/terrestre salida (todos los productos)", qty_year=1.0, price=vb["freight"] * 1e6),
        dict(name="Reactivos, enzimas, levadura y empaque harina", qty_year=1.0, price=vb["chem"] * 1e6),
        dict(name="Reposición membranas MF/UF/RO (15%/año)", qty_year=1.0, price=mem_fixed),
    ]
    util = [
        dict(name="Electricidad neta ZNI", qty_year=pr["elec_net_kWh"], price_key="elec_COP_kWh"),
        dict(name="Calor GLP neto", qty_year=pr["heat_glp_MJ"], price_key="calor_COP_MJ"),
        dict(name="Agua de planta + PTAR + ARD", qty_year=pr["water_t"], price=WATER_ALL_COP),
    ]
    waste = [dict(name="Compostaje fracciones y lías", qty_year=1.0, price=vb["waste"] * 1e6)]

    has_wine = pr["vino_bot_m3"] + pr["vino_a_vinagre_m3"] > 1.0
    has_vin = pr["vinagre_total_m3"] > 1.0
    has_leaf = pr["hojas_t"] > 1.0
    base_pos = math.ceil(((4 if has_wine else 2) + (2 if pr["harina_t"] > 1.0 else 0)
                          + (1 if has_vin else 0) + (1 if has_leaf else 0)) * 0.75)
    if pr["botellas_vino"] > 100.0:
        base_pos += 1
    cal = dict(tb.calendar(3), shifts=3) if sol["turno3"] else tb.calendar(3)
    total_pos = base_pos + math.ceil(extra_ops / 2.0)

    case = dict(
        name="v16_reformulated", product=main_prod, byproducts=byp,
        raw=raw, utilities=util, waste=waste, equipment=eqs,
        positions=total_pos, calendar=cal, engineer=1,
    )
    ev = tb.evaluate(case, C)
    var_tea_excl_mem = (ev["var"] - mem_fixed) / 1e6
    contrib_tea_MM = ev["revenue"] / 1e6 - var_tea_excl_mem
    fci_gap_pct = abs(led["FCI_MILP_MM"] - ev["FCI"] / 1e6) / max(ev["FCI"] / 1e6, 1.0) * 100.0
    contrib_gap_pct = abs(contrib_tea_MM - led["contrib_MM"]) / max(ev["revenue"] / 1e6, 1.0) * 100.0

    return dict(
        FCI_MM=round(ev["FCI"] / 1e6, 1),
        WC_MM=round(ev["WC"] / 1e6, 1),
        revenue_MM=round(ev["revenue"] / 1e6, 1),
        var_MM=round(ev["var"] / 1e6, 1),
        fixed_MM=round(ev["fixed"] / 1e6, 1),
        ebitda_MM=round((ev["revenue"] - ev["var"] - ev["fixed"]) / 1e6, 1),
        workers=ev["payroll"]["workers"] + 1,
        NPV_MM=round(ev["NPV"] / 1e6, 1),
        MIRR_pct=round(ev["MIRR"] * 100.0, 2) if np.isfinite(ev["MIRR"]) else None,
        payback_yr=round(ev["payback"], 2) if np.isfinite(ev["payback"]) else None,
        reconciliation=dict(FCI_gap_pct=round(fci_gap_pct, 5), contrib_gap_pct=round(contrib_gap_pct, 5)),
        case=case,
    )


if __name__ == "__main__":
    s = build_and_solve_v16(V16Config(fruit_supply_t=6146.0, time_limit=20.0))
    print(f"Smoke v16 S2 (6,146 t): status={s['status']}, gap={s['gap']*100:.2f}%, FCI={s['tea']['FCI_MM']} MM, NPV={s['tea']['NPV_MM']} MM, MIRR={s['tea']['MIRR_pct']}%")
    print("  Reconciliation:", s["tea"]["reconciliation"])
    print("  Products:", {k: round(v, 1) for k, v in s["products"].items() if v > 0.1})
