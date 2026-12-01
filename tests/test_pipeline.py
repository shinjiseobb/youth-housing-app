import json
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import data_loader
from collector import parse_molit_xml
from ecos_client import fetch_ecos_rates
from preprocess import aggregate_bucket, build_market_data, clean_records


class TestMolitAndEcosPipeline(unittest.TestCase):
    def test_parse_molit_xml_english_and_korean_tags(self):
        xml_sample = """<?xml version="1.0" encoding="UTF-8"?>
        <response>
          <header><resultCode>00</resultCode><resultMsg>NORMAL SERVICE.</resultMsg></header>
          <body>
            <items>
              <item>
                <deposit>15,000</deposit>
                <monthlyRent>0</monthlyRent>
                <excluUseAr>29.5</excluUseAr>
                <umdNm>신림동</umdNm>
                <dealYear>2026</dealYear>
                <dealMonth>11</dealMonth>
              </item>
              <item>
                <보증금액>1,000</보증금액>
                <월세금액>65</월세금액>
                <전용면적>24.0</전용면적>
                <법정동>봉천동</법정동>
              </item>
            </items>
            <totalCount>2</totalCount>
          </body>
        </response>"""
        rows, total, err = parse_molit_xml(xml_sample, "officetel", "11620", "202611")
        self.assertIsNone(err)
        self.assertEqual(total, 2)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["deposit"], 15000.0)
        self.assertEqual(rows[0]["monthly_rent"], 0.0)
        self.assertEqual(rows[0]["area"], 29.5)
        self.assertEqual(rows[1]["deposit"], 1000.0)
        self.assertEqual(rows[1]["monthly_rent"], 65.0)

    def test_clean_records_and_aggregate_bucket(self):
        raw = [
            {"housing_type": "officetel", "region_code": "11620", "deposit": 15000.0, "monthly_rent": 0.0, "area": 30.0},
            {"housing_type": "officetel", "region_code": "11620", "deposit": 1000.0, "monthly_rent": 65.0, "area": 25.0},
            {"housing_type": "officetel", "region_code": "11620", "deposit": 2000.0, "monthly_rent": 55.0, "area": 28.0},
            {"housing_type": "officetel", "region_code": "11620", "deposit": 8000.0, "monthly_rent": 30.0, "area": 35.0},
            {"housing_type": "officetel", "region_code": "11620", "deposit": 10000.0, "monthly_rent": 20.0, "area": 38.0},
            # 결측/이상치/면적초과
            {"housing_type": "officetel", "region_code": "11620", "deposit": None, "monthly_rent": 50.0, "area": 25.0},
            {"housing_type": "officetel", "region_code": "11620", "deposit": -100.0, "monthly_rent": 50.0, "area": 25.0},
            {"housing_type": "officetel", "region_code": "11620", "deposit": 30000.0, "monthly_rent": 0.0, "area": 84.0},
        ]
        valid, stats = clean_records(raw, max_area=60.0)
        self.assertEqual(stats["total_valid"], 5)
        self.assertEqual(stats["removed_missing"], 1)
        self.assertEqual(stats["removed_outlier"], 1)
        self.assertEqual(stats["removed_area_over_limit"], 1)

        bucket = aggregate_bucket(valid)
        self.assertEqual(bucket["count"], 5)
        self.assertEqual(bucket["pure_jeonse_ratio_pct"], 20.0)
        self.assertEqual(bucket["wolse_ratio_pct"], 80.0)
        self.assertEqual(bucket["jeonse"]["deposit"], 15000.0)
        self.assertLess(bucket["wolse"]["deposit"], bucket["banjeonse"]["deposit"])

    def test_ecos_client_missing_key_and_mocked_success(self):
        res_missing = fetch_ecos_rates(api_key="")
        self.assertFalse(res_missing["ok"])

        def fake_get(url, timeout=10):
            mock_resp = MagicMock()
            mock_resp.raise_for_status.return_value = None
            if "StatisticItemList" in url and "121Y006" in url:
                mock_resp.json.return_value = {
                    "StatisticItemList": {"row": [{"ITEM_NAME": "전세자금대출", "ITEM_CODE": "BECBLA03052"}]}
                }
            elif "StatisticItemList" in url and "121Y002" in url:
                mock_resp.json.return_value = {
                    "StatisticItemList": {"row": [{"ITEM_NAME": "정기예금", "ITEM_CODE": "BEABAA211"}]}
                }
            elif "722Y001" in url:
                mock_resp.json.return_value = {
                    "StatisticSearch": {"row": [{"DATA_VALUE": "3.00", "TIME": "202611", "ITEM_NAME1": "기준금리"}]}
                }
            elif "121Y006" in url:
                mock_resp.json.return_value = {
                    "StatisticSearch": {"row": [{"DATA_VALUE": "3.92", "TIME": "202610", "ITEM_NAME1": "전세자금대출"}]}
                }
            else:
                mock_resp.json.return_value = {
                    "StatisticSearch": {"row": [{"DATA_VALUE": "3.15", "TIME": "202610", "ITEM_NAME1": "정기예금"}]}
                }
            return mock_resp

        with patch("ecos_client.requests.get", side_effect=fake_get):
            res = fetch_ecos_rates(api_key="TEST_ECOS_KEY_12345")
            self.assertTrue(res["ok"])
            self.assertEqual(res["rates"]["bok_base_rate"], 3.0)
            self.assertEqual(res["rates"]["base_jeonse_loan_rate"], 3.92)
            self.assertEqual(res["rates"]["opportunity_deposit_rate"], 3.15)

    def test_data_loader_verified_mode_with_market_data_json(self):
        raw = [
            {"housing_type": "officetel", "region_code": "11620", "deposit": 15000.0, "monthly_rent": 0.0, "area": 30.0},
            {"housing_type": "officetel", "region_code": "11620", "deposit": 1000.0, "monthly_rent": 65.0, "area": 25.0},
            {"housing_type": "apt", "region_code": "11620", "deposit": 22000.0, "monthly_rent": 0.0, "area": 45.0},
        ]
        market = build_market_data(
            raw_records=raw,
            regions_meta={"11620": {"region_name": "서울 관악구", "area_group": "서울 서남권"}},
            deal_ymds=["202610", "202611"],
            max_area=60.0,
            ecos_rates={"bok_base_rate": 3.0, "base_jeonse_loan_rate": 3.92, "opportunity_deposit_rate": 3.15},
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = os.path.join(tmpdir, "market_data.json")
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(market, f, ensure_ascii=False)

            with patch.object(data_loader, "MARKET_DATA_PATH", tmp_path):
                status = data_loader.get_data_status()
                self.assertEqual(status["mode"], "verified")
                self.assertIn("실데이터 연동 완료", status["badge_text"])
                self.assertEqual(status["total_valid_count"], 3)

                regs_offi = data_loader.get_regional_housing_data("officetel")
                self.assertEqual(regs_offi[0]["pure_jeonse_ratio_pct"], 50.0)
                self.assertEqual(regs_offi[0]["jeonse"]["deposit"], 15000.0)

                meta = data_loader.get_methodology_metadata()
                self.assertIn("추후 KOSIS 연동 예정", meta["limitation"])

                logs = data_loader.get_verification_logs()
                self.assertIn("KST", logs["executed_at_kst"])
                self.assertIsNotNone(logs["representative_calculation"])
                self.assertEqual(logs["representative_calculation"]["pure_jeonse_numerator"], 2)
                self.assertEqual(logs["representative_calculation"]["pure_jeonse_denominator"], 3)

    def test_api_logs_and_calculate_logs_no_secret_leak(self):
        from app import app

        client = app.test_client()
        # 미인증 차단
        self.assertEqual(client.get("/api/logs").status_code, 401)

        # 로그인 후 /api/logs 및 /api/calculate logs 확인
        client.post("/login", data={"password": "0301"})
        res_logs = client.get("/api/logs")
        self.assertEqual(res_logs.status_code, 200)
        body = res_logs.get_json()
        self.assertIn("verification_logs", body)
        self.assertNotIn("API_KEY", str(body))

        res_calc = client.post("/api/calculate", json={"region_code": "11620", "cash": 3000, "monthly_income": 260})
        self.assertEqual(res_calc.status_code, 200)
        calc_json = res_calc.get_json()
        self.assertIn("logs", calc_json)
        self.assertEqual(len(calc_json["logs"]["realtime_trace"]["steps"]), 3)


if __name__ == "__main__":
    unittest.main()
