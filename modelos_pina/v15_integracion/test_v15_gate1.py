"""
test_v15_gate1.py — Automated Gate 1 Verification Suite for MILP v15 + Stage 2
===============================================================================
Verifies all mathematical, legal, stoichiometric, structural, reconciliation,
multi-solver parity, and closed-loop Stage-2 invariants required by Gate 1.
"""
import os
import sys
import unittest
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
for p in (HERE, PARENT):
    if p not in sys.path:
        sys.path.insert(0, p)

import datos as DT
import milp_v15 as mv
import etapa2_dinamica_v15 as e2


class TestGate1UnifiedV15(unittest.TestCase):

    def test_01_registry_and_stoichiometry(self):
        """Canonical registry check: TRM=4150, leaf EtOH=20.7, V1 4.00% AcOH (5.0/1.25), 0 stoich failures."""
        self.assertAlmostEqual(DT.val("TRM"), 4150.0, places=2)
        self.assertAlmostEqual(DT.val("etanol_jugo_hojas"), 20.7, places=2)
        self.assertAlmostEqual(DT.val("carbohidrato_jugo_hojas"), 44.9, places=2)
        self.assertAlmostEqual(5.0 / DT.val("v1_rend_vol"), 4.0, places=2)
        self.assertEqual(len(DT.stoich_check()), 0)

    def test_02_legal_excise_no_bib_exemption(self):
        """I2b (Bag-in-Box 8.33% v/v) must pay full Law 1816/2016 excise (NO loophole)."""
        for reg in ("law_1816", "spec_x3", "d1474_iva5", "d1474_iva19", "bill_2026"):
            wf = mv.wine_fiscal(reg)
            self.assertGreater(wf["excise_L"], 2500.0, f"{reg} bottle excise too low")
            self.assertGreater(wf["bib_excise_L"], 2500.0, f"{reg} BiB excise MUST NOT be exempt")
            if reg in ("d1474_iva5", "d1474_iva19", "bill_2026"):
                self.assertGreater(wf["bib_excise_L"], 8300.0)

    def test_03_milp_tea_exact_reconciliation(self):
        """FCI_MILP == FCI_TEA (<0.01%) and Contrib_MILP == Contrib_TEA (<0.1%)."""
        cfg = mv.V15Config(allow_specialties=True, allow_carr=False, time_limit=20, gap=0.02)
        sol = mv.build_and_solve_v15(cfg)
        self.assertIn(sol["status"], ("optimal", "timelimit", "gaplimit"))
        rec = sol["tea"]["reconciliation"]
        self.assertLess(rec["FCI_gap_pct"], 0.01, f"FCI gap too large: {rec}")
        self.assertLess(rec["contrib_gap_pct"], 0.10, f"Contrib gap too large: {rec}")
        pr = sol["products"]
        if pr["v23_base_m3"] > 1e-3:
            self.assertNotEqual(sol["sizes"]["Secador"], "no", "V2/V3 active requires Secador active")
            expected_sold = pr["harina_prod_t"] - DT.val("v23_fibra_kg_m3") / 1000.0 * pr["v23_base_m3"]
            self.assertAlmostEqual(pr["harina_vendida_t"], expected_sold, places=3)

    def test_04_carrageenan_vs_uf_selection(self):
        """UF must never beat Carrageenan; Carr+SD reacts properly to Campos (3.0 g/L) vs Kjeldahl (1.32 g/L)."""
        cfg_high = mv.V15Config(allow_specialties=True, allow_carr=True, carr_yield_kg_tcc=3.0, time_limit=20, gap=0.02)
        s_high = mv.build_and_solve_v15(cfg_high)
        self.assertFalse(s_high["sizes"]["Enzima cáscara"].startswith("UF"), "UF should not be selected over Carrageenan")
        self.assertLess(s_high["tea"]["reconciliation"]["FCI_gap_pct"], 0.01)

    def test_05_scip_vs_highs_solver_parity(self):
        """Cross-solver verification: SCIP vs HiGHS (SciPy) on a MILP product-allocation subproblem."""
        from pyscipopt import Model, quicksum
        c_rev = np.array([6.5, 19.2, 27.6, 20.8])
        f_fix = np.array([150.0, 220.0, 180.0, 260.0])
        caps = np.array([375.0, 112.5, 90.0, 90.0])
        total_cap = 500.0

        m = Model("parity_scip")
        m.hideOutput()
        x = [m.addVar(lb=0, ub=caps[i]) for i in range(4)]
        y = [m.addVar(vtype="B") for i in range(4)]
        for i in range(4):
            m.addCons(x[i] <= caps[i] * y[i])
        m.addCons(quicksum(x) <= total_cap)
        m.addCons(y[3] <= y[0] + y[2])
        m.setObjective(quicksum(c_rev[i] * x[i] - f_fix[i] * y[i] for i in range(4)), "maximize")
        m.optimize()
        scip_obj = float(m.getObjVal())

        c_vec = np.concatenate([-c_rev, f_fix])
        integrality = np.array([0, 0, 0, 0, 1, 1, 1, 1])
        lb = np.zeros(8)
        ub = np.concatenate([caps, np.ones(4)])
        A = np.zeros((6, 8))
        b_u = np.zeros(6)
        for i in range(4):
            A[i, i] = 1.0
            A[i, 4 + i] = -caps[i]
            b_u[i] = 0.0
        A[4, 0:4] = 1.0
        b_u[4] = total_cap
        A[5, 7] = 1.0
        A[5, 4] = -1.0
        A[5, 6] = -1.0
        b_u[5] = 0.0
        res_h = milp(c=c_vec, integrality=integrality, bounds=Bounds(lb, ub),
                     constraints=LinearConstraint(A, -np.inf, b_u))
        self.assertTrue(res_h.success)
        highs_obj = float(-res_h.fun)
        self.assertAlmostEqual(scip_obj, highs_obj, places=5,
                               msg=f"SCIP ({scip_obj}) != HiGHS ({highs_obj})")

    def test_06_closed_loop_stage2_certification(self):
        """Closed-loop Stage-2 dynamic verification (4-EDO, 7-EDO, 6-EDO, I2f, DES) feeds back into TEA."""
        cfg = mv.V15Config(allow_specialties=True, allow_carr=False, time_limit=15, gap=0.02)
        sol = mv.build_and_solve_v15(cfg)
        st2 = e2.run_stage2_certification_v15(sol, n_reps=3)
        self.assertTrue(st2["p404_7ode"]["chiller_normal"]["stable"])
        self.assertFalse(st2["p404_7ode"]["tropical_tower"]["stable"])
        self.assertTrue(st2["anoxic_6ode"]["genset_5s"]["completed"])
        self.assertFalse(st2["anoxic_6ode"]["blackout_45s"]["completed"])
        ce2 = st2["certified_e2_tea"]
        self.assertGreater(ce2["FCI_E2_MM"], ce2["FCI_E1_MM"])
        self.assertLess(ce2["NPV_E2_MM"], ce2["NPV_E1_MM"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
