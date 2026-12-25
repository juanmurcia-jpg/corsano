"""
run_barrido_apagon.py — barrido de cortes de aireación con el modelo de 6 EDO (observación m10 del jurado)
=======================================================================================================
El conjunto de Etapa 2 (etapa2_dinamica_v15.py) solo corre cortes de 0, 5 y 45 s. Este script resuelve el
mismo modelo (biopro_sim/fenomenos/acetification_ode.py, parámetros por defecto, corte a las 8 h) para cortes
de 5 a 45 s en el acetificador del caso base (10 m³ nominales, 80 % de volumen útil) y escribe el resultado en
results/v15/cifras_v15.json bajo H_stage2_dynamic.central_v15.anoxic_sweep, con el umbral de corte que aún
deja ≥ 95 % de supervivencia. El texto de la tesis (2.5.6, 3.14, 5.12.4, 6.4.3 y WP6) toma de aquí el
objetivo de transferencia del ATS.

El módulo importa matplotlib de forma perezosa en otras partes del paquete; si no está instalado, basta con
poner en PYTHONPATH un paquete vacío llamado matplotlib (no se dibuja nada aquí).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, PARENT)      # biopro_sim lives in modelos_pina/ since v7
OUT_JSON = os.path.join(PARENT, "results", "v15", "cifras_v15.json")

from biopro_sim.fenomenos.acetification_ode import solve_acetification_ode  # noqa: E402

CUTS_S = (5, 10, 15, 20, 25, 30, 35, 45)
SURVIVAL_TARGET_PCT = 95.0


def main():
    with open(OUT_JSON, encoding="utf-8") as fh:
        db = json.load(fh)
    c = db["H_stage2_dynamic"]["central_v15"]
    v_work = 0.80 * float(c["acetifier_nom_m3"])
    rows = []
    for s in CUTS_S:
        r = solve_acetification_ode(working_volume_m3=v_work, outage_duration_s=float(s), outage_start_h=8.0)
        rows.append(dict(cut_s=s, survival_pct=round(float(r.survival_pct_post_outage), 2),
                         completed_48h=bool(r.completed), batch_h=round(float(r.duration_h), 2),
                         min_O_mgL=round(float(r.min_O_mgL), 4)))
        print(rows[-1], flush=True)
    ok = [r["cut_s"] for r in rows if r["survival_pct"] >= SURVIVAL_TARGET_PCT and r["completed_48h"]]
    c["anoxic_sweep"] = dict(
        model="6-ODE acetification (Xv, Xd, E, A, O, V), default parameters, cut at 8 h",
        working_volume_m3=round(v_work, 2), survival_target_pct=SURVIVAL_TARGET_PCT,
        max_cut_meeting_target_s=max(ok) if ok else None, rows=rows)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(db, fh, ensure_ascii=False, indent=2)
    print(f"anoxic_sweep -> {OUT_JSON}: ATS target <= {c['anoxic_sweep']['max_cut_meeting_target_s']} s")


if __name__ == "__main__":
    main()
