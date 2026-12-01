"""
한국은행 ECOS Open API 클라이언트.

조회 대상:
1. 한국은행 기준금리 (통계표 722Y001, 항목 0101000)
2. 예금은행 전세자금대출 금리 (통계표 121Y006, 항목명 '전세자금' 자동 탐색)
3. 예금은행 정기예금 금리 (통계표 121Y002, 항목명 '정기예금' 자동 탐색 - 기회비용용)
"""

import logging
import os
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import requests

logger = logging.getLogger(__name__)

ECOS_BASE_URL = "https://ecos.bok.or.kr/api"


def _is_valid_key(api_key: Optional[str]) -> bool:
    if not api_key:
        return False
    val = api_key.strip()
    return bool(val and "your_" not in val and len(val) >= 8)


def _add_months(year: int, month: int, delta: int) -> Tuple[int, int]:
    total = year * 12 + (month - 1) + delta
    return total // 12, (total % 12) + 1


def _find_item_code(
    api_key: str,
    stat_code: str,
    keywords: List[str],
    timeout: int = 10,
) -> Optional[str]:
    """StatisticItemList API로 통계표 내 세부 항목 코드를 동적으로 탐색한다."""
    url = f"{ECOS_BASE_URL}/StatisticItemList/{api_key}/json/kr/1/200/{stat_code}"
    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        rows = data.get("StatisticItemList", {}).get("row", [])
        for kw in keywords:
            for row in rows:
                item_name = str(row.get("ITEM_NAME", ""))
                if kw in item_name:
                    return str(row.get("ITEM_CODE", "")).strip()
    except Exception as exc:
        logger.warning("[ECOS] 항목 코드 탐색 실패 (%s): %s", stat_code, exc)
    return None


def _fetch_latest_stat(
    api_key: str,
    stat_code: str,
    item_code: str,
    cycle: str = "M",
    months_back: int = 12,
    timeout: int = 10,
) -> Optional[Dict[str, Any]]:
    """StatisticSearch API로 최신 1건의 통계 수치를 조회한다."""
    now = datetime.now()
    start_y, start_m = _add_months(now.year, now.month, -months_back)
    if cycle == "M":
        start_str = f"{start_y:04d}{start_m:02d}"
        end_str = f"{now.year:04d}{now.month:02d}"
    else:
        start_str = f"{start_y:04d}{start_m:02d}01"
        end_str = now.strftime("%Y%m%d")

    url = (
        f"{ECOS_BASE_URL}/StatisticSearch/{api_key}/json/kr/1/50/"
        f"{stat_code}/{cycle}/{start_str}/{end_str}/{item_code}"
    )
    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json()
        if "RESULT" in payload and "StatisticSearch" not in payload:
            msg = payload["RESULT"].get("MESSAGE", "ECOS 오류")
            logger.warning("[ECOS] %s/%s 응답 메시지: %s", stat_code, item_code, msg)
            return None

        rows = payload.get("StatisticSearch", {}).get("row", [])
        valid_rows = [r for r in rows if r.get("DATA_VALUE") not in (None, "", "-")]
        if not valid_rows:
            return None
        latest = valid_rows[-1]
        return {
            "value": round(float(latest["DATA_VALUE"]), 2),
            "time": str(latest.get("TIME", "")),
            "item_name": str(latest.get("ITEM_NAME1", "")),
        }
    except Exception as exc:
        logger.warning("[ECOS] %s/%s 조회 실패: %s", stat_code, item_code, exc)
        return None


def fetch_ecos_rates(api_key: Optional[str] = None) -> Dict[str, Any]:
    """
    ECOS API에서 기준금리, 예금은행 전세자금대출 금리, 정기예금 금리를 조회한다.
    키가 없거나 일부 조회가 실패해도 중단되지 않고 성공한 항목과 에러 정보를 반환한다.
    """
    key = (api_key if api_key is not None else os.getenv("ECOS_API_KEY", "")).strip()
    if not _is_valid_key(key):
        return {
            "ok": False,
            "error": "ECOS_API_KEY 미설정",
            "rates": {},
        }

    rates: Dict[str, Any] = {}
    errors: List[str] = []

    # 1. 한국은행 기준금리 (722Y001 / 0101000)
    base_res = _fetch_latest_stat(key, "722Y001", "0101000", cycle="M")
    if base_res:
        rates["bok_base_rate"] = base_res["value"]
        rates["bok_base_rate_time"] = base_res["time"]
    else:
        errors.append("기준금리(722Y001) 조회 실패")

    # 2. 예금은행 전세자금대출 금리 (121Y006)
    jeonse_item = _find_item_code(key, "121Y006", ["전세자금", "주택담보"])
    if jeonse_item:
        jeonse_res = _fetch_latest_stat(key, "121Y006", jeonse_item, cycle="M")
        if jeonse_res:
            rates["base_jeonse_loan_rate"] = jeonse_res["value"]
            rates["base_jeonse_loan_rate_time"] = jeonse_res["time"]
            rates["base_jeonse_loan_item"] = jeonse_res["item_name"]
        else:
            errors.append("전세자금대출 금리(121Y006) 조회 실패")
    else:
        errors.append("전세자금대출 항목코드 탐색 실패")

    # 3. 예금은행 정기예금 금리 (121Y002 - 기회비용용)
    deposit_item = _find_item_code(key, "121Y002", ["정기예금", "순수저축성예금"])
    if deposit_item:
        deposit_res = _fetch_latest_stat(key, "121Y002", deposit_item, cycle="M")
        if deposit_res:
            rates["opportunity_deposit_rate"] = deposit_res["value"]
            rates["opportunity_deposit_rate_time"] = deposit_res["time"]
            rates["opportunity_deposit_item"] = deposit_res["item_name"]
        else:
            errors.append("정기예금 금리(121Y002) 조회 실패")
    else:
        errors.append("정기예금 항목코드 탐색 실패")

    return {
        "ok": len(rates) > 0,
        "rates": rates,
        "errors": errors,
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
