"""Primary base case of the thesis, assembled from its configuration and simulated by the system layer.

Bottled wine without Bag-in-Box, Law 1816 excise with Eq. 3.34 corrected (A_core.central_no_spec in
results/v15/cifras_v15.json). The MILP v15 re-optimises the operation with the design fixed.

Usage (from modelos_pina/):  python casos/caso_base.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from biopro_sim.sistema import Configuracion, Sistema  # noqa: E402


def configuracion() -> Configuracion:
    return Configuracion.caso_guardado("central_no_spec")


def sistema() -> Sistema:
    return Sistema.desde_configuracion(configuracion())


if __name__ == "__main__":
    s = sistema()
    r = s.simular()
    print(f"{s.configuracion.nombre}: {r.estado}, brecha {100 * r.brecha:.3f} %")
    print(f"VPN {r.vpn_mm:,.1f} MM COP · TIRM {r.tirm_pct:.2f} % · FCI {r.tea['FCI_MM']:,.1f} MM COP")
    for a in s.areas:
        if a.activa:
            print(f"  {a.codigo} {a.nombre:24s} compra {a.compra_cop / 1e6:8.1f} MM COP  " +
                  ", ".join(f"{u}: {lab}" for u, lab in a.construidos.items()))
    print(f"  auxiliares fijos          compra {s.compras_auxiliares_mm():8.1f} MM COP")
    for k, v in s.servicios().items():
        if v:
            print(f"  servicio {k}: {v:,.1f}")
