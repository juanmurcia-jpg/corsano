"""Phase 7: the one-command regeneration lists only scripts that exist, in an order whose inputs come first, and
the retired files are gone from the tree."""
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_cada_paso_apunta_a_un_script_que_existe():
    from biopro_sim.informes.regenerar import PASOS
    assert len({p.id for p in PASOS}) == len(PASOS)
    for p in PASOS:
        assert os.path.exists(os.path.join(p.carpeta, p.orden[0])), p
    ids = [p.id for p in PASOS]
    assert ids.index("A-K") < ids.index("T") < ids.index("ver-ref") < ids.index("ver") < ids.index("fig-v15")
    assert ids.index("plano") < ids.index("plano-fig")


def test_la_lista_se_imprime():
    out = subprocess.run([sys.executable, "-m", "biopro_sim.informes.regenerar", "--lista"], cwd=RAIZ,
                         capture_output=True, text=True, check=True).stdout
    assert "run_v15_campaign.py" in out and "verificar.py" in out


def test_archivos_retirados():
    retirados = [f"pulido_v{v}.py" for v in range(8, 13)] + [f"figuras_v{v}.py" for v in (2, 3, 4)] + \
        ["comparativo_v8_v9.py", "comparativo_v9_v10.py", "comparativo_v10_v11.py", "comparativo_v11_v12.py"]
    for f in retirados:
        assert not os.path.exists(os.path.join(RAIZ, f)), f
    for d in ("io", "uncertainty"):
        assert not os.path.exists(os.path.join(RAIZ, "biopro_sim", d, "__init__.py")), d
    assert not os.path.exists(os.path.join(RAIZ, "biopro_sim", "evaluation", "tea.py"))
