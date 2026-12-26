"""One command for the thesis figures (v15): the campaign steps in order, from the base case to the figures.

    python -m biopro_sim.informes.regenerar --lista        shows the steps and what each one writes
    python -m biopro_sim.informes.regenerar --comprobar    fast check, writes nothing: regression suite and base case
    python -m biopro_sim.informes.regenerar --todo         runs every step (hours of solver time; rewrites results/v15)
    python -m biopro_sim.informes.regenerar --desde T      runs from the step whose id is T to the end

Each step is a script of the repository run as its own process, with the arguments its usage line gives, from the
folder it expects; the order follows the sections of results/v15/cifras_v15.json (A to W) and then the outputs that
read them (independent verification, layout, MGA, figures). Run from modelos_pina/.

The free solves of the base case (block A and the re-solve in N) stop at a 0.5 % gap with a dispatch that can sit
slightly below the best one for the same design; pulir_caso_base.py runs after each of them and re-optimizes the
operation with the design fixed (SCIP, 0.1 % gap, as the tornado and the regression suite), keeping the free run's
dual bound. Two order constraints that are easy to break: run_revisor2_v4_campaign.py (N) re-solves the base case and rewrites
H_stage2_dynamic, so the outage sweep (apagon) runs after it; and the W phases that apply the exploratory scenario
keep that sweep, so they run after it too. Each W phase is its own process (see FASES_W). The U and W phases cache their pieces and solver jobs; each run of this
command gives them fresh folders (results/v15/_hyp_pieces/<start time>, results/v15/_mp_pieces/<start time>), so
nothing from an earlier run is reused. Their solver time limits are the ones the saved results record
(U_hipotesis_caso_base.meta.free_time_limit_s = 600 s; W h3c epsilon points 1,200 s), not the scripts' defaults.
"""
import argparse
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import List, Tuple

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # modelos_pina/
V15 = os.path.join(RAIZ, "v15_integracion")
VERIF = os.path.join(RAIZ, "verificacion_independiente")
PLANTA = os.path.join(V15, "distribucion_planta")
INICIO = time.strftime("%Y%m%d-%H%M%S")
PIEZAS_U = os.path.join(RAIZ, "results", "v15", "_hyp_pieces", INICIO)
PIEZAS_W = os.path.join(RAIZ, "results", "v15", "_mp_pieces", INICIO)


@dataclass(frozen=True)
class Paso:
    id: str
    carpeta: str
    orden: Tuple[str, ...]
    escribe: str
    entorno: Tuple[Tuple[str, str], ...] = ()


# One process per phase, so --desde can resume at a phase (each phase saves its own piece). run_marcas_pendientes.py
# spawns its workers: a pool forked after a HiGHS solve in the same process never returns from h.run().
FASES_W = [
    ("h3c", "W piece h3c (margin-GWP front, corrected baseline)"),
    ("explo", "W piece explo (exploratory scenario re-optimized)"),
    ("supply", "W piece supply (fruit-supply scale sweep)"),
    ("gourmet", "W piece gourmet (gourmet cap sweep)"),
    ("kin", "W piece kin (process-time band)"),
    ("post", "W piece post (base case post-processing)"),
    ("explo_post", "W piece explo_post (Stage 2, MC, social for the exploratory design)"),
    ("apply_explo", "cifras_v15.json A_core.central_v15, H, I, J, N5 with the exploratory design"),
    ("genset", "W piece post: genset capital"),
    ("bridge_explo", "W piece post: private-social bridge of the exploratory design"),
    ("merge", "cifras_v15.json W_marcas_pendientes"),
]

PASOS: List[Paso] = [
    Paso("A-K", V15, ("run_v15_campaign.py",), "cifras_v15.json A_core … K_excel_workbooks (base case, H1–H4, MC, Excel)"),
    Paso("pulir-A", V15, ("pulir_caso_base.py",), "cifras_v15.json A_core.central_no_spec (operation with the design fixed)"),
    Paso("R", V15, ("run_reformulacion_v15.py",), "cifras_v15.json R_reformulation"),
    Paso("M", V15, ("run_reviewer2_hardening.py",), "cifras_v15.json M_reviewer2_hardening"),
    Paso("N", V15, ("run_revisor2_v4_campaign.py",), "cifras_v15.json N_revisor2_v4_campaign"),
    Paso("pulir-N", V15, ("pulir_caso_base.py",), "cifras_v15.json A_core.central_no_spec (operation with the design fixed)"),
    Paso("L", V15, ("generar_paquetes_transferencia_v15.py",), "cifras_v15.json L_mga_social_summary, superpro_v15/"),
    Paso("T", V15, ("run_tornado_caso_base.py", "all"), "cifras_v15.json T_tornado_caso_base, Fig. tornado"),
    Paso("U", V15, ("run_hipotesis_caso_base.py", "all"), "cifras_v15.json U_hipotesis_caso_base",
         (("V15_HYP_S", "600"), ("V15_HYP_PIECES", PIEZAS_U))),
    Paso("V", V15, ("puente_social_acv.py",), "cifras_v15.json V_alcance_acv_social"),
    Paso("apagon", V15, ("run_barrido_apagon.py",), "cifras_v15.json H_stage2_dynamic.central_v15.anoxic_sweep"),
] + [
    Paso(f"W-{fase}", V15, ("run_marcas_pendientes.py", fase), escribe, (("V15_MP_PIECES", PIEZAS_W), ("V15_MP_EPS_S", "1200")))
    for fase, escribe in FASES_W
] + [
    Paso("ver-ref", VERIF, ("extraer_referencia.py",), "results/v15/referencia_modelo_principal.json"),
    Paso("ver", VERIF, ("verificar.py",), "results/v15/verificacion_independiente.json, VERIFICACION.md"),
    Paso("plano", PLANTA, ("layout_caso_base_spec.py", "../../results/v15/cifras_v15.json",
                            "../../results/v15/layout_caso_base.json"), "results/v15/layout_caso_base.json"),
    Paso("plano-fig", PLANTA, ("plano_caso_base.py", "../../results/v15/layout_caso_base.json", "salidas",
                                "tesis", "es", "en"), "distribucion_planta/salidas/, Fig. 5.2.0c"),
    Paso("mga", V15, ("generar_mga_caso_base.py",), "MGA Phase II workbook of the base case"),
    Paso("fig-v15", V15, ("generar_figuras_v15_en.py",), "figs/en/ v15 publication figures"),
    Paso("fig-marcas", V15, ("generar_figuras_marcas_en.py",), "figs/en/ figures 12–16"),
    Paso("fig-traza", V15, ("generar_fig_trazabilidad_en.py",), "figs/en/ traceability figure"),
]


def listar() -> None:
    for p in PASOS:
        print(f"{p.id:10s} {os.path.relpath(p.carpeta, RAIZ):32s} python {' '.join(p.orden)}\n{'':10s} -> {p.escribe}")


def comprobar() -> int:
    """Regression suite (base case, independent verification, layers) and the base case from its configuration."""
    r = subprocess.call([sys.executable, "-m", "pytest", "-q", "tests"], cwd=RAIZ)
    return r or subprocess.call([sys.executable, os.path.join("casos", "caso_base.py")], cwd=RAIZ)


def correr(desde: str = None) -> int:
    ids = [p.id for p in PASOS]
    i0 = ids.index(desde) if desde else 0
    for p in PASOS[i0:]:
        t = time.time()
        print(f"=== {p.id}: python {' '.join(p.orden)}", flush=True)
        r = subprocess.call([sys.executable] + list(p.orden), cwd=p.carpeta, env={**os.environ, **dict(p.entorno)})
        print(f"=== {p.id}: {'ok' if r == 0 else f'falló ({r})'} en {time.time() - t:,.0f} s", flush=True)
        if r:
            print(f"Para seguir desde aquí cuando esté corregido: --desde {p.id}")
            return r
    return comprobar()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--lista", action="store_true")
    g.add_argument("--comprobar", action="store_true")
    g.add_argument("--todo", action="store_true")
    g.add_argument("--desde", choices=[p.id for p in PASOS])
    a = ap.parse_args(argv)
    if a.lista:
        listar()
        return 0
    if a.comprobar:
        return comprobar()
    return correr(a.desde)


if __name__ == "__main__":
    sys.exit(main())
