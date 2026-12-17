# Corridas auxiliares de run_marcas_pendientes.py

Completan las fases de `run_marcas_pendientes.py` cuando un solve no cerró. Todas usan `V15_MP_PIECES` (carpeta de piezas) y el caché de trabajos de esa carpeta.

- `gour100b.py`: re-resuelve el tope gourmet de 100 m³ partiendo del diseño de 250 m³ (1 800 s); la fila de 100 m³ de la pieza `gourmet` se reemplazó con este resultado.
- `kin_slow2.py`: re-resuelve el extremo lento de la banda cinética (1 500 s); reemplaza `rows.kin_slow.free` de la pieza `kin`.
- `h3c_scip.py`: corre la fase `h3c` con SCIP en los puntos ε (HiGHS no respetó el límite de tiempo en esos solves). Guardar la pieza que deja como `h3c_scip_raw.json`.
- `h3c_highs2.py <frac>`: reintenta un punto ε con HiGHS partiendo del diseño de máximo margen (900 s; correr con `timeout`).
- `h3c_assemble.py`: arma el frente final con el mejor candidato de cada punto ε (los de brecha > 5 % quedan como cotas, `loose_eps`; los sin solución útil, en `dropped_eps`) y recalcula las cotas de costo por tramo.

Después: `python3 run_marcas_pendientes.py merge`.
- `h3w_carbon.py <precio> <hint> [s]`: punto soportado del frente de H3 (máx. margen − precio·GWP neto, objetivo `carbon` de `milp_v15.py`). Se corrió a 100 000, 146 000, 250 000, 421 000, 450 000, 550 000, 650 000, 1 500 000, 3 000 000 y 5 000 000 COP/t (1 200 s, `timeout 1700`); todos cerraron a ≤ 0,50 % salvo 421 000 (5,5 %, no se usa).
- `h3w_assemble.py`: reemplaza los puntos ε intermedios de la pieza `h3c` por los puntos soportados (los ε quedan en `eps_superseded`), calcula las cotas por tramo y marca el tramo cuyo precio de pendiente devuelve uno de sus extremos (`nise_first_COP_t`).
