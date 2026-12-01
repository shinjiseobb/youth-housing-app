"""
국토부 전·월세 실거래가 원자료 정제·집계 및 data/processed/market_data.json 생성 모듈.
"""

import json
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

KST = timezone(timedelta(hours=9))

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MARKET_DATA_PATH = os.path.join(BASE_DIR, "data", "processed", "market_data.json")

HOUSING_TYPE_LABELS: Dict[str, str] = {
    "all": "전체 (통합)",
    "officetel": "오피스텔",
    "rowhouse": "연립다세대",
    "detached": "단독·다가구",
    "apt": "아파트",
}


def _quantile(sorted_vals: List[float], q: float) -> Optional[float]:
    """정렬된 리스트에서 선형 보간 사분위수(Q1=0.25, Median=0.5, Q3=0.75)를 계산한다."""
    n = len(sorted_vals)
    if n == 0:
        return None
    if n == 1:
        return round(sorted_vals[0], 1)
    pos = (n - 1) * q
    lo = int(pos)
    hi = min(lo + 1, n - 1)
    frac = pos - lo
    val = sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac
    return round(val, 1)


def _summarize_distribution(vals: List[float]) -> Dict[str, Optional[float]]:
    s = sorted(vals)
    return {
        "q1": _quantile(s, 0.25),
        "median": _quantile(s, 0.50),
        "q3": _quantile(s, 0.75),
    }


def clean_records(
    raw_records: List[Dict[str, Any]],
    max_area: float = 60.0,
) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """
    결측치·이상치 및 소형 주택 기준 초과 거래를 필터링한다.
    반환: (정제된 레코드 리스트, 제거 통계 dict)
    """
    valid: List[Dict[str, Any]] = []
    removed_missing = 0
    removed_outlier = 0
    removed_area = 0

    for rec in raw_records:
        deposit = rec.get("deposit")
        monthly_rent = rec.get("monthly_rent")
        area = rec.get("area")

        if deposit is None or monthly_rent is None or area is None:
            removed_missing += 1
            continue

        if deposit < 0 or monthly_rent < 0 or area <= 0 or (deposit == 0 and monthly_rent == 0):
            removed_outlier += 1
            continue

        if area > max_area:
            removed_area += 1
            continue

        valid.append(rec)

    stats = {
        "total_raw": len(raw_records),
        "total_valid": len(valid),
        "removed_missing": removed_missing,
        "removed_outlier": removed_outlier,
        "removed_area_over_limit": removed_area,
        "removed_total": removed_missing + removed_outlier + removed_area,
    }
    logger.info(
        "[PREPROCESS] 원본 %d건 -> 유효 %d건 (결측 %d, 이상치 %d, 면적초과 %d 제거)",
        stats["total_raw"],
        stats["total_valid"],
        removed_missing,
        removed_outlier,
        removed_area,
    )
    return valid, stats


def aggregate_bucket(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    단일 (지역, 주택유형) 버킷에서 순수 전세 비율과
    전세 / 고보증금 반전세 / 저보증금 월세 대표 구간(중위값·Q1·Q3)을 산출한다.
    """
    total = len(records)
    if total == 0:
        return {
            "count": 0,
            "pure_jeonse_count": 0,
            "wolse_count": 0,
            "pure_jeonse_ratio_pct": None,
            "wolse_ratio_pct": None,
            "jeonse": None,
            "banjeonse": None,
            "wolse": None,
        }

    jeonse_rows = [r for r in records if r["monthly_rent"] == 0]
    rent_rows = [r for r in records if r["monthly_rent"] > 0]

    pure_jeonse_ratio = round((len(jeonse_rows) / total) * 100.0, 1)
    wolse_ratio = round((len(rent_rows) / total) * 100.0, 1)

    # 1. 전세 대표 구간
    if jeonse_rows:
        j_dist = _summarize_distribution([r["deposit"] for r in jeonse_rows])
        jeonse_obj = {
            "label": "전세",
            "deposit": j_dist["median"],
            "monthly_rent": 0.0,
            "deposit_q1": j_dist["q1"],
            "deposit_q3": j_dist["q3"],
            "sample_count": len(jeonse_rows),
        }
    else:
        jeonse_obj = {
            "label": "전세",
            "deposit": 0.0,
            "monthly_rent": 0.0,
            "deposit_q1": None,
            "deposit_q3": None,
            "sample_count": 0,
        }

    # 2. 보증부 월세를 보증금 중위수 기준으로 저보증금 월세 / 고보증금 반전세로 분할
    if rent_rows:
        rent_deposits = sorted([r["deposit"] for r in rent_rows])
        split_deposit = _quantile(rent_deposits, 0.50) or 0.0

        low_dep_rows = [r for r in rent_rows if r["deposit"] <= split_deposit]
        high_dep_rows = [r for r in rent_rows if r["deposit"] > split_deposit]
        if not high_dep_rows:
            high_dep_rows = rent_rows
        if not low_dep_rows:
            low_dep_rows = rent_rows

        w_dep = _summarize_distribution([r["deposit"] for r in low_dep_rows])
        w_rent = _summarize_distribution([r["monthly_rent"] for r in low_dep_rows])
        wolse_obj = {
            "label": "월세",
            "deposit": w_dep["median"],
            "monthly_rent": w_rent["median"],
            "deposit_q1": w_dep["q1"],
            "deposit_q3": w_dep["q3"],
            "rent_q1": w_rent["q1"],
            "rent_q3": w_rent["q3"],
            "sample_count": len(low_dep_rows),
        }

        b_dep = _summarize_distribution([r["deposit"] for r in high_dep_rows])
        b_rent = _summarize_distribution([r["monthly_rent"] for r in high_dep_rows])
        banjeonse_obj = {
            "label": "반전세",
            "deposit": b_dep["median"],
            "monthly_rent": b_rent["median"],
            "deposit_q1": b_dep["q1"],
            "deposit_q3": b_dep["q3"],
            "rent_q1": b_rent["q1"],
            "rent_q3": b_rent["q3"],
            "sample_count": len(high_dep_rows),
        }
    else:
        wolse_obj = {"label": "월세", "deposit": 0.0, "monthly_rent": 0.0, "sample_count": 0}
        banjeonse_obj = {"label": "반전세", "deposit": 0.0, "monthly_rent": 0.0, "sample_count": 0}

    return {
        "count": total,
        "pure_jeonse_count": len(jeonse_rows),
        "wolse_count": len(rent_rows),
        "pure_jeonse_ratio_pct": pure_jeonse_ratio,
        "wolse_ratio_pct": wolse_ratio,
        "jeonse": jeonse_obj,
        "banjeonse": banjeonse_obj,
        "wolse": wolse_obj,
    }


def build_market_data(
    raw_records: List[Dict[str, Any]],
    regions_meta: Dict[str, Dict[str, str]],
    deal_ymds: List[str],
    max_area: float = 60.0,
    ecos_rates: Optional[Dict[str, Any]] = None,
    type_status: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """정제된 실거래가와 ECOS 금리를 통합해 경량 market_data.json 구조를 생성한다."""
    valid_records, clean_stats = clean_records(raw_records, max_area=max_area)
    ecos_rates = ecos_rates or {}

    by_type_counts: Dict[str, int] = {k: 0 for k in HOUSING_TYPE_LABELS if k != "all"}
    for r in valid_records:
        ht = r.get("housing_type")
        if ht in by_type_counts:
            by_type_counts[ht] += 1

    regions_out: List[Dict[str, Any]] = []
    for rcode, rmeta in regions_meta.items():
        reg_records = [r for r in valid_records if r.get("region_code") == rcode]
        by_type: Dict[str, Any] = {
            "all": aggregate_bucket(reg_records),
        }
        for htype in ("officetel", "rowhouse", "detached", "apt"):
            ht_records = [r for r in reg_records if r.get("housing_type") == htype]
            by_type[htype] = aggregate_bucket(ht_records)

        all_bucket = by_type["all"]
        regions_out.append({
            "region_code": rcode,
            "region_name": rmeta["region_name"],
            "area_group": rmeta["area_group"],
            "area_desc": f"전용 {int(max_area)}㎡ 이하 실거래 기준",
            "by_type": by_type,
            # 하위 호환을 위해 기본(all) 값을 최상위에도 유지
            "jeonse": all_bucket["jeonse"],
            "banjeonse": all_bucket["banjeonse"],
            "wolse": all_bucket["wolse"],
            "pure_jeonse_ratio_pct": all_bucket["pure_jeonse_ratio_pct"],
            "sample_count": all_bucket["count"],
        })

    period_label = f"{deal_ymds[0]}~{deal_ymds[-1]}" if deal_ymds else "-"
    now_str = datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S KST")

    macro = {
        "bok_base_rate": ecos_rates.get("bok_base_rate", 3.00),
        "base_jeonse_loan_rate": ecos_rates.get("base_jeonse_loan_rate", 3.85),
        "policy_loan_rate": 1.80,
        "opportunity_deposit_rate": ecos_rates.get("opportunity_deposit_rate", 3.00),
        "youth_median_income": 280.0,
        "income_source_note": "기본 기준값 (추후 KOSIS 연동 예정)",
        "policy_loan_cap": 12000.0,
        "general_loan_cap": 20000.0,
        "ltv_ratio": 0.80,
        "reference_period": f"실거래 {period_label} · ECOS {ecos_rates.get('base_jeonse_loan_rate_time', '최신')}",
    }

    # 원자료 직접 계산 대표 수치 1개 이상 산출 (검증 로그용)
    rep_region = next((r for r in regions_out if r.get("sample_count", 0) > 0), None)
    rep_calc: Optional[Dict[str, Any]] = None
    if rep_region is not None:
        all_b = rep_region["by_type"]["all"]
        pure_cnt = all_b["pure_jeonse_count"]
        tot_cnt = all_b["count"]
        pure_pct = all_b["pure_jeonse_ratio_pct"]
        j_dep = (rep_region["jeonse"] or {}).get("deposit") or 0.0
        w_dep = (rep_region["wolse"] or {}).get("deposit") or 0.0
        w_rent = (rep_region["wolse"] or {}).get("monthly_rent") or 0.0
        ref_cash = 3000.0
        ref_income = macro["youth_median_income"]
        ref_rate = macro["base_jeonse_loan_rate"]
        j_loan = min(max(0.0, j_dep - ref_cash), min(j_dep * macro["ltv_ratio"], macro["general_loan_cap"]))
        j_interest = round(j_loan * (ref_rate / 100.0) / 12.0, 2)
        j_rir = round((j_interest / ref_income) * 100.0, 2) if ref_income > 0 else None

        rep_calc = {
            "region_name": rep_region["region_name"],
            "region_code": rep_region["region_code"],
            "pure_jeonse_numerator": pure_cnt,
            "pure_jeonse_denominator": tot_cnt,
            "pure_jeonse_ratio_pct": pure_pct,
            "jeonse_median_deposit": j_dep,
            "wolse_median_deposit": w_dep,
            "wolse_median_rent": w_rent,
            "ecos_loan_rate_pct": ref_rate,
            "reference_cash": ref_cash,
            "reference_income": ref_income,
            "jeonse_loan_amount": round(j_loan, 1),
            "jeonse_monthly_interest": j_interest,
            "jeonse_rir_numerator": j_interest,
            "jeonse_rir_denominator": ref_income,
            "jeonse_rir_pct": j_rir,
            "formula_summary": (
                f"[{rep_region['region_name']}] 순수전세 비중 = {pure_cnt} / {tot_cnt} × 100 = {pure_pct}% | "
                f"전세 중위보증금 {j_dep:,.1f}만원 (현금 {ref_cash:,.0f}만원 차감 → 대출 {j_loan:,.1f}만원 × 연 {ref_rate}% ÷ 12 = 월 {j_interest}만원) | "
                f"RIR = {j_interest} / {ref_income} × 100 = {j_rir}%"
            ),
        }

    raw_sources_log = []
    for ht_key, ht_label in HOUSING_TYPE_LABELS.items():
        if ht_key == "all":
            continue
        st = (type_status or {}).get(ht_key, {})
        raw_sources_log.append({
            "source": f"국토교통부 실거래가 ({ht_label})",
            "period": period_label,
            "status": st.get("status", "unknown"),
            "raw_count": st.get("count", 0),
            "valid_count": by_type_counts.get(ht_key, 0),
        })
    raw_sources_log.append({
        "source": "한국은행 ECOS (기준·전세대출·정기예금 금리)",
        "period": ecos_rates.get("base_jeonse_loan_rate_time") or "미조회/기본값",
        "status": "ok" if ecos_rates else "skipped_or_default",
        "raw_count": len([k for k in ("bok_base_rate", "base_jeonse_loan_rate", "opportunity_deposit_rate") if k in ecos_rates]),
        "valid_count": len([k for k in ("bok_base_rate", "base_jeonse_loan_rate", "opportunity_deposit_rate") if k in ecos_rates]),
    })

    verification_logs = {
        "executed_at_kst": now_str,
        "analysis_period": period_label,
        "max_area_sqm": max_area,
        "raw_sources": raw_sources_log,
        "cleaning_stats": clean_stats,
        "representative_calculation": rep_calc,
    }

    return {
        "meta": {
            "generated_at": now_str,
            "analysis_period": period_label,
            "max_area_sqm": max_area,
            "total_raw_count": clean_stats["total_raw"],
            "total_valid_count": clean_stats["total_valid"],
            "removed_count": clean_stats["removed_total"],
            "clean_stats": clean_stats,
            "by_type_counts": by_type_counts,
            "type_status": type_status or {},
            "ecos_rates": ecos_rates,
        },
        "macro": macro,
        "regions": regions_out,
        "verification_logs": verification_logs,
    }


def save_market_data(market_data: Dict[str, Any], path: str = MARKET_DATA_PATH) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(market_data, f, ensure_ascii=False, indent=2)
    return path
