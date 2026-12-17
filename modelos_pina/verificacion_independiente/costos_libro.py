"""Textbook purchased-equipment cost correlations, written out with their sources.

Coefficients transcribed from the textbooks' tables (cross-checked against the open data set of
openpytea 3.2.3, data/cost_correlations.csv, which reproduces them):
  Towler & Sinnott, Chemical Engineering Design, Table 7.2 (US Gulf Coast, January 2010, CEPCI 532.9):
      C = a + b S^n, carbon steel unless stated; 304 stainless steel factor 1.3 (Table 7.4)
  Turton et al., Analysis, Synthesis and Design of Chemical Processes, Table A.1 (CEPCI 397, 2001):
      log10 C = K1 + K2 log10 S + K3 (log10 S)^2, carbon steel
  Seider et al., Product and Process Design Principles, Table 16.32 (CE 567, 2013):
      C = b S^n or ln C = K1 + K2 ln S + K3 (ln S)^2, material as stated
A correlation is used inside its stated size range only. Below the range, the value at the lower bound is
scaled down with the six-tenths rule and flagged as extrapolated.
"""
import math

CEPCI = dict(towler=532.9, turton=397.0, seider=567.0)
CEPCI_OBJ = 800.0               # thesis cost basis (2024 USD, CEPCI 800)
F_SS304 = 1.3                   # Towler & Sinnott Table 7.4, 304 stainless steel
TRM = 4150.0                    # COP/USD (registry)
IPP = 182.84 / 172.0            # thesis convention: Colombian producer price index, 2024 USD -> 2026 COP

LBH_POR_KGH = 2.20462
FT2_POR_M2 = 10.7639
HP_POR_KW = 1.34102
BTUH_POR_KW = 3412.14
TON_CORTA_POR_T = 1.10231

# key: (book, form, coefficients, S range, unit, apply the 304 stainless steel factor?)
CORR = {
    "tanque_techo_conico_towler": ("towler", "lin", (58000, 1600, 0.7), (10, 4000), "m3", True),
    "tanque_api_turton": ("turton", "log", (4.8509, -0.3973, 0.1445), (90, 30000), "m3", True),
    "recipiente_vertical_turton": ("turton", "log", (3.4974, 0.4485, 0.1074), (0.3, 520), "m3", True),
    "reactor_camisa_agitado_towler": ("towler", "lin", (61500, 32500, 0.8), (0.5, 100), "m3", True),
    "reactor_camisa_agitado_turton": ("turton", "log", (4.1052, 0.5320, -0.0005), (0.1, 35), "m3", True),
    "refrigerador_paquete_towler": ("towler", "lin", (24000, 3500, 0.9), (50, 1500), "kW", False),
    "prensa_tornillo_seider": ("seider", "ln", (11.0991, -0.3580, 0.05853), (150, 12000), "lb/h", False),
    "molino_martillos_seider": ("seider", "lin", (0, 4310, 0.78), (2, 200), "ton/h", True),
    "secador_rotatorio_towler": ("towler", "lin", (15000, 10500, 0.9), (11, 180), "m2", True),
    "secador_aspersion_seider": ("seider", "ln", (8.5133, 0.9847, -0.0561), (30, 3000), "lb/h", False),
    "caldera_vapor_seider": ("seider", "lin", (0, 0.416, 0.77), (5e5, 7e7), "Btu/h", False),
    "centrifuga_discos_towler": ("towler", "lin", (57000, 480000, 0.7), (0.26, 0.49), "m", True),
    "secador_rotatorio_seider": ("seider", "ln", (10.522, 0.1003, 0.04303), (200, 3000), "ft2", False),
}


def usd_libro(key, S):
    book, form, k, (lo, hi), unit, cs = CORR[key]
    extrap = S < lo
    S_eval = max(S, lo)
    if form == "lin":
        c = k[0] + k[1] * S_eval ** k[2]
    elif form == "log":
        L = math.log10(S_eval)
        c = 10 ** (k[0] + k[1] * L + k[2] * L * L)
    else:
        L = math.log(S_eval)
        c = math.exp(k[0] + k[1] * L + k[2] * L * L)
    if extrap:
        c *= (S / lo) ** 0.6
    if cs:
        c *= F_SS304               # carbon-steel correlation, food-contact unit built in 304 stainless steel
    return c, book, extrap, S > hi


def mm_cop(key, S, qty=1):
    """Purchased cost in MM COP 2026 (thesis currency basis)."""
    c, book, extrap, above = usd_libro(key, S)
    return qty * c * CEPCI_OBJ / CEPCI[book] * TRM * IPP / 1e6, extrap, above
