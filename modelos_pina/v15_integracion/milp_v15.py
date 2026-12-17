"""
milp_v15.py — Unified Continuous-Time Seasonal MILP + Exact Reconciled TEA Engine (v15)
=======================================================================================
Integrates the strongest components of both ecosystems into a single canonical solver:
  1. Continuous-time seasonal MILP (12 months x K=2 variable-length periods, discrete catalogue
     sizing, exact size x hours linearization, shared press with changeovers, perishable buffers,
     Moresi linear winery + tau_fill <= 6 h disjunction, whole-plant fruit + leaves 20.7 kg/t).
  2. Closes BOTH committee debts of corsano v12-v14:
       - Endogenous storage tanks (90 d wine ageing, 30 d vinegar, 30 d AISI 316L oak) + fixed
         auxiliaries inside MILP -> FCI_MILP == FCI_TEA (0.00% discrepancy).
       - Unified accounting basis (unit_rates_v15) -> Contrib_MILP == (Rev_TEA - Var_TEA) (<0.1% gap).
  3. Integrates biopro_sim v6.4 high-value pathways & thermodynamic closures:
       - W1 (I2e): Dealcoholized wine <0.5% v/v (genuinely excise-exempt, closed EtOH distillate,
         tunnel pasteurizer/aseptic CAPEX, 450 COP/L outbound fluvial freight).
       - V1 (I3f): Pineapple balsamic glaze (4.00% w/v AcOH closed, 1.25x vol, 545 kg/m3 sugar,
         vacuum kettle P-407, 450 COP/L freight).
       - V2/V3 (I3g): Oak-aged vinegar (FSC/FDA toasted Q. petraea/Q. alba) + own fiber (5 kg/m3 deducted from flour,
         logical coupling y_v23 <= y_dryer, AISI 316L 30 d battery + 1 mo extra WC).
       - I3cCarr+SD / I3cCarr+Lyo: Green carrageenan bromelain precipitation (0.25% w/v at 4 C,
         96% sugar recovery to S4 vinegar, zero ceramic UF) competing against direct bypass & UF.
       - I5b: Pinch heat-exchanger network (up to 20% drying heat recovery, y_pinch <= y_dryer)
         and pressed-crown PCI_ar = 2,033.5 MJ/t (50% moisture, C3 thermodynamic closure).
       - Legally compliant taxation: Bag-in-Box wine (8.33% v/v) pays full departmental excise
         per 750 mL equivalent (Law 1816/2016 Art. 19-20) — ZERO illegal BiB tax arbitrage.
  4. Dual LCA accounting: both gate-to-gate process GWP100 and cradle-to-gate net GWP100 against
     no-plant counterfactuals (decomposition 90/190/290 kg CO2e/t and leaf open burning).
"""
import os
import sys
import math
import time
import json
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple
import numpy as np
from pyscipopt import Model, quicksum

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
if PARENT not in sys.path:
    sys.path.insert(0, PARENT)

import capacidad as cp
import planta_trl9 as pt
import planificacion_milp as pm
import tea_burk as tb
import tea_lineas as tl
import params as p_mod
import datos as DT

RES_V15 = os.path.join(PARENT, "results", "v15")
os.makedirs(RES_V15, exist_ok=True)

# ----------------------------------------------------------------------------- Canonical constants (v15)
DAYS = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], dtype=float)
HM = DAYS * 24.0
A2 = cp.calendar_hours("burk") / 8766.0   # Mon-Sat 2 shifts effective
A3 = 1.5 * A2                             # Mon-Sat 3 shifts
AC = 0.90                                 # Continuous 24/7 availability
VF = 10.0                                 # m3 per wine/juice fermenter
T_PROC = 12.5 + 2.5                       # h (Murcia 2013 + discharge/CIP)
T_PEEL = DT.val("t_proc_jugo_cascara")    # 12.64 h (Krishnan calibrated)
T_LEAF = DT.val("t_proc_jugo_hojas")      # 14.5 h (Chen 2020 + discharge)
TAU_FILL = DT.val("tau_llenado_max")      # 6.0 h oxidation limit
SUPPLY_BASE = DT.val("oferta_fruta_t")    # 6,146 t/yr EVA 2022 Choco
HOJAS_BASE = DT.val("area_sembrada_ha") * DT.val("hojas_t_ha_ano") * DT.val("frac_acopio_hojas")  # 32,468.75 t/yr

C = dict(tb.COMMON, TRM=DT.val("TRM"))
CRF = C["tasa"] * (1.0 + C["tasa"]) ** C["anios"] / ((1.0 + C["tasa"]) ** C["anios"] - 1.0)
VEND = C["vendido"]                       # 0.95 fraction sold

# Exact Lang factor from tea_burk Sinnott-Towler chain:
# ISBL = listed * (1/(1-0.10)) * 1.05 = 1.16667 * listed; listed = Fi * purchase = 1.3 * purchase
# direct = (1 + 0.23 + 0.15) * ISBL = 1.38 * ISBL
# FCI = (1 + 0.30 + 0.20) * direct = 1.50 * direct
# => FCI / purchase = 1.3 * (1/0.9) * 1.05 * 1.38 * 1.50 = 3.1395 exact!
LANG = C["Fi"] * (1.0 / (1.0 - C["no_listados"])) * (1.0 + C["flete"]) * (1.0 + C["OSBL"] + C["civil"]) * (1.0 + C["EPC"] + C["contingencia"])
AF = LANG * (CRF + C["mantenimiento"] + C["impuestos_locales"])  # COP/yr per COP purchased equipment

# Mass balance fractions (unified 45 / 30 / 10 / 15)
B1 = cp.full_balance(1.0)
FR = dict(pulpa=B1["pulp_t"], cascara=B1["peel_t"], corazon=B1["core_t"], corona=B1["crown_t"])
JUICE_M3_PER_T_PULP = cp.JUICE_YIELD_PULP / cp.RHO_JUICE        # 0.8186 m3/t pulp
WINE_PM = 1.0 - cp.WINE_LOSS                                     # 0.94 m3 wine / m3 must
CAKE_BASE = 1.0 - cp.Y["peel_juice_frac"]                        # 0.422 t cake / t peel
FLOUR_PC = (B1["flour_t"] / B1["peel_t"]) / CAKE_BASE            # t flour / t cake
DRY_W = 1.0 - FLOUR_PC                                           # t water evap / t cake
LEES_REC = 0.60
LEES_FLOUR = 0.11
LEES_DRY_EQ = (1.0 - LEES_FLOUR) / DRY_W
MF_FLUX = 45.0
MF_LOSS, CENT_LOSS, FLOT_LOSS = 0.27, 0.12, 0.18
SIGMA = 1.0                                                      # h changeover cleaning
CH_COST = 20_000.0                                               # COP/changeover

# Utilities & energy constants
E_COP = C["elec_COP_kWh"]       # 1,400 COP/kWh
H_COP = C["calor_COP_MJ"]       # 159 COP/MJ
W_COP = C["agua_COP_t"]         # 28,000 COP/t water
ARD_COP = C["ARD_COP_t"]        # 1,620.98 COP/t wastewater fee
PTAR_COP = DT.val("costo_ptar_m3") * DT.val("frac_efluente")     # 2,250 COP/t water
WATER_ALL_COP = W_COP + ARD_COP + PTAR_COP                       # 31,870.98 COP/t process water (incl. PTAR+ARD)
ELEC_AUX = 1.30                                                  # TEA 1.30x auxiliary/piping power factor
E_EFF_COP = E_COP * ELEC_AUX                                     # 1,820 COP/kWh effective on core process kWh
COMPOST_COP_T = pm.COMPOST_COP_kg * 1000.0                       # 30,000 COP/t

# Vinegar & fermentation stoichiometry
ACET_PROD = 50.0                                                 # kg AcOH / (m3 d)
ACET_YIELD = 0.94
ACID_HEAT = 493.0 / 60.0                                         # 8.2167 MJ/kg AcOH
AERATION_KW_M3 = 1.2                                             # kW / m3 acetifier
VIN_ACID = 50.0                                                  # kg AcOH / m3 (5% w/v)
A_WINE = 65.4 * 60.0 / 46.0 * ACET_YIELD                         # 80.186 kg AcOH / m3 wine
PJ_SUGAR = DT.val("azucar_jugo_cascara")                         # 104 g/kg
PJ_ETOH = DT.val("etanol_jugo_cascara")                          # 0.36 g/g
A_PJ = PJ_SUGAR * PJ_ETOH * 60.0 / 46.0 * ACET_YIELD             # 45.90 kg AcOH / t peel juice
AZ_FERM = DT.val("azucar_fermentable_panela")                    # 0.85
AZ_ETOH = DT.val("rend_etanol_azucar_anadido")                   # 0.42
A_AZ = 1000.0 * AZ_FERM * AZ_ETOH * 60.0 / 46.0 * ACET_YIELD     # 437.71 kg AcOH / t panela
AZ_MAX = DT.val("azucar_max_jugo")                               # 0.15 t/m3 juice
AZ_PRICE_T = DT.val("precio_panela_kg") * 1000.0                 # 3,500,000 COP/t

# Leaf parameters
JF_H = DT.val("jugo_hojas_frac")                                 # 0.76 t juice / t leaves
PF_H = DT.val("pulpa_hojas_frac")                                # 0.18 t pulp / t leaves
PULP_MJ_T = DT.val("ms_pulpa_hojas") * DT.val("hhv_pulpa_hojas") * 1000.0 * 0.80  # 8,008.3 MJ/t pulp
CROWN_MJ_T = DT.val("pci_ar_corona_MJ_t")                        # 2,033.5 MJ/t crown (50% pressed PCI_ar, C3 closure!)
CROWN_VC = 10.0 * E_COP                                          # 14,000 COP/t chipping/pressing
ACOPIO_VC = DT.val("costo_acopio_hojas")                         # 35,400 COP/t leaves
# ---- reformulación 2026-12: gasificación del bagazo y de la hoja entera, hub y módulo de corazón
MS_P_G = DT.val("ms_pulpa_hojas")                                # 0.516 t MS / t bagazo prensado
X_GAS = DT.val("ms_gasif_min")                                   # 0.85 t MS / t a la entrada del gasificador
Q_EV = 3200.0                                                    # MJ / t de agua evaporada (como el secador de torta)
KWH_DENS_TMS = DT.val("elec_densif_kWh_tMS")                     # kWh / t MS briquetada


def gas_coef(ms):
    """Agua a evaporar, PCI y electricidad de briquetado por t de biomasa con materia seca ms."""
    return dict(wd=max(1.0 - ms / X_GAS, 0.0), lhv=ms * (DT.val("hhv_pulpa_hojas") - 1.3) * 1000.0, kwh=KWH_DENS_TMS * ms)


HUB_V15 = {   # ácido cítrico y goma xantana del jugo de cáscara (ejemplos de SuperPro, como dimensionamiento.py)
    "Ácido cítrico": dict(y=DT.val("y_citrico"), tci=DT.val("tci_citrico_ref"), cap=DT.val("cap_citrico_ref"),
                          vc=DT.val("vc_citrico") * DT.val("TRM"), price=DT.val("precio_citrico")),
    "Xantana": dict(y=DT.val("y_xantana_pina"), tci=DT.val("tci_xantana_ref"), cap=DT.val("cap_xantana_ref"),
                    vc=DT.val("vc_xantana") * DT.val("TRM"), price=DT.val("precio_xantana")),
}
CORE_J_V15 = cp.Y["core_juice_frac"]                             # 0.60 t jugo / t corazón
CORE_EVAP = 0.10 + cp.Y["powder_frac_core"] / CORE_J_V15 * 3.0   # t agua / t jugo de corazón (planta_trl9)
CORE_HEAT_MJ = CORE_EVAP * 4500.0                                # MJ / t jugo (secado por aspersión, 4,5 MJ/kg agua) [S]
CORE_KWH = 140.0                                                 # kWh / t jugo (UF y centrífuga, como uf_elec_t_pj) [S]
CORE_PACK_KG = 8000.0                                            # COP / kg de bromelaína (empaque y reactivos, TEA)
L_PER_KG = 1.0 / 0.789
CH4_MJ = DT.val("biogas_jugo_hojas") * DT.val("ch4_biogas") * 35.8
ETA_EL_B, ETA_TH_B = DT.val("eta_el_biogas"), DT.val("eta_th_biogas")
Q_DEST = DT.val("vapor_destilacion") * 2.2                       # MJ/kg EtOH
Q_AD = DT.val("calor_digestor")                                  # MJ/t leaf juice
Q_MAC = 3.9 * (55.0 - 28.0) * 0.4                                # MJ/t pulp
Q_CAKE = DRY_W * 3200.0                                          # MJ/t cake (3.2 MJ/kg water evap)
HEAT_KW_PER_M3H = 1000.0 * p_mod.S_JUICE / 180.16 * 96.6 / 3600.0 * 2.0

# LCA emission factors (kg CO2e per unit)
ETA_GEN = DT.val("eta_grupo_diesel")
ETA_GLP = DT.val("eta_caldera_glp")
EF_KWH = 3.6 / (ETA_GEN * DT.val("pci_diesel")) * DT.val("ef_diesel")        # ~0.972 kg CO2e/kWh
EF_GLP_UTIL = DT.val("ef_glp") / ETA_GLP                                     # ~0.0835 kg CO2e/MJ useful
EF_BIO_FUEL = (DT.val("ef_caldera_bio_ch4") * DT.val("gwp_ch4")
               + DT.val("ef_caldera_bio_n2o") * DT.val("gwp_n2o")) / 1000.0 / 0.80
EF_COMP = DT.val("compost_ch4") * DT.val("gwp_ch4") + DT.val("compost_n2o") * DT.val("gwp_n2o")  # 189.9 kg/t wet
EF_FIELD_PULP = EF_COMP * (DT.val("ms_pulpa_hojas") / DT.val("ms_hojas"))    # ~710 kg/t wet pulp (DM-scaled!)
EF_FIELD_JUICE = EF_COMP * (0.062 / DT.val("ms_hojas"))                      # ~85.3 kg/t wet juice
EF_ACOPIO = DT.val("diesel_acopio_hojas") / DT.val("pci_diesel") * DT.val("ef_diesel")
EF_FRUIT_T = DT.val("dist_fruta_km") * DT.val("ef_transporte")
EF_AZ = DT.val("ef_panela")                                                  # 0.6 kg CO2e/kg
EF_BOT = DT.val("ef_botella")                                                # 0.5 kg CO2e/bottle
EF_LEAK = DT.val("fuga_ch4_biogas") * DT.val("gwp_ch4")
CH4_T = DT.val("biogas_jugo_hojas") * DT.val("ch4_biogas") * 0.717
EF_PTAR_M3 = (DT.val("dqo_efluente_kg_m3") * (1.0 - DT.val("remocion_dqo_ec"))
              * DT.val("remocion_dqo_humedal") * DT.val("bo_ch4_dqo")
              * DT.val("mcf_humedal") * DT.val("gwp_ch4"))                   # wetland CH4 per m3 effluent

# Fiscal regimes (verified chronology: Law 1816, Auto 082/2026, Ruling C-079/2026, DIAN Oficio 4031/2026, 2026 Bill)
FISCAL_REGIMES = {
    "law_1816":     dict(label="Current (Law 1816/2016; 2026 rate)",        e=243.0, av=0.20, iva=0.05),
    "spec_x3":      dict(label="Specific component tripled (729; 20%; 5%)", e=729.0, av=0.20, iva=0.05),
    "d1474_iva5":   dict(label="Decree 1474/2025 rates, 5% VAT",            e=750.0, av=0.30, iva=0.05),
    "d1474_iva19":  dict(label="Decree 1474/2025 rates, 19% VAT",           e=750.0, av=0.30, iva=0.19),
    "bill_2026":    dict(label="2026 fiscal-rescue bill (750; 35%; 19%)",   e=750.0, av=0.35, iva=0.19),
}


def buy_cop(cat: str, need: float) -> float:
    """Purchased equipment cost [COP 2026] at canonical TRM=4,150."""
    if need <= 0:
        return 0.0
    n, s, _ = pt.pick(cat, need)
    k = pt.CAT[cat]
    return tb.equipment_cost(dict(qty=n, size=s, ref_size=k["ref"][0], ref_USD=k["ref"][1], n=k["n"]), C)[0]


def make_eq(cat: str, need: float, name: str, mult_usd: float = 1.0, qty_mult: int = 1) -> dict:
    n, s, _ = pt.pick(cat, need)
    k = pt.CAT[cat]
    return dict(name=name, qty=n * qty_mult, size=s, ref_size=k["ref"][0],
                ref_USD=k["ref"][1] * mult_usd, n=k["n"])


def make_cop_eq(name: str, purchase_cop: float) -> dict:
    """Creates a tea_burk equipment entry whose exact purchase cost equals purchase_cop."""
    ref_usd = purchase_cop / (C["TRM"] * C["IPP_base"] / C["IPP_2024"])
    return dict(name=name, qty=1, size=1.0, ref_size=1.0, ref_USD=ref_usd, n=1.0)


def ferm_cost_cop(n: int) -> float:
    return tb.equipment_cost(dict(qty=n, size=VF, ref_size=VF, ref_USD=pt.fermenter_moresi(VF, True), n=1.0), C)[0]


def wine_fiscal(regime: str = "law_1816", pvp: float = 16000.0, dist_margin: float = 0.35, pack_bot: float = 2400.0) -> dict:
    """Departmental excise + VAT for 750 mL wine (8.3% v/v) AND equivalent per-liter rate for BiB (NO exemption!).

    Law 1816/2016 art. 19 sets the ad valorem base as the retail price per 750 cc "sin incluir el impuesto al consumo"
    (and art. 20, for wines, "sin incluir los impuestos"), so the base excludes VAT AND the excise itself:
        T = e*g + a*(PVP/(1+iva) - T)   =>   T = (e*g + a*PVP/(1+iva)) / (1 + a)        (thesis Eq. 2.6 = Eq. 3.34)
    Until DANE certifies a price for pineapple wine, the plant's own retail price PVP [S] stands in for it.
    (Corrected 2026-12: the earlier code taxed a*PVP/(1+iva), i.e. it left the excise inside its own base.)
    """
    reg = FISCAL_REGIMES[regime]
    deg = DT.val("grado_vino")        # 8.3% v/v
    pvp_no_iva = pvp / (1.0 + reg["iva"])
    excise_bot = (reg["e"] * deg + reg["av"] * pvp_no_iva) / (1.0 + reg["av"])
    factory_bot = pvp_no_iva / (1.0 + dist_margin)
    net_bot = factory_bot - excise_bot - pack_bot
    return dict(
        regime=regime, label=reg["label"], pvp=pvp,
        e=reg["e"], av=reg["av"], iva=reg["iva"],
        factory_bot=factory_bot, excise_bot=excise_bot, pack_bot=pack_bot, net_bot=net_bot,
        factory_L=factory_bot / 0.75, excise_L=excise_bot / 0.75, pack_L=pack_bot / 0.75, net_L=net_bot / 0.75,
        # BiB (5 L) pays IDENTICAL departmental excise per liter (Law 1816 Art. 19-20)! Only pack drops (600 COP/L).
        bib_factory_L=(pvp_no_iva / (1.0 + dist_margin) / 0.75) * 0.85,  # 15% bulk retail discount
        bib_excise_L=excise_bot / 0.75,
        bib_pack_L=600.0,
    )


# Reformulación 2026-12: por defecto la superestructura reformulada es el Caso Base de la tesis (sin vinagre de jugo de
# hoja, sin venta de excedente, con gasificación, hub, módulo de corazón y bromelaína por carragenina). V15_REFORM=0
# restituye el Caso Base anterior (con vinagre de hoja y venta de excedente).
REFORM = os.environ.get("V15_REFORM", "1") != "0"


@dataclass
class V15Config:
    """Configuration for a unified v15 MILP + TEA run."""
    supply_mult: float = 1.0
    leaf_supply_mult: float = 1.0                 # Leaf density sensitivity (1.0=125 t/ha, 0.64=80 t/ha, 0.32=40 t/ha)
    leaf_etoh_kg_t: float = 20.7                  # Stoichiometric design basis (range 6.5 - 20.7)
    fiscal_regime: str = "law_1816"               # 5 Colombian regimes
    wine_pvp_bot: float = 16000.0
    vin_price_L: float = 2200.0
    flour_price_kg: float = 12000.0
    wine_demand_bottles: Optional[float] = 500_000.0   # Central market cap (None = uncapped full Scale B)
    vin_demand_m3: Optional[float] = 3000.0            # Central vinegar cap (None = uncapped)
    allow_specialties: bool = True                # Enables W1 (<0.5%), V1 (glaze), V2/V3 (oak+fiber)
    spec_cap_w1: float = 0.30                     # Proportional cap on W1 (% of total wine sold)
    spec_cap_v1: float = 0.30                     # Proportional cap on V1 (% of base vinegar)
    spec_cap_v23: float = 0.30                    # Proportional cap on V2/V3 (% of base vinegar)
    spec_abs_cap_m3: Optional[float] = 1500.0     # Absolute ceiling per specialty SKU (multi-scale saturation)
    decouple_w1: bool = False                     # If True, W1 (<0.5%) sells as standalone non-alcoholic beverage
    e2_acet_pec_cop: float = 0.0                  # Stage-2 UPS/ATS + 7.5C chiller PEC charged when Acetifier active
    e2_oak_pec_cop: float = 0.0                   # Stage-2 oak surge tank PEC charged when V2/V3 active
    e2_fixed_opex_cop: float = 0.0                # Stage-2 holiday peak-shift OPEX (COP/yr)
    e2_spoil_frac: float = 0.0                    # Stage-2 dynamic spoilage revenue factor (0..1)
    allow_bib: bool = False                       # Bag-in-Box (fully taxed, no illegal exemption)
    allow_carr: bool = REFORM                     # Option B: Green carrageenan bromelain (Carr+SD / Carr+Lyo)
    carr_yield_kg_tcc: float = 3.00               # 3.00 Campos (2019); 1.32 Kjeldahl pure protein
    carr_price_kg: float = 300_000.0
    allow_leaves: bool = True                     # Whole-plant leaf valorization
    allow_panela: bool = True                     # Panela sugar supplementation (<= 0.15 t/m3)
    allow_so2: bool = True                        # If False -> enforces SO2-free MF/HTST/UHPH
    allow_hp: bool = False                        # Acetifier->dryer heat pump (30->80 C, COP 3.0)
    allow_pinch: bool = True                      # Pinch HEN (I5b, recovers 20% drying heat)
    allow_shift3: bool = True
    flat_season: bool = False                     # True = steady-state average flow (H1 baseline)
    gwp_max_t: Optional[float] = None             # H3 epsilon cap (t CO2e/yr)
    gwp_net_mode: bool = True                     # True = net GWP vs decomposing baseline; False = process GWP
    fossil_max_gj: Optional[float] = None         # H2 fossil energy cap (GJ/yr)
    objective: str = "margin"                     # 'margin', 'gwp', 'mcda', 'carbon'
    carbon_price_cop_t: float = 0.0               # objective='carbon': max margin − precio·GWP (COP/t CO2e); suma ponderada
    mcda: Optional[dict] = None
    decomp_factor: float = 189.9                  # kg CO2e/t wet (sensitivity 90 / 190 / 290)
    credit_fruit_cap_t: Optional[float] = None    # M9: crédito de descomposición evitada solo hasta esta fruta (t/a,
                                                  # rechazo 25 % de la oferta 2022); None = toda la fruta comprada (v3)
    K: int = 2                                    # Continuous periods per month
    fix: Optional[dict] = None                    # Fixed design dictionary
    allow: Optional[dict] = None                  # Restricted technology prefixes
    time_limit: float = 180.0
    gap: float = 0.005
    solver: str = "highs"                         # 'highs' (HiGHS 1.16 parallel B&C) or 'scip'
    # ---- reformulación 2026-12 (los valores por defecto reproducen el Caso Base anterior)
    allow_leaf_vinegar: bool = not REFORM         # False: el jugo de hoja no va al vinagre (no existe como producto)
    export_elec: bool = not REFORM                # False: el excedente de electricidad no tiene comprador en la ZNI
    val_exc_kwh: Optional[float] = None           # precio del excedente (None = registro)
    allow_gasif: bool = REFORM                    # secador de bagazo + briquetadora + gasificador con motor
    leaf_whole_gas: bool = False                  # la hoja entera, sin prensar, también puede gasificarse
    ms_leaf_g: float = 0.138                      # t MS / t de hoja entera en esa ruta (anteproyecto: 0.17-0.25)
    gasif_capex_f: float = 1.0
    eta_el_g: Optional[float] = None              # None = registro (0.20)
    eta_th_g: Optional[float] = None              # None = registro (0.35)
    gas_om_kwh: Optional[float] = None            # None = registro (150 COP/kWh)
    allow_hub: bool = REFORM                      # ácido cítrico y xantana del jugo de cáscara
    hub_big: bool = False                         # catálogo del hub hasta escala regional
    hub_price_mult: Optional[dict] = None         # p. ej. {"Ácido cítrico": 1.5}
    allow_core: bool = REFORM                     # módulo de corazón: bromelaína cruda + polvo nutracéutico
    core_brom_kg_t: float = 3.0                   # kg de bromelaína por t de corazón (anteproyecto: 1.5-4.5)
    powder_price_kg: Optional[float] = None       # None = registro (40,000 COP/kg)
    powder_cap_t: Optional[float] = None          # t/año de polvo que absorbe el mercado
    theta_panela: Optional[float] = None          # fracción máxima del ácido que aporta la panela
    eps_reg: Optional[dict] = None                # mínimos de suministro regional: citrico_kg, xantana_kg, harina_t, vinagre_m3


def options_v15(cfg: V15Config) -> Dict[str, List[dict]]:
    """Catalogue options for MILP v15, including endogenous storage tanks & v6.4 specialty/carrageenan modules."""
    O = {}
    O["Frente"] = [dict(lab=f"{s:g} t/h", cap=s,
                        cost=buy_cop("lavado_seleccion", s) + buy_cop("peladora_descorazonadora", s))
                   for s in (1, 2, 3, 5, 10)]
    O["Prensa"] = [dict(lab=f"{s:g} t/h", cap=s,
                        cost=buy_cop("prensa_banda", s) + buy_cop("trituradora", s) + buy_cop("macerador_camisa", s / 1.06 * 1.2))
                   for s in (1, 2, 3, 5)]
    O["Prensa cáscara"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{s:g} t/h", cap=s, cost=buy_cop("prensa_banda", s) + buy_cop("trituradora", s))
        for s in (1, 2, 3)]
    O["Decantadora"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{s:g} t/h", cap=s,
             cost=buy_cop("decantadora", s) + buy_cop("trituradora", s) + buy_cop("macerador_camisa", s / 1.06 * 1.2))
        for s in (1, 2, 3)]
    # Must clarification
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
    # Must stabilization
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
    # Winery (Moresi linear sizing)
    O["Bodega"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{n}×10 m³", cap=(n - 1) * VF / T_PROC,
             cost=ferm_cost_cop(n) + buy_cop("chiller", (n - 1) * VF / T_PROC * HEAT_KW_PER_M3H * 1.1)
             + buy_cop("centrifuga_discos", (n - 1) * VF / T_PROC * 1.5)
             + buy_cop("filtro_cartuchos", (n - 1) * VF / T_PROC * 1.5) + buy_cop("propagador", 0.5))
        for n in (2, 3, 4, 6, 8, 10)]
    # Dryer (includes flour packer when active!)
    pack_flour = buy_cop("empacadora", 1)
    O["Secador"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{s:g} kg agua/h", cap=s / 1000.0 / DRY_W,
             cost=buy_cop("secador_banda", s) + buy_cop("caldera", s * 3.2 / 3.6 * 1.1)
             + buy_cop("molino_tamiz", s / 1000.0 / DRY_W * FLOUR_PC * 1000.0) + pack_flour)
        for s in (50, 100, 200, 300, 500, 800)]
    # Must buffer tank
    O["Almacén de mosto"] = [
        dict(lab=f"{V:g} m³", cap=V,
             cost=(buy_cop("tanque_pulmon", V) if V <= 50 else 1.4 * buy_cop("tanque_guarda", V)))
        for V in (10, 25, 50, 100, 200, 400)]
    # Bottling line (shared by classic wine & W1)
    O["Embotelladora"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{b:g} bot/h", cap=b * 0.75 / 1000.0, cost=buy_cop("embotelladora", b))
        for b in (500, 1000, 2000, 4000)]
    # Juice winery & Acetifier
    O["Bodega cáscara"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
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
    # Peel pretreatment
    O["Pretratamiento cáscara"] = [
        dict(lab="agua", cap=1e6, cost=0.0),
        dict(lab="cal 0,1 %", cap=1e6, cost=buy_cop("mezclador_cal", 2) + buy_cop("dosificador_nutrientes", 1)),
    ]
    # Biomass boiler (crown + leaf pulp)
    O["Caldera de corona"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{q:g} kWt", cap=q * 3.6,
             cost=1.3 * buy_cop("caldera", q) + buy_cop("astilladora_secador_biomasa", q * 3.6 / CROWN_MJ_T))
        for q in (100, 200, 300, 500)]
    # --- ENDOGENOUS STORAGE TANKS (Closes Debt #1 of corsano!) ---
    O["Tanques vino"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{V:g} m³", cap=V, cost=buy_cop("tanque_guarda", V))
        for V in (25, 50, 100, 160, 250, 400, 600)]
    O["Tanques vinagre"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
        dict(lab=f"{V:g} m³", cap=V, cost=buy_cop("tanque_guarda", V))
        for V in (50, 100, 200, 300, 500, 800, 1200)]
    # --- LEAF PROCESSING & BIOGAS & SUGAR HUB ---
    if cfg.allow_leaves:
        O["Extractora hojas"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
            dict(lab=f"{s:g} t/h", cap=s, cost=buy_cop("extrusora_hojas", s))
            for s in (2, 5, 10, 20)]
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
    # --- biopro_sim v6.4 SPECIALTY MODULES (W1, V1, V2/V3) ---
    if cfg.allow_specialties:
        # W1 Dealcoholized wine <0.5% v/v: PEC_ref = 1,050 MM COP at 555.1 m3/yr wine input (510.7 m3 W1 out)
        O["Módulo W1"] = [dict(lab="no", cap=0.0, cost=0.0, ops=0)] + [
            dict(lab=f"{cap:g} m³/a", cap=cap,
                 cost=DT.val("w1_pec_ref_MM") * 1e6 * (cap / 555.1) ** 0.60, ops=2)
            for cap in (200, 400, 650, 1200)]
        # V1 Balsamic Glaze: PEC_ref = 420 MM COP at 373.1 m3_base/yr
        O["Módulo V1"] = [dict(lab="no", cap=0.0, cost=0.0, ops=0)] + [
            dict(lab=f"{cap:g} m³/a", cap=cap,
                 cost=DT.val("v1_pec_ref_MM") * 1e6 * (cap / 373.1) ** 0.60, ops=2)
            for cap in (200, 500, 1000, 1500)]
        # V2/V3 Oak-Aged Gourmet Vinegar + SS316L 30d battery: PEC_ref = 580 MM COP at 373.1 m3_base/yr
        O["Módulo V2/V3"] = [dict(lab="no", cap=0.0, cost=0.0, ops=0)] + [
            dict(lab=f"{cap:g} m³/a", cap=cap,
                 cost=DT.val("v23_pec_ref_MM") * 1e6 * (cap / 373.1) ** 0.60, ops=2)
            for cap in (200, 500, 1000, 1500)]
    else:
        for u in ("Módulo W1", "Módulo V1", "Módulo V2/V3"):
            O[u] = [dict(lab="no", cap=0.0, cost=0.0, ops=0)]
    # --- GREEN CARRAGEENAN BROMELAIN (I3cCarr+SD / I3cCarr+Lyo) vs UF ---
    if cfg.allow_carr:
        # Scale B reference: 2,458.4 t_cc/yr -> ~1,220 t/yr clarified peel+core juice
        # Here peel juice = 0.578 * peel; let capacity be annual t of peel juice processed
        pec_sd = (DT.val("carr_ppt_pec_ref_MM") + DT.val("carr_sd_pec_ref_MM")) * 1e6      # 840 MM
        pec_lyo = (DT.val("carr_ppt_pec_ref_MM") + DT.val("carr_lyo_pec_ref_MM")) * 1e6    # 1,370 MM
        pec_uf = 2640.0e6                                                                   # I3a ceramic UF+Lyo
        O["Enzima cáscara"] = [dict(lab="no", cap=0.0, tech="no", cost=0.0, fixed=0.0, ops=0)]
        for cap_t in (400, 1200, 2500):
            sc = (cap_t / 1220.0) ** 0.60
            O["Enzima cáscara"].append(dict(lab=f"Carr+SD {cap_t:g} t/a", cap=cap_t, tech="Carr+SD",
                                            cost=pec_sd * sc, fixed=0.0, ops=2))
            O["Enzima cáscara"].append(dict(lab=f"Carr+Lyo {cap_t:g} t/a", cap=cap_t, tech="Carr+Lyo",
                                            cost=pec_lyo * sc, fixed=0.0, ops=2))
            O["Enzima cáscara"].append(dict(lab=f"UF {cap_t:g} t/a", cap=cap_t, tech="UF",
                                            cost=pec_uf * sc, fixed=0.15 * 1150e6 * sc, ops=2))
    else:
        O["Enzima cáscara"] = [dict(lab="no", cap=0.0, tech="no", cost=0.0, fixed=0.0, ops=0)]
    # --- PINCH HEN (I5b) & HEAT PUMP (v13) ---
    if cfg.allow_pinch:
        O["Red Pinch"] = [
            dict(lab="no", cap=0.0, cost=0.0),
            dict(lab="Pinch HEN", cap=1.0, cost=DT.val("pinch_pec_ref_MM") * 1e6),
        ]
    else:
        O["Red Pinch"] = [dict(lab="no", cap=0.0, cost=0.0)]
    if cfg.allow_hp:
        hp_ref_cop = DT.val("costo_bomba_calor_kWt") * 100.0 * C["TRM"] * C["IPP_base"] / C["IPP_2024"]
        O["Bomba de calor"] = [dict(lab="no", cap=0.0, cost=0.0)] + [
            dict(lab=f"{q:g} kWt", cap=q * 3.6, cost=hp_ref_cop * (q / 100.0) ** 0.7)
            for q in (25, 50, 100, 200)]
    else:
        O["Bomba de calor"] = [dict(lab="no", cap=0.0, cost=0.0)]
    # ---- reformulación 2026-12
    no_ = [dict(lab="no", cap=0.0, cost=0.0)]
    if cfg.allow_gasif:
        wd_b = gas_coef(MS_P_G)["wd"]
        briq = lambda t: tb.equipment_cost(dict(qty=1, size=max(t, 1e-6), ref_size=0.5, ref_USD=DT.val("costo_briquetadora_USD"), n=0.6), C)[0]
        O["Secador bagazo"] = no_ + [dict(lab=f"{s_:g} kg agua/h", cap=s_ / 1000.0,
                                          cost=cfg.gasif_capex_f * (buy_cop("secador_banda", s_) + briq(s_ / 1000.0 / wd_b * MS_P_G / X_GAS)))
                                     for s_ in (50, 100, 200, 300, 500)]
        O["Gasificador CHP"] = no_ + [dict(lab=f"{q:g} kWe", cap=q, cost=cfg.gasif_capex_f * buy_cop("gasificador_MCI", q), ops=2)
                                      for q in (20, 30, 50, 80, 100)]
    else:
        O["Secador bagazo"], O["Gasificador CHP"] = list(no_), list(no_)
    for prod, sizes in (("Ácido cítrico", (5, 10, 25, 50, 100)), ("Xantana", (2, 5, 10, 25))):
        if not cfg.allow_hub:
            O[prod] = list(no_); continue
        H_ = HUB_V15[prod]; ref_kgh = H_["cap"] * 1000.0 / (AC * 8766.0)
        if cfg.hub_big:
            sizes = sizes + tuple(x for x in (250, 500, 1000) if x <= ref_kgh)
        O[prod] = no_ + [dict(lab=f"{x:g} kg/h", cap=x, cost=H_["tci"] / LANG * C["TRM"] * (x / ref_kgh) ** 0.6, ops=2) for x in sizes]
    if cfg.allow_core:
        O["Módulo corazón"] = no_
        for s_ in (5, 10, 25, 50):
            jh = s_ / 1000.0 / CORE_EVAP                     # t de jugo de corazón por hora
            uf = buy_cop("UF_bromelaina", jh * 1000.0 / 25.0)
            O["Módulo corazón"].append(dict(lab=f"{s_:g} kg agua/h", cap=jh, ops=2, fixed=0.2 * uf,
                                            cost=buy_cop("prensa_banda", jh / CORE_J_V15) + buy_cop("trituradora", jh / CORE_J_V15)
                                            + buy_cop("spray_dryer", s_) + uf + buy_cop("centrifuga_discos", jh)
                                            + buy_cop("tanque_precipitacion", jh * 0.4) + buy_cop("cuarto_frio", 10)))
    else:
        O["Módulo corazón"] = list(no_)
    return O


# Fixed plant auxiliaries always present when plant builds (identical in MILP & TEA!)
FIXED_AUX_EQS = [
    make_eq("cuarto_frio", 10, "Cold room (yeasts, enzymes)"),
    make_eq("generador_N2", 1, "PSA N2 generator (tank inerting)"),
    make_eq("dosificador_nutrientes", 1, "Nutrient doser (DAP)"),
]
FIXED_AUX_PURCHASE = sum(tb.equipment_cost(e, C)[0] for e in FIXED_AUX_EQS)

# Unit process electricity, water, and chemical intensities (shared identically by MILP & TEA!)
KWH_UNIT = dict(
    fruit=12.0,       # kWh/t fruit (washing, peeling, conveying)
    pulp_press=5.0,   # kWh/t pulp pressed
    peel_press=5.0,   # kWh/t peel pressed
    dec_extra=4.5,    # kWh/t pulp extra for decanter
    bod=42.0,         # kWh/m3 must fermented (chiller + centrifuge + pumps)
    flour=45.0,       # kWh/t flour dried/milled
    lees_mf=1.0,      # kWh/m3 lees MF
    n2_wine=0.5,      # kWh/m3 wine N2
    leaf_ext=DT.val("elec_extraccion_hojas"),   # 18.0 kWh/t leaves
    leaf_etoh=DT.val("elec_etanol"),            # 4.0 kWh/t leaf juice
    leaf_ad=DT.val("elec_digestor"),            # 1.28 kWh/t leaf juice
    leaf_pulp=10.0,                             # 10.0 kWh/t leaf pulp to boiler
    crown=10.0,                                 # 10.0 kWh/t crown to boiler
    w1=DT.val("w1_elec_kWh_m3"),                # 47.8 kWh/m3 wine to W1
    v1=25.0,                                    # kWh/m3 base vinegar to V1
    v23=15.0,                                   # kWh/m3 base vinegar to V2/V3
)
WATER_T_PER_T_FRUIT = 0.50 + 0.15               # 0.50 wash + 0.15 CIP (m3/t fruit)
WATER_T_PER_M3_VIN = 0.18                       # dilution & CIP water per m3 vinegar
PECTINASE_COP_T_PULP = 0.25 * tl.M("pectinasa_kg")     # 0.25 kg/t pulp
YEAST_COP_M3_MUST = 0.20 * tl.M("levadura_kg")         # 0.20 kg/m3 must
DAP_COP_M3_MUST = 1600.0
PJ_VC = 0.20 * 60_000.0 + DAP_COP_M3_MUST + 1500.0     # yeast + DAP + SO2 per t peel/leaf juice
ETOH_VC = 0.20 * 60_000.0 + DAP_COP_M3_MUST
LIME_VC_CHEM = 1500.0                                   # Ca(OH)2 per t peel
LIME_KWH = 1.0                                          # mixing kWh/t peel
FLOUR_PACK_COP_T = (1000.0 / 25.0) * 2500.0             # 100,000 COP/t flour (25 kg bags)
VIN_NUTR_COP_KG_ACID = 500.0                            # nutrients + filtration per kg AcOH
LEES_DISP_COP_M3 = 30_000.0
BIO_OM_KWH = 120.0
VAL_EXC_KWH = DT.val("valor_excedente_elec")
ETOH_PRICE_L = DT.val("precio_etanol_L")
YEAST_PRICE_KG = DT.val("precio_levadura_seca")
PJ_FRAC = {"agua": cp.Y["peel_juice_frac"], "cal 0,1 %": 0.684 * 0.95}
CAKE_FRAC = {"agua": 1.0 - cp.Y["peel_juice_frac"], "cal 0,1 %": 1.0 - 0.684}
OPERATOR_ANNUAL_COP = tb.payroll(1, tb.calendar(3), C, engineer=0)["total"] * (1.0 + C["supervision"]) / tb.payroll(1, tb.calendar(3), C, engineer=0)["workers"]


def _extra_shift_cost() -> float:
    c2 = tb.calendar(3)
    c3 = dict(c2, shifts=3)
    return (tb.payroll(6, c3, C, engineer=0)["total"] - tb.payroll(6, c2, C, engineer=0)["total"]) * (1.0 + C["supervision"])


def _solve_fixed_for_warmstart(cfg_s: V15Config):
    return build_and_solve_v15(cfg_s, _return_raw_vars=True)


def build_and_solve_v15(cfg: V15Config, hint: Optional[dict] = None, _return_raw_vars: bool = False) -> dict:
    """Builds and solves the unified v15 continuous-time seasonal MILP, then runs exact TEA reconciliation."""
    t0 = time.time()
    O = options_v15(cfg)
    WF = wine_fiscal(cfg.fiscal_regime, cfg.wine_pvp_bot)
    E_LJ = cfg.leaf_etoh_kg_t
    A_LJ = E_LJ * 60.0 / 46.0 * ACET_YIELD
    YEAST_LJ = DT.val("levadura_jugo_hojas")

    # Specialty unit revenues & variable costs (IDENTICAL to build_tea_case_v15!)
    flete_esp = DT.val("flete_fluvial_esp_L")
    w1_yield = DT.val("w1_rend_vol")                   # 0.92 L W1 / L wine
    w1_price = DT.val("w1_precio_L")                   # 12,500 COP/L
    w1_opex = DT.val("w1_opex_L")                      # 320 COP/L
    w1_pack = 2400.0 / 0.75                            # 3,200 COP/L (750 mL bottle)
    w1_heat_mj = DT.val("w1_calor_MJ_m3")              # 358.7 MJ/m3 wine

    v1_yield = DT.val("v1_rend_vol")                   # 1.25 L glaze / L base vinegar
    v1_price = DT.val("v1_precio_L")                   # 16,000 COP/L
    v1_ingr = DT.val("v1_ingr_opex_L")                 # 2,400 COP/L glaze
    v1_pack = DT.val("v1_empaque_L")                   # 5,200 COP/L glaze
    v1_heat_mj = DT.val("v1_calor_MJ_m3")              # 950 MJ/m3 base
    v1_gwp_m3 = DT.val("v1_gwp_kg_m3")                 # 900 kg CO2e/m3 base

    v23_yield = DT.val("v23_rend_vol")                 # 0.98 L gourmet / L base vinegar
    v23_price = DT.val("v23_precio_L")                 # 13,000 COP/L
    v23_ingr = DT.val("v23_ingr_opex_L")               # 450 COP/L gourmet
    v23_pack = DT.val("v23_empaque_L")                 # 4,200 COP/L gourmet
    v23_fiber_t_m3 = DT.val("v23_fibra_kg_m3") / 1000.0  # 0.005 t flour / m3 base
    v23_gwp_m3 = DT.val("v23_gwp_kg_m3")               # 880 kg CO2e/m3 base

    # Carrageenan bromelain parameters (per t peel juice; 1 t peel juice ~ 1/0.578 t peel)
    # In Campos 2019 / biopro_sim v6.4: yield is kg_complex / t_cc; peel+core juice is 0.49608 m3/t_cc -> ~0.52 t_juice/t_cc
    # So kg_complex per t_peel_juice = carr_yield_kg_tcc / 0.52
    carr_kg_per_t_pj = cfg.carr_yield_kg_tcc / 0.520
    carr_sd_ret = DT.val("carr_sd_ret")                # 0.85
    carr_recup = DT.val("carr_recup_azucar")           # 0.96
    carr_reag_t_pj = DT.val("carr_dosis_kg_m3") / 1.05 * 60_000.0  # 0.25% carrageenan @ 60,000 COP/kg -> ~142,857 COP/t_pj
    carr_elec_sd_t_pj = 18.0                           # kWh/t_pj (cold ppt + centrifuge + spray dryer)
    carr_heat_sd_t_pj = 120.0                          # MJ/t_pj (spray drying)
    carr_elec_lyo_t_pj = 65.0                          # kWh/t_pj (compact freeze drying)
    uf_elec_t_pj = 140.0                               # kWh/t_pj (73.3 kWh/tcc / 0.52)
    uf_kg_per_t_pj = 0.65 / 0.520                      # Nor & Vasiljevic pure TN protein (0.65 kg/tcc)

    m = Model("milp_v15")
    m.hideOutput()
    m.setParam("limits/time", cfg.time_limit)
    m.setParam("limits/gap", cfg.gap)
    m.setParam("separating/maxroundsroot", 5)
    m.setParam("separating/maxrounds", 2)

    # ---------------- Stage 1: discrete design choices
    u_idx = {u: i for i, u in enumerate(O)}
    y = {(u, k): m.addVar(vtype="B", name=f"y_{u_idx[u]}_{k}") for u in O for k in range(len(O[u]))}
    for u in O:
        m.addCons(quicksum(y[u, k] for k in range(len(O[u]))) == 1)
    y3 = m.addVar(vtype="B", name="turno3", ub=1 if cfg.allow_shift3 else 0)

    fix = cfg.fix or {}
    for u, lab in fix.items():
        if u == "turno3":
            m.addCons(y3 == int(lab))
            continue
        if u in O:
            idx = [o["lab"] for o in O[u]].index(lab)
            m.addCons(y[u, idx] == 1)
    for u, prefs in (cfg.allow or {}).items():
        if u in O:
            for k, o in enumerate(O[u]):
                if not any(o["lab"].startswith(pr) for pr in prefs):
                    m.addCons(y[u, k] == 0)

    # Logical couplings
    y_dryer = quicksum(y["Secador", k] for k in range(1, len(O["Secador"])))
    y_v23 = quicksum(y["Módulo V2/V3", k] for k in range(1, len(O["Módulo V2/V3"])))
    y_pinch = quicksum(y["Red Pinch", k] for k in range(1, len(O["Red Pinch"])))
    m.addCons(y_v23 <= y_dryer)        # V2/V3 requires own dietary fiber from dryer (I4a)
    m.addCons(y_pinch <= y_dryer)      # Pinch HEN requires active dryer

    modes = ["pulpa", "cascara"]
    ded = {"pulpa": "Decantadora", "cascara": "Prensa cáscara"}
    yded = {j: quicksum(y[ded[j], k] for k in range(1, len(O[ded[j]]))) for j in modes}

    # Exact Purchased Equipment & Annualized Capital Charge (100% matched with TEA!)
    purchase_expr = quicksum(O[u][k]["cost"] * y[u, k] for u in O for k in range(len(O[u]))) + FIXED_AUX_PURCHASE
    fixed_opt_expr = (
        quicksum(O[u][k].get("fixed", 0.0) * y[u, k] for u in O for k in range(len(O[u])))
        + quicksum(O[u][k].get("ops", 0) * OPERATOR_ANNUAL_COP * y[u, k] for u in O for k in range(len(O[u])))
        + _extra_shift_cost() * y3
    )
    capex_ann = AF * purchase_expr + fixed_opt_expr

    # ---------------- Stage 2: 12 months x K continuous-time periods
    K = cfg.K
    MT = [(mo_, t) for mo_ in range(12) for t in range(K)]
    Hx = float(HM.max())
    supply = SUPPLY_BASE * cfg.supply_mult
    SE = np.ones(12) if cfg.flat_season else pm.SEASON
    rate_in = supply * SE / 12.0 / HM
    rate_h = (HOJAS_BASE * cfg.supply_mult * cfg.leaf_supply_mult * SE / 12.0 / HM) if cfg.allow_leaves else np.zeros(12)

    chi = dict(
        fruta=3.0 * 24.0 * max(rate_in),
        pulpa=1.5, cascara=3.0, jugo=4.0, torta=12.0, lias=2.0, ret=4.0,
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

    def cap_expr(u, mt, staffed):
        nz = [k for k in range(len(O[u])) if O[u][k]["cap"] > 0]
        if not nz:
            return 0.0
        g = {k: m.addVar(lb=0) for k in nz}
        for k in nz:
            m.addCons(g[k] <= Hx * y[u, k])
        m.addCons(quicksum(g.values()) <= (Hs[mt] if staffed else AC * d[mt]))
        return quicksum(O[u][k]["cap"] * g[k] for k in nz)

    def opt_flows(u, mt, staffed):
        nz = [k for k in range(len(O[u])) if O[u][k]["cap"] > 0]
        g = {k: m.addVar(lb=0) for k in nz}
        x = {k: m.addVar(lb=0) for k in nz}
        for k in nz:
            m.addCons(g[k] <= Hx * y[u, k])
            m.addCons(x[k] <= O[u][k]["cap"] * g[k])
        if nz:
            m.addCons(quicksum(g.values()) <= (Hs[mt] if staffed else AC * d[mt]))
        return x

    nv = lambda: {mt: m.addVar(lb=0) for mt in MT}
    tau = {(i, k, mt): m.addVar(lb=0) for i in modes for k in range(len(O["Prensa"])) for mt in MT}
    ncy = {mt: m.addVar(vtype="I", lb=0, ub=4 * HM[mt[0]]) for mt in MT}
    P = {(i, mt): m.addVar(lb=0) for i in modes for mt in MT}
    Pd = {(j, mt): m.addVar(lb=0) for j in modes for mt in MT}

    fe, mfv, bod, sec, loss = nv(), nv(), nv(), nv(), nv()
    ml, ld, ldry, rdry, rd = nv(), nv(), nv(), nv(), nv()
    pj, wv, acid, hb, cr, comp = nv(), nv(), nv(), nv(), nv(), nv()
    # Wine & vinegar split variables (v15)
    w_bot, w_bib, w_1 = nv(), nv(), nv()
    v_bulk, v_1, v_23 = nv(), nv(), nv()
    q_pinch = nv()
    # Leaf & biogas variables
    hh, hx, hje, hjv, hjd, hjr, hpb = nv(), nv(), nv(), nv(), nv(), nv(), nv()
    et, eb, eu, hbio, hbu, hpq, az = nv(), nv(), nv(), nv(), nv(), nv(), nv()
    hgb, hgl, eg, eug, hgu, pjc, pjx, xcj = nv(), nv(), nv(), nv(), nv(), nv(), nv(), nv()   # reformulación
    GB, GL = gas_coef(MS_P_G), gas_coef(cfg.ms_leaf_g)
    ETA_EL_G = cfg.eta_el_g if cfg.eta_el_g is not None else DT.val("eta_el_gasif")
    ETA_TH_G = cfg.eta_th_g if cfg.eta_th_g is not None else DT.val("eta_th_gasif")
    GAS_OM = cfg.gas_om_kwh if cfg.gas_om_kwh is not None else DT.val("om_gasif_COP_kWh")
    VAL_EXC = (cfg.val_exc_kwh if cfg.val_exc_kwh is not None else VAL_EXC_KWH) if cfg.export_elec else 0.0
    POWDER_PRICE = cfg.powder_price_kg if cfg.powder_price_kg is not None else DT.val("precio_polvo_nutraceutico_kg")
    BROM_PRICE = DT.val("precio_bromelaina_kg")
    HUBP = {k: dict(v, price=v["price"] * (cfg.hub_price_mult or {}).get(k, 1.0)) for k, v in HUB_V15.items()}
    brom_per_tj = cfg.core_brom_kg_t / CORE_J_V15                    # kg de bromelaína / t de jugo de corazón
    pow_per_tj = cp.Y["powder_frac_core"] / CORE_J_V15               # t de polvo / t de jugo de corazón
    wf = {}

    OPT = O["Pretratamiento cáscara"]
    Pco = {(k, mt): m.addVar(lb=0) for k in range(len(OPT)) for mt in MT}
    OE = O["Enzima cáscara"]
    xe_tot = {k: m.addVar(lb=0) for k in range(len(OE))}     # Annual peel juice routed to enzyme option k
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

    for q, mt in enumerate(MT):
        mo_ = mt[0]
        # Shared press + changeovers + perishable buffers
        m.addCons(quicksum(tau[i, k, mt] for i in modes for k in range(len(O["Prensa"]))) + SIGMA * ncy[mt] <= Hs[mt])
        for i in modes:
            for k in range(len(O["Prensa"])):
                m.addCons(tau[i, k, mt] <= Hx * y["Prensa", k])
            m.addCons(P[i, mt] <= quicksum(O["Prensa"][k]["cap"] * tau[i, k, mt] for k in range(len(O["Prensa"]))))
            m.addCons(quicksum(tau[i, k, mt] for k in range(len(O["Prensa"]))) <= Hx * (1 - yded[i]))
            m.addCons(Pd[i, mt] <= cap_expr(ded[i], mt, True))
        for i in modes:
            ti = quicksum(tau[i, k, mt] for k in range(len(O["Prensa"])))
            v_lin = {f: m.addVar(lb=0) for f in range(nF)}
            for f in range(nF):
                m.addCons(v_lin[f] <= Hx * y["Frente", f])
                m.addCons(v_lin[f] <= ti)
                m.addCons(v_lin[f] >= ti - Hx * (1 - y["Frente", f]))
            for j in modes:
                if j == i:
                    continue
                Mbig = FR[j] * nm * max(o["cap"] for o in O["Frente"]) * Hx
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
        m.addCons(bod[mt] >= VF / TAU_FILL * AC * (d[mt] - Hx * (1 - wf[mt])))
        for qq in (q, q + 1):
            m.addCons(I["mosto", qq] + VF * (1 - wf[mt])
                      <= quicksum(O["Almacén de mosto"][k]["cap"] * y["Almacén de mosto", k]
                                  for k in range(len(O["Almacén de mosto"]))))

        # Wine portfolio split (w_bot + w_bib + w_1 + wv == WINE_PM * bod)
        m.addCons(w_bot[mt] + w_bib[mt] + w_1[mt] + wv[mt] == WINE_PM * bod[mt])
        if not cfg.allow_bib:
            m.addCons(w_bib[mt] == 0.0)
        if not cfg.allow_specialties:
            m.addCons(w_1[mt] == 0.0)
        # Bottling line covers bottled classic wine + bottled W1 (0.92x vol)
        m.addCons(w_bot[mt] + w1_yield * w_1[mt] <= cap_expr("Embotelladora", mt, True))

        # Dryer & Pinch HEN
        m.addCons(sec[mt] + LEES_DRY_EQ * (ldry[mt] + rdry[mt]) <= cap_expr("Secador", mt, False))
        q_dry_mt = Q_CAKE * (sec[mt] + LEES_DRY_EQ * (ldry[mt] + rdry[mt]))
        m.addCons(q_pinch[mt] <= 0.20 * q_dry_mt)
        m.addCons(q_pinch[mt] <= 0.20 * Q_CAKE * 180.0 * cfg.supply_mult * y_pinch)

        # Peel pretreatment & juice extraction
        Pc = P["cascara", mt] + Pd["cascara", mt]
        Mpc = FR["cascara"] * max(o["cap"] for o in O["Frente"]) * Hx
        m.addCons(quicksum(Pco[k, mt] for k in range(len(OPT))) == Pc)
        for k in range(len(OPT)):
            m.addCons(Pco[k, mt] <= Mpc * y["Pretratamiento cáscara", k])
        m.addCons(pj[mt] + pjc[mt] + pjx[mt] <= quicksum(PJ_FRAC[OPT[k]["lab"]] * Pco[k, mt] for k in range(len(OPT))))
        for prod, var in (("Ácido cítrico", pjc), ("Xantana", pjx)):      # reformulación: hub
            m.addCons(PJ_SUGAR * HUBP[prod]["y"] * var[mt] <= cap_expr(prod, mt, False))
        # reformulación: módulo de corazón (jugo de corazón a bromelaína y polvo; el resto del corazón va a compostaje)
        m.addCons(xcj[mt] <= CORE_J_V15 * FR["corazon"] * fe[mt])
        m.addCons(xcj[mt] <= cap_expr("Módulo corazón", mt, True))

        # Juice winery & vinegar acetification
        m.addCons((pj[mt] + hjv[mt] * T_LEAF / T_PEEL) / 1.05 <= cap_expr("Bodega cáscara", mt, False))
        m.addCons(acid[mt] == A_WINE * wv[mt] + A_PJ * pj[mt] + A_LJ * hjv[mt] + A_AZ * az[mt])
        m.addCons(acid[mt] <= cap_expr("Acetificador", mt, False))
        # Vinegar dilution balance (cannot dilute below 5% w/v without concentration)
        m.addCons(wv[mt] + pj[mt] / cp.RHO_JUICE + hjv[mt] / 1.02 <= acid[mt] / VIN_ACID)
        m.addCons(az[mt] <= (AZ_MAX if cfg.allow_panela else 0.0) * (pj[mt] / cp.RHO_JUICE + hjv[mt] / 1.02))

        # Vinegar product split (v_bulk + v_1 + v_23 == acid / VIN_ACID)
        m.addCons(v_bulk[mt] + v_1[mt] + v_23[mt] == acid[mt] / VIN_ACID)
        if not cfg.allow_specialties:
            m.addCons(v_1[mt] == 0.0)
            m.addCons(v_23[mt] == 0.0)

        # Leaves -> extraction -> juice (ethanol, vinegar, digester, field) + pulp (boiler, field)
        m.addCons(hh[mt] <= rate_h[mo_] * d[mt])
        m.addCons(hx[mt] <= cap_expr("Extractora hojas", mt, True))
        m.addCons(hje[mt] + hjv[mt] + hjd[mt] + hjr[mt] == JF_H * hx[mt])
        if not cfg.allow_leaf_vinegar:                                    # reformulación
            m.addCons(hjv[mt] == 0.0)
        m.addCons(hpb[mt] + hgb[mt] <= PF_H * hx[mt])
        if cfg.allow_gasif:
            m.addCons(GB["wd"] * hgb[mt] + GL["wd"] * hgl[mt] <= cap_expr("Secador bagazo", mt, False))
            m.addCons(eg[mt] <= ETA_EL_G * (GB["lhv"] * hgb[mt] + GL["lhv"] * hgl[mt]) / 3.6)
            m.addCons(eg[mt] <= cap_expr("Gasificador CHP", mt, False))
            m.addCons(eug[mt] <= eg[mt])
            m.addCons(hgu[mt] <= ETA_TH_G / ETA_EL_G * 3.6 * eg[mt])
            if not cfg.leaf_whole_gas:
                m.addCons(hgl[mt] == 0.0)
        else:
            for x_ in (hgb, hgl, eg, eug, hgu):
                m.addCons(x_[mt] == 0.0)
        m.addCons(hje[mt] <= cap_expr("Bodega etanol", mt, False))
        m.addCons(et[mt] == E_LJ * hje[mt])
        m.addCons(et[mt] <= cap_expr("Destilación", mt, False))
        m.addCons(hjd[mt] <= cap_expr("Digestor", mt, False))
        m.addCons(eb[mt] <= ETA_EL_B * CH4_MJ / 3.6 * hjd[mt])
        m.addCons(eb[mt] <= cap_expr("Motor biogás", mt, False))
        m.addCons(eu[mt] <= eb[mt])
        m.addCons(hbio[mt] <= ETA_TH_B / ETA_EL_B * 3.6 * eb[mt])
        m.addCons(hbu[mt] <= hbio[mt])

        # Biomass boiler (pressed crowns PCI_ar + leaf pulp) & heat balance
        m.addCons(hb[mt] <= cap_expr("Caldera de corona", mt, False))
        m.addCons(hb[mt] == CROWN_MJ_T * cr[mt] + PULP_MJ_T * hpb[mt])
        m.addCons(cr[mt] <= FR["corona"] * fe[mt])

        heat_stab = quicksum(OS[k]["heat_mj"] * SB[mt][k] for k in SB[mt])
        Hdem[mt] = m.addVar(lb=0, name=f"Hdem_{mo_}_{mt[1]}")
        m.addCons(Hdem[mt] == (q_dry_mt + Q_MAC * (P["pulpa", mt] + Pd["pulpa", mt]) + heat_stab
                               + Q_DEST * et[mt] + Q_AD * hjd[mt]
                               + w1_heat_mj * w_1[mt] + v1_heat_mj * v_1[mt]
                               + Q_EV * (GB["wd"] * hgb[mt] + GL["wd"] * hgl[mt]) + CORE_HEAT_MJ * xcj[mt]))   # reformulación
        if cfg.allow_hp:
            m.addCons(hpq[mt] <= cap_expr("Bomba de calor", mt, False))
            m.addCons(hpq[mt] * (1.0 - 1.0 / DT.val("cop_bomba_calor")) <= ACID_HEAT * acid[mt])
            m.addCons(hpq[mt] <= Hdem[mt] - Q_DEST * et[mt])
        else:
            m.addCons(hpq[mt] == 0.0)
        m.addCons(hb[mt] + hbu[mt] + hpq[mt] + q_pinch[mt] + hgu[mt] <= Hdem[mt])

        # Period electricity demand (pre-1.30x on core + exact process loads; aeration added monthly)
        hp_cop = DT.val("cop_bomba_calor")
        e_core = (KWH_UNIT["fruit"] * fe[mt]
                  + KWH_UNIT["pulp_press"] * P["pulpa", mt]
                  + KWH_UNIT["peel_press"] * Pc
                  + KWH_UNIT["bod"] * bod[mt]
                  + KWH_UNIT["flour"] * FLOUR_PC * sec[mt])
        e_extra = (KWH_UNIT["dec_extra"] * Pd["pulpa", mt]
                   + quicksum(OC[k].get("kwh", 0.0) * XC[mt][k] for k in XC[mt])
                   + KWH_UNIT["lees_mf"] * ml[mt]
                   + quicksum(OS[k].get("kwh", 0.0) * SB[mt][k] for k in SB[mt])
                   + KWH_UNIT["n2_wine"] * WINE_PM * bod[mt]
                   + ACID_HEAT / 3.6 / 4.0 * acid[mt]
                   + KWH_UNIT["crown"] * cr[mt]
                   + LIME_KWH * quicksum(Pco[k, mt] for k in range(len(OPT)) if OPT[k]["lab"] != "agua")
                   + KWH_UNIT["leaf_ext"] * hx[mt]
                   + KWH_UNIT["leaf_etoh"] * hje[mt]
                   + KWH_UNIT["leaf_ad"] * hjd[mt]
                   + KWH_UNIT["leaf_pulp"] * hpb[mt]
                   + KWH_UNIT["w1"] * w_1[mt] + KWH_UNIT["v1"] * v_1[mt] + KWH_UNIT["v23"] * v_23[mt]
                   + hpq[mt] / (hp_cop * 3.6) - hpq[mt] * (1.0 - 1.0 / hp_cop) / (3.6 * 4.0)
                   + GB["kwh"] * hgb[mt] + GL["kwh"] * hgl[mt] + CORE_KWH * xcj[mt])   # reformulación
        Edem[mt] = m.addVar(lb=0, name=f"Edem_{mo_}_{mt[1]}")
        m.addCons(Edem[mt] == ELEC_AUX * e_core + e_extra)

        # Period process GWP (kg CO2e)
        ef_c = cfg.decomp_factor
        ef_pulp = ef_c * (DT.val("ms_pulpa_hojas") / DT.val("ms_hojas"))
        ef_j = ef_c * (0.062 / DT.val("ms_hojas"))
        w_proc_mt = WATER_T_PER_T_FRUIT * fe[mt] + WATER_T_PER_M3_VIN * (acid[mt] / VIN_ACID)
        G_proc[mt] = (
            EF_KWH * (Edem[mt] - eu[mt] - eug[mt])
            + EF_GLP_UTIL * (Hdem[mt] - hb[mt] - hbu[mt] - hpq[mt] - q_pinch[mt] - hgu[mt])
            + EF_BIO_FUEL * hb[mt] + EF_BIO_FUEL * 0.80 * (GB["lhv"] * hgb[mt] + GL["lhv"] * hgl[mt])
            + ef_c * ((FR["corazon"] + FR["corona"]) * fe[mt] - xcj[mt] / CORE_J_V15 - cr[mt] + comp[mt] + ld[mt] + rd[mt])
            + EF_LEAK * CH4_T * hjd[mt]
            + EF_ACOPIO * hh[mt] + EF_FRUIT_T * fe[mt]
            + ef_pulp * (PF_H * hx[mt] - hpb[mt] - hgb[mt]) + ef_j * hjr[mt]
            + EF_AZ * 1000.0 * az[mt]
            + EF_BOT * (1000.0 / 0.75) * (w_bot[mt] + w1_yield * w_1[mt])
            + v1_gwp_m3 * v_1[mt] + v23_gwp_m3 * v_23[mt]
            + EF_PTAR_M3 * DT.val("frac_efluente") * w_proc_mt
        )

        # Periodic inventory balances
        bal = {
            "fruta": rate_in[mo_] * d[mt] - fe[mt] - loss[mt],
            "pulpa": FR["pulpa"] * fe[mt] - P["pulpa", mt] - Pd["pulpa", mt],
            "cascara": FR["cascara"] * fe[mt] - Pc - comp[mt],
            "jugo": JUICE_M3_PER_T_PULP * (P["pulpa", mt] + Pd["pulpa", mt]) - mfv[mt],
            "lias": quicksum(OC[k]["loss"] * XC[mt][k] for k in XC[mt] if not OC[k].get("ret")) - ml[mt] - ld[mt] - ldry[mt],
            "ret": quicksum(OC[k]["loss"] * XC[mt][k] for k in XC[mt] if OC[k].get("ret")) - rdry[mt] - rd[mt],
            "mosto": quicksum(SB[mt].values()) - bod[mt],
            "torta": quicksum(CAKE_FRAC[OPT[k]["lab"]] * Pco[k, mt] for k in range(len(OPT))) - sec[mt],
            "hojas": hh[mt] - hx[mt] - hgl[mt],
        }
        for k_ in st:
            m.addCons(I[k_, q + 1] == I[k_, q] + bal[k_])

    # ---------------- Annual capacity, market, storage, and coupling constraints
    tot_fe = quicksum(fe.values())
    tot_hh = quicksum(hh.values())
    tot_w_bot = quicksum(w_bot.values())
    tot_w_bib = quicksum(w_bib.values())
    tot_w1 = quicksum(w_1.values())
    tot_wine_sold = tot_w_bot + tot_w_bib + tot_w1
    tot_acid = quicksum(acid.values())
    tot_vin = tot_acid / VIN_ACID
    tot_v_bulk = quicksum(v_bulk.values())
    tot_v1 = quicksum(v_1.values())
    tot_v23 = quicksum(v_23.values())
    tot_pj = quicksum(pj.values())
    tot_flour_prod = FLOUR_PC * quicksum(sec.values()) + LEES_FLOUR * quicksum(ldry[mt] + rdry[mt] for mt in MT)
    tot_flour_sold = m.addVar(lb=0, name="flour_sold_t")
    m.addCons(tot_flour_sold == tot_flour_prod - v23_fiber_t_m3 * tot_v23)

    # Endogenous storage tanks (90 d wine, 30 d vinegar)
    m.addCons((tot_w_bot + tot_w_bib + tot_w1) * (90.0 / 365.0) * 1.1
              <= quicksum(O["Tanques vino"][k]["cap"] * y["Tanques vino", k] for k in range(len(O["Tanques vino"]))))
    m.addCons(tot_vin * (30.0 / 365.0) * 1.1
              <= quicksum(O["Tanques vinagre"][k]["cap"] * y["Tanques vinagre", k] for k in range(len(O["Tanques vinagre"]))))

    # Specialty module capacities & proportional commercial absorption caps
    m.addCons(tot_w1 <= quicksum(O["Módulo W1"][k]["cap"] * y["Módulo W1", k] for k in range(len(O["Módulo W1"]))))
    m.addCons(tot_v1 <= quicksum(O["Módulo V1"][k]["cap"] * y["Módulo V1", k] for k in range(len(O["Módulo V1"]))))
    m.addCons(tot_v23 <= quicksum(O["Módulo V2/V3"][k]["cap"] * y["Módulo V2/V3", k] for k in range(len(O["Módulo V2/V3"]))))
    if not cfg.decouple_w1:
        m.addCons(tot_w1 <= cfg.spec_cap_w1 * tot_wine_sold)
    m.addCons(tot_v1 <= cfg.spec_cap_v1 * tot_vin)
    m.addCons(tot_v23 <= cfg.spec_cap_v23 * tot_vin)
    if cfg.spec_abs_cap_m3 is not None:
        m.addCons(w1_yield * tot_w1 <= cfg.spec_abs_cap_m3)
        m.addCons(v1_yield * tot_v1 <= cfg.spec_abs_cap_m3)
        m.addCons(v23_yield * tot_v23 <= cfg.spec_abs_cap_m3)

    # Market demand ceilings
    if cfg.wine_demand_bottles is not None:
        m.addCons((tot_w_bot + tot_w_bib + w1_yield * tot_w1) * (1000.0 / 0.75) <= cfg.wine_demand_bottles)
    if cfg.vin_demand_m3 is not None:
        m.addCons(tot_vin <= cfg.vin_demand_m3)
    # ---- reformulación: tope de panela, polvo y suministro regional
    tot_cit = quicksum(PJ_SUGAR * HUBP["Ácido cítrico"]["y"] * pjc[mt] for mt in MT)
    tot_xan = quicksum(PJ_SUGAR * HUBP["Xantana"]["y"] * pjx[mt] for mt in MT)
    tot_xcj = quicksum(xcj.values())
    if cfg.theta_panela is not None:
        m.addCons(A_AZ * quicksum(az.values()) <= cfg.theta_panela * tot_acid)
    if cfg.powder_cap_t is not None:
        m.addCons(pow_per_tj * tot_xcj <= cfg.powder_cap_t)
    reg = dict(citrico_kg=tot_cit, xantana_kg=tot_xan, harina_t=tot_flour_sold, vinagre_m3=tot_vin)
    for key_, eps_ in (cfg.eps_reg or {}).items():
        m.addCons(reg[key_] >= eps_)

    # Carrageenan / UF enzyme recovery on peel juice
    m.addCons(quicksum(xe_tot.values()) <= tot_pj)
    for k in range(len(OE)):
        m.addCons(xe_tot[k] <= OE[k]["cap"] * y["Enzima cáscara", k])
    # Carrageenan loses 4% sugars (1 - 0.96); UF loses 23.4% sugars -> accounted as small vinegar revenue offset or directly
    # Here we account for the exact sugar-loss opportunity cost inside enzyme economics & mass balance cleanly:
    enz_rev_expr = 0.0
    enz_vc_expr = 0.0
    enz_elec_expr = 0.0
    enz_heat_expr = 0.0
    for k, o in enumerate(OE):
        if o["tech"] == "Carr+SD":
            enz_rev_expr += VEND * carr_kg_per_t_pj * carr_sd_ret * cfg.carr_price_kg * xe_tot[k]
            enz_vc_expr += (carr_reag_t_pj + (1.0 - carr_recup) * (A_PJ / VIN_ACID) * VEND * cfg.vin_price_L * 1000.0) * xe_tot[k]
            enz_elec_expr += carr_elec_sd_t_pj * xe_tot[k]
            enz_heat_expr += carr_heat_sd_t_pj * xe_tot[k]
        elif o["tech"] == "Carr+Lyo":
            enz_rev_expr += VEND * carr_kg_per_t_pj * cfg.carr_price_kg * xe_tot[k]
            enz_vc_expr += (carr_reag_t_pj + (1.0 - carr_recup) * (A_PJ / VIN_ACID) * VEND * cfg.vin_price_L * 1000.0) * xe_tot[k]
            enz_elec_expr += carr_elec_lyo_t_pj * xe_tot[k]
        elif o["tech"] == "UF":
            enz_rev_expr += VEND * uf_kg_per_t_pj * cfg.carr_price_kg * xe_tot[k]
            enz_vc_expr += (0.234 * (A_PJ / VIN_ACID) * VEND * cfg.vin_price_L * 1000.0) * xe_tot[k]
            enz_elec_expr += uf_elec_t_pj * xe_tot[k]

    # Monthly acetifier aeration + biogas self-consumption ceiling
    OA = O["Acetificador"]
    aer_tot = 0.0
    for mo_ in range(12):
        aer = quicksum(AERATION_KW_M3 * OA[k].get("vol", 0.0) * AC * HM[mo_] * y["Acetificador", k]
                       for k in range(len(OA)))
        m.addCons(quicksum(eu[mo_, t_] + eug[mo_, t_] for t_ in range(K)) <= quicksum(Edem[mo_, t_] for t_ in range(K)) + aer)
        aer_tot += aer

    # Total utilities, water, fossil energy, and dual GWP
    tot_elec_net = quicksum(Edem.values()) + aer_tot + enz_elec_expr - quicksum(eu.values()) - quicksum(eug.values())
    tot_heat_glp = quicksum(Hdem[mt] - hb[mt] - hbu[mt] - hpq[mt] - q_pinch[mt] - hgu[mt] for mt in MT) + enz_heat_expr
    tot_water = WATER_T_PER_T_FRUIT * tot_fe + WATER_T_PER_M3_VIN * tot_vin
    fossil_mj = tot_elec_net * 3.6 / ETA_GEN + tot_heat_glp / ETA_GLP
    gwp_proc_kg = quicksum(G_proc.values()) + EF_KWH * (aer_tot + enz_elec_expr) + EF_GLP_UTIL * enz_heat_expr
    if cfg.credit_fruit_cap_t is not None:
        # Línea base corregida (M9): solo la fruta de rechazo, hasta credit_fruit_cap_t, y las hojas se habrían
        # descompuesto sin planta; la fruta comercial se habría comido. fe_cred = min(tot_fe, cap) por dos cotas
        # superiores (exacto en cualquier óptimo que use el crédito, y el crédito nunca empeora el objetivo).
        fe_cred = m.addVar(lb=0, ub=cfg.credit_fruit_cap_t, name="fe_cred")
        m.addCons(fe_cred <= tot_fe)
        gwp_base_kg = cfg.decomp_factor * (fe_cred + tot_hh)
    else:
        gwp_base_kg = cfg.decomp_factor * (tot_fe + tot_hh)
    gwp_net_kg = gwp_proc_kg - gwp_base_kg

    if cfg.fossil_max_gj is not None:
        m.addCons(fossil_mj <= cfg.fossil_max_gj * 1000.0)
    if cfg.gwp_max_t is not None:
        m.addCons((gwp_net_kg if cfg.gwp_net_mode else gwp_proc_kg) <= cfg.gwp_max_t * 1000.0)

    # ---------------- EXACT REVENUE & VARIABLE COST LEDGER (100% matched with build_tea_case_v15!)
    # Revenues (all multiplied by VEND = 0.95 sold fraction)
    rev_wine_bot = VEND * WF["factory_L"] * 1000.0 * tot_w_bot
    rev_wine_bib = VEND * WF["bib_factory_L"] * 1000.0 * tot_w_bib
    rev_w1 = VEND * w1_price * w1_yield * 1000.0 * tot_w1
    rev_v_bulk = VEND * cfg.vin_price_L * 1000.0 * tot_v_bulk
    rev_v1 = VEND * v1_price * v1_yield * 1000.0 * tot_v1
    rev_v23 = VEND * v23_price * v23_yield * 1000.0 * tot_v23
    rev_flour = VEND * cfg.flour_price_kg * 1000.0 * tot_flour_sold
    rev_etoh = VEND * (ETOH_PRICE_L * L_PER_KG * E_LJ + YEAST_PRICE_KG * YEAST_LJ) * quicksum(hje.values())
    rev_elec_exc = VAL_EXC * (quicksum(eb[mt] - eu[mt] for mt in MT) + quicksum(eg[mt] - eug[mt] for mt in MT))   # reformulación
    rev_hub = VEND * (HUBP["Ácido cítrico"]["price"] * tot_cit + HUBP["Xantana"]["price"] * tot_xan)
    rev_core = VEND * (BROM_PRICE * brom_per_tj + POWDER_PRICE * 1000.0 * pow_per_tj) * tot_xcj
    rev_total = (rev_wine_bot + rev_wine_bib + rev_w1 + rev_v_bulk + rev_v1 + rev_v23
                 + rev_flour + rev_etoh + rev_elec_exc + enz_rev_expr + rev_hub + rev_core)

    # Variable costs (IDENTICAL line items to TEA raw + util + waste!)
    OC, OS = O["Clarificación"], O["Estabilización"]
    var_fruit = DT.val("precio_fruta_kg") * 1000.0 * tot_fe
    var_leaves = ACOPIO_VC * tot_hh
    var_panela = AZ_PRICE_T * quicksum(az.values())
    var_wine_tax_pack = (
        VEND * (WF["excise_L"] + WF["pack_L"]) * 1000.0 * tot_w_bot
        + VEND * (WF["bib_excise_L"] + WF["bib_pack_L"]) * 1000.0 * tot_w_bib
    )
    var_w1 = VEND * (w1_opex + w1_pack + flete_esp) * w1_yield * 1000.0 * tot_w1
    var_v1 = VEND * (v1_ingr + v1_pack + flete_esp) * v1_yield * 1000.0 * tot_v1
    var_v23 = VEND * (v23_ingr + v23_pack + flete_esp) * v23_yield * 1000.0 * tot_v23
    var_chem = (
        PECTINASE_COP_T_PULP * quicksum(P["pulpa", mt] + Pd["pulpa", mt] for mt in MT)
        + (YEAST_COP_M3_MUST + DAP_COP_M3_MUST) * quicksum(bod.values())
        + quicksum(OC[k].get("vc_chem", 0.0) * XC[mt][k] for mt in MT for k in XC[mt])
        + quicksum(OS[k].get("vc_chem", 0.0) * SB[mt][k] for mt in MT for k in SB[mt])
        + LIME_VC_CHEM * quicksum(Pco[k, mt] for mt in MT for k in range(len(OPT)) if OPT[k]["lab"] != "agua")
        + PJ_VC * (tot_pj + quicksum(hjv.values()))
        + ETOH_VC * quicksum(hje.values())
        + VIN_NUTR_COP_KG_ACID * tot_acid
        + FLOUR_PACK_COP_T * tot_flour_sold
        + BIO_OM_KWH * quicksum(eb.values())
        + CH_COST * quicksum(ncy.values())
        + enz_vc_expr
        + GAS_OM * quicksum(eg.values())                                                   # reformulación
        + HUBP["Ácido cítrico"]["vc"] * tot_cit + HUBP["Xantana"]["vc"] * tot_xan
        + CORE_PACK_KG * brom_per_tj * tot_xcj
    )
    var_util = E_COP * tot_elec_net + H_COP * tot_heat_glp + WATER_ALL_COP * tot_water
    var_waste = (
        COMPOST_COP_T * ((FR["corazon"] + FR["corona"]) * tot_fe - tot_xcj / CORE_J_V15 - quicksum(cr.values()) + quicksum(comp.values()))
        + LEES_DISP_COP_M3 * quicksum(ld[mt] + rd[mt] for mt in MT)
    )
    var_total = var_fruit + var_leaves + var_panela + var_wine_tax_pack + var_w1 + var_v1 + var_v23 + var_chem + var_util + var_waste

    e2_ann_penalty = (
        AF * cfg.e2_acet_pec_cop * (1.0 - y["Acetificador", 0])
        + AF * cfg.e2_oak_pec_cop * (1.0 - y["Módulo V2/V3", 0])
        + cfg.e2_fixed_opex_cop
    )
    contrib = (1.0 - cfg.e2_spoil_frac) * rev_total - var_total
    margin_mm = (contrib - capex_ann - e2_ann_penalty) / 1e6

    if cfg.objective == "gwp":
        target_g = (gwp_net_kg if cfg.gwp_net_mode else gwp_proc_kg) / 1000.0
        m.setObjective(target_g - 1e-6 * margin_mm, "minimize")
    elif cfg.objective == "mcda" and cfg.mcda is not None:
        (mb, mw), (gb, gw), w_mc = cfg.mcda["m"], cfg.mcda["g"], cfg.mcda["w"]
        target_g = (gwp_net_kg if cfg.gwp_net_mode else gwp_proc_kg) / 1000.0
        m.setObjective(w_mc * (margin_mm - mw) / (mb - mw) + (1.0 - w_mc) * (gw - target_g) / (gw - gb), "maximize")
    elif cfg.objective == "carbon":
        # Suma ponderada margen–GWP: cada solución óptima es un punto soportado (Pareto-óptimo) del frente de H3, y el
        # precio es la pendiente del frente en ese punto (costo marginal de abatimiento, COP/t CO2e).
        target_g = (gwp_net_kg if cfg.gwp_net_mode else gwp_proc_kg) / 1000.0
        m.setObjective(margin_mm - cfg.carbon_price_cop_t / 1e6 * target_g, "maximize")
    else:
        m.setObjective(margin_mm, "maximize")

    # Helper to build adaptive default warm-start seed compatible with cfg options
    def _default_seed():
        def _pick(u, pref):
            labs = [o["lab"] for o in O[u]]
            if pref in labs:
                return pref
            return labs[-1] if pref != "no" else labs[0]
        return {
            "Frente": _pick("Frente", "1 t/h"),
            "Prensa": _pick("Prensa", "1 t/h"),
            "Prensa cáscara": "no",
            "Decantadora": "no",
            "Clarificación": _pick("Clarificación", "Flotación 0.5 m³/h"),
            "MF lías": "no",
            "Estabilización": _pick("Estabilización", "SO2" if cfg.allow_so2 else "HTST 500 L/h"),
            "Bodega": _pick("Bodega", "2×10 m³"),
            "Secador": _pick("Secador", "50 kg agua/h"),
            "Almacén de mosto": _pick("Almacén de mosto", "10 m³"),
            "Embotelladora": _pick("Embotelladora", "500 bot/h"),
            "Bodega cáscara": _pick("Bodega cáscara", "2×10 m³"),
            "Acetificador": _pick("Acetificador", "10 m³"),
            "Pretratamiento cáscara": "agua",
            "Caldera de corona": "no",
            "Tanques vino": _pick("Tanques vino", "100 m³"),
            "Tanques vinagre": _pick("Tanques vinagre", "300 m³"),
            "Extractora hojas": _pick("Extractora hojas", "2 t/h" if cfg.allow_leaves else "no"),
            "Bodega etanol": "no",
            "Destilación": "no",
            "Digestor": "no",
            "Motor biogás": "no",
            "Módulo W1": _pick("Módulo W1", "200 m³/a" if cfg.allow_specialties else "no"),
            "Módulo V1": _pick("Módulo V1", "1000 m³/a" if cfg.allow_specialties else "no"),
            "Módulo V2/V3": _pick("Módulo V2/V3", "1000 m³/a" if cfg.allow_specialties else "no"),
            "Enzima cáscara": "no",
            "Red Pinch": "no",
            "Bomba de calor": "no",
            "turno3": 0,
        }

    if cfg.solver == "highs" and not _return_raw_vars:
        import tempfile
        import highspy
        fd, mps_path = tempfile.mkstemp(suffix=".mps", prefix="v15_")
        os.close(fd)
        try:
            m.writeProblem(mps_path, verbose=False)
            h = highspy.Highs()
            h.setOptionValue("output_flag", False)
            h.setOptionValue("time_limit", float(cfg.time_limit))
            h.setOptionValue("mip_rel_gap", float(cfg.gap))
            h.setOptionValue("threads", 2)
            h.readModel(mps_path)
            # Inject 0.4s complete feasible warm-start into HiGHS when free MILP
            if cfg.fix is None:
                sd = hint if hint else _default_seed()
                try:
                    cfg_s = V15Config(**{**asdict(cfg), "fix": sd, "time_limit": 5, "gap": 0.01, "solver": "scip"})
                    res_s = _solve_fixed_for_warmstart(cfg_s)
                    if res_s is not None and len(res_s) == len(m.getVars()):
                        vmap = {v.name: val_s for v, val_s in zip(m.getVars(), res_s)}
                        lp_in = h.getLp()
                        hs_in = highspy.HighsSolution()
                        hs_in.col_value = [float(vmap.get(nm, 0.0)) for nm in lp_in.col_names_]
                        h.setSolution(hs_in)
                except Exception:
                    pass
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
        # Complete warm-start injection for SCIP backend
        if cfg.fix is None:
            seeds = []
            if hint:
                seeds.append(hint)
            else:
                def _pick(u, pref):
                    labs = [o["lab"] for o in O[u]]
                    if pref in labs:
                        return pref
                    return labs[-1] if pref != "no" else labs[0]
                base_seed = {
                    "Frente": _pick("Frente", "1 t/h"),
                    "Prensa": _pick("Prensa", "1 t/h"),
                    "Prensa cáscara": "no",
                    "Decantadora": "no",
                    "Clarificación": _pick("Clarificación", "Flotación 0.5 m³/h"),
                    "MF lías": "no",
                    "Estabilización": _pick("Estabilización", "SO2" if cfg.allow_so2 else "HTST 500 L/h"),
                    "Bodega": _pick("Bodega", "2×10 m³"),
                    "Secador": _pick("Secador", "50 kg agua/h"),
                    "Almacén de mosto": _pick("Almacén de mosto", "10 m³"),
                    "Embotelladora": _pick("Embotelladora", "500 bot/h"),
                    "Bodega cáscara": _pick("Bodega cáscara", "2×10 m³"),
                    "Acetificador": _pick("Acetificador", "10 m³"),
                    "Pretratamiento cáscara": "agua",
                    "Caldera de corona": "no",
                    "Tanques vino": _pick("Tanques vino", "100 m³"),
                    "Tanques vinagre": _pick("Tanques vinagre", "300 m³"),
                    "Extractora hojas": _pick("Extractora hojas", "2 t/h" if cfg.allow_leaves else "no"),
                    "Bodega etanol": "no",
                    "Destilación": "no",
                    "Digestor": "no",
                    "Motor biogás": "no",
                    "Módulo W1": _pick("Módulo W1", "200 m³/a" if cfg.allow_specialties else "no"),
                    "Módulo V1": _pick("Módulo V1", "1000 m³/a" if cfg.allow_specialties else "no"),
                    "Módulo V2/V3": _pick("Módulo V2/V3", "1000 m³/a" if cfg.allow_specialties else "no"),
                    "Enzima cáscara": "no",
                    "Red Pinch": "no",
                    "Bomba de calor": "no",
                    "turno3": 0,
                }
                seeds.append(base_seed)
            for sd in seeds:
                try:
                    cfg_s = V15Config(**{**asdict(cfg), "fix": sd, "time_limit": 8, "gap": 0.01, "solver": "scip"})
                    res_s = _solve_fixed_for_warmstart(cfg_s)
                    if res_s is not None and len(res_s) == len(m.getVars()):
                        sol_f = m.createSol()
                        for var_, val_s in zip(m.getVars(), res_s):
                            m.setSolVal(sol_f, var_, val_s)
                        m.addSol(sol_f, free=True)
                except Exception:
                    pass

        m.optimize()
        elapsed = time.time() - t0
        status = m.getStatus()
        if _return_raw_vars:
            return [float(m.getVal(v)) for v in m.getVars()] if m.getNSols() > 0 else None
        if m.getNSols() == 0:
            return dict(status=status, elapsed=elapsed, cfg=asdict(cfg))

        val_ = lambda expr: float(expr) if isinstance(expr, (int, float)) else float(m.getVal(expr))
        sizes = {u: O[u][max(range(len(O[u])), key=lambda k: val_(y[u, k]))]["lab"] for u in O}
        gap = float(m.getGap())
        obj = float(m.getObjVal())
        dual_b = float(m.getDualbound())

    # Extract exact scalar outputs
    pr = dict(
        fruta_t=val_(tot_fe),
        hojas_t=val_(tot_hh),
        hojas_extraidas_t=sum(val_(hx[mt]) for mt in MT),
        mosto_m3=sum(val_(bod[mt]) for mt in MT),
        vino_total_m3=WINE_PM * sum(val_(bod[mt]) for mt in MT),
        vino_bot_m3=val_(tot_w_bot),
        vino_bib_m3=val_(tot_w_bib),
        w1_in_m3=val_(tot_w1),
        w1_out_m3=w1_yield * val_(tot_w1),
        w1_etoh_rec_t=DT.val("w1_etoh_rec_kg_m3") * val_(tot_w1) / 1000.0,
        vino_a_vinagre_m3=sum(val_(wv[mt]) for mt in MT),
        botellas_clasico=val_(tot_w_bot) * 1000.0 / 0.75,
        botellas_w1=w1_yield * val_(tot_w1) * 1000.0 / 0.75,
        vinagre_base_m3=val_(tot_vin),
        vinagre_granel_m3=val_(tot_v_bulk),
        v1_base_m3=val_(tot_v1),
        v1_out_m3=v1_yield * val_(tot_v1),
        v23_base_m3=val_(tot_v23),
        v23_out_m3=v23_yield * val_(tot_v23),
        acido_kg=val_(tot_acid),
        azucar_t=sum(val_(az[mt]) for mt in MT),
        jugo_cascara_vin_t=val_(tot_pj),
        jugo_hojas_vin_t=sum(val_(hjv[mt]) for mt in MT),
        jugo_hojas_etoh_t=sum(val_(hje[mt]) for mt in MT),
        jugo_hojas_dig_t=sum(val_(hjd[mt]) for mt in MT),
        pulpa_hojas_caldera_t=sum(val_(hpb[mt]) for mt in MT),
        corona_caldera_t=sum(val_(cr[mt]) for mt in MT),
        harina_prod_t=val_(tot_flour_prod),
        harina_vendida_t=val_(tot_flour_sold),
        harina_a_v23_t=v23_fiber_t_m3 * val_(tot_v23),
        etanol_kg=sum(val_(et[mt]) for mt in MT),
        elec_net_kWh=val_(tot_elec_net),
        elec_bio_kWh=sum(val_(eb[mt]) for mt in MT),
        elec_bio_usada_kWh=sum(val_(eu[mt]) for mt in MT),
        heat_glp_MJ=val_(tot_heat_glp),
        heat_boiler_MJ=sum(val_(hb[mt]) for mt in MT),
        heat_pinch_MJ=sum(val_(q_pinch[mt]) for mt in MT),
        heat_hp_MJ=sum(val_(hpq[mt]) for mt in MT),
        water_t=val_(tot_water),
        fossil_GJ=val_(fossil_mj) / 1000.0,
        gwp_proc_t=val_(gwp_proc_kg) / 1000.0,
        gwp_base_t=val_(gwp_base_kg) / 1000.0,
        gwp_net_t=val_(gwp_net_kg) / 1000.0,
        enzima_jugo_t=sum(val_(xe_tot[k]) for k in range(1, len(OE))),
        # reformulación
        citrico_kg=val_(tot_cit), xantana_kg=val_(tot_xan),
        jugo_corazon_t=val_(tot_xcj), bromelaina_corazon_kg=brom_per_tj * val_(tot_xcj), polvo_t=pow_per_tj * val_(tot_xcj),
        bagazo_gasif_t=sum(val_(hgb[mt]) for mt in MT), hoja_entera_gasif_t=sum(val_(hgl[mt]) for mt in MT),
        elec_gas_kWh=sum(val_(eg[mt]) for mt in MT), elec_gas_usada_kWh=sum(val_(eug[mt]) for mt in MT),
        calor_gas_usado_MJ=sum(val_(hgu[mt]) for mt in MT),
        enzima_kg=(sum(val_(xe_tot[k]) * carr_kg_per_t_pj * (carr_sd_ret if OE[k]["tech"] == "Carr+SD" else 1.0)
                       for k in range(1, len(OE)) if OE[k]["tech"].startswith("Carr"))
                   + sum(val_(xe_tot[k]) * uf_kg_per_t_pj for k in range(1, len(OE)) if OE[k]["tech"] == "UF")),
    )
    # Detailed variable & revenue breakdown for exact 1-to-1 TEA check
    milp_ledger = dict(
        purchase_MM=val_(purchase_expr) / 1e6,
        FCI_MILP_MM=LANG * val_(purchase_expr) / 1e6,
        capex_ann_MM=val_(capex_ann) / 1e6,
        fixed_opt_MM=val_(fixed_opt_expr) / 1e6,
        rev_MM=val_(rev_total) / 1e6,
        var_MM=val_(var_total) / 1e6,
        contrib_MM=val_(contrib) / 1e6,
        margin_MM=val_(margin_mm),
        rev_breakdown_MM=dict(
            wine_bot=val_(rev_wine_bot) / 1e6, wine_bib=val_(rev_wine_bib) / 1e6,
            w1=val_(rev_w1) / 1e6, v_bulk=val_(rev_v_bulk) / 1e6,
            v1=val_(rev_v1) / 1e6, v23=val_(rev_v23) / 1e6,
            flour=val_(rev_flour) / 1e6, etoh_yeast=val_(rev_etoh) / 1e6,
            elec_exc=val_(rev_elec_exc) / 1e6, bromelain=val_(enz_rev_expr) / 1e6,
            hub=val_(rev_hub) / 1e6, core=val_(rev_core) / 1e6,
        ),
        var_breakdown_MM=dict(
            fruit=val_(var_fruit) / 1e6, leaves=val_(var_leaves) / 1e6,
            panela=val_(var_panela) / 1e6, wine_tax_pack=val_(var_wine_tax_pack) / 1e6,
            w1=val_(var_w1) / 1e6, v1=val_(var_v1) / 1e6, v23=val_(var_v23) / 1e6,
            chem=val_(var_chem) / 1e6, util=val_(var_util) / 1e6, waste=val_(var_waste) / 1e6,
        ),
    )

    # Monthly fruit & vinegar profile (for Stage 2 DES/STN handoff!)
    monthly = []
    for mo_ in range(12):
        monthly.append(dict(
            month=mo_ + 1,
            fruit_t=sum(val_(fe[mo_, t]) for t in range(K)),
            leaves_t=sum(val_(hh[mo_, t]) for t in range(K)),
            wine_m3=WINE_PM * sum(val_(bod[mo_, t]) for t in range(K)),
            vin_m3=sum(val_(acid[mo_, t]) for t in range(K)) / VIN_ACID,
            v23_base_m3=sum(val_(v_23[mo_, t]) for t in range(K)),
            w1_in_m3=sum(val_(w_1[mo_, t]) for t in range(K)),
            v1_base_m3=sum(val_(v_1[mo_, t]) for t in range(K)),
        ))

    res = dict(
        status=status, elapsed=elapsed, gap=gap, obj=obj, dual_bound=dual_b,
        sizes=sizes, turno3=int(round(val_(y3))), products=pr, ledger=milp_ledger,
        monthly=monthly, fiscal=WF, cfg=asdict(cfg),
    )
    # Run exact reconciled TEA immediately
    res["tea"] = evaluate_tea_v15(res, O)
    return res


def evaluate_tea_v15(sol: dict, O: Optional[dict] = None) -> dict:
    """
    Runs tea_burk.evaluate() on the exact equipment list and ledger of MILP v15,
    verifying FCI_MILP == FCI_TEA (0.00%) and Contrib_MILP == (Rev_TEA - Var_TEA) (<0.05%).
    """
    cfg = V15Config(**sol["cfg"])
    O = O or options_v15(cfg)
    sizes = sol["sizes"]
    pr = sol["products"]
    led = sol["ledger"]
    WF = sol["fiscal"]

    # 1. Exact equipment list matching MILP purchase_expr 1-to-1
    eqs = list(FIXED_AUX_EQS)
    mem_fixed = 0.0
    extra_ops = 0
    for u, lab in sizes.items():
        opt = next(o for o in O[u] if o["lab"] == lab)
        if opt["cost"] > 0:
            eqs.append(make_cop_eq(f"{u}: {lab}", opt["cost"]))
        mem_fixed += opt.get("fixed", 0.0)
        extra_ops += opt.get("ops", 0)

    # 2. Exact revenues (main product = vinegar or wine; all others byproducts; all x VEND inside tea_burk!)
    rb = led["rev_breakdown_MM"]
    # Divide by VEND because tea_burk multiplies product & byproducts by C["vendido"] = 0.95
    byp = []
    if pr["vino_bot_m3"] > 1e-6:
        byp.append(dict(name="vino_bot", qty_year=pr["botellas_clasico"], price=WF["factory_bot"]))
    if pr["vino_bib_m3"] > 1e-6:
        byp.append(dict(name="vino_bib", qty_year=pr["vino_bib_m3"] * 1000.0, price=WF["bib_factory_L"]))
    if pr["w1_out_m3"] > 1e-6:
        byp.append(dict(name="w1_dealc", qty_year=pr["w1_out_m3"] * 1000.0, price=DT.val("w1_precio_L")))
    if pr["v1_out_m3"] > 1e-6:
        byp.append(dict(name="v1_glaze", qty_year=pr["v1_out_m3"] * 1000.0, price=DT.val("v1_precio_L")))
    if pr["v23_out_m3"] > 1e-6:
        byp.append(dict(name="v23_oak", qty_year=pr["v23_out_m3"] * 1000.0, price=DT.val("v23_precio_L")))
    if pr["harina_vendida_t"] > 1e-6:
        byp.append(dict(name="harina", qty_year=pr["harina_vendida_t"] * 1000.0, price=cfg.flour_price_kg))
    if rb["etoh_yeast"] > 1e-6:
        byp.append(dict(name="etanol_levadura", qty_year=1.0, price=rb["etoh_yeast"] * 1e6 / VEND))
    if rb["elec_exc"] > 1e-6:
        byp.append(dict(name="elec_excedente", qty_year=1.0, price=rb["elec_exc"] * 1e6 / VEND))
    if rb["bromelain"] > 1e-6:
        byp.append(dict(name="bromelaina", qty_year=pr["enzima_kg"], price=rb["bromelain"] * 1e6 / VEND / max(pr["enzima_kg"], 1e-9)))
    if rb.get("hub", 0.0) > 1e-6:                                         # reformulación
        byp.append(dict(name="citrico_xantana", qty_year=1.0, price=rb["hub"] * 1e6 / VEND))
    if rb.get("core", 0.0) > 1e-6:
        byp.append(dict(name="bromelaina_polvo_corazon", qty_year=1.0, price=rb["core"] * 1e6 / VEND))

    # Main product = bulk vinegar if present else first byproduct
    if pr["vinagre_granel_m3"] > 1e-6:
        main_prod = dict(name="Vinagre de piña 5% a granel", unit="L",
                         qty_year=pr["vinagre_granel_m3"] * 1000.0, price=cfg.vin_price_L)
    elif byp:
        first = byp.pop(0)
        main_prod = dict(name=first["name"], unit="u", qty_year=first["qty_year"], price=first["price"])
    else:
        main_prod = dict(name="Ninguno", unit="u", qty_year=0.0, price=0.0)

    # 3. Exact variable costs (1-to-1 with MILP var_breakdown_MM!)
    vb = led["var_breakdown_MM"]
    raw = [
        dict(name="Fruta de rechazo puesta en planta", qty_year=pr["fruta_t"] * 1000.0, price=DT.val("precio_fruta_kg"), main=True),
        dict(name="Acopio de hojas puestas en planta", qty_year=pr["hojas_t"], price=ACOPIO_VC, key="acopio"),
        dict(name="Panela añadida", qty_year=pr["azucar_t"] * 1000.0, price=DT.val("precio_panela_kg"), key="panela"),
        dict(name="Impuesto al consumo + empaque vino", qty_year=1.0, price=vb["wine_tax_pack"] * 1e6, key="wine_tax_pack"),
        dict(name="OPEX + empaque + flete W1", qty_year=1.0, price=vb["w1"] * 1e6, key="w1_vc"),
        dict(name="Ingredientes + PET + flete V1", qty_year=1.0, price=vb["v1"] * 1e6, key="v1_vc"),
        dict(name="Roble + vidrio + flete V2/V3", qty_year=1.0, price=vb["v23"] * 1e6, key="v23_vc"),
        dict(name="Reactivos, enzimas, levadura y empaque harina", qty_year=1.0, price=vb["chem"] * 1e6, key="chem"),
        dict(name="Reposición de membranas MF/UF (15%/año)", qty_year=1.0, price=mem_fixed, key="membranas"),
    ]
    util = [
        dict(name="Electricidad neta ZNI", qty_year=pr["elec_net_kWh"], price_key="elec_COP_kWh"),
        dict(name="Calor GLP neto", qty_year=pr["heat_glp_MJ"], price_key="calor_COP_MJ"),
        dict(name="Agua de planta + PTAR + ARD", qty_year=pr["water_t"], price=WATER_ALL_COP),
    ]
    waste = [
        dict(name="Compostaje fracciones y lías", qty_year=1.0, price=vb["waste"] * 1e6),
    ]

    # 4. Statutory Colombian payroll (base plant + active modules)
    has_wine = pr["vino_total_m3"] > 1.0
    has_vin = pr["vinagre_base_m3"] > 1.0
    has_leaf = pr["hojas_extraidas_t"] > 1.0
    base_pos = math.ceil(((4 if has_wine else 2) + (2 if pr["harina_prod_t"] > 1.0 else 0)
                          + (1 if has_vin else 0) + (1 if has_leaf else 0)) * 0.75)
    if pr["botellas_clasico"] + pr["botellas_w1"] > 100.0:
        base_pos += 1
    cal = dict(tb.calendar(3), shifts=3) if sol["turno3"] else tb.calendar(3)
    # Add extra_ops directly as positions equivalent (2 workers per active specialty/enzyme line -> ~1 pos/shift)
    total_pos = base_pos + math.ceil(extra_ops / 2.0)

    case = dict(
        name="v15_unified", product=main_prod, byproducts=byp,
        raw=raw, utilities=util, waste=waste, equipment=eqs,
        positions=total_pos, calendar=cal, engineer=1,
    )
    ev = tb.evaluate(case, C)

    # Extra 1-month working capital for V2/V3 oak aging inventory (biopro_sim v6.4 R2 closure)
    extra_wc_v23 = (rb["v23"] * 1e6 / 12.0) if pr["v23_out_m3"] > 1e-6 else 0.0
    if extra_wc_v23 > 0:
        # Adjust DCF exact for extra_wc at t=1 and recovery at t=10
        N = C["anios"]
        r_d = C["tasa"]
        npv_adj = ev["NPV"] - extra_wc_v23 / (1.0 + r_d) + extra_wc_v23 / ((1.0 + r_d) ** N)
    else:
        npv_adj = ev["NPV"]

    # Exact reconciliation metrics (excluding mem_fixed which sits in MILP fixed_opt_MM!)
    var_tea_excl_mem = (ev["var"] - mem_fixed) / 1e6
    contrib_tea_MM = ev["revenue"] / 1e6 - var_tea_excl_mem
    fci_gap_pct = abs(led["FCI_MILP_MM"] - ev["FCI"] / 1e6) / max(ev["FCI"] / 1e6, 1.0) * 100.0
    contrib_gap_MM = contrib_tea_MM - led["contrib_MM"]
    contrib_gap_pct = abs(contrib_gap_MM) / max(ev["revenue"] / 1e6, 1.0) * 100.0

    return dict(
        FCI_MM=ev["FCI"] / 1e6,
        purchase_MM=ev["capex"]["purchase"] / 1e6,
        WC_MM=(ev["WC"] + extra_wc_v23) / 1e6,
        revenue_MM=ev["revenue"] / 1e6,
        var_MM=ev["var"] / 1e6,
        fixed_MM=ev["fixed"] / 1e6,
        opex_MM=(ev["var"] + ev["fixed"]) / 1e6,
        ebitda_MM=(ev["revenue"] - ev["var"] - ev["fixed"]) / 1e6,
        labor_MM=ev["labor"] / 1e6,
        workers=ev["payroll"]["workers"] + 1,  # operators + engineer
        NPV_MM=npv_adj / 1e6,
        MIRR_pct=ev["MIRR"] * 100.0,
        payback_yr=ev["payback"],
        payback_disc_yr=ev["payback_disc"],
        reconciliation=dict(
            FCI_MILP_MM=led["FCI_MILP_MM"],
            FCI_TEA_MM=ev["FCI"] / 1e6,
            FCI_gap_pct=fci_gap_pct,
            contrib_MILP_MM=led["contrib_MM"],
            contrib_TEA_MM=contrib_tea_MM,
            contrib_gap_MM=contrib_gap_MM,
            contrib_gap_pct=contrib_gap_pct,
        ),
        case=case,
    )


if __name__ == "__main__":
    print("=== GATE 1 SMOKE & RECONCILIATION TEST (MILP v15) ===")
    # Test 1: Central capped (500k bot, 3,000 m3 vin) WITHOUT specialties (direct comparison with corsano v12-v14)
    c0 = V15Config(allow_specialties=False, allow_carr=False, time_limit=60)
    r0 = build_and_solve_v15(c0)
    rec0 = r0["tea"]["reconciliation"]
    print(f"[1] Central NO-spec (L1816, 20.7): status={r0['status']} gap={r0['gap']*100:.2f}% | "
          f"margin={r0['obj']:.1f} | FCI={r0['tea']['FCI_MM']:.1f} (gap {rec0['FCI_gap_pct']:.4f}%) | "
          f"contrib_gap={rec0['contrib_gap_MM']:.2f} MM ({rec0['contrib_gap_pct']:.4f}%) | "
          f"VPN={r0['tea']['NPV_MM']:.1f} MM | MIRR={r0['tea']['MIRR_pct']:.2f}%")

    # Test 2: Central capped (500k bot, 3,000 m3 vin) WITH specialties W1+V1+V2/V3 (v15 flagship!)
    c1 = V15Config(allow_specialties=True, allow_carr=False, time_limit=90)
    r1 = build_and_solve_v15(c1)
    rec1 = r1["tea"]["reconciliation"]
    print(f"[2] Central WITH-spec (L1816, 20.7): status={r1['status']} gap={r1['gap']*100:.2f}% | "
          f"margin={r1['obj']:.1f} | FCI={r1['tea']['FCI_MM']:.1f} (gap {rec1['FCI_gap_pct']:.4f}%) | "
          f"contrib_gap={rec1['contrib_gap_MM']:.2f} MM ({rec1['contrib_gap_pct']:.4f}%) | "
          f"VPN={r1['tea']['NPV_MM']:.1f} MM | MIRR={r1['tea']['MIRR_pct']:.2f}%")
    print("    Sizes:", {k: v for k, v in r1["sizes"].items() if v != "no"})
    print("    Products:", {k: round(v, 1) for k, v in r1["products"].items() if v > 0.1})

    # Test 3: Fiscal Shock (2026 Bill: 750 COP/deg, 35% ad val, 19% VAT, NO BiB exemption!) WITH specialties
    c2 = V15Config(fiscal_regime="bill_2026", allow_specialties=True, allow_bib=True, allow_carr=False, time_limit=90)
    r2 = build_and_solve_v15(c2)
    print(f"[3] Fiscal Shock 2026 Bill WITH-spec (NO BiB exempt): status={r2['status']} gap={r2['gap']*100:.2f}% | "
          f"margin={r2['obj']:.1f} | FCI={r2['tea']['FCI_MM']:.1f} | VPN={r2['tea']['NPV_MM']:.1f} MM | MIRR={r2['tea']['MIRR_pct']:.2f}%")
    print("    Wine bot/BiB/W1:", round(r2["products"]["vino_bot_m3"], 1), round(r2["products"]["vino_bib_m3"], 1), round(r2["products"]["w1_out_m3"], 1),
          "| V_bulk/V1/V23:", round(r2["products"]["vinagre_granel_m3"], 1), round(r2["products"]["v1_out_m3"], 1), round(r2["products"]["v23_out_m3"], 1))
