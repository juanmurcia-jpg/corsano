from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np
from ..unidades.base import UnitProcedure


@dataclass
class ScheduledEvent:
    batch_num: int
    proc_id: str
    equip_label: str       # e.g. 'P-206' or 'STG01>>P-206'
    section: str
    op_name: str
    op_type: str
    start_h: float
    end_h: float
    power_kw: float
    cooling_kw: float
    heating_kw: float
    profile_t_h: Optional[np.ndarray] = None
    profile_power_kw: Optional[np.ndarray] = None
    profile_cooling_kw: Optional[np.ndarray] = None
    profile_heating_kw: Optional[np.ndarray] = None


@dataclass
class BottleneckReport:
    recipe_cycle_time_h: float
    min_feasible_cycle_h: float
    scheduling_bottleneck_id: str
    scheduling_bottleneck_util: float
    size_bottleneck_id: str
    size_bottleneck_util: float
    utilization_table: List[Dict]


class BatchScheduler:
    """
    SuperPro-style Batch Scheduler & Debottlenecking Engine (v3.0 Dynamic-Ready):
    - Computes exact start/end times for every Operation across multiple batches.
    - Handles Stagger Mode naming ('STG01>>P-206') and Independent Cycles ('P-404').
    - Interpolates continuous dynamic ODE profiles for Electricity [kWe] and Chilled Water [kW_th]
      whenever an Operation supplies profile arrays; falls back to constant blocks otherwise.
    """
    def __init__(
        self,
        procedures: List[UnitProcedure],
        n_batches_yr: int = 265,
        aot_cont_h: float = 7889.0,
        aot_staffed_h: float = 3187.0,
    ):
        self.procedures = {p.id: p for p in procedures}
        self.proc_order = [p.id for p in procedures]
        self.n_batches_yr = n_batches_yr
        self.aot_cont_h = aot_cont_h
        self.aot_staffed_h = aot_staffed_h
        self.recipe_cycle_time_h = aot_cont_h / n_batches_yr

    def build_schedule(
        self,
        dependencies: Dict[str, Tuple[str, float]],
        n_display_batches: int = 3,
    ) -> Tuple[List[ScheduledEvent], BottleneckReport]:
        events: List[ScheduledEvent] = []
        rct = self.recipe_cycle_time_h

        base_start: Dict[str, float] = {}
        base_end: Dict[str, float] = {}
        for pid in self.proc_order:
            proc = self.procedures[pid]
            if proc.mode == "continuous":
                base_start[pid] = 0.0
                base_end[pid] = rct * n_display_batches
                continue
            pred, offset = dependencies.get(pid, (None, 0.0))
            if pred is None:
                t0 = max(0.0, offset)
            elif offset >= 0:
                t0 = base_end[pred] + offset
            else:
                t0 = base_start[pred] + abs(offset)
            base_start[pid] = t0
            base_end[pid] = t0 + proc.cycle_duration_h

        horizon_h = max(base_end[p] for p in self.proc_order if self.procedures[p].mode == "batch") + rct * (n_display_batches - 1)

        for pid in self.proc_order:
            proc = self.procedures[pid]
            if proc.mode == "continuous":
                op = proc.operations[0]
                events.append(ScheduledEvent(
                    batch_num=0, proc_id=pid, equip_label=f"{pid} (24/7)",
                    section=proc.section, op_name=op.name, op_type=op.op_type,
                    start_h=0.0, end_h=horizon_h,
                    power_kw=op.power_kw, cooling_kw=op.cooling_kw, heating_kw=op.heating_kw
                ))
            elif proc.cycles_independently:
                t_cur = base_start[pid]
                cyc_idx = 1
                while t_cur < horizon_h:
                    op_t = t_cur
                    for op in proc.operations:
                        if op_t >= horizon_h:
                            break
                        events.append(ScheduledEvent(
                            batch_num=cyc_idx, proc_id=pid, equip_label=f"{pid} (Indep.)",
                            section=proc.section, op_name=op.name, op_type=op.op_type,
                            start_h=op_t, end_h=min(horizon_h, op_t + op.duration_h),
                            power_kw=op.power_kw, cooling_kw=op.cooling_kw, heating_kw=op.heating_kw,
                            profile_t_h=op.profile_t_h, profile_power_kw=op.profile_power_kw,
                            profile_cooling_kw=op.profile_cooling_kw, profile_heating_kw=op.profile_heating_kw
                        ))
                        op_t += op.duration_h
                    t_cur = op_t
                    cyc_idx += 1
            else:
                for b in range(n_display_batches):
                    unit_slot = b % proc.total_units
                    label = pid if unit_slot == 0 else f"STG{unit_slot:02d}>>{pid}"
                    op_t = base_start[pid] + b * rct
                    for op in proc.operations:
                        events.append(ScheduledEvent(
                            batch_num=b + 1, proc_id=pid, equip_label=label,
                            section=proc.section, op_name=op.name, op_type=op.op_type,
                            start_h=op_t, end_h=op_t + op.duration_h,
                            power_kw=op.power_kw, cooling_kw=op.cooling_kw, heating_kw=op.heating_kw,
                            profile_t_h=op.profile_t_h, profile_power_kw=op.profile_power_kw,
                            profile_cooling_kw=op.profile_cooling_kw, profile_heating_kw=op.profile_heating_kw
                        ))
                        op_t += op.duration_h

        util_rows = []
        sched_bn_id, sched_bn_val = "", -1.0
        size_bn_id, size_bn_val = "", -1.0
        min_cyc = 0.0

        for pid in self.proc_order:
            proc = self.procedures[pid]
            if proc.mode == "continuous":
                time_util = 1.0
                eff_min = 0.0
            else:
                avail_h = self.aot_staffed_h if proc.staffed else self.aot_cont_h
                annual_req_h = proc.cycle_duration_h * self.n_batches_yr
                time_util = annual_req_h / (avail_h * proc.total_units)
                eff_min = proc.effective_min_cycle_time_h
                if eff_min > min_cyc:
                    min_cyc = eff_min

            size_util = proc.size_utilization
            if proc.mode == "batch" and time_util > sched_bn_val:
                sched_bn_val = time_util
                sched_bn_id = pid
            if size_util > size_bn_val:
                size_bn_val = size_util
                size_bn_id = pid

            util_rows.append({
                "proc_id": pid,
                "name": proc.name,
                "section": proc.section,
                "mode": proc.mode + (f" (Stagger x{proc.total_units})" if proc.stagger_extra_units > 0 else (" (Indep.)" if proc.cycles_independently else "")),
                "rating": proc.rating_spec,
                "units": proc.total_units,
                "cycle_h": round(proc.cycle_duration_h, 2),
                "time_util_pct": round(time_util * 100.0, 1),
                "size_util_pct": round(size_util * 100.0, 1),
            })

        report = BottleneckReport(
            recipe_cycle_time_h=rct,
            min_feasible_cycle_h=min_cyc,
            scheduling_bottleneck_id=sched_bn_id,
            scheduling_bottleneck_util=sched_bn_val,
            size_bottleneck_id=size_bn_id,
            size_bottleneck_util=size_bn_val,
            utilization_table=util_rows,
        )
        return events, report

    def utility_time_series(
        self,
        events: List[ScheduledEvent],
        dt_h: float = 0.10,
        chiller_cop: float = 3.0,
    ) -> Dict[str, np.ndarray]:
        """Computes instantaneous Electrical Power [kWe], Chilled Water [kW_th], and Heat [kW_th] profiles."""
        t_max = max(e.end_h for e in events)
        t_grid = np.arange(0.0, t_max, dt_h)
        p_proc = np.zeros_like(t_grid)
        q_cool = np.zeros_like(t_grid)
        q_heat = np.zeros_like(t_grid)

        for e in events:
            mask = (t_grid >= e.start_h) & (t_grid < e.end_h)
            if not np.any(mask):
                continue
            t_loc = t_grid[mask] - e.start_h

            if e.profile_t_h is not None and e.profile_power_kw is not None:
                p_proc[mask] += np.interp(t_loc, e.profile_t_h, e.profile_power_kw)
            else:
                p_proc[mask] += e.power_kw

            if e.profile_t_h is not None and e.profile_cooling_kw is not None:
                q_cool[mask] += np.interp(t_loc, e.profile_t_h, e.profile_cooling_kw)
            else:
                q_cool[mask] += e.cooling_kw

            if e.profile_t_h is not None and e.profile_heating_kw is not None:
                q_heat[mask] += np.interp(t_loc, e.profile_t_h, e.profile_heating_kw)
            else:
                q_heat[mask] += e.heating_kw

        p_chiller = q_cool / chiller_cop
        p_total = p_proc + p_chiller
        return {
            "time_h": t_grid,
            "power_process_kw": p_proc,
            "power_chiller_kw": p_chiller,
            "power_total_kw": p_total,
            "cooling_kw_th": q_cool,
            "heating_kw_th": q_heat,
        }
