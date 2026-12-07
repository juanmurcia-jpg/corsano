from typing import Dict, Optional
from .components import ComponentRegistry


class Stream:
    """Material stream carrying component masses [kg/batch], temperature [°C], and pressure [bar]."""
    def __init__(
        self,
        stream_id: str,
        name: str,
        registry: ComponentRegistry,
        masses_kg: Optional[Dict[str, float]] = None,
        temp_c: float = 25.0,
        pressure_bar: float = 1.013,
        section: str = "",
        density_override_kg_m3: Optional[float] = None,
    ):
        self.id = stream_id
        self.name = name
        self.registry = registry
        self.temp_c = temp_c
        self.pressure_bar = pressure_bar
        self.section = section
        self.density_override_kg_m3 = density_override_kg_m3
        self.masses: Dict[str, float] = {c: 0.0 for c in registry.names()}
        if masses_kg:
            for k, v in masses_kg.items():
                if k not in registry:
                    raise KeyError(f"Unknown component '{k}' in stream '{stream_id}'")
                self.masses[k] = float(v)

    @classmethod
    def from_wt_fracs(
        cls,
        stream_id: str,
        name: str,
        registry: ComponentRegistry,
        total_kg: float,
        wt_fracs: Dict[str, float],
        temp_c: float = 25.0,
        pressure_bar: float = 1.013,
        section: str = "",
        density_override_kg_m3: Optional[float] = None,
    ) -> "Stream":
        s = sum(wt_fracs.values())
        if abs(s - 1.0) > 1e-4:
            raise ValueError(f"Weight fractions for {stream_id} sum to {s:.6f}, expected 1.0")
        masses = {k: total_kg * (v / s) for k, v in wt_fracs.items()}
        return cls(stream_id, name, registry, masses, temp_c, pressure_bar, section, density_override_kg_m3)

    @property
    def total_mass_kg(self) -> float:
        return sum(self.masses.values())

    def mass_of(self, comp: str) -> float:
        return self.masses.get(comp, 0.0)

    def wt_frac(self, comp: str) -> float:
        tot = self.total_mass_kg
        return self.masses.get(comp, 0.0) / tot if tot > 0 else 0.0

    def wt_fracs(self) -> Dict[str, float]:
        tot = self.total_mass_kg
        if tot <= 0:
            return {c: 0.0 for c in self.masses}
        return {c: m / tot for c, m in self.masses.items()}

    @property
    def solid_mass_kg(self) -> float:
        return sum(self.masses[c] for c in self.registry.solids())

    @property
    def liquid_mass_kg(self) -> float:
        return sum(self.masses[c] for c in self.registry.liquids())

    @property
    def gas_mass_kg(self) -> float:
        return sum(self.masses[c] for c in self.registry.gases())

    @property
    def density_kg_m3(self) -> float:
        if self.density_override_kg_m3 is not None:
            return self.density_override_kg_m3
        tot = self.total_mass_kg
        if tot <= 0:
            return 1000.0
        # Harmonic mixing volume approximation (condensed phase if liquid+solid > 0)
        cond_mass = self.liquid_mass_kg + self.solid_mass_kg
        if cond_mass > 1e-9:
            vol = sum(
                self.masses[c] / self.registry.get(c).density_kg_m3
                for c in self.registry.liquids() + self.registry.solids()
                if self.masses[c] > 0
            )
            return cond_mass / vol if vol > 0 else 1000.0
        vol_g = sum(
            self.masses[c] / self.registry.get(c).density_kg_m3
            for c in self.registry.gases()
            if self.masses[c] > 0
        )
        return self.gas_mass_kg / vol_g if vol_g > 0 else 1.2

    @property
    def volume_m3(self) -> float:
        return self.total_mass_kg / self.density_kg_m3 if self.total_mass_kg > 0 else 0.0

    @property
    def volume_L(self) -> float:
        return self.volume_m3 * 1000.0

    def annual_mass_t(self, n_batches: int) -> float:
        return self.total_mass_kg * n_batches / 1000.0

    def annual_volume_m3(self, n_batches: int) -> float:
        return self.volume_m3 * n_batches

    def copy(self, new_id: str, new_name: Optional[str] = None, section: Optional[str] = None) -> "Stream":
        return Stream(
            new_id,
            new_name or self.name,
            self.registry,
            dict(self.masses),
            self.temp_c,
            self.pressure_bar,
            section if section is not None else self.section,
            self.density_override_kg_m3,
        )

    def __repr__(self) -> str:
        return f"Stream({self.id}: {self.name}, {self.total_mass_kg:,.1f} kg/batch, {self.volume_L:,.1f} L, {self.temp_c:.1f}°C)"
