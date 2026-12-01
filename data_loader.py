"""
공공 원자료(국토부·KOSIS·ECOS) 및 전처리 JSON 연동을 위한 표준 데이터 어댑터.

Step 2~4 단계에서는 data/processed/ 에 실데이터가 없으므로
표준 스키마에 맞춘 임시 샘플 데이터를 반환하며,
Step 5 에서 data/processed/*.json 또는 Open API가 투입되면 자동으로 실데이터 모드로 전환된다.
"""

import json
import os
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
REGIONS_JSON_PATH = os.path.join(PROCESSED_DIR, "regions.json")
MACRO_JSON_PATH = os.path.join(PROCESSED_DIR, "macro.json")
METADATA_JSON_PATH = os.path.join(PROCESSED_DIR, "metadata.json")


# ---------------------------------------------------------------------------
# 임시 샘플 데이터 (Step 5 실데이터 투입 전 UI/수식 테스트용)
# ---------------------------------------------------------------------------
_SAMPLE_MACRO_INDICATORS: Dict[str, Any] = {
    "base_jeonse_loan_rate": 3.85,      # 일반 전세자금대출 금리 (%)
    "policy_loan_rate": 1.80,           # 청년 전용 정책대출 금리 (%)
    "opportunity_deposit_rate": 3.00,   # 예금 기준 기회비용 금리 (%)
    "youth_median_income": 280.0,       # 청년 1인 가구 기준 월소득 (만원)
    "policy_loan_cap": 12000.0,         # 정책대출 최대 한도 (만원)
    "general_loan_cap": 20000.0,        # 일반 전세대출 최대 한도 (만원)
    "ltv_ratio": 0.80,                  # 보증금 대비 대출 한도 비율
    "reference_period": "[샘플] 2025년 기준 임시값",
}

_SAMPLE_REGIONS: List[Dict[str, Any]] = [
    {
        "region_code": "11620",
        "region_name": "서울 관악구",
        "area_group": "서울 서남권 (대학가·청년 밀집)",
        "area_desc": "전용 25~40㎡ 소형 기준",
        "jeonse": {"label": "전세", "deposit": 15000.0, "monthly_rent": 0.0},
        "banjeonse": {"label": "반전세", "deposit": 7000.0, "monthly_rent": 35.0},
        "wolse": {"label": "월세", "deposit": 1000.0, "monthly_rent": 65.0},
    },
    {
        "region_code": "11440",
        "region_name": "서울 마포구",
        "area_group": "서울 서북권 (직주근접)",
        "area_desc": "전용 25~40㎡ 소형 기준",
        "jeonse": {"label": "전세", "deposit": 21000.0, "monthly_rent": 0.0},
        "banjeonse": {"label": "반전세", "deposit": 10000.0, "monthly_rent": 50.0},
        "wolse": {"label": "월세", "deposit": 2000.0, "monthly_rent": 85.0},
    },
    {
        "region_code": "11200",
        "region_name": "서울 성동구",
        "area_group": "서울 도심·동북권",
        "area_desc": "전용 25~40㎡ 소형 기준",
        "jeonse": {"label": "전세", "deposit": 22000.0, "monthly_rent": 0.0},
        "banjeonse": {"label": "반전세", "deposit": 10000.0, "monthly_rent": 55.0},
        "wolse": {"label": "월세", "deposit": 2000.0, "monthly_rent": 90.0},
    },
    {
        "region_code": "11680",
        "region_name": "서울 강남구",
        "area_group": "서울 동남권",
        "area_desc": "전용 25~40㎡ 소형 기준",
        "jeonse": {"label": "전세", "deposit": 27000.0, "monthly_rent": 0.0},
        "banjeonse": {"label": "반전세", "deposit": 12000.0, "monthly_rent": 75.0},
        "wolse": {"label": "월세", "deposit": 3000.0, "monthly_rent": 115.0},
    },
    {
        "region_code": "41117",
        "region_name": "경기 수원 영통구",
        "area_group": "경기 남부",
        "area_desc": "전용 25~40㎡ 소형 기준",
        "jeonse": {"label": "전세", "deposit": 13000.0, "monthly_rent": 0.0},
        "banjeonse": {"label": "반전세", "deposit": 6000.0, "monthly_rent": 30.0},
        "wolse": {"label": "월세", "deposit": 1000.0, "monthly_rent": 55.0},
    },
    {
        "region_code": "41135",
        "region_name": "경기 성남 분당구",
        "area_group": "경기 남부 (판교 생활권)",
        "area_desc": "전용 25~40㎡ 소형 기준",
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
            "name": "국토교통부 실거래가 공개시스템 (전·월세)",
            "period": "[자료 확보 후 기입]",
            "scope": "[자료 확보 후 기입 — 예: 수도권 전용 40㎡ 이하 연립·다세대/오피스텔]",
            "status": "pending",
        },
        {
            "name": "한국은행 ECOS (전세자금대출 금리)",
            "period": "[자료 확보 후 기입]",
            "scope": "[자료 확보 후 기입 — 예: 예금은행 가계대출(전세자금대출) 신규취급액 기준]",
            "status": "pending",
        },
        {
            "name": "통계청 KOSIS (청년 1인 가구 소득)",
            "period": "[자료 확보 후 기입]",
            "scope": "[자료 확보 후 기입 — 예: 가계금융복지조사 / 가계동향조사 청년 1인 가구]",
            "status": "pending",
        },
    ],
    "preprocessing_notes": "[자료 확보 후 기입 — 이상치·결측치 처리 기준, 중위값/평균값 집계 방식]",
    "key_finding": "[자료 확보 후 기입 — 실데이터 분석을 통해 도출한 핵심 발견 1가지]",
    "limitation": "[자료 확보 후 기입 — 데이터 기준 시점 차이, 관리비·보증보험료 미반영 등 한계 1가지]",
}


def _load_json_if_exists(path: str) -> Any:
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def get_data_status() -> Dict[str, Any]:
    """실데이터 JSON 존재 여부를 확인해 현재 데이터 모드를 반환한다."""
    has_regions = os.path.isfile(REGIONS_JSON_PATH)
    has_macro = os.path.isfile(MACRO_JSON_PATH)
    is_verified = has_regions and has_macro

    return {
        "mode": "verified" if is_verified else "sample",
        "badge_text": (
            "실데이터 검증 완료"
            if is_verified
            else "샘플 데이터 모드 — 원자료 연동 대기 중"
        ),
        "has_regions_json": has_regions,
        "has_macro_json": has_macro,
    }


def get_macro_indicators() -> Dict[str, Any]:
    """거시·기준 지표 슬롯 데이터를 반환한다."""
    data = _load_json_if_exists(MACRO_JSON_PATH)
    if data is not None:
        return data
    return dict(_SAMPLE_MACRO_INDICATORS)


def get_regional_housing_data() -> List[Dict[str, Any]]:
    """수도권 지역별 전·반전세·월세 시세 슬롯 데이터를 반환한다."""
    data = _load_json_if_exists(REGIONS_JSON_PATH)
    if data is not None:
        return data
    return list(_SAMPLE_REGIONS)


def get_region_by_code(region_code: str) -> Dict[str, Any]:
    """지역 코드로 해당 지역 데이터를 조회한다. 없으면 첫 번째 지역 반환."""
    regions = get_regional_housing_data()
    for reg in regions:
        if reg["region_code"] == region_code:
            return reg
    return regions[0]


def get_presets() -> List[Dict[str, Any]]:
    """4분 시연용 원클릭 프리셋 목록을 반환한다."""
    return list(_SAMPLE_PRESETS)


def get_methodology_metadata() -> Dict[str, Any]:
    """탭 4 출처·전처리·발견·한계 메타데이터 슬롯을 반환한다."""
    data = _load_json_if_exists(METADATA_JSON_PATH)
    if data is not None:
        return data
    return dict(_SAMPLE_METADATA)
