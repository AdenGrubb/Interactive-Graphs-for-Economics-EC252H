import math
import pathlib
import types
import unittest


PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE_FILE = PROJECT_ROOT / "islm_adas.py"


def load_model_namespace():
    source = SOURCE_FILE.read_text(encoding="utf-8", errors="replace")
    prefix, separator, _ = source.partition("fig = plt.figure")
    if not separator:
        raise RuntimeError("Could not isolate model section from GUI section.")

    namespace = {"__name__": "islm_adas_model_only"}
    exec(prefix, namespace)
    return types.SimpleNamespace(**namespace)


MODEL = load_model_namespace()


def scenario(**overrides):
    vals = {sid: 0.0 for sid, *_ in MODEL.SL_DEFS_ISLM}
    vals.update(overrides)
    return vals


class TestBaselineAccounting(unittest.TestCase):
    def test_baseline_is_in_joint_equilibrium(self):
        result = MODEL.compute_islm(scenario())
        self.assertAlmostEqual(result["Y_sr"], MODEL.Y0)
        self.assertAlmostEqual(result["Y_star"], MODEL.Y0)
        self.assertAlmostEqual(result["r_sr"], MODEL.r0)
        self.assertAlmostEqual(result["r_lr"], MODEL.r0)
        self.assertAlmostEqual(result["P_lr"], MODEL.P0)
        self.assertAlmostEqual(result["IS_int"], MODEL.r0)
        self.assertAlmostEqual(result["LM_int"], MODEL.r0)
        self.assertAlmostEqual(result["LM_int_lr"], MODEL.r0)
        self.assertAlmostEqual(result["AD_int"], MODEL.P0)

    def test_long_run_lm_target_clears_money_market_at_y_star(self):
        result = MODEL.compute_islm(scenario(G=14, M=-9, A=5, Pe=3))
        lm_rate_at_y_star = result["LM_int_lr"] + MODEL.slope_LM * (result["Y_star"] - MODEL.Y0)
        self.assertAlmostEqual(lm_rate_at_y_star, result["r_lr"])

    def test_long_run_price_is_ad_at_potential_output(self):
        result = MODEL.compute_islm(scenario(G=18, A=-4, M=7))
        ad_price_at_y_star = result["AD_int"] - MODEL.slope_AD * (result["Y_star"] - MODEL.Y0)
        self.assertAlmostEqual(ad_price_at_y_star, result["P_lr"])


class TestShockDirections(unittest.TestCase):
    def setUp(self):
        self.base = MODEL.compute_islm(scenario())

    def test_government_spending_shifts_is_right_and_raises_sr_output_and_rates(self):
        result = MODEL.compute_islm(scenario(G=25))
        self.assertGreater(result["IS_int"], self.base["IS_int"])
        self.assertAlmostEqual(result["LM_int"], self.base["LM_int"])
        self.assertGreater(result["Y_sr"], self.base["Y_sr"])
        self.assertGreater(result["r_sr"], self.base["r_sr"])
        self.assertAlmostEqual(result["Y_star"], self.base["Y_star"])
        self.assertGreater(result["P_lr"], self.base["P_lr"])

    def test_tax_increase_shifts_is_left_and_lowers_sr_output_and_rates(self):
        result = MODEL.compute_islm(scenario(T=25))
        self.assertLess(result["IS_int"], self.base["IS_int"])
        self.assertLess(result["Y_sr"], self.base["Y_sr"])
        self.assertLess(result["r_sr"], self.base["r_sr"])
        self.assertAlmostEqual(result["Y_star"], self.base["Y_star"])
        self.assertLess(result["P_lr"], self.base["P_lr"])

    def test_money_supply_expansion_shifts_lm_right(self):
        result = MODEL.compute_islm(scenario(M=25))
        self.assertLess(result["LM_int"], self.base["LM_int"])
        self.assertGreater(result["Y_sr"], self.base["Y_sr"])
        self.assertLess(result["r_sr"], self.base["r_sr"])
        self.assertAlmostEqual(result["Y_star"], self.base["Y_star"])
        self.assertGreater(result["P_lr"], self.base["P_lr"])
        self.assertAlmostEqual(result["LM_int_lr"], self.base["LM_int_lr"])

    def test_higher_inflation_expectations_shift_lm_right(self):
        result = MODEL.compute_islm(scenario(Pe=20))
        self.assertLess(result["LM_int"], self.base["LM_int"])
        self.assertGreater(result["Y_sr"], self.base["Y_sr"])
        self.assertLess(result["r_sr"], self.base["r_sr"])
        self.assertAlmostEqual(result["Y_star"], self.base["Y_star"])
        self.assertGreater(result["P_lr"], self.base["P_lr"])

    def test_productivity_gain_shifts_fe_and_lras_right(self):
        result = MODEL.compute_islm(scenario(A=25))
        self.assertGreater(result["Y_star"], self.base["Y_star"])
        self.assertAlmostEqual(result["Y_sr"], self.base["Y_sr"])
        self.assertLess(result["r_lr"], self.base["r_lr"])
        self.assertLess(result["P_lr"], self.base["P_lr"])
        self.assertLess(result["LM_int_lr"], self.base["LM_int_lr"])

    def test_adverse_supply_shock_shifts_fe_and_lras_left(self):
        result = MODEL.compute_islm(scenario(A=-25))
        self.assertLess(result["Y_star"], self.base["Y_star"])
        self.assertAlmostEqual(result["Y_sr"], self.base["Y_sr"])
        self.assertGreater(result["r_lr"], self.base["r_lr"])
        self.assertGreater(result["P_lr"], self.base["P_lr"])
        self.assertGreater(result["LM_int_lr"], self.base["LM_int_lr"])


class TestInternalConsistency(unittest.TestCase):
    def test_is_and_lm_cross_at_reported_short_run_equilibrium(self):
        result = MODEL.compute_islm(scenario(G=11, M=6, Pe=-4, Tl=3))
        is_rate = result["IS_int"] - MODEL.slope_IS * (result["Y_sr"] - MODEL.Y0)
        lm_rate = result["LM_int"] + MODEL.slope_LM * (result["Y_sr"] - MODEL.Y0)
        self.assertAlmostEqual(is_rate, result["r_sr"])
        self.assertAlmostEqual(lm_rate, result["r_sr"])

    def test_positive_and_negative_supply_shocks_move_potential_symmetrically(self):
        up = MODEL.compute_islm(scenario(A=10))
        down = MODEL.compute_islm(scenario(A=-10))
        self.assertAlmostEqual(up["Y_star"] - MODEL.Y0, -(down["Y_star"] - MODEL.Y0))

    def test_price_floor_is_respected_under_extreme_negative_demand(self):
        result = MODEL.compute_islm(scenario(T=30, Pe=30))
        self.assertGreaterEqual(result["P_lr"], 0.10)
        self.assertTrue(math.isfinite(result["P_lr"]))

def scenario_labor(**overrides):
    vals = {sid: 0.0 for sid, *_ in MODEL.SL_DEFS_LABOR}
    vals.update(overrides)
    return vals

class TestLaborBaselineAccounting(unittest.TestCase):
    def test_baseline_is_in_equilibrium(self):
        result = MODEL.compute_labor(scenario_labor())
        self.assertAlmostEqual(result["N_star"], MODEL.N0)
        self.assertAlmostEqual(result["W_star"], MODEL.w0)
        self.assertAlmostEqual(result["W_D_int"], MODEL.w0)
        self.assertAlmostEqual(result["W_S_int"], MODEL.w0)

class TestLaborShockDirections(unittest.TestCase):
    def setUp(self):
        self.base = MODEL.compute_labor(scenario_labor())

    def test_productivity_shifts_nd_right_and_raises_w_and_n(self):
        result = MODEL.compute_labor(scenario_labor(A_lab=25))
        self.assertGreater(result["N_star"], self.base["N_star"])
        self.assertGreater(result["W_star"], self.base["W_star"])

    def test_capital_shifts_nd_right_and_raises_w_and_n(self):
        result = MODEL.compute_labor(scenario_labor(K_lab=25))
        self.assertGreater(result["N_star"], self.base["N_star"])
        self.assertGreater(result["W_star"], self.base["W_star"])

    def test_wealth_shifts_ns_left_and_raises_w_and_lowers_n(self):
        result = MODEL.compute_labor(scenario_labor(Wealth=25))
        self.assertLess(result["N_star"], self.base["N_star"])
        self.assertGreater(result["W_star"], self.base["W_star"])

    def test_taxes_shifts_ns_left_and_raises_w_and_lowers_n(self):
        result = MODEL.compute_labor(scenario_labor(Taxes=25))
        self.assertLess(result["N_star"], self.base["N_star"])
        self.assertGreater(result["W_star"], self.base["W_star"])

    def test_pop_shifts_ns_right_and_lowers_w_and_raises_n(self):
        result = MODEL.compute_labor(scenario_labor(Pop=25))
        self.assertGreater(result["N_star"], self.base["N_star"])
        self.assertLess(result["W_star"], self.base["W_star"])

if __name__ == "__main__":
    unittest.main()
