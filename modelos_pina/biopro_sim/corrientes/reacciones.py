from dataclasses import dataclass
from typing import Dict, List, Tuple
from ..termo.componentes import ComponentRegistry


@dataclass
class Reaction:
    """
    Stoichiometric reaction (mass or molar basis) with mandatory mass-conservation
    verification and reaction enthalpy (kJ/mol of reference component).
    """
    name: str
    reactants: Dict[str, float]       # positive coefficients
    products: Dict[str, float]        # positive coefficients
    key_reactant: str
    conversion: float                 # fractional conversion (0..1)
    basis: str = "mass"               # 'mass' or 'molar'
    delta_h_kj_per_mol_ref: float = 0.0
    ref_component: str = ""           # component for delta_h (defaults to key_reactant)

    def validate(self, registry: ComponentRegistry, tol: float = 1e-3) -> None:
        if not (0.0 <= self.conversion <= 1.0):
            raise ValueError(f"Invalid conversion {self.conversion} in reaction '{self.name}'")
        if self.key_reactant not in self.reactants:
            raise ValueError(f"Key reactant '{self.key_reactant}' not in reactants of '{self.name}'")

        if self.basis == "mass":
            lhs = sum(self.reactants.values())
            rhs = sum(self.products.values())
        elif self.basis == "molar":
            lhs = sum(coef * registry.get(c).mw for c, coef in self.reactants.items())
            rhs = sum(coef * registry.get(c).mw for c, coef in self.products.items())
        else:
            raise ValueError(f"Unknown reaction basis '{self.basis}'")

        if abs(lhs - rhs) > tol:
            raise ValueError(
                f"Mass conservation error in reaction '{self.name}': LHS={lhs:.4f} vs RHS={rhs:.4f} (tol={tol})"
            )

    def mass_coeffs(self, registry: ComponentRegistry) -> Tuple[Dict[str, float], Dict[str, float]]:
        if self.basis == "mass":
            return dict(self.reactants), dict(self.products)
        r_m = {c: coef * registry.get(c).mw for c, coef in self.reactants.items()}
        p_m = {c: coef * registry.get(c).mw for c, coef in self.products.items()}
        return r_m, p_m


class ReactionSet:
    """Executes one or more parallel stoichiometric reactions with exact closure."""
    def __init__(self, reactions: List[Reaction], registry: ComponentRegistry):
        self.reactions = reactions
        self.registry = registry
        for rxn in self.reactions:
            rxn.validate(registry)

    def apply(self, masses: Dict[str, float]) -> Tuple[Dict[str, float], float]:
        """
        Returns (new_masses_dict, total_heat_released_kJ).
        Convention: negative delta_h_kj_per_mol_ref means exothermic;
        total_heat_released_kJ > 0 means cooling duty required [kJ/batch].
        """
        out = dict(masses)
        cooling_kj = 0.0
        for rxn in self.reactions:
            r_m, p_m = rxn.mass_coeffs(self.registry)
            key = rxn.key_reactant
            avail_key = out.get(key, 0.0)
            reacted_key = avail_key * rxn.conversion
            if reacted_key <= 0:
                continue
            scale = reacted_key / r_m[key]

            # Check non-key reactants (allow auto-supply check only if missing)
            for c, coef in r_m.items():
                req = coef * scale
                if out.get(c, 0.0) + 1e-6 < req:
                    raise ValueError(
                        f"Insufficient reactant '{c}' in reaction '{rxn.name}': need {req:.2f} kg, have {out.get(c,0):.2f} kg"
                    )
            for c, coef in r_m.items():
                out[c] = max(0.0, out.get(c, 0.0) - coef * scale)
            for c, coef in p_m.items():
                out[c] = out.get(c, 0.0) + coef * scale

            ref_c = rxn.ref_component or key
            ref_mw = self.registry.get(ref_c).mw
            if ref_c in p_m:
                ref_mass_kg = p_m[ref_c] * scale
            else:
                ref_mass_kg = r_m[ref_c] * scale
            moles_ref = (ref_mass_kg * 1000.0) / ref_mw  # mol
            # Exothermic (delta_h < 0) -> positive cooling duty
            cooling_kj += (-rxn.delta_h_kj_per_mol_ref) * moles_ref

        return out, cooling_kj


# Spanish names of the layered package (same classes)
Reaccion = Reaction
ConjuntoReacciones = ReactionSet
