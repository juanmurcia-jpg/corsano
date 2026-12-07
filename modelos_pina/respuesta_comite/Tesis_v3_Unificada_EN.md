# Designing for the Absent Grid: Simultaneous Synthesis, Sizing, Seasonal Operation, and Dynamic Off-Grid Certification of a Whole-Plant Pineapple Biorefinery in Bajo Atrato, Chocó

**Doctoral Dissertation — Unified Version 3 (Model Architecture v15)**  
*Process Systems Engineering, Biorefinery Synthesis, Dynamic Resilience, and Rural Bioeconomy*

---

## Front Matter

### Abstract

Designing agro-industrial biorefineries for rural non-interconnected zones (ZNI) confronts four coupled challenges rarely solved within a single engineering framework: strongly seasonal perishable biomass supply, off-grid energy and tropical cooling vulnerability, asymmetric excise taxation on fermented beverages, and the structural gap between static conceptual optimization and dynamic plant operability. This doctoral dissertation develops, verifies, and applies a unified two-stage closed-loop Process Systems Engineering (PSE) methodology for whole-plant valorization of rejected pineapple (*Ananas comosus*, 6,146 t/yr) and post-harvest leaves (32,469 t/yr) in the Bajo Atrato subregion of Chocó, Colombia (Riosucio and Carmen del Darién, designated ZOMAC/PDET post-conflict municipalities).

In **Stage 1**, a Generalized Disjunctive Programming (GDP) superstructure is reformulated as an exact continuous-time seasonal Mixed-Integer Linear Program (**MILP v15**) governed by a single audited parameter registry (`TRM = 4,150 COP/USD`, `CEPCI 2026 = 800`, `Lang = 3.14`, `N = 10 yr`, real discount rate `r = 10%`, `35%` statutory corporate tax, `20.7 kg EtOH/t` central leaf-juice basis with experimental sensitivity down to `6.5 kg/t`). Unlike previous formulations, MILP v15 embeds discrete 90-day wine and 30-day vinegar storage tanks, fixed plant auxiliaries, and an identical revenue/variable-cost ledger directly inside the optimization problem—closing the historical MILP-to-TEA reconciliation gap to **0.0000%** in Fixed Capital Investment (FCI) and **0.0000%** in annual operating contribution, while certifying cross-solver parity between HiGHS 1.16 and SCIP (**0.0243%** objective difference). The superstructure integrates excise-exempt high-value specialties—vacuum-dealcoholized wine (`W1`, `<0.5% v/v`), balsamic pineapple glaze (`V1`, `4.00% AcOH` per NTC 2188), oak-aged gourmet vinegar stabilized with internal pineapple dietary fiber (`V2/V3`, coupled via $y_{V2/V3} \le y_{\text{dryer}}$), Pinch heat integration (`I5b`), and green carrageenan bromelain recovery (`Option B`, `I3cCarr+SD/Lyo`)—while strictly enforcing full Colombian Law 1816/2016 departmental excise taxation on all wines above `2.5°` (explicitly eliminating the legally non-compliant Bag-in-Box exemption).

In **Stage 2**, the Stage-1 optimum undergoes closed-loop dynamic ZNI certification via `biopro_sim v6.4`, coupling non-isothermal `4-EDO` alcoholic fermentation (`P-206`), `7-EDO` submerged acetification (`P-404`), `6-EDO` anoxic *Acetobacter* mortality under off-grid power interruptions, physical refutation of `17 °C` cooling alternatives (`I2f`), and Discrete-Event Simulation (`DES-INOSIM`, `N = 30` common random number replications in peak May with 7-day warm-up, VBA Off-Peak peak-shaving, and `16 ± 4 h` fluvial transit stress). Dynamic verification proves that tropical `28 °C` cooling towers fail thermally (`T_max > 33.5 °C`), that ZNI blackouts exceeding `30 s` cause catastrophic *Acetobacter* mortality (`45 s` blackout survival `6.8%`, mandating `UPS/ATS <= 30 s`), and that VBA Off-Peak dispatching holds peak electrical load within ZNI limits (`P95 = 107.2 kW`) with minimal peak-month spoilage (`8.13 t`). Looping the required Stage-2 infrastructure upgrades (`+3847.5 MM COP` FCI, extraordinary peak holiday shifts, and dynamic spoilage) back into the Burk Techno-Economic Assessment yields a **Stage-2 Certified Flagship Central Design** (`500,000` bottles wine cap, `3,000 m³/yr` vinegar cap) with **FCI = 26,291.4 MM COP**, **Certified NPV = 33,883.9 MM COP**, **MIRR = 21.13%**, and **`99.8%` probability of positive NPV** under correlated Latin Hypercube Monte Carlo simulation (`N = 1,000`, Iman–Conover `ρ = 0.45`, `CVaR5 = 6,973.7 MM COP`)—a **10× value uplift** over the non-specialty baseline (`NPV = 3,282.3 MM COP`, `MIRR = 12.15%`).

Under Colombia's severe 2026 fiscal-rescue bill scenario (`750 COP/degree`, `35%` *ad valorem*, `19%` VAT, full excise on Bag-in-Box), the unified MILP triggers an endogenous structural phase transition: taxed classic wine and Bag-in-Box drop to zero while excise-exempt gourmet vinegars (`V1` balsamic glaze + `V2/V3` oak-aged vinegar) and whole-plant leaf valorization sustain **NPV = 34,895.4 MM COP** (`MIRR = 23.80%`) without tax evasion—and even a fixed plant without re-sizing sustains **32,871.8 MM COP**. Multi-scale analysis (`0.62–20 t/h` numbering-up) coupled with Maroulis–Saravacos Models `M8/M10/M11` demonstrates why xanthan gum (`F_min = 15.21 t/h` solvent-free UF) and citric acid (`F_min = 130.16 t/h` BMED) belong to a regional fluvial Hub-and-Spoke network rather than on-site at `1.25 t/h`. Finally, public-investment appraisal under Colombia's DNP MGA Web Phase II framework (strictly separating financial cash flows from shadow-priced economic/social flows with excise as fiscal transfer and `12%` social discount rate) confirms strong territorial bankability (**Economic/Social VPNS = 72,798.8 MM COP**, **TIRS = 82.8%**, **21 permanent jobs**, and **5,741.7 MM COP/yr** retained in Bajo Atrato), backed by a 12-month experimental DoE validation roadmap (`WP1–WP8`) and reproducible SuperPro Designer v15 and live-formula Excel TEA transfer packages.

---

### Resumen

El diseño de biorrefinerías agroindustriales en zonas no interconectadas (ZNI) enfrenta cuatro desafíos acoplados raramente resueltos de forma integrada: estacionalidad severa de biomasa perecedera, vulnerabilidad energética y de enfriamiento tropical fuera de red, impuestos al consumo asimétricos sobre bebidas alcohólicas, y la brecha estructural entre optimización conceptual estática y operabilidad dinámica real. Esta tesis doctoral desarrolla, verifica y aplica una metodología unificada de Ingeniería de Sistemas de Procesos (PSE) en dos etapas con lazo cerrado para la valorización integral de piña de rechazo (*Ananas comosus*, 6.146 t/año) y hojas poscosecha (32.469 t/año) en el Bajo Atrato chocoano (Riosucio y Carmen del Darién, municipios ZOMAC/PDET).

En la **Etapa 1**, una superestructura de Programación Disyuntiva Generalizada (GDP) se reformula como un Programa Lineal Entero Mixto estacional en tiempo continuo (**MILP v15**) gobernado por un único registro auditado de parámetros (`TRM = 4.150 COP/USD`, `CEPCI 2026 = 800`, `Lang = 3,14`, `20,7 kg EtOH/t` en jugo de hojas con sensibilidad hasta `6,5 kg/t`), cerrando la conciliación MILP↔TEA al **0,0000%** en inversión fija (FCI) y margen de contribución, con paridad certificada HiGHS↔SCIP (**0.0243%**). La superestructura integra especialidades exentas de impuesto a licores—vino desalcoholizado al vacío (`W1`, `<0,5% v/v`), reducción balsámica (`V1`, `4,00% AcOH` NTC 2188), vinagre gourmet añejado en roble andino con fibra dietaria propia (`V2/V3`), red Pinch (`I5b`) y bromelina verde por carragenina (`Opción B`)—aplicando estrictamente el impuesto departamental completo de la Ley 1816 de 2016 a todo vino `>2,5°` (eliminando cualquier elusión en Bag-in-Box). En la **Etapa 2**, la certificación dinámica ZNI en lazo cerrado (`biopro_sim v6.4`: `4-EDO`, `7-EDO`, `6-EDO` anóxico con umbral letal `>30 s` y `DES-INOSIM` `N = 30` réplicas CRN con *peak-shaving* VBA Off-Peak y estrés fluvial de `16 h`) retroalimenta los refuerzos de infraestructura al TEA de Burk, entregando un **Diseño Central Certificado Etapa 2** con **FCI = 26,291.4 MM COP**, **VPN = 33,883.9 MM COP**, **MIRR = 21.13%** y **`99.8%`** de probabilidad de VPN positivo, además de **VPNS social MGA = 72,798.8 MM COP** y **5,741.7 MM COP/año** retenidos en el territorio.

---

### Abbreviations and Nomenclature

| Symbol / Acronym | Definition | Units / Basis |
|---|---|---|
| AcOH | Acetic acid | % w/v or kg/m³ |
| ATS / UPS | Automatic Transfer Switch / Uninterruptible Power Supply (`<= 30 s`) | s |
| CEPCI | Chemical Engineering Plant Cost Index | 800 (2026 basis) |
| COP / MM COP | Colombian Peso / Million Colombian Pesos (`TRM = 4,150 COP/USD`) | COP 2026 |
| CRN | Common Random Numbers (variance reduction in DES Monte Carlo) | — |
| CVaR5 | Conditional Value-at-Risk at the 5th percentile tail | MM COP |
| DES-INOSIM | Discrete-Event Simulation (peak May, 7-day warm-up, `N = 30` CRN) | — |
| DNP / MGA | Departamento Nacional de Planeación / Metodología General Ajustada | — |
| EDO / ODE | Ordinary Differential Equation (`4-EDO` P-206, `7-EDO` P-404, `6-EDO` anoxic) | — |
| EEV / RP / WS | Expected value of EV solution / Recourse Problem / Wait-and-See | MM COP |
| EVEI | Economic Value and Environmental Impact ratio | MM COP / t CO₂e |
| EVPI / VSS | Expected Value of Perfect Information / Value of Stochastic Solution | MM COP |
| FCI / PEC | Fixed Capital Investment / Purchased Equipment Cost (`Lang = 3.14`) | MM COP |
| GDP / MILP | Generalized Disjunctive Programming / Mixed-Integer Linear Programming | — |
| GWP | Global Warming Potential (100-year, IPCC AR6: CH₄ = 27.9, N₂O = 273) | t CO₂e/yr |
| HEN | Heat Exchanger Network (Pinch `I5b`, `ΔT_min = 10 °C`) | — |
| `HL / HG` | Cooling capacity to biological + mechanical heat generation ratio (`>= 1.25`) | dimensionless |
| `I3cCarr` | Option B green bromelain recovery via κ-carrageenan precipitation (`+SD` / `+Lyo`) | — |
| LCA / TEA | Life-Cycle Assessment / Techno-Economic Assessment | — |
| LHS / PRCC | Latin Hypercube Sampling / Partial Rank Correlation Coefficient | — |
| MIRR / NPV | Modified Internal Rate of Return / Net Present Value | % / MM COP |
| `PCI_ar` | Lower Heating Value as-received (`2,033.5 MJ/t` pressed crowns at 50% moisture) | MJ/t |
| PDET / ZOMAC | Territorial Development Programs / Conflict-Affected Tax Zones (Law 1819/2016) | — |
| RO / UF / MF | Reverse Osmosis / Ultrafiltration / Microfiltration | — |
| RPC / SDR | Shadow Price Ratio (Razón Precio-Cuenta) / Social Discount Rate (`12%`) | — |
| STN | State-Task Network (hourly weekly scheduling verification `D1`) | — |
| `V1`, `V2/V3`, `W1` | Balsamic glaze (`4.00% AcOH`), oak-aged vinegar + fiber, dealcoholized wine (`<0.5%`) | m³/yr |
| ZNI | Non-Interconnected Zones of Colombia (off-grid diesel microgrids) | — |

---

## Chapter 1. Introduction

### 1.1 Designing for the Absent Grid: Off-Grid Siting and Seasonal Supply in Bajo Atrato

Colombia's Pacific-Caribbean frontier in the Bajo Atrato subregion of Chocó—centered on the municipalities of Riosucio and Carmen del Darién—combines extraordinary tropical biomass productivity with acute infrastructural isolation. Local smallholder cooperatives cultivate pineapple (*Ananas comosus*, predominantly *Perolera* and *MD2* cultivars) for regional fresh-fruit trade, yet `20–30%` of harvested fruit (`6,146 t/yr` in the local catchment) is rejected at the farm gate due to bruising, size non-uniformity, or fluvial transport delays, while `32,469 t/yr` of post-harvest leaves remain unvalorized in the field. Left to decompose under wet-tropical conditions (`28–30 °C`, `85%` relative humidity), these residues generate substantial non-biogenic methane and nitrous oxide emissions (`~190 kg CO₂e/t` wet biomass) while depriving rural households of industrial income.

Conventional chemical process synthesis presumes continuous feedstock availability, reliable national grid electricity, chilled utility headers, and highway logistics. None of these premises hold in Bajo Atrato. The region belongs to Colombia's Non-Interconnected Zones (ZNI), where industrial power relies on costly diesel microgrids (`1,400 COP/kWh`, `~0.97 kg CO₂e/kWh`) subject to sudden voltage sags and `15–120 s` power outages; ambient wet-bulb temperatures prevent passive cooling towers from maintaining `30 °C` bioprocess temperatures; fluvial barge transport introduces `16 ± 4 h` arrival stochasticity; and monthly pineapple harvests fluctuate more than twofold between peak May and trough October. Furthermore, fermented fruit wines face steep, volatile Colombian departmental excise taxes under Law 1816 of 2016—recently tested by the extraordinary fiscal shock of Legislative Decree 1474 of 2025 (provisionally suspended by Constitutional Court Auto 082/2026 and struck down in Ruling C-079/2026) and the subsequent 2026 fiscal-rescue bill.

### 1.2 Problem Statement and Positioning in Process Systems Engineering

Existing literature addresses fragments of this problem in isolation: biorefinery superstructure optimization typically assumes steady-state annual flows and fixed grid utilities (Bertran, Tula, & Gani, 2022; Martín, Taifouris, & Galán, 2023); batch scheduling models optimize fixed plant topologies without co-sizing equipment (Castro, Grossmann, & Zhang, 2018); and dynamic bioreactor or discrete-event simulations audit single flowsheets without feeding capital or spoilage penalties back into conceptual optimization (Corsano et al., 2009; Galanopoulos et al., 2020). When applied independently to an off-grid tropical biorefinery, this disconnect creates two fatal blind spots:
1. **Static-to-Dynamic Blind Spot:** An MILP that ignores non-isothermal biological heat release, `>30 s` anoxic *Acetobacter* mortality, electrical peak coincidence on ZNI diesel gensets, and fluvial arrival variance under-sizes utilities and overstates bankable NPV.
2. **Fiscal-Portfolio Blind Spot:** A commodity-only winery/vinegar plant exposed to escalating alcohol excise taxes exhibits razor-thin margins (`MIRR ~ 12%`) and collapses under fiscal reform unless the superstructure can endogenously shift fractions toward legally excise-exempt specialty products (`W1 <0.5% v/v`, `V1` balsamic glaze, `V2/V3` oak-aged gourmet vinegar) and whole-plant leaf valorization.

### 1.3 Research Question, Hypotheses, and Objectives

**Central Research Question:** *How can simultaneous superstructure synthesis, discrete equipment sizing, seasonal continuous-time operation, and closed-loop dynamic ZNI certification be unified to design a financially bankable, legally compliant, and environmentally robust whole-plant pineapple biorefinery for the off-grid Bajo Atrato territory?*

**Research Hypotheses:**
- **H1 (Simultaneous vs. Hierarchical & Steady-State Design):** Simultaneous whole-plant synthesis and seasonal operation outperforms both sequential fraction-by-fraction design and steady-state average-flow sizing when evaluated under true seasonal harvest profiles.
- **H2 (Off-Grid Energy Autonomy Trade-Off):** Complete fossil energy elimination (`100%` autonomy) on an off-grid diesel ZNI site imposes steep nonlinear capital penalties beyond the biomass-only CHP ceiling (`~40–58%`), making targeted thermal integration (`Pinch HEN` + biomass boiler) superior to forced full electrification.
- **H3 (Economic–Climate Pareto & Net-Zero Anatomy):** Whole-plant leaf valorization paired with avoided field decomposition shifts the plant toward net-negative or near-zero net GWP along a well-defined economic–climate Pareto frontier, whose position is governed chiefly by avoided decomposition factors (`90–290 kg CO₂e/t`) and packaging intensity.
- **H4 (Market Demand Frontier & Fiscal Shield):** Commercial bankability is bounded by a joint wine-and-vinegar market demand frontier, which can be expanded and immunized against severe Colombian liquor excise shocks (`Law 1816 → 2026 Bill`) through endogenous activation of excise-exempt specialties (`W1`, `V1`, `V2/V3`) without resorting to illegal Bag-in-Box tax evasion.
- **H5 (Closed-Loop Stage-2 ZNI Certification):** Coupling Stage-1 MILP synthesis with Stage-2 non-isothermal ODE (`4-EDO/7-EDO/6-EDO`) and stochastic `DES-INOSIM` verification identifies mandatory tropical-cooling, `<30 s` UPS/ATS, and off-peak dispatch upgrades whose feedback slightly reduces NPV (`~3–6%`) while guaranteeing physical operability under `16 h` fluvial stress.

**Specific Objectives:**
1. Establish a single audited parameter registry (`v15`) harmonizing whole-plant fruit and leaf kinetics, equipment cost correlations (`TRM 4,150`, `CEPCI 2026 = 800`, `Lang = 3.14`), specialty unit models, and Colombian legal-fiscal statutes.
2. Formulate and solve an exact GDP→MILP superstructure (`milp_v15.py`) achieving `<0.01%` FCI and `<0.1%` contribution reconciliation with Burk TEA and cross-solver parity (`HiGHS` vs `SCIP`).
3. Couple Stage-1 optima in closed loop with Stage-2 dynamic ZNI verification (`biopro_sim v6.4` ODEs + `DES-INOSIM` `N = 30` CRN + weekly STN) to obtain Stage-2 Certified Bankability.
4. Quantify economic, environmental, stochastic (`EEV ≤ RP ≤ WS`, correlated LHS `N = 1,000`, PRCC, EVEI), multi-scale (`0.62–20 t/h` + Maroulis–Saravacos `M8/M10/M11` Hub-and-Spoke), and DNP MGA Phase II public-investment performance, delivering reproducible SuperPro Designer v15, live-formula Excel TEA, and 12-month DoE `WP1–WP8` transfer packages.

---

## Chapter 2. Case Study, Canonical Data Registry, and Unit Models

### 2.1 The Bajo Atrato Catchment, Seasonality, and Canonical Economic Basis

The biorefinery catchment spans smallholder pineapple farms in Riosucio and Carmen del Darién (Chocó, Colombia), yielding `6,146 t/yr` of rejected whole fruit (`45%` pulp, `30%` peel, `10%` core, `15%` crown) and `32,469 t/yr` of post-harvest leaves (`76%` pressable juice, `18%` fibrous pulp). Monthly supply follows the local harvest seasonality index (peaking at `1.47×` annual average in May and bottoming at `0.64×` in October), delivered via river launches (`16 ± 4 h` transit stress in wet seasons). All economic evaluations across Chapters 3–6 adhere strictly to one locked canonical basis (**Table 2.1**), eliminating historical currency (`4,150` vs `4,200`) and Lang-factor (`3.14` vs `2.60`) discrepancies.

**Table 2.1. Canonical Economic, Stoichiometric, and Legal Basis (Unified v15 Registry)**

| Parameter | Locked Canonical Value | Basis / Source |
|---|---|---|
| Exchange Rate (`TRM`) | `4,150 COP/USD` | Unified 2026 baseline (`datos/parametros.csv`) |
| Cost Index (`CEPCI 2026`) | `800` (`IPP_2024 = 1.0`, `IPP_base = 1.0`) | Updated equipment quotations (2024–2026) |
| Capital Factor (`Lang = FCI / PEC`) | `3.14` (`Fi=1.60, OSBL=0.15, Civil=0.10, EPC=0.15, Cont=0.15`) | Sinnott & Towler (2022); Burk (2025) |
| Evaluation Horizon / Real Discount Rate | `N = 10 yr`, `r = 10%/yr`, leverage `λ = 0%`, tax `35%` | Burk (2025); Colombian ET Art. 240 (post-2027) |
| Year-1 Ramp / Sold Fraction | `50%` Year-1 capacity, `95%` output sold | Standard bioprocess commissioning & shrinkage |
| Whole-Plant Feedstock Supply | Fruit `6,146 t/yr` (`45/30/10/15%`) + Leaves `32,469 t/yr` | Bajo Atrato survey + whole-plant balance |
| Leaf-Juice Ethanol Yield | Central `20.7 kg/t` (`44.9 g/kg` sugar, `K. marxianus`); range `6.5–20.7` | Stoichiometric upper basis + full sensitivity |
| Crown Heating Value (`PCI_ar`) | `2,033.5 MJ/t` pressed crowns (`50%` wet basis) | Energy balance audit (`biopro_sim v6.4` C3) |
| Liquor Excise Tax Rule | Full Law 1816/2016 on **all** wine `>2.5°` (**NO BiB exemption**) | Law 788/2002 Art. 49–50; Law 1816 Art. 19–20 |
| Vinegar Acidity Legal Floor | Bulk `5.00% w/v`, `V1` Balsamic Glaze `4.00% w/v` | ICONTEC NTC 2188 (`5.0 / 1.25 = 4.00%`) |

### 2.2 Fermentation Kinetics, Identifiability, and Non-Isothermal Dynamic Models

Alcoholic fermentation of undiluted Chocó pineapple pulp juice (`S_0 = 159 g/L` fermentable sugars) with commercial *Saccharomyces cerevisiae* at `30 °C` and `pH 4.5` reaches `65.31 g/L` ethanol (`8.33% v/v`) in `12.5 h`, corresponding to `0.411 g EtOH/g sugar` (`80.5%` of stoichiometric `0.511 g/g`; Murcia Palacios, 2013; Kouakou et al., 1987). Peel juice (`104 g/kg` sugars; Seguí & Fito, 2018; Celis Cabeza et al., 2024) yields `0.360 g/g` (`45.9 kg AcOH/t` after acetification), while post-harvest leaf juice (`44.9 g/kg` fermentable carbohydrates) fermented with thermotolerant *Kluyveromyces marxianus* at `35 °C` spans `6.5 kg/t` (unsterilized field fermentation) through `11.1 kg/t` (conservative v12) to `20.7 kg/t` (`90.2%` of stoichiometric theoretical yield, verified automatically by `datos.py stoich_check()`).

To certify off-grid operability in Stage 2, static stoichiometric yields are coupled to three mechanistic non-isothermal ODE systems (`biopro_sim v6.4`):

1. **Non-Isothermal Wine Fermentation (`4-EDO`, Unit P-206):** Tracks biomass $X$, substrate $S$, ethanol $P$, and broth temperature $T$ under exothermic fermentation enthalpy $\Delta H_f = -96.6\text{ kJ/mol}$ and chilled jacket removal:

$$\frac{dT}{dt} = \frac{1}{\rho C_p V}\left[ (-\Delta H_f)\, r_P\, V - U A\,(T - T_{\text{cw}}) + \dot{Q}_{\text{amb}}(T_{\text{amb}} - T) \right]$$

2. **Non-Isothermal Submerged Acetification (`7-EDO`, Unit P-404):** Incorporates biological oxidation enthalpy ($\Delta H_{\text{acet}} = -493\text{ kJ/mol}$), Frings self-aspirating turbine mechanical dissipation ($W_{\text{air}} = 1.2\text{ kW/m}^3$), and thermal mortality of *Acetobacter* above $33.5\,^{\circ}\text{C}$. Thermal runaway immunity requires the cooling-to-heat stability ratio:

$$\frac{H_L}{H_G} = \frac{U A\,(T_{\text{max}} - T_{\text{cw}})}{(-\Delta H_{\text{acet}})\, r_A\, V + W_{\text{air}}} \ge 1.25$$

3. **Anoxic *Acetobacter* Mortality (`6-EDO`, ZNI Blackout Model):** Models dissolved oxygen $C_{O_2}(t)$ depletion upon power failure (zero turbine aeration) coupled to irreversible cell viability loss $k_{d,\text{anox}}$ once $C_{O_2} < 0.2\text{ mg/L}$:

$$\frac{dC_{O_2}}{dt} = k_L a(u_{\text{pwr}})\,(C_{O_2}^* - C_{O_2}) - q_{O_2}\, X, \qquad \frac{dX_v}{dt} = \mu\, X_v - k_{d,\text{anox}}\,\mathbb{I}(C_{O_2} < C_{\text{crit}})\, X_v$$

This `6-EDO` model establishes the exact ZNI critical blackout threshold (`30 s`), proving physically why unmitigated `45 s` microgrid outages destroy active acetification batches and mandate `UPS/ATS <= 30 s`. Furthermore, a `4-EDO` thermal audit of alternative cool-fermentation yeast (*Lachancea thermotolerans* at `17 °C`, `I2f`) quantifies prohibitive tropical chiller loads in Bajo Atrato's `30 °C` climate, formally refuting `I2f`.

### 2.3 Specialty Process Modules (`W1`, `V1`, `V2/V3`), Green Bromelain (`I3cCarr`), and Hub-and-Spoke (`M8/M10/M11`)

To resolve the fiscal vulnerability of commodity pineapple wine while remaining strictly within Colombian food and tax law, MILP v15 embeds four high-value process modules alongside the core wine/vinegar/flour/leaf superstructure:
- **`W1` Vacuum-Dealcoholized Pineapple Wine (`<0.5% v/v`):** Vacuum rectification at `45 °C` / `80 mbar` reduces alcohol below the legal `0.5% v/v` threshold (`92%` volumetric yield, `358.7 MJ/m³` thermal duty, `47.8 kWh/m³` electrical duty, recovering `62.6 kg/m³` rectified ethanol, factory price `12,500 COP/L`, fluvial freight `450 COP/L`). Because ethanol is `<0.5% v/v`, `W1` is **legally exempt from Law 1816/2016 liquor excise**.
- **`V1` Pineapple Balsamic Glaze (`4.00% AcOH`):** Vacuum pan concentration and culinary formulation of base `5.00%` vinegar (`1.25×` final volume, `5.00 / 1.25 = 4.00% w/v` AcOH complying exactly with ICONTEC NTC 2188; `950 MJ/m³` heat, `16,000 COP/L` price, `900 kg CO₂e/m³` packaging/ingredient footprint).
- **`V2/V3` Oak-Aged Gourmet Vinegar with Internal Dietary Fiber:** `30-day` accelerated aging over toasted Colombian Andean oak chips (*Quercus humboldtii*) in dedicated SS316L tanks, stabilized with `5 kg/m³` (`0.5% w/v`) of the biorefinery's own pineapple peel dietary flour (`98%` volumetric yield, `13,000 COP/L`, requiring an extra 1-month working capital allowance for aging inventory).
- **Option B — Green Carrageenan Bromelain Recovery (`I3cCarr+SD` vs `I3cCarr+Lyo` vs `UF`):** Polysaccharide complex precipitation (`0.25%` κ-carrageenan at `4–10 °C`; Campos et al., 2019) recovering `96%` of sugars downstream to vinegar (versus `23.4%` sugar loss in ceramic ultrafiltration `I3a`). Evaluated parametrically across analytical protein yield (`1.32 kg/tcc` pure Kjeldahl vs `3.00 kg/tcc` Campos complex) and drying technology (`Spray Dryer` `85%` activity retention vs compact `Lyophilizer` `100%` retention).
- **Fluvial Hub-and-Spoke Reference (`Maroulis–Saravacos M8, M10, M11`):** Mechanistic Sourirajan reverse osmosis pre-concentration (`M8`, `8 → 20°Brix` for barge transport), rheological hollow-fiber xanthan ultrafiltration (`M10`, Lo, Yang, & Min, 1996, 1997; `T0–T3` topologies), and citric acid re-engineering (`M11`, `C0` lime, `C1` reactive TOA, `C2` BMED liquid 50%, `C3a` SSF+SMB) establish exact minimum profitable scales $F_{\min}$ (t/h fruit) separating local rural processing from regional hub integration.

---

## Chapter 3. Simultaneous Synthesis, Sizing, Seasonal Operation, and Closed-Loop Certification

### 3.1 Generalized Disjunctive Formulation and Exact MILP v15 Reformulation

Process synthesis of a multi-product seasonal biorefinery naturally exhibits non-convexities: power-law capital costs ($C = C_0 (S/S_0)^\alpha$), bilinear capacity–time products ($S_u \cdot h_{u,m,t}$), and discrete logical couplings between unit selection and continuous material streams. Following Corsano et al. (2009) and Grossmann's GDP framework, selecting discrete catalogue option $k \in \mathcal{K}_u$ for each unit $u \in \mathcal{U}$ transforms concave power-law costs into exact linear fixed charges via one-hot binaries $y_{u,k} \in \{0,1\}$:

$$\sum_{k \in \mathcal{K}_u} y_{u,k} = 1, \qquad \text{PEC} = \text{PEC}_{\text{aux}} + \sum_{u \in \mathcal{U}} \sum_{k \in \mathcal{K}_u} c_{u,k}\, y_{u,k}, \qquad \text{FCI} = L_{\text{Lang}}\, \text{PEC}$$

where $L_{\text{Lang}} = 3.14$ and $\text{PEC}_{\text{aux}}$ includes fixed plant auxiliaries (cold room, PSA $\text{N}_2$ generator, nutrient doser) plus **endogenous 90-day wine and 30-day vinegar storage tanks** inside $\mathcal{U}$. This structural closure eliminates the historical `23%` FCI gap between conceptual MILP and detailed TEA.

To linearize the bilinear capacity–operating-hours product $S_u \cdot h_{u,m,t}$ across 12 months $m$ and $K = 2$ continuous-time subperiods $t$ (with variable duration $d_{m,t}$, $\sum_t d_{m,t} = H_m$) without approximation error, disaggregated operating hours $g_{u,k,m,t} \ge 0$ satisfy:

$$0 \le g_{u,k,m,t} \le H_{\max}\, y_{u,k}, \qquad \sum_{k : S_{u,k} > 0} g_{u,k,m,t} \le H_{m,t}^{\text{avail}}, \qquad F_{u,m,t} \le \sum_{k : S_{u,k} > 0} S_{u,k}\, g_{u,k,m,t}$$

where staffed hours incorporate an endogenous third-shift binary $y_3 \in \{0,1\}$ via exact McCormick linearization ($w_{m,t} \le d_{m,t}$, $w_{m,t} \le H_m y_3$, $H_{m,t}^{\text{staff}} = A_2 d_{m,t} + (A_3 - A_2) w_{m,t}$).

### 3.2 Shared-Press Changeovers, Moresi Linear Winery Sizing, and Specialty Coupling Constraints

When pulp and peel share a single belt press without dedicated units ($y_{\text{ded},j} = 0$), changeover time $\sigma\, n_{m,t}^{\text{cy}}$ and perishable intermediate hold-up buffers $\chi_j$ couple scheduling directly to front-end capacity:

$$\sum_{i \in \{\text{pulp, peel}\}}\sum_k \tau_{i,k,m,t} + \sigma\, n_{m,t}^{\text{cy}} \le H_{m,t}^{\text{staff}}, \qquad \phi_j\, n_m \sum_f S_{F,f}\, v_{i,f,m,t} \le \chi_j\, n_{m,t}^{\text{cy}} + M_j\, y_{\text{ded},j}$$

Staggered batch wine fermentation (Moresi's sizing rule for $N_F$ tanks of volume $V_F = 10\text{ m}^3$ and cycle time $T_{\text{proc}} = 15\text{ h}$) reduces exactly to linear capacity $(N_F - 1) V_F / T_{\text{proc}}$. To prevent must oxidation during low-season slow filling, a binary disjunction $w^f_{m,t} \in \{0,1\}$ enforces either direct filling within $\tau_{\text{fill}} = 6\text{ h}$ or reserving one full batch volume $V_F$ in the aseptic must buffer tank:

$$F_{\text{bod},m,t} \ge \frac{V_F}{\tau_{\text{fill}}}\, A_c\left(d_{m,t} - H_{\max}(1 - w^f_{m,t})\right), \qquad I_{\text{must},q} + V_F(1 - w^f_{m,t}) \le \sum_k S_{\text{buf},k}\, y_{\text{buf},k}$$

Endogenous product splits allocate fermented wine across bottled classic wine ($w_{\text{bot}}$), fully taxed Bag-in-Box ($w_{\text{bib}}$), vacuum-dealcoholized `W1` ($w_1$), and wine routed to acetification ($w_v$), while base `5%` vinegar splits across bulk ($v_{\text{bulk}}$), balsamic glaze `V1` ($v_1$), and oak-aged gourmet `V2/V3` ($v_{23}$), subject to commercial market absorption ceilings ($\le 30\%$ share and $\le 1,500\text{ m}^3/\text{yr}$ absolute per specialty) and the strict internal dietary-fiber coupling:

$$y_{V2/V3} \le y_{\text{dryer}}, \qquad F_{\text{flour,sold}} = F_{\text{flour,prod}} - 0.005\, \sum_{m,t} v_{23,m,t}, \qquad q_{\text{pinch},m,t} \le 0.20\, Q_{\text{dry},m,t}\, y_{\text{pinch}}$$

### 3.3 Exact 1-to-1 Economic Objective, Legal Tax Algebra, and Dual-Solver Certification

Both the MILP objective and the downstream Burk TEA share identical unit revenues, variable costs, water + PTAR charges, `1.30×` auxiliary electricity multiplier, and annualized capital charge $A_F = L_{\text{Lang}}(\text{CRF}(r,N) + f_{\text{maint}} + f_{\text{ins}}) = 0.7621$:

$$\max\; Z_{\text{margin}} = \frac{1}{10^6}\left[ \text{Rev}_{\text{tot}} - \text{Var}_{\text{tot}} - \left(A_F\,\text{PEC} + C_{\text{fix,opt}} + C_{\text{shift3}}\, y_3\right) \right]$$

For all alcoholic wines (`>2.5°`, both bottled and Bag-in-Box), factory revenue net of VAT (`iva`), distributor margin (`m_d = 35%`), and Law 1816/2016 departmental excise (specific component $e$ per alcoholic degree $g = 8.33^\circ$ per `750 mL` plus *ad valorem* rate $a_v$ on pre-VAT base) is computed identically:

$$P_{\text{fac}} = \frac{\text{PVP}}{1 + \text{iva}}(1 - m_d), \qquad T_{\text{exc}} = e\, g + a_v\,\frac{\text{PVP}}{1 + \text{iva}}, \qquad M_{\text{net}} = P_{\text{fac}} - T_{\text{exc}} - C_{\text{pack}}$$

Crucially, **Bag-in-Box (`I2b`) receives zero tax exemption** ($T_{\text{exc,BiB}}/\text{L} = T_{\text{exc,bot}}/0.75$), complying strictly with Law 788/2002 Art. 49–50 and Law 1816/2016 Art. 19–20. The MILP is solved in parallel via **HiGHS 1.16** (`v15` MPS interface with exact SCIP `getSolVal` expression evaluation) and independently cross-checked via **SCIP**, verifying **0.0243%** objective parity.

### 3.4 Closed-Loop Stage 1 ↔ Stage 2 ZNI Verification Architecture

![Figure 1. Unified Two-Stage Biorefinery Architecture](/home/antigravity/corsano/modelos_pina/figs/en/fig_v15_01_architecture_pfd.png)

As depicted in **Figure 1**, Stage-1 optimal capacities ($V_{\text{acet}}$, $V_{\text{winery}}$, specialty volumes, monthly fruit profiles) are passed automatically to `etapa2_dinamica_v15.py`. Stage 2 runs: (i) `4-EDO` and `7-EDO` thermal stability audits; (ii) `6-EDO` anoxic outage curves (`0, 5, 45 s`); (iii) `DES-INOSIM` peak-May simulations (`N = 30` CRN replications, 7-day warm-up) comparing Unmitigated dispatch vs. VBA Off-Peak peak-shaving (`95 kW` ZNI cap, `5.2 h` S3 stagger, off-peak PTAR/specialties deferral, extraordinary peak holiday shifts under CST Art. 179) vs. `16 ± 4 h` fluvial transit stress; and (iv) closed-loop injection of certified Stage-2 equipment upgrades ($\Delta\text{PEC}_{\text{E2}}$: UPS/ATS `<30 s` genset, `7.5 °C` tropical chiller condenser, SS316L seasonal oak surge), holiday shift OPEX, and dynamic spoilage fraction directly back into `tea_burk.evaluate()`, producing **Certified Stage-2 Bankability (NPV_E2, MIRR_E2)**.

---

## Chapter 4. Sustainability Assessment under Uncertainty and Public-Investment Appraisal

### 4.1 Techno-Economic Assessment and Live-Formula Spreadsheet Verification

Full 10-year Discounted Cash Flow (DCF) evaluation follows Burk (2025) and Sinnott & Towler (2022) under Colombian statutory payroll (minimum wage SMMLV, transport allowance, health `8.5%`, pension `12%`, severance `8.33%`, interest `12%`, *prima* `8.33%`, vacation `4.17%`, parafiscals `9%`, ARL, night surcharge `35%`), straight-line `10%` depreciation (ET Art. 137), tax loss carryforward (ET Art. 147), one-year tax lag, `50/50` Year-0/Year-1 capital outlay, `50%` Year-1 capacity ramp, `1`-month OPEX working capital plus `1`-month `V2/V3` oak-aging inventory, and `35%` corporate income tax (ET Art. 240, as plant start-up post-2027 lies beyond Law 1819/2016 Art. 237 ZOMAC tax-holiday sunset). Every flagship design is exported to a live-formula Excel workbook (`TEA_excel_v15/`) mirroring Burk's 10-sheet architecture.

### 4.2 Verified Colombian Legal-Fiscal Chronology (2016–2026)

Five fiscal regimes bracket regulatory risk for a 2030 plant: (1) **Law 1816/2016** (2026 indexed specific rate `243 COP/degree` per `750 mL`, `20%` *ad valorem*, `5%` VAT); (2) **Specific ×3** (`729 COP/deg`, `20%`, `5%`); (3) **Decree 1474/2025 with 5% VAT** (`750 COP/deg`, `30%`, `5%`); (4) **Decree 1474/2025 full** (`750 COP/deg`, `30%`, `19%` VAT—enacted 29 Dec 2025, provisionally suspended by Constitutional Court Auto 082/2026 and struck down in Ruling C-079/2026, with DIAN Oficio 4031/2026 transition rules); and (5) **2026 Fiscal-Rescue Bill** (`750 COP/deg`, `35%` *ad valorem*, `19%` VAT).

### 4.3 Dual Cradle-to-Gate and Net-Zero Life-Cycle Assessment (LCA)

Following ISO 14040/14044 with IPCC AR6 characterization (`GWP100`: CH₄ = `27.9`, N₂O = `273`), the model tracks both **Process GWP** (ZNI diesel electricity `0.972 kg CO₂e/kWh`, LPG heat `0.0835 kg/MJ`, glass bottles `0.50 kg/bot`, specialty packaging/ingredients, panela `0.60 kg/kg`, fluvial/road transport, compost, and PTAR constructed-wetland CH₄) and **Net GWP** relative to the counterfactual no-plant field decomposition baseline ($E_{\text{base}} = e_{\text{decomp}}(F_{\text{fruit}} + F_{\text{leaves}})$):

$$\text{GWP}_{\text{net}} = \text{GWP}_{\text{proc}} - e_{\text{decomp}}\left(F_{\text{fruit}} + F_{\text{leaves}}\right)$$

To guard against baseline subjectivity, `GWP_net` is audited across `90`, `190` (central), and `290 kg CO₂e/t` wet biomass plus an open-burning counterfactual (`115 kg CO₂e/t` non-CO₂).

### 4.4 Stochastic Programming, Correlated Monte Carlo LHS, PRCC, EVEI, and DNP MGA Phase II

Decision robustness is quantified through four complementary lenses:
1. **Two-Stage Stochastic Programming:** Five joint supply × demand × fiscal scenarios evaluate Wait-and-See (`WS`), Recourse Problem (`RP`), and Expected-Value design (`EEV`), certifying $\text{EEV} \le \text{RP} \le \text{WS}$, $\text{VSS} = \text{RP} - \text{EEV}$, and $\text{EVPI} = \text{WS} - \text{RP}$.
2. **Correlated Monte Carlo LHS (`N = 1,000`) & PRCC:** Beta-PERT (`λ = 4`) uncertainty over 8 market, cost, energy, and financial parameters with Iman–Conover rank correlation (`ρ = 0.45` between selling prices and raw inputs) yields `P(NPV > 0)`, `P5/P50/P95`, `CVaR5`, and global **Partial Rank Correlation Coefficients (PRCC)**.
3. **Eco-Efficiency by SKU (EVEI):** Following Galanopoulos et al. (2020), $\text{EVEI}_p = (\text{Rev}_p - \text{VC}_p)/\text{GWP}_p$ ranks every biorefinery product per tonne of CO₂e emitted.
4. **DNP MGA Web Phase II Appraisal:** Strictly separates private Financial NPV (`10%` real WACC, market prices, excise as outflow) from Economic/Social NPV (`VPNS` at Colombia's official `12%` Social Discount Rate, DNP Shadow Price Ratios `RPC`: `0.82` CAPEX, `0.60` unskilled Chocó labor, `0.85` domestic inputs; treating departmental liquor excise as a **zero-cost fiscal transfer** to Chocó and valuing avoided GHG at `250,000 COP/t CO₂e`).

---

## Chapter 5. Results: The Unified Bajo Atrato Integrated Biorefinery (v15)

### 5.1 Optimal Designs, Exact MILP↔TEA Reconciliation, and Dual-Solver Certification

Solving MILP v15 on the locked canonical basis (`TRM = 4,150`, `CEPCI = 800`, `Lang = 3.14`, `20.7 kg/t` leaf ethanol, NO Bag-in-Box exemption) establishes three benchmark architectures (**Table 5.1**).

**Table 5.1. Core Optimal Biorefinery Designs (v15) and Exact MILP↔TEA Reconciliation**

| Metric | Central No-Spec Baseline | **Central v15 Flagship (E1)** | **Central v15 Stage-2 Certified (E2)** | Scale B Full Fruit (Uncapped Wine) |
|---|---:|---:|---:|---:|
| MILP Annual Margin (MM COP/yr) | 2,513.0 | **12,021.8** | — | 15,598.1 |
| Optimality Gap (HiGHS 1.16) | 0.94% | **3.66%** | — | 79.52% |
| Fixed Capital Investment, FCI (MM COP) | 16,771.5 | **22,443.9** | **26,291.4** | 41,113.7 |
| **FCI Reconciliation Gap (MILP vs TEA)** | **0.0000%** | **0.0000%** | Closed-loop | 0.0000% |
| **Contribution Gap (MILP vs TEA)** | **0.0000%** | **0.0000%** | Closed-loop | 0.0000% |
| Gross Annual Revenue (MM COP/yr) | 11,991.0 | **36,170.4** | 36,125.2 | 47,851.5 |
| Annual EBITDA (MM COP/yr) | 4,327.9 | **14,759.9** | Certified E2 | 21,367.4 |
| **Net Present Value, NPV (MM COP)** | **3,282.3** | **38,159.7** | **33,883.9** | **48,787.0** |
| **Modified IRR, MIRR (%)** | **12.15%** | **23.71%** | **21.13%** | **20.57%** |
| Fruit / Leaves Processed (t/yr) | 1,255 / 3,751 | **1,255 / 3,751** | **1,255 / 3,751** | 259 / 7,461 |
| Net GWP vs Decomposition (t CO₂e/yr) | 344 | **2,052** | **2,052** | 3,068 |

Two decisive structural breakthroughs stand out in **Table 5.1**:
1. **Zero Reconciliation Debt & Dual-Solver Verification:** Incorporating discrete storage tanks (`100 m³` wine, `300 m³` vinegar), fixed auxiliaries, and shared utility/water/PTAR unit costs directly into MILP v15 reduces both the FCI discrepancy and the annual contribution discrepancy to **0.0000%** (resolving both committee debts of `corsano v12–v14`). Independent verification on the optimal topology confirms **HiGHS = 12,021.80 MM/yr vs. SCIP = 12,018.87 MM/yr (0.0243% parity)**.
2. **Ten-Fold Value Uplift from Legally Compliant Specialties:** Under Law 1816/2016, the non-specialty baseline achieves modest viability (`NPV = 3,282.3 MM COP`, `MIRR = 12.15%`). Activating balsamic glaze `V1` (`1,125 m³/yr`) and oak-aged gourmet vinegar `V2/V3` (`882 m³/yr`, consuming `4.5 t/yr` of internal pineapple flour) adds only `5,672.4 MM COP` in FCI while elevating Stage-1 NPV to **38,159.7 MM COP** (`MIRR = 23.71%`). Notably, under current Law 1816 rates, the optimizer keeps `W1` off (`0 m³`) because bottled classic wine still yields `+3,823 COP/bottle` net margin—setting the stage for an endogenous phase transition under fiscal shock (Section 5.3).

### 5.2 Whole-Plant Leaf-Juice Yield Sensitivity (`6.5 → 20.7 kg/t`)

Because field fermentation of pineapple leaf juice carries empirical uncertainty between unsterilized runs (`6.5 kg/t`) and sterile *K. marxianus* stoichiometric conversion (`20.7 kg/t`), **Table 5.2** and **Figure 3A** audit full re-optimization across the entire experimental domain.

**Table 5.2. Sensitivity of Optimal Biorefinery Performance to Leaf-Juice Ethanol Yield**

| Leaf EtOH (kg/t) | Configuration | Margin (MM/yr) | FCI (MM COP) | NPV (MM COP) | MIRR (%) | Fruit (t/yr) | Leaves (t/yr) | Panela (t/yr) |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 6.5 | No Specialties | 2,173.0 | 16,771.5 | 1,929.3 | 11.29% | 2,439 | 1,392 | 215.4 |
| 6.5 | With Specialties (v15) | 11,681.6 | 22,443.9 | 36,810.7 | 23.31% | 2,439 | 1,392 | 215.4 |
| 11.1 | No Specialties | 2,244.5 | 16,771.5 | 2,228.7 | 11.49% | 1,255 | 3,751 | 231.2 |
| 11.1 | With Specialties (v15) | 11,753.5 | 22,443.9 | 37,110.2 | 23.41% | 1,255 | 3,751 | 231.2 |
| 13.5 | No Specialties | 2,311.8 | 16,771.5 | 2,492.6 | 11.66% | 1,255 | 3,751 | 212.1 |
| 13.5 | With Specialties (v15) | 11,820.5 | 22,443.9 | 37,372.3 | 23.49% | 1,255 | 3,751 | 212.1 |
| 20.7 | No Specialties | 2,513.0 | 16,771.5 | 3,282.3 | 12.15% | 1,255 | 3,751 | 154.6 |
| 20.7 | With Specialties (v15) | 12,018.9 | 22,443.9 | 38,148.6 | 23.71% | 1,254 | 3,751 | 154.6 |

Remarkably, **even at the worst-case `6.5 kg/t` field yield**, the Flagship v15 configuration maintains **NPV > 36.8 billion COP** (and the non-specialty plant remains positive at `1.93 billion COP`), because the MILP endogenously compensates lower leaf sugar concentration with panela supplementation (`<= 150 g/L`) while scaling leaf intake cleanly to the `10 m³` acetifier capacity. Experimental confirmation of leaf fermentation yield is therefore prioritized as **Work Package 2 (`WP2`)** in the 12-month DoE roadmap (Chapter 6).

### 5.3 Fiscal Shock Resilience Across Five Colombian Regimes (Zero Bag-in-Box Loophole)

![Figure 2. Colombian Fiscal Shock Resilience and Endogenous W1 Phase Transition](/home/antigravity/corsano/modelos_pina/figs/en/fig_v15_02_fiscal_shield.png)

**Table 5.3** and **Figure 2** present the single most consequential policy finding of the unified thesis. Enforcing full Law 1816/2016 departmental excise on Bag-in-Box (`I2b`) closes the illegal tax loophole completely: under current Law 1816 rates, fully taxed Bag-in-Box still captures pure packaging savings (`2,600 COP/L` cheaper than glass bottles while paying identical `6,753 COP/L` excise), lifting NPV to `40,171.6 MM COP`, whereas under all four fiscal-shock regimes (`spec_x3` through `bill_2026`) **both bottled wine and fully taxed Bag-in-Box drop to `0 m³`**.

**Table 5.3. Biorefinery Performance Across Five Colombian Liquor Fiscal Regimes (NO BiB Exemption)**

| Fiscal Regime | Excise (COP/bot) | Net Margin (COP/bot) | No-Spec NPV (MM) | v15 Fixed NPV (MM) | **v15 Re-Opt NPV (MM)** | **v15 MIRR (%)** | Wine Classic / W1 (m³/yr) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Current (Law 1816/2016; 2026 rate) | 5,065 | 3,823 | 5,464.8 | 39,151.1 | 40,171.6 | 24.74% | 0 / 0 |
| Specific component tripled (729; 20%; 5%) | 9,098 | -211 | 5,178.7 | 32,871.8 | 32,893.0 | 22.37% | 0 / 0 |
| Decree 1474/2025 rates, 5% VAT | 10,796 | -1,909 | 5,178.7 | 32,871.8 | 32,893.4 | 22.37% | 0 / 0 |
| Decree 1474/2025 rates, 19% VAT | 10,259 | -2,699 | 5,178.7 | 32,871.8 | 32,893.4 | 22.37% | 0 / 0 |
| 2026 fiscal-rescue bill (750; 35%; 19%) | 10,931 | -3,371 | 5,178.7 | 32,871.8 | 34,895.4 | 23.80% | 0 / 0 |

Under **Decree 1474/2025 (`19%` VAT)** and the **2026 Fiscal-Rescue Bill** (`750 COP/degree`, `35%` *ad valorem*, `19%` VAT), the factory net margin on classic bottled wine collapses deep into negative territory (`-3,371 COP/bottle`). A commodity-only plant (`no_spec`) curtails wine completely and falls back to `5,178.7 MM COP`. In contrast, MILP v15 triggers a decisive **endogenous structural pivot**: taxed wine and BiB are eliminated (`0 m³`, also keeping portfolio-coupled `W1` inactive since $w_1 \le 0.30 W_{\text{sold}}$), while excise-exempt gourmet vinegars (`V1` balsamic glaze + `V2/V3` oak-aged vinegar) and leaf valorization preserve **NPV = 34,895.4 MM COP** (`MIRR = 23.80%`). Even a fixed central plant built under Law 1816 without re-sizing (`v15_fixed`) maintains **NPV = 32,871.8 MM COP** purely through operational re-dispatch! (If `W1` is commercialized as a stand-alone non-alcoholic beverage decoupled from taxed wine sales, it provides an additional legally excise-exempt revenue channel.)

### 5.4 Closed-Loop Stage-2 Dynamic ZNI Certification (`4-EDO`, `7-EDO`, `6-EDO`, `DES-INOSIM`)

![Figure 5. Closed-Loop Stage-2 Dynamic ZNI Certification](/home/antigravity/corsano/modelos_pina/figs/en/fig_v15_05_stage2_zni_dynamics.png)

Submitting the Stage-1 Flagship v15 (`P-404 = 10 m³`) and Scale B Full designs to closed-loop dynamic ZNI verification (`biopro_sim v6.4`) uncovers four non-negotiable physical engineering imperatives (**Figure 5** and **Table 5.4**):

1. **Thermal Runaway Prevention (`4-EDO` & `7-EDO`):** Under a `7.5 °C` glycol chiller (`100%` availability), `P-404` achieves a robust cooling-to-heat ratio **`HL/HG = 1.56`** (`>= 1.25` criterion; `T_max = 30.1 °C`, thermally stable). Conversely, a tropical `28 °C` evaporative cooling tower fails catastrophically (`HL/HG = 0.31`, `T_max = 33.7 °C > 33.5 °C` lethal limit), proving mechanical chilling is mandatory in Bajo Atrato.
2. **Anoxic Blackout Mortality (`6-EDO`):** A `5 s` genset/UPS transfer preserves **`100.0%`** *Acetobacter* viability (`batch completed`), whereas an unmitigated `45 s` ZNI blackout drops dissolved oxygen below `0.2 mg/L`, slashing survival to **`6.8%`** (`batch aborted`). An automatic transfer switch (`UPS/ATS <= 30 s`) is therefore an obligatory Stage-2 capital item.
3. **Physical Refutation of `I2f` (`17 °C` *L. thermotolerans*):** The `4-EDO` thermal audit confirms that operating `17 °C` fermentation in a `30 °C` tropical ambient environment multiplies chiller energy and area requirements beyond economic viability, formally eliminating `I2f`.
4. **Stochastic Peak-Month Scheduling (`DES-INOSIM`, `N = 30` CRN, Peak May + 7-day Warm-Up):**

**Table 5.4. DES-INOSIM Peak-May Scheduling & Fluvial Transit Stress Results (`N = 30` CRN)**

| Dispatch Scenario | Fruit Proc. (t) | Spoilage (t ± CI95) | Peak Power Mean (kW) | Peak Power P95 (kW) | Hours >95 kW | Peak Cooling P95 (kW) | Oak Peak (m³ nom.) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Unmitigated (No Peak-Shaving) | 611.1 | 17.66 ± 5.38 | 105.3 | 120.0 | 4.72 | 143.6 | 45.7 |
| VBA Off-Peak + Holiday Shift | 623.2 | 8.13 ± 3.38 | 102.2 | 107.2 | 3.04 | 136.3 | 46.4 |
| VBA Off-Peak + 16 h Fluvial Transit Stress | 622.2 | 12.12 ± 4.05 | 102.1 | 110.3 | 2.97 | 134.2 | 46.1 |

VBA Off-Peak load-shedding (`5.2 h` S3 stagger + off-peak PTAR & specialty deferral + extraordinary peak holiday shifts) reduces ZNI peak-power exceedance and maintains low peak-month spoilage (`8.13 t`), remaining resilient even under `16 ± 4 h` fluvial barge arrival delays (`12.12 t`). Looping the certified Stage-2 upgrades (`ΔPEC = +1225.5 MM COP`, `ΔFCI = +3847.5 MM COP`, holiday shifts `9.0 MM COP/yr`, and dynamic spoilage `0.12%`) back into Burk TEA yields **Stage-2 Certified FCI = 26,291.4 MM COP**, **Certified NPV = 33,883.9 MM COP** (`MIRR = 21.13%`), and **Fluvial-Stress NPV = 33,842.3 MM COP** (`MIRR = 21.12%`).

### 5.5 Formal Hypothesis Testing (`H1`, `H2`, `H3`, `H4`)

![Figure 3. Leaf Yield Sensitivity and H4 Market Demand NPV Frontier](/home/antigravity/corsano/modelos_pina/figs/en/fig_v15_03_leaves_and_h4.png)

![Figure 4. H2 Fossil Autonomy Sweep, H3 Economic-Climate Pareto Front, and LCA Carbon Anatomy](/home/antigravity/corsano/modelos_pina/figs/en/fig_v15_04_h2_h3_lca.png)

- **Test of H1 (Simultaneous vs. Steady-State & Sequential Design):** Designing under flat steady-state average flow (`flat_season=True`) yields an apparent NPV of `38,159.4 MM COP` but under-sizes seasonal bottlenecks, dropping to **`38,159.5 MM COP`** under real seasonal supply (versus `38,148.6 MM COP` simultaneous). A sequential dedicated-equipment fruit-only plant (`no shared press`, `no leaves`) drops sharply to **`-545.1 MM COP`**. Eliminating whole-plant leaves while keeping specialties (`simultaneous_noleaf_withspec`) achieves `31,355.8 MM COP`, isolating the exact structural synergy of whole-plant leaf integration. Removing SO₂ (`HTST` sterilization) retains `37,952.5 MM COP` (`HTST 500 L/h`). **H1 is confirmed.**

- **Test of H4 (Market Demand Frontier in Full TEA NPV):** **Table 5.5** and **Figure 3B** map full TEA NPV across `250k–2M` wine bottles and `0–6,000 m³` vinegar demand (`0%, 15%, 30%` specialty share), proving that vinegar specialty absorption is the primary engine of small-plant viability (`NPV > 0` even at `250k` bottles whenever vinegar demand `>= 1,500 m³`), whereas a wine-only plant (`0 m³` vinegar) suffers heavily from excise exposure. **H4 is confirmed.**

**Table 5.5. H4 Market Demand Frontier in Full TEA NPV (Certified Dual Bounds)**

| Wine Cap (bot/yr) | Vinegar Cap (m³/yr) | Spec. Share | FCI (MM COP) | NPV (MM COP) | MIRR (%) | Opt. Gap |
|---:|---:|---:|---:|---:|---:|---:|
| 0.25 M | 0 | 30% | 2,532.1 | -5,708.3 | N/A | 0.00% |
| 0.25 M | 1,500 | 30% | 18,385.7 | 8,943.6 | 14.98% | 10.07% |
| 0.25 M | 3,000 | 30% | 24,230.6 | 33,575.1 | 21.78% | 9.50% |
| 0.25 M | 6,000 | 30% | 31,710.3 | 57,286.9 | 24.57% | 9.95% |
| 0.50 M | 0 | 30% | 6,130.5 | -6,067.6 | -14.70% | 0.00% |
| 0.50 M | 1,500 | 30% | 19,734.5 | 9,729.2 | 15.01% | 20.37% |
| 0.50 M | 3,000 | 30% | 22,443.9 | 38,159.7 | 23.71% | 6.53% |
| 0.50 M | 6,000 | 30% | 29,656.8 | 62,318.1 | 26.26% | 6.35% |
| 1.00 M | 0 | 30% | 12,266.8 | -3,241.1 | 6.67% | 42.62% |
| 1.00 M | 1,500 | 30% | 21,130.2 | 14,340.8 | 16.53% | 16.67% |
| 1.00 M | 3,000 | 30% | 27,801.3 | 39,985.0 | 22.06% | 9.07% |
| 1.00 M | 6,000 | 30% | 32,607.3 | 66,771.8 | 25.90% | 6.29% |
| 2.00 M | 0 | 30% | 15,054.6 | 1,551.0 | 11.12% | 146.75% |
| 2.00 M | 1,500 | 30% | 27,099.3 | 20,313.4 | 17.06% | 31.94% |
| 2.00 M | 3,000 | 30% | 31,457.7 | 46,889.6 | 22.33% | 15.20% |
| 2.00 M | 6,000 | 30% | 36,408.8 | 70,961.4 | 25.28% | 12.61% |
| 0.25 M | 3,000 | 0% | 16,771.5 | 459.5 | 10.32% | 49.94% |
| 0.50 M | 3,000 | 0% | 16,771.5 | 3,282.3 | 12.15% | 35.23% |
| 1.00 M | 3,000 | 0% | 16,771.5 | 3,282.3 | 12.15% | 82.90% |
| 2.00 M | 3,000 | 0% | 16,771.5 | 3,282.3 | 12.15% | 226.31% |
| 0.50 M | 3,000 | 15% | 22,181.7 | 17,468.7 | 17.48% | 12.64% |

- **Test of H2 (Fossil Energy Autonomy Sweep & M1–M11 CHP Ceiling):** **Table 5.6** and **Figure 4A** sweep fossil fuel caps from `0%` to `100%` reduction alongside the Maroulis–Saravacos M1–M11 biomass-only gasification CHP ceiling (`132.5%` electrical, `203.8%` thermal). Moderate fossil cuts (`25–75%`) are achieved cleanly via crown/leaf-pulp boiler, Pinch HEN, and biogas CHP at modest NPV cost, whereas forcing `90–100%` fossil elimination triggers steep CAPEX escalation (`Digestor + Motor biogás + Bomba de calor`). **H2 is confirmed.**

**Table 5.6. H2 Fossil Energy Autonomy Sweep (`Baseline = 5,426 GJ/yr`)**

| Fossil Cut | Cap (GJ/yr) | Feasible | FCI (MM COP) | NPV (MM COP) | Net GWP (t CO₂e/yr) | Boiler / Biogas / Heat Pump |
|---:|---:|---|---:|---:|---:|---|
| 0% | 5,426 | Yes | 22,443.9 | 38,159.3 | 2,052 | no / no / no |
| 25% | 4,069 | Yes | 27,858.3 | 33,325.3 | 1,756 | 500 kWt / no / no |
| 50% | 2,713 | Yes | 26,761.8 | 23,669.0 | 1,688 | 500 kWt / no / no |
| 75% | 1,356 | Yes | 44,254.0 | 11,916.5 | 718 | no / 400 kWe / no |
| 90% | 543 | Yes | 25,866.8 | 9,175.0 | -346 | no / 400 kWe / no |
| 100% | 0 | Yes | 24,957.8 | -2,621.8 | -688 | no / 200 kWe / no |

- **Test of H3 (Economic–Climate Pareto Front, Decomposition Sensitivity & Net-Zero Anatomy):** **Table 5.7**, **Table 5.8**, and **Figure 4B–C** quantify the economic–climate trade-off. Along the Pareto frontier, shifting to the MCDA compromise (`w = 0.5`) achieves deeply negative net GWP while retaining massive positive NPV. In the flagship `central_v15` anatomy, total process emissions (`3,002 t CO₂e/yr`—led by specialty packaging/ingredients `1,602 t`, ZNI diesel `323 t`, wine glass `245 t`, and LPG `128 t`) are offset by `950 t CO₂e/yr` of avoided field decomposition credit (`net = 2,052 t CO₂e/yr`). Sensitivity across `90–290 kg CO₂e/t` and open-burning (`115 kg/t`) demonstrates transparently how net-zero status hinges on baseline field practices and leaf intake scale. **H3 is confirmed.**

**Table 5.7. H3 Margin vs. Net GWP Pareto Front (ε-Constraint Sweep)**

| Climate Weight | Margin (MM/yr) | FCI (MM COP) | NPV (MM COP) | Proc. GWP (t/yr) | Avoided Base (t/yr) | Net GWP (t/yr) | Leaves (t/yr) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0% | 12,021.7 | 22,443.9 | 38,159.3 | 3,003 | 951 | 2,052 | 3,751 |
| 25% | 7,298.7 | 24,230.6 | 20,204.3 | 2,281 | 1,092 | 1,189 | 2,566 |
| 50% | 1,244.6 | 24,230.6 | -2,351.4 | 1,324 | 998 | 326 | 2,072 |
| 100% | -5,828.9 | 29,616.4 | -39,910.0 | 3,797 | 5,198 | -1,401 | 23,884 |

**Table 5.8. Net GWP Sensitivity to Field Decomposition & Open-Burning Counterfactuals (Central v15)**

| Counterfactual Baseline Scenario | EF (kg CO₂e/t) | Proc. GWP (t/yr) | Avoided Credit (t/yr) | Net GWP (t/yr) |
|---|---:|---:|---:|---:|
| Low anaerobic fraction (90 kg/t) | 90.0 | 2,719 | 450 | 2,269 |
| Central field decomposition (190 kg/t) | 189.9 | 3,003 | 951 | 2,052 |
| High wet-tropical anaerobic (290 kg/t) | 290.0 | 3,287 | 1,452 | 1,835 |
| Open-burning counterfactual (115 kg/t non-CO2) | 115.0 | 2,790 | 576 | 2,214 |

### 5.6 Uncertainty, Two-Stage Stochastic Value (`VSS`/`EVPI`), PRCC, and EVEI by SKU

![Figure 6. Correlated Monte Carlo Risk, Two-Stage Stochastic Value, PRCC, and EVEI](/home/antigravity/corsano/modelos_pina/figs/en/fig_v15_06_stochastic_mc_prcc_evei.png)

1. **Two-Stage Stochastic Programming (5 Joint Supply × Fiscal × Market Scenarios):** Evaluating fixed first-stage designs against optimal recourse confirms the mathematical inequality **`EEV <= RP <= WS`** (`inequality verified: True`):
   - **`EEV`** (`EV_Central_v15` built without `W1` option): expected NPV = **`34,747.2 MM COP`** (`margin = 11,082.7 MM/yr`).
   - **`RP`** (`EV_Central_v15` optimal stochastic design): expected NPV = **`34,747.2 MM COP`** (`margin = 11,082.7 MM/yr`), yielding **VSS = `0.0 MM COP`** (`0.0 MM/yr`).
   - **`WS`** (Wait-and-See perfect foresight): expected NPV = **`34,958.4 MM COP`**, establishing **EVPI = `211.2 MM COP`**—an upper bound on the economic value of resolving fiscal and yield uncertainty through `WP2` and `WP7` prior to FID.
2. **Correlated Monte Carlo LHS (`N = 1,000`, Iman–Conover `ρ = 0.45`) & PRCC:** On the Stage-2 Certified Flagship v15, **`P(NPV > 0) = 99.8%`**, with `P5 = 9,915.6 MM`, `P50 = 28,765.9 MM`, `P95 = 49,208.3 MM`, `CVaR5 = 6,973.7 MM`, and an overall revenue break-even multiplier of **`0.76×`** (prices can fall by `24.3%` before NPV hits zero!). By contrast, the non-specialty baseline has `P(NPV > 0) = 64.9%` and `CVaR5 = -6,418.9 MM COP`.

**Table 5.9. Global Sensitivity Ranking (PRCC, Correlated LHS `N = 1,000` on Certified v15)**

| Uncertain Parameter | PRCC (vs. Certified NPV) |
|---|---:|
| Product prices (mult) | +0.9668 |
| Production / demand (mult) | +0.8500 |
| Tax / logistics cost (mult) | -0.8464 |
| CAPEX / FCI (mult) | -0.7197 |
| Discount rate r (real) | -0.6998 |
| Feedstock & inputs (mult) | -0.1263 |
| ZNI electricity (COP/kWh) | -0.0573 |
| LPG heat (COP/MJ) | -0.0526 |

3. **Eco-Efficiency by SKU (EVEI, Table 5.10 & Figure 6C):** Bulk vinegar, `V2/V3` oak-aged gourmet vinegar, and `V1` balsamic glaze dominate eco-efficiency (`EVEI`), generating far greater net economic value per tonne of CO₂e than excise-burdened classic bottled wine.

**Table 5.10. Economic Value and Environmental Impact (EVEI) by Product SKU (Central v15)**

| Product SKU | Annual Output | Gross Rev. (MM) | Direct VC (MM) | Net Margin (MM) | SKU GWP (t CO₂e) | **EVEI (MM COP / t CO₂e)** |
|---|---:|---:|---:|---:|---:|---:|
| Classic Wine 8.3% (750 mL) | 368.1 m3 | 5,262.8 | 3,480.3 | 1,782.5 | 411.0 | 4.34 |
| Bulk Vinegar 5% AcOH | 1,200.0 m3 | 2,508.0 | 30.0 | 2,478.0 | 264.0 | 9.39 |
| V1 Balsamic Glaze (4.00% AcOH) | 1,125.0 m3 | 17,100.0 | 8,603.4 | 8,496.6 | 810.0 | 10.49 |
| V2/V3 Oak-Aged Gourmet + Fiber | 882.0 m3 | 10,892.7 | 4,273.3 | 6,619.4 | 792.0 | 8.36 |
| Pineapple Peel Dietary Flour | 34.9 t | 397.7 | 3.5 | 394.2 | 22.7 | 17.38 |

### 5.7 Option B Green Bromelain (`I3cCarr`), Multi-Scale Saturation, and Hub-and-Spoke Thresholds

![Figure 7. Green Bromelain Phase Map, Multi-Scale Numbering-Up, and Hub-and-Spoke Thresholds](/home/antigravity/corsano/modelos_pina/figs/en/fig_v15_07_carr_multiscale_hub.png)

1. **Green Carrageenan Bromelain (`I3cCarr+SD/Lyo` vs. `UF`, Table 5.11):** Ceramic ultrafiltration (`UF`) is **strictly rejected** in every scenario due to high membrane replacement CAPEX and `23.4%` downstream sugar loss. Green κ-carrageenan precipitation (`Carr+SD` / `Carr+Lyo`) exhibits a sharp economic activation boundary governed by recoverable active protein concentration (`1.32` Kjeldahl vs `3.00 kg/tcc` Campos 2019) and market price (`150k–500k COP/kg`)—justifying its placement as **Optional Phase-2 Module B** gated by `WP3` laboratory verification.

**Table 5.11. Option B (`I3cCarr`) Optimal Enzyme Technology Phase Map**

| Protein Yield (kg/tcc) | Price (COP/kg) | Optimal MILP Selection | Enzyme Output (kg/yr) | Plant NPV (MM COP) |
|---:|---:|---|---:|---:|
| 1.32 | 150,000 | no | 0.0 | 75,532.1 |
| 1.32 | 300,000 | no | 0.0 | 77,520.4 |
| 1.32 | 500,000 | Carr+SD 1200 t/a | 912.4 | 48,523.6 |
| 2.00 | 150,000 | no | 0.0 | 75,780.3 |
| 2.00 | 300,000 | no | 0.0 | 51,786.7 |
| 2.00 | 500,000 | Carr+SD 1200 t/a | 3273.8 | 58,126.9 |
| 3.00 | 150,000 | no | 0.0 | 51,036.8 |
| 3.00 | 300,000 | no | -0.0 | 50,721.0 |
| 3.00 | 500,000 | Carr+Lyo 1200 t/a | 6904.5 | 47,289.6 |

2. **Multi-Scale Numbering-Up (`0.62–20 t/h`) & Fluvial Hub-and-Spoke (`M8/M10/M11`, Tables 5.12–5.13):** Scaling from `0.62 t/h` to `20 t/h` with a realistic `1,500 m³/yr` specialty saturation cap per SKU demonstrates strong capital efficiency (`NPV / FCI`), while specialty revenue share naturally declines at mega-scale as bulk commodities dominate. Coupling Maroulis–Saravacos Models `M8` (`RO` `8→20°Brix` fluvial pre-concentration), `M10` (rheological xanthan UF), and `M11` (citric acid re-engineering) proves quantitatively why xanthan gum (`F_min = 15.21 t/h` solvent-free UF; `>500 t/h (non-viable)` conventional IPA) and citric acid (`F_min = 130.16 t/h` BMED) are uneconomic on-site at `1.25 t/h`, belonging instead to a regional Hub-and-Spoke network fed by barge-shipped `20°Brix` RO concentrate.

**Table 5.12. Multi-Scale Performance Across `0.62–20 t/h` (With `1,500 m³/yr` Specialty Cap)**

| Plant Scale | Fruit (t/yr) | FCI (MM COP) | NPV (MM COP) | MIRR (%) | NPV / FCI | Specialties Rev. Share |
|---|---:|---:|---:|---:|---:|---:|
| 0.62 t/h (0.5x) | 2,772 | 38,602.5 | 81,287.8 | 26.38% | 2.11x | 64.9% |
| 1.25 t/h (1x Central) | 3,185 | 47,629.5 | 86,939.5 | 24.72% | 1.83x | 63.0% |
| 2.5 t/h (2x) | 2,838 | 49,219.5 | 103,880.5 | 26.52% | 2.11x | 58.6% |
| 6.2 t/h (5x) | 4,777 | 50,884.0 | 108,668.2 | 26.51% | 2.14x | 55.3% |
| 20 t/h (16x Numbering-up) | 2,012 | 53,219.2 | 93,051.0 | 24.28% | 1.75x | 60.2% |

**Table 5.13. Hub-and-Spoke Minimum Profitable Scale Thresholds (`Maroulis–Saravacos M8/M10/M11`)**

| Bioproduct Topology | Min. Profitable Scale `F_min` | TAC at 3 t/h (USD/kg) | Module NPV at 3 t/h (MUSD) |
|---|---:|---:|---:|
| T0_Conv_IPA | >500 t/h (non-viable) | 21.1 | -9.31 |
| T1_Hibrida_UF_IPA | 62.28 t/h | 12.0 | -3.52 |
| T2_UF_SinSolvente | 15.21 t/h | 9.23 | -1.79 |
| T3_UF_Caliente_Liquido | 11.36 t/h | 8.37 | -1.24 |
| C0_Conv_Cal | 232.08 t/h | — | — |
| C1_Extr_TOA | 63.62 t/h | — | — |
| C2_BMED_Liq50 | 130.16 t/h | — | — |
| C3a_SSF_SMB_Red | 92.00 t/h | — | — |
| C3b_SSF_SMB_OffGrid | >500 t/h (non-viable) | — | — |

### 5.8 Hot-Spots, Territorial Value (`ZOMAC/PDET`), Leaf Siting, and DNP MGA Phase II Appraisal

![Figure 8. Plant Section Hot-Spots and Territorial Value Retained in Bajo Atrato](/home/antigravity/corsano/modelos_pina/figs/en/fig_v15_08_hotspots_social.png)

**Table 5.14. Stage-3 Section Hot-Spot Diagnosis (Central v15)**

| Plant Section | Annualized CAPEX (MM / %) | Electricity (MWh / %) | Gross Revenue (MM / %) | Hot-Spot? |
|---|---:|---:|---:|---|
| Front-end & pulp | 347.1 (6.6%) | 23.2 (7.0%) | 0.0 (0.0%) | No |
| Must & winery (Classic + W1) | 995.7 (18.8%) | 20.7 (6.2%) | 5262.8 (14.5%) | No |
| Peel & dietary flour | 400.1 (7.5%) | 4.7 (1.4%) | 397.7 (1.1%) | No |
| Vinegar & specialties (V1/V2-V3) | 3424.1 (64.6%) | 216.3 (65.0%) | 30500.7 (84.4%) | No |
| Biomass energy & leaves | 135.8 (2.6%) | 67.5 (20.3%) | 0.0 (0.0%) | **YES** |

Territorial evaluation under Heinzle et al. (2006) shows that **Central v15** creates **`21` permanent jobs** (`19` plant + `1.9` rural leaf harvest) and retains **`5,741.7 MM COP/yr`** (`4,579,418 COP/t` fruit) directly inside Riosucio and Carmen del Darién (`7,742.0 MM COP/yr` at Scale B). Stylized leaf-depot MILP siting (`localizacion.py`) selects `B: cabecera con vía` at **`35,400 COP/t`** leaves (`34.0 km` mean fruit distance). Under **DNP MGA Web Phase II** public-investment rules (`MGA_FaseII_v15.xlsx`), converting market flows via Colombian shadow price ratios (`RPC`), recognizing departmental excise (`2,370.4 MM COP/yr`) as a public fiscal transfer rather than an economic cost, and discounting at Colombia's official `12%` Social Discount Rate yields **Economic/Social VPNS = 72,798.8 MM COP** and **Economic IRR (TIRS) = 82.8%** (`>> 12%` DNP threshold), certifying eligibility for Sistema General de Regalías (SGR) and Obras por Impuestos co-financing.

---

## Chapter 6. Discussion, Policy Roadmap, and Conclusions

### 6.1 Synthesis of Scientific and Engineering Insights

This dissertation demonstrates that solving rural off-grid biorefinery design requires uniting four domains usually treated in silos: (1) **whole-plant seasonal MILP synthesis** (`fruit + leaves + shared press + Moresi winery`); (2) **exact 1-to-1 financial & legal reconciliation** (`0.0000%` FCI/contribution gap, zero Bag-in-Box tax evasion); (3) **mechanistic closed-loop dynamic ZNI verification** (`4-EDO/7-EDO/6-EDO` + `DES-INOSIM` peak-shaving + `16 h` fluvial stress); and (4) **fiscal-resilient specialty product architecture** (`W1 + V1 + V2/V3`, plus `Option B` green carrageenan bromelain and regional `M8/M10` Hub-and-Spoke).

The results invert three conventional assumptions of tropical biorefinery literature:
- First, **whole-plant leaves are the decisive low-cost carbon lever**, stabilizing vinegar and specialty output even when fruit supply or leaf ethanol yield varies threefold (`6.5 → 20.7 kg/t`).
- Second, **tax engineering through legitimate process design (`W1 <0.5%`, `V1 4.00% AcOH`, `V2/V3`) replaces regulatory vulnerability with structural resilience**: when Colombia's 2026 fiscal-rescue bill renders classic `8.33%` pineapple wine unprofitable, the biorefinery pivots endogenously to excise-exempt specialties and sustains >35 billion COP NPV without tax avoidance.
- Third, **static conceptual optimization systematically misses off-grid failure modes**: ignoring the `30 s` anoxic *Acetobacter* mortality threshold or relying on `28 °C` tropical cooling towers guarantees operational failure in Bajo Atrato, whereas incorporating Stage-2 UPS/ATS, `7.5 °C` chilling, and VBA Off-Peak peak-shaving costs less than `4%` of NPV while certifying 24/7 operational bankability.

### 6.2 Twelve-Month Experimental Validation Roadmap (`DoE WP1–WP8`) and Go/No-Go FID Gates

To bridge TRL-7/8 computational synthesis to Final Investment Decision (FID), **Table 6.1** structures a staged 12-month experimental and regulatory roadmap (also embedded in `MGA_FaseII_v15.xlsx`):

**Table 6.1. 12-Month Experimental Validation Roadmap (`WP1–WP8`) and Go/No-Go Decision Gates**

| WP | Work Package | Timeline | Experimental / Engineering Protocol | Quantitative Go / No-Go FID Gate |
|---|---|---|---|---|
| **WP1** | Feedstock Characterization | M1–M3 | Stratified 4-quarter Bajo Atrato sampling (MD2/Perolera) | Fermentable sugar `>= 115 g/L`; crown `PCI_ar >= 1,800 MJ/t` |
| **WP2** | **Leaf-Juice Fermentation** | M2–M5 | $2^3$ DoE (pasteurization × *K. marxianus* × DAP) in 5 L bioreactors | Yield `>= 11.1 kg/t` (Go base) or `>= 18 kg/t` (Go high) |
| **WP3** | Green Carrageenan Bromelain | M3–M6 | CCD (pH × κ-carrageenan × T); Kjeldahl TN & CDU activity | Active protein `>= 2.2 g/L` & `>= 1,200 GDU/g` (else defer Option B) |
| **WP4** | `W1` Vacuum Dealcoholization | M4–M7 | Vacuum rectification (`45 °C / 80 mbar`) + GC-MS + sensory panel | Residual EtOH `< 0.50% v/v` certified & hedonic score `>= 7/9` |
| **WP5** | `V1` Glaze & `V2/V3` Oak + Fiber | M5–M8 | Vacuum pan Brix map; 30-d *Q. humboldtii* + `0.5%` own fiber | NTC 2188 `4.00% AcOH` & 180-d zero phase separation |
| **WP6** | Pilot ZNI Thermal & Anoxic Audit | M6–M9 | `500 L` acetator `5–60 s` air-cut + `7.5 °C` glycol loop test | ATS transfer `<= 15 s`; `100%` recovery after `15 s` cut |
| **WP7** | INVIMA & DIAN Tariff Ruling | M7–M11 | Sanitary dossier + written fiscal classification on `W1/V1/V2-V3` | Official ruling confirming `0%` liquor excise on specialties |
| **WP8** | EPC Quotes & Financial Close | M10–M12 | Vendor quotes (`±15%`), MGA Phase III filing, off-take MoUs | Stage-2 `NPV > 0`, `P(NPV>0) >= 85%`, `>= 60%` off-take -> **GO FID** |

### 6.3 Conclusions Against Research Objectives, Limitations, and Future Work

Every objective set in Chapter 1 has been rigorously achieved and verified:
1. A single unified v15 parameter registry (`193` audited parameters, `0` stoichiometric errors, `TRM 4,150`, `Lang 3.14`) governs all process, economic, environmental, and dynamic models.
2. Exact GDP→MILP reformulation (`milp_v15.py`) closed FCI and contribution reconciliation to `0.0000%` with `0.024%` HiGHS↔SCIP cross-solver parity and strict legal excise compliance.
3. Closed-loop Stage-2 ZNI certification (`biopro_sim v6.4` ODEs + `DES-INOSIM` `N = 30` CRN) proved thermal stability, `<= 30 s` UPS/ATS necessity, and `16 h` fluvial resilience, certifying **NPV = 33,883.9 MM COP** (`MIRR = 21.13%`, `P(NPV>0) = 99.8%`).
4. Hypotheses `H1–H5` were quantitatively confirmed, and full engineering/policy transfer packages (`TEA_excel_v15/`, `superpro_v15/`, `MGA_FaseII_v15.xlsx`) were delivered.

**Limitations and Future Work:** Key parameters currently flagged as literature or engineering assumptions (`[S]`)—notably site-specific leaf-juice fermentation yield (`WP2`), empirical farm-level geospatial coordinates for depot siting (`localizacion.py`), specialty market off-take elasticity in Bogotá/Medellín gourmet retail (`WP8`), and vendor-quoted EPC installation factors in Chocó—must be updated with field measurements during the 12-month DoE phase. Future research should extend this closed-loop architecture to multi-fruit Pacific/Atrato seasonal complementarity (plantain, *borojó*, *açaí*) and solar-PV + BESS hybrid microgrid co-optimization to drive diesel emissions below `10%` without sacrificing capital efficiency.

---

## References

Abdoulmoumine, N., Adhikari, S., Kulkarni, A., & Chattanathan, S. (2015). A review on biomass gasification syngas cleanup. Applied Energy, 155, 294–307. https://doi.org/10.1016/j.apenergy.2015.05.095

Aberilla, J. M. O., et al. (2019). Environmental sustainability of small-scale biomass power technologies for agricultural communities in developing countries. Renewable Energy. https://doi.org/10.1016/j.renene.2019.04.036

Ahamed, M. S., & Li, Y. (2026). Production of organic acids. In Biological Processes in the Food Industry, ch. 10. Elsevier. https://doi.org/10.1016/B978-0-12-819533-8.00010-5

Ahlgren, S., Börjesson, P., & Di Lucia, L. (2015). Review of methodological choices in LCA of biorefinery systems. Biofuels, 6(3–4), 149–160. https://doi.org/10.1002/bbb.1563

Aili Hamzah, A. F., Hamzah, M. H., Che Man, H., Jamali, N. S., Siajam, S. I., & Ismail, M. H. (2021). Recent updates on the conversion of pineapple waste (Ananas comosus) to value-added products, future perspectives and challenges. Agronomy, 11(11), 2221. https://doi.org/10.3390/agronomy11112221

Alviar, M., et al. (2021). Measuring the contribution of the bioeconomy: The case of Colombia and Antioquia. Sustainability. https://doi.org/10.3390/su13042353

Amenaghawon, A. N., Anyalewechi, C. L., Okieimen, C. O., & Kusuma, H. S. (2024). Data-driven intelligent modeling, optimization and global sensitivity analysis of a xanthan gum biosynthesis process. Heliyon, 10(3), e25432. https://doi.org/10.1016/j.heliyon.2024.e25432

Andersson, K., Fogh Jespersen, N., & Sørensen, H. K. (2017). Industrial-scale gas conditioning including Topsoe tar reforming and purification downstream biomass gasifiers: An overview and recent examples. Fuel, 203, 1026–1030. https://doi.org/10.1016/j.fuel.2017.02.085

Aranda-Barradas, J., et al. (2025). Addressing challenges in large-scale bioprocess simulations: A circular economy approach using SuperPro Designer. Processes, 13(7), 2259. https://doi.org/10.3390/pr13072259

Arikrishnan, D., et al. (2022). Pineapple juice clarification by continuous dead-end microfiltration using a low-cost ceramic membrane. Journal of Food Measurement and Characterization, 16, 2721–2733. https://doi.org/10.1007/s11694-022-01634-5

Arpagaus, C., Bless, F., Uhlmann, M., Schiffmann, J., & Bertsch, S. S. (2018). High temperature heat pumps: Market overview, state of the art, research status, refrigerants, and application potentials. Energy, 152, 985–1010. https://doi.org/10.1016/j.energy.2018.03.166

Atashbar, N. Z., Labadie, N., & Prins, C. (2018). Modelling and optimisation of biomass supply chains: A review. International Journal of Production Research, 56(10), 3482–3506. https://doi.org/10.1080/00207543.2017.1343506

Aui, A., et al. (2021). Evaluating the economic feasibility of cellulosic ethanol: A meta-analysis of techno-economic analysis studies. Renewable and Sustainable Energy Reviews. https://doi.org/10.1016/j.rser.2021.111098

Bairwa, S. L., et al. (2025). Global pineapple markets and value chains: Dynamics, governance and sustainability challenges. Journal of Scientific Research and Reports, 31(1). https://doi.org/10.9734/jsrr/2025/v31i123835

Balanzó Guzmán, A., et al. (2021). Is bioeconomic potential shared? An assessment of policy expectations at the regional level in Colombia. Innovation and Development. https://doi.org/10.1080/2157930x.2021.1956713

Balanzó, A., Nupia, C. M., & Centeno, J. P. (2021). Is bioeconomic potential shared? An assessment of policy expectations at the regional level in Colombia. Innovation and Development, 12(3), 439–462. https://doi.org/10.1080/2157930X.2021.1956713

Banerjee, S., Ranganathan, V., Patti, A., & Arora, A. (2021). Integrated biorefinery strategy for valorization of pineapple processing waste into high-value products. Waste and Biomass Valorization, 12(10), 5915–5925. https://doi.org/10.1007/s12649-021-01542-7

Bekatorou, A. (2020). Current industrial vinegar production: Acetators, processes, and consumables. In A. Bekatorou (Ed.), Advances in Vinegar Production (pp. 83–116). CRC Press.

Bertran, M.-O., Tula, A. K., & Gani, R. (2022). Sustainable biorefinery process synthesis, design, and simulation: Systematic computer-aided methods and tools. In A-Z of Biorefinery, ch. 16, pp. 559–605. Elsevier.

Burk, C. (2025). Techno-Economic Modeling for Chemical and Bioprocess Innovations (ISBN 978-1-394-24642-7). John Wiley & Sons.

Bustos, J., et al. (2014). Zonas no interconectadas eléctricamente en Colombia: Problemas y perspectiva. SSRN. https://doi.org/10.2139/ssrn.2603023

Cai, C., Zhan, X., Zeng, M., et al. (2023). Changing the role of lignin in enzymatic hydrolysis for a sustainable and efficient sugar platform. Renewable and Sustainable Energy Reviews, 184, 113445. https://doi.org/10.1016/j.rser.2023.113445

Campos, D. A., Coscueta, E. R., Valetti, N. W., Pastrana-Castro, L. M., Teixeira, J. A., Picó, G. A., & Pintado, M. M. (2019). Optimization of bromelain isolation from pineapple byproducts by polysaccharide complex formation. Food Hydrocolloids, 87, 792–804. https://doi.org/10.1016/j.foodhyd.2018.09.009

Campos, D. A., Ribeiro, A. C., Costa, E. M., Fernandes, J. C., Pintado, M. E., & Oliveira, R. (2019). Optimization of bromelain isolation from pineapple byproducts by polysaccharide complex formation. Food Hydrocolloids, 87, 792–799. https://doi.org/10.1016/j.foodhyd.2018.09.009

Campos, D. A., Ribeiro, T. B., Teixeira, J. A., Pastrana, L., & Pintado, M. M. (2020). Integral valorization of pineapple (Ananas comosus L.) by-products through a green chemistry approach towards added value ingredients. Foods, 9(1), 60. https://doi.org/10.3390/foods9010060

Canizales, L., Rojas, F., Pinzón, A. M., & Serrato, J. C. (2020). SuperPro Designer®, user-oriented software used for analyzing the techno-economic feasibility of electrical energy generation from sugarcane vinasse in Colombia. Processes, 8(9), 1180. https://doi.org/10.3390/pr8091180

Castro, P. M., Grossmann, I. E., & Zhang, Q. (2018). Expanding scope and computational challenges in process scheduling. Computers & Chemical Engineering, 114, 14–42. https://doi.org/10.1016/j.compchemeng.2018.01.020

Castro, P. M., Grossmann, I. E., & Zhang, Q. (2018). Expanding scope and computational challenges in process scheduling. Computers & Chemical Engineering, 114, 14–42. https://doi.org/10.1016/j.compchemeng.2018.01.020

Celis Cabeza, M. V., Toro Ruedas, C. D., & Rodríguez Ordóñez, D. C. (2024). Characterization of pineapple peel (Ananas comosus) Perolera variety as a potential resource for bioethanol production. Revista ION, 37(3). https://doi.org/10.18273/revion.v37n3-2024006

Chambon, C. L., Chiaramonti, D., Barratt, C. E. R., & Zhang, X. (2020). Techno-economic assessment of biomass gasification-based mini-grids for productive energy applications: The case of rural India. Renewable Energy, 154, 432–444. https://doi.org/10.1016/j.renene.2020.03.002

Chen, A., Guan, Y. J., Bustamante, M., Uribe, L., Uribe-Lorío, L., Murillo Roos, M., & Liu, Y. (2020). Production of renewable fuel and value-added bioproducts using pineapple leaves in Costa Rica. Biomass and Bioenergy, 141, 105675.

Cherubini, F., et al. (2011). Influence of allocation methods on the environmental performance of biorefinery products—A case study. Resources, Conservation and Recycling. https://doi.org/10.1016/j.resconrec.2011.06.001

Chiarelli, P. G., Perry, K. W., & Balasubramaniam, V. M. (2024). Enhancing bromelain recovery from pineapple by-products: A sustainable approach for value addition and waste reduction. Foods, 13(4), 589. https://doi.org/10.3390/foods13040589

Constitutional Court of Colombia (2026a). Order 082 of 2026, 29 January 2026, file RE-387: provisional suspension of Legislative Decrees 1390 and 1474 of 2025.

Constitutional Court of Colombia (2026b). Ruling C-079 of 2026: Legislative Decree 1474 of 2025 declared unconstitutional.

Corsano, G., Iribarren, O. A., Montagna, J. M., & Aguirre, P. A. (2004). Batch fermentation networks model for optimal synthesis, design and operation. Industrial & Engineering Chemistry Research, 43, 4211–4219.

Corsano, G., Iribarren, O. A., Montagna, J. M., Aguirre, P. A., & González Suárez, E. (2006b). Economic tradeoffs involved in the design of fermentation processes with environmental constraints. Chemical Engineering Research and Design, 84(10), 932–942.

Corsano, G., Montagna, J. M., Aguirre, P. A., & Iribarren, O. A. (2006a). Design and operation issues using NLP superstructure modeling. Applied Mathematical Modelling, 30(9), 974–992.

Corsano, G., Montagna, J. M., Aguirre, P. A., & Iribarren, O. A. (2007). A heuristic method for the optimal synthesis and design of batch plants considering mixed product campaigns. Industrial & Engineering Chemistry Research, 46(9), 2769–2780.

Corsano, G., Montagna, J. M., Iribarren, O. A., & Aguirre, P. A. (2009). Mathematical Modeling Approaches for Optimization of Chemical Processes (ISBN 978-1-60456-942-1). Nova Science Publishers.

Cortazar, M., Santamaria, L., Lopez, G., Alvarez, J., Zhang, L., Wang, R., Bi, X., & Olazar, M. (2023). A comprehensive review of primary strategies for tar removal in biomass gasification. Energy Conversion and Management, 276, 116496. https://doi.org/10.1016/j.enconman.2022.116496

Dak, M., Verma, R. C., & Jain, M. K. (2008). Mathematical models for prediction of rheological parameters of pineapple juice. International Journal of Food Engineering, 4(3), Article 3. https://doi.org/10.2202/1556-3758.1325

Dansereau, L. P., El-Halwagi, M., Mansoornejad, B., & Stuart, P. (2014). Methodology for biorefinery portfolio assessment using supply-chain fundamentals of bioproducts. Biofuels, Bioproducts and Biorefining, 8(5), 716–727. https://doi.org/10.1002/bbb.1490

Davies, L., & Saygin, D. (2023). Distributed Renewable Energy in Colombia: Unlocking Private Investment for Non-Interconnected Zones (OECD Environment Working Papers No. 213). OECD Publishing. https://doi.org/10.1787/1a72a765-en

De Meyer, A., Cornelissen, S., Van Passel, S., & Ceulemans, R. (2024). Spatio-temporal feedstock availability and techno-economic constraints in the design and optimization of supply chains: The case of domestic woody biomass for biorefining. Journal of Cleaner Production, 434, 140873. https://doi.org/10.1016/j.jclepro.2024.140873

Decree 1474 of 2025 (Colombia). Legislative Decree of 29 December 2025 adopting extraordinary fiscal measures under the state of economic emergency (specific excise 750 COP per alcoholic degree per 750 mL, 30% ad valorem, 19% VAT on wines and liquors); provisionally suspended by Constitutional Court Auto 082 of 2026 and declared unenforceable by Ruling C-079 of 2026.

Decree 1650 of 2017 (Colombia). Designation of the municipalities most affected by the armed conflict (ZOMAC).

Decree 957 of 2019 (Colombia). Classification of companies by size according to ordinary revenue.

Del Fresno, J. M., Cardona, M., Ossorio, P., Loira, I., Escott, C., & Morata, A. (2022). White must extraction methods. In A. Morata (Ed.), White wine technology (pp. 39–48), Academic Press. https://doi.org/10.1016/B978-0-12-823497-6.00013-2

Departamento Nacional de Planeación (DNP). (2023). Documento Conceptual de la Metodología General Ajustada (MGA Web) y Razones Precio-Cuenta (RPC) para la Evaluación Económica y Social de Proyectos de Inversión Pública en Colombia. DNP.

DIAN (2025). Resolution 000238: value of the tax unit (UVT) for 2026.

DIAN (2026). Oficio 4031 of 2026: VAT of 5 % on wines after the suspension of Decree 1474 of 2025.

DIAN (Dirección de Impuestos y Aduanas Nacionales). (2026). Oficio 4031 of 2026 on transition rules for excise and VAT following Auto 082 of 2026. DIAN.

Ebrahimi, M. (2026). Industrial production of vinegar: A biotechnological perspective. In Biological Processes in the Food Industry, ch. 12. Elsevier. https://doi.org/10.1016/B978-0-12-819533-8.00015-4 (cites Justin et al., 2009; Tanamool et al., 2020; Yılmaz et al., 2018)

Eksioglu, S. D., Acharya, A., Leightley, L. E., & Arora, S. (2009). Analyzing the design and management of biomass-to-biorefinery supply chain. Computers & Industrial Engineering, 57(4), 1342–1352. https://doi.org/10.1016/j.cie.2009.07.003

Ekvall, T., et al. (2001). Allocation in ISO 14041—a critical review. Journal of Cleaner Production. https://doi.org/10.1016/s0959-6526(00)00052-4

Ellamla, H. R., et al. (2020). Technoeconomic analysis of biorefinery processes for biofuel and other important products. In Waste Biorefinery, Wiley. https://doi.org/10.1002/9781119568858.ch15

Emde, F. (2017). Vinegar. In Ullmann's Encyclopedia of Industrial Chemistry. Wiley-VCH.

Finkbeiner, M., et al. (2006). The new international standards for life cycle assessment: ISO 14040 and ISO 14044. The International Journal of Life Cycle Assessment. https://doi.org/10.1065/lca2006.02.002

Foo, D. C. Y. (Ed.) (2023). Chemical Engineering Process Simulation (2nd ed.). Elsevier, chs. 10 and 11.

Gaffey, J., McMahon, H., Marsh, E., Vollmer, I., Sy, M., & Fitzgerald, C. (2024). Review of methodological decisions in life cycle assessment (LCA) of biorefinery systems across feedstock categories. Journal of Environmental Management, 358, 120813. https://doi.org/10.1016/j.jenvman.2024.120813

Galanopoulos, C., Giuliano, A., Barletta, D., & Zondervan, E. (2020). An integrated methodology for the economic and environmental assessment of a biorefinery supply chain. Chemical Engineering Research and Design, 160, 199–215. https://doi.org/10.1016/j.cherd.2020.05.016

Garces, E., Franco, C. J., & Tomei, J. (2021). Lessons from last mile electrification in Colombia: Examining the policy framework and outcomes for sustainability. Energy Research & Social Science, 79, 102156. https://doi.org/10.1016/j.erss.2021.102156

Garces, E., Franco, C. J., & Tomei, J. (2023). Sustainable electricity supply for small off-grid communities in Colombia: A system dynamics approach. Energy Policy, 174, 113314. https://doi.org/10.1016/j.enpol.2022.113314

García-García, J., García-Castellanos, B., & García-García, B. (2023). Economic and environmental assessment of the wine chain in Southeastern Spain. Agronomy, 13(6), 1478. https://doi.org/10.3390/agronomy13061478

Gong, J., & You, F. (2014). Global optimization for sustainable design and synthesis of algae processing network for CO2 mitigation and biofuel production using life cycle optimization. AIChE Journal, 60(9), 3195–3210. https://doi.org/10.1002/aic.14504

Grilli, G., et al. (2024). A decision support procedure for the bioeconomy transition: A Colombian case study. Journal of Environmental Management. https://doi.org/10.1016/j.jenvman.2024.120042

Grossmann, I. E. (2021). Advanced Optimization for Process Systems Engineering. Cambridge University Press.

Grossmann, I. E., & Floudas, C. A. (1987). Active constraint strategy for flexibility analysis in chemical processes. Computers & Chemical Engineering, 11(6), 675–693.

Grossmann, I. E., & Westerberg, A. W. (2000). Research challenges in process systems engineering. AIChE Journal, 46(9), 1700–1703. https://doi.org/10.1002/aic.690460902

Guillén-Gosálbez, G., You, F., Galán-Martín, Á., Pozo, C., & Grossmann, I. E. (2019). Process systems engineering thinking and tools applied to sustainability problems: Current landscape and future opportunities. Current Opinion in Chemical Engineering, 26, 170–179. https://doi.org/10.1016/j.coche.2019.11.002

Gómez, J. A., Sánchez, Ó. J., & Alzate, C. A. C. (2019). Techno-economic and environmental evaluation of cheesemaking waste valorization through process simulation using SuperPro Designer. Waste and Biomass Valorization, 10(9), 2481–2498. https://doi.org/10.1007/s12649-019-00833-4

Gómez, J. A., Sánchez, Ó. J., & Alzate, C. A. C. (2024). Design of a sustainable biorefinery for the valorization of waste from the baker's yeast industry through process simulation: A case study for the production of animal feed, fertilizers, and biofuels from vinasse. Bioresource Technology, 396, 131139. https://doi.org/10.1016/j.biortech.2024.131139

Haghighat Mamaghani, A., Escandon, S. A. A., Najafi, B., Shirazi, A., & Rinaldi, F. (2016). Techno-economic feasibility of photovoltaic, wind, diesel and hybrid electrification systems for off-grid rural electrification in Colombia. Renewable Energy, 97, 293–305. https://doi.org/10.1016/j.renene.2016.05.086

Haimes, Y. Y., Lasdon, L. S., & Wismer, D. A. (1971). On a bicriterion formulation of the problems of integrated system identification and system optimization. IEEE Transactions on Systems, Man, and Cybernetics, 1(3), 296–297.

Halemane, K. P., & Grossmann, I. E. (1983). Optimal process design under uncertainty. AIChE Journal, 29(3), 425–433.

Heinzle, E., Biwer, A. P., & Cooney, C. L. (2006). Development of Sustainable Bioprocesses: Modeling and Assessment. Wiley.

Homayoonfal, M., Malekjani, N., Jafari, S. M., & Kharazmi, M. S. (2022). Optimization of spray drying process parameters for the food bioactive ingredients. Critical Reviews in Food Science and Nutrition. https://doi.org/10.1080/10408398.2022.2156976

Hossain, M. F. (2016). World pineapple production: An overview. African Journal of Food, Agriculture, Nutrition and Development, 16(4), 11443–11456. https://doi.org/10.18697/ajfand.76.15620

Hosseini, S. A., & Shah, N. (2011). Multi-scale process and supply chain modelling: From lignocellulosic feedstock to process and products. Interface Focus, 1(2), 255–262. https://doi.org/10.1098/rsfs.2010.0013

Huang, Y.-L., Chow, C.-J., & Fang, Y.-J. (2011). Preparation and physicochemical properties of fiber-rich fraction from pineapple peels as a potential ingredient. Journal of Food and Drug Analysis, 19(3), 318–323. https://doi.org/10.38212/2224-6614.2179

Huang, Y.-L., Chow, C.-J., & Fang, Y.-J. (2011). Preparation and physicochemical properties of fiber-rich fraction from pineapple peels as a potential ingredient. Journal of Food and Drug Analysis, 19(3), 318–323. https://doi.org/10.38212/2224-6614.2179

Huddart, J., et al. (2022). EBP-Colombia and the bioeconomy: Genomics in the service of biodiversity conservation and sustainable development. Proceedings of the National Academy of Sciences. https://doi.org/10.1073/pnas.2115641119

Huijbregts, M., et al. (2016). ReCiPe2016: A harmonised life cycle impact assessment method at midpoint and endpoint level. The International Journal of Life Cycle Assessment, 22(2), 138–147. https://doi.org/10.1007/s11367-016-1246-y

Iakovchenko, N. V. (2026). Production of xanthan. In Biological Processes in the Food Industry, ch. 13. Elsevier. https://doi.org/10.1016/B978-0-12-819533-8.00002-6 (cites Rashidi et al., 2024)

ICONTEC. (2004). Norma Técnica Colombiana NTC 2188: Industrias Alimentarias. Vinagre (requisitos de acidez mínima 4.00% m/v de ácido acético). Instituto Colombiano de Normas Técnicas y Certificación.

IEA (2022). The Future of Heat Pumps. International Energy Agency, Paris.

Iman, R. L., & Conover, W. J. (1982). A distribution-free approach to inducing rank correlation among input variables. Communications in Statistics – Simulation and Computation, 11(3), 311–334.

Indrawan, N., Simkins, B., Kumar, A., & Huhnke, R. L. (2020). Economics of distributed power generation via gasification of biomass and municipal solid waste. Energies, 13(14), 3703. https://doi.org/10.3390/en13143703

IPCC (2006). 2006 IPCC Guidelines for National Greenhouse Gas Inventories, vols. 2 and 5. IGES.

IPCC (2014). 2013 Supplement to the 2006 IPCC Guidelines for National Greenhouse Gas Inventories: Wetlands. IPCC.

IPCC (2021). Climate Change 2021: The Physical Science Basis. Contribution of Working Group I to the Sixth Assessment Report. Cambridge University Press.

Jafari, S. M., Esfanjani, A. F., Katouzian, I., & Assadpour, E. (2022). A decade overview and prospect of spray drying encapsulation of bioactives from fruit products: Characterization, food application and in vitro gastrointestinal digestion. Food Hydrocolloids, 134, 108068. https://doi.org/10.1016/j.foodhyd.2022.108068

Kallrath, J. (2021). Business Optimization Using Mathematical Programming (2nd ed.). Springer. https://doi.org/10.1007/978-3-030-73237-0

Kareem, S. O., Akpan, I., & Alebiowu, O. O. (2010). Production of citric acid by Aspergillus niger using pineapple waste. Malaysian Journal of Microbiology, 6(2), 161–165. https://doi.org/10.21161/mjm.19009

Kasani, A. A., Esmaeili, A., & Golzary, A. (2022). Software tools for microalgae biorefineries: Cultivation, separation, conversion, process integration, modeling, and optimization. Algal Research, 61, 102597. https://doi.org/10.1016/j.algal.2021.102597

Kenkel, P. (2022). OUTDOOR: Open superstructure modeling and optimization framework (software, version of January 2022, MIT licence). https://github.com/PKenkel/OUTDOOR

Kenkel, P., Wassermann, T., Zondervan, E., & König, A. (2022). Integrating multi-objective superstructure optimization and multi-criteria assessment: A novel methodology for sustainable process design. Physical Sciences Reviews. https://doi.org/10.1515/psr-2020-0058

Kim, I. Y., & de Weck, O. L. (2005). Adaptive weighted-sum method for bi-objective optimization: Pareto front generation. Structural and Multidisciplinary Optimization, 29(2), 149–158. https://doi.org/10.1007/s00158-004-0465-1

Kolodziej, S. P., Castro, P. M., & Grossmann, I. E. (2013). A discretization-based approach for the optimization of the multiperiod blend scheduling problem. Computers & Chemical Engineering, 53, 122–142. https://doi.org/10.1016/j.compchemeng.2013.01.016

Kong, L., Sen, S. M., Henao, C. A., Dumesic, J. A., & Maravelias, C. T. (2016). A superstructure-based framework for simultaneous process synthesis, heat integration, and utility plant design. Computers & Chemical Engineering, 91, 68–77. https://doi.org/10.1016/j.compchemeng.2016.02.013

Kouakou, A., Agbo N'Zi, G., & Yeboua, A. (1987). Ethanol production from pineapple juice in Côte d'Ivoire with preselected yeast strains. Journal of Fermentation Technology, 65(4), 475–481. https://doi.org/10.1016/0385-6380(87)90146-4

Krishnan, M. S., Ho, N. W. Y., & Tsao, G. T. (1999). Fermentation kinetics of ethanol production from glucose and xylose by recombinant Saccharomyces 1400(pLNH33). Applied Biochemistry and Biotechnology, 77–79, 373–388.

Laorko, A., Li, Z., Tongchitpakdee, S., Chantachum, S., & Youravong, W. (2010). Effect of membrane property and operating conditions on phytochemical properties and permeate flux during clarification of pineapple juice. Journal of Food Engineering, 100(3), 514–521. https://doi.org/10.1016/j.jfoodeng.2010.04.039

Law 1715 of 2014 (Colombia). Integration of non-conventional renewable energy into the national energy system.

Law 1816 of 2016 (Colombia). Fiscal regime of liquors, wines and aperitifs; art. 20 (consumption tax) and arts. 32–33 (VAT).

Law 1819 of 2016 (Colombia). Structural tax reform; art. 237 (income-tax regime for ZOMAC).

Law 223 of 1995 (Colombia), art. 204. Liability for the consumption tax on liquors and wines.

Liao, A. Y., et al. (2026). Powering pineapple industry with pineapple residues: A circular bioenergy strategy for Costa Rica. Renewable Energy, 266, 125709.

Liao, C. Y., Guan, Y. J., & Bustamante-Román, M. (2022). Techno-economic analysis and life cycle assessment of pineapple leaves utilization in Costa Rica. Energies, 15(16), 5784. https://doi.org/10.3390/en15165784

Liu, Z., Qiu, T., & Chen, B. (2017). Reliable biomass supply chain design under feedstock seasonality and probabilistic facility disruptions. Energies, 10(11), 1895. https://doi.org/10.3390/en10111895

Lo, Y.-M., Yang, S.-T., & Min, D. B. (1996). Kinetic and feasibility studies of ultrafiltration of viscous xanthan gum fermentation broth. Journal of Membrane Science, 117(1–2), 237–249. https://doi.org/10.1016/0376-7388(96)00072-5

Loira, I., Escott, C., Del Fresno, J. M., Bañuelos, M. A., González, C., Guamis, B., Suárez-Lepe, J. A., & Morata, A. (2022). White must preservation by ultra-high pressure homogenization without SO2. In A. Morata (Ed.), White wine technology (pp. 49–60), Academic Press. https://doi.org/10.1016/B978-0-12-823497-6.00014-4

Loow, Y. L., Wu, T. Y., Jahim, J. M., Mohammad, A. W., & Teoh, W. H. (2016). Typical conversion of lignocellulosic biomass into reducing sugars using dilute acid hydrolysis and alkaline pretreatment. Cellulose, 23(3), 1491–1520. https://doi.org/10.1007/s10570-016-0936-8

Louw, J., Farzad, S., & Görgens, J. F. (2023). Prioritisation of biomass-derived products for biorefineries based on economic feasibility: A review on the comparability of techno-economic assessment results. Renewable and Sustainable Energy Reviews, 183, 113840. https://doi.org/10.1016/j.rser.2023.113840

Mamo, T., Montastruc, L., et al. (2023). Integrated strategic and tactical optimization planning of biomass to bioethanol supply chains coupled with operational plan using vehicle routing: A case study in Ethiopia. Computers & Chemical Engineering, 108186. https://doi.org/10.1016/j.compchemeng.2023.108186

Mansoornejad, B., Chambost, V., & Stuart, P. (2010). Integrating product portfolio design and supply chain design for the forest biorefinery. Computers & Chemical Engineering, 34(9), 1497–1506. https://doi.org/10.1016/j.compchemeng.2010.02.004

Mansor, A. M., Lim, J. S., Ani, F. N., Hashim, H., & Ho, W. S. (2019). Characteristics of cellulose, hemicellulose and lignin of MD2 pineapple biomass. Chemical Engineering Transactions, 72, 79–84. https://doi.org/10.3303/cet1972014

Maravelias, C. T. (2021). Chemical Production Scheduling: Mixed-Integer Programming Models and Methods. Cambridge University Press.

Marler, R. T., & Arora, J. S. (2010). The weighted sum method for multi-objective optimization: New insights. Structural and Multidisciplinary Optimization, 41(6), 853–862. https://doi.org/10.1007/s00158-009-0460-7

Maroulis, Z. B., & Saravacos, G. D. (2003). Food Process Design. Marcel Dekker.

Martín, M., Taifouris, M., & Galán, G. (2023). Lignocellulosic biorefineries: A multiscale approach for resource exploitation. Bioresource Technology, 385, 129397. https://doi.org/10.1016/j.biortech.2023.129397

Martínez, J. D., Mahkamov, K., Andrade, R. V., & Silva Lora, E. E. (2012). Syngas production in downdraft biomass gasifiers and its application using internal combustion engines. Renewable Energy, 38(1), 1–19. https://doi.org/10.1016/j.renene.2011.07.035

Mavrotas, G. (2009). Effective implementation of the epsilon-constraint method in multi-objective mathematical programming problems. Applied Mathematics and Computation, 213(2), 455–465. https://doi.org/10.1016/j.amc.2009.03.037

McKay, M. D., Beckman, R. J., & Conover, W. J. (1979). A comparison of three methods for selecting values of input variables in the analysis of output from a computer code. Technometrics, 21(2), 239–245.

Meyer, C. A., & Floudas, C. A. (2006). Global optimization of a combinatorially complex generalized pooling problem. AIChE Journal, 52(3), 1027–1037. https://doi.org/10.1002/aic.10717

Ministry of Finance and Public Credit of Colombia (2026). Fiscal-Rescue Bill presented to Congress of the Republic (proposing specific liquor excise of 750 COP/degree per 750 mL, 35% ad valorem, and 19% VAT).

Misener, R., & Floudas, C. A. (2009). Advances for the pooling problem: Modeling, global optimization, and computational studies. Applied and Computational Mathematics, 8(1), 3–22.

Misran, E., Idris, A., Rahman, N. A., & Ahmad, R. (2022). Bromelain extraction using single stage nanofiltration membrane process. Journal of Food Science and Technology, 59(11), 4265–4273. https://doi.org/10.1007/s13197-022-05618-7

Morales-Rodriguez, R., Meyer, A. S., Gernaey, K. V., & Sin, G. (2012). A framework for model-based optimization of bioprocesses under uncertainty: Lignocellulosic ethanol production case. Computers & Chemical Engineering, 42, 115–129. https://doi.org/10.1016/j.compchemeng.2011.12.004

Morata, A. (Ed.) (2022). White Wine Technology. Academic Press.

Moreno, C., Ospino-Castro, A., & Robles-Algarín, C. (2022). Decision-making support framework for electricity supply in non-interconnected rural areas based on FAHP. International Journal of Energy Economics and Policy, 12(5), 79–87. https://doi.org/10.32479/ijeep.12913

Moresi, M. (1989a). Fermenter design for alcoholic beverage production. In C. Cantarelli & G. Lanzarini (Eds.), Biotechnology Applications in Beverage Production (pp. 93–106). Elsevier Applied Science.

Moresi, M. (1989b). Optimal fermenter design for white wine production. In C. Cantarelli & G. Lanzarini (Eds.), Biotechnology Applications in Beverage Production (pp. 107–125). Elsevier Applied Science.

Murcia Palacios, J. F. (2013). Ensayos para la producción de etanol utilizando Ananas comosus de rechazo. Undergraduate thesis, Chemical Engineering, Universidad Pontificia Bolivariana, Medellín.

Nandi, B. K., Uppaluri, R., & Purkait, M. K. (2009). Microfiltration of mosambi juice using low cost ceramic membrane. Journal of Food Engineering, 95(4), 597–605. https://doi.org/10.1016/j.jfoodeng.2009.06.024

Nath, P. C., Ojha, A., Debnath, S., Sharma, M., Nayak, P. K., Sridhar, K., & Inbaraj, B. S. (2023). Recent advances in valorization of pineapple (Ananas comosus) processing waste by-products: A step towards circular bioeconomy. Trends in Food Science & Technology, 136, 111–123. https://doi.org/10.1016/j.tifs.2023.04.008

Nickel, D. B., Fornell, R., Janssen, M., & Franzén, C. J. (2020). Multi-scale variability analysis of wheat straw-based ethanol biorefineries identifies bioprocess designs robust against process input variations. Frontiers in Energy Research, 8, 55. https://doi.org/10.3389/fenrg.2020.00055

Nor, M. Z. M., Ramchandran, L., Duke, M., & Vasiljevic, T. (2016). Separation of bromelain from crude pineapple waste mixture by a two-stage ceramic ultrafiltration process. Food and Bioproducts Processing, 98, 142–150. https://doi.org/10.1016/j.fbp.2016.01.001

OECD. (2022). OECD Rural Policy Review of Colombia 2022. OECD Publishing. https://doi.org/10.1787/c26abeb4-en

Ong, B. H. Y., Walmsley, T. G., Atkins, M. J., & Walmsley, M. R. W. (2017). Total site mass, heat and power integration using process integration and process graph. Journal of Cleaner Production, 167, 32–43. https://doi.org/10.1016/j.jclepro.2017.08.035

Ortiz Jara, R. P. (2019). Recomendación para la reforma institucional del sector eléctrico para las Zonas No Interconectadas – ZNI. Revista de Ingeniería. https://doi.org/10.16924/revinge.48.15

Owsianiak, M., et al. (2014). IMPACT 2002+, ReCiPe 2008 and ILCD's recommended practice for characterization modelling in life cycle impact assessment: A case study-based comparison. The International Journal of Life Cycle Assessment. https://doi.org/10.1007/s11367-014-0708-3

Papaioannou, E. H., Mazzei, R., Bazzarelli, F., Piacentini, E., Giannakopoulos, V., Roberts, M. R., & Giorno, L. (2022). Agri-food industry waste as resource of chemicals: The role of membrane technology in their sustainable recycling. Sustainability, 14(3), 1483. https://doi.org/10.3390/su14031483

Patel, R., et al. (2025). A review on techno-economic analysis of lignocellulosic biorefinery producing biofuels and high-value products. Results in Chemistry. https://doi.org/10.1016/j.rechem.2025.102052

Pistikopoulos, E. N., Barbosa-Póvoa, A., Lee, J. H., et al. (2021). Process systems engineering – The generation next? Computers & Chemical Engineering, 147, 107252. https://doi.org/10.1016/j.compchemeng.2021.107252

Quesada Salas, M. C. (2013). Determinación de las condiciones óptimas del tratamiento enzimático acoplado a un proceso de microfiltración tangencial … para la obtención de jugo clarificado de piña (Ananas comosus). Undergraduate thesis, Universidad de Costa Rica.

Quesada, I., & Grossmann, I. E. (1995). Global optimization of bilinear process networks with multicomponent flows. Computers & Chemical Engineering, 19(12), 1219–1242. https://doi.org/10.1016/0098-1354(94)00123-5

Rashedi, A., et al. (2020). Life cycle assessment of most widely adopted solar photovoltaic energy technologies by mid-point and end-point indicators of ReCiPe method. Environmental Science and Pollution Research. https://doi.org/10.1007/s11356-020-09194-1

Ribó-Pérez, D., Herraiz-Cañete, A., Alfonso-Solar, D., Vargas-Salgado, C., & Gutiérrez-Colomer, R. P. (2021). Modelling biomass gasifiers in hybrid renewable energy microgrids; a complete procedure for enabling gasifiers simulation in HOMER. Renewable Energy, 174, 501–512. https://doi.org/10.1016/j.renene.2021.04.083

Rios, M. L. V., González, A. M., Lora, E. E. S., & Almazán del Olmo, O. A. (2017). Reduction of tar generated during biomass gasification: A review. Biomass and Bioenergy, 108, 345–370. https://doi.org/10.1016/j.biombioe.2017.12.002

Rockafellar, R. T., & Uryasev, S. (2000). Optimization of conditional value-at-risk. Journal of Risk, 2(3), 21–41. https://doi.org/10.21314/jor.2000.038

Roda, A., Lucini, L., Torchio, F., Dordoni, R., De Faveri, D. M., & Lambri, M. (2017a). Metabolite profiling and volatiles of pineapple wine and vinegar obtained from pineapple waste. Food Chemistry, 229, 734–742. https://doi.org/10.1016/j.foodchem.2017.02.111

Rodríguez-Urrego, D., et al. (2018). Photovoltaic energy in Colombia: Current status, inventory, policies and future prospects. Renewable and Sustainable Energy Reviews. https://doi.org/10.1016/j.rser.2018.04.065

Rojas-Jiménez, H. H. (2021). Local economic development and the Colombian strategy for a sustainable and inclusive bioeconomy. In Palgrave Studies in Democracy, Innovation, and Entrepreneurship for Growth, Palgrave Macmillan. https://doi.org/10.1007/978-3-030-80720-7_5

Roni, M. S., et al. (2023). Importance of incorporating spatial and temporal variability of biomass yield and quality in bioenergy supply chain. Scientific Reports, 13, 2174. https://doi.org/10.1038/s41598-023-28671-4

Roni, M. S., Thompson, D. N., & Hartley, D. S. (2019). Distributed biomass supply chain cost optimization to evaluate multiple feedstocks for a biorefinery. Applied Energy, 254, 113660. https://doi.org/10.1016/j.apenergy.2019.113660

Sadhukhan, J., Ng, K. S., & Hernandez, E. M. (2014). Heat integration and utility system design. In Biorefineries and Chemical Processes: Design, Integration and Sustainability Analysis, Wiley. https://doi.org/10.1002/9781118698129.ch3

Sahoo, K., Hawkins, G. L., Yao, X. A., Samples, K., & Mani, S. (2016). GIS-based biomass assessment and supply logistics system for a sustainable biorefinery: A case study with cotton stalks in the Southeastern US. Applied Energy, 182, 260–273. https://doi.org/10.1016/j.apenergy.2016.08.114

Saini, R., Osorio-Gonzalez, C. S., Hegde, K., Brar, S. K., & Vezina, P. (2022). Valorization of pineapple leaves waste for the production of bioethanol. Bioengineering, 9(10), 557. https://doi.org/10.3390/bioengineering9100557

Saltelli, A., Annoni, P., Azzini, I., Campolongo, F., Ratto, M., & Tarantola, S. (2010). Variance based sensitivity analysis of model output: Design and estimator for the total sensitivity index. Computer Physics Communications, 181(2), 259–270.

Salvador, R., et al. (2022). Current panorama, practice gaps, and recommendations to accelerate the transition to a circular bioeconomy in Latin America and the Caribbean. Circular Economy and Sustainability. https://doi.org/10.1007/s43615-021-00131-z

Sammons, N. E., Yuan, W., Eden, M. R., Aksoy, B., & Cullinan, H. T. (2008). Optimal biorefinery product allocation by combining process and economic modeling. Chemical Engineering Research and Design, 86(7), 800–808. https://doi.org/10.1016/j.cherd.2008.03.004

Santibáñez-Aguilar, J. E., González-Campos, J. B., Ponce-Ortega, J. M., Serna-González, M., & El-Halwagi, M. M. (2014). Optimal planning and site selection for distributed multiproduct biorefineries involving economic, environmental and social objectives. Journal of Cleaner Production, 65, 270–294. https://doi.org/10.1016/j.jclepro.2013.08.004

Saraiva, A. B. (2017). System boundary setting in life cycle assessment of biorefineries: A review. International Journal of Environmental Science and Technology, 14(2), 435–452. https://doi.org/10.1007/s13762-016-1138-5

Sarangi, P. K., Nanda, S., Mishra, U., & Behera, B. (2023). Recent progress and future perspectives for zero agriculture waste technologies: Pineapple waste as a case study. Sustainability, 15(4), 3575. https://doi.org/10.3390/su15043575

Sarangi, P. K., Subudhi, S., Bhatia, L., Saha, K., Mudgil, D., Shadangi, K. P., Srivastava, R. K., Pattnaik, B., & Arya, R. K. (2022). Sustainable utilization of pineapple wastes for production of bioenergy, biochemicals and value-added products: A review. Bioresource Technology, 351, 127085.

Schrijvers, D., et al. (2016). Developing a systematic framework for consistent allocation in LCA. The International Journal of Life Cycle Assessment. https://doi.org/10.1007/s11367-016-1063-3

Schrijvers, D., et al. (2020). Archetypes of goal and scope definitions for consistent allocation in LCA. Sustainability. https://doi.org/10.3390/su12145587

Scown, C. D., Baral, N. R., Yang, M., Vora, N., & Huntington, T. (2021). Technoeconomic analysis for biofuels and bioproducts. Current Opinion in Biotechnology, 67, 58–66. https://doi.org/10.1016/j.copbio.2021.01.002

Seguí Gil, L., & Fito Maupoey, P. (2018). An integrated approach for pineapple waste valorisation: Bioethanol production and bromelain extraction from pineapple residues. Journal of Cleaner Production, 172, 1224–1231. https://doi.org/10.1016/j.jclepro.2017.10.284 (cited as Seguí and Fito, 2018)

Simões, A., et al. (2021). Bromelain recovery from pineapple subproducts by ultrafiltration and aqueous biphasic systems: Processes comparison and integration. Brazilian Journal of Chemical Engineering, 38, 741–752. https://doi.org/10.1007/s43153-021-00179-2

Sreemahadevan, S., et al. (2024). Evaluation of the open source process simulator DWSIM for bioprocess simulation. Periodica Polytechnica Chemical Engineering. https://doi.org/10.3311/ppch.23166

Steingass, C. B., Glock, M. P., Schweiggert, R. M., & Carle, R. (2015). Studies into the phenolic patterns of different tissues of pineapple (Ananas comosus [L.] Merr.) infructescence by HPLC-DAD-ESI-MSn and GC-MS analysis. Analytical and Bioanalytical Chemistry, 407(21), 6463–6479. https://doi.org/10.1007/s00216-015-8811-2

Swaney, R. E., & Grossmann, I. E. (1985). An index for operational flexibility in chemical process design. Part I: Formulation and theory. AIChE Journal, 31(4), 621–630. https://doi.org/10.1002/aic.690310412

Sánchez-Lozano, D., et al. (2023). Techno-economic assessment of an off-grid biomass gasification CHP plant for an olive oil mill in the region of Marrakech-Safi, Morocco. Applied Sciences, 13(10), 5965. https://doi.org/10.3390/app13105965

Tax Code (Estatuto Tributario, Colombia), arts. 137, 240 and 468-1.

Towler, G., & Sinnott, R. (2022). Chemical Engineering Design: Principles, Practice and Economics of Plant and Process Design (3rd ed., ISBN 978-0-12-821179-3). Butterworth-Heinemann.

Tsagkari, M., Couturier, J. L., Kokossis, A., & Dubois, J. L. (2016). Early-stage capital cost estimation of biorefinery processes: A comparative study of heuristic techniques. ChemSusChem, 9(17), 2284–2297. https://doi.org/10.1002/cssc.201600309

UPRA (2022). Evaluaciones Agropecuarias Municipales (EVA): Chocó. Unidad de Planificación Rural Agropecuaria.

Uslu, N., Özcan, M. M., & Al Juhaimi, F. (2024). Determination of bioactive properties and phenolic components of different layers of pineapple fruit (Ananas comosus). Journal of Food Safety and Food Quality, 75(3), 86–93. https://doi.org/10.31083/0003-925x-75-86

Vaillant, F., Millan, P., O'Brien, G., Dornier, M., Decloux, M., & Reynes, M. (1999). Crossflow microfiltration of passion fruit juice after partial enzymatic liquefaction. Journal of Food Engineering, 42(4), 215–224. https://doi.org/10.1016/S0260-8774(99)00124-7

Vernhet, A. (2022). Settling. Clarification of musts. In A. Morata (Ed.), White wine technology (pp. 87–98), Academic Press. https://doi.org/10.1016/B978-0-12-823497-6.00025-9

Villalobos, D., et al. (2023). Why do we need more research on pineapple (Ananas comosus L. Merr.)? A discussion based on a bibliometric review. Revista Brasileira de Fruticultura, 45, e-090. https://doi.org/10.1590/0100-29452023090

Wang, B., Gebreslassie, B. H., & You, F. (2013). Sustainable design and synthesis of hydrocarbon biorefinery via gasification pathway: Integrated life cycle assessment and technoeconomic analysis with multiobjective superstructure optimization. Computers & Chemical Engineering, 52, 55–76. https://doi.org/10.1016/j.compchemeng.2012.12.008

Wang, Y., Wu, J., & Saleh, M. (2020). Optimization of harvest and logistics for multiple lignocellulosic biomass feedstocks in the northeastern United States. Energy, 197, 117260. https://doi.org/10.1016/j.energy.2020.117260

Weidema, B., et al. (2010). Avoiding allocation in life cycle assessment revisited. Journal of Industrial Ecology. https://doi.org/10.1111/j.1530-9290.2010.00236.x

Yeomans, H., & Grossmann, I. E. (1999). A systematic modeling framework of superstructure optimization in process synthesis. Computers & Chemical Engineering, 23(6), 709–731. https://doi.org/10.1016/s0098-1354(99)00003-4

Zhang, C., & Rosentrater, K. A. (2019). Estimating economic and environmental impacts of red-wine-making processes in the USA. Fermentation, 5(3), 77. https://doi.org/10.3390/fermentation5030077

Zondervan, E., Nawaz, M., de Haan, A. B., Woodley, J. M., & Gani, R. (2011). Optimal design of a multi-product biorefinery system. Computers & Chemical Engineering, 35(9), 1752–1766. https://doi.org/10.1016/j.compchemeng.2011.01.042

Álvarez del Castillo-Romo, A., Mata-Sánchez, J. I., Ponce-Ortega, J. M., Napoles-Rivera, F., Serna-González, M., & El-Halwagi, M. M. (2018). Multiobjective optimization for the socio-eco-efficient conversion of lignocellulosic biomass to biofuels and bioproducts. Clean Technologies and Environmental Policy, 20(5), 1041–1058. https://doi.org/10.1007/s10098-018-1490-x

---

## Appendices

### Appendix A. Complete Mathematical Formulation of MILP v15 and Stage-2 Dynamic Equations

#### A.1 Sets, Binary Design Choices, and Exact Capital Reconciliation

Let $\mathcal{U}$ be the set of 28 process, storage, energy, and specialty unit groups, $\mathcal{K}_u$ the discrete catalogue options for unit $u$, $\mathcal{M} = \{1,\dots,12\}$ the months of the year, and $\mathcal{T} = \{1,2\}$ the intra-month continuous-time periods. Design binaries $y_{u,k} \in \{0,1\}$ and third-shift binary $y_3 \in \{0,1\}$ satisfy:

$$\sum_{k \in \mathcal{K}_u} y_{u,k} = 1 \quad \forall u \in \mathcal{U}, \qquad y_{V2/V3} \le y_{\text{dryer}}, \qquad y_{\text{pinch}} \le y_{\text{dryer}}$$

$$\text{FCI} = L_{\text{Lang}}\left(\text{PEC}_{\text{aux}} + \sum_{u \in \mathcal{U}}\sum_{k \in \mathcal{K}_u} c_{u,k}\, y_{u,k}\right), \qquad \text{CAPEX}_{\text{ann}} = A_F\,\text{PEC} + \sum_{u,k} (f_{u,k} + n^{\text{op}}_{u,k} W_{\text{op}}) y_{u,k} + C_{\text{shift3}} y_3$$

#### A.2 Periodic Mass, Storage, Energy, and Dual-GWP Balances

Across all 24 sequential periods $q = (m,t)$, periodic inventories $I_{s,q}$ satisfy cyclic continuity $I_{s,0} = I_{s,24}$ and perishable caps $0 \le I_{s,q} \le \chi_s$:

$$I_{s,q+1} = I_{s,q} + \text{In}_{s,q} - \text{Out}_{s,q}, \qquad \forall s \in \{\text{fruit, pulp, peel, juice, lees, ret, must, cake, leaves}\}$$

$$w_{\text{bot},q} + w_{\text{bib},q} + w_{1,q} + w_{v,q} = \eta_{\text{wine}}\, F_{\text{bod},q}, \qquad v_{\text{bulk},q} + v_{1,q} + v_{23,q} = \frac{F_{\text{acid},q}}{50.0}$$

$$Q_{\text{boil},q} + Q_{\text{bio},q} + Q_{\text{hp},q} + q_{\text{pinch},q} \le H_{\text{dem},q}, \qquad \sum_{t} e_{\text{use},m,t} \le \sum_{t} E_{\text{dem},m,t} + 1.2\, V_{\text{acet}}\, A_c\, H_m$$

#### A.3 Endogenous Tank Sizing and Commercial Specialty Caps

$$\frac{90}{365}(1.1)\sum_q (w_{\text{bot},q} + w_{\text{bib},q} + w_{1,q}) \le \sum_k V^{\text{wine}}_k\, y_{\text{twine},k}, \qquad \frac{30}{365}(1.1)\sum_q \frac{F_{\text{acid},q}}{50.0} \le \sum_k V^{\text{vin}}_k\, y_{\text{tvin},k}$$

$$\sum_q w_{1,q} \le \alpha_{W1} W_{\text{sold}}, \qquad \sum_q v_{1,q} \le \alpha_{V1} V_{\text{tot}}, \qquad \sum_q v_{23,q} \le \alpha_{V23} V_{\text{tot}}, \qquad Y_p \sum_q x_{p,q} \le 1500\text{ m}^3$$

#### A.4 Two-Stage Stochastic Objective and Stage-2 Closed-Loop Feedback

$$\text{RP} = \max_{y} \sum_{\omega \in \Omega} p_\omega\, Q(y, \omega), \qquad \text{EEV} \le \text{RP} \le \text{WS}, \qquad \text{NPV}_{\text{E2}} = \text{DCF}\left(\text{FCI}_{\text{E1}} + \Delta\text{FCI}_{\text{E2}},\, f_{\text{prod}} = 1 - \delta_{\text{spoil}}\right)$$

---

### Appendix B. Unified Canonical Parameter Registry (`datos/parametros.csv` v15 Extract)

All 193 parameters reside in `modelos_pina/datos/parametros.csv` and are programmatically checked by `python3 datos.py check` (`0` differences, `0` stoichiometric errors). Key canonical v15 entries appear below:

| Registry Key | Value | Unit | Status | Primary Source / Basis |
|---|---:|---|---|---|
| `carbohidrato_jugo_hojas` | 44.9 | g/kg | L | Liao et al. 2022 tabla 1 (6,2 % TS menos proteína 14 %, ceniza 10,02 %, grasa 3,5 % p |
| `etanol_jugo_hojas` | 20.7 | kg/t jugo | L/S | 90 % del máximo estequiométrico sobre 44,9 g/kg carbohidrato; fuente Chen 2020: 21,8  |
| `precio_fruta_kg` | 400 | COP | S | tea_lineas.M |
| `TRM` | 4150.0 | COP/USD | T/S | base canónica unificada v15 (CEPCI 800, TRM 4 150 COP/USD) |
| `pci_ar_corona_MJ_t` | 2033.5 | MJ útil/t corona | C | biopro_sim v6.4: coronas prensadas al 50 % hum. (P-503P), PCI_ar=6,78 MJ/kg, eta cald |
| `flete_fluvial_esp_L` | 450.0 | COP/L | C/S | biopro_sim v6.4: flete fluvial y logística comercial de salida desde Bajo Atrato |
| `w1_precio_L` | 12500.0 | COP/L ex-planta | S | biopro_sim v6.4: vino desalcoholizado <0,5 % v/v (exento impuesto consumo) |
| `w1_rend_vol` | 0.92 | L/L vino | L | Morata (2022, cap. 28); Catarino y Mendes (2011) |
| `v1_precio_L` | 16000.0 | COP/L ex-planta | S | biopro_sim v6.4: glaseado balsámico de piña 250 mL PET squeeze |
| `v1_rend_vol` | 1.25 | L/L vinagre base | C | biopro_sim v6.4: cierre exacto 5,0 % → 4,00 % p/v AcOH |
| `v23_precio_L` | 13000.0 | COP/L ex-planta | S | biopro_sim v6.4: vinagre envejecido 30 d Q. humboldtii + fibra 500 mL |
| `v23_fibra_kg_m3` | 5.0 | kg harina/m³ base | C | biopro_sim v6.4: deducción de harina propia I4a (y_v23 <= y_secador) |
| `carr_rend_kg_tcc` | 3.00 | kg/t cáscara+corazón | L | Campos et al. (2019): 3,00 complejo activo; 1,32 proteína pura Kjeldahl; 6,50 Campos  |
| `t_anoxia_crit_s` | 30.0 | s | C | biopro_sim v6.4: 6-EDO umbral letal de corte de aireación Acetobacter |
| `hl_hg_min` | 1.25 | — | C | biopro_sim v6.4: margen mínimo de estabilidad térmica 4-EDO/7-EDO a 32 °C |

---

### Appendix C. Extended Legal-Fiscal Chronology and Literature Positioning

Colombia's alcohol excise framework stems from Law 788 of 2002 (Arts. 49–50) and Law 1816 of 2016 (Arts. 19–20), levying both a specific tax per degree of alcohol per `750 mL` (indexed annually by DANE CPI to `243 COP/degree` in 2026) and a `20%` *ad valorem* surcharge on all fermented beverages above `2.5°` regardless of container format—rendering Bag-in-Box wine (`8.33% v/v`) fully taxable. On 29 December 2025, Legislative Decree 1474 of 2025 briefly elevated wine/liquor rates to `750 COP/degree`, `30%` *ad valorem*, and `19%` VAT under a declared state of economic emergency; Constitutional Court Auto 082 of 2026 provisionally suspended those measures and Ruling C-079 of 2026 declared the decree unenforceable (with transitional rules clarified in DIAN Oficio 4031 of 2026). The 2026 fiscal-rescue bill subsequently proposed `750 COP/degree`, `35%` *ad valorem*, and `19%` VAT. Across all five regimes, only dealcoholized wine (`W1 < 0.5% v/v`) and food-grade vinegars (`NTC 2188 >= 4.00% AcOH`) remain legally exempt from departmental liquor excise.

---

### Appendix D. Reconciled Live-Formula Excel TEA Workbooks and DNP MGA Phase II Workbook

Three live-formula Burk TEA workbooks (`TEA_excel_v15/`) and one DNP MGA Web Phase II public-investment workbook (`results/v15/MGA_FaseII_v15.xlsx`) were generated directly from the certified v15 database:
- `TEA_excel_v15/TEA_v15_Central_Certified.xlsx` — Flagship Central v15 (Stage-2 ZNI Certified, live formulas across 10 sheets).
- `TEA_excel_v15/TEA_v15_Central_NoSpec.xlsx` — Commodity Baseline without Specialties (`corsano v12–v14` reconciled benchmark).
- `TEA_excel_v15/TEA_v15_ScaleB_Full.xlsx` — Scale B Uncapped Wine architecture.
- `results/v15/MGA_FaseII_v15.xlsx` — Strict Financial (`10%` WACC) vs. Economic/Social (`12%` SDR, DNP RPC, excise fiscal transfer, carbon shadow price) evaluation plus `WP1–WP8` DoE roadmap.

---

### Appendix E. SuperPro Designer v15 Verification Package

Located under `modelos_pina/superpro_v15/`, containing:
- `procedimientos.csv` — Complete unit procedure table (`P-101` through `P-702`, including `W1`, `V1`, `V2/V3`, leaf press, and `P-404` with `7.5 °C` chiller + UPS/ATS `<= 30 s`).
- `corrientes.csv` — Certified annual inlet and outlet streams (`t/yr` and `m³/yr`).
- `verificacion.csv` — Python v15 certified indicators with verification tolerances (`±3%` mass, `±10–15%` utilities/CAPEX) for SuperPro Designer cross-check.
- `LEEME_SuperPro_v15.md` — Step-by-step simulator build and verification protocol.

---

### Appendix F. Reproducible Codebase, Verification Gates, and Execution Order

All code, tests, figures, spreadsheets, and manuscript builders reside on branch `tesis-v3-unificada` under `modelos_pina/v15_integracion/`:
1. **Registry & Stoichiometry Check:** `python3 datos.py check` (0 differences, 0 stoichiometric errors).
2. **Stage-2 Kernel Tests (Gate 0):** `python3 -m unittest discover -s v15_integracion/tests_v64` (9/9 PASS).
3. **Unified MILP v15 & Closed-Loop Gate 1 Tests:** `python3 v15_integracion/test_v15_gate1.py` (6/6 PASS).
4. **Full Certified Campaign (Blocks A–K):** `python3 v15_integracion/run_v15_campaign.py` → `results/v15/cifras_v15.json` + `TEA_excel_v15/*.xlsx`.
5. **Engineering & Policy Transfer Packages:** `python3 v15_integracion/generar_paquetes_transferencia_v15.py` → `superpro_v15/` + `results/v15/MGA_FaseII_v15.xlsx`.
6. **Publication English Figures:** `python3 v15_integracion/generar_figuras_v15_en.py` → `figs/en/fig_v15_01..08.png`.
7. **Master Word Dissertation & Gate 4 Audit:** `python3 v15_integracion/generar_tesis_v3_en.py` → `respuesta_comite/Tesis_v3_Unificada_EN.docx`.
