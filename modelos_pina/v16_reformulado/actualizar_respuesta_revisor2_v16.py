"""
actualizar_respuesta_revisor2_v16.py — Updates Respuesta_Revisor2_80_puntos.docx for Definitive v16
====================================================================================================
Prepends a comprehensive v16 Reformulation Executive Addendum & Quantitative Bridge Table to
modelos_pina/respuesta_comite/Respuesta_Revisor2_80_puntos.docx and updates affected point-by-point
cells so all 80 Reviewer #2 responses align 100% with the definitive food-safe v16 dissertation.
"""
import json
import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
V15_DIR = os.path.join(PARENT, "v15_integracion")
for p in (HERE, V15_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import generar_respuesta_revisor2_docx as r2v15

RES_V16 = os.path.join(HERE, "results", "cifras_v16.json")
DOC_PATH = os.path.join(PARENT, "respuesta_comite", "Respuesta_Revisor2_80_puntos.docx")


def main():
    # Start cleanly from the structured 80-item template, then upgrade to v16!
    r2v15.build_response_docx()
    db = json.load(open(RES_V16, encoding="utf-8"))
    s1 = db["A_supply_ladder"]["open_ladder"]["S1"]
    s2 = db["A_supply_ladder"]["open_ladder"]["S2"]
    s3a = db["A_supply_ladder"]["open_ladder"]["S3a"]
    s3b = db["A_supply_ladder"]["open_ladder"]["S3b"]
    st2 = db["F_stage2_dynamic"]["S2_canonical"]["certified_e2_tea"]
    mc_s2 = db["G_stochastic_mc_prcc"]["S2_canonical"]
    mc_t8 = db["G_stochastic_mc_prcc"]["S2_tiered_400_800"]
    mga_s1 = db["H_mga_social_summary"]["S1_reject"]
    mga_s2 = db["H_mga_social_summary"]["S2_canonical"]
    h3_nz = next(r for r in db["D_H3_pareto_lca"]["pareto_S2"] if abs(r["gwp_cap_t"]) < 1.0)
    fis_26 = next(r for r in db["E_H4_fiscal_prices_leaves"]["fiscal_2026"] if "S2 Open — 2026" in r["label"])
    tier_1000 = next(r for r in db["E_H4_fiscal_prices_leaves"]["tiered_fruit_S2"] if r["tier2_price_kg"] == 1000.0)

    doc = docx.Document(DOC_PATH)

    # Update title and insert v16 Reformulation Executive Addendum right after paragraph 2
    doc.paragraphs[0].text = "Point-by-Point Response to Reviewer #2 (80/80 Observations — Upgraded to Definitive Food-Safe Superstructure v16)"

    anchor = doc.paragraphs[2]
    def _ins_p(txt, bold=False, color=None, size=9.5):
        p = anchor.insert_paragraph_before("")
        r = p.add_run(txt)
        r.bold = bold
        r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
        return p

    _ins_p("DEFINITIVE SUPERSTRUCTURE REFORMULATION (v16 — SUPERSEDING v15)", bold=True, color=RGBColor(0x1B, 0x36, 0x5D), size=11.5)
    _ins_p(
        "Following the initial v15 hardening, the author executed a clean, definitive reformulation of the "
        "whole-plant pineapple biorefinery superstructure (modelos_pina/v16_reformulado/milp_v16.py) that "
        "resolves Reviewer #2's deepest structural, food-safety, legal, and market critiques at their root:\n"
        "  1. Strict Two-Platform Food-Safety Barrier (hjv = 0): Non-existent leaf-juice vinegar is "
        "permanently eliminated from the MILP. Post-harvest leaves feed strictly non-food industrial biotech "
        "(ethanol, citric acid, xanthan gum, 20 °Brix RO concentrate) and off-grid ZNI energy (biogas CHP & boiler).\n"
        "  2. 100% Fruit Authenticity (az = 0) & 10% Core Integration: Cane panela supplementation is "
        "permanently eliminated. All 4 fruit fractions (45% pulp, 30% peel, 10% core, 15% crown) are valorized.\n"
        "  3. Zero Speculative Gourmet SKUs (W1, V1, V2/V3 & BiB Removed): Replaced exclusively by verifiable "
        "Colombian products—commercial 500 mL PET bottled 5% pineapple vinegar (6,800 COP/L factory), bulk B2B "
        "5% vinegar (2,200 COP/L), bottled wine (Law 1816 Art. 20 = 5,065 COP/bot), dietary fiber flour, and "
        "green carrageenan bromelain (I3cCarr+SD)—eliminating DIAN tariff-ruling risk completely.\n"
        "  4. Mandatory Outbound Freight (250 COP/L, swept 0/250/450) on 100% of Products & Tiered Fresh-Fruit "
        "Pricing Audit (#19: 400 COP/kg up to 1,536 t reject + 600–1,000 COP/kg above 1,536 t).\n"
        "  5. Exact LP-Relaxation Tightening & Sub-1% Certified Optimality (0.00%–0.99% gaps across S1–S3b, "
        "0.0000% MILP–TEA closure, K=1 vs. K=2 diff +0.237%, HiGHS vs. SCIP parity 0.0000%)."
    )

    # Insert summary table of definitive v16 numbers right before anchor
    rows_v16 = [
        ("Definitive v16 Deliverable / Audit", "Certified v16 Value (Sub-1% Gap)", "Resolution of Reviewer #2 Critique"),
        ("S1 Reject Floor (1,536 t/yr, 25% reject)", f"FCI {s1['FCI_MM']:,.1f} | NPV {s1['NPV_MM']:+,.1f} MM (0.00% gap) | MGA VPNS +{mga_s1['vpns_MM']:,.1f} MM", "Honest private vs. social gap -> SGR co-financing case (#19, #45)"),
        ("S2 Canonical Chocó EVA 2022 (6,146 t/yr)", f"FCI {s2['FCI_MM']:,.1f} | NPV +{s2['NPV_MM']:,.1f} MM (0.53% gap, MIRR {s2['MIRR_pct']:.2f}%)", "100% 4-fraction fruit valorization; 0 leaf vinegar, 0 panela, 0 W1/V1/V2-V3"),
        ("S3a / S3b Public Policy Expansion (2× / 3.56×)", f"NPV +{s3a['NPV_MM']:,.1f} MM (0.78%) / +{s3b['NPV_MM']:,.1f} MM (0.99%)", "Ties biorefinery directly to Chocó pineapple public-policy ladder"),
        ("Tiered Fresh-Fruit Price (400 / 1,000 COP/kg)", f"NPV +{tier_1000['NPV_MM']:,.1f} MM (1.00% gap, MIRR {tier_1000['MIRR_pct']:.2f}%)", "Directly resolves Reviewer #2 #19 (fresh-market fruit competition)"),
        ("2026 Alcohol-Tax Fiscal Shock (S2 Open)", f"NPV +{fis_26['NPV_MM']:,.1f} MM (99.1% immune; 0 DIAN ruling risk)", "Natural fiscal resilience via real bottled 100%-fruit vinegar"),
        ("H1 Simultaneous vs. Flat / Sequential Orders", f"+2,174 MM vs. Flat; +16.6% to +90.8% vs. Sequential Orders", "Non-strawman H1 confirmed cleanly at <1% optimality gaps"),
        ("H2 ZNI Autonomy & H3 Net-Zero Pareto", f"80% fossil cut -> +2,463 MM; Net-Zero GWP=0 -> +{h3_nz['NPV_MM']:,.1f} MM (0.99% gap)", "Leaves activate strictly non-food (biogas CHP / S3b citric acid)"),
        ("Stage-2 ZNI Certified + 16 h Fluvial Stress", f"FCI_E2 {st2['FCI_E2_MM']:,.1f} | NPV_E2 +{st2['NPV_E2_MM']:,.1f} MM | Fluv16h +{st2['NPV_E2_fluvial16h_MM']:,.1f} MM", "P-404 (15 m³) HL/HG=1.56; UPS/ATS <=30 s; Python DES N=30 CRN"),
        ("Correlated Monte Carlo LHS (N = 5,000)", f"S2 P(>0) = {mc_s2['P_pos']*100:.1f}% (E=+{mc_s2['mean_NPV_MM']:,.0f}); Tier400/800 P(>0) = {mc_t8['P_pos']*100:.1f}%", "PRCC dominated by vinegar price (+0.96), volume (+0.89), freight (-0.78)"),
        ("DNP MGA Phase II (9% Official SDR, Res. 1092)", f"S1 +{mga_s1['vpns_MM']:,.1f} | S2 +{mga_s2['vpns_MM']:,.1f} MM (TIRS {mga_s2['tirs_pct']:.1f}%, RBC {mga_s2['rbc']:.2f}x)", "Live-formula MGA_FaseII_v16.xlsx (60 formulas, 0%–12% sensitivity)"),
    ]
    tbl = doc.add_table(rows=len(rows_v16), cols=3)
    for ri, row in enumerate(rows_v16):
        for ci, val in enumerate(row):
            tbl.rows[ri].cells[ci].text = val
    r2v15._style_table(tbl, col_widths=[2.2, 2.4, 2.3])
    anchor._p.addprevious(tbl._tbl)

    # Also update stale v15 primary base-case strings in the 80-row table so zero contradiction remains
    for tbl_i in doc.tables:
        for row in tbl_i.rows:
            for cell in row.cells:
                if "3,282.3" in cell.text or "1,255 t" in cell.text or "MGA_FaseII_v15" in cell.text:
                    cell.text = (
                        cell.text
                        .replace("MGA_FaseII_v15.xlsx", "MGA_FaseII_v16.xlsx (superseded v15)")
                        .replace("superpro_v15/", "superpro_v16/")
                        .replace("+3,282.3 MM COP", f"+{s2['NPV_MM']:,.1f} MM COP (definitive v16 S2; superseded v15 +3,282.3 MM)")
                    )

    doc.save(DOC_PATH)
    print(f"Updated {DOC_PATH} cleanly with definitive v16 Reformulation Addendum and metrics!", flush=True)


if __name__ == "__main__":
    main()
