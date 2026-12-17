"""Equipment sizing checks and textbook purchase costs of the base case."""
import math
from base_de_diseno import DECISIONES as D, SUPUESTOS as S, REGISTRO as R
import costos_libro as CL

E = D["equipos"]


def horas():
    staffed_yr = D["dias_lab"] * D["turnos"] * D["h_prod_turno"]
    cont_yr = D["disponibilidad_continua"] * 8766.0
    return dict(staffed_yr=staffed_yr, cont_yr=cont_yr,
                staffed_mes31=staffed_yr * 31 / 365.25, cont_mes31=D["disponibilidad_continua"] * 31 * 24)


def dimensionamiento(mb, sec, prod_acet=None, t_ferm_h=None):
    """Load on each selected unit in its peak month, against its capacity."""
    h = horas()
    prod_acet = prod_acet or S["prod_acetificador_kg_m3_d"]
    t_ferm = t_ferm_h or S["t_fermentacion_h"]
    f_pico = D["mes_pico_fruta_t"]
    filas = []

    def fila(u, carga, cap, unidad, nota=""):
        filas.append(dict(unidad=u, carga=carga, capacidad=cap, unidad_medida=unidad, utilizacion=carga / cap, nota=nota))

    fila("Frente", f_pico / h["staffed_mes31"], E["Frente"]["cap_t_h"], "t/h fruit, May")
    fila("Prensa", f_pico * (R["frac_pulpa"] + R["frac_cascara"]) / h["staffed_mes31"], E["Prensa"]["cap_t_h"],
         "t/h pulp + peel, May", "pulp and peel share the press in campaigns")
    jugo_pico = f_pico * R["frac_pulpa"] * R["jugo_pulpa"] / mb["rho_jugo"]
    fila("Clarificación", jugo_pico / h["staffed_mes31"], E["Clarificación"]["cap_m3_h"], "m3/h juice, May")
    mosto_rate = D["mes_pico_vino_m3"] / (1 - S["perdida_vino"]) / h["cont_mes31"]
    n_need = math.ceil(mosto_rate * t_ferm / E["Bodega"]["V_m3"] - 1e-9) + 1      # + one tank filling
    fila("Bodega", n_need, E["Bodega"]["n"], "fermenters of 10 m3",
         f"{t_ferm:.1f} h per batch; one tank always filling")
    pj_rate = D["mes_pico_fruta_t"] * R["frac_cascara"] * R["jugo_cascara_frac"] / 1.05 / h["cont_mes31"]
    n_pj = math.ceil(pj_rate * (12.64 + 2.5) / E["Bodega cáscara"]["V_m3"] - 1e-9) + 1
    fila("Bodega cáscara", n_pj, E["Bodega cáscara"]["n"], "fermenters of 10 m3")
    fila("Embotelladora", D["botellas"] / h["staffed_yr"], E["Embotelladora"]["cap_bot_h"], "bottles/h, year average")
    acido_dia = D["mes_pico_vinagre_m3"] * D["vinagre_acidez_kg_m3"] / 31.0
    cap_dia = E["Acetificador"]["V_m3"] * prod_acet * D["disponibilidad_continua"]
    fila("Acetificador", acido_dia, cap_dia, "kg acetic acid/day, 31-day month",
         f"productivity {prod_acet:g} kg/(m3 d) at {D['disponibilidad_continua']:.0%} availability")
    fila("Secador", sec["agua_t"], sec["cap_agua_t"], "t water/yr",
         "peel cake first; float and lees fill the remaining capacity")
    fila("Tanques vino", mb["vino_bot_m3"] * 90 / 365.25, E["Tanques vino"]["V_m3"], "m3, 90-day ageing of bottled wine")
    fila("Tanques vinagre", D["vinagre_m3"] * 30 / 365.25, E["Tanques vinagre"]["V_m3"], "m3, 30-day vinegar buffer")
    fila("Enzima cáscara", mb["jugo_cascara_t"], E["Enzima cáscara"]["cap_t_jugo_a"], "t peel juice/yr")
    return filas


def compras_libro(mb, ref_comp):
    """Purchase cost of each component: textbook where a matching correlation exists (Turton and Towler
    separately, Seider where it is the only source), the main model's value where none does."""
    acid_rate = E["Acetificador"]["V_m3"] * S["prod_acetificador_kg_m3_d"] / 24.0      # kg/h at design rate
    q_acet_kw = acid_rate * 8.2 / 3.6 * 1.1
    # fermentation cooling: one 10 m3 batch of 65 g/L ethanol, 100 kJ/mol glucose, in 12.5 h, peak = 2 x mean
    q_ferm_kw = 10 * S["etanol_vino_g_L"] / 0.09214 * 100.0 / (12.5 * 3600) * 2      # mol glucose x kJ/mol / s
    lbh_press = E["Prensa"]["cap_t_h"] * 1000 * CL.LBH_POR_KGH
    ton_h = E["Prensa"]["cap_t_h"] * CL.TON_CORTA_POR_T
    seco_ft2 = 11.0 * CL.FT2_POR_M2          # rotary dryer of ~2 m3 (evaporation 50 kg/(m3 h), Perry 8th ed.)
    # Spray dryer of the bromelain step: ~25 t water/yr in staffed hours
    agua_sd = mb["bromelaina_kg"] * 0.95 / 0.15 - mb["bromelaina_kg"] * 0.95 - mb["bromelaina_kg"] * 0.05
    sd_lbh = agua_sd / horas()["staffed_yr"] * CL.LBH_POR_KGH

    def par(k_turton, k_towler, S_, qty=1):
        return {"turton": CL.mm_cop(k_turton, S_, qty), "towler": CL.mm_cop(k_towler, S_, qty)}

    def uno(k, S_, qty=1):
        v = CL.mm_cop(k, S_, qty)
        return {"turton": v, "towler": v}

    mapa = {
        ("Prensa", "prensa_banda"): uno("prensa_tornillo_seider", lbh_press),
        ("Prensa", "trituradora"): uno("molino_martillos_seider", ton_h),
        ("Prensa", "macerador_camisa"): par("reactor_camisa_agitado_turton", "reactor_camisa_agitado_towler", 2 / 1.06 * 1.2),
        ("Bodega", "fermentadores_2x10"): par("recipiente_vertical_turton", "tanque_techo_conico_towler", 10, 2),
        ("Bodega", "chiller"): uno("refrigerador_paquete_towler", q_ferm_kw),
        ("Bodega", "propagador"): par("reactor_camisa_agitado_turton", "reactor_camisa_agitado_towler", 0.5),
        ("Bodega", "centrifuga_discos"): uno("centrifuga_discos_towler", 0.20),
        ("Secador", "secador_banda"): {"turton": CL.mm_cop("secador_rotatorio_seider", seco_ft2),
                                       "towler": CL.mm_cop("secador_rotatorio_towler", 11.0)},
        ("Secador", "quemador"): uno("caldera_vapor_seider", 100 * 3.2 / 3.6 * 1.1 * CL.BTUH_POR_KW),
        ("Almacén de mosto", "tanque_pulmon"): par("recipiente_vertical_turton", "tanque_techo_conico_towler", 10),
        ("Bodega cáscara", "fermentadores_2x10"): par("recipiente_vertical_turton", "tanque_techo_conico_towler", 10, 2),
        ("Bodega cáscara", "chiller"): uno("refrigerador_paquete_towler", q_ferm_kw),
        ("Acetificador", "acetador"): par("reactor_camisa_agitado_turton", "reactor_camisa_agitado_towler", E["Acetificador"]["V_m3"]),
        ("Acetificador", "chiller"): uno("refrigerador_paquete_towler", q_acet_kw),
        ("Caldera de corona", "caldera"): uno("caldera_vapor_seider", E["Caldera de corona"]["cap_kWt"] * CL.BTUH_POR_KW),
        ("Tanques vino", "tanque_guarda"): par("tanque_api_turton", "tanque_techo_conico_towler", E["Tanques vino"]["V_m3"]),
        ("Tanques vinagre", "tanque_guarda"): par("tanque_api_turton", "tanque_techo_conico_towler", E["Tanques vinagre"]["V_m3"]),
        ("Enzima cáscara", "precipitacion_carragenina"): par("reactor_camisa_agitado_turton", "reactor_camisa_agitado_towler", 4.0),
        ("Enzima cáscara", "secado_aspersion"): uno("secador_aspersion_seider", sd_lbh),
    }
    filas = []
    for u, comps in ref_comp.items():
        for c, v_main in comps.items():
            m = mapa.get((u, c))
            if m is None:
                filas.append(dict(unidad=u, componente=c, principal=v_main, turton=v_main, towler=v_main,
                                  clase="sin correlación (valor del modelo principal)", extrapolado=False))
            else:
                ext = m["turton"][1] or m["towler"][1]
                filas.append(dict(unidad=u, componente=c, principal=v_main, turton=m["turton"][0], towler=m["towler"][0],
                                  clase="extrapolada bajo el rango" if ext else "dentro del rango del libro", extrapolado=ext))
    return filas, dict(q_acet_kw=q_acet_kw, q_ferm_kw=q_ferm_kw, sd_lbh=sd_lbh)
