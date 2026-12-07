# SuperPro Designer Verification Package — Unified Biorefinery v15

Generated directly from `results/v15/cifras_v15.json` (`central_v15` flagship design, Stage-2 ZNI Certified).
Follows Stage 2 of Bertran, Tula & Gani (2022) and Foo (2023, Ch. 10–11).

## Canonical Design Basis (Locked)
- Currency & Cost Index: TRM = 4,150 COP/USD | CEPCI 2026 = 800 | Lang factor = 3.14 (Sinnott–Towler / Burk)
- Feedstock processed: 1,255.0 t/yr rejected fruit + 3,750.8 t/yr whole-plant leaves (20.7 kg EtOH/t leaf juice)
- Legal compliance: Full Law 1816/2016 excise on all wine >2.5° (no Bag-in-Box exemption); V1 at 4.00% AcOH (NTC 2188).
- ZNI Dynamic Certification: P-404 sized at 10 m³ with 7.5 °C chiller (HL/HG = 1.56) and UPS/ATS <= 30 s.
- Stage-2 Certified Economics: FCI = 26,291.4 MM COP | NPV = 33,883.9 MM COP | MIRR = 21.13%.

## Instructions
1. Create a Batch/Semi-continuous process in SuperPro Designer with 6 sections: **Front-End & Pulp**, **Winery (Classic + W1)**, **Peel & Flour**, **Vinegar & Specialties (V1 + V2/V3)**, **Whole-Plant Leaves**, and **ZNI Utilities & Pinch**.
2. Populate unit procedures from `procedimientos.csv` and annual feeds/outputs from `corrientes.csv`.
3. Run the mass/energy balance & batch schedule; record SuperPro outputs in `verificacion.csv` against the listed tolerances.
