"""biopro_sim v7: layered process model of the Bajo Atrato pineapple biorefinery.

The package follows the layer order of BioSTEAM without depending on it, and adds the layers BioSTEAM lacks.
Each layer imports only the layers below it:

    registro      parameter registry (datos/parametros.csv) and the design basis of the Corsano-type models
    termo         components and property models (density, heat capacity, water activity, heating value)
    corrientes    streams (per batch and per hour) and stoichiometric reactions
    dynamics      phenomenological models (kinetics, membranes, thermal stability)  -> fenomenos/ in phase 2
    units         SuperPro-style unit procedures                                     -> unidades/ in phase 2
    des, scheduling, evaluation, uncertainty, synthesis, io                          -> later phases

The migration plan and the regression suite that every phase must pass are in tests/test_regresion_caso_base.py.
"""
__version__ = "7.0.0.dev1"
