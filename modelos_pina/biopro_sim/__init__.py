"""biopro_sim v7: layered process model of the Bajo Atrato pineapple biorefinery.

The package follows the layer order of BioSTEAM without depending on it, and adds the layers BioSTEAM lacks.
Each layer imports only the layers below it:

    registro       parameter registry (datos/parametros.csv) and the design basis of the Corsano-type models
    termo          components and property models (density, heat capacity, water activity, heating value)
    corrientes     streams (per batch and per hour) and stoichiometric reactions
    fenomenos      kinetic and transport models behind the Fenomeno contract
    unidades       unit procedures behind the Unidad contract (run, _design, _cost, receta, huella)
    operacion      discrete-event simulation of the peak month, batch scheduler, seasonal programme
    evaluacion     the Burk TEA engine and the Colombian fiscal rules; evaluation/ keeps Heinzle LCA and pinch
    sistema        configuration, plant areas and the system simulated by the MILP v15 (design fixed)
    cad            plant-layout specification, 2D plan, footprints and layout metrics
    incertidumbre  uncertainty model (LHS, PERT, rank correlation) and identifiability audits
    optimizacion   free-design MILP v15 on a configuration, and the v6.4 synthesis MILP
    informes       one command to regenerate the v15 thesis figures

The migration plan and the regression suite that every phase must pass are in tests/test_regresion_caso_base.py.
"""
__version__ = "7.0.0"
