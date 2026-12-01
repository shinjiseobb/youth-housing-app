"""
국토교통부 전·월세 실거래가 4종 Open API 배치 수집기 + 한국은행 ECOS 금리 연동.

사용법:
  python collector.py                  # 기본 6개월, 전체 수도권 지역 수집 후 data/processed/market_data.json 생성
  python collector.py --months 1 --regions 11620   # 소규모 테스트 (관악구 1개월)
"""

import argparse
import json
import logging
import os
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import requests
from dotenv import load_dotenv

from ecos_client import fetch_ecos_rates
from preprocess import build_market_data, save_market_data

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DATA_PATH = os.path.join(BASE_DIR, "data", "raw", "molit_raw.json")

# 수도권 주요 분석 지역 (LAWD_CD 5자리 시군구 코드)
TARGET_REGIONS: Dict[str, Dict[str, str]] = {
    "11620": {"region_name": "서울 관악구", "area_group": "서울 서남권 (대학가·청년 밀집)"},
    "11440": {"region_name": "서울 마포구", "area_group": "서울 서북권 (직주근접)"},
    "11590": {"region_name": "서울 동작구", "area_group": "서울 서남권"},
    "11200": {"region_name": "서울 성동구", "area_group": "서울 도심·동북권"},
    "11680": {"region_name": "서울 강남구", "area_group": "서울 동남권"},
    "41117": {"region_name": "경기 수원 영통구", "area_group": "경기 남부"},
    "41135": {"region_name": "경기 성남 분당구", "area_group": "경기 남부 (판교 생활권)"},
    "28237": {"region_name": "인천 부평구", "area_group": "인천권"},
    "28177": {"region_name": "인천 미추홀구", "area_group": "인천권"},
}

# 국토교통부 실거래가 전·월세 4종 API 매핑
HOUSING_TYPES: Dict[str, Dict[str, str]] = {
    "officetel": {
        "label": "오피스텔",
        "env_key": "MOLIT_OFFICETEL_API_KEY",
        "url": "https://apis.data.go.kr/1613000/RTMSDataSvcOffiRent/getRTMSDataSvcOffiRent",
    },
    "rowhouse": {
        "label": "연립다세대",
        "env_key": "MOLIT_ROWHOUSE_API_KEY",
        "url": "https://apis.data.go.kr/1613000/RTMSDataSvcRHRent/getRTMSDataSvcRHRent",
    },
    "detached": {
        "label": "단독·다가구",
        "env_key": "MOLIT_DETACHED_API_KEY",
        "url": "https://apis.data.go.kr/1613000/RTMSDataSvcSHRent/getRTMSDataSvcSHRent",
    },
    "apt": {
        "label": "아파트",
        "env_key": "MOLIT_APT_API_KEY",
        "url": "https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent",
    },
}


def _is_valid_key(val: Optional[str]) -> bool:
    if not val:
        return False
    s = val.strip()
    return bool(s and "your_" not in s and len(s) >= 8)


def get_recent_deal_ymds(months: int = 6) -> List[str]:
    """현재 월 기준 최근 N개월의 YYYYMM 목록을 반환한다."""
    now = datetime.now()
    ymds: List[str] = []
    for i in range(months):
        total = now.year * 12 + (now.month - 1) - i
        y = total // 12
        m = (total % 12) + 1
        ymds.append(f"{y:04d}{m:02d}")
    return list(reversed(ymds))


def _parse_float(raw: Optional[str]) -> Optional[float]:
    if raw is None:
        return None
    cleaned = str(raw).replace(",", "").strip()
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _get_first_text(item: ET.Element, tag_names: List[str]) -> Optional[str]:
    for tag in tag_names:
        el = item.find(tag)
        if el is not None and el.text is not None:
            txt = el.text.strip()
            if txt:
                return txt
    return None


def parse_molit_xml(
    xml_text: str,
    housing_type: str,
    region_code: str,
    deal_ymd: str,
) -> Tuple[List[Dict[str, Any]], int, Optional[str]]:
    """
    국토부 실거래가 XML 응답을 파싱해 표준 레코드 리스트와 totalCount를 반환한다.
    영문 태그(apis.data.go.kr/1613000)와 한글 태그를 모두 지원한다.
    """
    root = ET.fromstring(xml_text)

    # 에러 코드 체크
    result_code = _get_first_text(root, ["header/resultCode", ".//resultCode"])
    result_msg = _get_first_text(root, ["header/resultMsg", ".//resultMsg"])
    if result_code and result_code not in ("00", "000"):
        return [], 0, f"{result_code}: {result_msg}"

    total_count_raw = _get_first_text(root, [".//totalCount"])
    total_count = int(float(total_count_raw)) if total_count_raw else 0

    records: List[Dict[str, Any]] = []
    for item in root.findall(".//item"):
        deposit = _parse_float(_get_first_text(item, ["deposit", "보증금액", "보증금"]))
        monthly_rent = _parse_float(
            _get_first_text(item, ["monthlyRent", "월세금액", "월세"])
        )
        area = _parse_float(
            _get_first_text(item, ["excluUseAr", "contractArea", "totalFloorAr", "전용면적", "계약면적"])
        )
        dong = _get_first_text(item, ["umdNm", "법정동"]) or ""
        deal_year = _get_first_text(item, ["dealYear", "년"]) or deal_ymd[:4]
        deal_month = _get_first_text(item, ["dealMonth", "월"]) or deal_ymd[4:6]

        records.append({
            "housing_type": housing_type,
            "region_code": region_code,
            "deal_ymd": deal_ymd,
            "deal_year": deal_year,
            "deal_month": deal_month,
            "dong": dong,
            "deposit": deposit,
            "monthly_rent": monthly_rent,
            "area": area,
        })

    return records, total_count, None


def fetch_molit_month(
    housing_type: str,
    api_key: str,
    region_code: str,
    deal_ymd: str,
    num_of_rows: int = 1000,
    timeout: int = 15,
) -> List[Dict[str, Any]]:
    """특정 주택유형·지역·년월의 전체 페이지 데이터를 수집한다."""
    spec = HOUSING_TYPES[housing_type]
    all_records: List[Dict[str, Any]] = []
    page_no = 1

    while True:
        params = {
            "serviceKey": api_key,
            "LAWD_CD": region_code,
            "DEAL_YMD": deal_ymd,
            "pageNo": page_no,
            "numOfRows": num_of_rows,
        }
        resp = requests.get(spec["url"], params=params, timeout=timeout)
        resp.raise_for_status()

        records, total_count, err_msg = parse_molit_xml(
            resp.text, housing_type, region_code, deal_ymd
        )
        if err_msg:
            raise RuntimeError(f"MOLIT API 오류 ({housing_type}/{region_code}/{deal_ymd}): {err_msg}")

        all_records.extend(records)
        if len(all_records) >= total_count or not records:
            break
        page_no += 1

    return all_records


def collect_all(
    months: int = 6,
    region_codes: Optional[List[str]] = None,
    housing_types: Optional[List[str]] = None,
    max_area: float = 60.0,
) -> Dict[str, Any]:
    """
    국토부 4종 API와 ECOS API를 순회 수집하고 전처리해 data/processed/market_data.json을 생성한다.
    일부 키가 누락되거나 특정 API 호출이 실패해도 해당 유형만 건너뛰고 계속 진행한다.
    """
    target_codes = region_codes or list(TARGET_REGIONS.keys())
    target_types = housing_types or list(HOUSING_TYPES.keys())
    deal_ymds = get_recent_deal_ymds(months)

    raw_records: List[Dict[str, Any]] = []
    type_status: Dict[str, Any] = {}

    for htype in target_types:
        spec = HOUSING_TYPES[htype]
        api_key = os.getenv(spec["env_key"], "").strip()
        if not _is_valid_key(api_key):
            logger.warning("[SKIP] %s (%s 미설정)", spec["label"], spec["env_key"])
            type_status[htype] = {"status": "skipped", "reason": f"{spec['env_key']} 미설정", "count": 0}
            continue

        type_records: List[Dict[str, Any]] = []
        errors: List[str] = []
        for rcode in target_codes:
            for ymd in deal_ymds:
                try:
                    rows = fetch_molit_month(htype, api_key, rcode, ymd)
                    type_records.extend(rows)
                except Exception as exc:
                    err = f"{rcode}/{ymd}: {exc}"
                    logger.warning("[ERROR] %s 수집 실패 - %s", spec["label"], err)
                    errors.append(err)

        raw_records.extend(type_records)
        type_status[htype] = {
            "status": "ok" if type_records else "empty_or_error",
            "count": len(type_records),
            "errors": errors[:5],
        }
        logger.info("[COLLECTED] %s: %d건", spec["label"], len(type_records))

    os.makedirs(os.path.dirname(RAW_DATA_PATH), exist_ok=True)
    with open(RAW_DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(raw_records, f, ensure_ascii=False)

    ecos_result = fetch_ecos_rates()
    if ecos_result["ok"]:
        logger.info("[ECOS] 금리 조회 성공: %s", ecos_result["rates"])
    else:
        logger.warning("[ECOS] 금리 조회 건너뜀/실패: %s", ecos_result.get("error") or ecos_result.get("errors"))

    market_data = build_market_data(
        raw_records=raw_records,
        regions_meta={k: TARGET_REGIONS[k] for k in target_codes if k in TARGET_REGIONS},
        deal_ymds=deal_ymds,
        max_area=max_area,
        ecos_rates=ecos_result.get("rates", {}),
        type_status=type_status,
    )
    out_path = save_market_data(market_data)
    logger.info("[SAVED] 전처리 완료: %s (유효 %d건)", out_path, market_data["meta"]["total_valid_count"])
    return market_data


def main():
    parser = argparse.ArgumentParser(description="국토부 4종 + ECOS 실데이터 배치 수집기")
    parser.add_argument("--months", type=int, default=6, help="수집할 최근 개월 수 (기본 6)")
    parser.add_argument(
        "--regions",
        type=str,
        default="",
        help="수집할 5자리 LAWD_CD 쉼표 구분 (미입력 시 전체 수도권)",
    )
    parser.add_argument("--max-area", type=float, default=60.0, help="소형 주택 최대 전용면적 ㎡ (기본 60)")
    args = parser.parse_args()

    region_list = [r.strip() for r in args.regions.split(",") if r.strip()] or None
    collect_all(months=args.months, region_codes=region_list, max_area=args.max_area)


if __name__ == "__main__":
    main()
