# Versiones de la tesis en el repositorio

Inventario del 13 de diciembre de 2026. Hasta hoy convivían cinco juegos de cifras en tres archivos y tres ramas. Este archivo dice cuál es la versión vigente y qué es cada una de las demás.

## Versión vigente

| Archivo | Qué es |
|---|---|
| `respuesta_comite/Tesis_v3_Unificada_EN.docx` | Tesis v3, caso base sin Bag-in-Box sobre la superestructura reformulada. Es el original. |
| `respuesta_comite/Tesis_v3_Unificada_EN.md` | Copia en Markdown del Word, generada; no se edita a mano. |
| `respuesta_comite/Respuesta_al_Comite.md` | Respuesta al comité, actualizada a la v3. |
| `respuesta_comite/Respuesta_Revisor2_80_puntos.docx` | Respuesta a los 80 puntos del revisor 2. |
| `results/v15/cifras_v15.json` | Fuente de todas las cifras. |

**Cifras de cabecera:** 5 629,4 t/año de fruta y 0 t de hojas; VPN +3 436,3 MM COP; TIRM 11,82 %; P(VPN > 0) = 0,615; impuesto al vino 4 220,4 COP/botella; GWP neto +632,7 t CO₂e/año con la línea base corregida; VPN social 18 634,9 MM COP; 30 marcas ⟦PENDING⟧.

**Rama:** la cadena de PR en borrador, cada uno sobre el anterior: `reformulacion-superestructura` ← `alinear-cap5-cap6-caso-base` (#1) ← `corregir-impuesto-vino-ec334` (#2) ← `tornado-caso-base` (#3) ← `rehacer-h1-h4-caso-base` (#4) ← `alcance-acv-social-caso-base` (#5) ← `actualizar-respuesta-comite-v3` (#6) ← `correcciones-menores-editoriales` (observaciones menores y editoriales del jurado). Ninguna rama de la tesis está fusionada en `main`; `main` solo tiene archivos subidos de otros proyectos (coco, açaí, libros).

**Cómo se regenera** (desde `modelos_pina/`):

```
python3 v15_integracion/evolucionar_tesis_v3_completa.py   # Word desde Tesis_v2_actualizada.docx + cifras_v15.json; corre el Gate 4
python3 v15_integracion/exportar_md.py                      # .md desde el Word
python3 v15_integracion/verificar_respuesta_comite_v3.py    # cifras de la respuesta contra cifras_v15.json
```

`respuesta_comite/Tesis_v2_actualizada.docx` es la entrada del generador: no es una versión aparte de la tesis y no se debe borrar.

## Versiones anteriores

| # | Versión | Dónde | Cifras de cabecera | Estado |
|---|---|---|---|---|
| 1 | Tesis v2 y su respuesta al comité | `Tesis_v2_actualizada.docx` (todas las ramas de la cadena; viene de `modelos-corsano-pina`, `0086243`); respuesta v2 en el historial de `Respuesta_al_Comite.md` hasta `7e0b69c` | 1 276 t de fruta, 3 746 t de hojas; VPN 5 273 MM COP; TIRM 13,4 %; P = 0,78 | Reemplazada. El Word se conserva como entrada del generador; la v3 cita su diseño como «earlier design» |
| 2 | Tesis v3 del generador viejo | `Tesis_v3_Unificada_EN.md` en `reformulacion-superestructura` (`db6f032`), escrito por `v15_integracion/generar_tesis_v3_en.py` (borrado en el PR #6); título «...Dynamic Off-Grid Certification...» | VPN 33 883,9 MM COP; TIRM 21,13 %; P = 99,8 % | Obsoleta. Queda reemplazada al fusionar la cadena. Su generador se borró en el PR #6 para que no vuelva a sobrescribir la tesis |
| 3 | Tesis v3 reformulada, primera versión | `Tesis_v3_Unificada_EN.docx` en `reformulacion-superestructura` (`db6f032`) | FCI 21 036,2; VPN 1 889,4 MM COP; TIRM 11,02 %; P = 48,3 %; VPN social 30 356,3 | Reemplazada por la vigente (impuesto corregido con la Ec. 3.34 en el PR #2) |
| 4 | Tesis «v16» | rama `tesis-v3-unificada` (`9d3e0de`, 9 de diciembre de 2026), separada de la cadena desde `0ec9530`; añade `modelos_pina/v16_reformulado/` | Título «Market- and Policy-Governed...»; FCI 29 316,8; VPN +47 931,9 MM COP; TIRM 23,55 %; P = 100 %; VPN social 91 408,8 | Rama aparte, no fusionada. Sus cifras no coinciden con ninguna otra versión |
| 5 | Borrador v10 en español | `historico/Tesis_Bajo-Atrato_Biorrefineria_Pina_COMPLETA_Cap1-11a_REVISADA_rigor-v10.pdf` | Formulación con notas de revisión; sin resultados | Histórico |

## Otros documentos que siguen con el diseño anterior

| Archivo | Problema |
|---|---|
| `TEA_excel_v15/TEA_v15_Central_NoSpec.xlsx` | El Apéndice D lo cita como libro del caso base, pero se generó con el caso base anterior (VPN 1 889 MM COP; P(VPN > 0) = 0,5). Se regenera con el bloque K de `v15_integracion/run_v15_campaign.py`, que re-resuelve el caso base. |
| `superpro/Paquete_SuperPro_v12.docx` | Paquete SuperPro del diseño v12. Se queda en su sitio porque el Apéndice E de la tesis vigente lo cita como entregable. |
| `historico/Informe_Corsano_Moresi_TEA_pina_v12.docx` | Informe técnico v12 (movido a `historico/`). |

## Retiro (aprobado por el autor el 14 de diciembre de 2026)

Hecho en el PR #6:

- `v15_integracion/generar_tesis_v3_en.py` borrado (sigue en el historial de git).
- El PDF v10 y el informe técnico v12 movidos a `historico/`.

Pendiente:

- **Ramas `tesis-v3-unificada` (v16) y `modelos-corsano-pina`.** Copiadas el 14 de diciembre a `archivo/tesis-v3-unificada` (`9d3e0de`) y `archivo/modelos-corsano-pina` (`0086243`), en los mismos commits. El servidor no permitió borrar las originales desde aquí; se pueden borrar desde la página de ramas de GitHub.
- **`superpro/Paquete_SuperPro_v12.docx`.** No se movió: el Apéndice E de la tesis vigente lo cita como entregable.
- Después de fusionar la cadena de PR, cerrar las ramas intermedias (#1 a #6 y `correcciones-menores-editoriales`).
