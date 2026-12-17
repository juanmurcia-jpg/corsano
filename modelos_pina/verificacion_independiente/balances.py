"""Mass and energy balances of the base case from first principles.

Every coefficient that the main model takes as a lumped constant is rebuilt here from molar masses,
heats of formation, a Brix-density relation and textbook utility efficiencies. Where the check has to use a
thesis assumption, it is named in base_de_diseno.SUPUESTOS.
"""
from base_de_diseno import REGISTRO as R, DECISIONES as D, SUPUESTOS as S, M, DHF

LAMBDA_60C = 2.358          # MJ/kg latent heat of water at 60 °C (steam tables)
CP_AGUA = 4.18e-3           # MJ/(kg K)
CP_VAPOR = 1.9e-3


def densidad_jugo(azucar_g_L, ss_fermentable):
    """Juice density (t/m3) from sugar content: Brix from total soluble solids, then the ICUMSA-type relation
    SG = 1 + Bx / (258.6 - 227.1 Bx / 258.2) (Brix-SG tables, sucrose solutions at 20 °C)."""
    rho = 1.05
    for _ in range(50):
        brix = azucar_g_L / ss_fermentable / (rho * 10.0)
        rho_new = 1.0 + brix / (258.6 - brix / 258.2 * 227.1)
        if abs(rho_new - rho) < 1e-9:
            break
        rho = rho_new
    return rho, brix


def coef_acetico():
    """kg acetic acid per unit of each feed, by stoichiometry C2H5OH + O2 -> CH3COOH + H2O."""
    r = M["acetico"] / M["etanol"]                      # 1.3035 kg/kg
    y = S["rend_acetico"]
    vino = S["etanol_vino_g_L"] * r * y                 # kg/m3 wine
    pj_bruto = R["azucar_jugo_cascara"] * R["etanol_jugo_cascara"] * r * y      # kg/t peel juice, before bromelain
    pj_neto = pj_bruto * R["carr_recup_azucar"]         # 4 % of the sugars leave with the carrageenan complex
    panela = 1000.0 * R["azucar_fermentable_panela"] * R["rend_etanol_azucar_anadido"] * r * y   # kg/t panela
    return dict(r_masa=r, vino=vino, pj_bruto=pj_bruto, pj_neto=pj_neto, panela=panela)


def calor_acetificacion():
    """MJ released per kg acetic acid (liquid ethanol -> liquid acetic acid + liquid water)."""
    dh = DHF["acetico"] + DHF["H2O"] - DHF["etanol"]   # kJ/mol
    return -dh / M["acetico"]                          # MJ/kg


def balance_masa():
    f = D["fruta_t"]
    pulpa, cascara, corazon, corona = (f * R["frac_pulpa"], f * R["frac_cascara"],
                                      f * R["frac_corazon"], f * R["frac_corona"])
    rho, brix = densidad_jugo(S["azucar_mosto_g_L"], R["ss_fermentable"])
    jugo_m3 = pulpa * R["jugo_pulpa"] / rho
    mosto = jugo_m3 * (1.0 - S["perdida_flotacion"])
    flotado = jugo_m3 - mosto
    vino = mosto * (1.0 - S["perdida_vino"])
    lias = mosto - vino
    etanol_t = vino * S["etanol_vino_g_L"] / 1000.0
    gay_lussac = 2 * M["etanol"] / M["glucosa"]          # 0.511 g/g
    ef_fermentacion = S["etanol_vino_g_L"] / (S["azucar_mosto_g_L"] * gay_lussac)
    vino_bot = D["botellas"] * 0.75 / 1000.0
    vino_vinagre = vino - vino_bot

    a = coef_acetico()
    jugo_cascara = cascara * R["jugo_cascara_frac"]
    acido_obj = D["vinagre_m3"] * D["vinagre_acidez_kg_m3"]
    acido_vino = vino_vinagre * a["vino"]
    acido_pj = jugo_cascara * a["pj_neto"]
    panela_t = max(acido_obj - acido_vino - acido_pj, 0.0) / a["panela"]
    acido_pj_bruto = jugo_cascara * a["pj_bruto"]
    panela_t_sin_perdida = max(acido_obj - acido_vino - acido_pj_bruto, 0.0) / a["panela"]

    bromelaina_kg = jugo_cascara * R["carr_rend_kg_tcc"] * S["bromelaina_t_cc_por_t_jugo"] * R["carr_sd_ret"]

    torta = cascara - jugo_cascara
    ms_torta = cascara * R["ms_cascara"] * R["ms_retenida_torta"]
    harina_cascara = ms_torta / (1.0 - S["harina_humedad"])
    agua_torta = torta - harina_cascara
    # Float and lees that can go to the dryer; the dryer capacity decides how much does
    lodos_disp = S["lias_recuperadas"] * (flotado + lias)        # t (taken at ~1 t/m3)
    return dict(
        fruta=f, pulpa=pulpa, cascara=cascara, corazon=corazon, corona=corona,
        rho_jugo=rho, brix=brix, jugo_m3=jugo_m3, mosto_m3=mosto, flotado_m3=flotado, vino_m3=vino, lias_m3=lias,
        etanol_t=etanol_t, ef_fermentacion=ef_fermentacion, vino_bot_m3=vino_bot, vino_vinagre_m3=vino_vinagre,
        jugo_cascara_t=jugo_cascara, acido_obj_kg=acido_obj, acido_vino_kg=acido_vino, acido_pj_kg=acido_pj,
        panela_t=panela_t, panela_t_sin_perdida=panela_t_sin_perdida, coef=a,
        bromelaina_kg=bromelaina_kg, torta_t=torta, ms_torta_t=ms_torta, harina_cascara_t=harina_cascara,
        agua_torta_t=agua_torta, lodos_disp_t=lodos_disp,
    )


def secado(mb, cap_kg_h, horas_cont):
    """Dryer duty: peel cake first, then float and lees up to the dryer's water capacity."""
    cap_agua = cap_kg_h * horas_cont / 1000.0                     # t water/yr
    agua_lodo_por_t = 1.0 - S["harina_lias"]                      # t water per t float/lees dried
    libre = max(cap_agua - mb["agua_torta_t"], 0.0)
    lodos_secados = min(mb["lodos_disp_t"], libre / agua_lodo_por_t)
    agua = mb["agua_torta_t"] + lodos_secados * agua_lodo_por_t
    harina = mb["harina_cascara_t"] + lodos_secados * S["harina_lias"]
    return dict(cap_agua_t=cap_agua, agua_t=agua, lodos_secados_t=lodos_secados, harina_t=harina,
                utilizacion=agua / cap_agua)


def q_secador_MJ_kg(eficiencia):
    """Specific heat of a convective band dryer per kg water: evaporation at ~60 °C, sensible heat from 28 °C,
    vapour to a 90 °C exhaust, divided by the dryer's thermal efficiency (Kemp, in Mujumdar's Handbook of
    Industrial Drying, 4th ed.: 50-70 % typical for direct convective dryers)."""
    return (LAMBDA_60C + CP_AGUA * (60 - 28) + CP_VAPOR * (90 - 60)) / eficiencia


def lhv_corona_MJ_t(hhv_ms=17.0, h_ms=0.06, humedad=0.50):
    """Useful-fuel LHV per t of fresh crown, pressed to 50 % moisture before the boiler.
    HHV of pineapple crown/leaf dry matter 16-18 MJ/kg (Phyllis 2 and pineapple-residue literature); hydrogen
    ~6 % db. LHV_ar = (HHV_db - 9 H 2.442)(1 - w) - 2.442 w."""
    lhv_db = hhv_ms - 9.0 * h_ms * 2.442
    lhv_ar = lhv_db * (1.0 - humedad) - 2.442 * humedad          # MJ/kg as received (pressed)
    t_prensada = R["ms_corona"] / (1.0 - humedad)                 # t pressed crown per t fresh crown
    return lhv_ar * 1000.0 * t_prensada


def balance_energia(mb, sec, horas_cont, ef_secador=0.60, ef_caldera=0.75, hhv_corona=17.0):
    acido = mb["acido_obj_kg"]
    q_acet = calor_acetificacion() * acido                                  # MJ/yr to remove
    # Wine fermentation heat: -ΔH from heats of formation (glucose(s) -> 2 EtOH(l) + 2 CO2(g)) is 69 kJ/mol;
    # winemaking texts use ~100 kJ/mol (Boulton et al., Principles and Practices of Winemaking). Take 100.
    q_ferm = mb["etanol_t"] * 1e6 / (2 * M["etanol"]) * 100.0 / 1000.0                                  # MJ/yr
    # Maceration of pulp at 55 °C from 28 °C, 60 % recovered in a plate exchanger (thesis assumption)
    q_mac = mb["pulpa"] * 1000.0 * 3.9e-3 * (55 - 28) * 0.4
    q_sec = sec["agua_t"] * 1000.0 * q_secador_MJ_kg(ef_secador)
    # Bromelain spray drying: complex resuspended to ~15 % solids, dried to 5 % moisture, 5 MJ/kg water
    # (spray dryers 4.5-6 MJ/kg, Mujumdar)
    solidos = mb["bromelaina_kg"] * 0.95
    agua_sd = solidos / 0.15 - solidos - mb["bromelaina_kg"] * 0.05
    q_sd = agua_sd * 5.0
    demanda = q_mac + q_sec + q_sd
    q_caldera = mb["corona"] * lhv_corona_MJ_t(hhv_corona) * ef_caldera
    glp = max(demanda - q_caldera, 0.0)
    return dict(q_acet_MJ=q_acet, q_ferm_MJ=q_ferm, q_mac_MJ=q_mac, q_sec_MJ=q_sec, q_sd_MJ=q_sd,
                q_esp_secador=q_secador_MJ_kg(ef_secador), demanda_MJ=demanda, caldera_MJ=q_caldera, glp_MJ=glp,
                lhv_corona_MJ_t=lhv_corona_MJ_t(hhv_corona), calor_acet_MJ_kg=calor_acetificacion())


def electricidad(mb, sec, e, horas_cont, sae_kgO2_kWh=1.0, cop_frio=3.5):
    """Electricity by service, from loads and literature specific consumptions (kWh/yr)."""
    acido = mb["acido_obj_kg"]
    o2 = acido / M["acetico"] * M["O2"]                                # kg O2/yr, stoichiometric
    o2 = o2 / S["rend_acetico"]                                        # ethanol lost to over-oxidation also takes O2
    partes = dict(
        frente=mb["fruta"] * 8.0,                  # washing, crown removal, peeling, conveyors (~16 kW at 2 t/h)
        prensado=(mb["pulpa"] + mb["cascara"]) * 3.4,   # 3.4 kWh/t pressing (Bartocci et al. 2017, in Bekatorou 2019 ch. 22)
        clarificacion=mb["jugo_m3"] * 1.0,         # DAF recycle pump and compressor
        frio_fermentacion=e["q_ferm_MJ"] / 3.6 / cop_frio,
        frio_mosto=mb["mosto_m3"] * 7.3,           # must refrigeration 7.3 kWh/t (Bartocci et al. 2017)
        centrifuga_bombas=mb["vino_m3"] * 6.0,     # disc centrifuge and transfer pumps
        embotellado=mb["vino_bot_m3"] * 1000 / 0.75 / 500.0 * 6.0,   # 6 kW monobloc at 500 bot/h
        aireacion=o2 / sae_kgO2_kWh,               # self-aspirating aerator, 1 kg O2/kWh in process water
        frio_acetificacion=e["q_acet_MJ"] / 3.6 / 4.0,               # cooling water 26-30 °C, chiller COP ~4
        ventiladores_secador=sec["agua_t"] * 1000 * 0.05,            # band dryer fans 0.03-0.10 kWh/kg water
        molienda_harina=sec["harina_t"] * 45.0,
        caldera_astillado=mb["corona"] * 10.0,
        enzima=mb["jugo_cascara_t"] * 18.0,        # cold precipitation, centrifuge, spray dryer fans
        nitrogeno_frio=horas_cont * 3.0,           # PSA N2, cold room
    )
    return partes, o2
