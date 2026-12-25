"""Contract of the unit layer (shape of BioSTEAM's Unit, with the extensions this model needs).

Every unit exposes:
    run(...)      public entry point: calls _run(...), then _design() and _cost(), and returns _run's outlets
    _run(...)     mass and energy balance (uses self.modelo when the unit is in phenomenological mode)
    _design()     sizing hook (phase 3 sizes for the peak-month load)            -> default: ratings as given
    _cost()       purchase-cost hook (phase 4 reads one cost table)              -> default: no cost here yet
    _dynamics()   right-hand side of the unit's ODE, delegated to self.modelo
    receta()      batch recipe (IN, PROC, OUT, CIP operations) for the discrete-event layer
    huella()      physical footprint for the plant layout (CAD) layer

self.modelo holds a fenomenos.Fenomeno or None; self.modo reads 'fenomenologico' or 'rendimiento' from it.
"""
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import numpy as np
from ..corrientes import Stream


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


@dataclass(frozen=True)
class Huella:
    """Footprint of one piece of equipment [m]: length, width, height and the clearance kept around it."""
    largo_m: float
    ancho_m: float
    alto_m: float
    holgura_m: float = 1.0

    @property
    def area_m2(self) -> float:
        return self.largo_m * self.ancho_m

    @property
    def area_con_holgura_m2(self) -> float:
        return (self.largo_m + 2 * self.holgura_m) * (self.ancho_m + 2 * self.holgura_m)


class Unidad:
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

        # v7 contract
        self.modelo = None                       # fenomenos.Fenomeno, or None in yield mode
        self.costo_compra_cop: Optional[float] = None
        self._huella: Optional[Huella] = None

    # ------------------------------------------------------------------ v7 contract
    @property
    def modo(self) -> str:
        return "fenomenologico" if self.modelo is not None else "rendimiento"

    def run(self, *args, **kwargs):
        salidas = self._run(*args, **kwargs)
        self._design()
        self._cost()
        return salidas

    def _run(self, *args, **kwargs):
        raise NotImplementedError(f"{type(self).__name__} must implement _run()")

    def _design(self) -> None:
        """Sizing hook. Units are sized by the ratings given at construction until the system layer sizes them."""

    def _cost(self) -> None:
        """Purchase-cost hook. Purchase costs still live in the TEA catalogue until the evaluation layer is unified."""

    def _dynamics(self, t: float, x: np.ndarray, condiciones: Optional[Dict[str, Any]] = None) -> np.ndarray:
        if self.modelo is None:
            raise RuntimeError(f"{self.id} is in yield mode: it has no ODE")
        return self.modelo.derivadas(t, x, condiciones or {})

    def receta(self) -> List[Operation]:
        """Batch recipe as computed by the last run(): the operations the discrete-event layer schedules."""
        return list(self.operations)

    def fijar_huella(self, huella: Huella) -> None:
        self._huella = huella

    def huella(self) -> Optional[Huella]:
        """Physical footprint for the plant layout, or None if not given yet."""
        return self._huella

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


# names: Spanish for the layered package, English kept for existing code
UnitProcedure = Unidad
Operacion = Operation
