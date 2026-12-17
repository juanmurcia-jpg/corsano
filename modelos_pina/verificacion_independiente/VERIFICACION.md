# Verificación independiente del caso base

Generado por `verificar.py` el 2026-12-17. Cifras de la tesis: `results/v15/cifras_v15.json` (caso `A_core.central_no_spec`), leídas a través de `referencia_modelo_principal.json`.

Qué es: un recálculo propio, en código aparte, sobre la misma base de diseño (registro de parámetros, capacidades elegidas y precios). No es un simulador comercial: no trae propiedades termodinámicas ni modelos de equipo de un tercero, y las cantidades y precios que la tesis toma como supuesto se repiten aquí, no se verifican.

## 1. Balances de masa y energía

| Variable | Independiente | Tesis | Diferencia | Tolerancia |
|---|---:|---:|---:|---:|
| Mosto (m3/año) | 1 690,2 | 1 704,9 | -0,9 % | ±3 % |
| Vino total (m3/año) | 1 639,5 | 1 653,8 | -0,9 % | ±3 % |
| Vino a vinagre (m3/año) | 1 270,8 | 1 285,1 | -1,1 % | ±3 % |
| Ácido acético (kg/año) | 150 000,0 | 150 000,0 | +0,0 % | ±3 % |
| Jugo de cáscara a vinagre (t/año) | 976,1 | 976,1 | -0,0 % | ±3 % |
| Harina (t/año) | 162,0 | 161,9 | +0,0 % | ±3 % |
| Bromelaína (kg/año) | 4 786,8 | 4 786,8 | -0,0 % | ±3 % |
| Corona a caldera (t/año) | 844,4 | 844,4 | -0,0 % | ±3 % |
| Panela (t/año) | 12,2 | 4,9 | +147,9 % | ±3 % (fuera) |
| Agua evaporada en secador (t/año) | 788,9 | 788,4 | +0,1 % | ±3 % |
| Demanda de calor (GJ/año) | 3 585,7 | 2 746,7 | +30,5 % | ±15 % (fuera) |
| Calor de la caldera de corona (GJ/año) | 1 676,9 | 1 717,1 | -2,3 % | ±15 % |
| GLP (GJ/año) | 1 908,8 | 1 029,6 | +85,4 % | ±15 % (fuera) |
| Demanda de calor, secador al 76 % (GJ/año) | 2 866,3 | 2 746,7 | +4,4 % | ±15 % |
| Electricidad (MWh/año) | 365,6 | 425,4 | -14,1 % | ±25 % |

Las tres diferencias fuera de tolerancia tienen causa conocida:

- **Panela.** La tesis acredita al vinagre todo el azúcar del jugo de cáscara y cobra como químico la pérdida de 4 % de azúcar en la precipitación de bromelaína (unos 75 MM COP/año). El balance físico pone esa pérdida como panela adicional (unos 25 MM COP/año). La tesis queda del lado conservador.
- **Demanda de calor y GLP.** La tesis usa 3,2 MJ por kg de agua evaporada en el secador, que equivale a un 76 % de eficiencia térmica; aquí se toma 60 %, típico de un secador de banda con aire caliente. Con 76 % la demanda queda a +4 %. La diferencia de GLP cuesta unos 140 MM COP/año de calor, que el ahorro de electricidad compensa en parte.

## 2. Dimensionamiento (mes pico)

| Unidad | Carga / capacidad | Nota |
|---|---:|---|
| Frente | 91 % | t/h fruit, May.  |
| Prensa | 68 % | t/h pulp + peel, May. pulp and peel share the press in campaigns |
| Clarificación | 67 % | m3/h juice, May.  |
| Bodega | 100 % | fermenters of 10 m3. 15.0 h per batch; one tank always filling |
| Bodega cáscara | 100 % | fermenters of 10 m3.  |
| Embotelladora | 31 % | bottles/h, year average.  |
| Acetificador | 100 % | kg acetic acid/day, 31-day month. productivity 50 kg/(m3 d) at 90% availability |
| Secador | 100 % | t water/yr. peel cake first; float and lees fill the remaining capacity |
| Tanques vino | 91 % | m3, 90-day ageing of bottled wine.  |
| Tanques vinagre | 82 % | m3, 30-day vinegar buffer.  |
| Enzima cáscara | 81 % | t peel juice/yr.  |

## 3. Costo de compra de equipos (MM COP)

| Componente | Modelo principal | Turton / Seider | Towler | Clase |
|---|---:|---:|---:|---|
| Prensa: prensa_banda | 259,4 | 1 257,9 | 1 257,9 | dentro del rango del libro |
| Prensa: trituradora | 51,9 | 64,6 | 64,6 | dentro del rango del libro |
| Prensa: macerador_camisa | 90,9 | 227,4 | 1 067,5 | dentro del rango del libro |
| Bodega: fermentadores_2x10 | 96,4 | 261,3 | 1 136,8 | dentro del rango del libro |
| Bodega: chiller | 123,5 | 714,5 | 714,5 | extrapolada bajo el rango |
| Bodega: centrifuga_discos | 247,4 | 1 794,4 | 1 794,4 | extrapolada bajo el rango |
| Bodega: propagador | 34,6 | 101,8 | 690,2 | dentro del rango del libro |
| Secador: secador_banda | 410,8 | 960,6 | 911,5 | extrapolada bajo el rango |
| Secador: quemador | 136,9 | 49,7 | 49,7 | extrapolada bajo el rango |
| Almacén de mosto: tanque_pulmon | 57,1 | 130,7 | 568,4 | dentro del rango del libro |
| Bodega cáscara: fermentadores_2x10 | 96,4 | 261,3 | 1 136,8 | dentro del rango del libro |
| Bodega cáscara: chiller | 123,5 | 714,5 | 714,5 | extrapolada bajo el rango |
| Acetificador: acetador | 1 147,0 | 500,6 | 2 295,0 | dentro del rango del libro |
| Acetificador: chiller | 171,6 | 973,6 | 973,6 | dentro del rango del libro |
| Caldera de corona: caldera | 178,0 | 50,3 | 50,3 | extrapolada bajo el rango |
| Tanques vino: tanque_guarda | 242,6 | 497,9 | 845,4 | dentro del rango del libro |
| Tanques vinagre: tanque_guarda | 643,4 | 655,0 | 1 245,9 | dentro del rango del libro |
| Enzima cáscara: precipitacion_carragenina | 316,8 | 307,7 | 1 377,7 | dentro del rango del libro |
| Enzima cáscara: secado_aspersion | 514,9 | 335,7 | 335,7 | extrapolada bajo el rango |

Total del modelo principal 6 700,5; de ese total 1 757,4 no tiene correlación de libro. Con Turton/Seider donde la talla está en rango y el valor del modelo principal en lo demás: 8 732,2; con Towler: 16 152,1.

## 4. Flujo de caja (MM COP)

| # | Escenario | VPN, convención de la tesis | TIRM | VPN, construcción de 2 años | FCI |
|---|---|---:|---:|---:|---:|
| 0 | Cantidades, compras y Lang de la tesis; aritmética propia | 3 446,7 | 11,83 % | 856,5 | 21 036,2 |
| 1 | Balances, electricidad y GLP propios (secador al 60 %), panela física sin doble cargo | 3 423,9 | 11,81 % | 836,7 | 21 036,2 |
| 2 | 1 + acetificador a 40 kg/(m3 d), extremo bajo del rango 40-60 que cita la tesis (Emde 2017; Bekatorou 2019) | 2 536,8 | 11,32 % | -15,8 | 21 856,1 |
| 3 | 2 + fermentación de 72 h (bodega con más tanques) | 2 373,0 | 11,23 % | -173,2 | 22 007,4 |
| 4 | 3 + compras con Turton/Seider donde la talla está en rango | -4 537,3 | 7,97 % | -6 814,0 | 28 386,1 |
| 5 | 4 + Lang 3,63 (planta sólido-fluido, Lang 1948) | -9 394,4 | 6,13 % | -11 483,8 | 32 821,0 |
| 6 | 3 + compras con Towler donde la talla está en rango y Lang 3,63 (extremo alto) | -46 958,6 | -6,43 % | -47 863,1 | 59 755,1 |

Tesis: VPN 3 436,3 MM COP, TIRM 11,82 %. En el escenario 3 el VPN llega a cero con las compras multiplicadas por 1,10.

La convención de la tesis (plantilla de Burk) gasta 30 % del capital en el año 0 y 70 % en el año 1, cuando la planta ya opera al 50 %. La columna de construcción de 2 años sigue a Peters, Timmerhaus y West: sin producción durante la obra y diez años de operación después. Las dos son defendibles para una planta pequeña; la diferencia, unos 2 600 MM COP, es el valor de adelantar un año los ingresos.

## 5. Qué confirma y qué no

- Confirma los balances de masa y los productos (±1 %), el calor de la caldera de corona, el consumo eléctrico dentro de ±25 %, la aritmética fiscal del vino (Ley 1816) y el flujo de caja: con las mismas cantidades, compras y convenciones el VPN sale igual a 0,3 %.
- Confirma que el VPN sigue positivo con los balances propios (escenario 1) y con el acetificador y la bodega dimensionados con supuestos más lentos (escenarios 2 y 3).
- No confirma el costo de compra partida por partida. Las correlaciones de libro están ajustadas a equipo químico industrial: a estas tallas la razón libro / modelo va de 0,3 a 7 según la partida, y equipos como un enfriador de 50 kW o una prensa de 2 t/h quedan fuera de lo que esas correlaciones representan. Donde la talla cae en su rango, Turton y Seider ponen la compra 30 % por encima de las cotizaciones de la tesis, en el borde superior de la clase de estudio (±30 %) que la tesis declara; con ese costo el VPN es negativo, como ya muestra el tornado de la tesis para +30 % de capital.
- No verifica las cantidades y precios que la tesis toma como supuesto (marcados [S]): fruta, precios de venta, demanda de vinagre y el rendimiento de bromelaína. Eso lo hace el trabajo de campo (WP1-WP8).
