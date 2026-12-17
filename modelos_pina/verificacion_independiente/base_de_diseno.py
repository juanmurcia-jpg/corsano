"""Design basis of the base case, read without the main model's code.

Three kinds of input, kept apart so the report can say which ones the check actually tests:
  REGISTRO   values read from datos/parametros.csv (the thesis parameter registry)
  DECISIONES the base-case design decisions (thesis Table 5.1.0a): what is built and how much is made
  SUPUESTOS  design-basis assumptions of the thesis that are not in the registry; the check uses them
             as given and says so (they are inputs, not results)
Everything else (stoichiometry, densities, heats of reaction, utilities, equipment costs, cash flow) is
computed in this package from first principles or textbook correlations.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(HERE)                       # modelos_pina/
CSV_REGISTRO = os.path.join(RAIZ, "datos", "parametros.csv")


def leer_registro(path=CSV_REGISTRO):
    with open(path, encoding="utf-8") as f:
        return {r["clave"]: float(r["valor"]) for r in csv.DictReader(f) if r["valor"] not in ("", None)}


R = leer_registro()

# ----------------------------------------------------------------------------------------------- registry
REGISTRO = dict(
    frac_pulpa=R["frac_pulpa"], frac_cascara=R["frac_cascara"], frac_corazon=R["frac_corazon"],
    frac_corona=R["frac_corona"], jugo_pulpa=R["jugo_pulpa"], jugo_cascara_frac=R["jugo_cascara_frac"],
    ms_cascara=R["ms_cascara"], ms_retenida_torta=R["ms_retenida_torta"], ms_corona=R["ms_corona"],
    azucar_jugo_cascara=R["azucar_jugo_cascara"], etanol_jugo_cascara=R["etanol_jugo_cascara"],
    azucar_fermentable_panela=R["azucar_fermentable_panela"],
    rend_etanol_azucar_anadido=R["rend_etanol_azucar_anadido"],
    ss_fermentable=R["ss_fermentable"], grado_vino=R["grado_vino"],
    carr_rend_kg_tcc=R["carr_rend_kg_tcc"], carr_sd_ret=R["carr_sd_ret"], carr_recup_azucar=R["carr_recup_azucar"],
    carr_dosis_kg_m3=R["carr_dosis_kg_m3"],
    precio_fruta_kg=R["precio_fruta_kg"], precio_vinagre_L=R["precio_vinagre_L"],
    precio_bromelaina_kg=R["precio_bromelaina_kg"], precio_harina_kg=R["precio_harina_kg"],
    precio_elec_kWh=R["precio_elec_kWh"], precio_calor_MJ=R["precio_calor_MJ"], precio_panela_kg=R["precio_panela_kg"],
    pvp_vino_botella=R["pvp_vino_botella"], impuesto_vino_especifico=R["impuesto_vino_especifico"],
    impuesto_vino_ad_valorem=R["impuesto_vino_ad_valorem"], iva_vino=R["iva_vino"],
    margen_distribucion_vino=R["margen_distribucion_vino"], costo_empaque_botella=R["costo_empaque_botella"],
    TRM=R["TRM"], tasa_descuento=R["tasa_descuento"], horizonte=R["horizonte"],
    fraccion_vendida=R["fraccion_vendida"], renta_general=R["renta_general"],
    costo_ptar_m3=R["costo_ptar_m3"], frac_efluente=R["frac_efluente"],
)

# ----------------------------------------------------------------------------------------------- decisions
# Thesis Table 5.1.0a (base case, central scenario, no specialty products).
DECISIONES = dict(
    fruta_t=5629.39,                   # t/yr reject fruit processed (supply-limited)
    hojas_t=0.0,                       # no leaves in the base case
    botellas=491_582.0,                # 750 mL bottles of wine per year
    vinagre_m3=3000.0,                 # bulk vinegar at 5 % w/v (demand cap)
    vinagre_acidez_kg_m3=50.0,
    jugo_cascara_a_vinagre=True,       # all peel juice goes to vinegar, after the bromelain step
    corona_a_caldera=True,             # all crowns are pressed and burnt in the biomass boiler
    equipos={                          # selected sizes (Table 5.1.0a)
        "Frente": dict(cap_t_h=2.0),
        "Prensa": dict(cap_t_h=2.0),
        "Clarificación": dict(tipo="flotación", cap_m3_h=1.0),
        "Estabilización": dict(tipo="SO2"),
        "Bodega": dict(n=2, V_m3=10.0),
        "Secador": dict(cap_kg_agua_h=100.0),
        "Almacén de mosto": dict(V_m3=10.0),
        "Embotelladora": dict(cap_bot_h=500.0),
        "Bodega cáscara": dict(n=2, V_m3=10.0),
        "Acetificador": dict(V_m3=10.0),
        "Caldera de corona": dict(cap_kWt=100.0),
        "Tanques vino": dict(V_m3=100.0),
        "Tanques vinagre": dict(V_m3=300.0),
        "Enzima cáscara": dict(tipo="carragenina + secado por aspersión", cap_t_jugo_a=1200.0),
    },
    # Operating calendar: Mon-Sat, two 8 h shifts, 6 productive h per shift, 18 holidays, 90 % availability
    dias_lab=(365.25 - 365.25 / 7.0 - 18.0) * 0.9,
    turnos=2, h_prod_turno=6.0,
    disponibilidad_continua=0.90,      # biological and thermal units run 24/7 at 90 % availability
    mes_pico_fruta_t=492.4,            # May (thesis monthly plan)
    mes_pico_vino_m3=145.6,
    mes_pico_vinagre_m3=279.0,         # 31-day months
)

# ----------------------------------------------------------------------------------------------- assumptions
SUPUESTOS = dict(
    perdida_flotacion=0.18,            # must lost with the float (thesis §3, flotation option)
    perdida_vino=0.03,                 # racking and lees losses, must -> wine
    etanol_vino_g_L=65.31,             # measured: Murcia Palacios (2013), 12.5 h
    azucar_mosto_g_L=158.8,            # measured: Murcia Palacios (2013), reject-pineapple juice
    t_fermentacion_h=12.5 + 2.5,       # measured 12.5 h + 2.5 h discharge and cleaning
    rend_acetico=0.94,                 # acetification yield on ethanol (Bekatorou 2019: > 93 %)
    prod_acetificador_kg_m3_d=50.0,    # thesis design productivity
    harina_humedad=0.10,
    lias_recuperadas=0.60, harina_lias=0.11,   # lees and float to the dryer (thesis §3)
    bromelaina_t_cc_por_t_jugo=1.0 / 0.52,     # Campos et al. (2019): 0.52 t juice per t peel+core
    salario_minimo=1_750_905.0, aux_transporte=249_095.0,
)

# Molar masses (g/mol) and standard enthalpies of formation, liquid, 25 °C (kJ/mol), NIST WebBook / Perry
M = dict(etanol=46.069, acetico=60.052, glucosa=180.156, O2=31.998, H2O=18.015, CO2=44.009)
DHF = dict(etanol=-277.6, acetico=-484.3, H2O=-285.83)

# Staffing plan of the thesis (positions per shift, two shifts, plus one plant engineer). The check prices it
# with the statutory payroll below; it does not re-derive how many people the plant needs.
PERSONAL = dict(puestos_turno=8, ingeniero_mes=3_500_000.0,
                prestaciones=0.0833 + 0.0833 * 0.12 + 0.0833 + 0.0417,      # cesantías, intereses, prima, vacaciones
                seguridad_social=0.085 + 0.12 + 0.02436 + 0.04,               # salud, pensión, ARL, caja de compensación
                recargo_nocturno=0.35, horas_nocturnas_2t=3.0, jornada_h_sem=42.0)

# Unit consumptions and prices of the thesis that the check carries as given (they are not physics)
CARGA = dict(agua_t_por_t_fruta=0.50 + 0.15, agua_t_por_m3_vinagre=0.18,
             agua_COP_t=28_000.0, ARD_COP_t=1_620.98,
             quimicos_MM=521.558,        # pectinase, yeast, DAP, SO2, carrageenan, flour bags, vinegar nutrients
             residuos_MM=20.986,
             perdida_vinagre_cargada_MM=0.04 * (104 * 0.36 * 60 / 46 * 0.94) / 50 * 0.95 * 2200 * 1000 * 976.136 / 1e6)
