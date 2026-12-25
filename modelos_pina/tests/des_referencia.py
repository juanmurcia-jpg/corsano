"""Scalar outputs of the peak-month discrete-event simulation for two dispatch configurations.

Usage:  python tests/des_referencia.py --guardar   (writes tests/referencia/des_mes_pico.json)
"""
import dataclasses
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
if RAIZ not in sys.path:
    sys.path.append(RAIZ)
REF = os.path.join(AQUI, "referencia", "des_mes_pico.json")


def _escalares(res):
    out = {}
    for f in dataclasses.fields(res):
        v = getattr(res, f.name)
        if isinstance(v, (int, float, str, bool)) and f.name != "config":
            out[f.name] = v
    return out


def construir(modulo="biopro_sim.operacion"):
    import importlib
    m = importlib.import_module(modulo)
    base = m.DispatchConfig(seed=2026)
    v64 = m.DispatchConfig(cip_skids=1, enable_load_shedding=True, stagger_s3_delay_h=5.2, defer_ptar_offpeak=True,
                           extraordinary_holiday_shift=True, bypass_bromelain=True, p404_resized_8m3=True,
                           boiler_enabled=False, enable_v64_specialties=True, defer_specialties_offpeak=True,
                           seed=2026)
    return {"base": _escalares(m.run_des_peak_month(base, total_fruit_may_t=640.0, horizon_days=30, warmup_days=7)),
            "v64": _escalares(m.run_des_peak_month(v64, total_fruit_may_t=640.0, horizon_days=30, warmup_days=7))}


if __name__ == "__main__":
    d = construir(sys.argv[2] if len(sys.argv) > 2 else "biopro_sim.operacion")
    if "--guardar" in sys.argv:
        json.dump(d, open(REF, "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)
        print("escrito", REF)
    print({k: (v["wine_produced_m3"], v["peak_power_kw"], v["peak_cooling_kw"]) for k, v in d.items()})
