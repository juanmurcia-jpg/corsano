from dataclasses import dataclass, replace
from typing import Dict, List, Optional
import numpy as np
from scipy.stats import t as student_t
import matplotlib.pyplot as plt

from .tea import EquipmentCostItem, TEAParameters, TEAScenarioResult, build_escala_b_catalog, run_tea_analysis, _compute_irr, _compute_mirr
from ..operacion.mc_des import MCScenarioDESResult


@dataclass
class CoupledCAPEXConfig:
    """Incremental PEC cost parameters [MM COP] for closed-loop DES -> CAPEX/OPEX -> TEA coupling."""
    crown_press_pec_mm: float = 145.0          # P-503P Screw press dewatering crowns (80% -> 50% H2O) [C/S]
    extra_cip_skid_pec_mm: float = 160.0       # 2nd automated CIP skid [C/S]
    uf2_cold_buffer_pec_mm: float = 65.0       # Refrigerated 1,500 L holding tank before P-306 [C/S]
    redundant_ats_pec_mm: float = 110.0        # Redundant <5 s ATS + dual backup starter for P-404 [C/S]
    zni_genset_pec_mm_per_kw: float = 2.8      # Marginal ZNI genset + switchgear PEC [MM COP / kWe] [S]
    chiller_pec_mm_per_kw_th: float = 1.8      # Marginal tropical chiller PEC [MM COP / kW_th] [S]
    zero_run_reinoc_cost_mm: float = 1.5       # Culture re-inoculation & off-spec disposal per zero-run [MM COP] [S]
    holiday_shift_opex_mm_yr: float = 10.5     # Art. 179 CST (+75% surcharge), 6 ops x 12 h x 5 peak holidays/yr [T/S]
    peak_months_equiv_factor: float = 4.64     # EVA 2022 5 peak months (2,971 t) / May (640 t) [T]


@dataclass
class CoupledScenarioTEAResult:
    scenario_name: str
    short_label: str
    pec_total_mm: float
    delta_pec_vs_base_mm: float
    fci_total_mm: float
    delta_fci_vs_base_mm: float
    capex_breakdown_mm: Dict[str, float]
    mean_annual_spoilage_t: float
    mean_annual_zero_runs: float
    mean_spoilage_rev_loss_mm_yr: float
    mean_zerorun_loss_mm_yr: float
    holiday_surcharge_mm_yr: float
    # Full N-replication TEA distributions
    npv_samples_mm: np.ndarray
    ebitda_samples_mm: np.ndarray
    mirr_samples_pct: np.ndarray
    mean_npv_mm: float
    ci95_npv_half_mm: float
    p5_npv_mm: float
    p95_npv_mm: float
    mean_mirr_pct: float
    mean_ebitda_mm: float
    # Paired CRN Delta NPV vs Esc. 1 Base Realista
    delta_npv_vs_base_mean_mm: float
    delta_npv_vs_base_ci95_lo: float
    delta_npv_vs_base_ci95_hi: float
    delta_npv_significant_95: bool
    incremental_payback_yr: Optional[float]


def _eval_coupled_dcf_single(
    tea_base_rig: TEAScenarioResult,
    p: TEAParameters,
    fci_mm: float,
    mem_pec_mm: float,
    fruit_t_yr: float,
    annual_spoilage_t: float,
    annual_zero_runs: float,
    holiday_surcharge_mm_yr: float,
    zero_run_reinoc_mm: float,
    vinegar_batch_m3: float = 3.8026,
) -> Dict[str, float]:
    """
    Computes exact 10-year DCF adjusting revenues, variable packaging/excise,
    zero-run vinegar losses, holiday surcharges, and FCI-dependent fixed OPEX
    (maintenance, insurance, depreciation) on the rigorous thermodynamic base.
    """
    eff_frac = max(0.50, 1.0 - annual_spoilage_t / fruit_t_yr)
    # Revenue losses:
    # 1. Perishable fruit spoilage cuts saleable output of all 4 products by (1 - eff_frac)
    #    (while fruit purchase OPEX remains 100% since fruit already arrived at plant gate!)
    # 2. P-404 zero-runs destroy vinegar batches (3.8026 m3/event * 2,200 COP/L * 0.95 sold)
    spoil_rev_loss_mm = tea_base_rig.net_revenue_mm_cop * (1.0 - eff_frac)
    vin_lost_rev_mm = (annual_zero_runs * vinegar_batch_m3 * 1000.0 * p.fraction_sold * p.vinegar_price_cop_l) / 1e6
    zerorun_reinoc_mm = annual_zero_runs * zero_run_reinoc_mm

    net_rev_adj = max(0.0, tea_base_rig.net_revenue_mm_cop - spoil_rev_loss_mm - vin_lost_rev_mm)

    # Variable OPEX adjustment:
    # - Fruit already paid (100%); packaging & enzymes/DAP scale slightly down with eff_frac
    ob = tea_base_rig.opex_breakdown_mm
    opex_fruit = ob["Materia prima (piña rechazo)"]
    opex_pack = ob["Empaque botellas vino (750 mL)"] * eff_frac
    opex_elec = ob["Electricidad ZNI (diésel)"]
    opex_lpg = ob["Calor respaldo GLP"]
    opex_chem = ob["Insumos bioproceso (enzimas/DAP)"] * eff_frac
    opex_ptar = ob["PTAR y compostaje lodos"]
    var_opex = opex_fruit + opex_pack + opex_elec + opex_lpg + opex_chem + opex_ptar + zerorun_reinoc_mm + holiday_surcharge_mm_yr

    # Fixed OPEX adjusted to new FCI (throughput/CAPEX adjustment!)
    opex_payroll = ob["Nómina planta + supervisión"]
    opex_maint = fci_mm * p.maintenance_frac_fci
    opex_ins = fci_mm * p.insurance_local_tax_fci
    opex_mem = mem_pec_mm * p.membrane_repl_frac
    fix_opex = opex_payroll + opex_maint + opex_ins + opex_mem

    tot_opex = var_opex + fix_opex
    ebitda_100 = net_rev_adj - tot_opex
    wc_mm = tot_opex * (p.working_capital_months / 12.0)
    tot_capex = fci_mm + wc_mm

    r = p.discount_rate
    n = p.horizon_years
    depr_yr = fci_mm / n
    eff_tax = p.income_tax_rate * p.zomac_discount_factor
    cfs = [-tot_capex]
    loss_carry = 0.0
    for yr in range(1, n + 1):
        load = p.year1_ramp_up if yr == 1 else 1.0
        rev_y = net_rev_adj * load
        op_y = var_opex * load + fix_opex
        eb_y = rev_y - op_y
        ebt = eb_y - depr_yr
        if ebt < 0:
            loss_carry += -ebt
            tax = 0.0
        else:
            used = min(loss_carry, ebt)
            loss_carry -= used
            tax = (ebt - used) * eff_tax
        cf_y = eb_y - tax + (wc_mm if yr == n else 0.0)
        cfs.append(cf_y)

    npv = float(sum(cf / ((1.0 + r) ** t) for t, cf in enumerate(cfs)))
    mirr = _compute_mirr(cfs, r, r) * 100.0
    return {
        "npv_mm": npv,
        "ebitda_mm": ebitda_100,
        "mirr_pct": mirr,
        "spoil_rev_loss_mm": spoil_rev_loss_mm,
        "zerorun_loss_mm": vin_lost_rev_mm + zerorun_reinoc_mm,
    }


def run_coupled_des_tea_study(
    sim_v52_rigorous: Dict,
    mc_des_results: List[MCScenarioDESResult],
    tea_params: Optional[TEAParameters] = None,
    capex_cfg: Optional[CoupledCAPEXConfig] = None,
    fiscal_regime: str = "ley_1816",
) -> List[CoupledScenarioTEAResult]:
    """
    Closes the bidirectional PSE feedback loop (Reviewer 2 Critical Fix #2):
      Dynamic EDO + Warmed-Up Stochastic DES (N=30 CRN) -> CAPEX/OPEX Adjustment -> 10-yr DCF TEA.
    Evaluates every CRN replication across all DES scenarios to yield exact 95% CIs on
    NPV and paired CRN Delta-NPV vs. Esc. 1 (Base DES Realista).
    """
    p = tea_params or TEAParameters()
    cc = capex_cfg or CoupledCAPEXConfig()
    base_cat = build_escala_b_catalog()
    base_pec = sum(it.pec_mm_cop for it in base_cat)
    mem_pec = sum(it.pec_mm_cop for it in base_cat if it.is_membrane)

    # Rigorous thermodynamic TEA baseline (with P-503P screw press + PCI_ar + closed water balance)
    cat_rig_base = list(base_cat) + [
        EquipmentCostItem("P-503P", "Prensa tornillo deshidratación coronas (50% hum.)", "S5_Harina_Servicios", cc.crown_press_pec_mm, False, "[C/S]")
    ]
    tea_rig_base = run_tea_analysis(
        sim_v52_rigorous, p, cat_rig_base,
        scenario_name="Riguroso Termo (sin pérdidas DES)", fiscal_regime=fiscal_regime
    )
    fruit_t_yr = next(s for s in sim_v52_rigorous["streams"] if s.id == "S-101").annual_mass_t(265)

    # Reference P95 peak electrical & cooling demand from Esc. 1 Base DES
    ref_kw_p95 = mc_des_results[0].kpi_stats["peak_power_kw"].p95
    ref_cool_p95 = mc_des_results[0].kpi_stats["peak_cooling_kw"].p95

    out: List[CoupledScenarioTEAResult] = []
    base_npv_arr: Optional[np.ndarray] = None
    base_fci_val: float = 0.0
    base_ebitda_mean: float = 0.0

    for sc_idx, sc in enumerate(mc_des_results):
        cfg = sc.config
        sc_kw_p95 = sc.kpi_stats["peak_power_kw"].p95
        sc_cool_p95 = sc.kpi_stats["peak_cooling_kw"].p95

        d_pec_crown = cc.crown_press_pec_mm
        d_pec_cip = cc.extra_cip_skid_pec_mm if cfg.cip_skids >= 2 else 0.0
        d_pec_buf = cc.uf2_cold_buffer_pec_mm if cfg.uf2_cold_buffer_L > 600.0 else 0.0
        d_pec_ats = cc.redundant_ats_pec_mm if cfg.backup_genset_fail_prob <= 0.05 else 0.0
        d_pec_zni = (sc_kw_p95 - ref_kw_p95) * cc.zni_genset_pec_mm_per_kw
        d_pec_chil = (sc_cool_p95 - ref_cool_p95) * cc.chiller_pec_mm_per_kw_th

        pec_tot = base_pec + d_pec_crown + d_pec_cip + d_pec_buf + d_pec_ats + d_pec_zni + d_pec_chil
        fci_tot = pec_tot * p.lang_factor
        hol_opex = cc.holiday_shift_opex_mm_yr if cfg.extraordinary_holiday_shift else 0.0

        cap_brk = {
            "Catálogo base TRL-9": base_pec,
            "P-503P Prensa coronas (50% hum.)": d_pec_crown,
            "2.º Skid CIP compartido": d_pec_cip,
            "Buffer Frío UF-2 (1.500 L)": d_pec_buf,
            "ATS Redundante P-404 (<5 s)": d_pec_ats,
            "Ajuste Generador ZNI (P95 kWe)": d_pec_zni,
            "Ajuste Chiller ZNI (P95 kW_th)": d_pec_chil,
        }

        n_rep = len(sc.raw_records)
        npvs = np.empty(n_rep)
        ebitdas = np.empty(n_rep)
        mirrs = np.empty(n_rep)
        spoil_losses = np.empty(n_rep)
        zr_losses = np.empty(n_rep)
        spoil_t_yr_arr = np.empty(n_rep)
        zr_yr_arr = np.empty(n_rep)

        for r, rec in enumerate(sc.raw_records):
            sp_yr = rec["fruit_spoiled_t"] * cc.peak_months_equiv_factor
            zr_yr = rec["zni_zero_runs"] * 12.0
            spoil_t_yr_arr[r] = sp_yr
            zr_yr_arr[r] = zr_yr
            ev = _eval_coupled_dcf_single(
                tea_rig_base, p, fci_tot, mem_pec, fruit_t_yr,
                annual_spoilage_t=sp_yr, annual_zero_runs=zr_yr,
                holiday_surcharge_mm_yr=hol_opex,
                zero_run_reinoc_mm=cc.zero_run_reinoc_cost_mm,
            )
            npvs[r] = ev["npv_mm"]
            ebitdas[r] = ev["ebitda_mm"]
            mirrs[r] = ev["mirr_pct"]
            spoil_losses[r] = ev["spoil_rev_loss_mm"]
            zr_losses[r] = ev["zerorun_loss_mm"]

        t_c = float(student_t.ppf(0.975, df=max(1, n_rep - 1)))
        mean_npv = float(np.mean(npvs))
        half_npv = t_c * float(np.std(npvs, ddof=1)) / np.sqrt(n_rep)
        p5, p95 = np.percentile(npvs, [5, 95])

        if sc_idx == 0:
            base_npv_arr = npvs
            base_fci_val = fci_tot
            base_ebitda_mean = float(np.mean(ebitdas))
            d_pec_vs_base = 0.0
            d_fci_vs_base = 0.0
            d_npv_mean, d_lo, d_hi, d_sig = 0.0, 0.0, 0.0, False
            inc_pb = None
        else:
            diffs = npvs - base_npv_arr
            d_npv_mean = float(np.mean(diffs))
            d_half = t_c * float(np.std(diffs, ddof=1)) / np.sqrt(n_rep)
            d_lo, d_hi = d_npv_mean - d_half, d_npv_mean + d_half
            d_sig = (d_lo > 0.0) or (d_hi < 0.0)
            d_fci_vs_base = fci_tot - base_fci_val
            d_pec_vs_base = d_fci_vs_base / p.lang_factor
            d_ebitda = float(np.mean(ebitdas)) - base_ebitda_mean
            inc_pb = (d_fci_vs_base / d_ebitda) if (d_fci_vs_base > 0 and d_ebitda > 0) else (0.0 if d_fci_vs_base <= 0 and d_ebitda > 0 else None)

        out.append(CoupledScenarioTEAResult(
            scenario_name=sc.scenario_name,
            short_label=sc.short_label,
            pec_total_mm=pec_tot,
            delta_pec_vs_base_mm=d_pec_vs_base,
            fci_total_mm=fci_tot,
            delta_fci_vs_base_mm=d_fci_vs_base,
            capex_breakdown_mm=cap_brk,
            mean_annual_spoilage_t=float(np.mean(spoil_t_yr_arr)),
            mean_annual_zero_runs=float(np.mean(zr_yr_arr)),
            mean_spoilage_rev_loss_mm_yr=float(np.mean(spoil_losses)),
            mean_zerorun_loss_mm_yr=float(np.mean(zr_losses)),
            holiday_surcharge_mm_yr=hol_opex,
            npv_samples_mm=npvs,
            ebitda_samples_mm=ebitdas,
            mirr_samples_pct=mirrs,
            mean_npv_mm=mean_npv,
            ci95_npv_half_mm=half_npv,
            p5_npv_mm=float(p5),
            p95_npv_mm=float(p95),
            mean_mirr_pct=float(np.mean(mirrs)),
            mean_ebitda_mm=float(np.mean(ebitdas)),
            delta_npv_vs_base_mean_mm=d_npv_mean,
            delta_npv_vs_base_ci95_lo=d_lo,
            delta_npv_vs_base_ci95_hi=d_hi,
            delta_npv_significant_95=d_sig,
            incremental_payback_yr=inc_pb,
        ))
    return out


def plot_critical_fix2_coupled_tea(
    v51_ideal_npv_mm: float,
    v52_rigorous_ideal_npv_mm: float,
    coupled_results: List[CoupledScenarioTEAResult],
    output_path: str = "Correccion_Critica2_Lazo_Acoplado_DES_TEA_v52.png",
) -> str:
    """4-panel Reviewer-2 Critical Fix #2 figure: NPV Bridge Waterfall, Coupled NPV Distributions, Delta-FCI vs Delta-NPV, and Annual Loss Breakdown."""
    fig, axes = plt.subplots(2, 2, figsize=(15.8, 10.6), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Corrección Crítica 2 (biopro_sim v5.2) — Lazo Bidireccional Cerrado EDO + DES (Warm-up 7 d, N=30 CRN) → CAPEX/OPEX → TEA",
        fontsize=12.0, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: Waterfall Bridge from v5.1 Ideal -> v5.2 Thermo -> Esc. 1 DES Realista -> Esc. 4 Blindada + Festivo
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    esc1 = coupled_results[0]
    esc4 = coupled_results[-1]
    d_thermo = v52_rigorous_ideal_npv_mm - v51_ideal_npv_mm
    d_des_loss = esc1.mean_npv_mm - v52_rigorous_ideal_npv_mm
    d_blindaje = esc4.mean_npv_mm - esc1.mean_npv_mm

    w_lbls = ["v5.1 Ideal\n(HHV, sin DES)", "Corrección #1\n(P-503P+PCI+Agua)", "Pérdidas DES\n(Merma+ZeroRuns)", "Esc. 1 Base\nRealista", "Paquete Esc. 4\n(Blind.+Festivo)", "Esc. 4 Final\nAcoplado"]
    starts = [0.0, v51_ideal_npv_mm, v52_rigorous_ideal_npv_mm, 0.0, esc1.mean_npv_mm, 0.0]
    heights = [v51_ideal_npv_mm, d_thermo, d_des_loss, esc1.mean_npv_mm, d_blindaje, esc4.mean_npv_mm]
    cols = ["#546E7A", "#C0392B", "#E67E22", "#D4A359", "#2E86AB", "#1B4D3E"]
    xw = np.arange(len(w_lbls))
    for i in range(len(w_lbls)):
        bot = starts[i] if heights[i] >= 0 else starts[i] + heights[i]
        ax.bar(i, abs(heights[i]), bottom=bot, width=0.58, color=cols[i], alpha=0.90, edgecolor="white")
        top_y = max(starts[i], starts[i] + heights[i])
        txt = f"{heights[i]:+,.0f}" if i in (1, 2, 4) else f"{heights[i]:,.0f}"
        ax.text(i, top_y + 350, txt, ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#1F2925")
    ax.set_xticks(xw); ax.set_xticklabels(w_lbls, fontsize=7.6, fontweight="bold")
    ax.set_ylim(0, max(v51_ideal_npv_mm, esc4.mean_npv_mm) * 1.20)
    ax.set_ylabel("VPN [MM COP, 10 años, 10 %]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.set_title("A. Puente de Valor (Waterfall): Efecto Real de Corrección Termodinámica, DES y Blindaje", fontsize=9.6, fontweight="bold", color="#1B4D3E")

    # Panel B: Coupled NPV Distributions across the 4 Scenarios (N=30 CRN, Boxplot + 95% CI)
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    x = np.arange(len(coupled_results))
    sc_cols = ["#C0392B", "#D4A359", "#2E86AB", "#1B4D3E"]
    data_npv = [c.npv_samples_mm for c in coupled_results]
    bp = ax.boxplot(data_npv, positions=x, widths=0.42, patch_artist=True,
                    medianprops=dict(color="#1F2925", lw=1.6),
                    whiskerprops=dict(color="#546E7A", lw=1.1), capprops=dict(color="#546E7A", lw=1.1))
    for patch, col in zip(bp["boxes"], sc_cols):
        patch.set_facecolor(col); patch.set_alpha(0.35); patch.set_edgecolor(col); patch.set_linewidth(1.5)
    means = [c.mean_npv_mm for c in coupled_results]
    cis = [c.ci95_npv_half_mm for c in coupled_results]
    ax.errorbar(x, means, yerr=cis, fmt="D", color="#1F2925", ecolor="#1F2925", lw=1.6, capsize=4.5, ms=5.0, zorder=5, label="Media ± IC 95 %")
    ax.axhline(v51_ideal_npv_mm, color="#546E7A", ls="--", lw=1.2, label=f"v5.1 Ideal sin correcciones ({v51_ideal_npv_mm:,.0f} MM)")
    for xi, m, ci in zip(x, means, cis):
        ax.text(xi, max(float(np.max(data_npv[int(xi)])), m + ci) + 180, f"{m:,.0f}±{ci:.0f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels([c.short_label for c in coupled_results], fontsize=8.2, fontweight="bold")
    y_lo = min(float(np.min(a)) for a in data_npv) - 800
    y_hi = max(v51_ideal_npv_mm, max(float(np.max(a)) for a in data_npv)) + 1600
    ax.set_ylim(y_lo, y_hi)
    ax.set_ylabel("VPN Acoplado Realista [MM COP]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title("B. Distribución del VPN Realista Acoplado (N=30 Réplicas CRN, Warm-up 7 d)", fontsize=9.6, fontweight="bold", color="#1B4D3E")

    # Panel C: Paired CRN Delta-NPV vs Incremental FCI (Throughput-Adjustment Trade-off)
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    upd = coupled_results[1:]
    xu = np.arange(len(upd))
    w = 0.34
    d_fci = [c.delta_fci_vs_base_mm for c in upd]
    d_npv = [c.delta_npv_vs_base_mean_mm for c in upd]
    d_err = [(c.delta_npv_vs_base_ci95_hi - c.delta_npv_vs_base_mean_mm) for c in upd]
    b1 = ax.bar(xu - w/2, d_fci, width=w, color="#D4A359", alpha=0.88, label="Δ FCI Neto Instalado (Lang 3,14) [MM COP]")
    b2 = ax.bar(xu + w/2, d_npv, width=w, color="#1B4D3E", alpha=0.90, yerr=d_err, capsize=4.5, label="Δ VPN Neto Pareado CRN (± IC 95 %) [MM COP]")
    ax.axhline(0.0, color="#222826", lw=1.0)
    for i, c in enumerate(upd):
        ax.text(i - w/2, d_fci[i] + (60 if d_fci[i] >= 0 else -140), f"{d_fci[i]:+,.0f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
        y_t = d_npv[i] + d_err[i] + 70 if d_npv[i] >= 0 else d_npv[i] - d_err[i] - 180
        sig_s = " *" if c.delta_npv_significant_95 else ""
        ax.text(i + w/2, y_t, f"{d_npv[i]:+,.0f}{sig_s}", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#1B4D3E" if d_npv[i]>=0 else "#C0392B")
    ax.set_xticks(xu); ax.set_xticklabels([c.short_label for c in upd], fontsize=8.3, fontweight="bold")
    ax.set_ylabel("Cambio Neto vs. Esc. 1 Base Realista [MM COP]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title("C. Retorno Económico del Blindaje DES: ΔFCI vs. ΔVPN Pareado CRN (* = p<0,05)", fontsize=9.6, fontweight="bold", color="#1B4D3E")

    # Panel D: Annual Operational Cost & Revenue Leakage Breakdown [MM COP/yr]
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    sp_l = [c.mean_spoilage_rev_loss_mm_yr for c in coupled_results]
    zr_l = [c.mean_zerorun_loss_mm_yr for c in coupled_results]
    hl_l = [c.holiday_surcharge_mm_yr for c in coupled_results]
    ax.bar(x, sp_l, width=0.50, color="#C0392B", alpha=0.88, label="Pérdida ingresos por merma fruta >72 h")
    ax.bar(x, zr_l, bottom=sp_l, width=0.50, color="#E67E22", alpha=0.88, label="Pérdida vinagre + rearranque Zero-Runs P-404")
    b2_d = np.array(sp_l) + np.array(zr_l)
    ax.bar(x, hl_l, bottom=b2_d, width=0.50, color="#2E86AB", alpha=0.88, label="Recargo laboral turno festivo (Art. 179 CST)")
    tot_leak = b2_d + np.array(hl_l)
    for xi, tv in zip(x, tot_leak):
        ax.text(xi, tv + 12, f"{tv:,.0f} MM/año", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#1F2925")
    ax.set_xticks(x); ax.set_xticklabels([c.short_label for c in coupled_results], fontsize=8.2, fontweight="bold")
    ax.set_ylim(0, max(tot_leak) * 1.25)
    ax.set_ylabel("Fuga Operativa Anualizada [MM COP/año]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title("D. Fugas Económicas Anualizadas Capturadas por el Lazo DES → TEA", fontsize=9.6, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
