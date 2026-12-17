"""Checks that the verification code does not import the main model. Only extraer_referencia.py may,
because its job is to read the main model's results for the comparison."""
import ast, os, unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
PROPIOS = {"base_de_diseno", "balances", "equipos", "costos_libro", "economia", "verificar"}
PERMITIDOS = {"json", "math", "os", "csv", "datetime", "unittest", "ast"}


class Independencia(unittest.TestCase):
    def test_sin_importar_el_modelo_principal(self):
        for f in sorted(os.listdir(AQUI)):
            if not f.endswith(".py") or f in ("extraer_referencia.py", "test_independencia.py"):
                continue
            arbol = ast.parse(open(os.path.join(AQUI, f)).read())
            for nodo in ast.walk(arbol):
                if isinstance(nodo, ast.Import):
                    nombres = [a.name.split(".")[0] for a in nodo.names]
                elif isinstance(nodo, ast.ImportFrom):
                    nombres = [(nodo.module or "").split(".")[0]]
                else:
                    continue
                for n in nombres:
                    self.assertIn(n, PROPIOS | PERMITIDOS, f"{f} importa {n}")

    def test_no_lee_resultados_salvo_la_referencia(self):
        for f in ("balances.py", "equipos.py", "costos_libro.py", "economia.py", "base_de_diseno.py"):
            txt = open(os.path.join(AQUI, f)).read()
            self.assertNotIn("cifras_v15", txt, f)
            self.assertNotIn("referencia_modelo_principal", txt, f)


if __name__ == "__main__":
    unittest.main()
