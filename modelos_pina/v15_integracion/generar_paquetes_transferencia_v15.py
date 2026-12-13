"""
generar_paquetes_transferencia_v15.py — Fase 3 Engineering & Policy Transfer Packages (v15)
===========================================================================================
Reads results/v15/cifras_v15.json and generates:
  1. superpro_v15/: procedimientos.csv, corrientes.csv, verificacion.csv, LEEME_SuperPro_v15.md
  2. results/v15/MGA_FaseII_v15.xlsx: DNP MGA Web Phase II workbook with strict Financial vs.
     Economic/Social (RPC + excise transfer + social carbon price + 12% SDR) separation +
     12-month DoE WP1-WP8 Go/No-Go roadmap (including WP2 leaf-juice fermentation).
"""
import csv
import json
import os
import sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
for p in (HERE, PARENT):
    if p not in sys.path:
        sys.path.insert(0, p)

import datos as DT
import milp_v15 as mv

RES_JSON = os.path.join(PARENT, "results", "v15", "cifras_v15.json")
SUPERPRO_DIR = os.path.join(PARENT, "superpro_v15")
MGA_PATH = os.path.join(PARENT, "results", "v15", "MGA_FaseII_v15.xlsx")

H1 = Font(bold=True, size=13, color="1F4E79")
H2 = Font(bold=True, size=11, color="1F4E79")
BOLD = Font(bold=True)
HDR_FILL = PatternFill("solid", fgColor="D9E1F2")
ACCENT_FILL = PatternFill("solid", fgColor="E2EFDA")
NUM = "#,##0"
DEC1 = "#,##0.0"
PCT = "0.0%"


def generate_superpro_v15(db: dict):
    os.makedirs(SUPERPRO_DIR, exist_ok=True)
    sol = db["A_core"]["central_v15"]
    st2 = db["H_stage2_dynamic"]["central_v15"]
    pr = sol["products"]
    sz = sol["sizes"]
    has = lambda u: sz.get(u, "no") != "no"

    procs = [
        ("P-101 Reception, washing & sorting", "Washing / Generic Box", "Continuous (2 shifts)", sz["Frente"], "3,652 h/yr", "28 C", "Fractions 45/30/10/15% (pulp/peel/core/crown)"),
        ("P-102 Pulp extraction & maceration", "Belt Filter Press + Blending Tank", "Continuous (2 shifts)", sz["Prensa"], "3,652 h/yr", "55 C (maceration)", "Juice yield 0.72 t/t pulp; pectinase 0.25 kg/t"),
        ("P-103 Must clarification", "Flotation / Disk-Stack Centrifuge", "Continuous (2 shifts)", sz["Clarificación"], "3,652 h/yr", "25 C", "Clarified must; lees sent to dryer/disposal"),
        ("P-104 Must stabilization", "Blending Tank (SO2) / HTST", "Continuous", sz["Estabilización"], "Continuous", "25 C", "50 mg/L SO2 (or HTST 75 C / 15 s in SO2-free variant)"),
        ("P-206 Alcoholic fermentation", "Fermentor (Staggered Batch)", "Staggered batch 24/7", sz["Bodega"], "15.0 h cycle (12.5 h rxn + 2.5 h CIP)", "30 C (Chiller 7.5 C)", "65.31 g/L EtOH (8.33% v/v); 4-EDO certified HL/HG > 1.25"),
        ("P-207 Wine storage & bottling", "Storage Tank + Bottling Line", "Continuous (shifts)", f"{sz['Tanques vino']} + {sz['Embotelladora']}", "90 d storage", "20 C (N2 inerted)", f"{pr['botellas_clasico']:,.0f} bottles/yr (750 mL); full Law 1816 excise"),
        ("P-301 Peel pressing & fiber drying", "Belt Filter Press + Belt Dryer + Mill", "Continuous 24/7", sz["Secador"], "7,890 h/yr", "60-80 C", f"{pr['harina_prod_t']:.1f} t/yr dietary flour ({pr['harina_a_v23_t']:.1f} t internal to V2/V3)"),
        ("P-401 Peel/leaf juice fermentation", "Fermentor (Staggered Batch)", "Staggered batch 24/7", sz["Bodega cáscara"], "20-24 h", "30-35 C", "Peel juice (45.9 kg AcOH/t) + leaf juice (20.7 kg EtOH/t)"),
        ("P-404 Submerged acetification", "Frings Acetator (Semi-continuous)", "Semi-continuous 24/7", sz["Acetificador"], "50% discharge cycles", "30 C (7.5 C chiller + UPS <30 s)", f"50 kg/m3*d; 7-EDO thermally stable; 6-EDO UPS/ATS <=30 s mandatory"),
        ("P-405 Bulk vinegar storage", "SS316L Storage Battery", "Continuous", sz["Tanques vinagre"], "30 d buffer", "25 C", f"{pr['vinagre_base_m3']:.1f} m3/yr base 5% AcOH ({pr['vinagre_granel_m3']:.1f} m3 bulk)"),
    ]
    if has("Extractora hojas"):
        procs.append(("P-501 Whole-plant leaf extraction", "Screw Press", "Continuous (shifts)", sz["Extractora hojas"], "3,652 h/yr", "28 C", f"{pr['hojas_t']:,.0f} t/yr leaves -> 76% juice + 18% fibrous pulp"))
    if has("Módulo W1"):
        procs.append(("P-601 W1 Vacuum dealcoholization (<0.5%)", "Vacuum Rectifier + Condenser", "Batch/Semi-cont (off-peak)", sz["Módulo W1"], "Off-peak VBA", "45 C / 80 mbar", f"{pr['w1_out_m3']:.1f} m3/yr W1 (<0.5% v/v, excise-exempt); recovers {pr['w1_etoh_rec_t']:.1f} t EtOH"))
    if has("Módulo V1"):
        procs.append(("P-602 V1 Balsamic Glaze (4.00% AcOH)", "Vacuum Pan Concentrator + PET Filler", "Batch (off-peak)", sz["Módulo V1"], "Off-peak VBA", "70 C vacuum", f"{pr['v1_out_m3']:.1f} m3/yr glaze (1.25x vol, 4.00% AcOH NTC 2188)"))
    if has("Módulo V2/V3"):
        procs.append(("P-603 V2/V3 Oak-Aged Gourmet Vinegar", "SS316L 30-d Aging Battery + Glass Line", "Batch 30 d aging", sz["Módulo V2/V3"], "30 d aging + surge", "25 C", f"{pr['v23_out_m3']:.1f} m3/yr gourmet aged on FSC/FDA toasted oak (Q. petraea/Q. alba) + 0.5% own pineapple fiber"))
    if has("Caldera de corona"):
        procs.append(("P-701 Biomass boiler (crowns + leaf pulp)", "Biomass Boiler", "Continuous 24/7", sz["Caldera de corona"], "7,890 h/yr", "Steam 4 bar", f"PCI_ar crown 2,033.5 MJ/t + leaf pulp 8,008 MJ/t"))
    if has("Red Pinch"):
        procs.append(("P-702 Pinch HEN (I5b)", "Heat Exchanger Network", "Continuous", "Pinch HEN", "7,890 h/yr", "DeltaTmin=10 C", f"Recovers {pr['heat_pinch_MJ']/1000:.1f} GJ/yr (20% drying duty)"))

    with open(os.path.join(SUPERPRO_DIR, "procedimientos.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Procedure", "SuperPro Unit Model", "Mode", "MILP v15 Size", "Cycle / Hours", "Temp / Conditions", "Key Specification"])
        w.writerows(procs)

    streams = [
        ("Rejected pineapple fruit (inlet)", pr["fruta_t"], "t/yr"),
        ("Whole-plant pineapple leaves (inlet)", pr["hojas_t"], "t/yr"),
        ("Panela cane sugar supplement (inlet)", pr["azucar_t"], "t/yr"),
        ("Clarified pulp must", pr["mosto_m3"], "m3/yr"),
        ("Classic pineapple wine 8.33% v/v (sold)", pr["vino_bot_m3"], "m3/yr"),
        ("Classic wine bottles (750 mL)", pr["botellas_clasico"], "bottles/yr"),
        ("W1 Dealcoholized wine <0.5% v/v", pr["w1_out_m3"], "m3/yr"),
        ("Base 5% w/v pineapple vinegar (total)", pr["vinagre_base_m3"], "m3/yr"),
        ("Bulk 5% vinegar (sold)", pr["vinagre_granel_m3"], "m3/yr"),
        ("V1 Balsamic glaze (4.00% AcOH, sold)", pr["v1_out_m3"], "m3/yr"),
        ("V2/V3 Oak-aged gourmet vinegar (sold)", pr["v23_out_m3"], "m3/yr"),
        ("Dietary pineapple peel flour (total)", pr["harina_prod_t"], "t/yr"),
        ("Dietary flour sold externally", pr["harina_vendida_t"], "t/yr"),
        ("Dietary flour routed internally to V2/V3", pr["harina_a_v23_t"], "t/yr"),
        ("Net ZNI electricity (diesel + biogas)", pr["elec_net_kWh"] / 1000.0, "MWh/yr"),
        ("Net LPG process heat", pr["heat_glp_MJ"] / 1000.0, "GJ/yr"),
        ("Biomass boiler + Pinch heat", (pr["heat_boiler_MJ"] + pr["heat_pinch_MJ"]) / 1000.0, "GJ/yr"),
        ("Process water + CIP", pr["water_t"], "m3/yr"),
    ]
    with open(os.path.join(SUPERPRO_DIR, "corrientes.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Stream", "Annual Flow", "Unit"])
        w.writerows([(a, round(b, 2), u) for a, b, u in streams])

    checks = [
        ("Classic wine output (m3/yr)", pr["vino_bot_m3"], "±3%"),
        ("Base 5% vinegar output (m3/yr)", pr["vinagre_base_m3"], "±3%"),
        ("V1 Balsamic glaze output (m3/yr, 4.00% AcOH)", pr["v1_out_m3"], "±3%"),
        ("V2/V3 Oak-aged gourmet output (m3/yr)", pr["v23_out_m3"], "±3%"),
        ("Dietary flour total (t/yr)", pr["harina_prod_t"], "±5%"),
        ("Net electricity demand (MWh/yr)", pr["elec_net_kWh"] / 1000.0, "±15%"),
        ("Net LPG heat duty (GJ/yr)", pr["heat_glp_MJ"] / 1000.0, "±15%"),
        ("P-404 peak cooling load (kW, 7-EDO)", st2["p404_7ode"]["chiller_normal"]["HG_max_kw"], "±10%"),
        ("Peak plant electrical power (kW, DES VBA Off-Peak P95)", st2["des_peak_may"][1]["peak_kw_p95"], "±10%"),
        ("Stage-2 Certified FCI (MM COP 2026)", st2["certified_e2_tea"]["FCI_E2_MM"], "±10%"),
    ]
    with open(os.path.join(SUPERPRO_DIR, "verificacion.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Verification Indicator", "Python v15 Certified Value", "SuperPro Designer Value", "Diff (%)", "Tolerance"])
        w.writerows([(a, round(b, 2), "", "", c) for a, b, c in checks])

    readme = f"""# SuperPro Designer Verification Package — Unified Biorefinery v15

Generated directly from `results/v15/cifras_v15.json` (`central_v15` flagship design, Stage-2 ZNI Certified).
Follows Stage 2 of Bertran, Tula & Gani (2022) and Foo (2023, Ch. 10–11).

## Canonical Design Basis (Locked)
- Currency & Cost Index: TRM = 4,150 COP/USD | CEPCI 2026 = 800 | Lang factor = 3.14 (Sinnott–Towler / Burk)
- Feedstock processed: {pr['fruta_t']:,.1f} t/yr rejected fruit + {pr['hojas_t']:,.1f} t/yr whole-plant leaves (20.7 kg EtOH/t leaf juice)
- Legal compliance: Full Law 1816/2016 excise on all wine >2.5° (no Bag-in-Box exemption); V1 at 4.00% AcOH (NTC 2188).
- ZNI Dynamic Certification: P-404 sized at {st2['acetifier_nom_m3']:.0f} m³ with 7.5 °C chiller (HL/HG = {st2['p404_7ode']['chiller_normal']['HL_HG_ratio']:.2f}) and UPS/ATS <= 30 s.
- Stage-2 Certified Economics: FCI = {st2['certified_e2_tea']['FCI_E2_MM']:,.1f} MM COP | NPV = {st2['certified_e2_tea']['NPV_E2_MM']:,.1f} MM COP | MIRR = {st2['certified_e2_tea']['MIRR_E2_pct']:.2f}%.

## Instructions
1. Create a Batch/Semi-continuous process in SuperPro Designer with 6 sections: **Front-End & Pulp**, **Winery (Classic + W1)**, **Peel & Flour**, **Vinegar & Specialties (V1 + V2/V3)**, **Whole-Plant Leaves**, and **ZNI Utilities & Pinch**.
2. Populate unit procedures from `procedimientos.csv` and annual feeds/outputs from `corrientes.csv`.
3. Run the mass/energy balance & batch schedule; record SuperPro outputs in `verificacion.csv` against the listed tolerances.
"""
    with open(os.path.join(SUPERPRO_DIR, "LEEME_SuperPro_v15.md"), "w", encoding="utf-8") as fh:
        fh.write(readme)
    print(f"  Generated SuperPro v15 package in {SUPERPRO_DIR}", flush=True)


def generate_mga_and_doe(db: dict):
    sol = db["A_core"]["central_v15"]
    st2 = db["H_stage2_dynamic"]["central_v15"]
    soc = db["J_carr_multiscale_social"]["social_central_v15"]
    pr = sol["products"]
    tea = sol["tea"]
    ce2 = st2["certified_e2_tea"]
    vb = sol["ledger"]["var_breakdown_MM"]

    wb = Workbook()
    # --- Sheet 1: Evaluacion Financiera (Pre-RPC, Market Prices, WACC 10%) ---
    ws1 = wb.active
    ws1.title = "Evaluacion_Financiera"
    ws1["A1"] = "DNP MGA Web Fase II — Evaluación Financiera (Precios de Mercado, COP 2026)"
    ws1["A1"].font = H1
    ws1["A2"] = "Diseño Certificado v15 (Bajo Atrato, Chocó: Riosucio / Carmen del Darién — ZOMAC / PDET / ZNI)"

    fin_rows = [
        ("Parámetro / Indicador Financiero", "Valor", "Unidad", "Fuente / Regla"),
        ("Inversión de Capital Fijo Etapa 1 (FCI E1)", ce2["FCI_E1_MM"], "MM COP", "MILP v15 + Lang 3.14 (Burk / Sinnott-Towler)"),
        ("Refuerzos Dinámicos ZNI Etapa 2 (Delta FCI E2)", st2["stage2_upgrades"]["d_fci_total_MM"], "MM COP", "UPS/ATS <30 s + Chiller 7.5 C + surge roble"),
        ("Inversión de Capital Fijo Certificada (FCI E2)", ce2["FCI_E2_MM"], "MM COP", "FCI E1 + Delta FCI E2"),
        ("Capital de Trabajo (incl. inventario 30 d V2/V3)", tea["WC_MM"], "MM COP", "1 mes OPEX + 1 mes guarda roble"),
        ("Ingresos Anuales Brutos (año 2–10, 95% vendido)", tea["revenue_MM"], "MM COP/año", "Vino clásico + vinagre granel + V1 + V2/V3 + harina"),
        ("Impuesto Departamental al Consumo (Ley 1816/2016)", vb["wine_tax_pack"] * 0.68, "MM COP/año", "Pago real al Depto. del Chocó (sin exención ilegal BiB)"),
        ("Costos Variables Totales (MP + tax + empaque + util)", tea["var_MM"], "MM COP/año", "Incluye fruta, acopio hojas, flete fluvial, energía ZNI"),
        ("Costos Fijos Operativos (nómina + mant. + seguros)", tea["fixed_MM"], "MM COP/año", "Nómina legal colombiana + 5% mant. + 3% seguros"),
        ("EBITDA Anual Estabilizado (año 2–10)", tea["ebitda_MM"], "MM COP/año", "Ingresos - Costos Variables - Costos Fijos"),
        ("Tasa de Descuento Financiera (real)", 0.10, "/año", "WACC real sin apalancamiento (Burk)"),
        ("VPN Financiero Certificado Etapa 2 (NPV_F)", ce2["NPV_E2_MM"], "MM COP", "Horizonte 10 años, renta 35%, rampa año 1 = 50%"),
        ("MIRR Financiera Certificada Etapa 2", ce2["MIRR_E2_pct"] / 100.0, "%", "Tasa interna de retorno modificada"),
        ("VPN Financiero bajo Estrés Fluvial 16 h", ce2["NPV_E2_fluvial16h_MM"], "MM COP", "DES-INOSIM N=30 CRN tránsito fluvial 16 ± 4 h"),
    ]
    for r_i, row in enumerate(fin_rows, start=4):
        for c_i, val in enumerate(row, start=1):
            cell = ws1.cell(row=r_i, column=c_i, value=val)
            if r_i == 4:
                cell.font = BOLD; cell.fill = HDR_FILL
            elif c_i == 2 and isinstance(val, (int, float)):
                cell.number_format = PCT if row[2] in ("%", "/año") else DEC1
    ws1.column_dimensions["A"].width = 50; ws1.column_dimensions["B"].width = 16
    ws1.column_dimensions["C"].width = 14; ws1.column_dimensions["D"].width = 48

    # --- Sheet 2: Evaluacion Economica y Social (DNP RPC + Excise Transfer + Carbon + 9% SDR Res. 1092/2022) ---
    ws2 = wb.create_sheet("Evaluacion_Economica_Social")
    ws2["A1"] = "DNP MGA Web Fase II — Evaluación Económica y Social (TSD = 9% Real, Res. DNP 1092 de 2022)"
    ws2["A1"].font = H1
    ws2["A2"] = "Separación estricta MGA: impuestos indirectos = transferencia fiscal neta (costo económico 0); GWP neto positivo = costo social ambiental (250k COP/t)."

    # DNP RPC conversion factors (DNP 2023 Documento Conceptual MGA Web)
    rpc_capex = 0.82     # Weighted traded/domestic CAPEX RPC (DNP, 2023)
    rpc_unsk = 0.60      # Unskilled rural labor RPC (Chocó structural underemployment)
    rpc_dom = 0.85       # Domestic agricultural inputs RPC (DNP, 2023)
    scc_cop_t = 250_000.0  # Social Cost of Carbon (~60 USD/t * 4,150 COP/USD)
    sdr = 0.09           # Official DNP Social Discount Rate (Resolución DNP 1092 de 2022, 9% real)

    from scipy.optimize import brentq

    def _eval_mga(tea_dict, pr_dict, vb_dict, fci_in_mm):
        fci_e = fci_in_mm * rpc_capex
        exc_tr = vb_dict["wine_tax_pack"] * 0.68
        var_e = (tea_dict["var_MM"] - exc_tr) * rpc_dom
        fix_e = tea_dict["labor_MM"] * rpc_unsk + (tea_dict["fixed_MM"] - tea_dict["labor_MM"]) * rpc_capex
        rev_e = tea_dict["revenue_MM"] * 0.95
        gwp_av = pr_dict["gwp_base_t"] - pr_dict["gwp_proc_t"]  # negative when net emitter (social cost)
        carb_mm = gwp_av * scc_cop_t / 1e6
        eb_e = rev_e - var_e - fix_e + carb_mm
        cfs = [-0.5 * fci_e] + [(0.5 * eb_e - 0.5 * fci_e) if yr == 1 else eb_e for yr in range(1, 11)]
        vpns_v = sum(cf / ((1.0 + sdr) ** t) for t, cf in enumerate(cfs))
        try:
            tirs_v = brentq(lambda r: sum(cf / ((1.0 + r) ** t) for t, cf in enumerate(cfs)), -0.25, 2.5)
        except Exception:
            tirs_v = float("nan")
        rbc_v = sum(max(c, 0) / (1 + sdr) ** t for t, c in enumerate(cfs)) / abs(sum(min(c, 0) / (1 + sdr) ** t for t, c in enumerate(cfs)))
        return dict(
            fci_econ_MM=round(fci_e, 1), excise_transfer_MM=round(exc_tr, 1),
            rev_econ_MM=round(rev_e, 1), var_econ_MM=round(var_e, 1), fix_econ_MM=round(fix_e, 1),
            carbon_ext_MM=round(carb_mm, 1), econ_ebitda_MM=round(eb_e, 1),
            sdr_pct=round(sdr * 100.0, 1), vpns_MM=round(vpns_v, 1),
            tirs_pct=round(tirs_v * 100.0, 2), rbc=round(rbc_v, 2),
        )

    c_ns = db["A_core"]["central_no_spec"]
    mga_base = _eval_mga(c_ns["tea"], c_ns["products"], c_ns["ledger"]["var_breakdown_MM"], c_ns["tea"]["FCI_MM"])
    mga_spec = _eval_mga(tea, pr, vb, ce2["FCI_E2_MM"])

    econ_rows = [
        ("Concepto Económico / Social (DNP MGA — Res. 1092/2022)", "Caso Base (Sin Esp.)", "Escenario Especialidades", "Unidad", "RPC / Justificación DNP"),
        ("FCI Económico (ajustado por RPC 0.82)", mga_base["fci_econ_MM"], mga_spec["fci_econ_MM"], "MM COP", "DNP (2023); excluye impuestos indirectos"),
        ("Transferencia Fiscal: Impuesto al Consumo (Ley 1816)", mga_base["excise_transfer_MM"], mga_spec["excise_transfer_MM"], "MM COP/año", "Costo económico = 0 (renta departamental Chocó)"),
        ("Beneficios Económicos Brutos (producción)", mga_base["rev_econ_MM"], mga_spec["rev_econ_MM"], "MM COP/año", "RPC producción = 0.95 (Escenario sujeto a mercado [S])"),
        ("Costos Variables Económicos (excl. transferencia)", mga_base["var_econ_MM"], mga_spec["var_econ_MM"], "MM COP/año", "RPC insumos agroindustriales = 0.85"),
        ("Costos Fijos Económicos (MO no calificada RPC 0.60)", mga_base["fix_econ_MM"], mga_spec["fix_econ_MM"], "MM COP/año", "Subempleo rural estructural Bajo Atrato"),
        ("Externalidad Climática Neta (costo si GWP_net > 0)", mga_base["carbon_ext_MM"], mga_spec["carbon_ext_MM"], "MM COP/año", "Precio sombra ~60 USD/t (250k COP/t); negativo = costo social"),
        ("Flujo Económico Neto Anual (año 2–10)", mga_base["econ_ebitda_MM"], mga_spec["econ_ebitda_MM"], "MM COP/año", "Pre-impuesto de renta (transferencia fiscal)"),
        ("Tasa Social de Descuento (TSD — Res. DNP 1092/2022)", sdr, sdr, "/año", "Parámetro normativo oficial vigente DNP (9% real)"),
        ("Valor Presente Neto Económico/Social (VPNS)", mga_base["vpns_MM"], mga_spec["vpns_MM"], "MM COP", "Criterio MGA: VPNS > 0"),
        ("Tasa Interna de Retorno Económica/Social (TIRS)", mga_base["tirs_pct"] / 100.0, mga_spec["tirs_pct"] / 100.0, "%", "Criterio MGA: TIRS > 9% (escenario esp. sujeto a [S])"),
        ("Relación Beneficio / Costo Social (RBC)", mga_base["rbc"], mga_spec["rbc"], "x", "Criterio MGA: RBC > 1.0"),
    ]
    for r_i, row in enumerate(econ_rows, start=4):
        for c_i, val in enumerate(row, start=1):
            cell = ws2.cell(row=r_i, column=c_i, value=val)
            if r_i == 4:
                cell.font = BOLD; cell.fill = HDR_FILL
            elif r_i in (13, 14) and c_i in (1, 2, 3):
                cell.font = BOLD; cell.fill = ACCENT_FILL
            if c_i in (2, 3) and isinstance(val, (int, float)):
                cell.number_format = PCT if row[3] in ("%", "/año") else DEC1
    ws2.column_dimensions["A"].width = 50; ws2.column_dimensions["B"].width = 18
    ws2.column_dimensions["C"].width = 22; ws2.column_dimensions["D"].width = 12
    ws2.column_dimensions["E"].width = 50

    # --- Sheet 3: Impacto Territorial ZOMAC / PDET ---
    ws3 = wb.create_sheet("Impacto_Territorial_ZOMAC")
    ws3["A1"] = "Indicadores Sociales y Territoriales — Bajo Atrato (Riosucio / Carmen del Darién)"
    ws3["A1"].font = H1
    soc_rows = [
        ("Indicador Territorial (Heinzle et al., 2006)", "Escenario Central (500k bot)", "Escala B Completa (6,146 t)", "Unidad"),
        ("Empleos directos en planta (operarios + ingeniero)", soc["jobs_plant"], db["J_carr_multiscale_social"]["social_scale_b"]["jobs_plant"], "empleos"),
        ("Empleos rurales en acopio de hojas", soc["jobs_leaf_harvest"], db["J_carr_multiscale_social"]["social_scale_b"]["jobs_leaf_harvest"], "empleos"),
        ("Empleos totales permanentes", soc["jobs_total"], db["J_carr_multiscale_social"]["social_scale_b"]["jobs_total"], "empleos"),
        ("Pagos directos a campesinos por fruta de rechazo", soc["fruit_payments_MM"], db["J_carr_multiscale_social"]["social_scale_b"]["fruit_payments_MM"], "MM COP/año"),
        ("Pagos directos por servicio de acopio de hojas", soc["leaf_payments_MM"], db["J_carr_multiscale_social"]["social_scale_b"]["leaf_payments_MM"], "MM COP/año"),
        ("Masa salarial retenida en el territorio", soc["local_wages_MM"], db["J_carr_multiscale_social"]["social_scale_b"]["local_wages_MM"], "MM COP/año"),
        ("Compras locales de insumos", soc["local_purchases_MM"], db["J_carr_multiscale_social"]["social_scale_b"]["local_purchases_MM"], "MM COP/año"),
        ("Valor Económico Total Retenido en el Territorio", soc["value_retained_MM"], db["J_carr_multiscale_social"]["social_scale_b"]["value_retained_MM"], "MM COP/año"),
        ("Valor retenido por tonelada de fruta procesada", soc["value_per_t_fruit_COP"], db["J_carr_multiscale_social"]["social_scale_b"]["value_per_t_fruit_COP"], "COP/t fruta"),
    ]
    for r_i, row in enumerate(soc_rows, start=3):
        for c_i, val in enumerate(row, start=1):
            cell = ws3.cell(row=r_i, column=c_i, value=val)
            if r_i == 3:
                cell.font = BOLD; cell.fill = HDR_FILL
            elif c_i in (2, 3) and isinstance(val, (int, float)):
                cell.number_format = DEC1
    ws3.column_dimensions["A"].width = 48; ws3.column_dimensions["B"].width = 24
    ws3.column_dimensions["C"].width = 24; ws3.column_dimensions["D"].width = 16

    # --- Sheet 4: Hoja de Ruta Experimental DoE (Phase 1: 12-Month Pre-FID WP1-WP8) ---
    ws4 = wb.create_sheet("DoE_WP1_WP8_GoNoGo")
    ws4["A1"] = "Phase 1 (12-Month Pre-FID) Experimental Validation Roadmap (DoE WP1–WP8) & Go/No-Go Gates"
    ws4["A1"].font = H1
    doe_rows = [
        ("WP", "Work Package", "Months", "Experimental Design (DoE)", "Key Parameter Validated", "Go / No-Go Criterion"),
        ("WP1", "Whole-Plant Feedstock & Residue Characterization", "M1–M3", "Stratified 4-quarter sampling (Chocó tabugana & la chocoana cultivars + pesticide residue screen)", "Fruit 45/30/10/15%, sugar titer (resolving 158.8 g/L), leaf density (t/ha), crown LHV_ar", "Fermentable sugar >= 115 g/L; pesticide residues < MRL; crown LHV_ar >= 1,800 MJ/t"),
        ("WP2", "Whole-Plant Leaf-Juice Fermentation & Safety", "M2–M5", "2^3 factorial (pasteurization x K. marxianus x DAP) in 5 L bioreactors + food-safety screen", "Actual leaf-juice EtOH yield (6.5 vs 11.1 vs 20.7 kg/t) & INVIMA food-grade eligibility", "Confirmed yield >= 11.1 kg/t & zero agrochemical carryover"),
        ("WP3", "Green Carrageenan Bromelain Recovery (Option B)", "M3–M6", "CCD (pH 4.0-5.5 x carrageenan 0.15-0.35% x T 4-15 C); Kjeldahl TN + CDU activity", "Active protein (1.32 vs 3.00 g/L) & SD retention (>=85%)", "Active protein >= 2.2 g/L & >= 1,200 GDU/g (else defer Option B)"),
        ("WP4", "W1 Vacuum Dealcoholization (<0.5% v/v)", "M4–M7", "Vacuum rectification trials (40-50 C, 60-100 mbar) + GC-MS aroma + consumer market test", "Residual EtOH < 0.45% v/v; yield >= 92%; verified commercial price", "EtOH < 0.50% & confirmed off-take price/volume"),
        ("WP5", "V1 Balsamic Formulation & V2/V3 Certified Oak", "M5–M8", "Culinary syrup Brix/acidity map; 30-d FSC/FDA toasted oak (Q. petraea/Q. alba) + 0.5% own fiber", "NTC 2188 4.00% AcOH floor; 180-d suspension stability", "Zero phase separation & NTC 2188 microbiological compliance"),
        ("WP6", "Pilot ZNI Thermal & Aeration-Cut Audit", "M6–M9", "500 L acetator controlled 5-60 s air-cut + 7.5 C glycol loop test (benchmark vs Emde 2017)", "6-ODE mortality/productivity curve & HL/HG >= 1.25", "ATS transfer <= 15 s; full productivity recovery after 15 s cut"),
        ("WP7", "INVIMA Sanitary Registry & DIAN Tariff Ruling", "M7–M11", "INVIMA dossiers (incl. leaf-juice vinegar identity & panela labeling) + binding DIAN ruling", "Written tariff classification for W1 (<0.5%) & specialty vinegars", "Official DIAN ruling confirming 0% liquor excise & INVIMA approval"),
        ("WP8", "Atrato Siting, EPC Quotes & Financial Close", "M10–M12", "Atrato river bathymetry/flood hydrology, vendor EPC quotes (+/-15%), MGA Phase III, off-take MoUs", "Updated FCI, bulk-vinegar freight & >=60% contracted demand", "Base-case NPV > 0 & verified demand -> GO Phase 2 (2027-2030 build)"),
    ]
    for r_i, row in enumerate(doe_rows, start=3):
        for c_i, val in enumerate(row, start=1):
            cell = ws4.cell(row=r_i, column=c_i, value=val)
            if r_i == 3:
                cell.font = BOLD; cell.fill = HDR_FILL
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in [("A", 8), ("B", 34), ("C", 10), ("D", 38), ("E", 34), ("F", 38)]:
        ws4.column_dimensions[col].width = w

    wb.save(MGA_PATH)
    print(f"  Generated DNP MGA Phase II (9% SDR, Res. 1092/2022) + DoE WP1-WP8 workbook: {MGA_PATH}", flush=True)
    # The thesis base case uses the private-to-social bridge (puente_social_acv.py). Once that block exists,
    # the workbook is rebuilt on the base case with DNP accounting price ratios; the values returned below
    # stay as the earlier uniform-ratio appraisal ("as published in v3") that the bridge compares against.
    if "V_alcance_acv_social" in db:
        import generar_mga_caso_base as GM
        GM.build(db, MGA_PATH)
        print(f"  Rebuilt {MGA_PATH} on the base case with the private-to-social bridge", flush=True)
    return dict(
        base_no_spec=mga_base,
        exploratory_spec=mga_spec,
        fci_econ_MM=mga_base["fci_econ_MM"],
        vpns_MM=mga_base["vpns_MM"],
        tirs_pct=mga_base["tirs_pct"],
        excise_transfer_MM=mga_base["excise_transfer_MM"],
        carbon_benefit_MM=mga_base["carbon_ext_MM"],
        sdr_pct=9.0,
    )


if __name__ == "__main__":
    db = json.load(open(RES_JSON, encoding="utf-8"))
    generate_superpro_v15(db)
    mga_res = generate_mga_and_doe(db)
    db["L_mga_social_summary"] = mga_res
    with open(RES_JSON, "w", encoding="utf-8") as fh:
        json.dump(db, fh, indent=2, default=float, ensure_ascii=False)
    print("  MGA Base No-Spec (9% SDR):", mga_res["base_no_spec"])
    print("  MGA Exploratory Spec (9% SDR):", mga_res["exploratory_spec"])
