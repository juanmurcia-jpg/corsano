from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass(frozen=True)
class Component:
    """Physical and chemical definition of a pure component (SuperPro-style)."""
    name: str
    phase: str                  # 'liquid', 'solid', 'gas'
    mw: float                   # Molecular weight [g/mol or Da]
    density_kg_m3: float        # Pure/effective density [kg/m3]
    cp_kj_kg_k: float = 4.18    # Heat capacity [kJ/(kg·K)]
    abc_class: str = "C"        # Heinzle et al. (2006) early environmental class (A/B/C)
    description: str = ""

    def __post_init__(self):
        if self.phase not in ("liquid", "solid", "gas"):
            raise ValueError(f"Invalid phase '{self.phase}' for component '{self.name}'")


class ComponentRegistry:
    """Central registry of pure components available to a Flowsheet."""
    def __init__(self):
        self._components: Dict[str, Component] = {}

    def register(self, comp: Component) -> None:
        self._components[comp.name] = comp

    def get(self, name: str) -> Component:
        if name not in self._components:
            raise KeyError(f"Component '{name}' is not registered.")
        return self._components[name]

    def names(self):
        return list(self._components.keys())

    def solids(self):
        return [c.name for c in self._components.values() if c.phase == "solid"]

    def liquids(self):
        return [c.name for c in self._components.values() if c.phase == "liquid"]

    def gases(self):
        return [c.name for c in self._components.values() if c.phase == "gas"]

    def __contains__(self, name: str) -> bool:
        return name in self._components


def build_pineapple_registry() -> ComponentRegistry:
    """Registers the 14 pure components of the Bajo Atrato Pineapple Biorefinery."""
    reg = ComponentRegistry()
    comps = [
        Component("Water",       "liquid",    18.0152, 1000.0, 4.184, "C", "Process water"),
        Component("Sucrose",     "liquid",   342.2965,  1587.0, 1.24,  "C", "Dissolved disaccharide"),
        Component("Glucose",     "liquid",   180.1559,  1540.0, 1.24,  "C", "Dissolved hexose"),
        Component("Fructose",    "liquid",   180.1559,  1690.0, 1.24,  "C", "Dissolved hexose"),
        Component("Ethanol",     "liquid",    46.0684,   789.0, 2.44,  "B", "Fermentation alcohol"),
        Component("Acetic Acid", "liquid",    60.0520,  1049.0, 2.05,  "B", "Vinegar organic acid"),
        Component("Bromelain",   "liquid", 30000.0,   1350.0, 1.50,  "C", "Proteolytic enzyme (~30 kDa)"),
        Component("Pectin_HMW",  "liquid",100000.0,   1450.0, 1.50,  "C", "High-MW polysaccharides (>75 kDa)"),
        Component("Ash",         "liquid",    60.0,   2100.0, 0.90,  "C", "Dissolved minerals/salts"),
        Component("Cellulose",   "solid",    162.14,  1500.0, 1.35,  "C", "Insoluble dietary fiber surrogate"),
        Component("Biomass",     "solid",     24.6,   1100.0, 1.50,  "C", "Microbial cells (yeast/Acetobacter)"),
        Component("CO2",         "gas",       44.0095,     1.80,0.84,  "C", "Biogenic fermentation CO2"),
        Component("O2",          "gas",       31.9988,     1.31,0.92,  "C", "Oxygen for aerobic acetification"),
        Component("N2",          "gas",       28.01,     1.15,1.04,  "C", "Inert nitrogen / air balance"),
    ]
    for c in comps:
        reg.register(c)
    return reg


# Spanish names of the layered package (same objects)
Componente = Component
PaqueteComponentes = ComponentRegistry
crear_componentes_pina = build_pineapple_registry
