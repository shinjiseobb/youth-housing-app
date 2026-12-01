import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from housing_calc import (
    calculate_breakeven_rate,
    calculate_option_cost,
    classify_rir,
    compare_housing_options,
)
from data_loader import (
    get_data_status,
    get_macro_indicators,
    get_methodology_metadata,
    get_presets,
    get_regional_housing_data,
)


class TestHousingCalc(unittest.TestCase):
    def test_jeonse_basic_interest_and_rir(self):
        # 보증금 15000, 현금 3000 -> 대출 12000 (한도 12000=15000*0.8)
        # 연 4.0% -> 월 이자 = 12000 * 0.04 / 12 = 40.0만원
        # 월 소득 250만원 -> RIR = 40 / 250 * 100 = 16.0%
        res = calculate_option_cost(
            option_key="jeonse",
            option_label="전세",
            deposit=15000,
            monthly_rent=0,
            cash=3000,
            monthly_income=250,
            annual_loan_rate=4.0,
            ltv_ratio=0.8,
            loan_cap=20000,
            include_opportunity_cost=False,
        )
        self.assertTrue(res["is_feasible"])
        self.assertEqual(res["loan_amount"], 12000.0)
        self.assertEqual(res["monthly_interest"], 40.0)
        self.assertEqual(res["monthly_effective_cost"], 40.0)
        self.assertEqual(res["rir_percent"], 16.0)
        self.assertEqual(res["rir_grade"]["level"], "safe")

    def test_opportunity_cost_toggle(self):
        # 보증금 15000, 현금 3000 -> 자기자본 3000, 기회비용 3.0% -> 3000 * 0.03 / 12 = 7.5만원
        res = calculate_option_cost(
            option_key="jeonse",
            option_label="전세",
            deposit=15000,
            monthly_rent=0,
            cash=3000,
            monthly_income=250,
            annual_loan_rate=4.0,
            include_opportunity_cost=True,
            opportunity_rate=3.0,
        )
        self.assertEqual(res["own_equity"], 3000.0)
        self.assertEqual(res["monthly_opportunity_cost"], 7.5)
        self.assertEqual(res["monthly_effective_cost"], 47.5)
        self.assertEqual(res["rir_percent"], 19.0)

    def test_loan_cap_infeasible_shortfall(self):
        # 보증금 25000, 현금 2000 -> 필요대출 23000
        # LTV 80% = 20000, cap = 12000 -> 실제 대출 한도 12000 -> 부족액 11000
        res = calculate_option_cost(
            option_key="jeonse",
            option_label="전세",
            deposit=25000,
            monthly_rent=0,
            cash=2000,
            monthly_income=260,
            annual_loan_rate=1.8,
            ltv_ratio=0.8,
            loan_cap=12000,
        )
        self.assertFalse(res["is_feasible"])
        self.assertEqual(res["loan_amount"], 12000.0)
        self.assertEqual(res["shortfall"], 11000.0)

    def test_breakeven_rate_jeonse_vs_wolse(self):
        # 전세: 보증금 15000, 월세 0, 현금 3000 -> 대출 12000
        # 월세: 보증금 1000, 월세 65, 현금 3000 -> 대출 0
        # 손익분기 금리: 12000 * r / 1200 = 65 -> r = 6.5%
        spec = {
            "jeonse": {"label": "전세", "deposit": 15000, "monthly_rent": 0},
            "banjeonse": {"label": "반전세", "deposit": 7000, "monthly_rent": 35},
            "wolse": {"label": "월세", "deposit": 1000, "monthly_rent": 65},
        }
        comp = compare_housing_options(
            options_spec=spec,
            cash=3000,
            monthly_income=260,
            annual_loan_rate=3.85,
        )
        self.assertEqual(comp["breakeven"]["jeonse_vs_wolse"], 6.5)
        self.assertEqual(comp["best_option"], "jeonse")
        # 3.85%에서 전세 월 주거비 = 12000 * 0.0385 / 12 = 38.5만원
        self.assertEqual(comp["options"]["jeonse"]["monthly_effective_cost"], 38.5)
        # 금리 7.0%로 올리면 반전세(58.33만원)가 전세(70만원)·월세(65만원)보다 유리해짐
        comp_high = compare_housing_options(
            options_spec=spec,
            cash=3000,
            monthly_income=260,
            annual_loan_rate=7.0,
        )
        self.assertEqual(comp_high["best_option"], "banjeonse")

        # 금리 9.5%에서는 월세(65만원)가 가장 유리해짐
        comp_very_high = compare_housing_options(
            options_spec=spec,
            cash=3000,
            monthly_income=260,
            annual_loan_rate=9.5,
        )
        self.assertEqual(comp_very_high["best_option"], "wolse")

    def test_rir_classification(self):
        self.assertEqual(classify_rir(15.0)["level"], "safe")
        self.assertEqual(classify_rir(25.0)["level"], "moderate")
        self.assertEqual(classify_rir(35.0)["level"], "burden")
        self.assertEqual(classify_rir(None)["level"], "unknown")

    def test_data_loader_sample_mode(self):
        from unittest.mock import patch
        import data_loader

        with patch.object(data_loader, "MARKET_DATA_PATH", "/nonexistent/market_data.json"):
            status = get_data_status()
            self.assertEqual(status["mode"], "sample")
            macro = get_macro_indicators()
            self.assertIn("base_jeonse_loan_rate", macro)
            regions = get_regional_housing_data()
            self.assertGreaterEqual(len(regions), 4)
            presets = get_presets()
            self.assertGreaterEqual(len(presets), 3)
            meta = get_methodology_metadata()
            self.assertIn("sources", meta)


if __name__ == "__main__":
    unittest.main()
