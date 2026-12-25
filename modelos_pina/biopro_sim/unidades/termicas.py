from typing import Dict, Tuple
from ..corrientes import Stream
from .base import Operation, UnitProcedure


class FreezeDryer(UnitProcedure):
    """Batch lyophilizer for heat-sensitive bromelain concentrate."""
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        capacity_L_batch: float = 500.0,
        final_moisture: float = 0.05,
        cycle_hours: float = 24.0,
        kwh_per_kg_water: float = 1.60,
        temp_c: float = 20.0,
    ):
        super().__init__(
            proc_id, name, section, mode="batch", staffed=False,
            rating_spec=f"{capacity_L_batch:.0f} L/lote", temp_c=temp_c
        )
        self.capacity_L_batch = capacity_L_batch
        self.final_moisture = final_moisture
        self.cycle_hours = cycle_hours
        self.kwh_per_kg_water = kwh_per_kg_water

    def _run(self, feed: Stream, dry_id: str, dry_name: str, vap_id: str, vap_name: str) -> Tuple[Stream, Stream]:
        self.inlets = {"feed": feed}
        reg = feed.registry
        water_in = feed.mass_of("Water")
        solids_dry = feed.total_mass_kg - water_in
        water_rem = solids_dry * (self.final_moisture / (1.0 - self.final_moisture))
        water_evap = max(0.0, water_in - water_rem)

        dry_m = dict(feed.masses)
        dry_m["Water"] = water_rem
        vap_m = {c: 0.0 for c in reg.names()}
        vap_m["Water"] = water_evap

        dry = Stream(dry_id, dry_name, reg, dry_m, temp_c=self.temp_c, section=self.section)
        vap = Stream(vap_id, vap_name, reg, vap_m, temp_c=0.0, section=self.section)
        self.outlets = {"powder": dry, "condensate": vap}
        self.verify_mass_closure()

        self.electricity_kwh_batch = water_evap * self.kwh_per_kg_water
        p_kw = self.electricity_kwh_batch / self.cycle_hours
        self.operations = [Operation("FREEZE-DRY-1", "PROC", self.cycle_hours, power_kw=p_kw)]
        self.size_utilization = feed.volume_L / self.capacity_L_batch
        return dry, vap


class BeltDryer(UnitProcedure):
    """Continuous 24/7 Belt Dryer for dietary fiber flour (8% final LOD)."""
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        evap_capacity_kg_h: float = 200.0,
        final_moisture: float = 0.08,
        specific_heat_mj_per_kg_water: float = 3.20,
        fan_power_kwh_per_t_water: float = 45.0,
        temp_c: float = 65.0,
    ):
        super().__init__(
            proc_id, name, section, mode="continuous", staffed=False,
            rating_spec=f"{evap_capacity_kg_h:.0f} kg agua/h", temp_c=temp_c
        )
        self.evap_capacity_kg_h = evap_capacity_kg_h
        self.final_moisture = final_moisture
        self.specific_heat_mj_per_kg_water = specific_heat_mj_per_kg_water
        self.fan_power_kwh_per_t_water = fan_power_kwh_per_t_water

    def _run(
        self,
        feed: Stream,
        dry_id: str,
        dry_name: str,
        vap_id: str,
        vap_name: str,
        n_batches: int = 265,
        aot_cont_h: float = 7889.0,
        peak_factor: float = 1.5,
    ) -> Tuple[Stream, Stream]:
        self.inlets = {"feed": feed}
        reg = feed.registry
        water_in = feed.mass_of("Water")
        solids_dry = feed.total_mass_kg - water_in
        water_rem = solids_dry * (self.final_moisture / (1.0 - self.final_moisture))
        water_evap = max(0.0, water_in - water_rem)

        dry_m = dict(feed.masses)
        dry_m["Water"] = water_rem
        vap_m = {c: 0.0 for c in reg.names()}
        vap_m["Water"] = water_evap

        dry = Stream(dry_id, dry_name, reg, dry_m, temp_c=self.temp_c, section=self.section)
        vap = Stream(vap_id, vap_name, reg, vap_m, temp_c=85.0, section=self.section)
        self.outlets = {"dried_solids": dry, "vapor": vap}
        self.verify_mass_closure()

        self.heating_gj_batch = (water_evap * self.specific_heat_mj_per_kg_water) / 1000.0
        self.electricity_kwh_batch = (water_evap / 1000.0) * self.fan_power_kwh_per_t_water
        evap_avg_kgh = (water_evap * n_batches) / aot_cont_h
        q_kw = (self.heating_gj_batch * n_batches * 1e6) / (aot_cont_h * 3600.0)
        p_kw = (self.electricity_kwh_batch * n_batches) / aot_cont_h
        self.operations = [Operation("DRY-CONT", "PROC", 24.0, power_kw=p_kw, heating_kw=q_kw)]
        self.size_utilization = (evap_avg_kgh * peak_factor) / self.evap_capacity_kg_h
        return dry, vap


class CrownScrewPress(UnitProcedure):
    """
    Mechanical dewatering screw press (P-503P) reducing fresh pineapple crown moisture
    from 80% wet basis down to <=50% wet basis so grate boiler combustion is thermodynamically
    self-sustaining (Reviewer 2 Critical Fix #1).
    """
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        capacity_t_h: float = 0.50,
        target_moisture: float = 0.50,
        solids_retention: float = 0.96,
        specific_power_kwh_t: float = 8.0,
        temp_c: float = 28.0,
    ):
        super().__init__(
            proc_id, name, section, mode="continuous", staffed=False,
            rating_spec=f"{capacity_t_h:.2f} t/h (a {target_moisture*100:.0f}% hum.)", temp_c=temp_c
        )
        self.capacity_t_h = capacity_t_h
        self.target_moisture = target_moisture
        self.solids_retention = solids_retention
        self.specific_power_kwh_t = specific_power_kwh_t

    def _run(
        self,
        crown_feed: Stream,
        cake_id: str,
        cake_name: str,
        pressate_id: str,
        pressate_name: str,
        n_batches: int = 265,
        aot_cont_h: float = 7889.0,
        peak_factor: float = 1.5,
    ) -> Tuple[Stream, Stream]:
        self.inlets = {"crown_fresh": crown_feed}
        reg = crown_feed.registry
        water_in = crown_feed.mass_of("Water")
        solids_in = crown_feed.total_mass_kg - water_in
        solids_cake = solids_in * self.solids_retention
        water_cake = min(water_in, solids_cake * (self.target_moisture / (1.0 - self.target_moisture)))
        water_press = max(0.0, water_in - water_cake)

        cake_m, press_m = {}, {}
        for c in reg.names():
            m_c = crown_feed.mass_of(c)
            if c == "Water":
                cake_m[c] = water_cake
                press_m[c] = water_press
            else:
                cake_m[c] = m_c * self.solids_retention
                press_m[c] = m_c * (1.0 - self.solids_retention)

        cake = Stream(cake_id, cake_name, reg, cake_m, temp_c=self.temp_c, section=self.section)
        pressate = Stream(pressate_id, pressate_name, reg, press_m, temp_c=self.temp_c, section=self.section)
        self.outlets = {"pressed_crown": cake, "pressate": pressate}
        self.verify_mass_closure()

        self.electricity_kwh_batch = (crown_feed.total_mass_kg / 1000.0) * self.specific_power_kwh_t
        t_h_avg = (crown_feed.total_mass_kg * n_batches / 1000.0) / aot_cont_h
        p_kw = (self.electricity_kwh_batch * n_batches) / aot_cont_h
        self.operations = [Operation("DEWATER-CONT", "PROC", 24.0, power_kw=p_kw)]
        self.size_utilization = (t_h_avg * peak_factor) / self.capacity_t_h
        return cake, pressate


class BiomassBoiler(UnitProcedure):
    """
    Continuous 24/7 crown biomass boiler supplying useful thermal energy.
    Supports:
      - use_rigorous_lhv=False (v1-v5.1 backward-compat fixed GJ/t factor)
      - use_rigorous_lhv=True (v5.2 Reviewer 2 rigorous As-Received Lower Heating Value PCI_ar
        with explicit moisture latent heat penalty and w_f <= 0.55 grate feasibility check).
    """
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        rating_kwt: float = 180.0,
        useful_gj_per_t_fresh: float = 2.72,
        aux_power_kw: float = 3.0,
        use_rigorous_lhv: bool = False,
        hhv_dry_mj_kg: float = 17.0,
        hydrogen_dry_frac: float = 0.06,
        boiler_efficiency: float = 0.80,
        max_feasible_moisture: float = 0.55,
    ):
        super().__init__(
            proc_id, name, section, mode="continuous", staffed=False,
            rating_spec="150–200 kWt", temp_c=150.0
        )
        self.rating_kwt = rating_kwt
        self.useful_gj_per_t_fresh = useful_gj_per_t_fresh
        self.aux_power_kw = aux_power_kw
        self.use_rigorous_lhv = use_rigorous_lhv
        self.hhv_dry_mj_kg = hhv_dry_mj_kg
        self.hydrogen_dry_frac = hydrogen_dry_frac
        self.boiler_efficiency = boiler_efficiency
        self.max_feasible_moisture = max_feasible_moisture
        self.thermo_audit: Dict = {}

    def _run(
        self,
        crown_feed: Stream,
        ash_id: str,
        flue_id: str,
        n_batches: int = 265,
        aot_cont_h: float = 7889.0,
        peak_factor: float = 1.5,
    ) -> Tuple[Stream, Stream]:
        self.inlets = {"crown": crown_feed}
        reg = crown_feed.registry
        ash_m = {c: 0.0 for c in reg.names()}
        flue_m = {c: 0.0 for c in reg.names()}
        ash_m["Ash"] = crown_feed.mass_of("Ash")
        flue_m["Water"] = crown_feed.mass_of("Water")
        flue_m["CO2"] = max(0.0, crown_feed.total_mass_kg - ash_m["Ash"] - flue_m["Water"])

        ash_s = Stream(ash_id, "Cenizas caldera", reg, ash_m, temp_c=120.0, section=self.section)
        flue_s = Stream(flue_id, "Gases combustión biogénicos", reg, flue_m, temp_c=180.0, section=self.section)
        self.outlets = {"ash": ash_s, "flue": flue_s}
        self.verify_mass_closure()

        dh_fg = 2.442  # MJ/kg water latent heat at 25 C
        w_f = crown_feed.mass_of("Water") / crown_feed.total_mass_kg if crown_feed.total_mass_kg > 0 else 0.0
        lhv_dry = self.hhv_dry_mj_kg - dh_fg * (9.0 * self.hydrogen_dry_frac)
        lhv_ar = (1.0 - w_f) * lhv_dry - w_f * dh_fg
        feasible = w_f <= self.max_feasible_moisture + 1e-6

        if self.use_rigorous_lhv:
            useful_mj_kg = self.boiler_efficiency * max(0.0, lhv_ar)
            self.biomass_heat_supplied_gj_batch = (crown_feed.total_mass_kg * useful_mj_kg) / 1000.0
        else:
            self.biomass_heat_supplied_gj_batch = (crown_feed.total_mass_kg / 1000.0) * self.useful_gj_per_t_fresh

        self.thermo_audit = {
            "mode": "rigorous_PCI_ar" if self.use_rigorous_lhv else "legacy_HHV_factor",
            "feed_moisture_wb": w_f,
            "combustion_feasible": feasible,
            "hhv_dry_mj_kg": self.hhv_dry_mj_kg,
            "lhv_dry_mj_kg": lhv_dry,
            "lhv_as_received_mj_kg": lhv_ar,
            "boiler_efficiency": self.boiler_efficiency,
            "useful_gj_batch": self.biomass_heat_supplied_gj_batch,
            "useful_gj_yr": self.biomass_heat_supplied_gj_batch * n_batches,
        }

        self.electricity_kwh_batch = (self.aux_power_kw * aot_cont_h) / n_batches
        q_kwt_avg = (self.biomass_heat_supplied_gj_batch * n_batches * 1e6) / (aot_cont_h * 3600.0)
        self.operations = [Operation("BOIL-CONT", "PROC", 24.0, power_kw=self.aux_power_kw)]
        self.size_utilization = (q_kwt_avg * peak_factor) / self.rating_kwt
        return ash_s, flue_s


class Electrocoagulation(UnitProcedure):
    """PTAR Stage 1: Aluminum-electrode electrocoagulation (90% COD removal, 1.5 kWh/kg COD)."""
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        cod_removal: float = 0.90,
        kwh_per_kg_cod: float = 1.5,
        capacity_m3_h: float = 2.0,
    ):
        super().__init__(
            proc_id, name, section, mode="batch", staffed=True,
            rating_spec="1–2 m3/h (Al)", temp_c=28.0
        )
        self.cod_removal = cod_removal
        self.kwh_per_kg_cod = kwh_per_kg_cod
        self.capacity_m3_h = capacity_m3_h
        self.cod_in_kg_batch: float = 0.0
        self.cod_removed_kg_batch: float = 0.0
        self.cod_out_kg_batch: float = 0.0
        self.effluent_m3_batch: float = 0.0

    def _run(self, effluent_m3_batch: float, cod_kg_m3: float = 3.0) -> Tuple[float, float]:
        self.effluent_m3_batch = effluent_m3_batch
        self.cod_in_kg_batch = effluent_m3_batch * cod_kg_m3
        self.cod_removed_kg_batch = self.cod_in_kg_batch * self.cod_removal
        self.cod_out_kg_batch = self.cod_in_kg_batch - self.cod_removed_kg_batch
        self.electricity_kwh_batch = self.cod_removed_kg_batch * self.kwh_per_kg_cod
        t_h = effluent_m3_batch / self.capacity_m3_h
        p_kw = self.electricity_kwh_batch / t_h if t_h > 0 else 0.0
        self.operations = [Operation("ELECTROCOAG-1", "PROC", t_h, power_kw=p_kw)]
        self.size_utilization = t_h / 12.0
        return effluent_m3_batch, self.cod_out_kg_batch


class ConstructedWetland(UnitProcedure):
    """PTAR Stage 2: Hybrid subsurface constructed wetland (70% remaining COD removal, IPCC CH4)."""
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        cod_removal: float = 0.70,
        b0_ch4: float = 0.25,
        mcf: float = 0.10,
    ):
        super().__init__(
            proc_id, name, section, mode="continuous", staffed=False,
            rating_spec="Subsuperficial híbrido", temp_c=28.0
        )
        self.cod_removal = cod_removal
        self.b0_ch4 = b0_ch4
        self.mcf = mcf
        self.cod_in_kg_batch: float = 0.0
        self.cod_removed_kg_batch: float = 0.0
        self.cod_out_kg_batch: float = 0.0
        self.ch4_kg_batch: float = 0.0

    def _run(self, effluent_m3_batch: float, cod_in_kg_batch: float) -> Tuple[float, float]:
        self.cod_in_kg_batch = cod_in_kg_batch
        self.cod_removed_kg_batch = cod_in_kg_batch * self.cod_removal
        self.cod_out_kg_batch = cod_in_kg_batch - self.cod_removed_kg_batch
        self.ch4_kg_batch = self.cod_removed_kg_batch * self.b0_ch4 * self.mcf
        self.operations = [Operation("WETLAND-CONT", "PROC", 24.0, power_kw=0.0)]
        self.size_utilization = 0.65
        return self.cod_out_kg_batch, self.ch4_kg_batch
