from typing import Dict, List, Optional, Tuple
import numpy as np
from ..corrientes import Stream
from ..corrientes import Reaction, ReactionSet
from ..fenomenos.fermentation_ode import MonodKineticParams
from ..fenomenos.acetification_ode import AcetificationODEParams
from ..fenomenos.fermentacion import FermentacionAlcoholica
from ..fenomenos.acetificacion import Acetificacion
from .base import Operation, UnitProcedure


class BlendingTank(UnitProcedure):
    """Maceration tank or standardization/mixing tank (with optional heating or dilution water)."""
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        volume_m3: float,
        proc_hours: float = 0.5,
        cip_hours: float = 0.0,
        heating_mj_per_t: float = 0.0,
        power_kw: float = 2.0,
        temp_c: float = 25.0,
        staffed: bool = True,
        residence_hours: Optional[float] = None,
    ):
        super().__init__(
            proc_id, name, section, mode="batch", staffed=staffed,
            rating_spec=f"{volume_m3:.0f} m3", temp_c=temp_c
        )
        self.volume_m3 = volume_m3
        self.proc_hours = proc_hours
        self.cip_hours = cip_hours
        self.heating_mj_per_t = heating_mj_per_t
        self.power_kw = power_kw
        self.residence_hours = residence_hours

    def _run(
        self,
        feeds: List[Stream],
        out_id: str,
        out_name: str,
        density_override_kg_m3: Optional[float] = None,
    ) -> Stream:
        self.inlets = {f.id: f for f in feeds}
        reg = feeds[0].registry
        tot_m = {c: sum(f.mass_of(c) for f in feeds) for c in reg.names()}
        out = Stream(
            out_id, out_name, reg, tot_m, temp_c=self.temp_c,
            section=self.section, density_override_kg_m3=density_override_kg_m3
        )
        self.outlets = {"out": out}
        self.verify_mass_closure()

        self.heating_gj_batch = (out.total_mass_kg / 1000.0) * self.heating_mj_per_t / 1000.0
        self.electricity_kwh_batch = self.power_kw * self.proc_hours
        q_heat_kw = (self.heating_gj_batch * 1e6 / 3600.0) / self.proc_hours if self.proc_hours > 0 else 0.0
        self.operations = [Operation("MIX-HEAT-1", "PROC", self.proc_hours, power_kw=self.power_kw, heating_kw=q_heat_kw)]
        if self.cip_hours > 0:
            self.operations.append(Operation("CIP-1", "CIP", self.cip_hours, power_kw=1.5))
            self.water_cip_kg_batch = 300.0
        if self.residence_hours is not None and self.proc_hours > 0:
            holdup_m3 = (out.volume_m3 / self.proc_hours) * self.residence_hours
            self.size_utilization = holdup_m3 / (0.80 * self.volume_m3)
        else:
            self.size_utilization = out.volume_m3 / (0.80 * self.volume_m3)
        return out


class StorageTank(UnitProcedure):
    """Aseptic / buffer tank decoupling staffed upstream shifts from 24/7 fermentation."""
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        volume_m3: float,
        discharge_hours: float = 1.0,
        pump_kw: float = 1.5,
        temp_c: float = 25.0,
    ):
        super().__init__(
            proc_id, name, section, mode="batch", staffed=False,
            rating_spec=f"{volume_m3:.0f} m3", temp_c=temp_c
        )
        self.volume_m3 = volume_m3
        self.discharge_hours = discharge_hours
        self.pump_kw = pump_kw

    def _run(self, feed: Stream, out_id: str, out_name: str) -> Stream:
        self.inlets = {"feed": feed}
        out = feed.copy(out_id, out_name, section=self.section)
        out.temp_c = self.temp_c
        self.outlets = {"out": out}
        self.verify_mass_closure()

        self.electricity_kwh_batch = self.pump_kw * self.discharge_hours
        self.operations = [Operation("TRANSFER-OUT-1", "OUT", self.discharge_hours, power_kw=self.pump_kw)]
        self.size_utilization = out.volume_m3 / self.volume_m3
        return out


class BatchFermentor(UnitProcedure):
    """
    Jacketed Batch Fermentor with Stagger Mode, Chilled Water cooling, and CO2 venting.
    Supports model_mode='stoichiometric' (v2.0 flat block) or 'dynamic' (v3.0 Monod ODE with ethanol inhibition).
    """
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        vessel_volume_m3: float,
        stagger_extra_units: int = 1,
        in_hours: float = 1.0,
        ferment_hours: float = 12.5,
        out_hours: float = 1.0,
        cip_hours: float = 1.5,
        agitation_kw_m3: float = 0.20,
        temp_c: float = 30.0,
        model_mode: str = "stoichiometric",
        kinetic_params: Optional[MonodKineticParams] = None,
    ):
        super().__init__(
            proc_id, name, section, mode="batch",
            stagger_extra_units=stagger_extra_units, staffed=False,
            rating_spec=f"{1+stagger_extra_units} x {vessel_volume_m3:.0f} m3", temp_c=temp_c
        )
        self.vessel_volume_m3 = vessel_volume_m3
        self.in_hours = in_hours
        self.ferment_hours = ferment_hours
        self.out_hours = out_hours
        self.cip_hours = cip_hours
        self.agitation_kw_m3 = agitation_kw_m3
        self.model_mode = model_mode
        self.kinetic_params = kinetic_params
        # v7: the kinetic model is the unit's Fenomeno (read once here from model_mode)
        self.modelo = FermentacionAlcoholica(kinetic_params) if model_mode == "dynamic" else None

    def _run(
        self,
        feed: Stream,
        reactions: List[Reaction],
        broth_id: str,
        broth_name: str,
        vent_id: str,
        vent_name: str,
    ) -> Tuple[Stream, Stream]:
        self.inlets = {"feed": feed}
        reg = feed.registry

        # Determine dynamic fermentation duration & cooling profile if model_mode == 'dynamic'
        dyn_res = None
        ferm_dur = self.ferment_hours
        eff_reactions = reactions
        if self.modelo is not None:
            # Total hexose-equivalent sugar concentration [g/L]
            sug_mass_kg = (
                feed.mass_of("Sucrose") * (360.3118 / 342.2965)
                + feed.mass_of("Glucose")
                + feed.mass_of("Fructose")
            )
            S0_gL = sug_mass_kg / feed.volume_m3 if feed.volume_m3 > 0 else 0.0
            dyn_res = self.modelo.resolver({"S0_gL": S0_gL}, {"volumen_m3": feed.volume_m3}).crudo
            self.dynamic_result = dyn_res
            ferm_dur = dyn_res.duration_h
            # Synchronize stoichiometric conversion with dynamic ODE conversion for exact mass closure
            eff_reactions = [
                Reaction(
                    r.name, r.reactants, r.products, r.key_reactant,
                    conversion=dyn_res.conversion_achieved, basis=r.basis,
                    delta_h_kj_per_mol_ref=r.delta_h_kj_per_mol_ref, ref_component=r.ref_component
                ) for r in reactions
            ]

        rxn_set = ReactionSet(eff_reactions, reg)
        out_masses, cooling_kj = rxn_set.apply(feed.masses)

        broth_m, vent_m = {}, {}
        for c in reg.names():
            if c in reg.gases():
                vent_m[c] = out_masses[c]
                broth_m[c] = 0.0
            else:
                broth_m[c] = out_masses[c]
                vent_m[c] = 0.0

        broth = Stream(broth_id, broth_name, reg, broth_m, temp_c=self.temp_c, section=self.section)
        vent = Stream(vent_id, vent_name, reg, vent_m, temp_c=self.temp_c, section=self.section)
        self.outlets = {"broth": broth, "vent": vent}
        self.verify_mass_closure()

        self.cooling_gj_batch = cooling_kj / 1e6
        q_cool_avg_kw = (cooling_kj / 3600.0) / ferm_dur if ferm_dur > 0 else 0.0
        p_agit_kw = self.agitation_kw_m3 * feed.volume_m3
        self.electricity_kwh_batch = p_agit_kw * ferm_dur + 1.5 * (self.in_hours + self.out_hours + self.cip_hours)
        self.water_cip_kg_batch = self.vessel_volume_m3 * 120.0

        if dyn_res is not None:
            # Scale instantaneous ODE heat curve so integral matches exact stoichiometric cooling_kj
            int_kj = float(np.trapezoid(dyn_res.q_cool_kw, dyn_res.t_h) * 3600.0)
            scale_q = cooling_kj / int_kj if int_kj > 0 else 1.0
            q_prof = dyn_res.q_cool_kw * scale_q
            ferm_op = Operation(
                "FERMENT-1", "PROC", ferm_dur, power_kw=p_agit_kw, cooling_kw=q_cool_avg_kw,
                profile_t_h=dyn_res.t_h, profile_cooling_kw=q_prof, state_trajectory=dyn_res
            )
        else:
            ferm_op = Operation("FERMENT-1", "PROC", ferm_dur, power_kw=p_agit_kw, cooling_kw=q_cool_avg_kw)

        self.operations = [
            Operation("TRANSFER-IN-1", "IN", self.in_hours, power_kw=1.5),
            ferm_op,
            Operation("TRANSFER-OUT-1", "OUT", self.out_hours, power_kw=1.5),
            Operation("CIP-1", "CIP", self.cip_hours, power_kw=1.5),
        ]
        self.size_utilization = feed.volume_m3 / (0.80 * self.vessel_volume_m3)
        return broth, vent


class SubmergedAcetifier(UnitProcedure):
    """
    Semi-continuous Frings/Cetotec Submerged Acetifier (Cycles Independently of Main Recipe).
    Supports model_mode='stoichiometric' (v2.0 flat block) or 'dynamic' (v3.0 stiff 6-ODE Radau).
    """
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        vessel_volume_m3: float = 6.0,
        aeration_kw_per_m3: float = 1.2,
        productivity_kg_m3_d: float = 50.0,
        in_hours: float = 0.5,
        ferment_hours: float = 24.0,
        out_hours: float = 0.5,
        air_excess_factor: float = 2.0,
        temp_c: float = 30.0,
        model_mode: str = "stoichiometric",
        acet_params: Optional[AcetificationODEParams] = None,
        outage_duration_s: float = 0.0,
    ):
        super().__init__(
            proc_id, name, section, mode="batch",
            cycles_independently=True, staffed=False,
            rating_spec=f"{vessel_volume_m3:.0f} m3 (+ genset emerg.)", temp_c=temp_c
        )
        self.vessel_volume_m3 = vessel_volume_m3
        self.aeration_kw_per_m3 = aeration_kw_per_m3
        self.productivity_kg_m3_d = productivity_kg_m3_d
        self.in_hours = in_hours
        self.ferment_hours = ferment_hours
        self.out_hours = out_hours
        self.air_excess_factor = air_excess_factor
        self.model_mode = model_mode
        self.acet_params = acet_params
        self.outage_duration_s = outage_duration_s
        self.modelo = Acetificacion(acet_params) if model_mode == "dynamic" else None

    def _run(
        self,
        wine_base: Stream,
        acet_reaction: Reaction,
        vinegar_id: str,
        vinegar_name: str,
        offgas_id: str,
        offgas_name: str,
        n_batches: int = 265,
        aot_cont_h: float = 7889.0,
        peak_factor: float = 1.5,
    ) -> Tuple[Stream, Stream, Stream]:
        reg = wine_base.registry
        etoh_react = wine_base.mass_of("Ethanol") * acet_reaction.conversion
        o2_stoich = etoh_react * (reg.get("O2").mw / reg.get("Ethanol").mw)
        o2_in = o2_stoich * self.air_excess_factor
        air_tot = o2_in / 0.233
        n2_in = air_tot - o2_in
        air_stream = Stream(
            f"AIR-{self.id}", "Aire comprimido estéril", reg,
            {"O2": o2_in, "N2": n2_in}, temp_c=28.0, section=self.section
        )

        self.inlets = {"wine_base": wine_base, "air": air_stream}
        combined_m = {c: wine_base.mass_of(c) + air_stream.mass_of(c) for c in reg.names()}
        rxn_set = ReactionSet([acet_reaction], reg)
        out_m, cooling_kj = rxn_set.apply(combined_m)

        vin_m, gas_m = {}, {}
        for c in reg.names():
            if c in reg.gases():
                gas_m[c] = out_m[c]
                vin_m[c] = 0.0
            else:
                vin_m[c] = out_m[c]
                gas_m[c] = 0.0

        vin = Stream(vinegar_id, vinegar_name, reg, vin_m, temp_c=self.temp_c, section=self.section, density_override_kg_m3=1010.0)
        offgas = Stream(offgas_id, offgas_name, reg, gas_m, temp_c=self.temp_c, section=self.section)
        self.outlets = {"vinegar": vin, "offgas": offgas}
        self.verify_mass_closure()

        p_air_kw = self.aeration_kw_per_m3 * self.vessel_volume_m3
        self.electricity_kwh_batch = (p_air_kw * aot_cont_h) / n_batches
        self.cooling_gj_batch = cooling_kj / 1e6

        ferm_dur = self.ferment_hours
        dyn_res = None
        if self.modelo is not None:
            v_work = 0.80 * self.vessel_volume_m3
            # Mix incoming wine base (V_in) into active mother heel (v_work - V_in)
            v_in = min(wine_base.volume_m3, v_work * 0.80)
            v_heel = max(0.20 * v_work, v_work - v_in)
            E_feed_gL = wine_base.mass_of("Ethanol") / wine_base.volume_m3
            E0_gL = (v_in * E_feed_gL + v_heel * 2.7) / v_work
            A0_gL = (v_heel * 55.0) / v_work
            dyn_res = self.modelo.resolver(
                {"E0_gL": E0_gL, "A0_gL": A0_gL},
                {"volumen_trabajo_m3": v_work, "apagon_s": self.outage_duration_s},
            ).crudo
            self.dynamic_result = dyn_res
            ferm_dur = dyn_res.duration_h

        q_cool_avg_kw = (cooling_kj / 3600.0) / ferm_dur if ferm_dur > 0 else 0.0
        if dyn_res is not None:
            int_kj = float(np.trapezoid(dyn_res.q_cool_kw, dyn_res.t_h) * 3600.0)
            scale_q = cooling_kj / int_kj if int_kj > 0 else 1.0
            q_prof = dyn_res.q_cool_kw * scale_q
            acet_op = Operation(
                "ACETIFY-1", "PROC", ferm_dur, power_kw=p_air_kw, cooling_kw=q_cool_avg_kw,
                profile_t_h=dyn_res.t_h, profile_cooling_kw=q_prof, state_trajectory=dyn_res
            )
        else:
            acet_op = Operation("ACETIFY-1", "PROC", ferm_dur, power_kw=p_air_kw, cooling_kw=q_cool_avg_kw)

        self.operations = [
            Operation("TRANSFER-IN-1", "IN", self.in_hours, power_kw=p_air_kw),
            acet_op,
            Operation("TRANSFER-OUT-1", "OUT", self.out_hours, power_kw=p_air_kw),
        ]
        acoh_kg_d_avg = (vin.mass_of("Acetic Acid") * n_batches) / (aot_cont_h / 24.0)
        v_work_peak = (acoh_kg_d_avg * peak_factor) / self.productivity_kg_m3_d
        self.size_utilization = v_work_peak / (0.80 * self.vessel_volume_m3)
        return vin, offgas, air_stream


class FillingLine(UnitProcedure):
    """Bottling / packaging line (750 mL bottles)."""
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        bottles_per_h: float = 1500.0,
        bottle_vol_L: float = 0.75,
        power_kw: float = 6.0,
        temp_c: float = 25.0,
    ):
        super().__init__(
            proc_id, name, section, mode="batch", staffed=True,
            rating_spec=f"{bottles_per_h:.0f} bot/h", temp_c=temp_c
        )
        self.bottles_per_h = bottles_per_h
        self.bottle_vol_L = bottle_vol_L
        self.power_kw = power_kw
        self.bottles_per_batch: float = 0.0

    def _run(self, feed: Stream, out_id: str, out_name: str) -> Stream:
        self.inlets = {"feed": feed}
        out = feed.copy(out_id, out_name, section=self.section)
        out.density_override_kg_m3 = 992.0
        out.temp_c = self.temp_c
        self.outlets = {"packaged": out}
        self.verify_mass_closure()

        self.bottles_per_batch = out.volume_L / self.bottle_vol_L
        t_h = self.bottles_per_batch / self.bottles_per_h
        self.electricity_kwh_batch = self.power_kw * t_h
        self.operations = [Operation("FILL-1", "PROC", t_h, power_kw=self.power_kw)]
        self.size_utilization = t_h / 12.0
        return out
