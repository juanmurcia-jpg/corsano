from dataclasses import dataclass
from typing import Dict
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt


@dataclass
class ThermalStabilityResult:
    unit_id: str
    scenario_name: str
    t_h: np.ndarray
    T_c: np.ndarray
    product_gL: np.ndarray
    HG_kw: np.ndarray
    HL_kw: np.ndarray
    duration_h: float
    completed: bool
    final_product_gL: float
    T_max_c: float
    HG_total_max_kw: float
    HL_capacity_at_32c_kw: float
    stability_ratio_HL_HG: float
    area_required_m2: float
    thermally_stable: bool
    verdict: str


def solve_p206_thermal_stability(
    scenario_name: str = "Chiller Normal (7,5 °C, 100%)",
    UA_kw_K: float = 1.60,
    U_w_m2K: float = 450.0,
    T_cw_c: float = 7.5,
    T_set_c: float = 30.0,
    chiller_avail: float = 1.0,
    W_agit_kw: float = 1.5,
    V_m3: float = 7.31,
    S0_gL: float = 158.83,
) -> ThermalStabilityResult:
    """
    Coupled non-isothermal 4-ODE model [X, S, P, T] for P-206 Wine Fermentor:
      rho * V * Cp * dT/dt = HG(t) + W_agit - HL(t)
    Verifies HL_max / HG_max >= 1.25 and T_max <= 32.0 C.
    """
    V_L = V_m3 * 1000.0
    mCp_kj_K = V_m3 * 1060.0 * 3.85
    Ks, Pmax, Yxs, Yps, kd0 = 1.50, 95.4, 0.0825, 0.4227, 0.010
    mu_ref, dH_kj_mol, MW_hex = 0.363, 96.6, 180.1559
    S_tgt = S0_gL * 0.03

    def _rates(y):
        X, S, P, T = max(y[0], 0.0), max(y[1], 0.0), max(y[2], 0.0), y[3]
        f_T = np.exp(0.045 * (T - 30.0)) / (1.0 + np.exp(0.80 * (T - 37.0)))
        mu = mu_ref * f_T * (S / (Ks + S)) * max(0.0, 1.0 - P / Pmax)
        kd_T = kd0 + 0.35 / (1.0 + np.exp(-0.90 * (T - 39.0)))
        dS = -(mu * X) / Yxs
        HG = abs(dS) * V_L / MW_hex * dH_kj_mol / 3600.0
        u_valve = float(np.clip((T - (T_set_c - 0.5)) / 1.0, 0.0, 1.0))
        HL = chiller_avail * u_valve * UA_kw_K * max(0.0, T - T_cw_c)
        return mu, kd_T, dS, HG, HL

    def rhs(t, y):
        mu, kd_T, dS, HG, HL = _rates(y)
        X = max(y[0], 0.0)
        dX = mu * X - kd_T * X
        dP = Yps * (-dS)
        dT = (HG + W_agit_kw - HL) * 3600.0 / mCp_kj_K
        return [dX, dS, dP, dT]

    def ev_done(t, y):
        return y[1] - S_tgt
    ev_done.terminal = True
    ev_done.direction = -1

    sol = solve_ivp(rhs, [0.0, 24.0], [0.50, S0_gL, 0.0, 30.0], method="LSODA", events=ev_done, max_step=0.05)
    t_g = np.linspace(0.0, float(sol.t[-1]), 160)
    y_g = np.array([np.interp(t_g, sol.t, sol.y[i]) for i in range(4)])
    HG_arr = np.zeros_like(t_g)
    HL_arr = np.zeros_like(t_g)
    for k in range(len(t_g)):
        _, _, _, hg, hl = _rates(y_g[:, k])
        HG_arr[k] = hg + W_agit_kw
        HL_arr[k] = hl

    hg_max = float(np.max(HG_arr))
    hl_cap = chiller_avail * UA_kw_K * max(0.0, 32.0 - T_cw_c)
    ratio = hl_cap / hg_max if hg_max > 0 else 99.0
    T_max = float(np.max(y_g[3]))
    completed = len(sol.t_events[0]) > 0
    stable = (ratio >= 1.25) and (T_max <= 32.0) and completed
    # Minimum required jacket area for HL_max >= 1.25 * HG_max at T=32 C
    dT_avail = max(1.0, 32.0 - T_cw_c)
    area_req = (1.25 * hg_max * 1000.0) / (U_w_m2K * dT_avail)

    verdict = "ESTABLE (HL/HG >= 1,25)" if stable else ("RIESGO AROMAS (>32 °C)" if T_max < 35.0 else "FALLA TÉRMICA (>35 °C)")
    return ThermalStabilityResult(
        unit_id="P-206", scenario_name=scenario_name, t_h=t_g, T_c=y_g[3], product_gL=y_g[2],
        HG_kw=HG_arr, HL_kw=HL_arr, duration_h=float(t_g[-1]), completed=completed,
        final_product_gL=float(y_g[2, -1]), T_max_c=T_max, HG_total_max_kw=hg_max,
        HL_capacity_at_32c_kw=hl_cap, stability_ratio_HL_HG=ratio, area_required_m2=area_req,
        thermally_stable=stable, verdict=verdict
    )


def solve_p404_thermal_stability(
    scenario_name: str = "Chiller Normal (7,5 °C, 100%)",
    UA_kw_K: float = 1.60,
    U_w_m2K: float = 900.0,
    T_cw_c: float = 7.5,
    T_set_c: float = 30.0,
    chiller_avail: float = 1.0,
    W_air_kw: float = 5.5,
    V_m3: float = 4.8,
) -> ThermalStabilityResult:
    """
    Coupled non-isothermal 7-ODE model [Xv, Xd, E, A, O, V, T] for P-404 Submerged Acetifier
    including sharp thermal inactivation of Acetobacter above 33.5 C (dH = -493 kJ/mol AcOH).
    """
    V_L = V_m3 * 1000.0
    mCp_kj_K = V_m3 * 1010.0 * 4.10
    O_star, kLa = 0.0072, 260.0
    qE_max, KE, KO, A_inh = 7.45, 1.2, 0.0005, 95.0
    Yx_e, kd_base, eta_ac = 0.012, 0.015, 0.94
    MW_E, MW_A, MW_O, dH_kj_mol = 46.0684, 60.0520, 31.9988, 493.0
    y0 = [0.18, 0.02, 34.4, 14.9, 0.0042, 30.0]

    def _rates(y):
        Xv, Xd, E, A, O = [max(v, 0.0) for v in y[:5]]
        T = y[5]
        f_T = np.exp(0.03 * (T - 30.0)) / (1.0 + np.exp(1.2 * (T - 33.5)))
        kd_therm = 2.5 / (1.0 + np.exp(-1.5 * (T - 34.0)))
        r_E = qE_max * f_T * Xv * (E / (KE + E)) * (O / (KO + O)) * max(0.0, 1.0 - (A / A_inh) ** 1.5)
        r_A = r_E * (MW_A / MW_E) * eta_ac
        r_O = r_E * (MW_O / MW_E) * 1.08
        HG = r_A * V_L / MW_A * dH_kj_mol / 3600.0
        u_valve = float(np.clip((T - (T_set_c - 0.5)) / 0.8, 0.0, 1.0))
        HL = chiller_avail * u_valve * UA_kw_K * max(0.0, T - T_cw_c)
        return r_E, r_A, r_O, kd_therm, HG, HL

    def rhs(t, y):
        r_E, r_A, r_O, kd_therm, HG, HL = _rates(y)
        Xv, O = max(y[0], 0.0), max(y[4], 0.0)
        r_Xc = Yx_e * r_E
        r_Xd = (kd_base + kd_therm) * Xv
        dT = (HG + W_air_kw - HL) * 3600.0 / mCp_kj_K
        return [r_Xc - r_Xd, r_Xd, -r_E, r_A, kLa * (O_star - O) - r_O, dT]

    def ev_done(t, y):
        return y[2] - 2.1
    ev_done.terminal = True
    ev_done.direction = -1

    sol = solve_ivp(rhs, [0.0, 36.0], y0, method="Radau", events=ev_done, max_step=0.1, rtol=1e-6, atol=1e-9)
    t_g = np.linspace(0.0, float(sol.t[-1]), 180)
    y_g = np.array([np.interp(t_g, sol.t, sol.y[i]) for i in range(6)])
    HG_arr = np.zeros_like(t_g)
    HL_arr = np.zeros_like(t_g)
    for k in range(len(t_g)):
        _, _, _, _, hg, hl = _rates(y_g[:, k])
        HG_arr[k] = hg + W_air_kw
        HL_arr[k] = hl

    hg_max = float(np.max(HG_arr))
    hl_cap = chiller_avail * UA_kw_K * max(0.0, 32.0 - T_cw_c)
    ratio = hl_cap / hg_max if hg_max > 0 else 99.0
    T_max = float(np.max(y_g[5]))
    completed = len(sol.t_events[0]) > 0
    stable = (ratio >= 1.25) and (T_max <= 32.5) and completed
    dT_avail = max(1.0, 32.0 - T_cw_c)
    area_req = (1.25 * hg_max * 1000.0) / (U_w_m2K * dT_avail)

    if stable:
        verdict = "ESTABLE (HL/HG >= 1,25)"
    elif completed:
        verdict = f"SUBDIMENSIONADO (ciclo {t_g[-1]:.1f} h)"
    else:
        verdict = "COLAPSO TÉRMICO Acetobacter (>33 °C)"

    return ThermalStabilityResult(
        unit_id="P-404", scenario_name=scenario_name, t_h=t_g, T_c=y_g[5], product_gL=y_g[3],
        HG_kw=HG_arr, HL_kw=HL_arr, duration_h=float(t_g[-1]), completed=completed,
        final_product_gL=float(y_g[3, -1]), T_max_c=T_max, HG_total_max_kw=hg_max,
        HL_capacity_at_32c_kw=hl_cap, stability_ratio_HL_HG=ratio, area_required_m2=area_req,
        thermally_stable=stable, verdict=verdict
    )


def run_thermal_stability_suite() -> Dict[str, ThermalStabilityResult]:
    """Evaluates P-206 and P-404 under Normal Chiller, 50% Derated Chiller, and Tropical Cooling Tower (28 C)."""
    return {
        "P206_normal": solve_p206_thermal_stability("Chiller Normal (7,5 °C, 100%)", T_cw_c=7.5, chiller_avail=1.0),
        "P206_derated": solve_p206_thermal_stability("Chiller Derrateado (50%)", T_cw_c=7.5, chiller_avail=0.5),
        "P206_tower": solve_p206_thermal_stability("Torre Tropical Chocó (28 °C)", T_cw_c=28.0, chiller_avail=1.0),
        "P404_normal": solve_p404_thermal_stability("Chiller Normal (7,5 °C, 100%)", T_cw_c=7.5, chiller_avail=1.0),
        "P404_derated": solve_p404_thermal_stability("Chiller Derrateado (50%)", T_cw_c=7.5, chiller_avail=0.5),
        "P404_tower": solve_p404_thermal_stability("Torre Tropical Chocó (28 °C)", T_cw_c=28.0, chiller_avail=1.0),
    }


def plot_critical_fix1_dashboard(
    thermo_suite: Dict[str, ThermalStabilityResult],
    boiler_comp: Dict,
    water_comp: Dict,
    output_path: str = "Correccion_Critica1_Termodinamica_y_Estabilidad_v52.png",
) -> str:
    """4-panel Reviewer-2 Critical Fix #1 figure: Boiler PCI_ar, Closed Water Balance, P-206 T(t), and P-404 7-EDO T(t)."""
    fig, axes = plt.subplots(2, 2, figsize=(15.6, 10.4), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Corrección Crítica 1 (biopro_sim v5.2) — Cierre Termodinámico (PCI_ar), Balance Hídrico y Estabilidad Térmica dT/dt",
        fontsize=12.1, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: Crown Boiler Energy Correction (HHV Naive vs Direct 80% PCI_ar vs Pressed 50% PCI_ar)
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    cats = ["v5.1 HHV Ingenuo\n(80% hum., inválido)", "Directo 80% hum.\n(PCI_ar, incombustible)", "v5.2 Prensado 50%\n(P-503P + PCI_ar)"]
    q_bio = [boiler_comp["v51_bio_gj"], boiler_comp["direct80_bio_gj"], boiler_comp["v52_bio_gj"]]
    q_lpg = [boiler_comp["v51_lpg_gj"], boiler_comp["direct80_lpg_gj"], boiler_comp["v52_lpg_gj"]]
    x = np.arange(len(cats))
    ax.bar(x, q_bio, width=0.52, color=["#95A5A6", "#C0392B", "#1B4D3E"], alpha=0.88, label="Calor Útil Biomasa Coronas [GJ/año]")
    ax.bar(x, q_lpg, bottom=q_bio, width=0.52, color="#D4A359", alpha=0.88, label="Respaldo Térmico GLP Requerido [GJ/año]")
    for i, (qb, ql) in enumerate(zip(q_bio, q_lpg)):
        aut = qb / (qb + ql) * 100.0
        ax.text(i, qb / 2.0, f"{qb:,.0f} GJ\n({aut:.1f}%)", ha="center", va="center", color="white", fontsize=8.0, fontweight="bold")
        ax.text(i, qb + ql / 2.0, f"GLP: {ql:,.0f} GJ", ha="center", va="center", color="#1F2925", fontsize=7.8, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(cats, fontsize=8.2, fontweight="bold")
    ax.set_ylim(0, (q_bio[0] + q_lpg[0]) * 1.22)
    ax.set_ylabel("Balance Térmico Anual [GJ/año]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=7.8, frameon=True, facecolor="white")
    ax.set_title("A. Corrección Termodinámica Caldera P-503 (Prensado P-503P + PCI_ar)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel B: Closed Water Balance vs Hardcoded v5.1
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    w_lbls = ["v5.1 Fijo\n(Hardcoded)", "Lavado P-101\n(0,5 m³/t)", "CIP Unidades\n(S2–S4)", "Licor Prensa\nCoronas (P-503P)", "v5.2 PTAR\nCerrado Total"]
    w_vals = [
        water_comp["v51_hardcoded_m3"],
        water_comp["wash_p101_m3"],
        water_comp["cip_units_m3"],
        water_comp["crown_pressate_m3"],
        water_comp["v52_total_ptar_m3"],
    ]
    w_cols = ["#95A5A6", "#2E86AB", "#5DADE2", "#D4A359", "#1B4D3E"]
    xw = np.arange(len(w_lbls))
    bars = ax.bar(xw, w_vals, width=0.56, color=w_cols, alpha=0.90)
    for b in bars:
        hv = b.get_height()
        ax.text(b.get_x() + b.get_width()/2, hv + 90, f"{hv:,.0f}", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax.axhline(water_comp["v51_hardcoded_m3"], color="#C0392B", ls="--", lw=1.2, label=f"v5.1 anterior ({water_comp['v51_hardcoded_m3']:,.0f} m³/año)")
    ax.set_xticks(xw); ax.set_xticklabels(w_lbls, fontsize=8.0, fontweight="bold")
    ax.set_ylim(0, max(w_vals) * 1.24)
    ax.set_ylabel("Caudal Anual de Agua Residual [m³/año]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=8.0, frameon=True, facecolor="white")
    ax.set_title(f"B. Cierre Algebraico del Balance Hídrico (+{(water_comp['v52_total_ptar_m3']/water_comp['v51_hardcoded_m3']-1)*100:.1f}% vs. Fijo)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel C: P-206 Non-Isothermal T(t) Stability
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    for key, col, ls in [("P206_normal", "#1B4D3E", "-"), ("P206_derated", "#D4A359", "--"), ("P206_tower", "#C0392B", "-.")]:
        r = thermo_suite[key]
        ax.plot(r.t_h, r.T_c, color=col, lw=2.2, ls=ls,
                label=f"{r.scenario_name}: T_max={r.T_max_c:.1f} °C (HL/HG={r.stability_ratio_HL_HG:.2f})")
    ax.axhline(32.0, color="#2E86AB", ls=":", lw=1.3, label="Límite de calidad aromática (32,0 °C)")
    ax.set_xlabel("Tiempo de fermentación P-206 [h]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Temperatura del caldo T(t) [°C]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylim(29.0, 39.5)
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title("C. Balance Térmico Dinámico dT/dt en Fermentador Vino (P-206, UA=1,6 kW/K)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel D: P-404 7-ODE Non-Isothermal T(t) & Acetobacter Thermal Collapse
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    for key, col, ls in [("P404_normal", "#1B4D3E", "-"), ("P404_derated", "#D4A359", "--"), ("P404_tower", "#C0392B", "-.")]:
        r = thermo_suite[key]
        ax.plot(r.t_h, r.T_c, color=col, lw=2.2, ls=ls,
                label=f"{r.scenario_name}: T_max={r.T_max_c:.1f} °C | A_fin={r.final_product_gL:.1f} g/L (HL/HG={r.stability_ratio_HL_HG:.2f})")
    ax.axhline(33.0, color="#C0392B", ls=":", lw=1.4, label="Umbral letal térmico Acetobacter (>33,0 °C)")
    ax.set_xlabel("Tiempo de ciclo acetificación P-404 [h]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Temperatura del caldo T(t) [°C]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylim(29.0, 35.8)
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.4, frameon=True, facecolor="white")
    ax.set_title("D. Estabilidad Térmica 7-EDO en Acetificador (P-404): Chiller Indispensable en Chocó", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path


def solve_i2f_17c_thermal_audit(
    T_set_c: float = 17.0,
    T_amb_c: float = 30.0,
    T_cw_c: float = 7.5,
    UA_jacket_kw_K: float = 1.60,
    UA_amb_kw_K: float = 0.0375,   # 25 m2 insulated tank * 1.5 W/(m2*K)
    V_m3: float = 7.31,
    S0_gL: float = 158.83,
) -> Dict[str, float]:
    """
    Non-isothermal 4-ODE diagnostic audit for I2f (W4 L. thermotolerans + S. cerevisiae at 17 C in Chocó 30 C).
    Quantifies extended batch duration (~48 h), Moresi fermenter count N_F, sensible + ambient + reaction
    cooling load, and HL/HG stability ratio with T_cw = 7.5 C.
    """
    V_L = V_m3 * 1000.0
    mCp_kj_K = V_m3 * 1060.0 * 3.85
    # Cold-adapted sequential fermentation rate at 17 C (~3.8x slower than 30 C -> ~48 h cycle)
    mu_17 = 0.098
    Ks, Pmax, Yxs, Yps, kd = 1.50, 95.4, 0.0825, 0.4050, 0.004
    dH_kj_mol, MW_hex = 96.6, 180.1559
    S_tgt = S0_gL * 0.03
    W_agit = 1.2

    def _rates(y):
        X, S, P, T = max(y[0], 0.0), max(y[1], 0.0), max(y[2], 0.0), y[3]
        f_T = np.exp(0.055 * (T - 17.0))
        mu = mu_17 * f_T * (S / (Ks + S)) * max(0.0, 1.0 - P / Pmax)
        dS = -(mu * X) / Yxs
        HG_rxn = abs(dS) * V_L / MW_hex * dH_kj_mol / 3600.0
        HG_amb = UA_amb_kw_K * max(0.0, T_amb_c - T)
        u_v = float(np.clip((T - (T_set_c - 0.5)) / 1.0, 0.0, 1.0))
        HL = u_v * UA_jacket_kw_K * max(0.0, T - T_cw_c)
        return mu, dS, HG_rxn, HG_amb, HL

    def rhs(t, y):
        mu, dS, hg_r, hg_a, hl = _rates(y)
        X = max(y[0], 0.0)
        return [mu * X - kd * X, dS, Yps * (-dS), (hg_r + hg_a + W_agit - hl) * 3600.0 / mCp_kj_K]

    def ev_done(t, y):
        return y[1] - S_tgt
    ev_done.terminal = True
    ev_done.direction = -1

    # Initial sensible cool-down from 22 C MF outlet to 17 C (~14.3 MJ/t_pulp = 149 MJ/batch)
    sol = solve_ivp(rhs, [0.0, 96.0], [0.50, S0_gL, 0.0, 17.0], method="LSODA", events=ev_done, max_step=0.1)
    t_g = np.linspace(0.0, float(sol.t[-1]), 160)
    y_g = np.array([np.interp(t_g, sol.t, sol.y[i]) for i in range(4)])
    hg_tot = np.array([_rates(y_g[:, k])[2] + _rates(y_g[:, k])[3] + W_agit for k in range(len(t_g))])
    dur_h = float(t_g[-1])
    hg_max = float(np.max(hg_tot))
    hl_cap_18c = UA_jacket_kw_K * (18.5 - T_cw_c)
    ratio = hl_cap_18c / hg_max if hg_max > 0 else 99.0
    # Moresi fermenter count at peak must flow Q_peak = 0.55 m3/h, turnaround = 3.5 h, V_useful = 8.0 m3
    nf_moresi = 1.0 + 0.55 * (dur_h + 3.5) / 8.0
    q_amb_mj = float(np.trapezoid([_rates(y_g[:, k])[3] for k in range(len(t_g))], t_g) * 3.6)
    q_sens_mj = mCp_kj_K * (22.0 - 17.0) / 1000.0
    return {
        "duration_h": dur_h,
        "T_max_c": float(np.max(y_g[3])),
        "HG_max_kw": hg_max,
        "HL_cap_185c_kw": hl_cap_18c,
        "HL_HG_ratio": ratio,
        "nf_moresi_full_pulp": nf_moresi,
        "extra_fermenters_req": int(np.ceil(nf_moresi)) - 2,
        "extra_cool_sens_amb_mj_batch": q_sens_mj + q_amb_mj,
        "extra_elec_kwh_per_t_pulp": ((q_sens_mj + q_amb_mj) / (3.6 * 2.4)) / 10.4366,
    }
