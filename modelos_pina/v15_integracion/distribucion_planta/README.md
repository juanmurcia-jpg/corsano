# Distribución en planta del caso base primario (Figura 5.2.0c)

Distribución conceptual a escala del caso base primario (A_core.central_no_spec de `results/v15/cifras_v15.json`): 5 629 t/año de fruta; vino embotellado, vinagre a granel, harina de cáscara y bromelaína cruda; corona a caldera; sin línea de jugo ni vinagre de hoja. Reemplaza, para el caso base, el layout dibujado a mano del diseño anterior (`layout_dibujo.py`, Figura 5.5).

## Archivos
Desde la v7 del paquete, la especificación y el plano viven en `biopro_sim/cad/` (`especificacion.py`, `plano.py`, más `huellas.py` con las huellas por equipo y las métricas del lote); los dos scripts de esta carpeta quedan como entrada de línea de comandos y la escena 3D sigue aquí porque corre dentro de Blender.

- `layout_caso_base_spec.py` → `results/v15/layout_caso_base.json`: lote de 74 × 46 m, 14 zonas, 150 elementos y flujos de material. Cada elemento lleva su fuente: `T5.1.0a` (tamaño de la tesis), `TEA` (hoja de costos), `INV#15` (grupo electrógeno ~105 kWe), `5.12.4` o `S` (supuesto).
- `plano_caso_base.py`: plano 2D. `tesis` → `figs/en/fig_v15_17_base_layout.png` (Figura 5.2.0c); `es`/`en` → versiones apaisadas con criterios y áreas en `salidas/`.
- `blender_planta_caso_base.py`: maqueta 3D estática desde el mismo JSON (`salidas/render_caso_base_planta.png`, `salidas/render_caso_base_3_4.png`). No modela la operación.

```
python3 layout_caso_base_spec.py ../../results/v15/cifras_v15.json ../../results/v15/layout_caso_base.json
python3 plano_caso_base.py ../../results/v15/layout_caso_base.json salidas tesis es en   # luego copiar fig_v15_17_base_layout.png a figs/en/
python3 blender_planta_caso_base.py ../../results/v15/layout_caso_base.json salidas --samples 24   # requiere bpy
```

## Supuestos [S]
- Huellas de equipo, separaciones, vías, oficinas y parqueadero.
- Tanques con H = 1,5 D (vinagre 1,2 D); guarda por la regla de tanques del modelo: vino 1 × 100 m³, vinagre 2 × 160 m³.
- Recepción para 1 día pico (20,5 t/día en canastillas); producto terminado para 1 mes.
- Humedal de ~106 m²: dimensionar con la DQO medida (WP8).
- Separación del GLP ≥ 7,6 m (NFPA 58): verificar con la norma colombiana y el proveedor.
- Orientación y viento dominante sin datos de sitio: el plano de sitio requiere la ingeniería de detalle (WP8).
