"""Punto soportado del frente de H3: max margen − precio·GWP neto (suma ponderada), línea base corregida (M9).

Uso: python3 h3w_carbon.py <precio COP/t> <hint: mm|eps25|eps50|min> [tiempo_s]
El resultado queda en jobs/h3w_<precio>_<hint>.json (caché de run_marcas_pendientes._job)."""
import os, sys, json
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import run_marcas_pendientes as M
lam = float(sys.argv[1]); hn = sys.argv[2]; tl = float(sys.argv[3]) if len(sys.argv) > 3 else 1200.0
J = os.path.join(M.PIECES, "jobs")
if hn == "mm":
    hint = M._db()["U_hipotesis_caso_base"]["H3"]["front"][0]["design"]
else:
    src = {"eps25": "h3c_eps_25_h", "eps50": "h3c_eps_50_h", "min": "h3c_min_gwp"}[hn]
    hint = json.load(open(os.path.join(J, src + ".json")))["design"]
common = dict(allow_hp=True, allow_pinch=True, credit_fruit_cap_t=M.CRED_CAP, gwp_net_mode=True)
name, rec = M._job((f"h3w_{int(lam)}_{hn}", M.base_cfg(objective="carbon", carbon_price_cop_t=lam, **common), hint, tl))
