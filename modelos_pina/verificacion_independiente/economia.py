"""Revenue, operating cost and discounted cash flow of the base case, written from the thesis's stated
financial conventions (registry: 10 %/yr, 10 years, 35 % income tax, 95 % sold) without the main model's code.
Two cash-flow timings are computed: the thesis's own (Burk template) and a textbook one (Peters, Timmerhaus
and West; Turton): two construction years with no output, then ten operating years."""
import math
from base_de_diseno import REGISTRO as R, DECISIONES as D, SUPUESTOS as S, PERSONAL as P, CARGA as K

LANG_TESIS = 1.3 * (1 / 0.9) * 1.05 * (1 + 0.23 + 0.15) * (1 + 0.30 + 0.20)    # 3.1395


def fiscal_vino():
    """Ley 1816 de 2016 arts. 19-20: T = (e g + a PVP/(1+iva)) / (1 + a); factory price = PVP/(1+iva)/(1+margin)."""
    pvp, e, g, a, iva = (R["pvp_vino_botella"], R["impuesto_vino_especifico"], R["grado_vino"],
                         R["impuesto_vino_ad_valorem"], R["iva_vino"])
    T = (e * g + a * pvp / (1 + iva)) / (1 + a)
    fabrica = pvp / (1 + iva) / (1 + R["margen_distribucion_vino"])
    return dict(impuesto_bot=T, fabrica_bot=fabrica, neto_bot=fabrica - T - R["costo_empaque_botella"])


def nomina(D_=D):
    dias = D_["dias_lab"]
    horas = P["puestos_turno"] * D_["turnos"] * 8.0 * dias
    n = math.ceil(horas / (P["jornada_h_sem"] * 52) - 1e-9)
    smmlv = S["salario_minimo"]
    base = 12 * smmlv
    por_persona = base * (1 + P["prestaciones"] + P["seguridad_social"]) + 12 * S["aux_transporte"] * (1 + P["prestaciones"])
    ing = 12 * P["ingeniero_mes"] * (1 + P["prestaciones"] + P["seguridad_social"])
    hora = smmlv / (P["jornada_h_sem"] * 52 / 12)
    noche = n / D_["turnos"] * hora * P["recargo_nocturno"] * P["horas_nocturnas_2t"] * dias
    return dict(operarios=n, trabajadores=n + 1, costo=n * por_persona + ing + noche)


def flujo(mb, e_kwh, glp_MJ, panela_t, compras_MM, lang=LANG_TESIS, convencion="tesis", ajustes_MM=0.0):
    v = R["fraccion_vendida"]
    fv = fiscal_vino()
    ing = dict(
        vino=D["botellas"] * v * fv["fabrica_bot"] / 1e6,
        vinagre=D["vinagre_m3"] * 1000 * v * R["precio_vinagre_L"] / 1e6,
        harina=mb["harina_t"] * 1000 * v * R["precio_harina_kg"] / 1e6,
        bromelaina=mb["bromelaina_kg"] * v * R["precio_bromelaina_kg"] / 1e6,
    )
    agua_t = K["agua_t_por_t_fruta"] * D["fruta_t"] + K["agua_t_por_m3_vinagre"] * D["vinagre_m3"]
    agua_cop = K["agua_COP_t"] + K["ARD_COP_t"] + R["costo_ptar_m3"] * R["frac_efluente"]
    var = dict(
        fruta=D["fruta_t"] * 1000 * R["precio_fruta_kg"] / 1e6,
        panela=panela_t * 1000 * R["precio_panela_kg"] / 1e6,
        impuesto_empaque_vino=D["botellas"] * v * (fv["impuesto_bot"] + R["costo_empaque_botella"]) / 1e6,
        quimicos=K["quimicos_MM"], residuos=K["residuos_MM"],
        electricidad=e_kwh * R["precio_elec_kWh"] / 1e6, calor_glp=glp_MJ * R["precio_calor_MJ"] / 1e6,
        agua=agua_t * agua_cop / 1e6,
    )
    ingresos, variables = sum(ing.values()), sum(var.values()) + ajustes_MM
    FCI = lang * compras_MM
    nom = nomina()
    lab = nom["costo"] / 1e6
    fijos = lab * 1.6 + 0.05 * FCI + 0.03 * FCI          # supervision 60 % of labour, maintenance 5 %, local taxes 3 %
    WC = (variables + fijos) / 12.0
    N, r, t_r = int(R["horizonte"]), R["tasa_descuento"], R["renta_general"]
    if convencion == "tesis":
        # year 0: 30 % FCI; year 1: 70 % FCI and 50 % output; years 2-10 full; taxes paid the following year
        # (both last-year taxes in year 10); straight-line depreciation over 10 years; WC out in 1, back in 10
        inv = [0.3 * FCI, 0.7 * FCI] + [0.0] * (N - 1)
        tasa_op = [0.0, 0.5] + [1.0] * (N - 1)
        gross = [tasa_op[t] * (ingresos - variables) - (fijos if tasa_op[t] > 0 else 0.0) for t in range(N + 1)]
        dep = [0.0] + [FCI / N] * N
        pool, taxable = 0.0, []
        for t in range(N + 1):
            base = gross[t] - dep[t]
            use = min(pool, max(base, 0.0))
            taxable.append(max(base - use, 0.0))
            pool = pool - use + max(-base, 0.0)
        tax = [0.0] + [taxable[t - 1] * t_r for t in range(1, N + 1)]
        tax[N] += taxable[N] * t_r
        cf = [gross[t] - tax[t] - inv[t] for t in range(N + 1)]
        cf[1] -= WC
        cf[N] += WC
    else:
        # textbook timing: construction in years 0 and 1 (30/70), WC at the start of year 2, ten operating
        # years 2-11 (first at 50 %), tax in the same year with loss carry-forward, no salvage
        M_ = N + 2
        inv = [0.3 * FCI, 0.7 * FCI] + [0.0] * N
        tasa_op = [0.0, 0.0, 0.5] + [1.0] * (N - 1)
        dep = [0.0, 0.0] + [FCI / N] * N
        cf, pool = [], 0.0
        for t in range(M_):
            g = tasa_op[t] * (ingresos - variables) - (fijos if tasa_op[t] > 0 else 0.0)
            base = g - dep[t]
            use = min(pool, max(base, 0.0))
            tx = max(base - use, 0.0) * t_r
            pool = pool - use + max(-base, 0.0)
            cf.append(g - tx - inv[t])
        cf[1] -= WC
        cf[-1] += WC
    npv = sum(c / (1 + r) ** t for t, c in enumerate(cf))
    n_ = len(cf) - 1
    fv_pos = sum(max(c, 0) * (1 + r) ** (n_ - t) for t, c in enumerate(cf))
    pv_neg = sum(min(c, 0) / (1 + r) ** t for t, c in enumerate(cf))
    mirr = (fv_pos / -pv_neg) ** (1 / n_) - 1 if pv_neg < 0 and fv_pos > 0 else float("nan")
    return dict(ingresos=ing, variables=var, ajustes_MM=ajustes_MM, ingresos_MM=ingresos, variables_MM=variables,
                FCI_MM=FCI, compras_MM=compras_MM, lang=lang, nomina=nom, mano_obra_MM=lab, fijos_MM=fijos, WC_MM=WC,
                flujo=cf, VPN_MM=npv, TIRM=mirr, margen_contribucion_MM=ingresos - variables)
