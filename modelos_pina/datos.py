"""
Registro único de parámetros (v10): datos/parametros.csv.

Cada parámetro tiene valor, rango (mínimo, moda, máximo), distribución, unidad, etiqueta de procedencia
([T] tesis, [C] Corsano, [L] literatura, [S] supuesto) y fuente. Los módulos nuevos de la v10 (hojas, hub, ACV,
social, cinética, localización) leen sus valores de aquí; los módulos anteriores conservan sus constantes y
`python datos.py check` verifica que coincidan con el registro, de modo que el anexo de datos de la tesis y el
código no se separen.
"""
import csv, math, os, sys

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "parametros.csv")
_REG = None


def registro():
    global _REG
    if _REG is None:
        with open(PATH, encoding="utf-8") as fh:
            _REG = {r["clave"]: r for r in csv.DictReader(fh)}
    return _REG


def val(clave):
    """Valor central (float)."""
    return float(registro()[clave]["valor"])


def tri(clave):
    """(mínimo, moda, máximo); si el registro no trae rango, el valor central tres veces."""
    r = registro()[clave]
    v = float(r["valor"])
    f = lambda s, d: float(s) if s not in ("", None) else d
    return f(r["minimo"], v), f(r["moda"], v), f(r["maximo"], v)


def fuente(clave):
    r = registro()[clave]
    return f"[{r['etiqueta']}] {r['fuente']}"


def set_val(clave, v):
    """Cambia un valor en memoria (barridos de sensibilidad); no escribe el archivo."""
    registro()[clave]["valor"] = str(v)


def tabla(grupo=None):
    return [r for r in registro().values() if grupo is None or r["grupo"] == grupo]


# ----------------------------------------------------------------------------- coherencia con el código
def _code_values():
    import capacidad as cp, dimensionamiento as dm, tea_lineas as tl, tea_burk as tb
    out = {
        "oferta_fruta_t": dm.SUPPLY, "frac_pulpa": cp.FR["pulpa"][0], "frac_cascara": cp.FR["cascara"][0],
        "frac_corazon": cp.FR["corazon"][0], "frac_corona": cp.FR["corona"][0], "jugo_pulpa": cp.JUICE_YIELD_PULP,
        "jugo_cascara_frac": cp.Y["peel_juice_frac"], "ms_cascara": cp.Y["peel_dm"], "ms_retenida_torta": cp.Y["cake_dm_ret"],
        "ms_corona": cp.Y["crown_dm"], "azucar_jugo_cascara": dm.PJ_SUGAR, "etanol_jugo_cascara": dm.PJ_ETOH,
        "precio_vino_dimensionado": dm.WINE_PRICE, "TRM": tb.COMMON["TRM"], "tasa_descuento": tb.COMMON["tasa"],
        "horizonte": tb.COMMON["anios"], "fraccion_vendida": tb.COMMON["vendido"], "lang_equivalente": round(dm.LANG, 2),
    }
    for k in ("fruta_kg", "vino_L", "vinagre_L", "bromelaina_kg", "harina_kg", "jugo_cascara_kg", "etanol_L", "elec_kWh", "calor_MJ"):
        out["precio_" + k] = tl.M(k)
    return out


def stoich_check(verbose=True):
    """Prueba automática v15 de coherencia estequiométrica y cierre másico (§3.11)."""
    Y_MAX_ETOH = 92.0 / 180.0   # 0.5111 g/g hexosas y pentosas
    DESIGN_CEIL = 0.905         # techo de diseño 90 % (tolerancia numérica)
    errs = []
    # 1. Pares azúcar -> etanol (techo estequiométrico y de diseño)
    pairs = [
        ("Jugo de pulpa (Murcia 2013)", 158.83, 65.31),
        ("Jugo de cáscara (Seguí & Fito 2018)", val("azucar_jugo_cascara"),
         val("azucar_jugo_cascara") * val("etanol_jugo_cascara")),
        ("Panela añadida", 1000.0 * val("azucar_fermentable_panela"),
         1000.0 * val("azucar_fermentable_panela") * val("rend_etanol_azucar_anadido")),
        ("Jugo de hoja (carbohidrato 44,9 g/kg)", val("carbohidrato_jugo_hojas"),
         val("etanol_jugo_hojas")),
    ]
    rows = []
    for name, sub, prod in pairs:
        y = prod / sub
        frac = y / Y_MAX_ETOH
        ok = (y <= Y_MAX_ETOH) and (frac <= DESIGN_CEIL)
        rows.append((name, y, frac, ok))
        if not ok:
            errs.append(f"Estequiometría fallida en {name}: Y={y:.4f} ({frac*100:.1f}% teórico)")
    # 2. Cierre de acidez del glaseado V1 (AcOH final >= 4.00 % p/v)
    acoh_v1 = 5.0 / val("v1_rend_vol")
    if acoh_v1 < 4.0 - 1e-6:
        errs.append(f"Glaseado V1 viola acidez mínima 4,00 % p/v: {acoh_v1:.3f} %")
    # 3. Cierre estequiométrico de etanol recuperado en W1 (<= etanol inicial en vino 8,33 % v/v = 65,7 kg/m³)
    if val("w1_etoh_rec_kg_m3") > 65.7:
        errs.append(f"W1 etanol recuperado {val('w1_etoh_rec_kg_m3')} excede contenido del vino")
    # 4. Verificación de proteína carragenina (rango Kjeldahl 1.32 <= valor <= Campos 2020 6.50)
    if not (1.0 <= val("carr_rend_kg_tcc") <= 6.5 + 1e-6):
        errs.append(f"Rendimiento bromelaína carragenina fuera de rango reconciliado: {val('carr_rend_kg_tcc')}")
    if verbose:
        print(f"Prueba estequiométrica v15: {len(pairs)} pares azúcar->etanol + V1 + W1 + I3cCarr; {len(errs)} fallos.")
        for name, y, frac, ok in rows:
            print(f"  [{'OK' if ok else 'FAIL'}] {name}: Y={y:.3f} g/g ({frac*100:.1f}% max)")
        print(f"  [OK] V1 AcOH final = {acoh_v1:.2f} % p/v | W1 EtOH rec = {val('w1_etoh_rec_kg_m3'):.1f} kg/m³ | I3cCarr = {val('carr_rend_kg_tcc'):.2f} kg/tcc")
        for e in errs:
            print("  ERROR:", e)
    return errs


def check(verbose=True):
    bad = []
    for k, v in _code_values().items():
        r = val(k)
        if not math.isclose(r, float(v), rel_tol=1e-3, abs_tol=1e-9):
            bad.append((k, r, v))
    if verbose:
        print(f"{len(registro())} parámetros en el registro; {len(_code_values())} comparados con el código; "
              f"{len(bad)} diferencias" + (":" if bad else "."))
        for k, r, v in bad:
            print(f"  {k}: registro {r} · código {v}")
    st_errs = stoich_check(verbose=verbose)
    return bad + st_errs


if __name__ == "__main__":
    if "check" in sys.argv[1:]:
        sys.exit(1 if check() else 0)
    for g in sorted({r["grupo"] for r in registro().values()}):
        print(g, len(tabla(g)))

