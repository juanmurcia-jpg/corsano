"""Colombian layer of the TEA: wine excise and VAT (Law 1816 and the alternative regimes), company size and income
tax by year (ZOMAC, Law 1819 of 2016, art. 237), on top of the Burk engine in tea.py.

fiscal_vino() and REGIMENES_FISCALES were wine_fiscal() and FISCAL_REGIMES in v15_integracion/milp_v15.py;
tamano_empresa() and tarifas_renta() were size_class() and zomac_rates() in tea_dimensionado.py. Those modules now
import them from here, under their old names, so there is one copy of each rule.
"""
from typing import List, Optional

from ..registro import val
from .tea import COMMON, TEA

# Fiscal regimes (verified chronology: Law 1816, Auto 082/2026, Ruling C-079/2026, DIAN Oficio 4031/2026, 2026 Bill)
REGIMENES_FISCALES = {
    "law_1816":     dict(label="Current (Law 1816/2016; 2026 rate)",        e=243.0, av=0.20, iva=0.05),
    "spec_x3":      dict(label="Specific component tripled (729; 20%; 5%)", e=729.0, av=0.20, iva=0.05),
    "d1474_iva5":   dict(label="Decree 1474/2025 rates, 5% VAT",            e=750.0, av=0.30, iva=0.05),
    "d1474_iva19":  dict(label="Decree 1474/2025 rates, 19% VAT",           e=750.0, av=0.30, iva=0.19),
    "bill_2026":    dict(label="2026 fiscal-rescue bill (750; 35%; 19%)",   e=750.0, av=0.35, iva=0.19),
}


def fiscal_vino(regime: str = "law_1816", pvp: float = 16000.0, dist_margin: float = 0.35, pack_bot: float = 2400.0) -> dict:
    """Departmental excise + VAT for 750 mL wine (8.3% v/v) AND equivalent per-liter rate for BiB (NO exemption!).

    Law 1816/2016 art. 19 sets the ad valorem base as the retail price per 750 cc "sin incluir el impuesto al consumo"
    (and art. 20, for wines, "sin incluir los impuestos"), so the base excludes VAT AND the excise itself:
        T = e*g + a*(PVP/(1+iva) - T)   =>   T = (e*g + a*PVP/(1+iva)) / (1 + a)        (thesis Eq. 2.6 = Eq. 3.34)
    Until DANE certifies a price for pineapple wine, the plant's own retail price PVP [S] stands in for it.
    (Corrected 2026-12: the earlier code taxed a*PVP/(1+iva), i.e. it left the excise inside its own base.)
    """
    reg = REGIMENES_FISCALES[regime]
    deg = val("grado_vino")        # 8.3% v/v
    pvp_no_iva = pvp / (1.0 + reg["iva"])
    excise_bot = (reg["e"] * deg + reg["av"] * pvp_no_iva) / (1.0 + reg["av"])
    factory_bot = pvp_no_iva / (1.0 + dist_margin)
    net_bot = factory_bot - excise_bot - pack_bot
    return dict(
        regime=regime, label=reg["label"], pvp=pvp,
        e=reg["e"], av=reg["av"], iva=reg["iva"],
        factory_bot=factory_bot, excise_bot=excise_bot, pack_bot=pack_bot, net_bot=net_bot,
        factory_L=factory_bot / 0.75, excise_L=excise_bot / 0.75, pack_L=pack_bot / 0.75, net_L=net_bot / 0.75,
        # BiB (5 L) pays IDENTICAL departmental excise per liter (Law 1816 Art. 19-20)! Only pack drops (600 COP/L).
        bib_factory_L=(pvp_no_iva / (1.0 + dist_margin) / 0.75) * 0.85,  # 15% bulk retail discount
        bib_excise_L=excise_bot / 0.75,
        bib_pack_L=600.0,
    )


def tamano_empresa(revenue: float) -> str:
    """Company size by ordinary revenue in UVT (Decree 957 of 2019, manufacturing; check the sector)."""
    uvt = revenue / val("uvt_2026")
    return "micro o pequeña" if uvt <= val("tope_uvt_pequena") else ("mediana" if uvt <= val("tope_uvt_mediana") else "grande")


def tarifas_renta(size: str, N: Optional[int] = None, prorroga: bool = False) -> List[float]:
    """Income-tax rate by year (year 0 = construction). Law 1819 of 2016, art. 237: full rate from 2028; with start-up
    in 2030 there is no benefit. prorroga scenario: Bill 435 of 2025 (MSMEs at 25 % of the general rate until 2033) [S]."""
    N = N or COMMON["anios"]; y0 = int(val("anio_arranque")) - 1; g = val("renta_general")
    f = lambda yr: (val("zomac_mipyme_prorroga") if (prorroga and size != "grande" and yr <= 2033) else 1.0)
    return [g * f(y0 + t) for t in range(N + 1)]


class TEAColombia(TEA):
    """Burk TEA with the income tax by year that the company's size and the ZOMAC rules give."""

    def __init__(self, caso, comun=None, prorroga_zomac: bool = False):
        super().__init__(caso, comun)
        self.prorroga_zomac = prorroga_zomac

    def tamano(self) -> str:
        return tamano_empresa(TEA(self.caso, self.comun).evaluar()["revenue"])

    def evaluar(self, **ajustes):
        if "renta_years" not in ajustes and "renta_years" not in self.caso:
            ajustes["renta_years"] = tarifas_renta(self.tamano(), N=self.comun["anios"], prorroga=self.prorroga_zomac)
        return super().evaluar(**ajustes)


# old names (milp_v15, tea_dimensionado)
FISCAL_REGIMES = REGIMENES_FISCALES
wine_fiscal = fiscal_vino
size_class = tamano_empresa
zomac_rates = tarifas_renta
