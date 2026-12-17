"""
Distribución en planta del caso base primario (tesis v3, Tabla 5.1.0a) -> layout_caso_base.json

Coordenadas en metros: x hacia el este, y hacia el sur, origen en la esquina noroeste del lote.
Cajas: (x, y) = esquina noroeste, w = largo E-O, h = ancho N-S, alto = altura 3D.
Tanques: centro (cx, cy), D y H (H = 1,5·D como en layout_dibujo.py, salvo indicación).
src: "T5.1.0a" = tamaño de la tesis; "S" = huella o elemento supuesto (conceptual, no ingeniería de detalle).
Uso:  python3 layout_caso_base_spec.py RUTA/cifras_v15.json SALIDA.json
"""
import json
import math
import sys


def diam(V, hd=1.5):
    return (4 * V / (hd * math.pi)) ** (1 / 3)


def pick(sizes, need, ref=100.0, n=0.6, max_units=20):
    """Misma regla que planta_trl9.pick: la combinación (unidades, tamaño) más barata que cubre la necesidad."""
    best = None
    for s in sizes:
        k = max(1, math.ceil(need / s - 1e-9))
        if k > max_units:
            continue
        c = k * (s / ref) ** n
        if best is None or c < best[2]:
            best = (k, s, c)
    return best[0], best[1]


def build(db):
    c = db["A_core"]["central_no_spec"]
    s, pr = c["sizes"], c["products"]
    assert s["Frente"] == "2 t/h" and s["Prensa cáscara"] == "no" and s["Módulo V1"] == "no", "no es el caso base"
    Z, E, F = [], [], []

    def zone(zid, x, y, w, h, en, es, color, note_en="", note_es=""):
        Z.append(dict(id=zid, x=x, y=y, w=w, h=h, name_en=en, name_es=es, color=color, note_en=note_en, note_es=note_es))

    def box(eid, zid, x, y, w, h, alto, en, es, src="S", kind="box", tag=None):
        E.append(dict(id=eid, zone=zid, kind=kind, x=x, y=y, w=w, h=h, alto=alto, label_en=en, label_es=es, src=src,
                      tag=tag or eid))

    def tank(eid, zid, cx, cy, V, en, es, src="S", hd=1.5, D=None, H=None, tag=None, liquid=None):
        D = D or diam(V, hd)
        H = H or hd * D
        E.append(dict(id=eid, zone=zid, kind="tank", cx=cx, cy=cy, D=round(D, 2), H=round(H, 2), V=V,
                      label_en=en, label_es=es, src=src, tag=tag or eid, liquid=liquid))

    def flow(key, pts, en, es, at=0.5, dash=False):
        F.append(dict(key=key, pts=pts, label_en=en, label_es=es, at=at, dash=dash))

    # ------------------------------------------------------------------ lote y vías
    lot = dict(w=74.0, h=46.0, roads=[dict(y=14.0, h=4.0, en="internal road (trucks)", es="vía interna (camiones)"),
                                      dict(y=30.0, h=4.0, en="internal road", es="vía interna")])

    # ------------------------------------------------------------------ franja norte: línea húmeda
    zone("Z1", 0, 0, 12, 14, "Fruit reception", "Recepción de fruta", "fruit",
         "covered yard, 1 peak day in crates", "patio cubierto, 1 día pico en canastillas")
    box("bascula_piso", "Z1", 1.0, 1.0, 3.0, 3.0, 0.15, "floor scale 3 t", "báscula de piso 3 t")
    box("descoronado", "Z1", 5.5, 1.2, 3.2, 1.2, 0.9, "de-crowning table", "mesa de descoronado")
    peak_t_day = max(m["fruit_t"] for m in c["monthly"]) / 24.0          # 24 días de recepción al mes [S]
    n_pal = math.ceil(peak_t_day / 0.5)                                   # 1 día pico, 0,5 t por estiba [S]
    cols = 4
    rows = math.ceil(n_pal / 2 / cols)                                    # apiladas de a 2
    for r in range(rows):
        for k in range(cols):
            box(f"estiba_fruta_{r}_{k}", "Z1", 1.0 + k * 2.6, 4.6 + r * 1.5, 1.2, 1.0, 1.6,
                "crate pallets", "estibas de canastillas", kind="pallet", tag="fruta")

    zone("Z2", 12, 0, 22, 14, "Wet processing hall", "Nave de proceso húmedo", "pulp",
         "sanitary floor and drains", "piso sanitario y drenajes")
    box("lavadora", "Z2", 13.0, 2.4, 5.0, 1.6, 1.4, "washer (rollers + brushes)", "lavadora de rodillos y cepillos",
        tag="frente")
    box("seleccion", "Z2", 18.6, 2.6, 2.8, 1.2, 0.95, "sorting table", "mesa de selección", tag="frente")
    box("peladora_1", "Z2", 22.0, 1.6, 2.4, 1.6, 1.7, "peeler-corer", "peladora-descorazonadora", tag="frente")
    box("peladora_2", "Z2", 22.0, 3.8, 2.4, 1.6, 1.7, "peeler-corer", "peladora-descorazonadora", tag="frente")
    box("trituradora", "Z2", 25.2, 2.7, 1.5, 1.2, 1.6, "crusher", "trituradora", tag="prensa")
    tank("macerador", "Z2", 27.7, 3.3, 1.2, "jacketed macerator", "macerador con camisa", tag="prensa", liquid="pulp")
    box("prensa", "Z2", 29.0, 2.4, 4.2, 1.8, 1.9, f"belt press {s['Prensa']} (pulp + peel)",
        f"prensa de banda {s['Prensa']} (pulpa y cáscara)", src="T5.1.0a", tag="prensa")
    box("lavado_cascara", "Z2", 22.0, 7.0, 2.6, 1.4, 1.1, "peel water wash", "lavado de cáscara con agua",
        src="T5.1.0a", tag="frente")
    box("flotador", "Z2", 28.6, 6.4, 2.8, 1.4, 1.8, f"must flotation {s['Clarificación'].split()[-2]} m³/h",
        f"flotación de mosto {s['Clarificación'].split()[-2]} m³/h", src="T5.1.0a", tag="clar")
    box("so2", "Z2", 32.0, 6.6, 1.0, 1.0, 1.3, "SO₂ doser", "dosificador de SO₂", src="T5.1.0a", tag="clar")
    tank("pulmon_mosto", "Z2", 31.0, 10.6, 10, "must store 10 m³", "almacén de mosto 10 m³", src="T5.1.0a", liquid="must")
    box("cuarto_frio", "Z2", 13.0, 9.6, 3.0, 3.0, 2.6, "cold room (yeast, enzymes)", "cuarto frío (levaduras, enzimas)",
        src="TEA")
    box("bandas_residuos", "Z2", 17.5, 7.0, 3.2, 1.2, 0.9, "core and reject bins", "canecas de corazón y rechazo")

    zone("Z3", 34, 0, 22, 14, "Wine cellar and bottling", "Bodega de vino y embotellado", "wine",
         "sloped floor with gutters", "piso con pendiente y canaletas")
    tank("F101", "Z3", 36.8, 3.6, 10, "F-101 10 m³", "F-101 10 m³", src="T5.1.0a", tag="bodega", liquid="must")
    tank("F102", "Z3", 39.8, 3.6, 10, "F-102 10 m³", "F-102 10 m³", src="T5.1.0a", tag="bodega", liquid="must")
    tank("propagador", "Z3", 35.6, 7.0, 0.5, "yeast propagator", "propagador de levadura", src="TEA", tag="bodega")
    box("centrifuga", "Z3", 42.2, 2.6, 1.6, 1.2, 1.4, "disc centrifuge", "centrífuga de discos", src="TEA", tag="bodega")
    box("filtro", "Z3", 42.4, 4.4, 1.0, 0.8, 1.2, "cartridge filter", "filtro de cartuchos", src="TEA", tag="bodega")
    box("n2", "Z3", 44.6, 2.6, 1.4, 1.0, 1.6, "PSA N₂ generator", "generador de N₂ (PSA)", src="TEA")
    box("dap", "Z3", 44.8, 4.2, 0.8, 0.8, 1.2, "DAP doser", "dosificador de DAP", src="TEA")
    nw, sw = pick([10, 20, 30, 50, 80, 100, 160], float(s["Tanques vino"].split()[0]))
    for k in range(nw):
        tank(f"guarda_vino_{k}", "Z3", 38.6 + k * 5.2, 9.6, sw, f"wine storage {sw:g} m³", f"guarda de vino {sw:g} m³",
             src="T5.1.0a", tag="vino", liquid="wine")
    box("embotelladora", "Z3", 44.0, 10.6, 9.0, 1.8, 1.9,
        f"monobloc bottling line {s['Embotelladora']}",
        f"embotelladora monobloque {s['Embotelladora'].replace('bot', 'botellas')}",
        src="T5.1.0a", tag="embot")
    for k in range(6):
        box(f"vidrio_{k}", "Z3", 47.4 + (k % 3) * 2.6, 2.6 + (k // 3) * 2.4, 1.2, 1.0, 1.8,
            "empty glass", "vidrio vacío", kind="pallet", tag="vidrio")

    zone("Z4", 56, 0, 18, 14, "Peel juice and vinegar", "Jugo de cáscara y vinagre", "vinegar",
         "acetifier aeration on firm power", "aireación del acetificador con energía firme")
    tank("F201", "Z4", 58.2, 3.6, 10, "F-201 10 m³", "F-201 10 m³", src="T5.1.0a", tag="bodega_c", liquid="peel")
    tank("F202", "Z4", 61.2, 3.6, 10, "F-202 10 m³", "F-202 10 m³", src="T5.1.0a", tag="bodega_c", liquid="peel")
    box("panela", "Z4", 57.0, 6.4, 1.2, 1.0, 1.1, "panela doser", "dosificación de panela", src="T5.1.0a")
    tank("acetificador", "Z4", 65.4, 3.8, 10, f"acetifier {s['Acetificador']} (Frings)",
         f"acetificador {s['Acetificador']} (Frings)", src="T5.1.0a", hd=1.6, tag="acet", liquid="vinegar")
    box("espuma", "Z4", 67.8, 2.0, 1.0, 1.0, 1.4, "foam centrifuge", "centrífuga de espuma", src="T5.1.0a", tag="acet")
    tank("lavador", "Z4", 68.4, 4.4, 0.5, "gas scrubber", "lavador de gases", src="T5.1.0a", D=0.8, H=2.8, tag="acet")
    box("mf_vinagre", "Z4", 67.4, 5.8, 2.4, 1.2, 1.6, "vinegar MF", "MF de vinagre", src="T5.1.0a", tag="acet")
    box("chiller_acet", "Z4", 70.4, 2.0, 2.2, 1.4, 1.6, "acetifier chiller", "chiller del acetificador",
        src="T5.1.0a", tag="acet")
    nv, sv = pick([10, 20, 30, 50, 80, 100, 160], float(s["Tanques vinagre"].split()[0]))
    for k in range(nv):
        tank(f"guarda_vinagre_{k}", "Z4", 60.6 + k * 6.2, 10.4, sv, f"vinegar storage {sv:g} m³",
             f"tanque de vinagre {sv:g} m³", src="T5.1.0a", hd=1.2, tag="vinagre", liquid="vinegar")
    box("carga_granel", "Z4", 69.8, 9.0, 3.2, 1.4, 1.2, "bulk tanker loading", "cargue de carrotanque",
        tag="vinagre")

    # ------------------------------------------------------------------ franja central
    zone("Z5", 0, 18, 12, 12, "Biomass and boiler", "Biomasa y caldera", "crown",
         "crown chopped and dried", "corona picada y secada")
    for k in range(2):
        box(f"pila_corona_{k}", "Z5", 1.0 + k * 3.0, 19.4, 2.4, 3.4, 1.2, "crown pile", "pila de corona",
            kind="pile", tag="corona")
    box("picadora", "Z5", 1.0, 25.4, 4.2, 2.0, 1.6, "chipper + biomass dryer", "picadora y secador de biomasa",
        src="T5.1.0a", tag="caldera")
    box("caldera", "Z5", 7.2, 20.0, 3.2, 2.2, 2.2, f"crown boiler {s['Caldera de corona']}",
        f"caldera de corona {s['Caldera de corona']}", src="T5.1.0a", tag="caldera")
    tank("chimenea", "Z5", 10.6, 24.2, 0.1, "stack", "chimenea", D=0.5, H=8.0, tag="caldera")

    zone("Z6", 12, 18, 18, 12, "Peel-cake drying and flour", "Secado de torta y harina", "flour",
         "dust controlled", "polvo controlado")
    box("secador", "Z6", 13.2, 20.0, 9.0, 2.2, 2.0, f"belt dryer {s['Secador'].replace('agua', 'water')}",
        f"secador de banda {s['Secador']}", src="T5.1.0a", tag="secador")
    box("molino", "Z6", 23.4, 20.2, 2.0, 1.6, 1.8, "mill + sieve", "molino y tamiz", src="T5.1.0a", tag="secador")
    box("empacadora", "Z6", 26.4, 20.2, 2.2, 1.8, 2.0, "bagger 25 kg", "empacadora 25 kg", src="T5.1.0a", tag="secador")
    n_flour = math.ceil(pr["harina_prod_t"] / 12 / 1.0)                    # 1 mes, 1 t por estiba [S]
    for k in range(n_flour):
        box(f"harina_{k}", "Z6", 14.0 + (k % 7) * 2.0, 24.6 + (k // 7) * 1.8, 1.2, 1.0, 1.4,
            "flour pallets", "estibas de harina", kind="pallet", tag="harina")

    zone("Z7", 30, 18, 12, 12, "Bromelain (cold)", "Bromelaína (módulo frío)", "enzyme",
         "carrageenan precipitation at 4 °C", "precipitación con carragenina a 4 °C")
    box("enfriador_jugo", "Z7", 31.0, 19.6, 1.8, 1.0, 1.4, "juice chiller 4 °C", "enfriador de jugo 4 °C",
        src="T5.1.0a", tag="enzima")
    tank("precip_1", "Z7", 34.4, 20.4, 2.0, "precipitation 2 m³", "precipitación 2 m³", src="T5.1.0a", tag="enzima",
         liquid="peel")
    tank("precip_2", "Z7", 36.4, 20.4, 2.0, "precipitation 2 m³", "precipitación 2 m³", src="T5.1.0a", tag="enzima",
         liquid="peel")
    box("centrifuga_enz", "Z7", 38.4, 19.6, 1.6, 1.2, 1.4, "centrifuge", "centrífuga", src="T5.1.0a", tag="enzima")
    tank("resusp", "Z7", 32.0, 23.6, 0.5, "resuspension", "resuspensión", src="T5.1.0a", tag="enzima")
    box("aspersion", "Z7", 34.0, 22.8, 2.6, 2.6, 4.2, "spray dryer", "secador por aspersión", src="T5.1.0a",
        tag="enzima")
    box("empaque_enz", "Z7", 37.6, 23.0, 2.4, 1.6, 2.2, "packing + freezer", "empaque y congelador", tag="enzima")
    box("lab_enz", "Z7", 31.0, 26.4, 4.0, 2.6, 2.6, "QC bench", "mesón de control", tag="enzima")

    zone("Z8", 42, 18, 14, 12, "Utilities", "Servicios", "util", "power, cold and water", "energía, frío y agua")
    box("genset", "Z8", 43.0, 19.4, 4.4, 2.0, 2.2, "diesel genset ~105 kWe (enclosed)",
        "grupo electrógeno diésel ~105 kWe (cabinado)", src="INV#15", tag="genset")
    box("ats", "Z8", 48.0, 19.6, 1.6, 0.8, 2.0, "ATS + UPS", "transferencia + UPS", src="5.12.4")
    box("chiller_bodega", "Z8", 51.0, 19.4, 2.2, 1.4, 1.6, "winery chiller", "chiller de bodegas", src="T5.1.0a")
    box("chiller_bodega_2", "Z8", 53.4, 19.4, 2.2, 1.4, 1.6, "winery chiller", "chiller de bodegas", src="T5.1.0a")
    tank("agua", "Z8", 45.2, 25.8, 40, "process water 40 m³", "agua de proceso 40 m³", hd=1.0, liquid="water")
    box("trat_agua", "Z8", 48.6, 24.6, 2.2, 1.4, 1.6, "water treatment", "tratamiento de agua")
    box("tablero", "Z8", 51.6, 24.2, 3.4, 2.4, 2.6, "MCC / electrical room", "cuarto eléctrico")

    zone("Z9", 56, 18, 18, 12, "Finished goods and dispatch", "Producto terminado y despacho", "store",
         "wine in cases, flour in bags, bromelain cold", "vino en cajas, harina en sacos, bromelaína en frío")
    n_wine_pal = math.ceil(pr["botellas_clasico"] / 12 / 12 / 60 / 2)       # 1 mes, 60 cajas por estiba, 2 alturas [S]
    for k in range(n_wine_pal):
        box(f"vino_pal_{k}", "Z9", 57.0 + (k % 6) * 1.9, 19.4 + (k // 6) * 1.7, 1.2, 1.0, 2.6,
            "bottled wine pallets", "estibas de vino embotellado", kind="pallet", tag="vino_pal")
    box("frio_enzima", "Z9", 69.6, 19.4, 3.0, 2.4, 2.6, "cold store (bromelain)", "cuarto frío (bromelaína)")
    box("montacargas", "Z9", 69.8, 23.0, 2.4, 1.2, 2.0, "forklift", "montacargas")

    # ------------------------------------------------------------------ franja sur
    zone("Z10", 0, 34, 14, 12, "Composting", "Compostaje", "compost",
         "downwind; core, rejects, lees", "a sotavento; corazón, rechazo, lías")
    for k in range(3):
        box(f"hilera_{k}", "Z10", 1.2, 37.6 + k * 2.6, 11.4, 1.4, 1.2, "windrow", "hilera", kind="pile", tag="compost")
    zone("Z11", 14, 34, 20, 12, "Offices, laboratory and lockers", "Oficinas, laboratorio y vestidores", "neutral",
         "17 workers", "17 trabajadores")
    for k, (en, es) in enumerate((("offices", "oficinas"), ("laboratory", "laboratorio"),
                                  ("lockers, toilets", "vestidores y baños"), ("dining", "comedor"))):
        box(f"edif_{k}", "Z11", 15.0 + k * 4.7, 37.0, 4.3, 6.0, 3.0, en, es, kind="room")
    zone("Z12", 34, 34, 16, 12, "Truck scale and parking", "Báscula y parqueadero", "neutral")
    box("bascula_camion", "Z12", 35.4, 36.6, 13.0, 3.0, 0.3, "truck scale 30 t", "báscula camionera 30 t")
    for k in range(5):
        box(f"parqueo_{k}", "Z12", 36.0 + k * 2.4, 41.0, 2.0, 4.0, 0.05, "parking", "parqueo", kind="stall")
    zone("Z13", 50, 34, 6, 12, "LPG pad (fenced)", "Patio de GLP (cercado)", "lpg",
         "≥ 7.6 m from buildings", "≥ 7,6 m de edificaciones")
    tank("glp", "Z13", 53.0, 40.0, 2.0, "LPG 2 m³", "GLP 2 m³", D=1.1, H=2.3, liquid="lpg")
    zone("Z14", 56, 34, 18, 12, "Effluent treatment", "Tratamiento de efluentes", "water",
         "equalization, electrocoagulation, wetland", "homogenización, electrocoagulación, humedal")
    tank("homog", "Z14", 58.6, 36.6, 20, "equalization 20 m³", "homogenización 20 m³", hd=0.8, liquid="water")
    box("electrocoag", "Z14", 61.6, 35.4, 2.6, 1.6, 2.0, "electrocoagulation", "electrocoagulación")
    box("humedal", "Z14", 57.0, 39.0, 16.0, 6.6, 0.4, "constructed wetland", "humedal construido", kind="wetland")

    # ------------------------------------------------------------------ recorridos
    flow("fruit", [(-3, 16), (4, 16), (4, 14.2)], "fruit", "fruta", at=0.35)
    flow("fruit", [(11.6, 3.2), (13.0, 3.2)], "", "")
    flow("pulp", [(33.4, 3.3), (34.6, 3.3)], "", "")
    flow("pulp", [(31.0, 8.0), (31.0, 9.2)], "", "")
    flow("pulp", [(32.2, 10.6), (35.4, 10.6)], "must", "mosto", at=0.5)
    flow("wine", [(41.6, 9.6), (43.8, 11.2)], "", "")
    flow("wine", [(41.2, 6.4), (41.2, 12.8), (56.2, 12.8), (59.0, 12.8)], "wine to vinegar", "vino a vinagre", at=0.6)
    flow("wine", [(53.2, 12.6), (53.2, 15.4), (58.2, 15.4), (58.2, 18.8)], "cased wine", "vino en cajas", at=0.5)
    flow("peel", [(24.6, 7.7), (25.6, 7.7), (25.6, 16.6), (31.8, 16.6), (31.8, 19.4)], "peel juice", "jugo de cáscara",
         at=0.45)
    flow("peel", [(40.2, 20.2), (41.6, 20.2), (41.6, 16.2), (58.2, 16.2), (58.2, 5.4)], "juice after enzyme",
         "jugo sin enzima", at=0.62)
    flow("vinegar", [(72.0, 10.4), (73.4, 10.4), (73.4, 15.0), (75.5, 15.0)], "bulk vinegar", "vinagre a granel", at=0.4)
    flow("cake", [(30.4, 3.8), (30.4, 5.2), (27.0, 5.2), (27.0, 16.9), (17.0, 16.9), (17.0, 19.8)], "press cake",
         "torta de prensa", at=0.7)
    flow("flour", [(28.6, 25.0), (29.6, 25.0), (29.6, 31.0), (62.0, 31.0), (62.0, 29.8)], "flour", "harina", at=0.25)
    flow("crown", [(7.2, 2.4), (7.2, 9.0), (9.6, 9.0), (9.6, 17.0), (4.0, 17.0), (4.0, 19.2)], "crown", "corona", at=0.8)
    flow("enzyme", [(40.0, 23.8), (41.0, 23.8), (41.0, 32.4), (71.0, 32.4), (71.0, 22.0)], "bromelain", "bromelaína",
         at=0.8)
    flow("heat", [(10.4, 21.0), (13.0, 21.0)], "heat", "calor", at=0.5, dash=True)
    flow("waste", [(19.0, 8.2), (19.0, 15.6), (0.6, 15.6), (0.6, 33.0), (6.0, 33.0), (6.0, 37.2)], "core, rejects",
         "corazón, rechazo", at=0.85, dash=True)
    flow("water", [(33.0, 13.6), (33.0, 14.6), (73.0, 14.6), (73.0, 33.6), (66.0, 33.6), (66.0, 35.8)],
         "wastewater", "aguas residuales", at=0.55, dash=True)
    flow("dispatch", [(73.6, 24.0), (76.0, 24.0)], "dispatch", "despacho", at=0.4)

    meta = dict(
        fuente="Tesis v3, rama cerrar-marcas-pendientes (c7d88fb): Tabla 5.1.0a y results/v15/cifras_v15.json "
               "(A_core.central_no_spec)",
        fruta_t=round(pr["fruta_t"], 1), botellas=round(pr["botellas_clasico"]), vinagre_m3=pr["vinagre_granel_m3"],
        harina_t=round(pr["harina_prod_t"], 1), bromelaina_kg=round(pr["enzima_kg"]),
        corona_t=round(pr["corona_caldera_t"], 1), jugo_cascara_t=round(pr["jugo_cascara_vin_t"], 1),
        pico_fruta_t_dia=round(peak_t_day, 1), estibas_fruta=n_pal, estibas_vino=n_wine_pal, estibas_harina=n_flour,
        guarda_vino=f"{nw}×{sw:g} m³", guarda_vinagre=f"{nv}×{sv:g} m³",
        supuestos_es=["Huellas de equipos, separaciones, bodegas y vías: supuestos [S] de distribución conceptual.",
                      "Tanques con H = 1,5·D (tanques de vinagre H = 1,2·D); número de tanques de guarda con la regla "
                      "pick() del repo (n·s^0,6 mínimo).",
                      "Recepción: 1 día del mes pico (24 días de recepción por mes), 0,5 t por estiba.",
                      "Producto terminado: 1 mes de vino (60 cajas de 12 por estiba, 2 alturas) y de harina (1 t por estiba).",
                      "Efluentes como en el diseño anterior (electrocoagulación y humedal); humedal de ~106 m² supuesto, a verificar con la carga de DQO (WP8).",
                      "GLP a ≥ 7,6 m de edificaciones (NFPA 58 para 500–2 000 gal) [S]."])
    return dict(meta=meta, lot=lot, zones=Z, equipment=E, flows=F)


if __name__ == "__main__":
    db = json.load(open(sys.argv[1], encoding="utf-8"))
    out = build(db)
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out["meta"], ensure_ascii=False, indent=1))
    print(len(out["equipment"]), "elementos,", len(out["zones"]), "zonas")
