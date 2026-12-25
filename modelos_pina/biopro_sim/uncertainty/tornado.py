from dataclasses import dataclass, replace
from typing import Dict, List, Optional
from scipy.optimize import brentq
from ..evaluation.tea import EquipmentCostItem, TEAParameters, build_escala_b_catalog, run_tea_analysis


@dataclass
class TornadoBar:
    param_key: str
    label: str
    unit: str
    low_val: float
    base_val: float
    high_val: float
    npv_at_low_mm: float
    npv_at_high_mm: float
    swing_mm: float
    provenance: str


@dataclass
class BreakEvenItem:
    label: str
    unit: str
    base_val: float
    breakeven_val: Optional[float]
    margin_safety_pct: Optional[float]
    note: str


@dataclass
class TornadoResult:
    fiscal_regime: str
    base_npv_mm: float
    bars: List[TornadoBar]
    breakevens: List[BreakEvenItem]


def _eval_tea_override(
    sim_res: Dict,
    base_params: TEAParameters,
    base_cat: List[EquipmentCostItem],
    fiscal_regime: str,
    param_key: str,
    val: float,
    wine_bottled_share: float = 1.0,
) -> float:
    if param_key == "fci_multiplier":
        cat = [replace(it, pec_mm_cop=it.pec_mm_cop * val) for it in base_cat]
        p = base_params
    else:
        cat = base_cat
        p = replace(base_params, **{param_key: val})
    return run_tea_analysis(
        sim_res, p, cat,
        scenario_name="OAT", fiscal_regime=fiscal_regime, wine_bottled_share=wine_bottled_share
    ).npv_mm_cop


def run_tornado_and_breakeven(
    sim_res: Dict,
    base_params: Optional[TEAParameters] = None,
    base_catalog: Optional[List[EquipmentCostItem]] = None,
    fiscal_regime: str = "ley_1816",
    wine_bottled_share: float = 1.0,
) -> TornadoResult:
    """
    One-at-a-time (OAT) Tornado sensitivity analysis over the 10 key economic and
    technical parameters from Appendix B of the dissertation, plus exact NPV=0
    break-even diagnostics via Brent root-finding.
    """
    p0 = base_params or TEAParameters()
    c0 = base_catalog or build_escala_b_catalog()
    base_npv = run_tea_analysis(
        sim_res, p0, c0, scenario_name="Base", fiscal_regime=fiscal_regime, wine_bottled_share=wine_bottled_share
    ).npv_mm_cop

    # (param_key, label, unit, low, base, high, tag)
    specs = [
        ("wine_pvp_bottle_cop",          "Precio PVP botella vino (750 mL)", "COP/bot",   10000.0, p0.wine_pvp_bottle_cop,          25000.0, "[S]"),
        ("bottle_pack_cop",              "Costo empaque botella vidrio",     "COP/bot",    1600.0, p0.bottle_pack_cop,               3500.0, "[S]"),
        ("fci_multiplier",               "Capital fijo instalado FCI (±30%)", "× Base",       0.70, 1.00,                              1.30, "[C/L]"),
        ("fruit_price_cop_kg",           "Costo fruta puesta en planta",     "COP/kg",      200.0, p0.fruit_price_cop_kg,             800.0, "[S]"),
        ("discount_rate",                "Tasa de descuento (WACC / TMAR)",  "fracción",     0.06, p0.discount_rate,                   0.18, "[S]"),
        ("flour_price_cop_kg",           "Precio harina de fibra dietaria",  "COP/kg",     6000.0, p0.flour_price_cop_kg,           20000.0, "[S]"),
        ("fraction_sold",                "Fracción de producción vendida",   "fracción",     0.80, p0.fraction_sold,                   1.00, "[S]"),
        ("vinegar_price_cop_l",          "Precio vinagre de piña 5% (UF-2)", "COP/L",      1500.0, p0.vinegar_price_cop_l,           4000.0, "[S]"),
        ("elec_price_cop_kwh",           "Tarifa electricidad diésel ZNI",   "COP/kWh",    1000.0, p0.elec_price_cop_kwh,            2000.0, "[S]"),
        ("bromelain_active_price_cop_kg","Precio bromelina activa eq.",      "COP/kg",   120000.0, p0.bromelain_active_price_cop_kg, 600000.0, "[S]"),
    ]

    bars: List[TornadoBar] = []
    for key, lbl, unit, lo, bv, hi, tag in specs:
        npv_lo = _eval_tea_override(sim_res, p0, c0, fiscal_regime, key, lo, wine_bottled_share)
        npv_hi = _eval_tea_override(sim_res, p0, c0, fiscal_regime, key, hi, wine_bottled_share)
        bars.append(TornadoBar(
            param_key=key, label=lbl, unit=unit,
            low_val=lo, base_val=bv, high_val=hi,
            npv_at_low_mm=npv_lo, npv_at_high_mm=npv_hi,
            swing_mm=abs(npv_hi - npv_lo), provenance=tag,
        ))
    bars.sort(key=lambda b: b.swing_mm, reverse=True)

    # Exact Break-Even Values (NPV = 0)
    be_specs = [
        ("wine_pvp_bottle_cop", "PVP mínimo botella vino (750 mL)", "COP/bot", p0.wine_pvp_bottle_cop, 5000.0, 45000.0, "higher_better"),
        ("bottle_pack_cop",     "Costo máximo empaque vidrio",      "COP/bot", p0.bottle_pack_cop,      200.0, 12000.0, "lower_better"),
        ("fruit_price_cop_kg",  "Costo máximo fruta rechazo",       "COP/kg",  p0.fruit_price_cop_kg,    50.0,  3500.0, "lower_better"),
        ("fci_multiplier",      "Sobrecosto máximo FCI",            "× Base",  1.00,                     0.10,    3.00, "lower_better"),
        ("fraction_sold",       "Fracción mínima vendida",          "fracción",p0.fraction_sold,         0.15,    1.00, "higher_better"),
        ("discount_rate",       "Tasa de descuento máxima (=TIR)",  "fracción",p0.discount_rate,         0.001,   0.80, "lower_better"),
    ]
    breakevens: List[BreakEvenItem] = []
    for key, lbl, unit, bv, a, b, sense in be_specs:
        fa = _eval_tea_override(sim_res, p0, c0, fiscal_regime, key, a, wine_bottled_share)
        fb = _eval_tea_override(sim_res, p0, c0, fiscal_regime, key, b, wine_bottled_share)
        if fa * fb <= 0:
            root = float(brentq(lambda x: _eval_tea_override(sim_res, p0, c0, fiscal_regime, key, x, wine_bottled_share), a, b, xtol=1e-4))
            if sense == "higher_better":
                margin = (bv - root) / bv * 100.0  # how much price/sales can fall
                note = f"Soporta caída de hasta {margin:+.1f}% antes de VPN=0"
            else:
                margin = (root - bv) / bv * 100.0  # how much cost can rise
                note = f"Soporta aumento de hasta {margin:+.1f}% antes de VPN=0"
            breakevens.append(BreakEvenItem(lbl, unit, bv, root, margin, note))
        else:
            breakevens.append(BreakEvenItem(lbl, unit, bv, None, None, "No cruza VPN=0 en el rango evaluado"))

    return TornadoResult(
        fiscal_regime=fiscal_regime,
        base_npv_mm=base_npv,
        bars=bars,
        breakevens=breakevens,
    )
