"""
공공 원자료(국토부 4종·ECOS·KOSIS) 및 전처리 JSON 연동을 위한 표준 데이터 어댑터.

data/processed/market_data.json 이 존재하면 자동으로 실데이터 모드로 전환되며,
없을 경우 UI/수식 테스트용 샘플 데이터를 반환한다.
"""

import json
import os
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
MARKET_DATA_PATH = os.path.join(PROCESSED_DIR, "market_data.json")
REGIONS_JSON_PATH = os.path.join(PROCESSED_DIR, "regions.json")
MACRO_JSON_PATH = os.path.join(PROCESSED_DIR, "macro.json")
METADATA_JSON_PATH = os.path.join(PROCESSED_DIR, "metadata.json")

HOUSING_TYPE_OPTIONS: List[Dict[str, str]] = [
    {"key": "all", "label": "전체 (통합)"},
    {"key": "officetel", "label": "오피스텔"},
    {"key": "rowhouse", "label": "연립다세대"},
    {"key": "detached", "label": "단독·다가구"},
    {"key": "apt", "label": "아파트"},
]


_SAMPLE_MACRO_INDICATORS: Dict[str, Any] = {
    "bok_base_rate": 3.00,
    "base_jeonse_loan_rate": 3.85,
    "policy_loan_rate": 1.80,
    "opportunity_deposit_rate": 3.00,
    "youth_median_income": 280.0,
    "income_source_note": "기본 기준값 (추후 KOSIS 연동 예정)",
    "policy_loan_cap": 12000.0,
    "general_loan_cap": 20000.0,
    "ltv_ratio": 0.80,
    "reference_period": "[샘플] 2025년 기준 임시값",
}

_SAMPLE_REGIONS: List[Dict[str, Any]] = [
    {
        "region_code": "11620",
        "region_name": "서울 관악구",
        "area_group": "서울 서남권 (대학가·청년 밀집)",
        "area_desc": "전용 25~40㎡ 소형 기준 (샘플)",
        "pure_jeonse_ratio_pct": None,
        "sample_count": None,
        "jeonse": {"label": "전세", "deposit": 15000.0, "monthly_rent": 0.0},
        "banjeonse": {"label": "반전세", "deposit": 7000.0, "monthly_rent": 35.0},
        "wolse": {"label": "월세", "deposit": 1000.0, "monthly_rent": 65.0},
    },
    {
        "region_code": "11440",
        "region_name": "서울 마포구",
        "area_group": "서울 서북권 (직주근접)",
        "area_desc": "전용 25~40㎡ 소형 기준 (샘플)",
        "pure_jeonse_ratio_pct": None,
        "sample_count": None,
        "jeonse": {"label": "전세", "deposit": 21000.0, "monthly_rent": 0.0},
        "banjeonse": {"label": "반전세", "deposit": 10000.0, "monthly_rent": 50.0},
        "wolse": {"label": "월세", "deposit": 2000.0, "monthly_rent": 85.0},
    },
    {
        "region_code": "11200",
        "region_name": "서울 성동구",
        "area_group": "서울 도심·동북권",
        "area_desc": "전용 25~40㎡ 소형 기준 (샘플)",
        "pure_jeonse_ratio_pct": None,
        "sample_count": None,
        "jeonse": {"label": "전세", "deposit": 22000.0, "monthly_rent": 0.0},
        "banjeonse": {"label": "반전세", "deposit": 10000.0, "monthly_rent": 55.0},
        "wolse": {"label": "월세", "deposit": 2000.0, "monthly_rent": 90.0},
    },
    {
        "region_code": "11680",
        "region_name": "서울 강남구",
        "area_group": "서울 동남권",
        "area_desc": "전용 25~40㎡ 소형 기준 (샘플)",
        "pure_jeonse_ratio_pct": None,
        "sample_count": None,
        "jeonse": {"label": "전세", "deposit": 27000.0, "monthly_rent": 0.0},
        "banjeonse": {"label": "반전세", "deposit": 12000.0, "monthly_rent": 75.0},
        "wolse": {"label": "월세", "deposit": 3000.0, "monthly_rent": 115.0},
    },
    {
        "region_code": "41117",
        "region_name": "경기 수원 영통구",
        "area_group": "경기 남부",
        "area_desc": "전용 25~40㎡ 소형 기준 (샘플)",
        "pure_jeonse_ratio_pct": None,
        "sample_count": None,
        "jeonse": {"label": "전세", "deposit": 13000.0, "monthly_rent": 0.0},
        "banjeonse": {"label": "반전세", "deposit": 6000.0, "monthly_rent": 30.0},
        "wolse": {"label": "월세", "deposit": 1000.0, "monthly_rent": 55.0},
    },
    {
        "region_code": "41135",
        "region_name": "경기 성남 분당구",
        "area_group": "경기 남부 (판교 생활권)",
        "area_desc": "전용 25~40㎡ 소형 기준 (샘플)",
        "pure_jeonse_ratio_pct": None,
        "sample_count": None,
        "jeonse": {"label": "전세", "deposit": 19000.0, "monthly_rent": 0.0},
        "banjeonse": {"label": "반전세", "deposit": 9000.0, "monthly_rent": 45.0},
        "wolse": {"label": "월세", "deposit": 2000.0, "monthly_rent": 78.0},
    },
]

_SAMPLE_PRESETS: List[Dict[str, Any]] = [
    {
        "id": "fresh_grad",
        "title": "사회초년생 (일반금리)",
        "subtitle": "현금 3,000만 · 월급 260만 · 관악구",
        "region_code": "11620",
        "cash": 3000.0,
        "monthly_income": 260.0,
        "annual_loan_rate": 3.85,
        "use_policy_loan": False,
        "include_opportunity_cost": False,
    },
    {
        "id": "policy_loan",
        "title": "청년 정책대출 활용",
        "subtitle": "현금 2,000만 · 월급 260만 · 금리 1.8%",
        "region_code": "11620",
        "cash": 2000.0,
        "monthly_income": 260.0,
        "annual_loan_rate": 1.80,
        "use_policy_loan": True,
        "include_opportunity_cost": False,
    },
    {
        "id": "high_rate_stress",
        "title": "고금리 스트레스 (5.5%)",
        "subtitle": "현금 4,000만 · 월급 300만 · 마포구",
        "region_code": "11440",
        "cash": 4000.0,
        "monthly_income": 300.0,
        "annual_loan_rate": 5.50,
        "use_policy_loan": False,
        "include_opportunity_cost": True,
    },
    {
        "id": "worker_3yr",
        "title": "직장인 3년차 (기회비용 포함)",
        "subtitle": "현금 7,000만 · 월급 350만 · 성동구",
        "region_code": "11200",
        "cash": 7000.0,
        "monthly_income": 350.0,
        "annual_loan_rate": 3.85,
        "use_policy_loan": False,
        "include_opportunity_cost": True,
    },
]

_SAMPLE_METADATA: Dict[str, Any] = {
    "sources": [
        {
            "name": "국토교통부 실거래가 공개시스템 (전·월세 4종)",
            "period": "[원자료 수집 대기 중]",
            "scope": "오피스텔 · 연립다세대 · 단독/다가구 · 아파트 전월세",
            "status": "pending",
        },
        {
            "name": "한국은행 ECOS (기준금리·전세대출·정기예금 금리)",
            "period": "[원자료 수집 대기 중]",
            "scope": "722Y001 · 121Y006 · 121Y002",
            "status": "pending",
        },
        {
            "name": "청년 1인 가구 월소득 기준",
            "period": "기본 기준값(280만원) 적용",
            "scope": "추후 KOSIS 연동 예정 (사용자가 슬라이더로 직접 조절 가능)",
            "status": "pending",
        },
    ],
    "preprocessing_notes": "전용면적 소형 주택 필터링 및 결측치·이상치 제거 기준 (collector.py 실행 시 실측 통계 자동 반영)",
    "key_finding": "[실데이터 수집 후 자동 요약 또는 분석 결과 기입]",
    "limitation": "청년 소득 기준은 현재 기본 기준값(280만원)을 사용 중이며 추후 KOSIS 연동 예정입니다. 관리비·전세보증보험료는 미반영됩니다.",
}


def _load_json_if_exists(path: str) -> Any:
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def _load_market_data() -> Optional[Dict[str, Any]]:
    return _load_json_if_exists(MARKET_DATA_PATH)


def get_data_status() -> Dict[str, Any]:
    """실데이터 market_data.json 존재 여부를 확인해 현재 데이터 모드를 반환한다."""
    market = _load_market_data()
    if market is not None:
        meta = market.get("meta", {})
        period = meta.get("analysis_period", "-")
        total_valid = int(meta.get("total_valid_count", 0))
        return {
            "mode": "verified",
            "badge_text": f"실데이터 연동 완료 · {period} · {total_valid:,}건",
            "generated_at": meta.get("generated_at"),
            "analysis_period": period,
            "total_valid_count": total_valid,
        }

    return {
        "mode": "sample",
        "badge_text": "샘플 데이터 모드 — 원자료 연동 대기 중",
        "generated_at": None,
        "analysis_period": None,
        "total_valid_count": 0,
    }


def get_macro_indicators() -> Dict[str, Any]:
    """거시·기준 지표 슬롯 데이터를 반환한다."""
    market = _load_market_data()
    if market is not None and "macro" in market:
        return dict(market["macro"])
    data = _load_json_if_exists(MACRO_JSON_PATH)
    if data is not None:
        return data
    return dict(_SAMPLE_MACRO_INDICATORS)


def get_housing_type_options() -> List[Dict[str, str]]:
    """UI 주택 유형 필터 선택지 목록을 반환한다."""
    return list(HOUSING_TYPE_OPTIONS)


def get_regional_housing_data(housing_type: str = "all") -> List[Dict[str, Any]]:
    """수도권 지역별 전·반전세·월세 시세 데이터를 반환한다 (housing_type 필터 지원)."""
    market = _load_market_data()
    if market is not None and "regions" in market:
        results: List[Dict[str, Any]] = []
        for reg in market["regions"]:
            by_type = reg.get("by_type", {})
            bucket = by_type.get(housing_type) or by_type.get("all") or {}
            jeonse = bucket.get("jeonse") or {"label": "전세", "deposit": 0.0, "monthly_rent": 0.0}
            banjeonse = bucket.get("banjeonse") or {"label": "반전세", "deposit": 0.0, "monthly_rent": 0.0}
            wolse = bucket.get("wolse") or {"label": "월세", "deposit": 0.0, "monthly_rent": 0.0}
            results.append({
                "region_code": reg["region_code"],
                "region_name": reg["region_name"],
                "area_group": reg["area_group"],
                "area_desc": reg.get("area_desc", "소형 주택 실거래 기준"),
                "housing_type": housing_type,
                "sample_count": bucket.get("count", 0),
                "pure_jeonse_ratio_pct": bucket.get("pure_jeonse_ratio_pct"),
                "wolse_ratio_pct": bucket.get("wolse_ratio_pct"),
                "jeonse": jeonse,
                "banjeonse": banjeonse,
                "wolse": wolse,
            })
        return results

    data = _load_json_if_exists(REGIONS_JSON_PATH)
    if data is not None:
        return data
    return list(_SAMPLE_REGIONS)


def get_region_by_code(region_code: str, housing_type: str = "all") -> Dict[str, Any]:
    """지역 코드와 주택 유형으로 해당 지역 데이터를 조회한다."""
    regions = get_regional_housing_data(housing_type=housing_type)
    for reg in regions:
        if reg["region_code"] == region_code:
            return reg
    return regions[0]


def get_presets() -> List[Dict[str, Any]]:
    """4분 시연용 원클릭 프리셋 목록을 반환한다."""
    return list(_SAMPLE_PRESETS)


def get_methodology_metadata() -> Dict[str, Any]:
    """탭 4 출처·전처리·발견·한계 메타데이터를 반환한다."""
    market = _load_market_data()
    if market is not None:
        meta = market.get("meta", {})
        clean_stats = meta.get("clean_stats", {})
        by_type = meta.get("by_type_counts", {})
        period = meta.get("analysis_period", "-")
        total_raw = meta.get("total_raw_count", 0)
        total_valid = meta.get("total_valid_count", 0)
        removed = meta.get("removed_count", 0)
        max_area = meta.get("max_area_sqm", 60)
        ecos = meta.get("ecos_rates", {})

        # 전체 순수 전세 비율 계산 (집계용)
        regions = market.get("regions", [])
        avg_jeonse_share = [
            r.get("pure_jeonse_ratio_pct")
            for r in regions
            if r.get("pure_jeonse_ratio_pct") is not None
        ]
        mean_jeonse_pct = (
            round(sum(avg_jeonse_share) / len(avg_jeonse_share), 1)
            if avg_jeonse_share
            else None
        )

        return {
            "sources": [
                {
                    "name": "국토교통부 실거래가 공개시스템 (전·월세 4종)",
                    "period": f"{period} (수집일시: {meta.get('generated_at', '-')})",
                    "scope": (
                        f"전용 {int(max_area)}㎡ 이하 · 유효 {total_valid:,}건 "
                        f"(오피스텔 {by_type.get('officetel', 0):,}, 연립다세대 {by_type.get('rowhouse', 0):,}, "
                        f"단독·다가구 {by_type.get('detached', 0):,}, 아파트 {by_type.get('apt', 0):,})"
                    ),
                    "status": "verified",
                },
                {
                    "name": "한국은행 ECOS (기준금리·전세대출·정기예금 금리)",
                    "period": ecos.get("base_jeonse_loan_rate_time") or "최신 조회 기준",
                    "scope": (
                        f"기준금리 {ecos.get('bok_base_rate', '-')}%, "
                        f"전세대출 {ecos.get('base_jeonse_loan_rate', '-')}%, "
                        f"정기예금 {ecos.get('opportunity_deposit_rate', '-')}%"
                    ),
                    "status": "verified" if ecos else "pending",
                },
                {
                    "name": "청년 1인 가구 월소득 기준",
                    "period": "기본 기준값(280만원) 적용",
                    "scope": "추후 KOSIS 연동 예정 (사용자가 슬라이더로 직접 조절 가능)",
                    "status": "pending",
                },
            ],
            "preprocessing_notes": (
                f"원본 {total_raw:,}건 중 결측치({clean_stats.get('removed_missing', 0):,}건)·"
                f"이상치({clean_stats.get('removed_outlier', 0):,}건)·"
                f"면적 {int(max_area)}㎡ 초과({clean_stats.get('removed_area_over_limit', 0):,}건) "
                f"총 {removed:,}건을 제거하고, 유효 {total_valid:,}건의 중위값·사분위수(Q1·Q3)로 대표 구간을 산출했습니다."
            ),
            "key_finding": (
                f"분석 대상 수도권 지역 소형 주택의 평균 순수 전세 거래 비중은 {mean_jeonse_pct}%이며, "
                "보증부 월세·반전세 비중이 높아 보유 현금과 대출 금리에 따라 최적 주거 형태가 크게 갈립니다."
                if mean_jeonse_pct is not None
                else "수집된 실거래가 기반으로 지역·주택유형별 전·월세 실질 주거비 차이를 확인할 수 있습니다."
            ),
            "limitation": (
                "청년 소득은 기본 기준값(280만원)을 적용했으며 추후 KOSIS 연동 예정입니다. "
                "또한 실거래 신고 기준이므로 공동주택 관리비·전세보증보험료 등 부대비용은 포함되지 않습니다."
            ),
        }

    data = _load_json_if_exists(METADATA_JSON_PATH)
    if data is not None:
        return data
    return dict(_SAMPLE_METADATA)


def get_verification_logs() -> Dict[str, Any]:
    """원자료 수집 및 대표 수치 계산 검증 로그를 반환한다 (API 키는 절대 포함하지 않음)."""
    market = _load_market_data()
    if market is not None and "verification_logs" in market:
        return dict(market["verification_logs"])

    # 샘플 모드일 때의 기본 검증 로그 구조
    sample_reg = _SAMPLE_REGIONS[0]
    j_dep = sample_reg["jeonse"]["deposit"]
    ref_cash = 3000.0
    ref_income = _SAMPLE_MACRO_INDICATORS["youth_median_income"]
    ref_rate = _SAMPLE_MACRO_INDICATORS["base_jeonse_loan_rate"]
    j_loan = min(max(0.0, j_dep - ref_cash), min(j_dep * 0.80, 20000.0))
    j_interest = round(j_loan * (ref_rate / 100.0) / 12.0, 2)
    j_rir = round((j_interest / ref_income) * 100.0, 2)

    return {
        "mode": "sample",
        "executed_at_kst": "[샘플 모드 — collector.py 실행 전]",
        "analysis_period": _SAMPLE_MACRO_INDICATORS["reference_period"],
        "max_area_sqm": 40,
        "raw_sources": [
            {"source": "국토교통부 실거래가 (4종)", "period": "수집 대기 중", "status": "sample", "raw_count": 0, "valid_count": 0},
            {"source": "한국은행 ECOS (금리)", "period": "수집 대기 중", "status": "sample", "raw_count": 0, "valid_count": 0},
        ],
        "cleaning_stats": {
            "total_raw": 0,
            "total_valid": 0,
            "removed_missing": 0,
            "removed_outlier": 0,
            "removed_area_over_limit": 0,
            "removed_total": 0,
        },
        "representative_calculation": {
            "region_name": sample_reg["region_name"],
            "region_code": sample_reg["region_code"],
            "pure_jeonse_numerator": None,
            "pure_jeonse_denominator": None,
            "pure_jeonse_ratio_pct": None,
            "jeonse_median_deposit": j_dep,
            "wolse_median_deposit": sample_reg["wolse"]["deposit"],
            "wolse_median_rent": sample_reg["wolse"]["monthly_rent"],
            "ecos_loan_rate_pct": ref_rate,
            "reference_cash": ref_cash,
            "reference_income": ref_income,
            "jeonse_loan_amount": round(j_loan, 1),
            "jeonse_monthly_interest": j_interest,
            "jeonse_rir_numerator": j_interest,
            "jeonse_rir_denominator": ref_income,
            "jeonse_rir_pct": j_rir,
            "formula_summary": (
                f"[샘플: {sample_reg['region_name']}] 전세 보증금 {j_dep:,.0f}만원 (현금 {ref_cash:,.0f}만원 차감 → "
                f"대출 {j_loan:,.0f}만원 × 연 {ref_rate}% ÷ 12 = 월 {j_interest}만원) | "
                f"RIR = {j_interest} / {ref_income} × 100 = {j_rir}%"
            ),
        },
    }
