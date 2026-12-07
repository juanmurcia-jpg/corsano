from dataclasses import dataclass
from typing import Dict, List
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors


# EVA 2022 Chocó bimodal monthly supply [t/month] matching Thesis Section 2.1.3:
# Total = 6,146 t/yr | Mean = 512.2 t/mo | Trough Feb = 399 t | Peaks Apr-May (615, 640 t) & Sep-Nov (538, 615, 563 t)
EVA_2022_MONTHLY_FRUIT_T = {
    "Ene": 440.0,
    "Feb": 399.0,  # Trough (Thesis Sec. 2.1.3)
    "Mar": 510.0,
    "Abr": 615.0,  # Peak 1 (Thesis Sec. 2.1.3)
    "May": 640.0,  # Peak 1 Max (Thesis Sec. 2.1.3)
    "Jun": 465.0,
    "Jul": 435.0,
    "Ago": 446.0,
    "Sep": 538.0,  # Peak 2 start (Thesis Sec. 2.1.3)
    "Oct": 615.0,  # Peak 2 Max (Thesis Sec. 2.1.3)
    "Nov": 563.0,  # Peak 2 end (Thesis Sec. 2.1.3)
    "Dic": 480.0,
}
assert abs(sum(EVA_2022_MONTHLY_FRUIT_T.values()) - 6146.0) < 1e-6

MONTH_DAYS = {
    "Ene": 31, "Feb": 28, "Mar": 31, "Abr": 30, "May": 31, "Jun": 30,
    "Jul": 31, "Ago": 31, "Sep": 30, "Oct": 31, "Nov": 30, "Dic": 31,
}


@dataclass
class SeasonalSimulationResult:
    monthly_rows: List[Dict]
    equipment_heatmap_ids: List[str]
    equipment_heatmap_matrix: np.ndarray  # shape (n_equip, 12) [% utilization]
    months: List[str]
    peak_month: str
    trough_month: str
    saturated_events: List[str]


def run_seasonal_12m_simulation(
    base_sim_res: Dict,
    monthly_fruit_t: Dict[str, float] = None,
    n_batches_annual: int = 265,
) -> SeasonalSimulationResult:
    """
    Simulates all 12 months of the EVA 2022 bimodal harvest calendar using fixed
    Escala B equipment capacities to capture monthly bottlenecks, thermal autonomy,
    and seasonal cash/energy swings that SuperPro Designer's steady-batch mode hides.
    """
    profile = monthly_fruit_t or EVA_2022_MONTHLY_FRUIT_T
    months = list(profile.keys())
    tot_fruit_yr = sum(profile.values())

    smap = {s.id: s for s in base_sim_res["streams"]}
    pmap = {p.id: p for p in base_sim_res["procedures"]}
    es = base_sim_res["energy_summary"]

    # Per-tonne-of-fruit unit intensities from the verified biopro_sim balance
    wine_m3_per_t = smap["S-207"].annual_volume_m3(n_batches_annual) / tot_fruit_yr
    vin_m3_per_t = smap["S-405"].annual_volume_m3(n_batches_annual) / tot_fruit_yr
    flour_t_per_t = smap["S-503"].annual_mass_t(n_batches_annual) / tot_fruit_yr
    brom_kg_per_t = smap["S-308"].annual_mass_t(n_batches_annual) * 1000.0 / tot_fruit_yr
    acoh_kg_per_t = smap["S-403"].mass_of("Acetic Acid") * n_batches_annual / tot_fruit_yr
    wat_evap_kg_per_t = smap["S-504"].annual_mass_t(n_batches_annual) * 1000.0 / tot_fruit_yr
    heat_gj_per_t = es["total_heating_gj_yr"] / tot_fruit_yr
    bio_gj_per_t = es["biomass_heat_gj_yr"] / tot_fruit_yr
    elec_var_mwh_per_t = (es["total_elec_mwh_yr"] - 56.8) / tot_fruit_yr  # minus fixed 7.2 kW acetifier aeration

    # Key equipment monitored in monthly heatmap (8 critical assets across S1-S5)
    monitored = [
        ("P-101", "Front End (3 t/h)"),
        ("P-204", "MF Vino (35 m2)"),
        ("P-206", "Ferm. Vino (2×10 m3)"),
        ("P-305", "UF-2 Bromelina (35 m2)"),
        ("P-306", "Liofilizador (500 L)"),
        ("P-402", "Ferm. Vinagre (2×5 m3)"),
        ("P-404", "Acetificador (6 m3)"),
        ("P-501", "Secador Banda (200 kg/h)"),
    ]
    hm = np.zeros((len(monitored), len(months)))
    monthly_rows = []
    saturated = []

    for m_idx, m in enumerate(months):
        f_m = profile[m]
        days_m = MONTH_DAYS[m]
        share = f_m / tot_fruit_yr
        # Available hours in month m
        h_24_7 = days_m * 24.0 * 0.90
        h_staff = days_m * 24.0 * 0.36

        # Batches scaled to monthly fruit (keeping standard batch size = 23.19 t fruit)
        batches_m = f_m / (tot_fruit_yr / n_batches_annual)

        # Monthly equipment utilizations [%]
        u_p101 = (pmap["P-101"].cycle_duration_h * batches_m) / h_staff * 100.0
        u_p204 = (pmap["P-204"].cycle_duration_h * batches_m) / h_staff * 100.0
        u_p206 = (pmap["P-206"].cycle_duration_h * batches_m) / (h_24_7 * pmap["P-206"].total_units) * 100.0
        u_p305 = (pmap["P-305"].cycle_duration_h * batches_m) / h_staff * 100.0
        u_p306 = (pmap["P-306"].cycle_duration_h * batches_m) / h_24_7 * 100.0
        u_p402 = (pmap["P-402"].cycle_duration_h * batches_m) / (h_24_7 * pmap["P-402"].total_units) * 100.0
        # P-404 acetifier capacity = 50 kg AcOH/(m3_work*d) * (6 * 0.80 m3) * (days_m * 0.90)
        cap_acoh_m = 50.0 * (6.0 * 0.80) * (days_m * 0.90)
        u_p404 = (f_m * acoh_kg_per_t) / cap_acoh_m * 100.0
        # P-501 belt dryer capacity = 200 kg water/h * h_24_7
        u_p501 = (f_m * wat_evap_kg_per_t) / (200.0 * h_24_7) * 100.0

        utils = [u_p101, u_p204, u_p206, u_p305, u_p306, u_p402, u_p404, u_p501]
        for eq_i, u_val in enumerate(utils):
            hm[eq_i, m_idx] = u_val
            if u_val > 90.0:
                saturated.append(f"{m}: {monitored[eq_i][0]} ({monitored[eq_i][1]}) al {u_val:.1f}%")

        heat_m = f_m * heat_gj_per_t
        bio_m = f_m * bio_gj_per_t
        lpg_m = max(0.0, heat_m - bio_m)
        elec_m = f_m * elec_var_mwh_per_t + (7.2 * h_24_7 / 1000.0)

        monthly_rows.append({
            "Mes": m,
            "Dias": days_m,
            "Fruta_t": f_m,
            "Lotes": round(batches_m, 1),
            "Vino_m3": round(f_m * wine_m3_per_t, 1),
            "Vinagre_m3": round(f_m * vin_m3_per_t, 1),
            "Harina_t": round(f_m * flour_t_per_t, 1),
            "Bromelina_polvo_kg": round(f_m * brom_kg_per_t, 0),
            "Calor_Dem_GJ": round(heat_m, 1),
            "Calor_Coronas_GJ": round(bio_m, 1),
            "Calor_GLP_GJ": round(lpg_m, 1),
            "Elec_ZNI_MWh": round(elec_m, 1),
            "Max_Uso_Equip_pct": round(max(utils), 1),
            "Cuello_Botella_Mes": monitored[int(np.argmax(utils))][0],
        })

    peak_m = max(profile, key=profile.get)
    trough_m = min(profile, key=profile.get)
    return SeasonalSimulationResult(
        monthly_rows=monthly_rows,
        equipment_heatmap_ids=[f"{eid} {lbl}" for eid, lbl in monitored],
        equipment_heatmap_matrix=hm,
        months=months,
        peak_month=peak_m,
        trough_month=trough_m,
        saturated_events=saturated,
    )


def plot_seasonal_dashboard(
    seas: SeasonalSimulationResult,
    output_path: str = "Dashboard_Estacional_12Meses_EVA2022.png",
) -> str:
    """Generates a 3-panel publication-grade 12-Month Seasonal Simulation Dashboard."""
    months = seas.months
    x = np.arange(len(months))
    fruit = [r["Fruta_t"] for r in seas.monthly_rows]
    calor_bio = [r["Calor_Coronas_GJ"] for r in seas.monthly_rows]
    calor_glp = [r["Calor_GLP_GJ"] for r in seas.monthly_rows]
    elec_mwh = [r["Elec_ZNI_MWh"] for r in seas.monthly_rows]

    fig = plt.figure(figsize=(14.5, 10.5), dpi=180)
    fig.patch.set_facecolor("white")
    gs = fig.add_gridspec(3, 1, height_ratios=[1.05, 1.45, 1.05], hspace=0.35)

    # Panel 1: Bimodal Harvest Supply (EVA 2022)
    ax1 = fig.add_subplot(gs[0])
    ax1.set_facecolor("#FAFDFC")
    colors_bar = ["#C0392B" if f >= 600 else ("#D4A359" if f >= 530 else "#1B4D3E") for f in fruit]
    bars = ax1.bar(x, fruit, color=colors_bar, alpha=0.88, width=0.62, edgecolor="white")
    ax1.axhline(np.mean(fruit), color="#2E86AB", linestyle="--", linewidth=1.3, label=f"Promedio anual: {np.mean(fruit):.1f} t/mes")
    for b, val in zip(bars, fruit):
        ax1.text(b.get_x() + b.get_width()/2, val + 12, f"{val:.0f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color="#222826")
    ax1.set_ylim(0, 730)
    ax1.set_xticks(x); ax1.set_xticklabels(months, fontsize=9, fontweight="bold")
    ax1.set_ylabel("Piña Fresca [t/mes]", fontsize=9.5, fontweight="bold", color="#1B4D3E")
    ax1.set_title("Simulación Estacional 12 Meses (EVA 2022 Chocó: 6.146 t/año) — Perfil Bimodal, Ocupación y Energía ZNI", fontsize=12, fontweight="bold", color="#1B4D3E", pad=10)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="white")

    # Panel 2: Equipment Utilization Heatmap (8 critical units x 12 months)
    ax2 = fig.add_subplot(gs[1])
    cmap = mcolors.LinearSegmentedColormap.from_list("bio_heat", ["#E8F5E9", "#A5D6A7", "#FFF59D", "#FFB74D", "#E57373", "#B71C1C"])
    im = ax2.imshow(seas.equipment_heatmap_matrix, aspect="auto", cmap=cmap, vmin=20, vmax=105)
    ax2.set_xticks(x); ax2.set_xticklabels(months, fontsize=9, fontweight="bold")
    ax2.set_yticks(np.arange(len(seas.equipment_heatmap_ids)))
    ax2.set_yticklabels(seas.equipment_heatmap_ids, fontsize=8.5, fontweight="medium")
    ax2.set_title("Mapa de Calor de Ocupación Mensual de Equipos Clave [%] (>90 % = Alerta de Saturación en Pico)", fontsize=10.2, fontweight="bold", color="#1B4D3E", pad=6)
    for i in range(seas.equipment_heatmap_matrix.shape[0]):
        for j in range(seas.equipment_heatmap_matrix.shape[1]):
            v = seas.equipment_heatmap_matrix[i, j]
            txt_c = "white" if v >= 92 else "#1F2925"
            ax2.text(j, i, f"{v:.0f}%", ha="center", va="center", fontsize=7.8, fontweight="bold", color=txt_c)
    cbar = fig.colorbar(im, ax=ax2, fraction=0.02, pad=0.015)
    cbar.set_label("Utilización [%]", fontsize=8.5)

    # Panel 3: Monthly Thermal Balance (Crown Boiler vs LPG) + ZNI Electricity
    ax3 = fig.add_subplot(gs[2])
    ax3.set_facecolor("#FAFDFC")
    ax3.bar(x, calor_bio, width=0.58, color="#2C6E58", label="Calor Caldera Coronas [GJ/mes]")
    ax3.bar(x, calor_glp, bottom=calor_bio, width=0.58, color="#D4A359", label="Respaldo Térmico GLP [GJ/mes]")
    ax3.set_xticks(x); ax3.set_xticklabels(months, fontsize=9, fontweight="bold")
    ax3.set_ylabel("Calor de Proceso [GJ/mes]", fontsize=9.5, fontweight="bold", color="#1B4D3E")
    ax3.set_ylim(0, max(np.array(calor_bio)+np.array(calor_glp)) * 1.32)
    ax3.grid(axis="y", linestyle="--", alpha=0.4)

    ax3b = ax3.twinx()
    ax3b.plot(x, elec_mwh, color="#C0392B", marker="o", linewidth=2.0, markersize=5.5, label="Electricidad ZNI Total [MWh/mes]")
    ax3b.set_ylabel("Electricidad ZNI [MWh/mes]", fontsize=9.5, fontweight="bold", color="#C0392B")
    ax3b.set_ylim(0, max(elec_mwh) * 1.25)

    h1, l1 = ax3.get_legend_handles_labels()
    h2, l2 = ax3b.get_legend_handles_labels()
    ax3.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=8.3, ncol=3, frameon=True, facecolor="white")
    ax3.set_title("Balance Energético Mensual ZNI (Autonomía Térmica Biomasa + Demanda Eléctrica Diésel/PV)", fontsize=10.2, fontweight="bold", color="#1B4D3E", pad=6)

    fig.subplots_adjust(left=0.17, right=0.92, top=0.93, bottom=0.06, hspace=0.40)
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
