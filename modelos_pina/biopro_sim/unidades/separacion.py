from typing import Dict, Optional, Tuple
import numpy as np
from ..corrientes import Stream
from ..fenomenos.membrane_fouling import MembraneFoulingParams
from ..fenomenos.microfiltration_ode import MicrofiltrationODEParams
from ..fenomenos.membranas import EnsuciamientoUF, Microfiltracion4R
from .base import Operation, UnitProcedure


class DiskStackCentrifuge(UnitProcedure):
    """SuperPro-faithful Disk-Stack Centrifuge."""
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        capacity_m3_h: float = 1.5,
        particulate_removal: float = 0.98,
        sludge_solids_frac: float = 0.25,
        specific_power_kwh_m3: float = 2.0,
        cip_hours: float = 0.5,
        temp_c: float = 20.0,
        staffed: bool = True,
    ):
        super().__init__(
            proc_id, name, section, mode="batch", staffed=staffed,
            rating_spec=f"{capacity_m3_h:.1f} m3/h", temp_c=temp_c
        )
        self.capacity_m3_h = capacity_m3_h
        self.particulate_removal = particulate_removal
        self.sludge_solids_frac = sludge_solids_frac
        self.specific_power_kwh_m3 = specific_power_kwh_m3
        self.cip_hours = cip_hours

    def _run(
        self,
        feed: Stream,
        sup_id: str,
        sup_name: str,
        sludge_id: str,
        sludge_name: str,
    ) -> Tuple[Stream, Stream]:
        self.inlets = {"feed": feed}
        reg = feed.registry
        solid_out = feed.solid_mass_kg * self.particulate_removal
        liq_in = feed.liquid_mass_kg

        if solid_out > 0:
            sludge_tot = solid_out / self.sludge_solids_frac
            liq_sludge = max(0.0, sludge_tot - solid_out)
            f_liq_sludge = min(0.95, liq_sludge / liq_in) if liq_in > 0 else 0.0
        else:
            f_liq_sludge = 0.0

        sludge_m, sup_m = {}, {}
        for c in reg.names():
            m_c = feed.mass_of(c)
            if c in reg.solids():
                sludge_m[c] = m_c * self.particulate_removal
                sup_m[c] = m_c * (1.0 - self.particulate_removal)
            else:
                sludge_m[c] = m_c * f_liq_sludge
                sup_m[c] = m_c * (1.0 - f_liq_sludge)

        sup = Stream(sup_id, sup_name, reg, sup_m, temp_c=self.temp_c, section=self.section)
        sludge = Stream(sludge_id, sludge_name, reg, sludge_m, temp_c=self.temp_c, section=self.section)
        self.outlets = {"supernatant": sup, "sludge": sludge}
        self.verify_mass_closure()

        vol_m3 = feed.volume_m3
        t_h = vol_m3 / self.capacity_m3_h
        self.electricity_kwh_batch = vol_m3 * self.specific_power_kwh_m3
        dt = max(0.0, feed.temp_c - self.temp_c)
        self.cooling_gj_batch = (feed.total_mass_kg * 4.0 * dt) / 1e6 if dt > 0 else 0.0
        self.water_cip_kg_batch = 250.0
        p_kw = self.electricity_kwh_batch / t_h if t_h > 0 else 0.0
        q_cool_kw = (self.cooling_gj_batch * 1e6 / 3600.0) / t_h if t_h > 0 else 0.0
        self.operations = [
            Operation("CENTRIFUGE-1", "PROC", t_h, power_kw=p_kw, cooling_kw=q_cool_kw),
            Operation("CIP-1", "CIP", self.cip_hours, power_kw=1.5),
        ]
        self.size_utilization = (t_h + self.cip_hours) / 12.0
        return sup, sludge


class _CrossFlowMembrane(UnitProcedure):
    """
    Cross-flow membrane base (Ultrafiltration / Microfiltration).
    Supports constant_flux (v2.0) or dynamic ODE fouling (v3.0 UF / v3.1 4-resistance MF + backflush).
    """
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        area_m2: float,
        flux_lmh: float,
        concentration_factor: float,
        rejections: Dict[str, float],
        tmp_bar: float = 1.5,
        cip_hours: float = 1.0,
        specific_power_kwh_m3_perm: float = 3.5,
        temp_c: float = 20.0,
        staffed: bool = True,
        model_mode: str = "constant_flux",
        fouling_params: Optional[MembraneFoulingParams] = None,
        mf_params: Optional[MicrofiltrationODEParams] = None,
        foulant_component: str = "Pectin_HMW",
    ):
        super().__init__(
            proc_id, name, section, mode="batch", staffed=staffed,
            rating_spec=f"{area_m2:.0f} m2 ({flux_lmh:.0f} LMH)", temp_c=temp_c
        )
        self.area_m2 = area_m2
        self.flux_lmh = flux_lmh
        self.cf = concentration_factor
        self.rejections = rejections
        self.tmp_bar = tmp_bar
        self.cip_hours = cip_hours
        self.specific_power_kwh_m3_perm = specific_power_kwh_m3_perm
        self.model_mode = model_mode
        self.fouling_params = fouling_params
        self.mf_params = mf_params
        self.modelo = self._crear_modelo() if model_mode == "dynamic" else None
        self.foulant_component = foulant_component

    def _crear_modelo(self):
        return EnsuciamientoUF(self.fouling_params)

    def _run_dynamic_kernel(self, feed: Stream):
        Cb0_gL = feed.mass_of(self.foulant_component) / feed.volume_m3 if feed.volume_m3 > 0 else 10.0
        r_sol = self.rejections.get(self.foulant_component, 0.96)
        return self.modelo.resolver(
            {"V0_L": feed.volume_L, "Cb0_gL": max(1.0, Cb0_gL)},
            {"area_m2": self.area_m2, "factor_concentracion": self.cf, "ptm_bar": self.tmp_bar,
             "rechazo_soluto": r_sol},
        ).crudo

    def _run(
        self,
        feed: Stream,
        perm_id: str,
        perm_name: str,
        ret_id: str,
        ret_name: str,
    ) -> Tuple[Stream, Stream]:
        self.inlets = {"feed": feed}
        reg = feed.registry
        pr = 1.0 - (1.0 / self.cf)

        perm_m, ret_m = {}, {}
        for c in reg.names():
            m_c = feed.mass_of(c)
            r_i = self.rejections.get(c, 1.0 if c in reg.solids() else 0.0)
            if r_i >= 1.0:
                fp = 0.0
            elif r_i <= 0.0:
                fp = pr
            else:
                fp = 1.0 - (1.0 / self.cf) ** (1.0 - r_i)
            perm_m[c] = m_c * fp
            ret_m[c] = m_c * (1.0 - fp)

        perm = Stream(perm_id, perm_name, reg, perm_m, temp_c=self.temp_c, section=self.section)
        ret = Stream(ret_id, ret_name, reg, ret_m, temp_c=self.temp_c, section=self.section)
        self.outlets = {"permeate": perm, "retentate": ret}
        self.verify_mass_closure()

        self.water_cip_kg_batch = self.area_m2 * 15.0

        if self.modelo is not None:
            dyn = self._run_dynamic_kernel(feed)
            self.dynamic_result = dyn
            t_h = dyn.duration_h
            self.electricity_kwh_batch = float(np.trapezoid(dyn.power_kw, dyn.t_h))
            p_avg_kw = self.electricity_kwh_batch / t_h if t_h > 0 else 0.0
            filt_op = Operation(
                "CONCENTRATE-1", "PROC", t_h, power_kw=p_avg_kw,
                profile_t_h=dyn.t_h, profile_power_kw=dyn.power_kw, state_trajectory=dyn
            )
        else:
            vol_perm_L = perm.volume_L
            t_h = vol_perm_L / (self.area_m2 * self.flux_lmh)
            self.electricity_kwh_batch = perm.volume_m3 * self.specific_power_kwh_m3_perm
            p_kw = self.electricity_kwh_batch / t_h if t_h > 0 else 0.0
            filt_op = Operation("CONCENTRATE-1", "PROC", t_h, power_kw=p_kw)

        self.operations = [
            filt_op,
            Operation("CIP-1", "CIP", self.cip_hours, power_kw=2.0),
        ]
        self.size_utilization = (t_h + self.cip_hours) / 12.0
        return perm, ret


class Ultrafiltration(_CrossFlowMembrane):
    """Cross-flow Ceramic Ultrafiltration (75 kDa or 10 kDa)."""
    pass


class Microfiltration(_CrossFlowMembrane):
    """Cross-flow Microfiltration (0.2 um ceramic or hollow-fiber) with 4-resistance + backflush ODE."""
    def _crear_modelo(self):
        return Microfiltracion4R(self.mf_params)

    def _run_dynamic_kernel(self, feed: Stream):
        Cb0_gL = feed.mass_of(self.foulant_component) / feed.volume_m3 if feed.volume_m3 > 0 else 0.0
        r_sol = self.rejections.get(self.foulant_component, 0.50)
        return self.modelo.resolver(
            {"V0_L": feed.volume_L, "Cb0_gL": Cb0_gL},
            {"area_m2": self.area_m2, "factor_concentracion": self.cf, "ptm_bar": self.tmp_bar,
             "rechazo_soluto": r_sol},
        ).crudo


class DeadEndFilter(UnitProcedure):
    """Polishing cartridge filter (0.45 um) removing remaining solids/yeast."""
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        capacity_m3_h: float = 2.0,
        specific_power_kwh_m3: float = 0.5,
        temp_c: float = 22.0,
    ):
        super().__init__(
            proc_id, name, section, mode="batch", staffed=True,
            rating_spec=f"{capacity_m3_h:.1f} m3/h (0.45 um)", temp_c=temp_c
        )
        self.capacity_m3_h = capacity_m3_h
        self.specific_power_kwh_m3 = specific_power_kwh_m3

    def _run(self, feed: Stream, out_id: str, out_name: str, waste_id: str, waste_name: str) -> Tuple[Stream, Stream]:
        self.inlets = {"feed": feed}
        reg = feed.registry
        out_m, waste_m = {}, {}
        for c in reg.names():
            m_c = feed.mass_of(c)
            if c in reg.solids():
                waste_m[c] = m_c
                out_m[c] = 0.0
            else:
                out_m[c] = m_c
                waste_m[c] = 0.0
        out = Stream(out_id, out_name, reg, out_m, temp_c=self.temp_c, section=self.section)
        waste = Stream(waste_id, waste_name, reg, waste_m, temp_c=self.temp_c, section=self.section)
        self.outlets = {"filtrate": out, "cake": waste}
        self.verify_mass_closure()

        t_h = feed.volume_m3 / self.capacity_m3_h
        self.electricity_kwh_batch = feed.volume_m3 * self.specific_power_kwh_m3
        p_kw = self.electricity_kwh_batch / t_h if t_h > 0 else 0.0
        self.operations = [Operation("FILTER-1", "PROC", t_h, power_kw=p_kw)]
        self.size_utilization = t_h / 12.0
        return out, waste
