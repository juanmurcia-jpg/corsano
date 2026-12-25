"""Mini flowsheet built only from the biopro_sim unit library (components, streams, reactions, units).

It does not reproduce the base case: it exercises every layer that the migration moves (components, streams,
reactions, batch and continuous units, the dynamic fermentation and acetification models) with fixed inputs,
so that test_regresion_caso_base.py can check that the numbers each layer returns stay identical after a move.

Usage:  python tests/flujograma_referencia.py --guardar   (writes tests/referencia/flujograma_unidades.json)
"""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
for p in (RAIZ, os.path.join(RAIZ, "v15_integracion")):
    if p not in sys.path:
        sys.path.append(p)

REF = os.path.join(AQUI, "referencia", "flujograma_unidades.json")


def _corriente(s):
    return dict(id=s.id, masas={k: v for k, v in s.masses.items() if v != 0.0}, temp_c=s.temp_c,
                densidad=s.density_kg_m3, volumen_L=s.volume_L, solidos_kg=s.solid_mass_kg,
                liquidos_kg=s.liquid_mass_kg, gases_kg=s.gas_mass_kg)


def _unidad(u):
    return dict(electricidad_kwh_lote=u.electricity_kwh_batch, calor_gj_lote=u.heating_gj_batch,
                frio_gj_lote=u.cooling_gj_batch, biomasa_gj_lote=u.biomass_heat_supplied_gj_batch,
                agua_cip_kg_lote=u.water_cip_kg_batch, utilizacion=u.size_utilization,
                duracion_dinamica_h=getattr(u.dynamic_result, "duration_h", None),
                ciclo_h=u.cycle_duration_h, operaciones=[[o.name, o.op_type, o.duration_h, o.power_kw,
                                                          o.cooling_kw, o.heating_kw] for o in u.operations],
                salidas={k: _corriente(s) for k, s in u.outlets.items()})


def construir():
    from biopro_sim.termo import build_pineapple_registry
    from biopro_sim.corrientes import Stream, Reaction
    from biopro_sim.unidades.mecanicas import WashingSplitter, Grinder, BeltFilterPress
    from biopro_sim.unidades.reactores import BlendingTank, BatchFermentor, SubmergedAcetifier, FillingLine
    from biopro_sim.unidades.separacion import DiskStackCentrifuge, Microfiltration, Ultrafiltration, DeadEndFilter
    from biopro_sim.unidades.termicas import BeltDryer, CrownScrewPress, BiomassBoiler

    reg = build_pineapple_registry()
    out = {"componentes": {n: [reg.get(n).phase, reg.get(n).mw, reg.get(n).density_kg_m3, reg.get(n).cp_kj_kg_k,
                                reg.get(n).abc_class] for n in reg.names()}}

    fruta = Stream("S-100", "Fruta", reg, {"Water": 8500.0, "Sucrose": 700.0, "Glucose": 250.0, "Fructose": 250.0,
                                            "Cellulose": 250.0, "Ash": 40.0, "Bromelain": 10.0})
    lav = WashingSplitter("P-101", "Lavado y fraccionamiento", "100")
    fr = lav.run(fruta, {
        "pulpa": ("S-101", "Pulpa", 0.55, {"Water": 0.84, "Sucrose": 0.08, "Glucose": 0.03, "Fructose": 0.03,
                                           "Cellulose": 0.015, "Ash": 0.004, "Bromelain": 0.001}),
        "cascara": ("S-102", "Cáscara", 0.30, {"Water": 0.82, "Sucrose": 0.04, "Glucose": 0.02, "Fructose": 0.02,
                                               "Cellulose": 0.095, "Ash": 0.004, "Bromelain": 0.001}),
        "corona": ("S-103", "Corona", 0.15, {"Water": 0.80, "Cellulose": 0.19, "Ash": 0.01}),
    })
    moli = Grinder("P-102", "Trituradora", "200", capacity_kg_h=2000.0)
    tri = moli.run(fr["pulpa"], "S-104", "Pulpa triturada")
    prensa = BeltFilterPress("P-103", "Prensa de banda", "200")
    jugo, torta = prensa.run(tri, "S-105", "Jugo", "S-106", "Torta")
    cen = DiskStackCentrifuge("P-104", "Centrífuga", "200")
    sob, lodo = cen.run(jugo, "S-107", "Sobrenadante", "S-108", "Lodo")
    mf = Microfiltration("P-105", "Microfiltración", "200", area_m2=20.0, flux_lmh=40.0, concentration_factor=10.0,
                         rejections={"Cellulose": 1.0, "Biomass": 1.0, "Pectin_HMW": 0.9, "Bromelain": 0.3})
    perm, ret = mf.run(sob, "S-109", "Permeado", "S-110", "Retenido")
    mez = BlendingTank("P-106", "Tanque de mezcla", "200", volume_m3=6.0)
    mosto = mez.run([perm], "S-111", "Mosto")

    hidrolisis = Reaction("Inversión", {"Sucrose": 342.2965, "Water": 18.0153},
                          {"Glucose": 180.1559, "Fructose": 180.1559}, "Sucrose", 1.0)
    ferm_g = Reaction("Fermentación glucosa", {"Glucose": 180.1559}, {"Ethanol": 92.1368, "CO2": 88.0191},
                      "Glucose", 0.95, delta_h_kj_per_mol_ref=-67.0)
    ferm_f = Reaction("Fermentación fructosa", {"Fructose": 180.1559}, {"Ethanol": 92.1368, "CO2": 88.0191},
                      "Fructose", 0.95, delta_h_kj_per_mol_ref=-67.0)
    acet = Reaction("Acetificación", {"Ethanol": 1.0, "O2": 1.0}, {"Acetic Acid": 1.0, "Water": 1.0}, "Ethanol",
                    0.92, basis="molar", delta_h_kj_per_mol_ref=-493.0, ref_component="Acetic Acid")

    f_est = BatchFermentor("P-201", "Fermentador (estequiométrico)", "200", vessel_volume_m3=10.0)
    vino, vent = f_est.run(mosto, [hidrolisis, ferm_g, ferm_f], "S-201", "Vino", "S-202", "Venteo")
    f_din = BatchFermentor("P-202", "Fermentador (dinámico)", "200", vessel_volume_m3=10.0, model_mode="dynamic")
    vino_d, vent_d = f_din.run(mosto, [hidrolisis, ferm_g, ferm_f], "S-203", "Vino dinámico", "S-204", "Venteo")
    filt = DeadEndFilter("P-203", "Filtro", "200")
    vino_f, resid = filt.run(vino, "S-205", "Vino filtrado", "S-206", "Residuo")
    emb = FillingLine("P-204", "Embotelladora", "200")
    bot = emb.run(vino_f, "S-207", "Vino embotellado")

    vino_base = vino_d.copy("S-301", "Vino base", section="300")
    ac = SubmergedAcetifier("P-301", "Acetificador", "300", vessel_volume_m3=10.0)
    vin, gas, aire = ac.run(vino_base, acet, "S-302", "Vinagre", "S-303", "Gases")

    ac_d = SubmergedAcetifier("P-302", "Acetificador (dinámico)", "300", vessel_volume_m3=10.0, model_mode="dynamic")
    vin_d, gas_d, aire_d = ac_d.run(vino_base.copy("S-304", "Vino base"), acet, "S-305", "Vinagre", "S-306", "Gases")
    mf_d = Microfiltration("P-107", "Microfiltración (dinámica)", "200", area_m2=20.0, flux_lmh=40.0,
                           concentration_factor=10.0, model_mode="dynamic",
                           rejections={"Cellulose": 1.0, "Biomass": 1.0, "Pectin_HMW": 0.9, "Bromelain": 0.3})
    mf_d.run(sob, "S-112", "Permeado", "S-113", "Retenido")
    uf_d = Ultrafiltration("P-402", "Ultrafiltración (dinámica)", "400", area_m2=10.0, flux_lmh=20.0,
                           concentration_factor=8.0, model_mode="dynamic",
                           rejections={"Bromelain": 0.95, "Pectin_HMW": 0.98, "Cellulose": 1.0})
    uf_d.run(perm, "S-403", "Permeado UF", "S-404", "Retenido UF")

    sec = BeltDryer("P-401", "Secador de banda", "500")
    harina, vap = sec.run(torta, "S-401", "Harina", "S-402", "Vapor")
    tornillo = CrownScrewPress("P-601", "Prensa de corona", "600")
    cake, pres = tornillo.run(fr["corona"], "S-601", "Corona prensada", "S-602", "Prensado")
    cal = BiomassBoiler("P-602", "Caldera de corona", "600")
    ceniza, humos = cal.run(cake, "S-603", "S-604")

    unidades = [lav, moli, prensa, cen, mf, mez, f_est, f_din, filt, emb, ac, ac_d, mf_d, uf_d, sec, tornillo, cal]
    out["unidades"] = {u.id: _unidad(u) for u in unidades}
    out["corrientes_sueltas"] = {s.id: _corriente(s) for s in (aire, ceniza, humos)}
    return json.loads(json.dumps(out, default=float))


if __name__ == "__main__":
    d = construir()
    if "--guardar" in sys.argv:
        os.makedirs(os.path.dirname(REF), exist_ok=True)
        json.dump(d, open(REF, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print("escrito", REF)
    else:
        print(json.dumps(d, indent=1, ensure_ascii=False)[:3000])
