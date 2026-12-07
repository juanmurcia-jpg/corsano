"""
biopro_sim v6.4 — Etapa 1: Optimizador MILP Multiobjetivo con Cierres del Revisor 2
  • Preserva 100 % compatibilidad y handshake 0,00 % con v5.3 y v6.2 (cuando especialidades=False y variable_payroll=False).
  • Linealización PWL de 5 segmentos sobre Q^0,6 (quiebres: 0,00; 0,06; 0,20; 0,50; 1,00; 1,80; error < 0,6 %).
  • Cierres físico-químicos y tecnoeconómicos v6.4 (Revisor 2):
      - I3f (V1 Glaseado Balsámico 250 mL): rendimiento volumétrico corregido a 1,25 L/L (garantiza AcOH = 4,00 % p/v),
        endulzante externo explícito (545 kg/m³_base -> OPEX 2.400 COP/L), calor 0,95 GJ/m³_base, GWP 0,900 t CO2e/m³_base,
        cota proporcional exacta V_3f_base <= cap_3f * V_vin_tot.
      - I2e (W1 Vino Desalcoholizado <0,5 % v/v): balance cerrado del destilado hidroalcohólico (41,9 kg EtOH puro/t_pulpa),
        CAPEX ampliado a 1.050 MM PEC (incluye pasteurizador de túnel / llenado aséptico), OPEX 320 COP/L, elec. 0,032 MWh/t.
      - I2f (W4 L. thermotolerans + GSH-DYP): estequiometría cerrada (ABV = 8,00 % v/v, -0,33 % v/v acorde a 4 g/L láctico + glicerol),
        throughput-adjustment Moresi a 17 °C (u_lthermo PEC_ref = 280 MM COP para fermentadores/chiller extra), elec. 0,0031 MWh/t.
      - I3g (V2/V3 Vinagre Roble Q. humboldtii + Fibra 500 mL): acoplamiento lógico y_3g <= y_4a, deducción másica de fibra (5 kg/m³_base),
        batería AISI 316L (38 m³ para 30 d) -> PEC_ref = 580 MM COP, +1 mes WC inventario de maduración y cota exacta V_3g_base <= cap_3g * V_vin_tot.
      - Nómina dependiente de topología C_nomina(y) y flete fluvial/comercialización de salida en SKUs envasados (450 COP/L).
"""
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Tuple
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


PWL_BREAKS = np.array([0.0, 0.06, 0.20, 0.50, 1.00, 1.80], dtype=float)
PWL_POWERS = PWL_BREAKS ** 0.60
JUICE_S304_M3_PER_T_CC = (4.6021 * 265.0) / (0.40 * 6146.0)  # 0.49608 m3 clarified peel+core juice per t_cc


def get_pwl_breaks_and_powers(fruit_t_yr: float, numbering_up_cap_tph: Optional[float] = None):
    """Returns exact 5-segment PWL breakpoints and Q^0.60 powers (preserving v6.4 legacy breaks <= 1.80x)."""
    s_ratio = fruit_t_yr / REF_FRUIT
    hi = max(1.80, s_ratio * 1.08)
    if hi <= 1.80 + 1e-9:
        brks = PWL_BREAKS.copy()
    else:
        brks = np.array([0.0, 0.05 * hi, 0.18 * hi, 0.45 * hi, 0.85 * hi, hi], dtype=float)
    if numbering_up_cap_tph is not None:
        h_eff = REF_FRUIT / 3.0
        s_cap = (numbering_up_cap_tph * h_eff) / REF_FRUIT
        pwrs = np.where(brks <= s_cap, brks ** 0.60, (brks / s_cap) * (s_cap ** 0.60))
    else:
        pwrs = brks ** 0.60
    return brks, pwrs


# Master Unified Binary Index Registry v6.4 (26 intervals across 5 stages)
MASTER_BINARY_REGISTRY: List[Dict[str, str]] = [
    {"id": "I1a",     "var": "y_1a",    "etapa": "E1: Fraccionamiento",      "nombre": "Lavado, pelado y descorazonado mecánico (P-101: 45/40/15 %)",       "nucleo_milp": "Sí (fija=1)",   "restriccion": "y_1a + y_1b = 1",                                     "fuente": "Campos et al. (2020); biopro_sim v5.3"},
    {"id": "I1b",     "var": "y_1b",    "etapa": "E1: Fraccionamiento",      "nombre": "Triturado y prensado integral sin pelado (licor + torta)",          "nucleo_milp": "Anexo (ext.)",  "restriccion": "y_1a + y_1b = 1",                                     "fuente": "Seguí & Fito (2018); Shaarani et al. (2025)"},
    {"id": "I2w",     "var": "y_2w",    "etapa": "E2: Ruta Pulpa (45 %)",    "nombre": "Plataforma bodega de vino (P-205..P-208, MF 0,2 µm sin SO2)",       "nucleo_milp": "Sí (auxiliar)", "restriccion": "y_2w + y_2c + y_2d = y_1a; y_2a,2b,2e,2f <= y_2w",    "fuente": "Murcia (2013); Laorko (2010); biopro_sim v5.3"},
    {"id": "I2a",     "var": "y_2a",    "etapa": "E2: Ruta Pulpa (45 %)",    "nombre": "Vino embotellado 750 mL clásico (8,33 % v/v, S. cerevisiae)",       "nucleo_milp": "Sí",            "restriccion": "y_2a <= y_2w (mezcla continua >=5 %)",                 "fuente": "Murcia (2013); Ley 1816; D. 1474/2025"},
    {"id": "I2b",     "var": "y_2b",    "etapa": "E2: Ruta Pulpa (45 %)",    "nombre": "Vino a granel / Bag-in-Box (sin impuesto al consumo)",              "nucleo_milp": "Sí",            "restriccion": "y_2b <= y_2w (derivación de P-209)",                   "fuente": "biopro_sim v5.3 (tea.py)"},
    {"id": "I2c",     "var": "y_2c",    "etapa": "E2: Ruta Pulpa (45 %)",    "nombre": "Jugo clarificado estéril en frío (MF 0,2 µm / UF 100 kDa, 8 °C)",   "nucleo_milp": "Param. [⚠]",    "restriccion": "y_2w + y_2c + y_2d = y_1a",                            "fuente": "Carneiro (2002); Vaillant (2001); Morales (2016)"},
    {"id": "I2d",     "var": "y_2d",    "etapa": "E2: Ruta Pulpa (45 %)",    "nombre": "Bioetanol de jugo de rechazo (fermentación directa + destilación)", "nucleo_milp": "Anexo [⚠]",     "restriccion": "y_2w + y_2c + y_2d <= y_1a + y_1b",                    "fuente": "Murcia (2013); Seguí & Fito (2018)"},
    {"id": "I2e",     "var": "y_2e",    "etapa": "E2: Ruta Pulpa (45 %)",    "nombre": "Vino Desalcoholizado <0,5 % v/v (W1: vacío + pasteuriz./asépt.)",   "nucleo_milp": "Esp. v6.4 [⚠]", "restriccion": "y_2e <= y_2w (cota cap_2e; destilado 41,9 kg/t)",      "fuente": "Morata (2022, Cap. 28); Cierre R2 v6.4"},
    {"id": "I2f",     "var": "y_2f",    "etapa": "E2: Ruta Pulpa (45 %)",    "nombre": "Vino Fresco L. thermotolerans + GSH (W4: 8,00 % v/v, 17 °C Moresi)","nucleo_milp": "Esp. v6.4 [⚠]", "restriccion": "y_2f <= y_2w (+280 MM PEC ferm./chiller 17 °C)",       "fuente": "Morata (2022, Caps. 3 y 11); Cierre R2 v6.4"},
    {"id": "I3a",     "var": "y_3a",    "etapa": "E3: Cáscara+Corazón (40%)", "nombre": "UF cerámica 2 etapas (75→10 kDa) + Liofilizador P-306 (polvo)",    "nucleo_milp": "Sí",            "restriccion": "y_3a + y_3b + y_3_der = 1",                            "fuente": "Nor et al. (2016, 2018); biopro_sim v5.3"},
    {"id": "I3b",     "var": "y_3b",    "etapa": "E3: Cáscara+Corazón (40%)", "nombre": "UF cerámica 2 etapas → Concentrado líquido frío (sin P-306)",      "nucleo_milp": "Param. [⚠]",    "restriccion": "y_3a + y_3b + y_3_der = 1",                            "fuente": "Seguí & Fito (2018)"},
    {"id": "I3c_SD",  "var": "y_3c_carr_sd",  "etapa": "E3: Cáscara+Corazón (40%)", "nombre": "Precipitación verde carragenina (0,25%) + Spray-Dry (85% ret.)",  "nucleo_milp": "Opción B [⚠]",  "restriccion": "y_3a + y_3b + y_3c_carr_sd + y_3c_carr_lyo + y_3_der = 1", "fuente": "Campos et al. (2019, 2020); Opción B v6.4"},
    {"id": "I3c_Lyo", "var": "y_3c_carr_lyo", "etapa": "E3: Cáscara+Corazón (40%)", "nombre": "Precipitación verde carragenina (0,25%) + Liofiliz. compacta",     "nucleo_milp": "Opción B [⚠]",  "restriccion": "y_3a + y_3b + y_3c_carr_sd + y_3c_carr_lyo + y_3_der = 1", "fuente": "Campos et al. (2019, 2020); Opción B v6.4"},
    {"id": "I3d",     "var": "y_3d",    "etapa": "E3: Cáscara+Corazón (40%)", "nombre": "Extracción de fenoles (EtOH 80:20) + Secado por atomización",      "nucleo_milp": "Anexo [⚠]",     "restriccion": "Excluyente en E3",                                     "fuente": "Lourenço et al. (2021)"},
    {"id": "I3_der",  "var": "y_3_der", "etapa": "E3: Cáscara+Corazón (40%)", "nombre": "Derivación directa sin UF → S4 redimensionada (2×6 m³, 8 m³)",     "nucleo_milp": "Sí (Lazo E2)",  "restriccion": "y_3a + y_3b + y_3_der = 1 (+303,3 MM PEC)",            "fuente": "Validación Etapa 2 (biopro_sim v6.1–v6.2)"},
    {"id": "I3e",     "var": "y_3e",    "etapa": "E3: Cáscara+Corazón (40%)", "nombre": "Vinagre base 5,0 % p/v (P-402 → P-404 8 m³ → P-405)",              "nucleo_milp": "Sí (fija=1)",   "restriccion": "V_vin_tot = V_3e_granel + V_3f_base + V_3g_base",      "fuente": "Emde (2017); Bekatorou (2020); biopro_sim v6.1"},
    {"id": "I3f",     "var": "y_3f",    "etapa": "E3: Derivados Vinagre",    "nombre": "Glaseado Balsámico Piña (V1: 250 mL, 4,0 % AcOH, 1,25x, jarabe)",   "nucleo_milp": "Esp. v6.4 [⚠]", "restriccion": "y_3f <= y_3e; V_3f_base <= cap_3f * V_vin_tot",        "fuente": "Bekatorou (2020, Cap. 9); Cierre R2 v6.4"},
    {"id": "I3g",     "var": "y_3g",    "etapa": "E3: Derivados Vinagre",    "nombre": "Vinagre Gourmet Q. humboldtii (316L 30d) + Fibra I4a (V2/V3)",      "nucleo_milp": "Esp. v6.4 [⚠]", "restriccion": "y_3g <= y_3e; y_3g <= y_4a; V_3g <= cap_3g*V_vin",     "fuente": "Bekatorou (2020, Cap. 14); Cierre R2 v6.4"},
    {"id": "I4a",     "var": "y_4a",    "etapa": "E4: Tortas Fibrosas",      "nombre": "Secador de banda P-501 + molino → Harina de fibra dietaria (8%)",   "nucleo_milp": "Sí",            "restriccion": "y_4a + y_4b + y_4c = 1 (descuenta 5 kg/m³ a I3g)",     "fuente": "Campos (2020); Selani (2014); biopro_sim v5.3"},
    {"id": "I4b",     "var": "y_4b",    "etapa": "E4: Tortas Fibrosas",      "nombre": "SSF de torta húmeda (+ celulasas) → Bioetanol (5,4 % v/v)",         "nucleo_milp": "Anexo [⚠]",     "restriccion": "y_4a + y_4b + y_4c = 1",                               "fuente": "Seguí & Fito (2018)"},
    {"id": "I4c",     "var": "y_4c",    "etapa": "E4: Tortas Fibrosas",      "nombre": "Alimento animal / Ensilaje húmedo (cero secado térmico)",           "nucleo_milp": "Param. [⚠]",    "restriccion": "y_4a + y_4b + y_4c = 1",                               "fuente": "Chaudhary (2019); Vasiljevic (2020)"},
    {"id": "I5a",     "var": "y_5a",    "etapa": "E5: Térmica y Coronas",    "nombre": "Prensa P-503P (50 % hum.) + Caldera PCI_ar (P-503) + GLP",          "nucleo_milp": "Sí",            "restriccion": "y_5a + y_5b + y_5c + y_5d = 1",                        "fuente": "biopro_sim v5.2–v5.3"},
    {"id": "I5b",     "var": "y_5b",    "etapa": "E5: Térmica y Coronas",    "nombre": "Caldera PCI_ar + Red de integración térmica Pinch (Q_rec=759 GJ)",  "nucleo_milp": "Param. [⚠]",    "restriccion": "y_5b <= y_4a; y_5a + y_5b + y_5c + y_5d = 1",          "fuente": "biopro_sim v5.3 (pinch.py)"},
    {"id": "I5c",     "var": "y_5c",    "etapa": "E5: Térmica y Coronas",    "nombre": "Biometanización anaerobia (coronas + licor S-501W) → Biogás CHP",   "nucleo_milp": "Anexo [⚠]",     "restriccion": "y_5a + y_5b + y_5c + y_5d = 1",                        "fuente": "Bardiya (1996); Aristizábal-Marulanda (2019)"},
    {"id": "I5d",     "var": "y_5d",    "etapa": "E5: Térmica y Coronas",    "nombre": "Calefacción 100 % GLP (sin caldera ni prensado de coronas)",        "nucleo_milp": "Sí",            "restriccion": "y_5a + y_5b + y_5c + y_5d = 1",                        "fuente": "biopro_sim v6.0–v6.4"},
    {"id": "I5e1",    "var": "y_5e1",   "etapa": "E5E: Eléctrica ZNI",       "nombre": "Generación eléctrica 100 % Diésel ZNI (1.400 COP/kWh)",             "nucleo_milp": "Sí (fija=1)",   "restriccion": "y_5e1 + y_5e2 = 1",                                    "fuente": "biopro_sim v5.3"},
    {"id": "I5e2",    "var": "y_5e2",   "etapa": "E5E: Eléctrica ZNI",       "nombre": "Microrred híbrida Solar PV + BESS + Respaldo Diésel",               "nucleo_milp": "Anexo [⚠]",     "restriccion": "y_5e1 + y_5e2 = 1",                                    "fuente": "Pendiente radiación ZNI"},
]


DIMENSIONAL_HOMOLOGATION_TABLE: List[Dict[str, str]] = [
    {"corriente": "S-101 Piña de rechazo",           "magnitud": "Base de cálculo másica",   "valor_modelo": "6.146,0 t/año (base húmeda)",   "equivalencia": "1.155,4 t/año base seca (81,2 % H2O)",           "fuente": "EVA 2022 Chocó; Murcia (2013)"},
    {"corriente": "S-205 Mosto estéril MF (sin SO2)", "magnitud": "Densidad de corriente",    "valor_modelo": "ρ = 1,0648 kg/L",               "equivalencia": "697,30 L/t_pulpa = 742,49 kg/t_pulpa",           "fuente": "biopro_sim v5.3 (core/stream.py)"},
    {"corriente": "S-207 Vino clásico (I2a/I2b)",    "magnitud": "Grado alcohólico y ρ",     "valor_modelo": "8,33 % v/v; ρ = 0,9920 kg/L",   "equivalencia": "6,62 % p/p etanol; 669,04 L/t_pulpa = 892,1 bot/t", "fuente": "Ley 1816; v5.3"},
    {"corriente": "S-207E Vino Desalcoholizado (I2e)","magnitud": "EtOH residual y destilado","valor_modelo": "<0,5 % v/v; 0,92x vol",         "equivalencia": "615,52 L/t_pulpa + 41,9 kg EtOH puro rec./t_pulpa", "fuente": "Morata (2022, Cap. 28); Cierre R2"},
    {"corriente": "S-207F Vino L. thermotol. (I2f)", "magnitud": "Alcohol cerrado y láctico","valor_modelo": "8,00 % v/v; 2–4 g/L láctico",   "equivalencia": "−0,33 °alc. (4 g/L láctico + 2,2 g/L glicerol); 17 °C", "fuente": "Morata (2022, Caps. 3 y 11); Cierre R2"},
    {"corriente": "S-304 Jugo clarif. C+C (deriv.)", "magnitud": "Densidad y volumen/lote",  "valor_modelo": "ρ = 1,0495 kg/L (4.602 L/lote)","equivalencia": "+25,6 % volumen y +23,4 % azúcares vs. S-309",   "fuente": "Validación Etapa 2 (v6.1)"},
    {"corriente": "S-405 Vinagre base 5,0 % p/v",    "magnitud": "Acidez % p/v vs. % p/p",   "valor_modelo": "5,00 % p/v; ρ = 1,0100 kg/L",   "equivalencia": "4,95 % p/p AcOH; 505,9 L/t_CC (1.243,7 m³/año)", "fuente": "NTC 2188; Bekatorou (2020)"},
    {"corriente": "S-405F Glaseado Balsámico (I3f)", "magnitud": "AcOH y endulzante cerrado","valor_modelo": "4,00 % p/v AcOH; 38 °Brix",     "equivalencia": "Rend. máx. 1,25 L/L_vin; 545 kg azúcar ext./m³", "fuente": "Bekatorou (2020, Cap. 9); Cierre R2"},
    {"corriente": "S-405G Vinagre Roble+Fibra (I3g)","magnitud": "Holdup 316L y fibra I4a",  "valor_modelo": "5 g/L Q. humboldtii; 5 kg/m³ fib.","equivalencia": "30 d maduración (38,3 m³ 316L); rend. 0,98 L/L", "fuente": "Bekatorou (2020, Cap. 14); Cierre R2"},
    {"corriente": "S-502/503 Torta → Harina fibra",  "magnitud": "Base húmeda vs. producto", "valor_modelo": "73 % H2O → 8 % H2O (P-501)",    "equivalencia": "0,3151 t_harina/t_torta − 0,005·V_3g_base",      "fuente": "Campos (2020); v6.4"},
    {"corriente": "S-501P Coronas prensadas P-503P", "magnitud": "Poder calorífico PCI_bs/ar","valor_modelo": "PCI_bs=15,8 → PCI_ar=6,78 MJ/kg","equivalencia": "Al 50 % hum., η=80 % → 2,0335 GJ_útil/t_corona", "fuente": "Revisión Crítica #1 (v5.2)"},
    {"corriente": "Moneda e indexación CAPEX",       "magnitud": "Base monetaria y CEPCI",   "valor_modelo": "MM COP constantes 2026",        "equivalencia": "CEPCI = 800; TRM = 4.150 COP/USD; Lang = 3,14",  "fuente": "Catálogo Tabla 3.1; v5.3"},
]


@dataclass
class SynthesisParams:
    """
    Economic, fiscal, Stage-2 calibration, and v6.4 Reviewer-2 rigorously closed parameters.
    Setting all specialty flags=False and variable_payroll=False reproduces v5.3 and v6.2 bit-for-bit.
    """
    fruit_t_yr: float = 6146.0
    fiscal_regime: str = "ley_1816"          # 'ley_1816' or 'decreto_1474'
    stage2_calibrated: bool = True
    lang_factor: float = 3.14
    discount_rate: float = 0.10
    horizon_years: int = 10
    year1_ramp_up: float = 0.50
    fraction_sold: float = 0.95
    income_tax_rate: float = 0.35
    zomac_discount_factor: float = 1.00
    capex_multiplier: float = 1.00           # Global CAPEX multiplier (for +/-30% Monte Carlo LHS)

    # Core v5.3–v6.2 prices & utilities
    fruit_price_cop_kg: float = 400.0
    elec_price_cop_kwh: float = 1400.0
    lpg_price_cop_mj: float = 159.0
    ptar_cost_cop_m3: float = 2500.0
    compost_cost_cop_kg: float = 30.0
    enzyme_price_cop_kg: float = 120000.0
    dap_price_cop_kg: float = 5500.0
    bottle_pack_cop: float = 2400.0
    wine_pvp_bottle_cop: float = 16000.0
    wine_bulk_price_cop_l: float = 3000.0
    vinegar_price_cop_l: float = 2200.0
    flour_price_cop_kg: float = 12000.0
    bromelain_active_price_cop_kg: float = 300000.0
    bromelain_3a_yield_kg_tcc: float = 0.7500          # 0.75 legacy (0.65 Nor & Vasiljevic TN pure protein)

    # Option B (Campos 2019/2020): Carrageenan polyelectrolyte precipitation (replaces ceramic UF!)
    allow_i3c_carr: bool = False                       # True enables y_3c_carr_sd & y_3c_carr_lyo in Stage 3
    carr_bromelain_yield_kg_tcc: float = 3.00          # Campos (2019) active bromelain (1.32 Kjeldahl pure; 6.50 Campos 2020)
    carr_bromelain_price_cop_kg: float = 300000.0      # USD 75/kg food-grade active bromelain
    carr_sd_activity_retention: float = 0.85           # 85% activity retention in spray drying
    carr_dose_kg_m3_juice: float = 2.50                # 0.25% w/v carrageenan on S-304 juice
    carr_reagent_price_cop_kg: float = 60000.0         # Food-grade carrageenan [COP/kg]
    carr_sd_carrier_frac: float = 0.15                 # 15% maltodextrin/gum arabic carrier for spray drying
    carr_vin_recovery_frac: float = 0.96               # 96% de-enzymed S-304 supernatant recovered to S4 vinegar
    carr_ppt_pec_ref_mm: float = 320.0                 # Cold ppt tank (4 C) + centrifuge (0% ceramic membranes!)
    carr_sd_pec_ref_mm: float = 520.0                  # Spray dryer module PEC_ref
    carr_lyo_pec_ref_mm: float = 1050.0                # Compact freeze dryer PEC_ref (~200 L/batch)
    numbering_up_cap_tph: Optional[float] = None       # Optional single-train cap [t/h] (e.g., 20.0 t/h)

    # Legacy alert [⚠] route toggles
    allow_i2c_juice: bool = False
    juice_clarified_price_cop_l: float = 3800.0
    juice_pack_cold_opex_cop_l: float = 1100.0
    juice_fill_pec_ref_mm: float = 450.0

    allow_i3b_liquid_bromelain: bool = False
    bromelain_liquid_price_frac: float = 0.50
    bromelain_liquid_cold_opex_mm_ref: float = 45.0

    allow_i4c_silage: bool = False
    silage_price_cop_kg: float = 250.0
    silage_opex_cop_kg: float = 60.0
    silage_pec_ref_mm: float = 95.0

    allow_i5b_pinch: bool = True
    pinch_hen_pec_ref_mm: float = 220.0

    # --- v6.4 REVIEWER-2 RIGOROUSLY CLOSED SPECIALTY PORTFOLIO PARAMETERS ---
    variable_payroll: bool = True                      # True: +2 ops per active specialty line, -2 ops if no bottling
    outbound_logistics_cop_l: float = 450.0            # Outbound fluvial freight & commercial logistics Chocó -> markets [COP/L]

    # W1 (I2e): Dealcoholized Wine (<0.5% v/v, excise-exempt, vacuum + tunnel pasteurizer/aseptic upgrade)
    allow_i2e_dealc: bool = False
    dealc_explant_price_cop_l: float = 12500.0         # [⚠] Conservative: 9,375 COP/750mL ex-plant
    dealc_opex_cop_l: float = 320.0                    # CO2 + mannoproteins + N2 + aseptic QC/pasteurization (was 180)
    dealc_pec_ref_mm: float = 1050.0                   # 750 MM vacuum/osmotic + 300 MM tunnel pasteurizer/aseptic (was 750)
    dealc_etoh_credit_cop_l_wine: float = 0.0          # Conservative 0 credit for 41.9 kg/t_pulp recovered EtOH
    market_cap_2e: float = 0.30

    # W4 (I2f): L. thermotolerans + GSH-DYP (8.00% v/v stoichiometric closure, 17 C Moresi fermenter expansion!)
    allow_i2f_lthermo: bool = False
    lthermo_abv_deg: float = 8.00                      # Closed stoichiometry: 4 g/L lactic + 2.2 g/L glycerol -> -0.33% v/v (was 7.50)
    lthermo_pvp_bottle_cop: float = 16000.0            # PVP parity with classic I2a (zero premium)
    lthermo_opex_cop_l: float = 120.0                  # L. thermotolerans + GSH-DYP (0.3 g/L)
    lthermo_pec_ref_mm: float = 280.0                  # Extra jacketed fermenters + chiller at 17 C (Moresi 48 h cycle; was 0!)
    market_cap_2f: float = 1.00

    # V1 (I3f): Pineapple Balsamic Glaze/Cream (250 mL PET squeeze, closed AcOH=4.00% w/v -> 1.25x vol, external sugar)
    allow_i3f_glaze: bool = False
    glaze_vol_yield: float = 1.25                      # Max feasible expansion for 5.0% -> 4.00% w/v AcOH (was 1.35!)
    glaze_explant_price_cop_l: float = 16000.0         # [⚠] Conservative: 4,000 COP/250mL ex-plant
    glaze_ingr_opex_cop_l: float = 2400.0              # Closed 436 g/L sugar (1,831) + xanthan/pectin/aromatics (569) (was 1,800!)
    glaze_pack_cop_l: float = 5200.0                   # 250 mL squeeze PET bottle (1,300 COP/unit)
    glaze_pec_ref_mm: float = 420.0                    # Vacuum kettle + high-shear mixer + viscous filler
    market_cap_3f: float = 0.30

    # V2/V3 (I3g): Aged Vinegar Q. humboldtii + Botanicals + Own I4a Fiber (500 mL, SS316L 30d battery + 1mo WC!)
    allow_i3g_gourmet_vin: bool = False
    gourmet_vin_explant_price_cop_l: float = 13000.0   # [⚠] Conservative: 6,500 COP/500mL ex-plant
    gourmet_vin_ingr_opex_cop_l: float = 450.0         # Q. humboldtii chips (5 g/L) + Pacific botanicals (fiber I4a deducted from flour!)
    gourmet_vin_pack_cop_l: float = 4200.0             # 500 mL glass bottle (2,100 COP/unit)
    gourmet_vin_pec_ref_mm: float = 580.0              # SS316L 38 m3 aging battery (30d) + micro-O2 + 500 mL filler (was 350!)
    gourmet_vin_fiber_kg_m3: float = 5.0               # Own I4a dietary fiber fortification [kg/m3_base]
    gourmet_vin_aging_months_wc: float = 1.0           # Extra 1.0 month inventory working capital for oak maturation
    market_cap_3g: float = 0.30

    # Optional epsilon-constraint ceilings
    gwp_max_t_yr: Optional[float] = None
    pm25_max_kg_yr: Optional[float] = None
    fixed_binaries: Dict[str, int] = field(default_factory=dict)


@dataclass
class SynthesisSolution:
    status: str
    scenario_label: str
    stage2_calibrated: bool
    fruit_t_yr: float
    fiscal_regime: str
    selected_binaries: Dict[str, int]
    topology_code: str
    flows_t_yr: Dict[str, float]
    product_volumes_m3: Dict[str, float]
    reagents_qty: Dict[str, float]
    reagents_cost_mm: Dict[str, float]
    pec_pwl_mm: float
    pec_exact_nl_mm: float
    pwl_capex_error_pct: float
    fci_exact_mm: float
    working_capital_mm: float
    net_revenue_mm_yr: float
    revenues_by_sku_mm: Dict[str, float]
    total_opex_mm_yr: float
    payroll_mm_yr: float
    ebitda_mm_yr: float
    z_milp_mm_yr: float
    z_exact_nl_mm_yr: float
    npv_10yr_exact_mm: float
    mirr_pct_exact: float
    vinegar_m3_yr: float
    elec_mwh_yr: float
    heat_demand_gj_yr: float
    biomass_heat_gj_yr: float
    pinch_rec_gj_yr: float
    lpg_backup_gj_yr: float
    ptar_m3_yr: float
    gwp_t_co2e_yr: float
    pm25_kg_yr: float
    direct_jobs: int


def _crf(r: float, n: int) -> float:
    return (r * (1.0 + r) ** n) / ((1.0 + r) ** n - 1.0)


def _compute_mirr(cfs: List[float], r: float = 0.10) -> float:
    n = len(cfs) - 1
    pv_neg = sum(-cf / ((1.0 + r) ** t) for t, cf in enumerate(cfs) if cf < 0)
    fv_pos = sum(cf * ((1.0 + r) ** (n - t)) for t, cf in enumerate(cfs) if cf > 0)
    if pv_neg <= 0 or fv_pos <= 0:
        return float("nan")
    return ((fv_pos / pv_neg) ** (1.0 / n) - 1.0) * 100.0


def _exact_10yr_dcf(
    net_rev_mm: float,
    var_opex_mm: float,
    fix_opex_mm: float,
    fci_mm: float,
    p: SynthesisParams,
    extra_wc_mm: float = 0.0,
) -> Tuple[float, float, float]:
    tot_opex = var_opex_mm + fix_opex_mm
    wc_mm = (tot_opex / 12.0) + extra_wc_mm
    tot_capex = fci_mm + wc_mm
    r = p.discount_rate
    n = p.horizon_years
    depr = fci_mm / n
    eff_tax = p.income_tax_rate * p.zomac_discount_factor
    cfs = [-tot_capex]
    loss_carry = 0.0
    for yr in range(1, n + 1):
        load = p.year1_ramp_up if yr == 1 else 1.0
        eb = net_rev_mm * load - (var_opex_mm * load + fix_opex_mm)
        ebt = eb - depr
        if ebt < 0:
            loss_carry += -ebt
            tax = 0.0
        else:
            used = min(loss_carry, ebt)
            loss_carry -= used
            tax = (ebt - used) * eff_tax
        cfs.append(eb - tax + (wc_mm if yr == n else 0.0))
    npv = float(sum(cf / ((1.0 + r) ** t) for t, cf in enumerate(cfs)))
    return npv, _compute_mirr(cfs, r), wc_mm


def _wine_unit_economics(p: SynthesisParams, abv: float = 8.33, pvp_bot: Optional[float] = None) -> Tuple[float, float]:
    pvp = p.wine_pvp_bottle_cop if pvp_bot is None else pvp_bot
    fac_bot = pvp / (1.35 * 1.05)
    if p.fiscal_regime == "ley_1816":
        exc_bot = 243.0 * abv + 0.20 * fac_bot
    elif p.fiscal_regime == "decreto_1474":
        exc_bot = 750.0 * abv + 0.35 * fac_bot
    else:
        raise ValueError(f"Unknown fiscal_regime: {p.fiscal_regime}")
    net_bot = fac_bot - exc_bot
    return net_bot / 0.75, exc_bot / 0.75


REF_FRUIT = 6146.0
REF_PULP = 2765.7
REF_CC = 2458.4
REF_CROWN = 921.9
REF_CAKE = 1465.6
REF_VIN_M3 = 1243.67

# 19 Modular PEC blocks at Reference Escala B (including u_lthermo Moresi 17 C expansion!)
UNIT_BLOCKS = [
    ("u_front",    REF_FRUIT,   350.0, False, "F_fruit"),     # P-101
    ("u_pulp_mf",  REF_PULP,   1170.0, True,  "F_pulp_in"),   # P-201..204 (mem=520)
    ("u_wine_f",   REF_PULP,    589.0, False, "F_wine_tot"),  # P-205..208
    ("u_wine_b",   REF_PULP,    620.0, False, "F_bot_tot"),   # P-209 Bottling (shared by I2a, I2e, I2f)
    ("u_dealc",    REF_PULP,   1050.0, False, "F_2e"),        # I2e Dealc skid (750) + tunnel pasteurizer/aseptic (300) [⚠]
    ("u_lthermo",  REF_PULP,    280.0, False, "F_2f"),        # I2f Moresi extra 17 C fermenters + chiller [⚠]
    ("u_juice_f",  REF_PULP,    450.0, False, "F_2c"),        # I2c Cold aseptic filling [⚠]
    ("u_cc_pre",   REF_CC,      500.0, False, "F_cc_in"),     # P-301..303
    ("u_uf",       REF_CC,     1150.0, True,  "F_uf_tot"),    # P-304+P-305 (100% membrane)
    ("u_lyo",      REF_CC,     1490.0, False, "F_3a"),        # P-306 Freeze Dryer
    ("u_carr_ppt", REF_CC,      320.0, False, "F_3c_tot"),    # I3c Carrageenan ppt (4 C) + centrifuge (0% mem) [⚠]
    ("u_carr_sd",  REF_CC,      520.0, False, "F_3c_sd"),     # I3c Spray Dryer module (85% ret.) [⚠]
    ("u_carr_lyo", REF_CC,     1050.0, False, "F_3c_lyo"),    # I3c Compact Freeze Dryer (100% ret.) [⚠]
    ("u_vin",      REF_CC,     1710.0, False, "F_3e"),        # P-401..406 Base Vinegar train
    ("u_vin_upg",  REF_CC,      303.3, False, "F_s4_upg"),    # Stage-2 S4 Debottlenecking (shared by I3_der & I3c_carr)
    ("u_glaze",    REF_VIN_M3,  420.0, False, "V_3f_base"),   # I3f Balsamic Glaze kettle+mixer+filler (V1) [⚠]
    ("u_vingourm", REF_VIN_M3,  580.0, False, "V_3g_base"),   # I3g SS316L 38 m3 aging battery + micro-O2 + 500 mL filler [⚠]
    ("u_flour",    REF_CAKE,    820.0, False, "F_4a"),        # P-501+P-502 Flour dryer+mill
    ("u_silage",   REF_CAKE,     95.0, False, "F_4c"),        # I4c Ensilaje [⚠]
    ("u_boiler",   REF_CROWN,   485.0, False, "F_5_bio"),     # P-503P (145) + P-503 (340)
    ("u_pinch",    REF_CAKE,    220.0, False, "F_5b_pinch"),  # I5b Pinch HEN/Economizer [⚠]
    ("u_ptar",     REF_FRUIT,   240.0, False, "F_fruit"),     # P-504+P-505 PTAR
]
MEM_PEC_FRAC = {"u_pulp_mf": 520.0 / 1170.0, "u_uf": 1.0}


def solve_superstructure_milp(
    params: Optional[SynthesisParams] = None,
    objective: str = "max_z",
    integer_cuts: Optional[List[Dict[str, int]]] = None,
    scenario_label: str = "MILP v6.4",
) -> Optional[SynthesisSolution]:
    """
    Solves Stage-1 Pineapple Biorefinery Superstructure (v6.4) as an exact MILP (HiGHS)
    with 5-segment PWL CAPEX (Q^0.6), Stage-2 closed-loop calibration, disaggregated reagents,
    and Reviewer-2 rigorously closed specialty portfolio (I2e, I2f, I3f, I3g) + variable payroll.
    """
    p = params or SynthesisParams()
    F_tot = p.fruit_t_yr
    F_pulp = 0.45 * F_tot
    F_cc = 0.40 * F_tot
    F_crown = 0.15 * F_tot
    F_cake = 0.131685 * F_pulp + 0.448015 * F_cc

    vin_der_bonus_frac = 0.23417 if p.stage2_calibrated else 0.08000
    s4_upg_pec_ref = 303.3 if p.stage2_calibrated else 0.0
    s4_upg_elec_per_t_cc = (21.3 / REF_CC) if p.stage2_calibrated else 0.0
    M_vin_m3 = (F_cc * 409.90 * (1.0 + vin_der_bonus_frac)) / 1000.0

    # ---- 1. INDEX DECISION VARIABLES ----
    var_idx: Dict[str, int] = {}
    lb: List[float] = []
    ub: List[float] = []
    integrality: List[int] = []

    def add_var(name: str, lo: float, hi: float, is_int: int = 0) -> int:
        idx = len(var_idx)
        var_idx[name] = idx
        lb.append(lo)
        ub.append(hi)
        integrality.append(is_int)
        return idx

    bin_names = [
        "y_1a",
        "y_2w", "y_2a", "y_2b", "y_2c", "y_2e", "y_2f", "y_bot",
        "y_3a", "y_3b", "y_3c_carr_sd", "y_3c_carr_lyo", "y_3_der", "y_3e", "y_3f", "y_3g",
        "y_4a", "y_4c",
        "y_5a", "y_5b", "y_5d",
        "y_5e1",
    ]
    fixed_norm = dict(p.fixed_binaries)
    if "y_5lpg" in fixed_norm and "y_5d" not in fixed_norm:
        fixed_norm["y_5d"] = fixed_norm.pop("y_5lpg")

    for bn in bin_names:
        lo_b, hi_b = 0.0, 1.0
        if bn in ("y_1a", "y_3e", "y_5e1"):
            lo_b, hi_b = 1.0, 1.0
        if bn == "y_2c" and not p.allow_i2c_juice: hi_b = 0.0
        if bn == "y_2e" and not p.allow_i2e_dealc: hi_b = 0.0
        if bn == "y_2f" and not p.allow_i2f_lthermo: hi_b = 0.0
        if bn == "y_3b" and not p.allow_i3b_liquid_bromelain: hi_b = 0.0
        if bn in ("y_3c_carr_sd", "y_3c_carr_lyo") and not p.allow_i3c_carr: hi_b = 0.0
        if bn == "y_3f" and not p.allow_i3f_glaze: hi_b = 0.0
        if bn == "y_3g" and not p.allow_i3g_gourmet_vin: hi_b = 0.0
        if bn == "y_4c" and not p.allow_i4c_silage: hi_b = 0.0
        if bn == "y_5b" and not p.allow_i5b_pinch: hi_b = 0.0
        if bn in fixed_norm:
            val = float(fixed_norm[bn])
            lo_b, hi_b = val, val
        add_var(bn, lo_b, hi_b, 1)

    M_pulp, M_cc, M_cake, M_crown = F_pulp, F_cc, F_cake, F_crown
    add_var("F_fruit", F_tot, F_tot, 0)
    add_var("F_pulp_in", 0.0, M_pulp, 0)
    add_var("F_wine_tot", 0.0, M_pulp, 0)
    add_var("F_bot_tot", 0.0, M_pulp, 0)
    add_var("F_2a", 0.0, M_pulp, 0)
    add_var("F_2b", 0.0, M_pulp, 0)
    add_var("F_2c", 0.0, M_pulp, 0)
    add_var("F_2e", 0.0, M_pulp, 0)
    add_var("F_2f", 0.0, M_pulp, 0)
    add_var("F_cc_in", 0.0, M_cc, 0)
    add_var("F_uf_tot", 0.0, M_cc, 0)
    add_var("F_3a", 0.0, M_cc, 0)
    add_var("F_3b", 0.0, M_cc, 0)
    add_var("F_3c_sd", 0.0, M_cc, 0)
    add_var("F_3c_lyo", 0.0, M_cc, 0)
    add_var("F_3c_tot", 0.0, M_cc, 0)
    add_var("F_3_der", 0.0, M_cc, 0)
    add_var("F_s4_upg", 0.0, M_cc, 0)
    add_var("F_3e", 0.0, M_cc, 0)
    add_var("V_vin_tot", 0.0, M_vin_m3 * 1.05, 0)
    add_var("V_3e_bulk", 0.0, M_vin_m3 * 1.05, 0)
    add_var("V_3f_base", 0.0, M_vin_m3 * 1.05, 0)
    add_var("V_3g_base", 0.0, M_vin_m3 * 1.05, 0)
    add_var("F_4a", 0.0, M_cake, 0)
    add_var("F_4c", 0.0, M_cake, 0)
    add_var("F_5_bio", 0.0, M_crown, 0)
    add_var("F_5b_pinch", 0.0, M_cake, 0)
    _sf = max(1.0, F_tot / REF_FRUIT)
    add_var("Q_heat_dem", 0.0, 25000.0 * _sf, 0)
    add_var("Q_bio_sup", 0.0, 10000.0 * _sf, 0)
    add_var("Q_pinch_rec", 0.0, 5000.0 * _sf, 0)
    add_var("Q_lpg", 0.0, 25000.0 * _sf, 0)
    add_var("E_elec", 0.0, 5000.0 * _sf, 0)
    add_var("W_ptar", 0.0, 25000.0 * _sf, 0)
    add_var("GWP_tot", 0.0, 25000.0 * _sf, 0)
    add_var("PM25_tot", 0.0, 25000.0 * _sf, 0)

    local_breaks, local_powers = get_pwl_breaks_and_powers(F_tot, p.numbering_up_cap_tph)
    n_seg = len(local_breaks) - 1
    unit_y_map = {
        "u_front": "y_1a", "u_pulp_mf": "y_1a", "u_wine_f": "y_2w",
        "u_wine_b": "y_bot", "u_dealc": "y_2e", "u_lthermo": "y_2f", "u_juice_f": "y_2c",
        "u_cc_pre": "y_1a", "u_uf": None, "u_lyo": "y_3a",
        "u_carr_ppt": None, "u_carr_sd": "y_3c_carr_sd", "u_carr_lyo": "y_3c_carr_lyo",
        "u_vin": "y_3e", "u_vin_upg": None,
        "u_glaze": "y_3f", "u_vingourm": "y_3g",
        "u_flour": "y_4a", "u_silage": "y_4c",
        "u_boiler": None, "u_pinch": "y_5b", "u_ptar": "y_1a",
    }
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
    for u_key, _, _, _, _ in UNIT_BLOCKS:
        add_var(f"PEC_{u_key}", 0.0, max(15000.0, 5000.0 * float(local_powers[-1]) * p.capex_multiplier), 0)
        for s in range(n_seg):
            add_var(f"z_{u_key}_{s}", 0.0, 1.0, 1)
            add_var(f"lL_{u_key}_{s}", 0.0, 1.0, 0)
            add_var(f"lR_{u_key}_{s}", 0.0, 1.0, 0)

    n_vars = len(var_idx)

    # ---- 2. LINEAR CONSTRAINTS ----
    rows: List[np.ndarray] = []
    clb: List[float] = []
    cub: List[float] = []

    def add_con(coeffs: Dict[str, float], lo: float, hi: float):
        row = np.zeros(n_vars, dtype=float)
        for k, v in coeffs.items():
            row[var_idx[k]] += v
        rows.append(row)
        clb.append(lo)
        cub.append(hi)

    # A. Logical Constraints (incl. Reviewer 2 fix: y_3g <= y_4a!)
    add_con({"y_2w": 1.0, "y_2c": 1.0}, 1.0, 1.0)
    for b_sub in ("y_2a", "y_2b", "y_2e", "y_2f"):
        add_con({b_sub: 1.0, "y_2w": -1.0}, -1.0, 0.0)
    add_con({"y_2w": 1.0, "y_2a": -1.0, "y_2b": -1.0, "y_2e": -1.0, "y_2f": -1.0}, -4.0, 0.0)

    for b_bot in ("y_2a", "y_2e", "y_2f"):
        add_con({b_bot: 1.0, "y_bot": -1.0}, -1.0, 0.0)
    add_con({"y_bot": 1.0, "y_2a": -1.0, "y_2e": -1.0, "y_2f": -1.0}, -3.0, 0.0)

    add_con({"y_3a": 1.0, "y_3b": 1.0, "y_3c_carr_sd": 1.0, "y_3c_carr_lyo": 1.0, "y_3_der": 1.0}, 1.0, 1.0)
    add_con({"y_3f": 1.0, "y_3e": -1.0}, -1.0, 0.0)
    add_con({"y_3g": 1.0, "y_3e": -1.0}, -1.0, 0.0)
    add_con({"y_3g": 1.0, "y_4a": -1.0}, -1.0, 0.0)  # Reviewer 2 Fix: I3g requires own I4a fiber!

    add_con({"y_4a": 1.0, "y_4c": 1.0}, 1.0, 1.0)
    add_con({"y_5a": 1.0, "y_5b": 1.0, "y_5d": 1.0}, 1.0, 1.0)
    add_con({"y_5b": 1.0, "y_4a": -1.0}, -1.0, 0.0)

    # B. Mass & Volume Balances + Exact Proportional Market Absorption Caps
    add_con({"F_pulp_in": 1.0}, F_pulp, F_pulp)
    add_con({"F_wine_tot": 1.0, "F_2a": -1.0, "F_2b": -1.0, "F_2e": -1.0, "F_2f": -1.0}, 0.0, 0.0)
    add_con({"F_bot_tot": 1.0, "F_2a": -1.0, "F_2e": -1.0, "F_2f": -1.0}, 0.0, 0.0)
    add_con({"F_wine_tot": 1.0, "F_2c": 1.0, "F_pulp_in": -1.0}, 0.0, 0.0)

    for fv, bv, cap_f in [
        ("F_2a", "y_2a", 1.0),
        ("F_2b", "y_2b", 1.0),
        ("F_2e", "y_2e", p.market_cap_2e),
        ("F_2f", "y_2f", p.market_cap_2f),
    ]:
        hi_cap = max(0.05, cap_f) * M_pulp
        add_con({fv: 1.0, bv: -hi_cap}, -hi_cap, 0.0)
        add_con({fv: 1.0, bv: -0.05 * M_pulp}, 0.0, M_pulp)
    add_con({"F_2c": 1.0, "y_2c": -M_pulp}, 0.0, 0.0)

    add_con({"F_cc_in": 1.0}, F_cc, F_cc)
    add_con({"F_uf_tot": 1.0, "F_3a": -1.0, "F_3b": -1.0}, 0.0, 0.0)
    add_con({"F_3c_tot": 1.0, "F_3c_sd": -1.0, "F_3c_lyo": -1.0}, 0.0, 0.0)
    add_con({"F_s4_upg": 1.0, "F_3_der": -1.0, "F_3c_tot": -1.0}, 0.0, 0.0)
    add_con({"F_uf_tot": 1.0, "F_3c_tot": 1.0, "F_3_der": 1.0, "F_cc_in": -1.0}, 0.0, 0.0)
    add_con({"F_3a": 1.0, "y_3a": -M_cc}, 0.0, 0.0)
    add_con({"F_3b": 1.0, "y_3b": -M_cc}, 0.0, 0.0)
    add_con({"F_3c_sd": 1.0, "y_3c_carr_sd": -M_cc}, 0.0, 0.0)
    add_con({"F_3c_lyo": 1.0, "y_3c_carr_lyo": -M_cc}, 0.0, 0.0)
    add_con({"F_3_der": 1.0, "y_3_der": -M_cc}, 0.0, 0.0)
    add_con({"F_3e": 1.0, "F_cc_in": -1.0}, 0.0, 0.0)

    # Vinegar volume split [m3/yr]: I3_der recovers 100% S-304 (+23.42%); I3c_carr recovers 96% S-304 (+18.48% vs UF)!
    carr_vin_bonus_frac = p.carr_vin_recovery_frac * (1.0 + vin_der_bonus_frac) - 1.0
    add_con({
        "V_vin_tot": 1.0, "F_3e": -0.40990,
        "F_3_der": -(0.40990 * vin_der_bonus_frac),
        "F_3c_tot": -(0.40990 * carr_vin_bonus_frac),
    }, 0.0, 0.0)
    add_con({"V_vin_tot": 1.0, "V_3e_bulk": -1.0, "V_3f_base": -1.0, "V_3g_base": -1.0}, 0.0, 0.0)
    for vj, yj, cap_j in [("V_3f_base", "y_3f", p.market_cap_3f), ("V_3g_base", "y_3g", p.market_cap_3g)]:
        add_con({vj: 1.0, "V_vin_tot": -cap_j}, -M_vin_m3 * 1.1, 0.0)
        add_con({vj: 1.0, yj: -(cap_j * M_vin_m3)}, -M_vin_m3, 0.0)
        add_con({vj: 1.0, yj: -(0.05 * M_vin_m3)}, 0.0, M_vin_m3)

    add_con({"F_4a": 1.0, "F_4c": 1.0}, F_cake, F_cake)
    add_con({"F_4a": 1.0, "y_4a": -M_cake}, 0.0, 0.0)
    add_con({"F_4c": 1.0, "y_4c": -M_cake}, 0.0, 0.0)

    add_con({"F_5_bio": 1.0, "y_5a": -F_crown, "y_5b": -F_crown}, 0.0, 0.0)
    add_con({"F_5b_pinch": 1.0, "y_5b": -F_cake}, 0.0, 0.0)

    # C. Energy, Water, GWP100, and PM2.5 Balances (v6.4 Reviewer 2 corrected coefficients!)
    # Heating [GJ/yr]: I3f syrup dissolving/pasteurization/mild vac = 0.950 GJ/m3_base (was 0.4725)
    add_con({
        "Q_heat_dem": 1.0,
        "F_pulp_in": -0.042015,
        "F_2e": -0.2400,
        "V_3f_base": -0.9500,
        "V_3g_base": -0.0500,
        "F_3c_sd": -0.1200,
        "F_4a": -2.191730,
    }, 0.0, 0.0)
    add_con({"Q_bio_sup": 1.0, "F_5_bio": -2.033518}, 0.0, 0.0)
    add_con({"Q_pinch_rec": 1.0, "F_5b_pinch": -0.518218}, 0.0, 0.0)
    add_con({"Q_lpg": 1.0, "Q_heat_dem": -1.0, "Q_bio_sup": 1.0, "Q_pinch_rec": 1.0}, 0.0, 1e9 * _sf)

    # Electricity [MWh/yr]: I2e = 0.0320 MWh/t_pulp (vac condenser 5-10C + pump), I2f = 0.0031 MWh/t_pulp (17C chiller Chocó)
    add_con({
        "E_elec": 1.0,
        "F_fruit": -(24.6 + 20.34) / REF_FRUIT,
        "F_pulp_in": -(37.98 / REF_PULP),
        "F_wine_tot": -(31.65 / REF_PULP),
        "F_bot_tot": -(9.87 / REF_PULP),
        "F_2e": -0.0320,
        "F_2f": -0.0031,
        "F_2c": -0.0140,
        "F_cc_in": -(18.90 / REF_CC),
        "F_uf_tot": -(21.90 / REF_CC),
        "F_3a": -(158.20 / REF_CC),
        "F_3e": -(113.60 / REF_CC),
        "F_3_der": -s4_upg_elec_per_t_cc,
        "F_3c_sd": -((25.0 + 28.0) / REF_CC + s4_upg_elec_per_t_cc * p.carr_vin_recovery_frac),
        "F_3c_lyo": -((25.0 + 95.0) / REF_CC + s4_upg_elec_per_t_cc * p.carr_vin_recovery_frac),
        "V_3f_base": -0.0243,
        "V_3g_base": -0.0150,
        "F_4a": -(51.0 / REF_CAKE),
        "F_5_bio": -(33.3 / REF_CROWN),
    }, 0.0, 0.0)

    add_con({
        "W_ptar": 1.0,
        "F_fruit": -0.5000,
        "F_pulp_in": -0.1450,
        "F_wine_tot": -0.1400,
        "F_cc_in": -0.0592,
        "F_uf_tot": -0.0970,
        "F_3c_tot": -0.0300,
        "F_3e": -0.1013,
        "V_3f_base": -0.1500,
        "V_3g_base": -0.1000,
        "F_5_bio": -0.6160,
    }, 0.0, 0.0)

    # GWP100 [t CO2e/yr]: V1 updated to 0.900 t CO2e/m3_base (5,000 PET squeeze + 545 kg external sugar + stabilizers!)
    gwp_bot_t_pulp = 669.04 / 0.75 * 0.50 / 1000.0
    add_con({
        "GWP_tot": 1.0,
        "E_elec": -0.970,
        "Q_lpg": -0.071,
        "Q_bio_sup": -0.011488,
        "F_2a": -gwp_bot_t_pulp,
        "F_2f": -gwp_bot_t_pulp,
        "F_2e": -(gwp_bot_t_pulp * 0.92),
        "F_2b": -0.045,
        "F_2c": -0.140,
        "V_3f_base": -0.900,
        "V_3g_base": -0.745,
        "F_fruit": -(46.1 / REF_FRUIT),
    }, 0.0, 0.0)

    # PM2.5 [kg/yr]
    pm_bot_t_pulp = 669.04 / 0.75 * 0.00045
    add_con({
        "PM25_tot": 1.0,
        "E_elec": -0.420,
        "Q_bio_sup": -0.10625,
        "Q_lpg": -0.002,
        "F_2a": -pm_bot_t_pulp,
        "F_2f": -pm_bot_t_pulp,
        "F_2e": -(pm_bot_t_pulp * 0.92),
        "F_2b": -0.030,
        "F_2c": -0.080,
        "V_3f_base": -0.220,
        "V_3g_base": -0.650,
    }, 0.0, 0.0)

    if p.gwp_max_t_yr is not None:
        add_con({"GWP_tot": 1.0}, 0.0, p.gwp_max_t_yr)
    if p.pm25_max_kg_yr is not None:
        add_con({"PM25_tot": 1.0}, 0.0, p.pm25_max_kg_yr)

    # D. 5-Segment PWL CAPEX Constraints (SOS2) scaled by capex_multiplier
    for u_key, q_ref, pec_ref_def, _, flow_var in UNIT_BLOCKS:
        pec_ref = pec_ref_override.get(u_key, pec_ref_def) * p.capex_multiplier
        y_expr = {}
        if unit_y_map[u_key] is not None:
            y_expr[unit_y_map[u_key]] = -1.0
        elif u_key == "u_uf":
            y_expr["y_3a"] = -1.0; y_expr["y_3b"] = -1.0
        elif u_key == "u_carr_ppt":
            y_expr["y_3c_carr_sd"] = -1.0; y_expr["y_3c_carr_lyo"] = -1.0
        elif u_key == "u_vin_upg":
            y_expr["y_3_der"] = -1.0; y_expr["y_3c_carr_sd"] = -1.0; y_expr["y_3c_carr_lyo"] = -1.0
        elif u_key == "u_boiler":
            y_expr["y_5a"] = -1.0; y_expr["y_5b"] = -1.0

        c_sum_z = dict(y_expr)
        c_flow = {flow_var: -1.0 / q_ref}
        c_pec = {f"PEC_{u_key}": -1.0}
        for s in range(n_seg):
            z_n, lL_n, lR_n = f"z_{u_key}_{s}", f"lL_{u_key}_{s}", f"lR_{u_key}_{s}"
            c_sum_z[z_n] = 1.0
            add_con({lL_n: 1.0, lR_n: 1.0, z_n: -1.0}, 0.0, 0.0)
            c_flow[lL_n] = local_breaks[s]
            c_flow[lR_n] = local_breaks[s + 1]
            c_pec[lL_n] = pec_ref * local_powers[s]
            c_pec[lR_n] = pec_ref * local_powers[s + 1]

        add_con(c_sum_z, 0.0, 0.0)
        add_con(c_flow, 0.0, 0.0)
        add_con(c_pec, 0.0, 0.0)

    # E. No-Good Integer Cuts
    if integer_cuts:
        cut_keys = ["y_2a", "y_2b", "y_2c", "y_2e", "y_2f", "y_3a", "y_3b", "y_3c_carr_sd", "y_3c_carr_lyo", "y_3_der", "y_3f", "y_3g", "y_4a", "y_4c", "y_5a", "y_5b", "y_5d"]
        for cut_dict in integer_cuts:
            c_cut = {}
            ones_count = 0
            for k in cut_keys:
                if cut_dict.get(k, 0) == 1:
                    c_cut[k] = 1.0; ones_count += 1
                else:
                    c_cut[k] = -1.0
            add_con(c_cut, -len(cut_keys), float(ones_count - 1))

    # ---- 3. OBJECTIVE FUNCTION (Maximize Z pre-tax -> Minimize c_z) ----
    crf = _crf(p.discount_rate, p.horizon_years)
    fci_annual_rate = p.lang_factor * (0.05 + 0.03 + crf)

    net_2a_L, _ = _wine_unit_economics(p, abv=8.33, pvp_bot=p.wine_pvp_bottle_cop)
    net_2f_L, _ = _wine_unit_economics(p, abv=p.lthermo_abv_deg, pvp_bot=p.lthermo_pvp_bottle_cop)

    enz_per_t_pulp = (0.250 * p.enzyme_price_cop_kg) / 1e6
    dap_must_per_t_pulp = (0.139461 * p.dap_price_cop_kg) / 1e6
    dap_cc_uf_per_t_cc = (0.078979 * p.dap_price_cop_kg) / 1e6
    dap_cc_der_per_t_cc = (0.099219 * p.dap_price_cop_kg) / 1e6
    compost_base_per_t_fruit = (46.3716 * p.compost_cost_cop_kg) / 1e6
    compost_uf_per_t_cc = (46.7784 * p.compost_cost_cop_kg) / 1e6

    net_2a_per_t = (669.04 * p.fraction_sold * (net_2a_L - p.bottle_pack_cop / 0.75)) / 1e6
    net_2b_per_t = (669.04 * p.fraction_sold * (p.wine_bulk_price_cop_l - 350.0)) / 1e6
    net_2c_per_t = (697.30 * p.fraction_sold * (p.juice_clarified_price_cop_l - p.juice_pack_cold_opex_cop_l)) / 1e6
    # W1 Dealcoholized (0.92 vol yield, 0 excise, includes outbound fluvial logistics!)
    net_2e_per_t = (669.04 * 0.92 * p.fraction_sold * (p.dealc_explant_price_cop_l - p.bottle_pack_cop / 0.75 - p.dealc_opex_cop_l - p.outbound_logistics_cop_l)
                    + 669.04 * p.fraction_sold * p.dealc_etoh_credit_cop_l_wine) / 1e6
    # W4 L. thermotolerans + GSH-DYP (8.00% v/v closed stoichiometry)
    net_2f_per_t = (669.04 * p.fraction_sold * (net_2f_L - p.bottle_pack_cop / 0.75 - p.lthermo_opex_cop_l)) / 1e6

    net_3a_per_t = (p.bromelain_3a_yield_kg_tcc * p.fraction_sold * p.bromelain_active_price_cop_kg) / 1e6
    net_3b_per_t = (p.bromelain_3a_yield_kg_tcc * p.fraction_sold * p.bromelain_active_price_cop_kg * p.bromelain_liquid_price_frac) / 1e6 - (p.bromelain_liquid_cold_opex_mm_ref / REF_CC)
    carr_reag_per_t_cc = (JUICE_S304_M3_PER_T_CC * p.carr_dose_kg_m3_juice * p.carr_reagent_price_cop_kg) / 1e6
    carr_sd_carrier_per_t_cc = (p.carr_bromelain_yield_kg_tcc * p.carr_sd_carrier_frac * 18000.0) / 1e6
    net_3c_sd_per_t = (p.carr_bromelain_yield_kg_tcc * p.carr_sd_activity_retention * p.fraction_sold * p.carr_bromelain_price_cop_kg) / 1e6 - carr_reag_per_t_cc - carr_sd_carrier_per_t_cc
    net_3c_lyo_per_t = (p.carr_bromelain_yield_kg_tcc * p.fraction_sold * p.carr_bromelain_price_cop_kg) / 1e6 - carr_reag_per_t_cc

    # Vinegar portfolio net margins per m3 of BASE vinegar allocated [MM COP / m3_base]:
    net_3e_bulk_m3 = (1000.0 * p.fraction_sold * p.vinegar_price_cop_l) / 1e6
    # V1 Glaze: 1,250 L/m3_base (4.00% w/v AcOH), external sugar/stabilizers (2,400), squeeze pack (5,200), outbound logistics (450)
    net_3f_glaze_m3 = (p.glaze_vol_yield * 1000.0 * p.fraction_sold * (
        p.glaze_explant_price_cop_l - p.glaze_ingr_opex_cop_l - p.glaze_pack_cop_l - p.outbound_logistics_cop_l
    )) / 1e6
    # V2/V3 Gourmet Oak+Fiber: 980 L/m3_base, chips/botanicals (450), glass 500 mL (4,200), outbound logistics (450),
    # PLUS explicit opportunity deduction of 5 kg/m3_base of I4a fiber diverted from flour sales!
    fiber_divert_cost_m3 = (p.gourmet_vin_fiber_kg_m3 * p.fraction_sold * p.flour_price_cop_kg) / 1e6
    net_3g_gourm_m3 = (980.0 * p.fraction_sold * (
        p.gourmet_vin_explant_price_cop_l - p.gourmet_vin_ingr_opex_cop_l - p.gourmet_vin_pack_cop_l - p.outbound_logistics_cop_l
    )) / 1e6 - fiber_divert_cost_m3

    net_4a_per_t = (315.10 * p.fraction_sold * p.flour_price_cop_kg) / 1e6
    net_4c_per_t = (1000.0 * p.fraction_sold * (p.silage_price_cop_kg - p.silage_opex_cop_kg)) / 1e6

    n_ops_base = int(round(10 + 8 * (F_tot / REF_FRUIT)))
    op_cost_mm = 38.0 * 1.60  # 60.8 MM COP/yr per loaded operator incl. supervision
    # Variable payroll: C_nomina(y) = (n_ops_base - 2*(1 - y_bot) + 2*y_2e + 2*y_3f + 2*y_3g) * op_cost_mm
    # Rearranged linearly: (n_ops_base - 2) * op_cost_mm + 2*op_cost_mm*(y_bot + y_2e + y_3f + y_3g)
    if p.variable_payroll:
        payroll_const_mm = (n_ops_base - 2) * op_cost_mm
    else:
        payroll_const_mm = n_ops_base * op_cost_mm

    c_z = np.zeros(n_vars, dtype=float)
    c_z[var_idx["F_2a"]] -= net_2a_per_t
    c_z[var_idx["F_2b"]] -= net_2b_per_t
    c_z[var_idx["F_2c"]] -= net_2c_per_t
    c_z[var_idx["F_2e"]] -= net_2e_per_t
    c_z[var_idx["F_2f"]] -= net_2f_per_t
    c_z[var_idx["F_3a"]] -= net_3a_per_t
    c_z[var_idx["F_3b"]] -= net_3b_per_t
    c_z[var_idx["F_3c_sd"]] -= net_3c_sd_per_t
    c_z[var_idx["F_3c_lyo"]] -= net_3c_lyo_per_t
    c_z[var_idx["V_3e_bulk"]] -= net_3e_bulk_m3
    c_z[var_idx["V_3f_base"]] -= net_3f_glaze_m3
    c_z[var_idx["V_3g_base"]] -= net_3g_gourm_m3
    c_z[var_idx["F_4a"]] -= net_4a_per_t
    c_z[var_idx["F_4c"]] -= net_4c_per_t

    c_z[var_idx["F_fruit"]] += (p.fruit_price_cop_kg * 1000.0 / 1e6) + compost_base_per_t_fruit
    c_z[var_idx["F_pulp_in"]] += enz_per_t_pulp
    c_z[var_idx["F_wine_tot"]] += dap_must_per_t_pulp
    c_z[var_idx["F_uf_tot"]] += dap_cc_uf_per_t_cc + compost_uf_per_t_cc
    c_z[var_idx["F_3_der"]] += dap_cc_der_per_t_cc
    c_z[var_idx["F_3c_tot"]] += dap_cc_der_per_t_cc * p.carr_vin_recovery_frac
    c_z[var_idx["E_elec"]] += (p.elec_price_cop_kwh * 1000.0 / 1e6)
    c_z[var_idx["Q_lpg"]] += (p.lpg_price_cop_mj * 1000.0 / 1e6)
    c_z[var_idx["W_ptar"]] += (p.ptar_cost_cop_m3 / 1e6)

    if p.variable_payroll:
        for b_op in ("y_bot", "y_2e", "y_3c_carr_sd", "y_3c_carr_lyo", "y_3f", "y_3g"):
            c_z[var_idx[b_op]] += 2.0 * op_cost_mm

    for u_key, _, _, is_mem, _ in UNIT_BLOCKS:
        mem_add = 0.15 * MEM_PEC_FRAC.get(u_key, 0.0) if is_mem else 0.0
        c_z[var_idx[f"PEC_{u_key}"]] += (fci_annual_rate + mem_add)

    if objective == "max_z":
        c_obj = c_z
    elif objective == "min_gwp":
        c_obj = np.zeros(n_vars, dtype=float)
        c_obj[var_idx["GWP_tot"]] = 1.0
        c_obj += 1e-6 * c_z
    elif objective == "min_pm25":
        c_obj = np.zeros(n_vars, dtype=float)
        c_obj[var_idx["PM25_tot"]] = 1.0
        c_obj += 1e-6 * c_z
    else:
        raise ValueError(f"Unknown objective: {objective}")

    A = np.vstack(rows)
    res = milp(
        c=c_obj,
        integrality=np.array(integrality, dtype=int),
        bounds=Bounds(np.array(lb), np.array(ub)),
        constraints=LinearConstraint(A, np.array(clb), np.array(cub)),
    )
    if not res.success:
        return None

    x = res.x
    sel_bins = {bn: int(round(x[var_idx[bn]])) for bn in bin_names}
    flows = {
        k: float(x[var_idx[k]])
        for k in ("F_fruit", "F_pulp_in", "F_wine_tot", "F_bot_tot", "F_2a", "F_2b", "F_2c", "F_2e", "F_2f",
                  "F_cc_in", "F_uf_tot", "F_3a", "F_3b", "F_3c_sd", "F_3c_lyo", "F_3c_tot", "F_3_der", "F_s4_upg", "F_3e", "V_vin_tot", "V_3e_bulk", "V_3f_base", "V_3g_base",
                  "F_4a", "F_4c", "F_5_bio", "F_5b_pinch")
    }

    # ---- 4. EXACT NONLINEAR (Q^0.6) CAPEX & 10-YEAR DCF CERTIFICATION ----
    pec_pwl = sum(float(x[var_idx[f"PEC_{u[0]}"]]) for u in UNIT_BLOCKS)
    pec_exact = 0.0
    mem_pec_exact = 0.0
    for u_key, q_ref, pec_ref_def, is_mem, flow_var in UNIT_BLOCKS:
        pec_ref = pec_ref_override.get(u_key, pec_ref_def) * p.capex_multiplier
        q_val = float(x[var_idx[flow_var]])
        if q_val > 1e-3 and pec_ref > 0.0:
            q_r = q_val / q_ref
            if p.numbering_up_cap_tph is not None:
                s_cap_nl = (p.numbering_up_cap_tph * (REF_FRUIT / 3.0)) / REF_FRUIT
                c_nl = pec_ref * (q_r ** 0.60 if q_r <= s_cap_nl else (q_r / s_cap_nl) * (s_cap_nl ** 0.60))
            else:
                c_nl = pec_ref * (q_r ** 0.60)
            pec_exact += c_nl
            if is_mem:
                mem_pec_exact += c_nl * MEM_PEC_FRAC.get(u_key, 0.0)

    pwl_err_pct = (pec_pwl - pec_exact) / pec_exact * 100.0 if pec_exact > 0 else 0.0
    fci_exact = pec_exact * p.lang_factor

    # Disaggregated reagents & closed physical streams
    enz_kg = flows["F_pulp_in"] * 0.250
    dap_must_kg = flows["F_wine_tot"] * 0.139461
    dap_cc_kg = flows["F_uf_tot"] * 0.078979 + (flows["F_3_der"] + flows["F_3c_tot"] * p.carr_vin_recovery_frac) * 0.099219
    wash_m3 = flows["F_fruit"] * 0.500
    compost_t = (flows["F_fruit"] * 46.3716 + flows["F_uf_tot"] * 46.7784) / 1000.0
    dil_water_m3 = flows["F_uf_tot"] * 0.0725 + (flows["F_3_der"] + flows["F_3c_tot"] * p.carr_vin_recovery_frac) * 0.0895
    oak_chips_kg = flows["V_3g_base"] * 5.0
    glaze_sugar_t = flows["V_3f_base"] * 0.545          # 545 kg dry sugar/invert syrup per m3_base
    i3g_fiber_divert_t = flows["V_3g_base"] * p.gourmet_vin_fiber_kg_m3 / 1000.0
    w1_etoh_dist_t = flows["F_2e"] * 41.9 / 1000.0      # 41.9 kg pure EtOH/t_pulp recovered

    pack_2a = (flows["F_2a"] * 669.04 * p.fraction_sold * (p.bottle_pack_cop / 0.75)) / 1e6
    pack_2b = (flows["F_2b"] * 669.04 * p.fraction_sold * 350.0) / 1e6
    pack_2c = (flows["F_2c"] * 697.30 * p.fraction_sold * p.juice_pack_cold_opex_cop_l) / 1e6
    pack_2e = (flows["F_2e"] * 669.04 * 0.92 * p.fraction_sold * (p.bottle_pack_cop / 0.75)) / 1e6
    opex_2e = (flows["F_2e"] * 669.04 * 0.92 * p.fraction_sold * p.dealc_opex_cop_l) / 1e6
    log_2e = (flows["F_2e"] * 669.04 * 0.92 * p.fraction_sold * p.outbound_logistics_cop_l) / 1e6
    pack_2f = (flows["F_2f"] * 669.04 * p.fraction_sold * (p.bottle_pack_cop / 0.75)) / 1e6
    opex_2f = (flows["F_2f"] * 669.04 * p.fraction_sold * p.lthermo_opex_cop_l) / 1e6
    opex_3b = flows["F_3b"] * (p.bromelain_liquid_cold_opex_mm_ref / REF_CC)
    carr_kg = flows["F_3c_tot"] * JUICE_S304_M3_PER_T_CC * p.carr_dose_kg_m3_juice
    opex_3c_carr = flows["F_3c_tot"] * carr_reag_per_t_cc + flows["F_3c_sd"] * carr_sd_carrier_per_t_cc
    opex_3f = (flows["V_3f_base"] * p.glaze_vol_yield * 1000.0 * p.fraction_sold * (p.glaze_ingr_opex_cop_l + p.glaze_pack_cop_l)) / 1e6
    log_3f = (flows["V_3f_base"] * p.glaze_vol_yield * 1000.0 * p.fraction_sold * p.outbound_logistics_cop_l) / 1e6
    opex_3g = (flows["V_3g_base"] * 980.0 * p.fraction_sold * (p.gourmet_vin_ingr_opex_cop_l + p.gourmet_vin_pack_cop_l)) / 1e6
    log_3g = (flows["V_3g_base"] * 980.0 * p.fraction_sold * p.outbound_logistics_cop_l) / 1e6
    opex_4c = (flows["F_4c"] * 1000.0 * p.fraction_sold * p.silage_opex_cop_kg) / 1e6

    reagents_qty = {
        "I1a_Agua_Lavado_m3": wash_m3,
        "I2_Enzimas_Maceracion_kg": enz_kg,
        "I2w_Nutriente_DAP_Mosto_kg": dap_must_kg,
        "I3e_Nutriente_DAP_Vinagre_kg": dap_cc_kg,
        "I3e_Agua_Dilucion_5pct_m3": dil_water_m3,
        "I3f_Azucar_Externo_Glaseado_t": glaze_sugar_t,
        "I3g_Virutas_Q_humboldtii_kg": oak_chips_kg,
        "I3g_Fibra_I4a_Fortificacion_t": i3g_fiber_divert_t,
        "I3c_Carragenina_Precip_kg": carr_kg,
        "PTAR_Compostaje_Lodos_t": compost_t,
    }
    reagents_cost_mm = {
        "I2_Enzimas_Maceracion": enz_kg * p.enzyme_price_cop_kg / 1e6,
        "I2w_DAP_Mosto": dap_must_kg * p.dap_price_cop_kg / 1e6,
        "I3e_DAP_Vinagre": dap_cc_kg * p.dap_price_cop_kg / 1e6,
        "I2_Empaque_Vino_y_Especialidades": pack_2a + pack_2b + pack_2c + pack_2e + pack_2f,
        "I2_Insumos_W1_W4": opex_2e + opex_2f,
        "I3_Insumos_Empaque_V1_V2V3": opex_3f + opex_3g,
        "Logistica_Fluvial_Salida_SKUs": log_2e + log_3f + log_3g,
        "I3_I4_Insumos_Alternativos": opex_3b + opex_3c_carr + opex_4c,
        "PTAR_Compostaje_Lodos": compost_t * 1000.0 * p.compost_cost_cop_kg / 1e6,
    }

    # Revenues by SKU (with explicit fiber deduction from I4a!)
    flour_net_t = max(0.0, flows["F_4a"] * 0.31510 - i3g_fiber_divert_t)
    rev_sku = {
        "I2a_Vino_Clasico_750mL": (flows["F_2a"] * 669.04 * p.fraction_sold * net_2a_L) / 1e6,
        "I2b_Vino_Granel_BiB": (flows["F_2b"] * 669.04 * p.fraction_sold * p.wine_bulk_price_cop_l) / 1e6,
        "I2c_Jugo_Clarif_MF": (flows["F_2c"] * 697.30 * p.fraction_sold * p.juice_clarified_price_cop_l) / 1e6,
        "I2e_W1_Desalcoholizado": (flows["F_2e"] * 669.04 * 0.92 * p.fraction_sold * p.dealc_explant_price_cop_l + flows["F_2e"] * 669.04 * p.fraction_sold * p.dealc_etoh_credit_cop_l_wine) / 1e6,
        "I2f_W4_Lthermo_GSH": (flows["F_2f"] * 669.04 * p.fraction_sold * net_2f_L) / 1e6,
        "I3a_I3b_Bromelina": (flows["F_3a"] * p.bromelain_3a_yield_kg_tcc * p.fraction_sold * p.bromelain_active_price_cop_kg + flows["F_3b"] * p.bromelain_3a_yield_kg_tcc * p.fraction_sold * p.bromelain_active_price_cop_kg * p.bromelain_liquid_price_frac) / 1e6,
        "I3c_Bromelina_Carragenina": ((flows["F_3c_sd"] * p.carr_sd_activity_retention + flows["F_3c_lyo"]) * p.carr_bromelain_yield_kg_tcc * p.fraction_sold * p.carr_bromelain_price_cop_kg) / 1e6,
        "I3e_Vinagre_Base_Granel": (flows["V_3e_bulk"] * 1000.0 * p.fraction_sold * p.vinegar_price_cop_l) / 1e6,
        "I3f_V1_Glaseado_Balsamico": (flows["V_3f_base"] * p.glaze_vol_yield * 1000.0 * p.fraction_sold * p.glaze_explant_price_cop_l) / 1e6,
        "I3g_V2V3_Vinagre_Roble_Fibra": (flows["V_3g_base"] * 980.0 * p.fraction_sold * p.gourmet_vin_explant_price_cop_l) / 1e6,
        "I4a_Harina_Fibra": (flour_net_t * 1000.0 * p.fraction_sold * p.flour_price_cop_kg) / 1e6,
        "I4c_Ensilaje": (flows["F_4c"] * 1000.0 * p.fraction_sold * p.silage_price_cop_kg) / 1e6,
    }
    prod_vols = {
        "Vino_Clasico_m3": flows["F_2a"] * 669.04 / 1000.0,
        "Vino_BiB_m3": flows["F_2b"] * 669.04 / 1000.0,
        "W1_Desalcoholizado_m3": flows["F_2e"] * 669.04 * 0.92 / 1000.0,
        "W1_Destilado_EtOH_puro_t": w1_etoh_dist_t,
        "W4_Lthermo_GSH_m3": flows["F_2f"] * 669.04 / 1000.0,
        "Vinagre_Granel_m3": flows["V_3e_bulk"],
        "V1_Glaseado_Balsamico_m3": flows["V_3f_base"] * p.glaze_vol_yield,
        "V2V3_Vinagre_Roble_m3": flows["V_3g_base"] * 0.98,
        "Bromelina_Carragenina_kg_act": (flows["F_3c_sd"] * p.carr_sd_activity_retention + flows["F_3c_lyo"]) * p.carr_bromelain_yield_kg_tcc,
        "Harina_Fibra_Neta_t": flour_net_t,
    }

    net_rev_mm = sum(rev_sku.values())
    elec_mwh = float(x[var_idx["E_elec"]])
    q_heat = float(x[var_idx["Q_heat_dem"]])
    q_bio = float(x[var_idx["Q_bio_sup"]])
    q_pinch = float(x[var_idx["Q_pinch_rec"]])
    q_lpg = float(x[var_idx["Q_lpg"]])
    w_ptar = float(x[var_idx["W_ptar"]])
    gwp_val = float(x[var_idx["GWP_tot"]])
    pm25_val = float(x[var_idx["PM25_tot"]])

    if p.variable_payroll:
        n_ops_eff = n_ops_base - 2 * (1 - sel_bins["y_bot"]) + 2 * (sel_bins["y_2e"] + sel_bins["y_3c_carr_sd"] + sel_bins["y_3c_carr_lyo"] + sel_bins["y_3f"] + sel_bins["y_3g"])
    else:
        n_ops_eff = n_ops_base
    payroll_mm = n_ops_eff * op_cost_mm

    var_opex = (
        F_tot * p.fruit_price_cop_kg * 1000.0 / 1e6
        + sum(reagents_cost_mm.values())
        + elec_mwh * p.elec_price_cop_kwh * 1000.0 / 1e6
        + q_lpg * p.lpg_price_cop_mj * 1000.0 / 1e6
        + w_ptar * p.ptar_cost_cop_m3 / 1e6
    )
    fix_opex_exact = payroll_mm + fci_exact * 0.08 + mem_pec_exact * 0.15
    tot_opex_exact = var_opex + fix_opex_exact
    ebitda_exact = net_rev_mm - tot_opex_exact
    z_exact = ebitda_exact - fci_exact * crf
    z_milp = float(-np.dot(c_z, x) - payroll_const_mm)

    # Extra 1-month maturation inventory working capital for I3g oak aging
    extra_wc_i3g = (p.gourmet_vin_aging_months_wc / 12.0) * (
        flows["V_3g_base"] * 1000.0 * p.vinegar_price_cop_l / 1e6 + opex_3g
    ) if sel_bins["y_3g"] else 0.0
    npv_exact, mirr_exact, wc_mm = _exact_10yr_dcf(net_rev_mm, var_opex, fix_opex_exact, fci_exact, p, extra_wc_mm=extra_wc_i3g)

    # Topology code
    e2_parts = []
    for k_f, lbl_k in [("F_2f", "W4:L.th"), ("F_2e", "W1:Desalc"), ("F_2a", "I2a:Bot"), ("F_2b", "I2b:BiB"), ("F_2c", "I2c:Jugo")]:
        if flows[k_f] > 1.0:
            sh = flows[k_f] / F_pulp * 100.0
            e2_parts.append(f"{lbl_k}({sh:.0f}%)" if sh < 99.5 else lbl_k)
    e2_str = "+".join(e2_parts)

    e3_pre = "I3a:BromPolvo" if sel_bins["y_3a"] else ("I3b:BromLíq" if sel_bins["y_3b"] else ("I3c:Carr+SD→S4" if sel_bins["y_3c_carr_sd"] else ("I3c:Carr+Lyo→S4" if sel_bins["y_3c_carr_lyo"] else "Deriv→S4")))
    v_parts = []
    v_tot = max(flows["V_vin_tot"], 1e-6)
    for k_v, lbl_v in [("V_3f_base", "V1:Glaz"), ("V_3g_base", "V2/3:Roble"), ("V_3e_bulk", "Granel")]:
        if flows[k_v] > 1.0:
            sh = flows[k_v] / v_tot * 100.0
            v_parts.append(f"{lbl_v}({sh:.0f}%)" if sh < 99.5 else lbl_v)
    e3_str = f"{e3_pre}[" + "+".join(v_parts) + "]"

    e4_str = "I4a:Harina" if sel_bins["y_4a"] else "I4c:Ensilaje"
    e5_str = "I5b:Cald+Pinch" if sel_bins["y_5b"] else ("I5a:CaldPCI" if sel_bins["y_5a"] else "I5d:SoloGLP")

    return SynthesisSolution(
        status="OPTIMAL",
        scenario_label=scenario_label,
        stage2_calibrated=p.stage2_calibrated,
        fruit_t_yr=F_tot,
        fiscal_regime=p.fiscal_regime,
        selected_binaries=sel_bins,
        topology_code=f"{e2_str} + {e3_str} + {e4_str} + {e5_str}",
        flows_t_yr=flows,
        product_volumes_m3=prod_vols,
        reagents_qty=reagents_qty,
        reagents_cost_mm=reagents_cost_mm,
        pec_pwl_mm=pec_pwl,
        pec_exact_nl_mm=pec_exact,
        pwl_capex_error_pct=pwl_err_pct,
        fci_exact_mm=fci_exact,
        working_capital_mm=wc_mm,
        net_revenue_mm_yr=net_rev_mm,
        revenues_by_sku_mm=rev_sku,
        total_opex_mm_yr=tot_opex_exact,
        payroll_mm_yr=payroll_mm,
        ebitda_mm_yr=ebitda_exact,
        z_milp_mm_yr=z_milp,
        z_exact_nl_mm_yr=z_exact,
        npv_10yr_exact_mm=npv_exact,
        mirr_pct_exact=mirr_exact,
        vinegar_m3_yr=flows["V_vin_tot"],
        elec_mwh_yr=elec_mwh,
        heat_demand_gj_yr=q_heat,
        biomass_heat_gj_yr=q_bio,
        pinch_rec_gj_yr=q_pinch,
        lpg_backup_gj_yr=q_lpg,
        ptar_m3_yr=w_ptar,
        gwp_t_co2e_yr=gwp_val,
        pm25_kg_yr=pm25_val,
        direct_jobs=n_ops_eff + 4,
    )


def find_top_k_certified_topologies(
    params: SynthesisParams,
    k: int = 5,
    label_prefix: str = "Top",
) -> List[SynthesisSolution]:
    cuts: List[Dict[str, int]] = []
    sols: List[SynthesisSolution] = []
    for idx in range(1, k + 1):
        s = solve_superstructure_milp(params, objective="max_z", integer_cuts=cuts, scenario_label=f"{label_prefix} #{idx}")
        if s is None:
            break
        sols.append(s)
        cuts.append(s.selected_binaries)
    return sols


def compute_pareto_front_gwp(
    params: SynthesisParams,
    n_points: int = 12,
) -> List[SynthesisSolution]:
    s_econ = solve_superstructure_milp(params, objective="max_z", scenario_label="Pareto Econ Max")
    s_env = solve_superstructure_milp(params, objective="min_gwp", scenario_label="Pareto GWP Min")
    if s_econ is None or s_env is None:
        return []
    gwp_hi, gwp_lo = s_econ.gwp_t_co2e_yr, s_env.gwp_t_co2e_yr
    if gwp_hi <= gwp_lo + 1.0:
        return [s_econ]
    eps_grid = np.linspace(gwp_hi, gwp_lo, n_points)
    front: List[SynthesisSolution] = []
    for i, eps in enumerate(eps_grid):
        p_e = replace(params, gwp_max_t_yr=float(eps) + 0.05)
        sol = solve_superstructure_milp(p_e, objective="max_z", scenario_label=f"Pareto {i+1} (GWP≤{eps:.0f})")
        if sol is not None:
            front.append(sol)
    return front


def compute_alert_route_thresholds(
    fiscal_regime: str = "ley_1816",
    fruit_t_yr: float = 6146.0,
    stage2_calibrated: bool = True,
) -> List[Dict]:
    """Computes exact parametric entry thresholds (bisection on MILP) for v6.4 closed specialty routes and legacy alerts."""
    rows = []

    def _bisect_entry(param_name: str, bin_key: str, base_kw: dict, lo: float, hi: float, higher_enters: bool = True):
        kw_common = {"fruit_t_yr": fruit_t_yr, "fiscal_regime": fiscal_regime, "stage2_calibrated": stage2_calibrated, **base_kw}
        s_lo = solve_superstructure_milp(SynthesisParams(**{**kw_common, param_name: lo}))
        s_hi = solve_superstructure_milp(SynthesisParams(**{**kw_common, param_name: hi}))
        in_lo = bool(s_lo and s_lo.selected_binaries.get(bin_key, 0) == 1)
        in_hi = bool(s_hi and s_hi.selected_binaries.get(bin_key, 0) == 1)
        if in_lo == in_hi:
            return None
        a, b = lo, hi
        for _ in range(22):
            mid = 0.5 * (a + b)
            sm = solve_superstructure_milp(SynthesisParams(**{**kw_common, param_name: mid}))
            in_m = bool(sm and sm.selected_binaries.get(bin_key, 0) == 1)
            if higher_enters:
                if in_m: b = mid
                else: a = mid
            else:
                if in_m: a = mid
                else: b = mid
        return 0.5 * (a + b)

    # v6.4 Specialty Routes (tested individually with full Reviewer-2 CAPEX, OPEX, variable payroll & outbound logistics)
    th_2e = _bisect_entry("dealc_explant_price_cop_l", "y_2e", {"allow_i2e_dealc": True, "market_cap_2e": 0.30, "allow_i5b_pinch": False}, 5000.0, 20000.0, True)
    rows.append({"route_id": "I2e [W1]", "route_name": "Vino Desalcoholizado <0,5 % v/v (pasteuriz.+asépt., cap 30 %)", "decision_param": "Precio mín. ex-planta W1", "unit": "COP/L", "threshold": th_2e, "reference_note": f"Equiv. {th_2e*0.75:,.0f} COP/750mL (ref: 12.500 COP/L)" if th_2e else "N/A"})

    th_2f = _bisect_entry("lthermo_pvp_bottle_cop", "y_2f", {"allow_i2f_lthermo": True, "allow_i5b_pinch": False}, 14000.0, 28000.0, True)
    rows.append({"route_id": "I2f [W4]", "route_name": "Vino L. thermotolerans + GSH (8,0 % v/v, +280 MM 17 °C)", "decision_param": "PVP mín. botella 750 mL", "unit": "COP/bot", "threshold": th_2f, "reference_note": f"Base I2a = 16.000 COP/bot (exige prima por CAPEX 17 °C)" if th_2f else "N/A"})

    th_3f = _bisect_entry("glaze_explant_price_cop_l", "y_3f", {"allow_i3f_glaze": True, "market_cap_3f": 0.30, "allow_i5b_pinch": False}, 7000.0, 19000.0, True)
    rows.append({"route_id": "I3f [V1]", "route_name": "Glaseado Balsámico 4,0 % AcOH (1,25x, azúcar ext., cap 30 %)", "decision_param": "Precio mín. ex-planta V1", "unit": "COP/L", "threshold": th_3f, "reference_note": f"Equiv. {th_3f*0.25:,.0f} COP/250mL (ref: 16.000 COP/L)" if th_3f else "N/A"})

    th_3g = _bisect_entry("gourmet_vin_explant_price_cop_l", "y_3g", {"allow_i3g_gourmet_vin": True, "market_cap_3g": 0.30, "allow_i5b_pinch": False}, 5000.0, 17000.0, True)
    rows.append({"route_id": "I3g [V2/3]", "route_name": "Vinagre Q. humboldtii (316L 30d + Fibra I4a, cap 30 %)", "decision_param": "Precio mín. ex-planta V2/3", "unit": "COP/L", "threshold": th_3g, "reference_note": f"Equiv. {th_3g*0.50:,.0f} COP/500mL (ref: 13.000 COP/L)" if th_3g else "N/A"})

    # Legacy Alert Routes
    th_juice = _bisect_entry("juice_clarified_price_cop_l", "y_2c", {"allow_i2c_juice": True, "allow_i5b_pinch": False, "variable_payroll": False}, 2000.0, 14000.0, True)
    rows.append({"route_id": "I2c [⚠]", "route_name": "Jugo Clarificado Estéril Frío (MF 0,2 µm)", "decision_param": "Precio mín. venta jugo", "unit": "COP/L", "threshold": th_juice, "reference_note": "Vence a Vino base (OPEX frío=1.100 COP/L)"})

    th_b3a = _bisect_entry("bromelain_active_price_cop_kg", "y_3a", {"allow_i5b_pinch": False, "variable_payroll": False}, 300000.0, 2200000.0, True)
    rows.append({"route_id": "I3a [OK]", "route_name": "Bromelina Polvo Liofilizado (UF + P-306)", "decision_param": "Precio mín. bromelina activa", "unit": "COP/kg act.", "threshold": th_b3a, "reference_note": "Requiere ~5,1× el precio base de 300.000 COP/kg"})

    th_hen = _bisect_entry("pinch_hen_pec_ref_mm", "y_5b", {"allow_i5b_pinch": True, "variable_payroll": False, "fixed_binaries": {"y_5d": 0}}, 10.0, 400.0, False)
    rows.append({"route_id": "I5b [⚠]", "route_name": "Red Pinch + Economizador (Q_rec=759 GJ)", "decision_param": "PEC máx. admisible HEN", "unit": "MM COP", "threshold": th_hen, "reference_note": "Ahorra 120,8 MM/año en GLP"})

    return rows
