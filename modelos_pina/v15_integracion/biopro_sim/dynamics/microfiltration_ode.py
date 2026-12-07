from dataclasses import dataclass
from typing import Dict, Optional
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt


@dataclass
class MicrofiltrationODEParams:
    """
    4-Resistance-in-Series Cross-Flow Microfiltration (0.2 um) Dynamic Model:
      R_t(t) = R_m + R_rf(t) + R_if_ex(t) + R_if_in(t)
    Grounded in Laorko et al. (2010, 2011) for pineapple juice 0.2 um MF and
    López et al. (2005) / Cetotec (2018) for hollow-fiber vinegar MF with backflushing.
    """
    Rm: float = 0.90e12                     # Clean membrane resistance [m^-1]
    alpha0_cake: float = 1.65e10            # Reversible cake growth coef [m^-1 / ((g/L)*LMH*h)]
    k_shear: float = 1.15                   # Cross-flow shear scouring rate at CFV_ref [h^-1]
    k_ex_irrev: float = 2.5e8               # External irreversible gel/adsorption coef
    k_in_pore: float = 5.5e9                # Internal pore-blocking coef
    R_in_max: float = 3.1e12                # Saturation ceiling of internal pore blocking [m^-1]
    s_compress: float = 0.45                # Cake compressibility exponent vs TMP
    tmp_ref_bar: float = 1.0                # Reference TMP [bar]
    cfv_ms: float = 2.5                     # Operating cross-flow velocity [m/s]
    cfv_ref_ms: float = 2.0                 # Reference CFV [m/s]
    mu0_pa_s: float = 0.00145               # Permeate viscosity [Pa*s] (pineapple must ~1.45 mPa*s; vinegar ~1.05)
    visc_slope: float = 0.0025              # Viscosity sensitivity to retentate conc [1/(g/L)]
    backflush_interval_h: Optional[float] = None  # Periodic backflush interval [h] (e.g., 0.5 h = 30 min)
    backflush_eff: float = 0.75             # Fraction of R_rf stripped per backflush pulse
    backflush_dur_h: float = 15.0 / 3600.0  # Backflush pulse duration [h] (15 s)
    backflush_flux_lmh: float = 60.0        # Reverse permeate pulse flux [LMH]
    j_min_lmh: float = 5.0                  # Minimum flux threshold triggering early CIP [LMH]
    pump_base_kw_at_ref_cfv: float = 2.5    # Recirculation pump power at cfv_ref [kW]
    min_foulant_conc_gL: float = 0.50       # Floor suspended/colloidal foulant conc [g/L]
    colloid_conc_gL: Optional[float] = None # Optional explicit colloidal foulant conc [g/L]


# Calibrated defaults for P-204 (Pre-centrifuged pineapple must 0.2 um ceramic MF, sin SO2)
# Reproduces Laorko et al. (2010): J_avg ~ 38.5 LMH at CFV=2.5 m/s, TMP=1.0 bar, Rrf~55%, Rif~36%
MF_MUST_02UM_DEFAULTS = MicrofiltrationODEParams(
    Rm=0.90e12, alpha0_cake=1.65e10, k_shear=1.15, k_ex_irrev=2.5e8,
    k_in_pore=5.5e9, R_in_max=3.1e12, s_compress=0.45,
    cfv_ms=2.5, cfv_ref_ms=2.0, mu0_pa_s=0.00145,
    backflush_interval_h=None, backflush_eff=0.75,
    pump_base_kw_at_ref_cfv=3.2, min_foulant_conc_gL=6.4, colloid_conc_gL=6.4
)

# Calibrated defaults for P-405 (Submerged vinegar 0.2 um hollow-fiber MF, Cetotec with 30-min backflush)
# Reproduces Cetotec/Lopez (2005): J_avg ~ 109 LMH with 30-min BF vs ~60 LMH without BF
MF_VINEGAR_02UM_DEFAULTS = MicrofiltrationODEParams(
    Rm=1.20e12, alpha0_cake=3.6e10, k_shear=0.40, k_ex_irrev=3.2e8,
    k_in_pore=2.8e9, R_in_max=1.35e12, s_compress=0.45,
    cfv_ms=2.2, cfv_ref_ms=2.0, mu0_pa_s=0.00105,
    backflush_interval_h=0.50, backflush_eff=0.85,
    pump_base_kw_at_ref_cfv=1.4, min_foulant_conc_gL=0.60, colloid_conc_gL=0.80
)


@dataclass
class MicrofiltrationODEResult:
    t_h: np.ndarray
    Vp_L: np.ndarray
    J_lmh: np.ndarray
    R_rf: np.ndarray
    R_if_ex: np.ndarray
    R_if_in: np.ndarray
    R_total: np.ndarray
    power_kw: np.ndarray
    duration_h: float
    j_initial_lmh: float
    j_final_lmh: float
    j_avg_lmh: float
    rm_pct: float
    r_rf_pct: float
    r_if_ex_pct: float
    r_if_in_pct: float
    n_backflushes: int
    backflush_loss_L: float
    early_cip_triggered: bool
    hermia_r2: Dict[str, float]
    dominant_hermia: str
    cfv_ms: float
    tmp_bar: float


def compute_hermia_fits(t_h: np.ndarray, J_lmh: np.ndarray) -> Dict[str, float]:
    """Linearized R^2 goodness-of-fit to the 4 Hermia (1982) fouling mechanisms."""
    m = (t_h > 0.02) & (J_lmh > 0.1)
    if np.sum(m) < 5:
        return {}
    t = t_h[m]
    J = J_lmh[m]
    J0 = float(J_lmh[0])

    def _r2(x, y):
        if np.std(y) < 1e-12:
            return 0.0
        return float(np.corrcoef(x, y)[0, 1] ** 2)

    return {
        "Bloqueo completo (n=2)":   _r2(t, np.log(J0 / J)),
        "Bloqueo estándar (n=1.5)": _r2(t, (1.0 / np.sqrt(J)) - (1.0 / np.sqrt(J0))),
        "Bloqueo intermedio (n=1)": _r2(t, (1.0 / J) - (1.0 / J0)),
        "Filtración torta (n=0)":   _r2(t, (1.0 / (J ** 2)) - (1.0 / (J0 ** 2))),
    }


def solve_microfiltration_ode(
    V0_L: float,
    area_m2: float,
    concentration_factor: float,
    tmp_bar: float,
    Cb0_gL: float,
    R_solute: float = 0.50,
    params: Optional[MicrofiltrationODEParams] = None,
    t_max_h: float = 20.0,
) -> MicrofiltrationODEResult:
    """
    Integrates the 4-resistance cross-flow microfiltration ODE system with optional
    periodic automated backflushing (piecewise LSODA integration) and Hermia diagnostics.
    """
    p = params or MF_MUST_02UM_DEFAULTS
    Vp_target = V0_L * (1.0 - 1.0 / concentration_factor)
    TMP_Pa = tmp_bar * 1e5
    Cb0 = max(Cb0_gL, p.min_foulant_conc_gL)
    Ccoll0 = p.colloid_conc_gL if p.colloid_conc_gL is not None else Cb0

    def eval_flux(Vp, Rrf, Rex, Rin):
        Vr = max(V0_L - Vp, V0_L / (concentration_factor * 1.15))
        vrf = V0_L / Vr
        Cb = Cb0 * (vrf ** R_solute)
        Ccoll = Ccoll0 * (vrf ** 0.5)
        mu = p.mu0_pa_s * (1.0 + p.visc_slope * max(0.0, Cb - Cb0))
        Rt = p.Rm + Rrf + Rex + Rin
        J_ms = TMP_Pa / (mu * Rt)
        return J_ms * 3.6e6, Cb, Ccoll, Rt

    def rhs(t, y):
        Vp, Rrf, Rex, Rin = [max(v, 0.0) for v in y]
        J, Cb, Ccoll, _ = eval_flux(Vp, Rrf, Rex, Rin)
        dVp = area_m2 * J
        tmp_f = (tmp_bar / p.tmp_ref_bar) ** p.s_compress
        cfv_f = p.cfv_ms / p.cfv_ref_ms
        dRrf = p.alpha0_cake * tmp_f * Cb * J - p.k_shear * (cfv_f ** 1.5) * Rrf
        dRex = p.k_ex_irrev * tmp_f * (1.0 / (cfv_f ** 0.6)) * Cb * J
        dRin = p.k_in_pore * Ccoll * J * max(0.0, 1.0 - Rin / p.R_in_max)
        return [dVp, dRrf, dRex, dRin]

    def ev_done(t, y):
        return Vp_target - y[0]
    ev_done.terminal = True
    ev_done.direction = -1

    def ev_jmin(t, y):
        J, _, _, _ = eval_flux(*y)
        return J - p.j_min_lmh
    ev_jmin.terminal = True
    ev_jmin.direction = -1

    t_cur = 0.0
    y_cur = [0.0, 0.0, 0.0, 0.0]
    t_list = [0.0]
    y_list = [list(y_cur)]
    n_bf = 0
    bf_loss_L = 0.0
    early_cip = False

    while t_cur < t_max_h and y_cur[0] < Vp_target - 1e-3:
        t_next = min(t_max_h, t_cur + p.backflush_interval_h) if p.backflush_interval_h else t_max_h
        sol = solve_ivp(
            rhs, [t_cur, t_next], y_cur,
            method="LSODA", events=[ev_done, ev_jmin], max_step=0.04, rtol=1e-6, atol=1e-8
        )
        t_list.extend(sol.t[1:].tolist())
        y_list.extend(sol.y[:, 1:].T.tolist())
        t_cur = float(sol.t[-1])
        y_cur = sol.y[:, -1].tolist()

        if len(sol.t_events[0]) > 0:
            break
        if len(sol.t_events[1]) > 0:
            early_cip = True
            break
        if p.backflush_interval_h and t_cur < t_max_h:
            n_bf += 1
            loss = area_m2 * p.backflush_flux_lmh * p.backflush_dur_h
            bf_loss_L += loss
            t_cur += p.backflush_dur_h
            y_cur[0] = max(0.0, y_cur[0] - loss)
            y_cur[1] = y_cur[1] * (1.0 - p.backflush_eff)
            t_list.append(t_cur)
            y_list.append(list(y_cur))

    t_arr = np.array(t_list)
    y_arr = np.array(y_list)
    J_arr = np.zeros(len(t_arr))
    Rt_arr = np.zeros(len(t_arr))
    for i in range(len(t_arr)):
        J_arr[i], _, _, Rt_arr[i] = eval_flux(*y_arr[i])

    # Turbulent recirculation pump power scales ~ CFV^2.2 + pressure work
    p_recirc = p.pump_base_kw_at_ref_cfv * ((p.cfv_ms / p.cfv_ref_ms) ** 2.2)
    p_arr = p_recirc + 0.08 * (tmp_bar / p.tmp_ref_bar) * (Rt_arr / 1e12)

    t_end = float(t_arr[-1])
    Rt_end = float(Rt_arr[-1])
    j_avg = float(y_arr[-1, 0]) / (area_m2 * t_end) if t_end > 0 else 0.0

    # Hermia diagnostic is physically meaningful on continuous non-backflushed decay curves
    h_fits = compute_hermia_fits(t_arr, J_arr) if n_bf == 0 else {}
    dom_h = max(h_fits, key=h_fits.get) if h_fits else "Controlado por Backflush periódico"

    return MicrofiltrationODEResult(
        t_h=t_arr,
        Vp_L=y_arr[:, 0],
        J_lmh=J_arr,
        R_rf=y_arr[:, 1],
        R_if_ex=y_arr[:, 2],
        R_if_in=y_arr[:, 3],
        R_total=Rt_arr,
        power_kw=p_arr,
        duration_h=t_end,
        j_initial_lmh=float(J_arr[0]),
        j_final_lmh=float(J_arr[-1]),
        j_avg_lmh=j_avg,
        rm_pct=p.Rm / Rt_end * 100.0,
        r_rf_pct=float(y_arr[-1, 1]) / Rt_end * 100.0,
        r_if_ex_pct=float(y_arr[-1, 2]) / Rt_end * 100.0,
        r_if_in_pct=float(y_arr[-1, 3]) / Rt_end * 100.0,
        n_backflushes=n_bf,
        backflush_loss_L=bf_loss_L,
        early_cip_triggered=early_cip,
        hermia_r2=h_fits,
        dominant_hermia=dom_h,
        cfv_ms=p.cfv_ms,
        tmp_bar=tmp_bar,
    )


def simulate_mf_parametric_study(
    V0_must_L: float = 7696.0,
    V0_vin_L: float = 3606.0,
) -> Dict[str, MicrofiltrationODEResult]:
    """
    Runs a structured parametric study across CFV (1.5, 2.5, 3.4 m/s) and Backflush
    for P-204 (Must MF 0.2 um) and P-405 (Vinegar MF 0.2 um).
    """
    out = {}
    for cfv in (1.5, 2.5, 3.4):
        p_nobf = MicrofiltrationODEParams(**{**MF_MUST_02UM_DEFAULTS.__dict__, "cfv_ms": cfv, "backflush_interval_h": None})
        out[f"P204_CFV{cfv:.1f}_noBF"] = solve_microfiltration_ode(V0_must_L, 35.0, 20.0, 1.0, 6.4, 0.50, p_nobf)
    p_bf = MicrofiltrationODEParams(**{**MF_MUST_02UM_DEFAULTS.__dict__, "cfv_ms": 2.5, "backflush_interval_h": 0.50})
    out["P204_CFV2.5_BF30m"] = solve_microfiltration_ode(V0_must_L, 35.0, 20.0, 1.0, 6.4, 0.50, p_bf)

    # P-405 Vinegar MF with vs without automated backflush (Cetotec)
    p_v_nobf = MicrofiltrationODEParams(**{**MF_VINEGAR_02UM_DEFAULTS.__dict__, "backflush_interval_h": None})
    p_v_bf = MF_VINEGAR_02UM_DEFAULTS
    out["P405_noBF"] = solve_microfiltration_ode(V0_vin_L, 6.0, 20.0, 1.2, 0.60, 1.0, p_v_nobf)
    out["P405_BF30m"] = solve_microfiltration_ode(V0_vin_L, 6.0, 20.0, 1.2, 0.60, 1.0, p_v_bf)
    return out


def plot_microfiltration_dynamics(
    study: Dict[str, MicrofiltrationODEResult],
    output_path: str = "Dinamica_Microfiltracion_P204_P405_v31.png",
) -> str:
    """4-panel publication-grade MF dynamics figure: CFV/BF curves, Vinegar sawtooth BF, 4-Resistance split, and Hermia R^2."""
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 10.2), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Modelado Dinámico de Microfiltración Tangencial 0,2 µm (biopro_sim v3.1) | Mosto sin SO2 (P-204) y Vinagre (P-405)",
        fontsize=12.3, fontweight="bold", color="#1B4D3E", y=0.98
    )

    # Panel A: P-204 Must MF across CFV (Laorko et al. 2010) & Backflush
    ax = axes[0, 0]
    ax.set_facecolor("#FAFDFC")
    r15 = study["P204_CFV1.5_noBF"]
    r25 = study["P204_CFV2.5_noBF"]
    r34 = study["P204_CFV3.4_noBF"]
    rbf = study["P204_CFV2.5_BF30m"]
    ax.plot(r15.t_h, r15.J_lmh, color="#C0392B", lw=2.0, ls="--", label=f"CFV 1,5 m/s sin BF (J_prom={r15.j_avg_lmh:.1f} LMH, t={r15.duration_h:.2f} h)")
    ax.plot(r25.t_h, r25.J_lmh, color="#1B4D3E", lw=2.4, label=f"CFV 2,5 m/s Base sin BF (J_prom={r25.j_avg_lmh:.1f} LMH, t={r25.duration_h:.2f} h)")
    ax.plot(r34.t_h, r34.J_lmh, color="#2E86AB", lw=2.0, ls="-.", label=f"CFV 3,4 m/s sin BF (J_prom={r34.j_avg_lmh:.1f} LMH, t={r34.duration_h:.2f} h)")
    ax.plot(rbf.t_h, rbf.J_lmh, color="#D4A359", lw=1.8, alpha=0.92, label=f"CFV 2,5 m/s + BF 30 min (J_prom={rbf.j_avg_lmh:.1f} LMH, t={rbf.duration_h:.2f} h)")
    ax.axhline(40.0, color="#546E7A", ls=":", lw=1.2, label="Flujo constante v2.0 (40,0 LMH)")
    ax.set_ylim(0, 125)
    ax.set_xlabel("Tiempo de filtración [h]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Flujo de Permeado J(t) [LMH]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=7.5, frameon=True, facecolor="white")
    ax.set_title("A. P-204 MF Mosto 0,2 µm (35 m2): Efecto de CFV y Retrolavado (Backflush)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel B: P-405 Vinegar Hollow-Fiber MF (Sawtooth Backflush vs No-BF)
    ax = axes[0, 1]
    ax.set_facecolor("#FAFDFC")
    v_no = study["P405_noBF"]
    v_bf = study["P405_BF30m"]
    ax.plot(v_no.t_h, v_no.J_lmh, color="#C0392B", lw=2.2, ls="--", label=f"Sin Backflush: J_prom={v_no.j_avg_lmh:.1f} LMH (t={v_no.duration_h:.2f} h)")
    ax.plot(v_bf.t_h, v_bf.J_lmh, color="#1B4D3E", lw=2.1, label=f"Con Backflush 30 min (Cetotec): J_prom={v_bf.j_avg_lmh:.1f} LMH (t={v_bf.duration_h:.2f} h, {v_bf.n_backflushes} pulsos)")
    ax.axhline(100.0, color="#2E86AB", ls=":", lw=1.2, label="Flujo constante v2.0 (100,0 LMH)")
    ax.annotate(f"Ahorro de ciclo:\n-{v_no.duration_h - v_bf.duration_h:.1f} h/lote (-{(1 - v_bf.duration_h/v_no.duration_h)*100:.0f}%)",
                xy=(v_bf.duration_h, v_bf.j_final_lmh), xytext=(v_bf.duration_h + 1.0, 130),
                arrowprops=dict(arrowstyle="->", color="#1B4D3E", lw=1.3),
                fontsize=8.2, fontweight="bold", color="#1B4D3E",
                bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#CBD5D1"))
    ax.set_ylim(0, 260)
    ax.set_xlabel("Tiempo de filtración [h]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.set_ylabel("Flujo de Permeado J(t) [LMH]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(True, ls="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=7.6, frameon=True, facecolor="white")
    ax.set_title("B. P-405 MF Vinagre Fibra Hueca 0,2 µm (6 m2): Efecto del Backflush Automático", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel C: 4-Resistance Decomposition (Rm, Rrf, Rif-ex, Rif-in)
    ax = axes[1, 0]
    ax.set_facecolor("#FAFDFC")
    cases_c = [
        ("P-204 Mosto\n(CFV 1,5 sin BF)", r15),
        ("P-204 Mosto\n(CFV 2,5 Base)", r25),
        ("P-204 Mosto\n(CFV 2,5 + BF)", rbf),
        ("P-405 Vinagre\n(Sin BF)", v_no),
        ("P-405 Vinagre\n(Con BF 30m)", v_bf),
    ]
    xc = np.arange(len(cases_c))
    rm_v = [c[1].rm_pct for c in cases_c]
    rf_v = [c[1].r_rf_pct for c in cases_c]
    ex_v = [c[1].r_if_ex_pct for c in cases_c]
    in_v = [c[1].r_if_in_pct for c in cases_c]

    ax.bar(xc, rm_v, width=0.55, color="#546E7A", label="Rm (Membrana limpia)")
    ax.bar(xc, rf_v, bottom=rm_v, width=0.55, color="#D4A359", label="Rrf (Torta reversible — lavable agua/BF)")
    b2 = np.array(rm_v) + np.array(rf_v)
    ax.bar(xc, ex_v, bottom=b2, width=0.55, color="#E67E22", label="Rif-ex (Irreversible externo — CIP NaOH)")
    b3 = b2 + np.array(ex_v)
    ax.bar(xc, in_v, bottom=b3, width=0.55, color="#C0392B", label="Rif-in (Bloqueo interno de poro — CIP/NaOCl)")
    for i, (_, r_o) in enumerate(cases_c):
        ax.text(i, 102.5, f"Rt={r_o.R_total[-1]/1e12:.1f}e12", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#222826")
    ax.set_xticks(xc); ax.set_xticklabels([c[0] for c in cases_c], fontsize=7.9, fontweight="bold")
    ax.set_ylim(0, 118)
    ax.set_ylabel("Contribución a Resistencia Total Rt [%]", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.25), ncol=2, fontsize=7.5, frameon=True, facecolor="white")
    ax.set_title("C. Descomposición de 4 Resistencias (Laorko et al., 2011)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    # Panel D: Hermia (1982) Diagnostic R^2 Comparison (P-204 Base vs P-405 No-BF)
    ax = axes[1, 1]
    ax.set_facecolor("#FAFDFC")
    h_keys = list(r25.hermia_r2.keys())
    xh = np.arange(len(h_keys))
    w = 0.35
    v_p204 = [r25.hermia_r2[k] for k in h_keys]
    v_p405 = [v_no.hermia_r2[k] for k in h_keys]
    b_a = ax.bar(xh - w/2, v_p204, width=w, color="#1B4D3E", alpha=0.88, label="P-204 Mosto Piña (0,2 µm cerámica)")
    b_b = ax.bar(xh + w/2, v_p405, width=w, color="#2E86AB", alpha=0.88, label="P-405 Vinagre sin BF (0,2 µm fibra hueca)")
    for b in list(b_a) + list(b_b):
        h_v = b.get_height()
        ax.text(b.get_x() + b.get_width()/2, h_v + 0.012, f"{h_v:.3f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax.set_xticks(xh); ax.set_xticklabels([k.replace(" (", "\n(") for k in h_keys], fontsize=8.0, fontweight="bold")
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Coeficiente de Determinación R² (Hermia)", fontsize=9.2, fontweight="bold", color="#1B4D3E")
    ax.grid(axis="y", ls="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.8, frameon=True, facecolor="white")
    ax.set_title("D. Verificación de Consistencia Mecanística (Hermia, 1982 — Modelo-a-Modelo)", fontsize=9.8, fontweight="bold", color="#1B4D3E")

    plt.tight_layout(rect=[0.01, 0.04, 0.99, 0.94])
    plt.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path
