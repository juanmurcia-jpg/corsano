"""
Suite Automatizada de Pruebas Unitarias — biopro_sim v6.4 (Cierres Revisor 2)
Compatible con `python -m unittest discover -s tests -v` y `pytest -v`.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG_ROOT = os.path.dirname(ROOT)          # modelos_pina/, where biopro_sim lives since v7
for _p in (ROOT, PKG_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from biopro_sim.optimizacion.milp_optimizer import SynthesisParams, solve_superstructure_milp
from biopro_sim.optimizacion.pyomo_mirror import verify_pyomo_milp_spec_parity


class TestBioproSimV64Reviewer2Closures(unittest.TestCase):
    def test_01_handshake_v53_and_v62_zero_regression(self):
        fixed_v53 = {"y_2w": 1, "y_2a": 1, "y_2b": 0, "y_3a": 1, "y_3_der": 0, "y_3e": 1, "y_4a": 1, "y_5a": 1, "y_5b": 0, "y_5d": 0}
        s53_l = solve_superstructure_milp(SynthesisParams(fiscal_regime="ley_1816", allow_i5b_pinch=False, variable_payroll=False, fixed_binaries=fixed_v53))
        s62_l = solve_superstructure_milp(SynthesisParams(fiscal_regime="ley_1816", stage2_calibrated=True, variable_payroll=False))
        s62_d = solve_superstructure_milp(SynthesisParams(fiscal_regime="decreto_1474", stage2_calibrated=True, variable_payroll=False))
        self.assertAlmostEqual(s53_l.npv_10yr_exact_mm, 18404.7, delta=1.0)
        self.assertAlmostEqual(s62_l.npv_10yr_exact_mm, 28715.2, delta=0.5)
        self.assertAlmostEqual(s62_d.npv_10yr_exact_mm, 8484.9, delta=0.5)

    def test_02_i3f_glaze_acidity_and_sugar_balance_closure(self):
        p = SynthesisParams(allow_i3f_glaze=True, market_cap_3f=0.30)
        s = solve_superstructure_milp(p)
        self.assertEqual(s.selected_binaries["y_3f"], 1)
        # Final AcOH concentration = 5.0% / glaze_vol_yield must be >= 4.0% w/v
        acoh_final = 5.0 / p.glaze_vol_yield
        self.assertGreaterEqual(acoh_final, 4.0 - 1e-9)
        # External sugar mass explicitly accounted for (~203.3 t/yr at 30% cap)
        self.assertGreater(s.reagents_qty["I3f_Azucar_Externo_Glaseado_t"], 180.0)
        # Exact proportional cap V_3f_base <= 0.30 * V_vin_tot
        self.assertLessEqual(s.flows_t_yr["V_3f_base"], 0.30 * s.flows_t_yr["V_vin_tot"] + 1e-6)

    def test_03_i2e_ethanol_distillate_accounted_and_aseptic_capex(self):
        p = SynthesisParams(fiscal_regime="decreto_1474", allow_i2e_dealc=True, market_cap_2e=0.30)
        s = solve_superstructure_milp(p)
        self.assertEqual(s.selected_binaries["y_2e"], 1)
        # 30% of 2,765.7 t_pulp * 41.9 kg/t = 34.76 t/yr pure EtOH explicitly tracked!
        self.assertAlmostEqual(s.product_volumes_m3["W1_Destilado_EtOH_puro_t"], 34.765, delta=0.1)

    def test_04_i3g_logical_coupling_and_fiber_mass_deduction(self):
        # Force I4c (silage, y_4a=0): I3g MUST be forced to 0 by y_3g <= y_4a!
        s_no_flour = solve_superstructure_milp(SynthesisParams(allow_i3g_gourmet_vin=True, allow_i4c_silage=True, fixed_binaries={"y_4a": 0, "y_4c": 1}))
        self.assertEqual(s_no_flour.selected_binaries["y_3g"], 0)
        # Normal case: fiber used in I3g deducted from marketable flour
        s_ok = solve_superstructure_milp(SynthesisParams(allow_i3g_gourmet_vin=True, market_cap_3g=0.30))
        self.assertEqual(s_ok.selected_binaries["y_3g"], 1)
        gross_flour = s_ok.flows_t_yr["F_4a"] * 0.31510
        divert_flour = s_ok.reagents_qty["I3g_Fibra_I4a_Fortificacion_t"]
        self.assertAlmostEqual(s_ok.product_volumes_m3["Harina_Fibra_Neta_t"], gross_flour - divert_flour, delta=1e-4)

    def test_05_variable_payroll_and_multiscale_pwl_accuracy(self):
        spec = dict(allow_i2e_dealc=True, allow_i2f_lthermo=True, allow_i3f_glaze=True, allow_i3g_gourmet_vin=True, variable_payroll=True)
        s_bib = solve_superstructure_milp(SynthesisParams(fiscal_regime="decreto_1474", variable_payroll=True))
        s_v64 = solve_superstructure_milp(SynthesisParams(fiscal_regime="ley_1816", **spec))
        self.assertEqual(s_bib.direct_jobs, 20)
        self.assertEqual(s_v64.direct_jobs, 28)
        for ft in (1276.5, 6146.0, 10000.0):
            sm = solve_superstructure_milp(SynthesisParams(fruit_t_yr=ft, fiscal_regime="ley_1816", **spec))
            self.assertLess(abs(sm.pwl_capex_error_pct), 0.60)

    def test_06_pyomo_mirror_zero_pct_algebraic_parity(self):
        for reg_f in ("ley_1816", "decreto_1474"):
            prm = SynthesisParams(fiscal_regime=reg_f, allow_i2e_dealc=True, allow_i2f_lthermo=True, allow_i3f_glaze=True, allow_i3g_gourmet_vin=True)
            _, _, rel_err = verify_pyomo_milp_spec_parity(prm)
            self.assertLess(rel_err, 1e-4)

    def test_07_step3_des_specialties_and_i2f_thermal_audit(self):
        from biopro_sim.operacion import DispatchConfig, run_des_peak_month
        from biopro_sim.fenomenos import solve_i2f_17c_thermal_audit
        ia = solve_i2f_17c_thermal_audit()
        self.assertGreater(ia["duration_h"], 40.0)
        self.assertGreater(ia["nf_moresi_full_pulp"], 4.0)
        cfg = DispatchConfig(
            cip_skids=1, enable_load_shedding=True, stagger_s3_delay_h=5.2, defer_ptar_offpeak=True,
            extraordinary_holiday_shift=True, bypass_bromelain=True, p404_resized_8m3=True,
            boiler_enabled=False, enable_v64_specialties=True, defer_specialties_offpeak=True, seed=2026
        )
        res = run_des_peak_month(cfg, total_fruit_may_t=640.0, horizon_days=30, warmup_days=7)
        self.assertGreater(res.w1_dealc_m3, 45.0)
        self.assertGreater(res.v1_glaze_m3, 40.0)
        self.assertGreater(res.v23_oak_m3, 30.0)
        self.assertGreater(res.oak_battery_peak_m3 / 0.80, 42.0)  # Exceeds 38.3 m3 annual avg!
        self.assertGreater(res.peak_cooling_kw, 115.0)            # Exceeds 95 kW_th v6.2 chiller!

    def test_08_option_b_carrageenan_bromelain_and_pyomo_parity(self):
        # Escala B (3 t/h): Campos 2019 BASE (3.0 kg/t_cc @ 300k COP/kg) activates I3c_Carr+SD with 0.00% Pyomo parity!
        kw_b = dict(
            fiscal_regime="ley_1816", allow_i2e_dealc=True, allow_i2f_lthermo=True,
            allow_i3f_glaze=True, allow_i3g_gourmet_vin=True, allow_i3c_carr=True,
            bromelain_3a_yield_kg_tcc=0.65, bromelain_active_price_cop_kg=720000.0,
            carr_bromelain_yield_kg_tcc=3.00, carr_bromelain_price_cop_kg=300000.0,
            variable_payroll=True,
        )
        s_3 = solve_superstructure_milp(SynthesisParams(fruit_t_yr=6146.0, **kw_b))
        self.assertEqual(s_3.selected_binaries["y_3a"], 0)
        self.assertEqual(s_3.selected_binaries["y_3c_carr_sd"], 1)
        self.assertEqual(s_3.selected_binaries["y_3c_carr_lyo"], 0)
        _, _, rel_err = verify_pyomo_milp_spec_parity(SynthesisParams(fruit_t_yr=6146.0, **kw_b))
        self.assertLess(rel_err, 1e-4)

        # Conservative Kjeldahl pure protein (1.32 kg/t_cc @ 300k) keeps I3_der optimal at Escala B!
        kw_k = dict(kw_b, carr_bromelain_yield_kg_tcc=1.32)
        s_k = solve_superstructure_milp(SynthesisParams(fruit_t_yr=6146.0, **kw_k))
        self.assertEqual(s_k.selected_binaries["y_3_der"], 1)

        # Regional scale (10 t/h = 20,487 t/yr): crosses over from Carr+SD to Carr+Lyo + activates I5b Pinch!
        s_10 = solve_superstructure_milp(SynthesisParams(fruit_t_yr=10.0 * (6146.0 / 3.0), **kw_b))
        self.assertEqual(s_10.selected_binaries["y_3c_carr_lyo"], 1)
        self.assertEqual(s_10.selected_binaries["y_5b"], 1)

    def test_09_multiscale_sweep_up_to_500tph_with_numbering_up(self):
        h_eff = 6146.0 / 3.0
        for tph in (20.0, 50.0, 100.0, 500.0):
            prm = SynthesisParams(
                fruit_t_yr=tph * h_eff, fiscal_regime="ley_1816",
                allow_i2e_dealc=True, allow_i2f_lthermo=True, allow_i3f_glaze=True, allow_i3g_gourmet_vin=True,
                allow_i3c_carr=True, allow_i5b_pinch=True, numbering_up_cap_tph=20.0, variable_payroll=True,
            )
            sol = solve_superstructure_milp(prm)
            self.assertEqual(sol.status, "OPTIMAL")
            self.assertEqual(sol.selected_binaries["y_5b"], 1)
            self.assertEqual(sol.selected_binaries["y_3a"], 0)
            self.assertEqual(sol.selected_binaries["y_3c_carr_lyo"], 1)
            _, _, err = verify_pyomo_milp_spec_parity(prm)
            self.assertLess(err, 1e-4)


if __name__ == "__main__":
    unittest.main()
