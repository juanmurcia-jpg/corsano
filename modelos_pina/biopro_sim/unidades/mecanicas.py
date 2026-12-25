from typing import Dict, Tuple
from ..corrientes import Stream
from .base import Operation, UnitProcedure


class WashingSplitter(UnitProcedure):
    """Reception, washing, peeling and coring into defined fruit fractions with exact compositions."""
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        capacity_t_h: float = 3.0,
        specific_power_kwh_t: float = 4.0,
        wash_water_m3_per_t: float = 0.50,
        temp_c: float = 28.0,
    ):
        super().__init__(
            proc_id, name, section, mode="batch", staffed=True,
            rating_spec=f"{capacity_t_h:.1f} t/h", temp_c=temp_c
        )
        self.capacity_t_h = capacity_t_h
        self.specific_power_kwh_t = specific_power_kwh_t
        self.wash_water_m3_per_t = wash_water_m3_per_t

    def _run(
        self,
        feed: Stream,
        fraction_specs: Dict[str, Tuple[str, str, float, Dict[str, float]]],
    ) -> Dict[str, Stream]:
        """
        fraction_specs: {key: (stream_id, stream_name, mass_frac_of_fruit, wt_fracs_dict)}
        Returns dict of outlet streams and verifies global fruit mass closure.
        """
        self.inlets = {"feed": feed}
        tot_frac = sum(v[2] for v in fraction_specs.values())
        if abs(tot_frac - 1.0) > 1e-6:
            raise ValueError(f"Fruit fractions must sum to 1.0, got {tot_frac}")

        outs: Dict[str, Stream] = {}
        for key, (sid, sname, frac, comp) in fraction_specs.items():
            outs[key] = Stream.from_wt_fracs(
                sid, sname, feed.registry, feed.total_mass_kg * frac, comp,
                temp_c=self.temp_c, section=self.section
            )
        self.outlets = outs
        self.verify_mass_closure()

        t_h = (feed.total_mass_kg / 1000.0) / self.capacity_t_h
        self.electricity_kwh_batch = (feed.total_mass_kg / 1000.0) * self.specific_power_kwh_t
        self.water_cip_kg_batch = (feed.total_mass_kg / 1000.0) * self.wash_water_m3_per_t * 1000.0
        p_kw = self.electricity_kwh_batch / t_h if t_h > 0 else 0.0
        self.operations = [
            Operation("WASH-SPLIT-1", "PROC", t_h, power_kw=p_kw),
            Operation("CIP-1", "CIP", 0.5, power_kw=1.5),
        ]
        self.size_utilization = min(1.0, t_h / 12.0)  # vs 12 h daily 2-shift window
        return outs


class Grinder(UnitProcedure):
    """Mechanical shredding / milling (batch or continuous)."""
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        capacity_kg_h: float,
        specific_power_kwh_t: float = 6.5,
        mode: str = "batch",
        staffed: bool = True,
        temp_c: float = 28.0,
    ):
        unit_lbl = f"{capacity_kg_h/1000:.1f} t/h" if capacity_kg_h >= 1000 else f"{capacity_kg_h:.0f} kg/h"
        super().__init__(
            proc_id, name, section, mode=mode, staffed=staffed,
            rating_spec=unit_lbl, temp_c=temp_c
        )
        self.capacity_kg_h = capacity_kg_h
        self.specific_power_kwh_t = specific_power_kwh_t

    def _run(self, feed: Stream, out_id: str, out_name: str, n_batches: int = 265, aot_cont_h: float = 7889.0) -> Stream:
        self.inlets = {"feed": feed}
        out = feed.copy(out_id, out_name, section=self.section)
        out.temp_c = self.temp_c
        self.outlets = {"out": out}
        self.verify_mass_closure()

        self.electricity_kwh_batch = (feed.total_mass_kg / 1000.0) * self.specific_power_kwh_t
        if self.mode == "continuous":
            avg_rate = (feed.total_mass_kg * n_batches) / aot_cont_h
            p_kw = (avg_rate / 1000.0) * self.specific_power_kwh_t
            self.operations = [Operation("GRIND-CONT", "PROC", 24.0, power_kw=p_kw)]
            self.size_utilization = avg_rate / self.capacity_kg_h
        else:
            t_h = feed.total_mass_kg / self.capacity_kg_h
            p_kw = self.electricity_kwh_batch / t_h if t_h > 0 else 0.0
            self.operations = [Operation("GRIND-1", "PROC", t_h, power_kw=p_kw)]
            self.size_utilization = t_h / 12.0
        return out


class BeltFilterPress(UnitProcedure):
    """
    SuperPro-faithful Belt Filter Press:
    - Retains 'particulate_removal' fraction of solid components in cake.
    - Sets wet cake total mass so that Water fraction in cake == cake_lod_water.
    - Splits ALL dissolved liquid components in exact proportion to the liquid phase!
    """
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        capacity_t_h: float = 2.0,
        particulate_removal: float = 0.90,
        cake_lod_water: float = 0.73,
        specific_power_kwh_t: float = 4.5,
        cip_hours: float = 0.5,
        temp_c: float = 28.0,
    ):
        super().__init__(
            proc_id, name, section, mode="batch", staffed=True,
            rating_spec=f"{capacity_t_h:.1f} t/h", temp_c=temp_c
        )
        self.capacity_t_h = capacity_t_h
        self.particulate_removal = particulate_removal
        self.cake_lod_water = cake_lod_water
        self.specific_power_kwh_t = specific_power_kwh_t
        self.cip_hours = cip_hours

    def _run(
        self,
        feed: Stream,
        juice_id: str,
        juice_name: str,
        cake_id: str,
        cake_name: str,
    ) -> Tuple[Stream, Stream]:
        self.inlets = {"feed": feed}
        reg = feed.registry
        solids_in = feed.solid_mass_kg
        liq_in = feed.liquid_mass_kg
        water_in = feed.mass_of("Water")
        w_frac_liq = water_in / liq_in if liq_in > 0 else 1.0

        solid_cake = solids_in * self.particulate_removal
        # M_cake = solid_cake + liq_cake; water_cake = w_frac_liq * liq_cake = cake_lod_water * M_cake
        # => M_cake * (1 - cake_lod_water / w_frac_liq) = solid_cake
        denom = 1.0 - (self.cake_lod_water / w_frac_liq)
        if denom <= 0:
            raise ValueError(f"{self.id}: cake_lod_water ({self.cake_lod_water}) >= liquid water fraction ({w_frac_liq:.4f})")
        m_cake_tot = solid_cake / denom
        liq_cake = m_cake_tot - solid_cake
        f_liq_cake = min(0.999, liq_cake / liq_in) if liq_in > 0 else 0.0

        cake_m, juice_m = {}, {}
        for c in reg.names():
            m_c = feed.mass_of(c)
            if c in reg.solids():
                cake_m[c] = m_c * self.particulate_removal
                juice_m[c] = m_c * (1.0 - self.particulate_removal)
            else:
                cake_m[c] = m_c * f_liq_cake
                juice_m[c] = m_c * (1.0 - f_liq_cake)

        juice = Stream(juice_id, juice_name, reg, juice_m, temp_c=self.temp_c, section=self.section)
        cake = Stream(cake_id, cake_name, reg, cake_m, temp_c=self.temp_c, section=self.section)
        self.outlets = {"juice": juice, "cake": cake}
        self.verify_mass_closure()

        t_h = (feed.total_mass_kg / 1000.0) / self.capacity_t_h
        self.electricity_kwh_batch = (feed.total_mass_kg / 1000.0) * self.specific_power_kwh_t
        self.water_cip_kg_batch = 300.0
        p_kw = self.electricity_kwh_batch / t_h if t_h > 0 else 0.0
        self.operations = [
            Operation("FILTER-1", "PROC", t_h, power_kw=p_kw),
            Operation("CIP-1", "CIP", self.cip_hours, power_kw=1.5),
        ]
        self.size_utilization = (t_h + self.cip_hours) / 12.0
        return juice, cake
