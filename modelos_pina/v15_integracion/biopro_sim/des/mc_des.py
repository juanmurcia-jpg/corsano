from dataclasses import dataclass, replace
from typing import Any, Dict, List, Optional
import numpy as np
from scipy.stats import t as student_t
import matplotlib.pyplot as plt

from .dispatch_rules import DispatchConfig
from .engine import DESSimulationResult, run_des_peak_month


@dataclass
class KPIStats:
    key: str
    label: str
    unit: str
    mean: float
    std: float
    ci95_low: float
    ci95_high: float
    median: float
    p5: float
    p95: float
    min_val: float
    max_val: float


@dataclass
class PairedDiffStats:
    key: str
    label: str
    unit: str
    base_mean: float
    sc_mean: float
    mean_diff: float
    ci95_low: float
    ci95_high: float
    pct_change: float
    significant_95: bool


@dataclass
class MCScenarioDESResult:
    scenario_name: str
    short_label: str
    config: DispatchConfig
    n_replications: int
    base_seed: int
    raw_records: List[Dict[str, Any]]
    kpi_stats: Dict[str, KPIStats]
    paired_vs_base: Dict[str, PairedDiffStats]
    prob_zero_spoilage: float
    prob_zero_runs_zero: float
    prob_zero_blocking: float
    prob_peak_le_105: float
    prob_peak_le_110: float


KPI_META = [
    ("fruit_processed_t",   "Fruta procesada efectiva",       "t/mes"),
    ("fruit_spoiled_t",     "Fruta vencida (>72 h)",          "t/mes"),
    ("spoilage_pct",        "Tasa de merma perecedera",       "%"),
    ("wine_produced_m3",    "Vino producido (S-207)",         "m3/mes"),
    ("vinegar_produced_m3", "Vinagre 5% producido (S-405)",   "m3/mes"),
    ("bromelain_powder_kg", "Polvo de Bromelina (S-308)",     "kg/mes"),
    ("flour_produced_t",    "Harina de fibra (S-503)",        "t/mes"),
    ("peak_power_kw",       "Pico eléctrico ZNI",             "kWe"),
    ("hours_above_cap",     "Horas > techo ZNI (95 kWe)",     "h/mes"),
    ("avg_power_kw",        "Potencia promedio ZNI",          "kWe"),
    ("peak_cooling_kw",     "Pico Chilled Water",             "kW_th"),
    ("p305_blocked_h",      "Bloqueo P-305 (por P-306)",      "h/mes"),
    ("cip_total_wait_h",    "Espera acumulada CIP",           "h/mes"),
    ("mechanical_faults",   "Fallas mecánicas",               "eventos"),
    ("zni_outages_total",   "Apagones ZNI totales",           "eventos"),
    ("zni_zero_runs",       "Zero-Runs P-404 (>30 s)",        "eventos"),
    ("bromelain_activity_retention_pct", "Retención actividad bromelina", "%"),
    ("mean_uf2_hold_h",     "Residencia media Buffer UF-2",   "h"),
    ("w1_dealc_m3",         "W1 Desalcoholizado (<0,5%)",     "m3/mes"),
    ("v1_glaze_m3",         "V1 Glaseado Balsámico (250mL)",  "m3/mes"),
    ("v23_oak_m3",          "V2/3 Vinagre Roble (500mL)",     "m3/mes"),
    ("oak_battery_peak_m3", "Pico inventario batería 316L",   "m3"),
]


def _summarize_array(key: str, label: str, unit: str, arr: np.ndarray) -> KPIStats:
    n = len(arr)
    mean = float(np.mean(arr))
    std = float(np.std(arr, ddof=1)) if n > 1 else 0.0
    t_crit = float(student_t.ppf(0.975, df=max(1, n - 1))) if n > 1 else 0.0
    half = t_crit * std / np.sqrt(n) if n > 1 else 0.0
    p5, p50, p95 = np.percentile(arr, [5, 50, 95])
    return KPIStats(
        key=key, label=label, unit=unit,
        mean=mean, std=std, ci95_low=mean - half, ci95_high=mean + half,
        median=float(p50), p5=float(p5), p95=float(p95),
        min_val=float(np.min(arr)), max_val=float(np.max(arr)),
    )


def _paired_crn_diff(key: str, label: str, unit: str, base_arr: np.ndarray, sc_arr: np.ndarray) -> PairedDiffStats:
    diffs = sc_arr - base_arr
    n = len(diffs)
    m_diff = float(np.mean(diffs))
    s_diff = float(np.std(diffs, ddof=1)) if n > 1 else 0.0
    t_crit = float(student_t.ppf(0.975, df=max(1, n - 1))) if n > 1 else 0.0
    half = t_crit * s_diff / np.sqrt(n) if n > 1 else 0.0
    lo, hi = m_diff - half, m_diff + half
    b_mean = float(np.mean(base_arr))
    s_mean = float(np.mean(sc_arr))
    pct = (m_diff / b_mean * 100.0) if abs(b_mean) > 1e-9 else 0.0
    sig = (lo > 0.0) or (hi < 0.0)
    return PairedDiffStats(
        key=key, label=label, unit=unit,
        base_mean=b_mean, sc_mean=s_mean,
        mean_diff=m_diff, ci95_low=lo, ci95_high=hi,
        pct_change=pct, significant_95=sig,
    )


def run_des_monte_carlo_suite(
    configs: List[DispatchConfig],
    short_labels: Optional[List[str]] = None,
    n_replications: int = 30,
    base_seed: int = 2026,
    total_fruit_may_t: float = 640.0,
    horizon_days: int = 30,
    warmup_days: int = 0,
) -> List[MCScenarioDESResult]:
    """
    Runs N Common-Random-Number (CRN) Monte Carlo replications of the 30-day May peak
    DES model for each DispatchConfig, computing exact Student-t 95% confidence intervals,
    reliability probabilities, and CRN paired differences against configs[0].
    """
    labels_short = short_labels or [f"Esc. {i+1}" for i in range(len(configs))]
    results: List[MCScenarioDESResult] = []
    raw_arrays_per_sc: List[Dict[str, np.ndarray]] = []

    for sc_idx, cfg in enumerate(configs):
        records: List[Dict[str, Any]] = []
        for r in range(n_replications):
            seed_r = base_seed + r
            cfg_r = replace(cfg, seed=seed_r)
            sim: DESSimulationResult = run_des_peak_month(
                cfg_r, total_fruit_may_t=total_fruit_may_t, horizon_days=horizon_days, warmup_days=warmup_days
            )
            records.append({
                "scenario": cfg.scenario_name,
                "replication": r + 1,
                "seed": seed_r,
                "fruit_processed_t": sim.fruit_processed_t,
                "fruit_spoiled_t": sim.fruit_spoiled_t,
                "spoilage_pct": sim.spoilage_pct,
                "wine_produced_m3": sim.wine_produced_m3,
                "vinegar_produced_m3": sim.vinegar_produced_m3,
                "bromelain_powder_kg": sim.bromelain_powder_kg,
                "flour_produced_t": sim.flour_produced_t,
                "peak_power_kw": sim.peak_power_kw,
                "hours_above_cap": sim.hours_above_cap,
                "avg_power_kw": sim.avg_power_kw,
                "peak_cooling_kw": sim.peak_cooling_kw,
                "p305_blocked_h": sim.p305_blocked_h,
                "cip_total_wait_h": sim.cip_total_wait_h,
                "mechanical_faults": float(sim.mechanical_faults),
                "zni_outages_total": float(sim.zni_outages_total),
                "zni_zero_runs": float(sim.zni_zero_runs),
                "bromelain_activity_retention_pct": float(sim.bromelain_activity_retention_pct),
                "mean_uf2_hold_h": float(sim.mean_uf2_hold_h),
                "w1_dealc_m3": float(sim.w1_dealc_m3),
                "v1_glaze_m3": float(sim.v1_glaze_m3),
                "v23_oak_m3": float(sim.v23_oak_m3),
                "oak_battery_peak_m3": float(sim.oak_battery_peak_m3),
            })

        arr_map = {k: np.array([rec[k] for rec in records], dtype=float) for k, _, _ in KPI_META}
        raw_arrays_per_sc.append(arr_map)

        kpi_stats = {k: _summarize_array(k, lbl, u, arr_map[k]) for k, lbl, u in KPI_META}
        paired = {}
        if sc_idx > 0:
            base_map = raw_arrays_per_sc[0]
            for k, lbl, u in KPI_META:
                paired[k] = _paired_crn_diff(k, lbl, u, base_map[k], arr_map[k])

        results.append(MCScenarioDESResult(
            scenario_name=cfg.scenario_name,
            short_label=labels_short[sc_idx],
            config=cfg,
            n_replications=n_replications,
            base_seed=base_seed,
            raw_records=records,
            kpi_stats=kpi_stats,
            paired_vs_base=paired,
            prob_zero_spoilage=float(np.mean(arr_map["fruit_spoiled_t"] <= 0.01)),
            prob_zero_runs_zero=float(np.mean(arr_map["zni_zero_runs"] < 0.5)),
            prob_zero_blocking=float(np.mean(arr_map["p305_blocked_h"] <= 0.01)),
            prob_peak_le_105=float(np.mean(arr_map["peak_power_kw"] <= 105.0)),
            prob_peak_le_110=float(np.mean(arr_map["peak_power_kw"] <= 110.0)),
        ))

    return results


def plot_mc_des_dashboard(
    mc_results: List[MCScenarioDESResult],
    output_path: str = "INOSIM_MC_DES_Replicas_Mayo_v51.png",
) -> str:
    """4-panel publication-grade Monte Carlo DES dashboard (Boxplots + 95% CI + Reliability Metrics)."""
    n_rep = mc_results[0].n_replications
    labels = [r.short_label for r in mc_results]
    x = np.arange(len(mc_results))
    sc_cols = ["#C0392B", "#D4A359", "#2E86AB", "#1B4D3E"]

    fig, axes = plt.subplots(2, 2, figsize=(15.8, 10.6), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        f"Réplicas Monte Carlo sobre Motor DES Estilo INOSIM (biopro_sim v5.1 — N={n_rep} Réplicas CRN, IC 95 %) | Mayo Pico (640 t)",
        fontsize=12.2, fontweight="bold", color="#1B4D3E", y=0.98
    )

    def _draw_box_with_ci(ax, data_list, ylabel, title, hline=None, hlabel=None, fmt="{:.1f}"):
        ax.set_facecolor("#FAFDFC")
        bp = ax.boxplot(
            data_list, positions=x, widths=0.42, patch_artist=True, showfliers=True,
            flierprops=dict(marker="o", markersize=3.5, alpha=0.45, markerfacecolor="#546E7A"),
            medianprops=dict(color="#1F2925", lw=1.6),
            whiskerprops=dict(color="#546E7A", lw=1.1),
            capprops=dict(color="#546E7A", lw=1.1),
        )
        for patch, col in zip(bp["boxes"], sc_cols[:len(data_list)]):
            patch.set_facecolor(col)
            patch.set_alpha(0.35)
            patch.set_edgecolor(col)
            patch.set_linewidth(1.5)

        means = [float(np.mean(a)) for a in data_list]
        stds = [float(np.std(a, ddof=1)) for a in data_list]
        t_c = float(student_t.ppf(0.975, df=max(1, n_rep - 1)))
        cis = [t_c * s / np.sqrt(n_rep) for s in stds]
        ax.errorbar(x, means, yerr=cis, fmt="D", color="#1F2925", ecolor="#1F2925",
                    elinewidth=1.6, capsize=4.5, ms=5.0, zorder=5, label="Media ± IC 95 %")
        y_top = max(float(np.max(a)) for a in data_list) if data_list else 1.0
        y_bot = min(float(np.min(a)) for a in data_list) if data_list else 0.0
        span = max(1.0, y_top - y_bot)
        for xi, m, ci in zip(x, means, cis):
            ax.text(xi, max(float(np.max(data_list[int(xi)])), m + ci) + 0.04 * span,
                    f"{fmt.format(m)}±{fmt.format(ci)}", ha="center", va="bottom",
                    fontsize=7.8, fontweight="bold", color="#1F2925")
        if hline is not None:
            ax.axhline(hline, color="#C0392B", ls="--", lw=1.2, label=hlabel)
        ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8.3, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=9.2, fontweight="bold", color="#1B4D3E")
        ax.set_ylim(max(0.0, y_bot - 0.08 * span), y_top + 0.24 * span)
        ax.grid(axis="y", ls="--", alpha=0.4)
        ax.legend(loc="upper right", fontsize=7.6, frameon=True, facecolor="white")
        ax.set_title(title, fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel A: ZNI Peak Power & Hours > 95 kWe
    ax_a = axes[0, 0]
    hrs_data = [[rec["hours_above_cap"] for rec in r.raw_records] for r in mc_results]
    _draw_box_with_ci(
        ax_a, hrs_data,
        ylabel="Exposición > 95 kWe [h/mes]",
        title="A. Exposición sobre Techo ZNI 95 kWe (Distribución N=30 + IC 95 %)"
    )

    # Panel B: Perishable Fruit Spoilage (>72 h)
    ax_b = axes[0, 1]
    spoil_data = [[rec["fruit_spoiled_t"] for rec in r.raw_records] for r in mc_results]
    _draw_box_with_ci(
        ax_b, spoil_data,
        ylabel="Fruta Vencida > 72 h [t/mes]",
        title="B. Merma de Piña Perecedera (>72 h) — Impacto del Turno Festivo P-101"
    )

    # Panel C: Congestion (P-305 Blocking + CIP Wait) & Vinegar Throughput
    ax_c = axes[1, 0]
    vin_data = [[rec["vinegar_produced_m3"] for rec in r.raw_records] for r in mc_results]
    _draw_box_with_ci(
        ax_c, vin_data,
        ylabel="Vinagre 5 % Producido [m³/mes]",
        title="C. Producción Real de Vinagre S-405 (Efecto de Zero-Runs ZNI en P-404)"
    )

    # Panel D: Monthly Operational Reliability Probabilities (%)
    ax_d = axes[1, 1]
    ax_d.set_facecolor("#FAFDFC")
    w = 0.20
    p_zr = [r.prob_zero_runs_zero * 100.0 for r in mc_results]
    p_blk = [r.prob_zero_blocking * 100.0 for r in mc_results]
    p_sp = [r.prob_zero_spoilage * 100.0 for r in mc_results]
    p_kw = [r.prob_peak_le_110 * 100.0 for r in mc_results]

    b1 = ax_d.bar(x - 1.5*w, p_zr,  width=w, color="#1B4D3E", label="P(0 Zero-Runs P-404)")
    b2 = ax_d.bar(x - 0.5*w, p_blk, width=w, color="#2E86AB", label="P(0 h Bloqueo P-305)")
    b3 = ax_d.bar(x + 0.5*w, p_sp,  width=w, color="#D4A359", label="P(0 t Merma Fruta)")
    b4 = ax_d.bar(x + 1.5*w, p_kw,  width=w, color="#546E7A", label="P(Pico ZNI ≤ 110 kWe)")
    for grp in (b1, b2, b3, b4):
        for bar in grp:
            hv = bar.get_height()
            ax_d.text(bar.get_x() + bar.get_width()/2, hv + 1.5, f"{hv:.0f}%",
                      ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#1F2925")
    ax_d.set_xticks(x); ax_d.set_xticklabels(labels, fontsize=8.3, fontweight="bold")
    ax_d.set_ylim(0, 124)
    ax_d.set_ylabel("Probabilidad de Cumplimiento Mensual [%]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax_d.grid(axis="y", ls="--", alpha=0.4)
    ax_d.legend(loc="upper left", ncol=2, fontsize=7.5, frameon=True, facecolor="white")
    ax_d.set_title("D. Confiabilidad Operativa Mensual (% de Réplicas sin Falla / Cumpliendo Meta)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
