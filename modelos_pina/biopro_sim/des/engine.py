from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from .kernel import DESEnvironment, FiniteBuffer, PriorityPool, StateInterval
from .calendar import ShiftCalendar, generate_may_peak_arrivals
from .dispatch_rules import DispatchConfig
from ..fenomenos.fermentation_ode import MonodKineticParams, solve_alcoholic_fermentation_ode
from ..fenomenos.acetification_ode import solve_acetification_ode

_CACHED_ACET_SURVIVAL: Optional[Tuple[np.ndarray, np.ndarray]] = None


def _get_cached_acet_survival_curve() -> Tuple[np.ndarray, np.ndarray]:
    """Pre-computes continuous 6-EDO survival curve S(dt_s) across [0..60 s] once per process."""
    global _CACHED_ACET_SURVIVAL
    if _CACHED_ACET_SURVIVAL is None:
        dts = np.array([0.0, 5.0, 12.0, 20.0, 30.0, 45.0, 60.0])
        survs = np.array([
            solve_acetification_ode(outage_duration_s=float(dt), outage_start_h=8.0).survival_pct_post_outage
            for dt in dts
        ])
        _CACHED_ACET_SURVIVAL = (dts, survs)
    return _CACHED_ACET_SURVIVAL


class LivePowerTracker:
    """Tracks instantaneous ZNI process electrical load [kWe] and chilled water [kW_th]."""
    def __init__(self, env: DESEnvironment, base_cont_kw: float = 16.9, chiller_cop: float = 3.0):
        self.env = env
        self.chiller_cop = chiller_cop
        self.proc_kw = float(base_cont_kw)  # P-501 (5.7) + P-502 (1.0) + P-503 (3.0) + P-404 air (7.2)
        self.cool_kw_th = 0.0
        self.hist_t: List[float] = [0.0]
        self.hist_proc_kw: List[float] = [self.proc_kw]
        self.hist_cool_kw: List[float] = [0.0]

    @property
    def total_kw(self) -> float:
        return self.proc_kw + self.cool_kw_th / self.chiller_cop

    def add(self, d_proc_kw: float = 0.0, d_cool_kw_th: float = 0.0) -> None:
        self.proc_kw = max(0.0, self.proc_kw + d_proc_kw)
        self.cool_kw_th = max(0.0, self.cool_kw_th + d_cool_kw_th)
        self.hist_t.append(self.env.now)
        self.hist_proc_kw.append(self.proc_kw)
        self.hist_cool_kw.append(self.cool_kw_th)

    def sample_regular_grid(self, horizon_h: float, dt_h: float = 0.25, start_h: float = 0.0) -> Dict[str, np.ndarray]:
        t_grid_abs = np.arange(start_h, start_h + horizon_h + 1e-9, dt_h)
        t_grid = t_grid_abs - start_h
        ht = np.array(self.hist_t)
        hp = np.array(self.hist_proc_kw)
        hc = np.array(self.hist_cool_kw)
        # Step-function (right-continuous zero-order hold) sampling
        idx = np.searchsorted(ht, t_grid_abs, side="right") - 1
        idx = np.clip(idx, 0, len(ht) - 1)
        p_arr = hp[idx]
        c_arr = hc[idx]
        p_chil = c_arr / self.chiller_cop
        return {
            "time_h": t_grid,
            "power_process_kw": p_arr,
            "power_chiller_kw": p_chil,
            "power_total_kw": p_arr + p_chil,
            "cooling_kw_th": c_arr,
        }


@dataclass
class DESSimulationResult:
    scenario_name: str
    config: DispatchConfig
    horizon_h: float
    fruit_arrived_t: float
    fruit_processed_t: float
    fruit_spoiled_t: float
    fruit_remaining_t: float
    spoilage_pct: float
    batches_started: int
    wine_batches_done: int
    bromelain_batches_done: int
    vinegar_batches_done: int
    wine_produced_m3: float
    vinegar_produced_m3: float
    bromelain_powder_kg: float
    flour_produced_t: float
    peak_power_kw: float
    avg_power_kw: float
    hours_above_cap: float
    peak_cooling_kw: float
    cip_total_wait_h: float
    operator_total_wait_h: float
    p305_blocked_h: float
    mechanical_faults: int
    zni_outages_total: int
    zni_zero_runs: int
    bromelain_activity_retention_pct: float
    bromelain_haccp_violations: int
    mean_uf2_hold_h: float
    w1_dealc_m3: float
    v1_glaze_m3: float
    v23_oak_m3: float
    w1_etoh_distillate_t: float
    oak_battery_peak_m3: float
    state_breakdown: List[Dict[str, Any]]
    state_log: List[StateInterval]
    event_log: List[Dict[str, Any]]
    power_ts: Dict[str, np.ndarray]
    buffer_histories: Dict[str, Tuple[np.ndarray, np.ndarray, float]]


def run_des_peak_month(
    config: Optional[DispatchConfig] = None,
    total_fruit_may_t: float = 640.0,
    horizon_days: int = 30,
    warmup_days: int = 0,
    april_fruit_month_t: float = 615.0,
) -> DESSimulationResult:
    """
    Executes a 30-day (720 h) INOSIM-style Discrete-Event Simulation of the Escala B
    pineapple biorefinery during the May peak harvest (640 t/month, EVA 2022 Chocó).
    When warmup_days > 0 (e.g., 7 days), simulates late-April harvest first to eliminate
    cold-start initialization bias before measuring the 30-day May window.
    """
    cfg = config or DispatchConfig()
    warmup_h = float(warmup_days * 24.0)
    horizon_h = float(horizon_days * 24.0)
    total_sim_h = warmup_h + horizon_h
    rng = np.random.default_rng(cfg.seed)
    rng_zni = np.random.default_rng(cfg.seed + 999)

    hol_day = warmup_days + 14
    arr_holidays = (hol_day,) if cfg.include_monday_holiday else ()
    plant_holidays = () if (cfg.extraordinary_holiday_shift or not cfg.include_monday_holiday) else (hol_day,)
    cal_arrivals = ShiftCalendar(shift_start_h=6.0, shift_end_h=18.0, closed_weekdays=(6,), holiday_days=arr_holidays)
    cal = ShiftCalendar(shift_start_h=6.0, shift_end_h=18.0, closed_weekdays=(6,), holiday_days=plant_holidays)
    env = DESEnvironment()
    base_kw = 6.7 + (3.0 if cfg.boiler_enabled else 0.0) + (9.6 if cfg.p404_resized_8m3 else 7.2)
    power = LivePowerTracker(env, base_cont_kw=base_kw, chiller_cop=3.0)

    # Equipment Pools (exact Escala B ratings)
    pools: Dict[str, PriorityPool] = {
        "P-101": PriorityPool(env, "P-101", 1),
        "P-201": PriorityPool(env, "P-201", 1),
        "P-202": PriorityPool(env, "P-202", 1),
        "P-203": PriorityPool(env, "P-203", 1),
        "P-204": PriorityPool(env, "P-204", 1),
        "P-206": PriorityPool(env, "P-206", 2),  # 2 x 10 m3 Stagger Mode
        "P-209": PriorityPool(env, "P-209", 1),
        "P-301": PriorityPool(env, "P-301", 1),
        "P-302": PriorityPool(env, "P-302", 1),
        "P-304": PriorityPool(env, "P-304", 1),
        "P-305": PriorityPool(env, "P-305", 1),
        "P-306": PriorityPool(env, "P-306", 1),  # 500 L Lyophilizer (May bottleneck!)
        "P-402": PriorityPool(env, "P-402", 2),  # 2 x 5 m3 Stagger Mode
        "P-404": PriorityPool(env, "P-404", 1),  # 6 m3 Submerged Acetifier
        "P-405": PriorityPool(env, "P-405", 1),
        "P-210": PriorityPool(env, "P-210", 1),  # W1 Dealcoholization vacuum skid + condenser chiller (v6.4)
        "P-211": PriorityPool(env, "P-211", 1),  # W1 Tunnel pasteurizer + aseptic 750 mL filling (v6.4)
        "P-407": PriorityPool(env, "P-407", 1),  # V1 Balsamic glaze vacuum kettle + viscous 250 mL filler (v6.4)
        "P-408": PriorityPool(env, "P-408", 1),  # V2/V3 Oak aging (316L) + 500 mL glass filler (v6.4)
        "P-504": PriorityPool(env, "P-504", 1),  # PTAR Electrocoagulation (deferrable load!)
    }

    # Shared Plant Resources (INOSIM shared skids & shift crew)
    cip_skid = PriorityPool(env, "CIP_Skid", cfg.cip_skids)
    operators = PriorityPool(env, "Operarios", cfg.operators_per_shift)

    # Finite Buffers (simpy.Container equivalent)
    buf_must = FiniteBuffer(env, "P-205 Mosto (10 m3)", cfg.must_store_cap_L, 0.0, "L")
    buf_perm = FiniteBuffer(env, "P-401 Permeado (6 m3)", cfg.permeate_store_cap_L, 0.0, "L")
    buf_uf2_ret = FiniteBuffer(env, "Buffer Frío UF-2 (L)", cfg.uf2_cold_buffer_L, 0.0, "L")
    buf_ptar_ww = FiniteBuffer(env, "Tanque Efluente PTAR (m3)", 120.0, 0.0, "m3")

    # Perishable Fruit Hopper (FIFO queue of [arrival_t, mass_t])
    fruit_lots: List[List[float]] = []
    fruit_hist_t: List[float] = [0.0]
    fruit_hist_lvl: List[float] = [0.0]

    def _fruit_lvl() -> float:
        return sum(x[1] for x in fruit_lots)

    def _rec_fruit():
        fruit_hist_t.append(env.now)
        fruit_hist_lvl.append(_fruit_lvl())

    # Metrics counters
    stats = {
        "fruit_arrived_t": 0.0,
        "fruit_processed_t": 0.0,
        "fruit_spoiled_t": 0.0,
        "batches_started": 0,
        "wine_batches_done": 0,
        "bromelain_batches_done": 0,
        "vinegar_batches_done": 0,
        "wine_m3": 0.0,
        "vinegar_m3": 0.0,
        "bromelain_kg": 0.0,
        "flour_t": 0.0,
        "p305_blocked_h": 0.0,
        "mechanical_faults": 0,
        "zni_outages_total": 0,
        "zni_zero_runs": 0,
        "p404_zero_run_flag": False,
        "p404_active": False,
        "uf2_hold_times_h": [],
        "brom_retentions": [],
        "brom_haccp_viol": 0,
        "w1_m3": 0.0,
        "v1_glaze_m3": 0.0,
        "v23_oak_m3": 0.0,
        "w1_etoh_t": 0.0,
        "oak_holdup_m3": 0.0,
        "oak_battery_peak_m3": 0.0,
    }
    uf2_put_timestamps: Dict[int, float] = {}
    # First-order bromelain enzymatic inactivation rate kd(T) [h^-1] (Arrhenius, Ea ~ 65 kJ/mol, ref 0.0025 h^-1 at 4 C -> ~0.020 h^-1 at 25 C)
    T_buf_K = cfg.uf2_buffer_temp_c + 273.15
    kd_brom_h = 0.0025 * float(np.exp((-65000.0 / 8.314) * (1.0 / T_buf_K - 1.0 / 277.15)))

    # Helper: run a CIP step sharing the CIP_Skid pool
    def do_cip(equip_id: str, slot: str, section: str, batch_id: int, cip_dur_h: float, cip_kw: float = 2.0):
        t_req = env.now
        cip_slot = yield cip_skid.request(priority=5)
        w_h = env.now - t_req
        if w_h > 1e-4:
            cip_skid.total_wait_h += w_h
            cip_skid.wait_count += 1
            env.log_state(equip_id, slot, section, "WAITING_RESOURCE", batch_id, t_req, env.now, note="Esperando CIP_Skid")
        t_s = env.now
        power.add(d_proc_kw=cip_kw)
        yield env.timeout(cip_dur_h)
        power.add(d_proc_kw=-cip_kw)
        env.log_state(equip_id, slot, section, "CIP", batch_id, t_s, env.now, power_kw=cip_kw)
        cip_skid.release(cip_slot)

    # Helper: optional mechanical downtime injection (INOSIM MTBF/MTTR)
    def maybe_mech_fault(equip_id: str, slot: str, section: str, batch_id: int, prob: float, mttr_range: Tuple[float, float]):
        if cfg.enable_mechanical_faults and rng.random() < prob:
            dt = float(rng.uniform(mttr_range[0], mttr_range[1]))
            stats["mechanical_faults"] += 1
            env.log_event("FAULT", equip_id, batch_id, f"Falla mecánica en {slot} (reparación {dt:.1f} h)", dt)
            t0 = env.now
            yield env.timeout(dt)
            env.log_state(equip_id, slot, section, "DOWNTIME", batch_id, t0, env.now, note="Falla mecánica")

    # Helper: VBA-style ZNI Load-Shedding Gate
    def wait_for_power_headroom(equip_id: str, slot: str, section: str, batch_id: int, req_kw: float, max_wait_h: float = 6.0):
        if not cfg.enable_load_shedding:
            return
        t_start_wait = env.now
        while power.total_kw + req_kw > cfg.zni_power_cap_kw and (env.now - t_start_wait) < max_wait_h:
            yield env.timeout(0.25)
        if env.now > t_start_wait + 1e-4:
            env.log_state(equip_id, slot, section, "WAITING_RESOURCE", batch_id, t_start_wait, env.now, note="Load-Shedding ZNI")

    # ==========================================================================
    # PROCESS CHAINS (S2 WINE, S3 BROMELAIN, S4 VINEGAR, S5 PTAR)
    # ==========================================================================

    # --- S2: Pulp -> Maceration/Press -> Cent/MF -> P-205 Must Buffer ---
    def run_s2_upstream(batch_id: int, scale: float):
        # P-201 + P-202 (Maceration + Belt Press)
        s201 = yield pools["P-201"].request(priority=10)
        s202 = yield pools["P-202"].request(priority=10)
        t_q = env.now
        op_slot = yield operators.request(priority=10)
        if env.now > t_q + 1e-4:
            operators.total_wait_h += (env.now - t_q)
            env.log_state("P-202", s202, "S2_Vino", "WAITING_RESOURCE", batch_id, t_q, env.now, note="Espera Operario")

        dur = 5.20 * scale * float(rng.uniform(0.95, 1.05))
        yield from maybe_mech_fault("P-202", s202, "S2_Vino", batch_id, prob=0.04, mttr_range=(1.5, 4.0))
        t0 = env.now
        power.add(d_proc_kw=11.5)  # P-201 (2.5) + P-202 (9.0)
        yield env.timeout(dur)
        power.add(d_proc_kw=-11.5)
        env.log_state("P-201", s201, "S2_Vino", "PROCESSING", batch_id, t0, env.now, power_kw=2.5)
        env.log_state("P-202", s202, "S2_Vino", "PROCESSING", batch_id, t0, env.now, power_kw=9.0)
        operators.release(op_slot)
        yield from do_cip("P-202", s202, "S2_Vino", batch_id, 0.50, 1.5)
        pools["P-201"].release(s201)
        pools["P-202"].release(s202)

        # P-203 (Centrifuge) + P-204 (Dynamic MF 0.2 um)
        s203 = yield pools["P-203"].request(priority=10)
        s204 = yield pools["P-204"].request(priority=10)
        t0 = env.now
        dur_c = 4.25 * scale
        power.add(d_proc_kw=4.0, d_cool_kw_th=23.7)
        yield env.timeout(dur_c)
        power.add(d_proc_kw=-4.0, d_cool_kw_th=-23.7)
        env.log_state("P-203", s203, "S2_Vino", "PROCESSING", batch_id, t0, env.now, power_kw=4.0, cooling_kw=23.7)
        pools["P-203"].release(s203)

        t0 = env.now
        dur_mf = 5.40 * scale * float(rng.uniform(0.92, 1.12))  # Fouling variability
        power.add(d_proc_kw=5.8)
        yield env.timeout(dur_mf)
        power.add(d_proc_kw=-5.8)
        env.log_state("P-204", s204, "S2_Vino", "PROCESSING", batch_id, t0, env.now, power_kw=5.8)

        # Transfer sterile must to finite P-205 buffer (can BLOCK P-204 if P-205 is full!)
        must_vol_L = 7277.5 * scale
        t_blk = env.now
        yield buf_must.put(must_vol_L)
        if env.now > t_blk + 1e-4:
            env.log_state("P-204", s204, "S2_Vino", "BLOCKED", batch_id, t_blk, env.now, note="Bloqueado por P-205 lleno")

        yield from do_cip("P-204", s204, "S2_Vino", batch_id, 1.00, 2.0)
        pools["P-204"].release(s204)

        # Deposit wastewater from S2 into PTAR buffer
        yield buf_ptar_ww.put(7.6 * scale)
        # Trigger Wine Fermentation downstream
        env.process(run_s2_fermentation(batch_id, scale, must_vol_L))

    # --- S2 Downstream: P-206 Wine Fermentation (2x10 m3, Stochastic Monod EDO) + Bottling ---
    def run_s2_fermentation(batch_id: int, scale: float, must_vol_L: float):
        t_q = env.now
        slot = yield pools["P-206"].request(priority=10)
        pass  # Batch queue wait tracked separately; unit itself was busy with prior batch

        # Pull from P-205 buffer (1 h fast pump transfer)
        yield buf_must.get(must_vol_L)
        t0 = env.now
        power.add(d_proc_kw=1.5)
        yield env.timeout(1.0)
        power.add(d_proc_kw=-1.5)
        env.log_state("P-206", slot, "S2_Vino", "PROCESSING", batch_id, t0, env.now, power_kw=1.5, note="Carga P-205")

        # Dynamic Monod ODE (sample from v4.0 identifiability band if enabled)
        if cfg.enable_stochastic_kinetics:
            mu_s = float(rng.triangular(0.28, 0.363, 0.48))
        else:
            mu_s = 0.363
        ode_res = solve_alcoholic_fermentation_ode(
            S0_gL=158.83, volume_m3=must_vol_L / 1000.0,
            params=MonodKineticParams(mu_max=mu_s, X0=0.50, target_conversion=0.97), n_grid=40
        )
        # Step through 4 piecewise segments of real dynamic cooling curve!
        segs = 4
        edges = np.linspace(0, len(ode_res.t_h) - 1, segs + 1, dtype=int)
        for k in range(segs):
            i0, i1 = edges[k], edges[k + 1]
            dt_s = float(ode_res.t_h[i1] - ode_res.t_h[i0])
            q_seg = float(np.mean(ode_res.q_cool_kw[i0:i1 + 1]))
            ts = env.now
            power.add(d_proc_kw=1.5, d_cool_kw_th=q_seg)
            yield env.timeout(dt_s)
            power.add(d_proc_kw=-1.5, d_cool_kw_th=-q_seg)
            env.log_state("P-206", slot, "S2_Vino", "PROCESSING", batch_id, ts, env.now, power_kw=1.5, cooling_kw=q_seg)

        # Discharge + CIP
        t0 = env.now
        power.add(d_proc_kw=1.5)
        yield env.timeout(1.0)
        power.add(d_proc_kw=-1.5)
        env.log_state("P-206", slot, "S2_Vino", "PROCESSING", batch_id, t0, env.now, power_kw=1.5, note="Descarga")
        yield from do_cip("P-206", slot, "S2_Vino", batch_id, 1.50, 1.5)
        pools["P-206"].release(slot)

        # Split wine into classic/BiB vs W1 dealcoholization when v6.4 specialties are active
        main_wine_share = (1.0 - cfg.share_w1_dealc) if cfg.enable_v64_specialties else 1.0
        if cfg.enable_v64_specialties and cfg.share_w1_dealc > 1e-4:
            env.process(run_s2_w1_dealc(batch_id, scale, cfg.share_w1_dealc))

        # P-209 Bottling / BiB (during staffed shift)
        w_sh = cal.time_until_next_shift_start(env.now, min_remaining_h=1.0)
        if w_sh > 0:
            yield env.timeout(w_sh)
        s209 = yield pools["P-209"].request(priority=12)
        if cfg.wine_bulk_bib:
            t0 = env.now
            dur_b = 2.00 * scale * main_wine_share
            power.add(d_proc_kw=5.5, d_cool_kw_th=6.0)
            yield env.timeout(dur_b)
            power.add(d_proc_kw=-5.5, d_cool_kw_th=-6.0)
            env.log_state("P-209", s209, "S2_Vino", "PROCESSING", batch_id, t0, env.now, power_kw=5.5, cooling_kw=6.0, note="Llenado BiB")
        else:
            yield from wait_for_power_headroom("P-209", s209, "S2_Vino", batch_id, req_kw=13.7, max_wait_h=8.0)
            t0 = env.now
            dur_b = 6.21 * scale * main_wine_share
            power.add(d_proc_kw=11.0, d_cool_kw_th=8.0)  # P-207 + P-208 + P-209 integrated finishing
            yield env.timeout(dur_b)
            power.add(d_proc_kw=-11.0, d_cool_kw_th=-8.0)
            env.log_state("P-209", s209, "S2_Vino", "PROCESSING", batch_id, t0, env.now, power_kw=11.0, cooling_kw=8.0)
        pools["P-209"].release(s209)

        stats["wine_batches_done"] += 1
        stats["wine_m3"] += 6.9825 * scale * main_wine_share

    # --- S2 Specialty (v6.4): I2e W1 Dealcoholization Vacuum Skid (P-210) + Tunnel Pasteurizer (P-211) ---
    def run_s2_w1_dealc(batch_id: int, scale: float, share_w1: float):
        s210 = yield pools["P-210"].request(priority=14)
        # P-210 draws 5.5 kWe pumps + 55.2 kW_th vacuum condenser chiller (= 23.9 kWe total @ COP=3.0)
        if cfg.defer_specialties_offpeak:
            t_w = env.now
            while power.total_kw + 23.9 > cfg.zni_power_cap_kw and (env.now - t_w) < 18.0:
                yield env.timeout(0.25)
            if env.now > t_w + 1e-4:
                env.log_state("P-210", s210, "S2_Vino", "WAITING_RESOURCE", batch_id, t_w, env.now, note="Peak-Shaving ZNI W1")
        t0 = env.now
        dur_210 = (6982.5 * share_w1 / 500.0) * scale * float(rng.uniform(0.96, 1.04))
        power.add(d_proc_kw=5.5, d_cool_kw_th=55.2)
        yield env.timeout(dur_210)
        power.add(d_proc_kw=-5.5, d_cool_kw_th=-55.2)
        env.log_state("P-210", s210, "S2_Vino", "PROCESSING", batch_id, t0, env.now, power_kw=5.5, cooling_kw=55.2, note="W1 Vacío+Cond.")
        yield from do_cip("P-210", s210, "S2_Vino", batch_id, 0.50, 2.0)
        pools["P-210"].release(s210)

        # P-211 Tunnel pasteurizer + aseptic 750 mL filling (1,500 bot/h)
        w_sh = cal.time_until_next_shift_start(env.now, min_remaining_h=1.5)
        if w_sh > 0:
            yield env.timeout(w_sh)
        s211 = yield pools["P-211"].request(priority=14)
        if cfg.defer_specialties_offpeak:
            t_w = env.now
            while power.total_kw + 10.0 > cfg.zni_power_cap_kw and (env.now - t_w) < 10.0:
                yield env.timeout(0.25)
            if env.now > t_w + 1e-4:
                env.log_state("P-211", s211, "S2_Vino", "WAITING_RESOURCE", batch_id, t_w, env.now, note="Peak-Shaving ZNI P-211")
        t0 = env.now
        dur_211 = (6982.5 * share_w1 * 0.92 / 0.75 / 1500.0 + 0.30) * scale
        power.add(d_proc_kw=8.5, d_cool_kw_th=4.5)
        yield env.timeout(dur_211)
        power.add(d_proc_kw=-8.5, d_cool_kw_th=-4.5)
        env.log_state("P-211", s211, "S2_Vino", "PROCESSING", batch_id, t0, env.now, power_kw=8.5, cooling_kw=4.5, note="W1 Pasteuriz.+Asépt.")
        pools["P-211"].release(s211)

        yield buf_ptar_ww.put(0.45 * scale)
        stats["w1_m3"] += 6.9825 * share_w1 * 0.92 * scale
        stats["w1_etoh_t"] += 10.4366 * share_w1 * 0.0419 * scale

    # --- S3: Peel+Core -> Press -> UF-1 (75 kDa) -> UF-2 (10 kDa) -> Cold Buffer + P-401 ---
    def run_s3_bromelain(batch_id: int, scale: float):
        # Optional VBA Stagger Rule: delay S3 start by stagger_s3_delay_h to shave ZNI daytime electrical peak!
        if cfg.stagger_s3_delay_h > 0:
            yield env.timeout(cfg.stagger_s3_delay_h)

        # P-301 + P-302 (Grinder + Belt Press Peel+Core)
        s301 = yield pools["P-301"].request(priority=10)
        s302 = yield pools["P-302"].request(priority=10)
        yield from wait_for_power_headroom("P-301", s301, "S3_Bromelina_UF", batch_id, req_kw=22.0, max_wait_h=8.0)
        op_slot = yield operators.request(priority=10)
        yield from maybe_mech_fault("P-302", s302, "S3_Bromelina_UF", batch_id, prob=0.04, mttr_range=(1.5, 3.5))

        t0 = env.now
        dur_p = 4.64 * scale * float(rng.uniform(0.95, 1.05))
        power.add(d_proc_kw=22.0)  # P-301 (13.0) + P-302 (9.0)
        yield env.timeout(dur_p)
        power.add(d_proc_kw=-22.0)
        env.log_state("P-301", s301, "S3_Bromelina_UF", "PROCESSING", batch_id, t0, env.now, power_kw=13.0)
        env.log_state("P-302", s302, "S3_Bromelina_UF", "PROCESSING", batch_id, t0, env.now, power_kw=9.0)
        operators.release(op_slot)
        yield from do_cip("P-302", s302, "S3_Bromelina_UF", batch_id, 0.50, 1.5)
        pools["P-301"].release(s301)
        pools["P-302"].release(s302)

        # Flour contribution from wet cakes (processed continuously in S5 P-501/P-502)
        stats["flour_t"] += 1.7426 * scale

        if cfg.bypass_bromelain:
            # Winning MILP Topology (BypassBrom -> I3e): P-303 Centrifuge only, then S-304 (4,602.1 L) directly to P-401 -> S4!
            s304 = yield pools["P-304"].request(priority=8)  # Represents P-303 centrifuge slot in bypass mode
            t0 = env.now
            dur_c3 = 3.24 * scale * float(rng.uniform(0.95, 1.05))
            power.add(d_proc_kw=3.0, d_cool_kw_th=14.1)
            yield env.timeout(dur_c3)
            power.add(d_proc_kw=-3.0, d_cool_kw_th=-14.1)
            env.log_state("P-304", s304, "S3_Bromelina_UF", "PROCESSING", batch_id, t0, env.now, power_kw=3.0, cooling_kw=14.1, note="P-303 Bypass UF")
            perm_L = 4602.1 * scale
            t_blk2 = env.now
            yield buf_perm.put(perm_L)
            if env.now > t_blk2 + 1e-4:
                blk_h = env.now - t_blk2
                stats["p305_blocked_h"] += blk_h  # Tracks upstream S3->S4 blocking at P-401
                env.log_state("P-304", s304, "S3_Bromelina_UF", "BLOCKED", batch_id, t_blk2, env.now, note="Bloqueado por P-401/P-404 lleno")
                env.log_event("BLOCKING", "P-401", batch_id, f"Bloqueo en P-401 ({blk_h:.1f} h) por saturación de P-404", blk_h)
            yield from do_cip("P-304", s304, "S3_Bromelina_UF", batch_id, 0.50, 1.5)
            pools["P-304"].release(s304)
            yield buf_ptar_ww.put(6.15 * scale)
            env.process(run_s4_vinegar(batch_id, scale, perm_L))
            return

        # P-304 (UF-1 75 kDa)
        s304 = yield pools["P-304"].request(priority=8)
        t0 = env.now
        dur_u1 = 6.19 * scale * float(rng.uniform(0.92, 1.10))
        power.add(d_proc_kw=4.9, d_cool_kw_th=7.5)  # P-303 pre-cent + P-304 UF-1
        yield env.timeout(dur_u1)
        power.add(d_proc_kw=-4.9, d_cool_kw_th=-7.5)
        env.log_state("P-304", s304, "S3_Bromelina_UF", "PROCESSING", batch_id, t0, env.now, power_kw=4.9, cooling_kw=7.5)
        yield from do_cip("P-304", s304, "S3_Bromelina_UF", batch_id, 1.00, 2.0)
        pools["P-304"].release(s304)

        # P-305 (UF-2 10 kDa)
        s305 = yield pools["P-305"].request(priority=8)
        t0 = env.now
        dur_u2 = 6.32 * scale * float(rng.uniform(0.92, 1.12))
        power.add(d_proc_kw=2.4)
        yield env.timeout(dur_u2)
        power.add(d_proc_kw=-2.4)
        env.log_state("P-305", s305, "S3_Bromelina_UF", "PROCESSING", batch_id, t0, env.now, power_kw=2.4)

        # Discharge UF-2 retentate (440.8 L) into UF-2 Cold Buffer (CAN BLOCK P-305 if P-306 is saturated!)
        ret_L = 440.8 * scale
        t_blk = env.now
        yield buf_uf2_ret.put(ret_L)
        uf2_put_timestamps[batch_id] = env.now
        if env.now > t_blk + 1e-4:
            blk_h = env.now - t_blk
            stats["p305_blocked_h"] += blk_h
            env.log_state("P-305", s305, "S3_Bromelina_UF", "BLOCKED", batch_id, t_blk, env.now, note="Bloqueado por P-306/Buffer UF-2")
            env.log_event("BLOCKING", "P-305", batch_id, f"P-305 bloqueado {blk_h:.1f} h esperando espacio ante P-306", blk_h)

        # Discharge UF-2 permeate (3,663.4 L) into P-401 buffer -> feeds S4 Vinegar!
        perm_L = 3663.4 * scale
        t_blk2 = env.now
        yield buf_perm.put(perm_L)
        if env.now > t_blk2 + 1e-4:
            env.log_state("P-305", s305, "S3_Bromelina_UF", "BLOCKED", batch_id, t_blk2, env.now, note="Bloqueado por P-401 lleno")

        yield from do_cip("P-305", s305, "S3_Bromelina_UF", batch_id, 1.00, 2.0)
        pools["P-305"].release(s305)

        yield buf_ptar_ww.put(7.68 * scale)
        # Launch downstream P-306 Freeze Dryer & S4 Sequential Vinegar!
        env.process(run_p306_lyophilizer(batch_id, scale, ret_L))
        env.process(run_s4_vinegar(batch_id, scale, perm_L))

    # --- P-306 Freeze Dryer (500 L, 24 h cycle) ---
    def run_p306_lyophilizer(batch_id: int, scale: float, ret_L: float):
        t_q = env.now
        slot = yield pools["P-306"].request(priority=5)
        pass  # Batch queue wait tracked separately; unit itself was busy with prior batch
        yield buf_uf2_ret.get(ret_L)
        t_enter = uf2_put_timestamps.pop(batch_id, env.now)
        hold_h = max(0.0, env.now - t_enter)
        act_ret = float(np.exp(-kd_brom_h * hold_h))
        stats["uf2_hold_times_h"].append(hold_h)
        stats["brom_retentions"].append(act_ret)
        if hold_h > cfg.bromelain_haccp_max_h:
            stats["brom_haccp_viol"] += 1
            env.log_event("HACCP_BROMELAIN", "Buffer_UF2", batch_id, f"Espera UF-2 ({hold_h:.1f} h) supera límite HACCP {cfg.bromelain_haccp_max_h:.0f} h", hold_h)
        t0 = env.now
        dur_fd = 24.0 * float(rng.uniform(0.98, 1.04))
        power.add(d_proc_kw=24.9)
        yield env.timeout(dur_fd)
        power.add(d_proc_kw=-24.9)
        env.log_state("P-306", slot, "S3_Bromelina_UF", "PROCESSING", batch_id, t0, env.now, power_kw=24.9)
        pools["P-306"].release(slot)
        stats["bromelain_batches_done"] += 1
        stats["bromelain_kg"] += 97.2 * scale

    # --- S4: UF-2 Permeate -> P-402 Alcoholic (2x5 m3) -> P-404 Submerged Acetifier (6 m3) -> P-405 MF ---
    def run_s4_vinegar(batch_id: int, scale: float, perm_L: float):
        # P-402 Alcoholic fermentation of permeate
        t_q = env.now
        s402 = yield pools["P-402"].request(priority=10)
        pass  # Batch queue wait tracked separately; unit itself was busy with prior batch
        yield buf_perm.get(perm_L)

        t0 = env.now
        dur_f = 13.06 * float(rng.uniform(0.92, 1.10))
        power.add(d_proc_kw=1.5)
        yield env.timeout(1.0)
        power.add(d_proc_kw=-1.5)
        power.add(d_proc_kw=0.7, d_cool_kw_th=4.5)
        yield env.timeout(dur_f)
        power.add(d_proc_kw=-0.7, d_cool_kw_th=-4.5)
        power.add(d_proc_kw=1.5)
        yield env.timeout(1.0)
        power.add(d_proc_kw=-1.5)
        env.log_state("P-402", s402, "S4_Vinagre_Secuencial", "PROCESSING", batch_id, t0, env.now, power_kw=0.8, cooling_kw=4.5)
        yield from do_cip("P-402", s402, "S4_Vinagre_Secuencial", batch_id, 1.50, 1.5)
        pools["P-402"].release(s402)

        # P-404 Submerged Acetifier (6 m3, continuous aeration already in base_cont_kw=7.2 kW)
        t_q = env.now
        s404 = yield pools["P-404"].request(priority=5)
        pass  # Batch queue wait tracked separately; unit itself was busy with prior batch

        stats["p404_active"] = True
        stats["p404_zero_run_flag"] = False
        t0 = env.now
        if cfg.bypass_bromelain and not cfg.p404_resized_8m3:
            # Unresized legacy 6 m3 acetifier overloaded by +23.4% sugar/ethanol load -> 28.67 h cycle!
            base_ac_h, base_q_ac, air_kw_ac = 28.67, 19.6, 7.2
        elif cfg.bypass_bromelain and cfg.p404_resized_8m3:
            # Stage-2 Debottlenecked 8 m3 acetifier (93.3% size util., upgraded HEX UA=2.2 kW/K)
            base_ac_h, base_q_ac, air_kw_ac = 22.33, 24.2, 9.6
        else:
            base_ac_h, base_q_ac, air_kw_ac = 23.23, 19.6, 7.2
        dur_ac = base_ac_h * scale * float(rng.uniform(0.96, 1.05))
        # Split acetification into 1 h steps so a ZNI zero-run blackout aborts cleanly!
        elapsed = 0.0
        aborted = False
        while elapsed < dur_ac:
            step = min(1.0, dur_ac - elapsed)
            # Mild dynamic cooling curve (peaks around 65% of cycle)
            frac = (elapsed + 0.5 * step) / dur_ac
            q_ac = base_q_ac * (0.85 + 0.28 * np.sin(np.pi * frac))
            ts = env.now
            power.add(d_cool_kw_th=q_ac)
            yield env.timeout(step)
            power.add(d_cool_kw_th=-q_ac)
            env.log_state("P-404", s404, "S4_Vinagre_Secuencial", "PROCESSING", batch_id, ts, env.now, power_kw=air_kw_ac, cooling_kw=q_ac)
            elapsed += step
            if stats["p404_zero_run_flag"]:
                aborted = True
                break
        stats["p404_active"] = False

        if aborted:
            # Culture killed by >30 s ZNI blackout -> 36 h re-inoculation & ramp downtime!
            t_dn = env.now
            yield env.timeout(cfg.p404_restart_downtime_h)
            env.log_state("P-404", s404, "S4_Vinagre_Secuencial", "DOWNTIME", batch_id, t_dn, env.now, power_kw=7.2, note="Rearranque cultivo tras ZERO-RUN ZNI")
            pools["P-404"].release(s404)
            return

        pools["P-404"].release(s404)

        # P-405 Vinegar MF (with 30-min automated backflush)
        s405 = yield pools["P-405"].request(priority=10)
        t0 = env.now
        dur_v = 5.21 * scale * float(rng.uniform(0.95, 1.08))
        power.add(d_proc_kw=2.1)
        yield env.timeout(dur_v)
        power.add(d_proc_kw=-2.1)
        env.log_state("P-405", s405, "S4_Vinagre_Secuencial", "PROCESSING", batch_id, t0, env.now, power_kw=2.1)
        yield from do_cip("P-405", s405, "S4_Vinagre_Secuencial", batch_id, 0.50, 2.0)
        pools["P-405"].release(s405)

        vin_batch_m3 = (4.6932 if cfg.bypass_bromelain else 3.8026) * scale
        stats["vinegar_batches_done"] += 1
        if cfg.enable_v64_specialties:
            sh_bulk = max(0.0, 1.0 - cfg.share_v1_glaze - cfg.share_v23_oak)
            stats["vinegar_m3"] += vin_batch_m3 * sh_bulk
            if cfg.share_v1_glaze > 1e-4:
                env.process(run_s4_v1_glaze(batch_id, scale, vin_batch_m3 * cfg.share_v1_glaze))
            if cfg.share_v23_oak > 1e-4:
                env.process(run_s4_v23_oak(batch_id, scale, vin_batch_m3 * cfg.share_v23_oak))
        else:
            stats["vinegar_m3"] += vin_batch_m3

    # --- S4 Specialty (v6.4): I3f V1 Balsamic Glaze (4.0% AcOH, 1.25x vol, P-407) ---
    def run_s4_v1_glaze(batch_id: int, scale: float, v_base_m3: float):
        s407 = yield pools["P-407"].request(priority=15)
        if cfg.defer_specialties_offpeak:
            t_w = env.now
            while power.total_kw + 9.0 > cfg.zni_power_cap_kw and (env.now - t_w) < 14.0:
                yield env.timeout(0.25)
            if env.now > t_w + 1e-4:
                env.log_state("P-407", s407, "S4_Vinagre_Secuencial", "WAITING_RESOURCE", batch_id, t_w, env.now, note="Peak-Shaving ZNI V1")
        t0 = env.now
        dur_407 = 3.80 * (v_base_m3 / 1.408) * float(rng.uniform(0.95, 1.05))
        power.add(d_proc_kw=7.0, d_cool_kw_th=6.0)  # 7.0 kWe mixer/vac/filler + 6.0 kW_th cooling = 9.0 kWe
        yield env.timeout(dur_407)
        power.add(d_proc_kw=-7.0, d_cool_kw_th=-6.0)
        env.log_state("P-407", s407, "S4_Vinagre_Secuencial", "PROCESSING", batch_id, t0, env.now, power_kw=7.0, cooling_kw=6.0, note="V1 Glaseado 250mL")
        yield from do_cip("P-407", s407, "S4_Vinagre_Secuencial", batch_id, 0.50, 2.0)
        pools["P-407"].release(s407)
        yield buf_ptar_ww.put(0.15 * v_base_m3)
        stats["v1_glaze_m3"] += v_base_m3 * 1.25

    # --- S4 Specialty (v6.4): I3g V2/V3 Oak Q. humboldtii (SS316L 30d) + Fiber I4a (P-408) ---
    def run_s4_v23_oak(batch_id: int, scale: float, v_base_m3: float):
        # Track 30-day rolling maturation holdup in SS316L tank battery (including peak May surge!)
        def _oak_tank_holdup(vol_in: float):
            stats["oak_holdup_m3"] += vol_in
            if stats["oak_holdup_m3"] > stats["oak_battery_peak_m3"]:
                stats["oak_battery_peak_m3"] = stats["oak_holdup_m3"]
            yield env.timeout(30.0 * 24.0)
            stats["oak_holdup_m3"] = max(0.0, stats["oak_holdup_m3"] - vol_in)

        env.process(_oak_tank_holdup(v_base_m3))
        s408 = yield pools["P-408"].request(priority=16)
        if cfg.defer_specialties_offpeak:
            t_w = env.now
            while power.total_kw + 7.5 > cfg.zni_power_cap_kw and (env.now - t_w) < 14.0:
                yield env.timeout(0.25)
            if env.now > t_w + 1e-4:
                env.log_state("P-408", s408, "S4_Vinagre_Secuencial", "WAITING_RESOURCE", batch_id, t_w, env.now, note="Peak-Shaving ZNI V2/3")
        t0 = env.now
        dur_408 = 2.80 * (v_base_m3 / 1.408) * float(rng.uniform(0.95, 1.05))
        power.add(d_proc_kw=7.5)
        yield env.timeout(dur_408)
        power.add(d_proc_kw=-7.5)
        env.log_state("P-408", s408, "S4_Vinagre_Secuencial", "PROCESSING", batch_id, t0, env.now, power_kw=7.5, note="V2/3 Roble 500mL")
        yield from do_cip("P-408", s408, "S4_Vinagre_Secuencial", batch_id, 0.50, 1.5)
        pools["P-408"].release(s408)
        yield buf_ptar_ww.put(0.10 * v_base_m3)
        stats["v23_oak_m3"] += v_base_m3 * 0.98

    # --- S5 PTAR Electrocoagulation Daemon (Deferrable ZNI Load!) ---
    def ptar_electrocoag_daemon():
        ptar_batch_num = 0
        while env.now < total_sim_h:
            yield buf_ptar_ww.get(15.28)
            ptar_batch_num += 1
            s504 = yield pools["P-504"].request(priority=20)
            # VBA Load-Shedding Rule: defer P-504 to off-peak hours (night or when power < cap - 12 kW)
            if cfg.defer_ptar_offpeak:
                t_w = env.now
                while power.total_kw + 8.1 > cfg.zni_power_cap_kw and env.now < total_sim_h:
                    yield env.timeout(0.5)
                if env.now > t_w + 1e-4:
                    env.log_state("P-504", s504, "S5_Harina_Servicios", "WAITING_RESOURCE", ptar_batch_num, t_w, env.now, note="Diferido off-peak ZNI")
            t0 = env.now
            power.add(d_proc_kw=8.1)
            yield env.timeout(7.64)
            power.add(d_proc_kw=-8.1)
            env.log_state("P-504", s504, "S5_Harina_Servicios", "PROCESSING", ptar_batch_num, t0, env.now, power_kw=8.1)
            pools["P-504"].release(s504)

    # --- Background Daemon 1: Fruit Arrivals (May EVA 2022) ---
    def fruit_arrival_daemon():
        arrivals = []
        if warmup_days > 0:
            cal_warm = ShiftCalendar(shift_start_h=6.0, shift_end_h=18.0, closed_weekdays=(6,), holiday_days=())
            warm_arr = generate_may_peak_arrivals(
                april_fruit_month_t * (warmup_days / 30.0), warmup_days, cal_warm, seed=cfg.seed + 500
            )
            arrivals.extend(warm_arr)
        cal_may_rel = ShiftCalendar(
            shift_start_h=6.0, shift_end_h=18.0, closed_weekdays=(6,),
            holiday_days=(14,) if cfg.include_monday_holiday else ()
        )
        may_arr = generate_may_peak_arrivals(total_fruit_may_t, horizon_days, cal_may_rel, seed=cfg.seed)
        arrivals.extend([(t + warmup_h, m) for t, m in may_arr])
        for t_arr, mass_t in arrivals:
            if t_arr > env.now:
                yield env.timeout(t_arr - env.now)
            stats["fruit_arrived_t"] += mass_t
            space = max(0.0, cfg.fruit_hopper_cap_t - _fruit_lvl())
            if mass_t > space:
                ovf = mass_t - space
                stats["fruit_spoiled_t"] += ovf
                env.log_event("OVERFLOW", "Tolva_Fruta", 0, f"Desborde tolva fruta: {ovf:.1f} t perdidas", ovf)
                mass_t = space
            if mass_t > 0:
                if cfg.fluvial_transit_h_mean > 0.0:
                    transit_h = float(np.clip(rng.normal(cfg.fluvial_transit_h_mean, cfg.fluvial_transit_h_std), 4.0, 36.0))
                else:
                    transit_h = 0.0
                fruit_lots.append([env.now - transit_h, mass_t])
                _rec_fruit()

    # --- Background Daemon 2: Front-End Dispatcher (P-101 launching S2 + S3) ---
    def front_end_dispatcher():
        std_batch_t = 23.1925
        min_batch_t = 16.0
        batch_id = 0
        while env.now < total_sim_h:
            # Wait until staffed shift is open (Mon-Sat 06:00-18:00, skipping Sundays & holiday)
            w_sh = cal.time_until_next_shift_start(env.now, min_remaining_h=4.0)
            if w_sh > 0:
                yield env.timeout(w_sh)
                if env.now >= total_sim_h:
                    break

            # Purge spoiled fruit (> 72 h shelf life in Chocó heat!)
            fresh = []
            for arr_t, m_t in fruit_lots:
                if (env.now - arr_t) > cfg.fruit_shelf_life_h:
                    stats["fruit_spoiled_t"] += m_t
                    env.log_event("SPOILAGE", "Tolva_Fruta", batch_id, f"Fruta vencida (>72 h): {m_t:.2f} t descartadas", m_t)
                else:
                    fresh.append([arr_t, m_t])
            fruit_lots[:] = fresh
            _rec_fruit()

            if _fruit_lvl() < min_batch_t:
                yield env.timeout(0.5)
                continue

            # Pull up to std_batch_t in FIFO order (priority to oldest fruit!)
            take = min(std_batch_t, _fruit_lvl())
            rem = take
            while rem > 1e-6 and fruit_lots:
                if fruit_lots[0][1] <= rem + 1e-6:
                    rem -= fruit_lots[0][1]
                    fruit_lots.pop(0)
                else:
                    fruit_lots[0][1] -= rem
                    rem = 0.0
            _rec_fruit()

            batch_id += 1
            scale = take / std_batch_t
            stats["batches_started"] += 1
            stats["fruit_processed_t"] += take

            # Run P-101 Reception, Washing, Peeling & Coring
            s101 = yield pools["P-101"].request(priority=1)
            op_slot = yield operators.request(priority=1)
            t0 = env.now
            dur_101 = 7.73 * scale * float(rng.uniform(0.95, 1.05))
            power.add(d_proc_kw=12.0)
            yield env.timeout(dur_101)
            power.add(d_proc_kw=-12.0)
            env.log_state("P-101", s101, "S1_FrontEnd", "PROCESSING", batch_id, t0, env.now, power_kw=12.0)
            operators.release(op_slot)
            yield from do_cip("P-101", s101, "S1_FrontEnd", batch_id, 0.50, 1.5)
            pools["P-101"].release(s101)

            # Dispatch parallel S2 (Wine) and S3 (Bromelain -> S4 Vinegar) trains!
            env.process(run_s2_upstream(batch_id, scale))
            env.process(run_s3_bromelain(batch_id, scale))

            # Advance to next day's shift window if not enough shift hours remain
            yield env.timeout(0.25)

    # --- Background Daemon 3: Chocó ZNI Power Blackouts coupled to P-404 6-EDO ---
    def zni_blackout_daemon():
        if not cfg.enable_zni_blackouts or cfg.zni_outages_per_month <= 0:
            return
        mean_inter = 720.0 / cfg.zni_outages_per_month
        # Pre-computed continuous 6-EDO survival curve S(dt_s)
        dts_grid, surv_grid = _get_cached_acet_survival_curve()

        while env.now < total_sim_h:
            dt = float(rng_zni.exponential(mean_inter))
            yield env.timeout(dt)
            if env.now >= total_sim_h:
                break
            stats["zni_outages_total"] += 1
            ats_failed = rng_zni.random() < cfg.backup_genset_fail_prob
            if ats_failed:
                # Continuous outage duration (s) when ATS transfer fails/lags
                outage_s = float(np.clip(rng_zni.lognormal(mean=np.log(44.0), sigma=0.30), 22.0, 120.0))
            else:
                outage_s = float(rng_zni.uniform(3.0, 8.0))
            surv_pct = float(np.interp(outage_s, dts_grid, surv_grid))
            if surv_pct < 30.0 and stats["p404_active"]:
                stats["zni_zero_runs"] += 1
                stats["p404_zero_run_flag"] = True
                env.log_event(
                    "ZNI_ZERO_RUN", "P-404", 0,
                    f"Apagón ZNI {outage_s:.0f} s (falla ATS): supervivencia 6-EDO={surv_pct:.1f}% -> ZERO-RUN",
                    surv_pct
                )
            else:
                env.log_event(
                    "ZNI_OUTAGE_OK", "P-404", 0,
                    f"Corte ZNI {outage_s:.1f} s cubierto (supervivencia 6-EDO={surv_pct:.1f}%)",
                    surv_pct
                )

    def warmup_reset_daemon():
        if warmup_h <= 0.0:
            return
        yield env.timeout(warmup_h)
        for k in (
            "fruit_arrived_t", "fruit_processed_t", "fruit_spoiled_t", "batches_started",
            "wine_batches_done", "bromelain_batches_done", "vinegar_batches_done",
            "wine_m3", "vinegar_m3", "bromelain_kg", "flour_t",
            "p305_blocked_h", "mechanical_faults", "zni_outages_total", "zni_zero_runs",
            "w1_m3", "v1_glaze_m3", "v23_oak_m3", "w1_etoh_t",
        ):
            stats[k] = 0 if isinstance(stats[k], int) else 0.0
        stats["uf2_hold_times_h"].clear()
        stats["brom_retentions"].clear()
        stats["brom_haccp_viol"] = 0
        stats["oak_battery_peak_m3"] = stats["oak_holdup_m3"]
        cip_skid.total_wait_h = 0.0
        cip_skid.wait_count = 0
        operators.total_wait_h = 0.0
        operators.wait_count = 0

    # Launch daemons and run warm-up + 30-day DES measurement horizon
    env.process(fruit_arrival_daemon())
    env.process(front_end_dispatcher())
    env.process(ptar_electrocoag_daemon())
    env.process(zni_blackout_daemon())
    if warmup_h > 0.0:
        env.process(warmup_reset_daemon())
    env.run(until=total_sim_h)

    # Compute INOSIM-grade Equipment State Breakdown (%)
    tracked_units = [
        ("P-101", "Front End (3 t/h)", "S1_FrontEnd", 1),
        ("P-202", "Prensa Pulpa (2 t/h)", "S2_Vino", 1),
        ("P-204", "MF Mosto sin SO2 (35 m2)", "S2_Vino", 1),
        ("P-206", "Ferm. Vino (2×10 m3)", "S2_Vino", 2),
        ("P-209", "Embotellado (1.500 bot/h)", "S2_Vino", 1),
        ("P-302", "Prensa C+C (2 t/h)", "S3_Bromelina_UF", 1),
        ("P-304", "UF-1 75 kDa (25 m2)", "S3_Bromelina_UF", 1),
        ("P-305", "UF-2 10 kDa (35 m2)", "S3_Bromelina_UF", 1),
        ("P-306", "Liofilizador (500 L)", "S3_Bromelina_UF", 1),
        ("P-402", "Ferm. Permeado (2×5 m3)", "S4_Vinagre_Secuencial", 2),
        ("P-404", "Acetificador (6 m3)", "S4_Vinagre_Secuencial", 1),
        ("P-405", "MF Vinagre (6 m2)", "S4_Vinagre_Secuencial", 1),
        ("P-504", "PTAR Electrocoag.", "S5_Harina_Servicios", 1),
    ] + ([
        ("P-210", "W1 Desalc. Vacío+Cond.", "S2_Vino", 1),
        ("P-211", "W1 Pasteuriz.+Asépt.", "S2_Vino", 1),
        ("P-407", "V1 Glaseado 250 mL", "S4_Vinagre_Secuencial", 1),
        ("P-408", "V2/3 Roble 500 mL", "S4_Vinagre_Secuencial", 1),
    ] if cfg.enable_v64_specialties else [])
    state_breakdown = []
    for eid, ename, esec, n_u in tracked_units:
        tot_avail = horizon_h * n_u
        sums = {"PROCESSING": 0.0, "CIP": 0.0, "WAITING_RESOURCE": 0.0, "BLOCKED": 0.0, "DOWNTIME": 0.0}
        for iv in env.state_log:
            if iv.equip_id == eid and iv.state in sums:
                d_clip = max(0.0, min(iv.end_h, total_sim_h) - max(iv.start_h, warmup_h))
                sums[iv.state] += d_clip
        busy = sum(sums.values())
        idle = max(0.0, tot_avail - busy)
        state_breakdown.append({
            "equip_id": eid, "name": ename, "section": esec, "units": n_u,
            "PROCESSING_pct": sums["PROCESSING"] / tot_avail * 100.0,
            "CIP_pct": sums["CIP"] / tot_avail * 100.0,
            "WAITING_pct": sums["WAITING_RESOURCE"] / tot_avail * 100.0,
            "BLOCKED_pct": sums["BLOCKED"] / tot_avail * 100.0,
            "DOWNTIME_pct": sums["DOWNTIME"] / tot_avail * 100.0,
            "IDLE_pct": idle / tot_avail * 100.0,
        })

    ts = power.sample_regular_grid(horizon_h, dt_h=0.25, start_h=warmup_h)
    p_tot = ts["power_total_kw"]
    peak_kw = float(np.max(p_tot))
    avg_kw = float(np.mean(p_tot))
    hrs_over = float(np.sum(p_tot > cfg.zni_power_cap_kw) * 0.25)
    peak_cool = float(np.max(ts["cooling_kw_th"]))

    fruit_rem = _fruit_lvl()
    spoil_pct = (stats["fruit_spoiled_t"] / stats["fruit_arrived_t"] * 100.0) if stats["fruit_arrived_t"] > 0 else 0.0

    buf_hists = {
        "Tolva Fruta [t]": (np.array(fruit_hist_t), np.array(fruit_hist_lvl), cfg.fruit_hopper_cap_t),
        "P-205 Mosto [L]": (np.array(buf_must.history_t), np.array(buf_must.history_lvl), buf_must.capacity),
        "P-401 Permeado [L]": (np.array(buf_perm.history_t), np.array(buf_perm.history_lvl), buf_perm.capacity),
        "Buffer Frío UF-2 [L]": (np.array(buf_uf2_ret.history_t), np.array(buf_uf2_ret.history_lvl), buf_uf2_ret.capacity),
    }

    return DESSimulationResult(
        scenario_name=cfg.scenario_name,
        config=cfg,
        horizon_h=horizon_h,
        fruit_arrived_t=stats["fruit_arrived_t"],
        fruit_processed_t=stats["fruit_processed_t"],
        fruit_spoiled_t=stats["fruit_spoiled_t"],
        fruit_remaining_t=fruit_rem,
        spoilage_pct=spoil_pct,
        batches_started=stats["batches_started"],
        wine_batches_done=stats["wine_batches_done"],
        bromelain_batches_done=stats["bromelain_batches_done"],
        vinegar_batches_done=stats["vinegar_batches_done"],
        wine_produced_m3=stats["wine_m3"],
        vinegar_produced_m3=stats["vinegar_m3"],
        bromelain_powder_kg=stats["bromelain_kg"],
        flour_produced_t=stats["flour_t"],
        peak_power_kw=peak_kw,
        avg_power_kw=avg_kw,
        hours_above_cap=hrs_over,
        peak_cooling_kw=peak_cool,
        cip_total_wait_h=cip_skid.total_wait_h,
        operator_total_wait_h=operators.total_wait_h,
        p305_blocked_h=stats["p305_blocked_h"],
        mechanical_faults=stats["mechanical_faults"],
        zni_outages_total=stats["zni_outages_total"],
        zni_zero_runs=stats["zni_zero_runs"],
        bromelain_activity_retention_pct=float(np.mean(stats["brom_retentions"]) * 100.0) if stats["brom_retentions"] else 100.0,
        bromelain_haccp_violations=int(stats["brom_haccp_viol"]),
        mean_uf2_hold_h=float(np.mean(stats["uf2_hold_times_h"])) if stats["uf2_hold_times_h"] else 0.0,
        w1_dealc_m3=stats["w1_m3"],
        v1_glaze_m3=stats["v1_glaze_m3"],
        v23_oak_m3=stats["v23_oak_m3"],
        w1_etoh_distillate_t=stats["w1_etoh_t"],
        oak_battery_peak_m3=stats["oak_battery_peak_m3"],
        state_breakdown=state_breakdown,
        state_log=env.state_log,
        event_log=env.event_log,
        power_ts=ts,
        buffer_histories=buf_hists,
    )
