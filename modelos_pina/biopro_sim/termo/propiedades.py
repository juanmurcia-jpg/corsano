"""Property models of food streams, as functions of temperature, composition and moisture.

Nothing in the base case calls these functions yet: Stream.density_kg_m3 and the unit models keep their own
formulas, so the thesis figures do not move. Phase 2 of the migration wires these models into the units that
need them (dryers, heat exchangers, boiler), each change checked against the regression suite.

Sources
- Choi, Y. & Okos, M. R. (1986). Effects of temperature and composition on the thermal properties of foods.
  In: Food Engineering and Process Applications, vol. 1, pp. 93-101. Elsevier. Coefficients as tabulated in
  Singh, R. P. & Heldman, D. R., Introduction to Food Engineering (heat capacity and density by component).
- Norrish, R. S. (1966). An equation for the activity coefficients and equilibrium relative humidities of water
  in confectionery syrups. J. Food Technol. 1, 25-39; mixture rule of Chirife, Ferro Fontán & Benmergui (1980),
  J. Food Technol. 15, 59-70.
- Lower heating value on an as-received basis: the same algebra as units.thermal_ptar.BiomassBoiler
  (latent heat of water 2.442 MJ/kg at 25 °C, 9 kg water per kg hydrogen).
"""
import math
from typing import Dict, Optional

# ----------------------------------------------------------------------------- Choi & Okos (1986)
# heat capacity [kJ/(kg K)] = a + b T + c T^2 ; density [kg/m3] = a + b T + c T^2 ; T in °C (-40 to 150 °C)
_CP = {
    "agua": (4.1762, -9.0864e-5, 5.4731e-6),
    "proteina": (2.0082, 1.2089e-3, -1.3129e-6),
    "grasa": (1.9842, 1.4733e-3, -4.8008e-6),
    "carbohidrato": (1.5488, 1.9625e-3, -5.9399e-6),
    "fibra": (1.8459, 1.8306e-3, -4.6509e-6),
    "ceniza": (1.0926, 1.8896e-3, -3.6817e-6),
}
_RHO = {
    "agua": (997.18, 3.1439e-3, -3.7574e-3),
    "proteina": (1329.9, -0.5184, 0.0),
    "grasa": (925.59, -0.41757, 0.0),
    "carbohidrato": (1599.1, -0.31046, 0.0),
    "fibra": (1311.5, -0.36589, 0.0),
    "ceniza": (2423.8, -0.28063, 0.0),
}

# component of the pineapple package -> Choi-Okos class (components not listed use their own constant properties)
CLASE_CHOI_OKOS = {
    "Water": "agua",
    "Sucrose": "carbohidrato", "Glucose": "carbohidrato", "Fructose": "carbohidrato", "Pectin_HMW": "carbohidrato",
    "Cellulose": "fibra",
    "Bromelain": "proteina", "Biomass": "proteina",
    "Ash": "ceniza",
}

# Norrish constants K (dimensionless) for the solutes of pineapple juice
K_NORRISH = {"Sucrose": 6.47, "Glucose": 2.25, "Fructose": 2.25}

# components counted as refractometric soluble solids (°Brix approximation: mass % of dissolved solids)
SOLUTOS_SOLUBLES = ("Sucrose", "Glucose", "Fructose", "Ash", "Bromelain", "Pectin_HMW")

CALOR_LATENTE_AGUA_MJ_KG = 2.442   # at 25 °C


def _poly(c, t):
    a, b, d = c
    return a + b * t + d * t * t


def cp_clase(clase: str, temp_c: float) -> float:
    """Heat capacity of one Choi-Okos class [kJ/(kg K)]."""
    return _poly(_CP[clase], temp_c)


def densidad_clase(clase: str, temp_c: float) -> float:
    """Density of one Choi-Okos class [kg/m3]."""
    return _poly(_RHO[clase], temp_c)


def _fracciones(masas: Dict[str, float], incluir=None) -> Dict[str, float]:
    m = {k: v for k, v in masas.items() if v > 0 and (incluir is None or k in incluir)}
    tot = sum(m.values())
    return {k: v / tot for k, v in m.items()} if tot > 0 else {}


def cp_mezcla(masas: Dict[str, float], temp_c: float, paquete=None) -> float:
    """Heat capacity of a condensed mixture [kJ/(kg K)]: mass-weighted Choi-Okos values.

    masas: {component: kg}. Components without a Choi-Okos class (ethanol, acetic acid) use the constant cp of
    the component package; gases are left out.
    """
    gases = set(paquete.gases()) if paquete is not None else {"CO2", "O2", "N2"}
    x = _fracciones({k: v for k, v in masas.items() if k not in gases})
    cp = 0.0
    for comp, xi in x.items():
        clase = CLASE_CHOI_OKOS.get(comp)
        if clase is not None:
            cp += xi * cp_clase(clase, temp_c)
        elif paquete is not None:
            cp += xi * paquete.get(comp).cp_kj_kg_k
        else:
            raise KeyError(f"No property data for '{comp}': pass the component package")
    return cp


def densidad_mezcla(masas: Dict[str, float], temp_c: float, paquete=None) -> float:
    """Density of a condensed mixture [kg/m3]: ideal mixing of Choi-Okos specific volumes (1/rho = sum x_i/rho_i)."""
    gases = set(paquete.gases()) if paquete is not None else {"CO2", "O2", "N2"}
    x = _fracciones({k: v for k, v in masas.items() if k not in gases})
    vol = 0.0
    for comp, xi in x.items():
        clase = CLASE_CHOI_OKOS.get(comp)
        if clase is not None:
            rho = densidad_clase(clase, temp_c)
        elif paquete is not None:
            rho = paquete.get(comp).density_kg_m3
        else:
            raise KeyError(f"No property data for '{comp}': pass the component package")
        vol += xi / rho
    return 1.0 / vol if vol > 0 else float("nan")


def cp_por_humedad(humedad: float, temp_c: float = 25.0, clase_seca: str = "carbohidrato") -> float:
    """Heat capacity of a moist solid with wet-basis moisture `humedad` (0..1) and a dry matter of one class."""
    if not 0.0 <= humedad <= 1.0:
        raise ValueError(f"moisture must be in [0, 1], got {humedad}")
    return humedad * cp_clase("agua", temp_c) + (1.0 - humedad) * cp_clase(clase_seca, temp_c)


def brix(masas: Dict[str, float], paquete=None) -> float:
    """Soluble solids in mass % of the liquid phase (refractometric °Brix approximation)."""
    liquidos = paquete.liquids() if paquete is not None else None
    liq = sum(v for k, v in masas.items() if liquidos is None or k in liquidos)
    if liq <= 0:
        return 0.0
    return 100.0 * sum(masas.get(k, 0.0) for k in SOLUTOS_SOLUBLES) / liq


def densidad_jugo_brix(brix_pct: float, temp_c: float = 20.0) -> float:
    """Density of a sugar juice from its °Brix [kg/m3], treating the soluble solids as carbohydrate (Choi-Okos)."""
    if not 0.0 <= brix_pct < 100.0:
        raise ValueError(f"°Brix must be in [0, 100), got {brix_pct}")
    xs = brix_pct / 100.0
    return 1.0 / ((1.0 - xs) / densidad_clase("agua", temp_c) + xs / densidad_clase("carbohidrato", temp_c))


def actividad_agua(masas: Dict[str, float], paquete=None) -> float:
    """Water activity of a sugar solution by the Norrish equation, a_w = x_w exp(-(sum sqrt(K_i) x_i)^2).

    Mole fractions are taken over water and the Norrish solutes only (sucrose, glucose, fructose); other solutes
    are neglected. Valid for liquid juices and syrups, not for solids.
    """
    mw = {"Water": 18.0152, "Sucrose": 342.2965, "Glucose": 180.1559, "Fructose": 180.1559}
    if paquete is not None:
        mw = {k: paquete.get(k).mw for k in mw}
    n = {k: masas.get(k, 0.0) / mw[k] for k in mw}
    tot = sum(n.values())
    if tot <= 0 or n["Water"] <= 0:
        return 0.0
    xw = n["Water"] / tot
    s = sum(math.sqrt(K_NORRISH[k]) * n[k] / tot for k in K_NORRISH)
    return xw * math.exp(-s * s)


def pci_humedo(pcs_seco_mj_kg: float, humedad: float, hidrogeno_seco: float = 0.06) -> float:
    """Lower heating value as received [MJ/kg wet] from the dry higher heating value, wet-basis moisture and the
    hydrogen mass fraction of the dry matter (same algebra as BiomassBoiler with use_rigorous_lhv=True)."""
    pci_seco = pcs_seco_mj_kg - CALOR_LATENTE_AGUA_MJ_KG * (9.0 * hidrogeno_seco)
    return (1.0 - humedad) * pci_seco - humedad * CALOR_LATENTE_AGUA_MJ_KG
