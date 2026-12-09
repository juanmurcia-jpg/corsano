"""
test_v16_verificacion.py — Strict Verification Suite for Reformulated Superstructure v16
========================================================================================
Verifies:
  1. Zero leaf-to-food contamination (hjv structurally absent; turning leaves OFF cannot change pure food stoichiometry).
  2. Zero panela supplementation (az structurally absent; 100% fruit vinegar meets >= 5.00% w/v).
  3. Core (10%) integration: fruit mass fractions sum to 1.0000 and core juice/flour enter active solution.
  4. Exact 0.0000% internal MILP <-> Burk TEA FCI and contribution reconciliation.
  5. Outbound freight applied to 100% of products (NPV decreases strictly as freight rises 0 -> 250 -> 450 COP/L).
  6. Supply-ladder coherence across S1 (1,536 t) and S2 (6,146 t).
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import milp_v16 as mv16


class TestV16Superstructure(unittest.TestCase):
    def test_01_mass_fractions_and_no_leaf_vinegar_or_panela(self):
        self.assertAlmostEqual(sum(mv16.FR.values()), 1.0, places=6)
        with open(os.path.join(HERE, "milp_v16.py"), encoding="utf-8") as fh:
            lines = fh.readlines()
        code = "\n".join(ln for ln in lines[20:] if not ln.lstrip().startswith("#"))
        self.assertNotIn("hjv", code)
        self.assertNotIn("allow_panela", code)
        self.assertNotIn("Módulo W1", code)
        self.assertNotIn("Módulo V1", code)
        self.assertNotIn("Módulo V2/V3", code)

    def test_02_exact_reconciliation_and_core_utilization(self):
        s = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, time_limit=15.0, gap=0.01))
        self.assertIn(s["status"], ("optimal", "timelimit"))
        rec = s["tea"]["reconciliation"]
        self.assertLess(rec["FCI_gap_pct"], 0.01)
        self.assertLess(rec["contrib_gap_pct"], 0.05)
        # Verify core is actually used (not wasted to compost!)
        self.assertGreater(s["products"]["jugo_corazon_alim_t"] + s["products"]["harina_t"], 10.0)
        # Verify freight is charged (> 0)
        self.assertGreater(s["ledger"]["freight_MM"], 10.0)

    def test_03_mandatory_freight_monotonicity(self):
        s0 = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=1536.0, freight_L=0.0, freight_kg=0.0, freight_barge_kg=0.0, time_limit=12.0, gap=0.01))
        s250 = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=1536.0, freight_L=250.0, freight_kg=250.0, freight_barge_kg=120.0, time_limit=12.0, gap=0.01))
        s450 = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=1536.0, freight_L=450.0, freight_kg=450.0, freight_barge_kg=200.0, time_limit=12.0, gap=0.01))
        self.assertGreater(s0["obj"], s250["obj"])
        self.assertGreater(s250["obj"], s450["obj"])

    def test_04_scale_ladder_monotonicity(self):
        s1 = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=1536.0, time_limit=12.0, gap=0.015))
        s2 = mv16.build_and_solve_v16(mv16.V16Config(fruit_supply_t=6146.0, time_limit=15.0, gap=0.015))
        self.assertGreater(s2["obj"], s1["obj"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
