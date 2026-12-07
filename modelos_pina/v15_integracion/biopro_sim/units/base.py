from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import numpy as np
from ..core.stream import Stream


@dataclass
class Operation:
    """Single internal operation inside a SuperPro UnitProcedure (with optional v3.0 dynamic ODE profiles)."""
    name: str
    op_type: str             # 'IN', 'PROC', 'OUT', 'CIP', 'MIX', 'HOLD'
    duration_h: float
    power_kw: float = 0.0
    cooling_kw: float = 0.0  # Chilled water instantaneous load [kW_th]
    heating_kw: float = 0.0  # Process heat instantaneous load [kW_th]
    # Optional v3.0 dynamic telemetry arrays (local time [0..duration_h])
    profile_t_h: Optional[np.ndarray] = None
    profile_cooling_kw: Optional[np.ndarray] = None
    profile_power_kw: Optional[np.ndarray] = None
    profile_heating_kw: Optional[np.ndarray] = None
    state_trajectory: Optional[Any] = None


class UnitProcedure:
    """
    Base class mimicking a SuperPro Designer Unit Procedure:
    - Holds rating capacity, physical unit count (with Stagger Mode), mode ('batch' / 'continuous')
    - Holds sequential internal Operations for exact EOC scheduling and instantaneous utility profiles
    - Tracks mass balance closure, energy duties, utilization factors, and optional dynamic results
    """
    def __init__(
        self,
        proc_id: str,
        name: str,
        section: str,
        mode: str = "batch",                 # 'batch' or 'continuous'
        stagger_extra_units: int = 0,        # SuperPro Stagger Mode extra units (Total = 1 + extra)
        cycles_independently: bool = False,  # SuperPro 'Cycles Independently of Main Recipe'
        staffed: bool = True,                # True -> 3,187 h/yr (2 shifts); False -> 7,889 h/yr (24/7)
        rating_spec: str = "",
        temp_c: float = 25.0,
    ):
        self.id = proc_id
        self.name = name
        self.section = section
        self.mode = mode
        self.stagger_extra_units = stagger_extra_units
        self.cycles_independently = cycles_independently
        self.staffed = staffed
        self.rating_spec = rating_spec
        self.temp_c = temp_c

        self.inlets: Dict[str, Stream] = {}
        self.outlets: Dict[str, Stream] = {}
        self.operations: List[Operation] = []

        # Per-batch calculated utility demands
        self.electricity_kwh_batch: float = 0.0
        self.heating_gj_batch: float = 0.0
        self.cooling_gj_batch: float = 0.0
        self.biomass_heat_supplied_gj_batch: float = 0.0
        self.water_cip_kg_batch: float = 0.0
        self.size_utilization: float = 0.0      # 0..1+ (for debottlenecking)
        self.dynamic_result: Optional[Any] = None
        self.notes: str = ""

    @property
    def total_units(self) -> int:
        return 1 + self.stagger_extra_units

    @property
    def cycle_duration_h(self) -> float:
        return sum(op.duration_h for op in self.operations)

    @property
    def effective_min_cycle_time_h(self) -> float:
        if self.mode == "continuous":
            return 0.0
        return self.cycle_duration_h / self.total_units

    def verify_mass_closure(self, tol_kg: float = 1e-4) -> float:
        m_in = sum(s.total_mass_kg for s in self.inlets.values())
        m_out = sum(s.total_mass_kg for s in self.outlets.values())
        diff = abs(m_in - m_out)
        if diff > tol_kg:
            raise AssertionError(
                f"Mass balance failed in {self.id} ({self.name}): IN={m_in:.4f} kg vs OUT={m_out:.4f} kg (diff={diff:.4f})"
            )
        return diff
