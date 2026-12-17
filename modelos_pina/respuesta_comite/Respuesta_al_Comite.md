# Respuesta al Comité Evaluador (versión v3)

**Tesis:** *Designing for the Absent Grid: Market-Governed Simultaneous Synthesis, Sizing, and Operation of an Off-Grid Whole-Plant Pineapple Biorefinery in Bajo Atrato, Chocó* (versión v3 unificada).
**Informe respondido:** «Informe de evaluación doctoral», Comité de Ingeniería Química y PSE. Veredicto: *Aprobado con cambios mayores*.
**Versión de la tesis que se responde:** `respuesta_comite/Tesis_v3_Unificada_EN.docx` y su copia `Tesis_v3_Unificada_EN.md`, generadas por `v15_integracion/evolucionar_tesis_v3_completa.py` y `v15_integracion/exportar_md.py`. Es la única versión vigente (ver `respuesta_comite/VERSIONES.md`).

**Base de cálculo.** Cada cifra de esta respuesta sale de `results/v15/cifras_v15.json`. El script `v15_integracion/verificar_respuesta_comite_v3.py` comprueba las cifras de las tablas 0.1 y 1 contra ese archivo. Las secciones citadas son las de la tesis v3.

**Respuesta anterior.** La respuesta a la tesis v2 (rediseño con vinagre de jugo de hoja, VPN 5 273 MM COP) queda en el historial de git: es la versión de este archivo en el commit `7e0b69c` y anteriores. Sus cifras ya no describen la tesis; la v3 las conserva solo como «diseño anterior» de comparación.

**Cómo leer el estado.** *Atendida*: el cambio está en la tesis v3 y sus cifras salen de una corrida. *En parte*: el cambio está, pero quedan resultados por rehacer, listados en la sección 3. *Pendiente*: no se ha hecho.

---

## 0. Nota para la gestión

### 0.1 Qué cambió de la v2 a la v3

Después del informe se reformuló la superestructura (Sección 5.12.2):

- el vinagre de jugo de hoja se retiró, porque no existe como producto de mercado; las hojas solo pueden entrar como combustible sólido;
- el ácido cítrico y la goma xantana del jugo de cáscara, y la bromelina cruda con el polvo nutracéutico del corazón, quedan como opciones que decide el optimizador;
- se añadió un gasificador con cogeneración para bagazo y hojas, con venta de electricidad solo si hay comprador;
- el almacenamiento (90 días de vino, 30 días de vinagre) pasó a ser variable del MILP (Sección 3.14);
- el impuesto al vino sigue el álgebra de la Ley 1816 (Ec. 3.34): la base gravable no incluye el propio impuesto;
- el caso base es sin Bag-in-Box: vino embotellado; el Bag-in-Box queda como sensibilidad de empaque.

El nuevo óptimo (Tablas 5.1.0a y 5.1.0b) compra casi toda la fruta disponible y no usa hojas:

| Cifra | Respuesta v2 (diseño anterior) | Tesis v3 (caso base) |
|---|---|---|
| Fruta procesada | 1 276 t/año | 5 629,4 t/año (91,6 % de la oferta regional de 6 146 t) |
| Hojas procesadas | 3 746 t/año | 0 t/año |
| Productos | vino, vinagre de jugo de hoja con panela | 491 582 botellas de vino, 3 000 m³ de vinagre a granel, 161,9 t de harina de cáscara, 4 786,8 kg de bromelina |
| Margen del MILP | 3 164 MM COP/año | 2 733,2 MM COP/año (cota dual 2 746,9; brecha 0,50 %) |
| Capital fijo (FCI) | — | 21 036,2 MM COP |
| VPN | 5 273 MM COP | 3 436,3 MM COP |
| TIRM | 13,4 % | 11,82 % |
| P(VPN > 0), Monte Carlo | 0,78 | 0,615 |
| Impuesto al vino por botella | 5 065 COP (cálculo anterior) | 4 220,4 COP (Ec. 3.34) |
| GWP neto frente al sitio sin planta | +339 t CO₂e/año | +632,7 t CO₂e/año (línea base corregida) |
| VPN social (MGA del DNP, tasa social 9 %) | — | 18 634,9 MM COP (impuesto como costo) |

El diseño anterior, re-evaluado con el modelo actual, da VPN +5 545,0 MM COP con 1 255 t de fruta y 4 026,3 t de hojas (escenario R1 de la Tabla 5.12.2). La tesis lo presenta como comparación, no como caso base, porque depende de un producto que no tiene mercado.

### 0.2 Afirmaciones de la respuesta v2 que se retiran

- **Diseño de GWP neto cero a 83 MM COP/año.** Con la línea base corregida el caso base emite más que el sitio sin planta en todas las variantes probadas (Sección 5.6.0). La neutralidad ya no se afirma. La Sección 5.9.4 conserva el diseño de neto cero solo como «earlier design».
- **Frontera de H4 en ≈ 890 000 botellas.** Era del diseño anterior. La frontera vigente es el mapa de 16 celdas de la Tabla 5.12.5.
- **Brecha MILP–TEA de 514 MM COP/año y 930 MM COP de almacenamiento fuera del MILP.** El almacenamiento ahora lo dimensiona el MILP y las dos contabilidades cierran (Sección 3.14).
- **Planta solo de vinagre con VPN 1 393 MM COP bajo choque fiscal.** Bajo los regímenes de choque el caso base re-optimizado tiene VPN negativo (Tabla 5.12.3).

### 0.3 Lo que sigue pendiente

La lista completa está en la sección 3. Lo principal:

- 1 resultado marcado ⟦PENDING⟧ en la tesis, de los 30 que había: la verificación SuperPro del caso base. Los puntos intermedios del frente margen–GWP (H3) se calcularon como puntos soportados con un precio de carbono (brechas ≤ 0,50 %); el frente entre ellos queda acotado, no localizado. Las otras 29 marcas se cerraron con corridas y con la distribución en planta conceptual del caso base (Figura 5.2.0c, con huellas y separaciones supuestas); el inventario ordenado está en `respuesta_comite/INVENTARIO_PENDING.md`;
- las tarifas ad valorem del Decreto 1474 y del proyecto de ley de 2026 (30 % y 35 %), que la Sección 4.1.6 aún atribuye al comité;
- el libro Excel del caso base del Apéndice D y el paquete SuperPro, que siguen con el diseño anterior;
- trece citas secundarias («cited by …»).

---

## 1. Matriz de respuesta, punto por punto

| # | Crítica del informe | Qué hizo la v3 | Cifras vigentes | Dónde | Estado |
|---|---|---|---|---|---|
| 1 | §3.1 / P0-1: H4 se probó en margen y se anunció en VPN | H4 se juzga en VPN del TEA sobre el caso base, con mapa de demanda y regímenes fiscales | VPN > 0 en 11 de 16 celdas; amplitud por demanda 29 712 MM COP, por impuesto 6 161, por tecnología ≤ 84 | 5.12.5 (Tabla 5.12.5), 5.10.0 | Atendida |
| 2 | §3.2 / P0-2: etanol del jugo de hoja con relación etanol–azúcar 0,82 > 0,511 | Se retiró el vinagre de jugo de hoja; el caso base no usa hojas. El rendimiento corregido (20,7 kg/t; rango 6,5–20,7) queda solo para escenarios exploratorios | Hojas en el caso base: 0 t/año. Escenario R1 con vinagre de hoja: VPN +5 545,0 | 2.2.5 (Tabla 2.v15.1), 3.11, 5.12.2 | Atendida |
| 3 | §3.3 / P0-3: régimen fiscal sin escenario | Impuesto con el álgebra de la Ley 1816 (Ec. 3.34) y cinco regímenes re-resueltos con MILP y TEA | 4 220,4 COP/botella; VPN +3 436,3 con la ley vigente; −2 725,0 a −2 428,4 bajo los cuatro choques | 3.14, 4.1.6, 5.12.3 (Tabla 5.12.3) | En parte |
| 4 | §3.4 / P1-9: línea base de un solo factor; neutralidad con crédito de fruta | Línea base corregida: solo la fruta de rechazo se descompone en campo; sensibilidad al factor; se retira la neutralidad | GWP neto +632,7 t CO₂e/año (rechazo 25 %); +516,0 (35 %); +924,5 sin crédito; antes −144,5 | 4.2.5, 5.6.0, 5.12.5 | En parte |
| 5 | §3.5 / P1-7: brechas no propagadas; WS < RP; cota de M1 importada | Caso base con cota dual propia; H1–H4 y el programa bietapa re-resueltos sobre el caso base con cotas | Brecha 0,50 %; VSS ≥ 4,56 y EVPI ≤ 309,74 MM COP/año; EEV ≤ RP ≤ WS | 5.1.0, 5.9.0, 5.12.5, 5.12.6 (Tabla 5.12.9a) | En parte |
| 6 | P0-4: inconsistencias de edición | Tablas canónicas del caso base; capítulos 5 y 6 y resúmenes con las mismas cifras; el .md se regenera desde el Word | Tablas 5.1.0a y 5.1.0b; tanques de 100 m³ de vino y 300 m³ de vinagre dentro del MILP | 5.1.0, 3.14, Apéndice F.2 | En parte |
| 7 | P0-5: referencias marcadas | Lista de referencias verificada con DOI; entradas antes marcadas completadas | 196 entradas en `referencias_v15_verificadas.txt`; quedan 13 citas secundarias | Referencias | En parte |

### 1.1 Crítica 1 (§3.1 / P0-1): H4 en margen, anunciada en VPN

**Qué cambió.** La v3 juzga H4 por el VPN del TEA, re-resolviendo el caso base en cada celda de un mapa de demanda de 4 × 4 (Tabla 5.12.5).

- El VPN es positivo en 11 de las 16 celdas.
- Entre celdas, la demanda mueve el VPN en 29 712 MM COP y el régimen fiscal en 6 161 MM COP. La tecnología lo mueve como mucho 84 MM COP.
- La brecha máxima de las corridas es 0,5 %, menor que cualquiera de esas diferencias.

**Veredicto en la tesis (Tabla 5.10.0).** Respaldada a precios centrales. Con supuestos tecnológicos favorables la comparación no se resuelve.

**Umbrales que pidió la revisión tipo jurado (Sección 5.12.1, tornado del caso base).** El caso base deja de ser rentable con fruta por encima de 565 COP/kg o flete del vinagre por encima de 315 COP/L. Con fruta a 1 100 COP/kg el óptimo re-resuelto tiene VPN −9 688 MM COP; con flete de 900 COP/L, −6 458 MM COP.

### 1.2 Crítica 2 (§3.2 / P0-2): etanol del jugo de hoja

**Qué cambió.** La crítica era sobre la ruta que convertía jugo de hoja en vinagre. Esa ruta se retiró de la superestructura porque el producto no tiene mercado. En el caso base las hojas no entran (0 t/año).

**Lo que se conserva.**
- El rendimiento corregido de la respuesta v2 (20,7 kg/t, rango 6,5–20,7 kg/t) queda en la Sección 2.2.5. La Tabla 2.v15.1 lo marca como «exploratory only».
- La prueba estequiométrica sigue en el protocolo de verificación (Sección 3.11): ninguna corrida puede dar más etanol que 0,511 g por g de azúcar.
- El escenario R1 de la Tabla 5.12.2 restituye el vinagre de hoja para medir cuánto vale la ruta retirada: VPN +5 545,0 MM COP contra +3 436,3 del caso base.

### 1.3 Crítica 3 (§3.3 / P0-3): régimen fiscal

**Qué cambió.**
- **Álgebra del impuesto.** La Ec. 3.34 sigue los arts. 19 y 20 de la Ley 1816 de 2016: componente específico de 243 COP por grado en 750 cm³ y ad valorem de 20 % sobre una base que no incluye el propio impuesto. El impuesto por botella baja de 5 065 a 4 220,4 COP.
- **Régimen vigente.** El Decreto Legislativo 1474 de 2025 fue declarado inexequible (Sentencia C-079 de 2026, 15 de abril de 2026). Rige la Ley 1816.
- **Cinco regímenes re-resueltos con MILP y TEA (Tabla 5.12.3):**

| Régimen | Impuesto por botella (COP) | VPN del caso base re-optimizado (MM COP) |
|---|---|---|
| Ley 1816 vigente | 4 220 | +3 436,3 |
| Componente específico ×3 | 7 582 | −2 725,0 |
| Tarifas del Decreto 1474, IVA 5 % | 8 305 | −2 428,4 (la planta deja de hacer vino) |
| Tarifas del Decreto 1474, IVA 19 % | 7 891 | −2 430,1 |
| Proyecto de ley 2026 | 8 097 | −2 428,4 |

El caso base es viable solo con el régimen vigente. La tesis lo trata como riesgo del proyecto (Sección 4.1.6).

**Qué falta.**
- La Sección 4.1.6 aún dice «According to the evaluation committee» para las tarifas de 750 COP/grado, 30 % y 35 %, y luego afirma que se verificaron directamente. Los 750 COP/grado están confirmados en una fuente secundaria oficial (Decreto 0041 de 2026 de San Andrés, que cita el art. 15 del Decreto 1474); las tarifas ad valorem de 30 % y 35 % no se han verificado contra el texto del decreto ni del proyecto. Hay que verificarlas y corregir la frase.
- Las columnas exploratorias de la Tabla 5.12.3 se calcularon con el impuesto anterior.
- Prórroga ZOMAC (Sección 6.4.2): extender el régimen reducido a 2030–2033 sube el VPN del caso base de 3 438,3 a 4 966,4 MM COP y la TIRM de 11,82 % a 12,55 %. La tarifa ZOMAC de 25 % de la tarifa general para empresa mediana extendida a 2033 es un supuesto [S] tomado del proyecto de ley 435 de 2025.

### 1.4 Crítica 4 (§3.4 / P1-9): línea base del ACV

**Qué cambió.** La línea base «sin planta» ahora solo descuenta la fruta de rechazo que se pudre en el campo, no toda la fruta comprada (Sección 4.2.5). Con eso el caso base emite más que el sitio sin planta:

| Variante | GWP neto (t CO₂e/año) |
|---|---|
| Línea base anterior (crédito por toda la fruta) | −144,5 |
| Corregida, rechazo 25 % | +632,7 |
| Corregida, rechazo 35 % | +516,0 |
| Sin crédito de fruta | +924,5 |
| Factor de descomposición 90 / 190 / 290 kg CO₂e/t | +716,3 / +632,8 / +549,2 |
| Rechazo quemado (115 kg CO₂e/t) | +695,5 |

La afirmación de neutralidad se retira para el caso base.

**H3 (frente margen–GWP).** El frente se re-optimizó con la línea base corregida (crédito solo para las 1 536,5 t de fruta de rechazo; Tabla 5.9.0a y Figura 5.9.0). Va de +633 t CO₂e/año en el óptimo económico (brecha 0,50 %) a −5 346 t en el diseño de mínimo GWP (brecha 0,012 %, VPN −57 910 MM COP). Los solves ε intermedios no cerraron (brechas de 18,9 % y 33,9 %), así que los puntos intermedios se calcularon maximizando el margen menos un precio de carbono por el GWP neto: cada solución es un punto soportado del frente y todas cerraron con brecha ≤ 0,50 %. Hasta 146 000 COP/t el óptimo económico no se mueve. El primer tramo abate 167 t CO₂e/año (de +633 a +466 t) agregando una extractora de hojas de 2 t/h y el módulo de bromelina de corazón; con las cotas duales cuesta entre 68 945 y 227 158 COP/t sobre el margen anual, por debajo del umbral de 250 000 COP/t, que es un supuesto [S] sin fuente oficial. Sobre el VPN de la TEA el mismo tramo cuesta 673 539 COP/t, por encima del umbral, porque el VPN es después de impuesto de renta y capital de trabajo, que el margen del MILP no incluye. H3 se juzga sobre el VPN, la misma base de H4 (Sección 3.12.3, donde se declara que el criterio se fijó después de ver que margen y VPN dan veredictos opuestos). Medido contra el óptimo económico, el diseño más barato del frente sobre el VPN es el de −4 607 t, a 393 903 COP/t. Veredicto: **no sustentada sobre el VPN**; sobre el margen el primer tramo sí cumpliría. Antes era «no resuelta». El frente se construye sobre el margen, así que un diseño elegido por su VPN podría abatir más barato; el veredicto vale para los diseños del frente. El tramo siguiente, hasta −2 890 t, cuesta 421 170 COP/t.

**Qué falta.** Conseguir una fuente oficial para el precio sombra del carbono o quitar el umbral. Los puntos calientes por sección ya están (Tabla 5.7.0 y Sección 5.12.8).

### 1.5 Crítica 5 (§3.5 / P1-7): brechas, WS < RP y cota importada

**Qué cambió.**
- **Caso base.** HiGHS da margen 2 733,2 MM COP/año con cota dual 2 746,9: brecha 0,50 %. Todas las conclusiones se comparan contra esa brecha.
- **H1.** De los seis órdenes secuenciales, solo uno (cáscara → hojas → pulpa) queda dentro de la brecha, 0,023 % por debajo del simultáneo. Los VPN secuenciales van de +1 463,6 a +3 434,0 MM COP; el diseño de experto da −1 187,3. H1 tal como se formuló no se sostiene; H1 refinada (el resultado secuencial depende de un orden que no se conoce antes del simultáneo) sí.
- **H2.** La autonomía energética total da VPN −517,9 MM COP, con brecha de 23,56 %; el margen perdido es al menos 573,5 MM COP/año. Parcialmente respaldada: la autonomía tiene un precio resuelto, pero la flexibilidad no baja (F = 0,078 con diésel, 1,211 con autonomía).
- **Programa bietapa (Sección 5.12.6, Tabla 5.12.9a).** Cinco escenarios de precio de fruta, flete y bromelina. Se cumple EEV ≤ RP ≤ WS (Ec. 3.37). El RP se toma sobre los diseños candidatos, así que es una cota inferior: VSS ≥ 4,56 MM COP/año y EVPI ≤ 309,74 MM COP/año. El VPN esperado del diseño base es −2 615,0 MM COP porque los escenarios solo cubren el lado adverso; la tesis lo dice.
- **Cota de M1 importada.** Las cotas del caso base salen de su propia corrida.

**Qué falta.** La tabla de la Sección 3.10.2 aún conserva un renglón de la v2 que dice «certified by nesting and monotonicity»; hay que quitarlo o rehacerlo para el caso base. Las probabilidades de los escenarios son supuestos [S].

### 1.6 Crítica 6 (P0-4): inconsistencias de edición

**Qué cambió.**
- Las Tablas 5.1.0a (equipos) y 5.1.0b (libro anual) son la referencia del caso base. Los capítulos 5 y 6 y los resúmenes en inglés y español usan las mismas cifras.
- El almacenamiento ya no está fuera del MILP: el modelo elige tanques de 100 m³ de vino y 300 m³ de vinagre, y el MILP y el TEA cierran (Sección 3.14). La revisión tipo jurado de la v3 anotó que ese cierre es una prueba de consistencia por construcción, no una verificación independiente; la tesis debe decirlo así.
- `Tesis_v3_Unificada_EN.md` ya no se edita a mano: se regenera desde el Word con `exportar_md.py`, y el generador corre el Gate 4 de consistencia.
- El generador viejo `generar_tesis_v3_en.py`, que escribía otra tesis con otras cifras sobre los mismos archivos, se borró (ver `VERSIONES.md`).

**Qué falta.**
- 1 marca ⟦PENDING⟧ en la tesis (sección 3).
- El libro `TEA_excel_v15/TEA_v15_Central_NoSpec.xlsx`, que el Apéndice D cita como libro del caso base, se generó con el caso base anterior (VPN 1 889 MM COP). Se regenera con el bloque K de `run_v15_campaign.py`, que necesita re-resolver el caso base.
- El paquete SuperPro (`superpro/Paquete_SuperPro_v12.docx`) y el informe técnico v12 (ahora en `historico/`) describen el diseño anterior.
- Una diferencia en el renglón mensual del caso base (3,5 t de fruta y 1,0 m³ de vino) sigue sin explicar.

### 1.7 Crítica 7 (P0-5): referencias marcadas

**Qué cambió.** `v15_integracion/referencias_v15_verificadas.txt` tiene 196 entradas con DOI. Las 26 entradas que la respuesta v2 dejó marcadas (Arpagaus 2018, Burk, Castro 2018, Celis Cabeza 2024, Corsano 2009, Dak 2008, Galanopoulos 2020, García-García 2023, Guillén-Gosálbez 2019, Hossain 2016, Huang 2020, Indrawan 2020, Kasani 2022, Kouakou 1987, Martín 2023, Morales-Rodríguez 2012, Moreno 2022, Nickel 2020, OECD 2022 y 2023, Steingass 2015, Towler y Sinnott 2022, Uslu 2024, Vaillant 1999, Zhang y Rosentrater 2019) y las citas del texto que señalaba (entre ellas Saini 2022 y Balanzó Guzmán 2021) tienen hoy su entrada completa en la lista de referencias de la v3.

**Qué falta.** Quedan 13 citas secundarias que hay que sustituir por la fuente original o justificar: «cited by Ebrahimi» (7), «cited by Iakovchenko» (4), «cited by Murcia Palacios» (1) y «cited by Quesada Salas» (1).

---

## 2. Puntos que añadió la revisión tipo jurado de la v3

Antes de esta respuesta se hizo una revisión interna de la v3 con criterio de jurado (12 de diciembre de 2026). No es un informe del comité, pero pidió, además de lo anterior:

- **Tornado del caso base (M2, M3).** Hecho: Sección 5.12.1 y PR #3. Umbrales de 565 COP/kg de fruta y 315 COP/L de flete; sin la línea de bromelina el VPN es +2 760 MM COP con FCI de 18 425 MM COP. Con los 12 parámetros a la vez, P(VPN > 0) baja a 0,199.
- **Alcance regional (M4).** Hecho: el caso base compra 5 629,4 t, el 91,6 % de la oferta regional; con rechazo de 25 % o 35 % compra fruta que hoy va al mercado fresco (72,7 % o 61,8 % de lo comprado). Una planta solo con fruta de rechazo da VPN −3 807,7 MM COP.
- **Línea base del ACV (M9).** Hecho; ver 1.4.
- **Puente social con la MGA del DNP (M10).** Hecho: VPN social de 18 634,9 MM COP con el impuesto como costo y 30 461,0 MM COP si el impuesto se trata como transferencia; TIRS 30,8 % y relación beneficio–costo 2,18. Los 30 998,3 MM COP de una versión intermedia quedan reemplazados.

---

## 3. Lo que sigue pendiente

| # | Pendiente | Dónde | Qué hace falta |
|---|---|---|---|
| 1 | Escenario exploratorio con la Ec. 3.34: **cerrado** (brecha 0,50 %, VPN 38 154,8 MM COP); solo las pruebas de punto fijo y de W1 aislado de la Sección 5.12.9 siguen con el impuesto anterior y se presentan solo por la topología | 5.12 | — |
| 2 | Frente margen–GWP con la línea base corregida (H3): **cerrado** con puntos soportados (brechas ≤ 0,50 %); juzgada sobre el VPN, no sustentada (el diseño más barato cuesta 393 903 COP/t) | 3.12.3, 5.9.0, 5.12.5 | — |
| 3 | Puntos calientes por sección, puente social de las especialidades exploratorias y valor retenido en el territorio | 5.6.0, 5.7.0, 5.12.8, 6.4.1 | **Cerrado** |
| 4 | Figuras y barridos del caso base: equipos, balances y diagrama de bloques, programa mensual, escala de oferta, mapa de precios y distribución en planta conceptual (Figura 5.2.0c) | 5.1.0–5.4.0 | **Cerrado**; el plano de sitio requiere la ingeniería de detalle (WP8) |
| 5 | Verificación SuperPro del caso base | 5.8.0 | Rehacer el paquete SuperPro |
| 6 | Acoples cinética–semana–territorio del caso base | 5.11.0 | **Cerrado** (Tabla 5.11.0) |
| 7 | Tarifas ad valorem de 30 % y 35 % y frase contradictoria | 4.1.6 | Verificar contra el decreto y el proyecto; corregir |
| 8 | Efecto ZOMAC en el caso base | 6.4.2 | **Cerrado** (+1 528,1 MM COP de VPN) |
| 9 | Renglón v2 «certified by nesting and monotonicity» | 3.10.2 | Quitar o rehacer |
| 10 | Libro Excel del caso base | Apéndice D | Regenerar `TEA_v15_Central_NoSpec.xlsx` |
| 11 | Fuente oficial del precio sombra del carbono (250 000 COP/t) | 5.10.0 | Conseguir fuente o retirar el umbral |
| 12 | 13 citas secundarias | Referencias | Sustituir por la fuente original |
| 13 | Diferencia del renglón mensual (3,5 t de fruta; 1,0 m³ de vino) | 5.1.0 | Explicar o corregir |
| 14 | Paquete SuperPro v12 e informe técnico v12 con el diseño anterior | `superpro/`, `historico/` | Actualizar el paquete SuperPro; el informe v12 ya está en `historico/` |

La marca ⟦PENDING⟧ que queda en la tesis cubre el punto 5. El inventario de las 30 marcas originales, ordenado por cuánto pueden mover las conclusiones, está en `respuesta_comite/INVENTARIO_PENDING.md`.

---

## 4. Cómo verificar esta respuesta

```
cd modelos_pina
python3 v15_integracion/verificar_respuesta_comite_v3.py
```

El script lee `results/v15/cifras_v15.json`, compara cada cifra de las tablas 0.1 y 1 con su clave en el archivo, cuenta las marcas ⟦PENDING⟧ y las citas secundarias de la tesis, y falla si algo no coincide.
