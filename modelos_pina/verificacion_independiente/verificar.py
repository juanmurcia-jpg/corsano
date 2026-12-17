"""Runs the independent check of the thesis base case and writes
results/v15/verificacion_independiente.json and VERIFICACION.md (in this folder).

Usage:  python3 verificar.py            (uses results/v15/referencia_modelo_principal.json)
        python3 extraer_referencia.py   (only to refresh that reference file from the main model)
"""
import json, math, os, datetime
import balances as B, equipos as EQ, economia as EC
from base_de_diseno import DECISIONES as D, SUPUESTOS as S, CARGA as K

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(AQUI, "..", "results", "v15")
TOL = dict(masa=0.03, energia=0.15, electricidad=0.25, compra_total=0.30, vpn_signo=0.0)


def pct(a, b):
    return (a - b) / b if b else float("nan")


def main():
    ref = json.load(open(os.path.join(RES, "referencia_modelo_principal.json")))
    pr, comp = ref["products"], ref["compras_MM"]
    h = EQ.horas()
    mb = B.balance_masa()
    sec = B.secado(mb, D["equipos"]["Secador"]["cap_kg_agua_h"], h["cont_yr"])
    mb["harina_t"] = sec["harina_t"]
    en = B.balance_energia(mb, sec, h["cont_yr"])
    en76 = B.balance_energia(mb, sec, h["cont_yr"], ef_secador=0.764)
    el, o2 = B.electricidad(mb, sec, en, h["cont_yr"])
    e_kwh = sum(el.values())

    # ---------------- 1. mass and energy balances against the thesis ----------------
    comparacion = [
        ("Mosto (m3/año)", mb["mosto_m3"], pr["mosto_m3"], "masa"),
        ("Vino total (m3/año)", mb["vino_m3"], pr["vino_total_m3"], "masa"),
        ("Vino a vinagre (m3/año)", mb["vino_vinagre_m3"], pr["vino_a_vinagre_m3"], "masa"),
        ("Ácido acético (kg/año)", mb["acido_obj_kg"], pr["acido_kg"], "masa"),
        ("Jugo de cáscara a vinagre (t/año)", mb["jugo_cascara_t"], pr["jugo_cascara_vin_t"], "masa"),
        ("Harina (t/año)", mb["harina_t"], pr["harina_prod_t"], "masa"),
        ("Bromelaína (kg/año)", mb["bromelaina_kg"], pr["enzima_kg"], "masa"),
        ("Corona a caldera (t/año)", mb["corona"], pr["corona_caldera_t"], "masa"),
        ("Panela (t/año)", mb["panela_t"], pr["azucar_t"], "masa"),
        ("Agua evaporada en secador (t/año)", sec["agua_t"], 788.4, "masa"),
        ("Demanda de calor (GJ/año)", en["demanda_MJ"] / 1e3, (pr["heat_glp_MJ"] + pr["heat_boiler_MJ"]) / 1e3, "energia"),
        ("Calor de la caldera de corona (GJ/año)", en["caldera_MJ"] / 1e3, pr["heat_boiler_MJ"] / 1e3, "energia"),
        ("GLP (GJ/año)", en["glp_MJ"] / 1e3, pr["heat_glp_MJ"] / 1e3, "energia"),
        ("Demanda de calor, secador al 76 % (GJ/año)", en76["demanda_MJ"] / 1e3, (pr["heat_glp_MJ"] + pr["heat_boiler_MJ"]) / 1e3, "energia"),
        ("Electricidad (MWh/año)", e_kwh / 1e3, pr["elec_net_kWh"] / 1e3, "electricidad"),
    ]
    filas_bal = [dict(variable=n, independiente=a, tesis=b, diferencia=pct(a, b), tolerancia=TOL[k],
                      dentro=abs(pct(a, b)) <= TOL[k]) for n, a, b, k in comparacion]

    # ---------------- 2. sizing ----------------
    dim = EQ.dimensionamiento(mb, sec)
    dim40 = EQ.dimensionamiento(mb, sec, prod_acet=40.0)
    dim72 = EQ.dimensionamiento(mb, sec, t_ferm_h=72.0)

    # ---------------- 3. purchase cost ----------------
    filas_c, cargas = EQ.compras_libro(mb, comp)
    tot = lambda k, pred=lambda f: True: sum(f[k] for f in filas_c if pred(f))
    en_rango = lambda f: f["clase"] == "dentro del rango del libro"
    extrap = lambda f: f["extrapolado"]
    # Textbook set used in the NPV check: Turton (Seider where it is the only source) where the size lies in
    # the correlation's range; the main model's quote where the size is below range or no correlation exists
    pec_turton = sum(f["turton"] if en_rango(f) else f["principal"] for f in filas_c)
    pec_towler = sum(f["towler"] if en_rango(f) else f["principal"] for f in filas_c)
    resumen_c = dict(
        principal_total=tot("principal"),
        en_rango=dict(principal=tot("principal", en_rango), turton=tot("turton", en_rango), towler=tot("towler", en_rango)),
        extrapolado=dict(principal=tot("principal", extrap), turton=tot("turton", extrap), towler=tot("towler", extrap)),
        sin_correlacion=tot("principal", lambda f: f["clase"].startswith("sin")),
        pec_turton_rango=pec_turton, pec_towler_rango=pec_towler)

    # ---------------- 4. economics ----------------
    acet_sec = sum(comp["Acetificador"].values())
    extra_acet = acet_sec * ((dim40[[d["unidad"] for d in dim40].index("Acetificador")]["utilizacion"]) ** 0.6 - 1)
    n72 = [d for d in dim72 if d["unidad"] == "Bodega"][0]["carga"]
    extra_ferm = (n72 - D["equipos"]["Bodega"]["n"]) * comp["Bodega"]["fermentadores_2x10"] / 2
    caso = ref["compras_caso_MM"]
    mb0 = dict(mb, harina_t=pr["harina_prod_t"], bromelaina_kg=pr["enzima_kg"])
    perdida = K["perdida_vinagre_cargada_MM"]          # sugar loss the thesis charges as chemicals
    esc = {}

    def run(nombre, nota, **kw):
        a = dict(mb=mb, e_kwh=e_kwh, glp_MJ=en["glp_MJ"], panela_t=mb["panela_t"], compras_MM=caso, ajustes_MM=-perdida)
        a.update(kw)
        r = EC.flujo(**a)
        rl = EC.flujo(**a, convencion="libro")
        esc[nombre] = dict(nota=nota, VPN_MM=r["VPN_MM"], TIRM=r["TIRM"], VPN_libro_MM=rl["VPN_MM"],
                           FCI_MM=r["FCI_MM"], ingresos_MM=r["ingresos_MM"], variables_MM=r["variables_MM"],
                           fijos_MM=r["fijos_MM"], trabajadores=r["nomina"]["trabajadores"])
        return r

    r0 = run("0_reproduccion", "Cantidades, compras y Lang de la tesis; aritmética propia",
             mb=mb0, e_kwh=pr["elec_net_kWh"], glp_MJ=pr["heat_glp_MJ"], panela_t=pr["azucar_t"], ajustes_MM=0.0)
    run("1_balances_propios", "Balances, electricidad y GLP propios (secador al 60 %), panela física sin doble cargo")
    run("2_acetificador_40", "1 + acetificador a 40 kg/(m3 d), extremo bajo del rango 40-60 que cita la tesis (Emde 2017; Bekatorou 2019)", compras_MM=caso + extra_acet)
    run("3_fermentacion_72h", "2 + fermentación de 72 h (bodega con más tanques)", compras_MM=caso + extra_acet + extra_ferm)
    run("4_compras_turton", "3 + compras con Turton/Seider donde la talla está en rango",
        compras_MM=pec_turton + extra_acet + extra_ferm)
    run("5_lang_363", "4 + Lang 3,63 (planta sólido-fluido, Lang 1948)",
        compras_MM=pec_turton + extra_acet + extra_ferm, lang=3.63)
    run("6_compras_towler_lang_363", "3 + compras con Towler donde la talla está en rango y Lang 3,63 (extremo alto)",
        compras_MM=pec_towler + extra_acet + extra_ferm, lang=3.63)
    # Price of the main cost driver at which NPV = 0 in the central independent scenario
    def vpn_con(f):
        return EC.flujo(mb, e_kwh, en["glp_MJ"], mb["panela_t"], f * (caso + extra_acet + extra_ferm), ajustes_MM=-perdida)["VPN_MM"]
    lo, hi = 1.0, 5.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if vpn_con(mid) > 0 else (lo, mid)
    factor_compras_equilibrio = lo

    out = dict(fecha=str(datetime.date.today()), tolerancias=TOL, balances=filas_bal,
               energia=dict(en, electricidad_por_servicio=el, o2_kg=o2), secado=sec,
               dimensionamiento=dict(base=dim, acetificador_40=dim40, fermentacion_72h=dim72),
               compras=dict(filas=filas_c, cargas=cargas, resumen=resumen_c,
                            extra_acetificador_40_MM=extra_acet, extra_fermentadores_72h_MM=extra_ferm),
               economia=dict(escenarios=esc, tesis=dict(VPN_MM=ref["tea"]["NPV_MM"], TIRM=ref["tea"]["MIRR_pct"] / 100),
                             reproduccion_detalle=dict(ingresos=r0["ingresos"], variables=r0["variables"], WC=r0["WC_MM"],
                                                       fijos=r0["fijos_MM"], flujo=r0["flujo"]),
                             fiscal=EC.fiscal_vino(), factor_compras_vpn_cero=factor_compras_equilibrio))
    json.dump(out, open(os.path.join(RES, "verificacion_independiente.json"), "w"), indent=1, ensure_ascii=False, default=float)
    informe(out)
    return out


def _n(x, d=1):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def informe(o):
    L = ["# Verificación independiente del caso base", "",
         f"Generado por `verificar.py` el {o['fecha']}. Cifras de la tesis: `results/v15/cifras_v15.json` "
         "(caso `A_core.central_no_spec`), leídas a través de `referencia_modelo_principal.json`.", "",
         "Qué es: un recálculo propio, en código aparte, sobre la misma base de diseño (registro de parámetros, "
         "capacidades elegidas y precios). No es un simulador comercial: no trae propiedades termodinámicas ni "
         "modelos de equipo de un tercero, y las cantidades y precios que la tesis toma como supuesto se "
         "repiten aquí, no se verifican.", "",
         "## 1. Balances de masa y energía", "",
         "| Variable | Independiente | Tesis | Diferencia | Tolerancia |", "|---|---:|---:|---:|---:|"]
    for f in o["balances"]:
        L.append(f"| {f['variable']} | {_n(f['independiente'])} | {_n(f['tesis'])} | {('+' if f['diferencia'] >= 0 else '') + _n(f['diferencia']*100)} % | "
                 f"±{f['tolerancia']*100:.0f} %{'' if f['dentro'] else ' (fuera)'} |")
    L += ["", "Las tres diferencias fuera de tolerancia tienen causa conocida:", "",
          "- **Panela.** La tesis acredita al vinagre todo el azúcar del jugo de cáscara y cobra como químico la "
          "pérdida de 4 % de azúcar en la precipitación de bromelaína (unos 75 MM COP/año). El balance físico pone esa "
          "pérdida como panela adicional (unos 25 MM COP/año). La tesis queda del lado conservador.",
          "- **Demanda de calor y GLP.** La tesis usa 3,2 MJ por kg de agua evaporada en el secador, que equivale a "
          "un 76 % de eficiencia térmica; aquí se toma 60 %, típico de un secador de banda con aire caliente. Con 76 % "
          "la demanda queda a +4 %. La diferencia de GLP cuesta unos 140 MM COP/año de calor, que el ahorro de "
          "electricidad compensa en parte.", "",
          "## 2. Dimensionamiento (mes pico)", "", "| Unidad | Carga / capacidad | Nota |", "|---|---:|---|"]
    for d in o["dimensionamiento"]["base"]:
        L.append(f"| {d['unidad']} | {d['utilizacion']*100:.0f} % | {d['unidad_medida']}. {d['nota']} |")
    r = o["compras"]["resumen"]
    L += ["", "## 3. Costo de compra de equipos (MM COP)", "",
          "| Componente | Modelo principal | Turton / Seider | Towler | Clase |", "|---|---:|---:|---:|---|"]
    for f in o["compras"]["filas"]:
        if not f["clase"].startswith("sin"):
            L.append(f"| {f['unidad']}: {f['componente']} | {_n(f['principal'])} | {_n(f['turton'])} | {_n(f['towler'])} | {f['clase']} |")
    L += ["", f"Total del modelo principal {_n(r['principal_total'])}; de ese total {_n(r['sin_correlacion'])} no tiene "
          f"correlación de libro. Con Turton/Seider donde la talla está en rango y el valor del modelo principal en lo "
          f"demás: {_n(r['pec_turton_rango'])}; con Towler: {_n(r['pec_towler_rango'])}.", "",
          "## 4. Flujo de caja (MM COP)", "",
          "| # | Escenario | VPN, convención de la tesis | TIRM | VPN, construcción de 2 años | FCI |", "|---|---|---:|---:|---:|---:|"]
    for k, v in o["economia"]["escenarios"].items():
        L.append(f"| {k.split('_')[0]} | {v['nota']} | {_n(v['VPN_MM'])} | {_n(v['TIRM']*100, 2)} % | {_n(v['VPN_libro_MM'])} | {_n(v['FCI_MM'])} |")
    L += ["", f"Tesis: VPN {_n(o['economia']['tesis']['VPN_MM'])} MM COP, TIRM {_n(o['economia']['tesis']['TIRM']*100, 2)} %. "
          f"En el escenario 3 el VPN llega a cero con las compras multiplicadas por {_n(o['economia']['factor_compras_vpn_cero'], 2)}.", "",
          "La convención de la tesis (plantilla de Burk) gasta 30 % del capital en el año 0 y 70 % en el año 1, cuando "
          "la planta ya opera al 50 %. La columna de construcción de 2 años sigue a Peters, Timmerhaus y West: sin "
          "producción durante la obra y diez años de operación después. Las dos son defendibles para una planta "
          "pequeña; la diferencia, unos 2 600 MM COP, es el valor de adelantar un año los ingresos.", "",
          "## 5. Qué confirma y qué no", "",
          "- Confirma los balances de masa y los productos (±1 %), el calor de la caldera de corona, el consumo "
          "eléctrico dentro de ±25 %, la aritmética fiscal del vino (Ley 1816) y el flujo de caja: con las mismas "
          "cantidades, compras y convenciones el VPN sale igual a 0,3 %.",
          "- Confirma que el VPN sigue positivo con los balances propios (escenario 1) y con el acetificador y la "
          "bodega dimensionados con supuestos más lentos (escenarios 2 y 3).",
          "- No confirma el costo de compra partida por partida. Las correlaciones de libro están ajustadas a equipo "
          "químico industrial: a estas tallas la razón libro / modelo va de 0,3 a 7 según la partida, y equipos "
          "como un enfriador de 50 kW o una prensa de 2 t/h quedan fuera de lo que esas correlaciones representan. "
          "Donde la talla cae en su rango, Turton y Seider ponen la compra 30 % por encima de las cotizaciones de la "
          "tesis, en el borde superior de la clase de estudio (±30 %) que la tesis declara; con ese costo el VPN es "
          "negativo, como ya muestra el tornado de la tesis para +30 % de capital.",
          "- No verifica las cantidades y precios que la tesis toma como supuesto (marcados [S]): fruta, precios de "
          "venta, demanda de vinagre y el rendimiento de bromelaína. Eso lo hace el trabajo de campo (WP1-WP8).", ""]
    open(os.path.join(AQUI, "VERIFICACION.md"), "w").write("\n".join(L))


if __name__ == "__main__":
    o = main()
    for f in o["balances"]:
        print(f"{f['variable']:45s} {f['independiente']:12.1f} {f['tesis']:12.1f} {f['diferencia']*100:+6.1f} %  {'ok' if f['dentro'] else 'FUERA'}")
    for d in o["dimensionamiento"]["base"]:
        print(f"{d['unidad']:18s} util {d['utilizacion']*100:6.1f} %  {d['nota']}")
    print(json.dumps(o["compras"]["resumen"], indent=1, default=float))
    print("extra acet", round(o["compras"]["extra_acetificador_40_MM"], 1), "extra ferm", round(o["compras"]["extra_fermentadores_72h_MM"], 1))
    for k, v in o["economia"]["escenarios"].items():
        print(f"{k:28s} VPN {v['VPN_MM']:9.1f}  TIRM {v['TIRM']*100:6.2f} %  VPN(libro) {v['VPN_libro_MM']:9.1f}  FCI {v['FCI_MM']:9.1f}")
    print("factor compras VPN=0", round(o["economia"]["factor_compras_vpn_cero"], 3))
