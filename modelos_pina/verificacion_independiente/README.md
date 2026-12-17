# Verificación independiente del caso base

Recálculo del caso base de la tesis (caso `A_core.central_no_spec` de `results/v15/cifras_v15.json`) en código
aparte del modelo principal. Reemplaza la verificación con SuperPro Designer que la tesis tenía pendiente
(marca ⟦PENDING⟧ #9). Es una comprobación cruzada propia sobre la misma base de diseño, no un simulador comercial.

## Qué recalcula

| Archivo | Qué hace |
|---|---|
| `base_de_diseno.py` | Lee `datos/parametros.csv` con su propio lector y fija lo que la tesis decidió (fruta comprada, capacidades elegidas, botellas, vinagre) y los supuestos tecnológicos. |
| `balances.py` | Balances de masa por fracción, densidad del jugo desde el Brix, estequiometría de fermentación y acetificación con calores de formación, secado, poder calorífico de la corona y electricidad por servicio con consumos de literatura. |
| `equipos.py` | Carga de cada equipo en el mes pico frente a su capacidad, y costo de compra con correlaciones de Turton, Towler y Seider. |
| `costos_libro.py` | Correlaciones de costo (datos de `openpytea` 3.2.3: Turton 2018, Towler 2022, Seider 2017), CEPCI, factor de acero inoxidable. |
| `economia.py` | Impuesto al vino (Ley 1816, arts. 19-20), nómina, costos variables y fijos, y flujo de caja descontado con dos convenciones de tiempo. |
| `verificar.py` | Corre todo, compara con la tesis y escribe `results/v15/verificacion_independiente.json` y `VERIFICACION.md`. |
| `extraer_referencia.py` | Único archivo que importa el modelo principal: lee sus cifras y el costo de compra por partida a `results/v15/referencia_modelo_principal.json`. |
| `test_independencia.py` | Comprueba que ningún otro archivo importa el modelo principal ni lee sus resultados. |

## Cómo se corre (desde `modelos_pina/`)

```
python3 verificacion_independiente/extraer_referencia.py      # solo si cambia el caso base
python3 verificacion_independiente/verificar.py
python3 -m unittest discover -s verificacion_independiente -p "test_*.py"
```

## Límites

Usa la misma base de diseño que la tesis: los precios, la fruta comprada, las capacidades elegidas y los
rendimientos medidos por el autor (fermentación en 12,5 h, bromelaína) se repiten, no se verifican. Las
correlaciones de costo de libro están ajustadas a equipo químico industrial y a estas tallas no sirven para
confirmar el costo partida por partida; se usan como banda. El resultado está en `VERIFICACION.md`.
