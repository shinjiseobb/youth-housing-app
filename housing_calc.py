"""
청년 1인 가구 주거비(전세·반전세·월세) 및 RIR 계산 엔진.

모든 금액 단위는 '만원', 금리/비율은 '%'(연율 또는 백분율)를 기준으로 한다.
"""

from typing import Any, Dict, List, Optional


def classify_rir(rir_percent: Optional[float]) -> Dict[str, str]:
    """RIR(%) 수치에 따른 주거비 부담 등급과 라벨을 반환한다."""
    if rir_percent is None:
        return {"level": "unknown", "label": "소득 미입력", "color": "gray"}
    if rir_percent <= 20.0:
        return {"level": "safe", "label": "안정 (20% 이하)", "color": "green"}
    if rir_percent <= 30.0:
        return {"level": "moderate", "label": "주의 (20~30%)", "color": "amber"}
    return {"level": "burden", "label": "과부담 (30% 초과)", "color": "red"}


def calculate_option_cost(
    option_key: str,
    option_label: str,
    deposit: float,
    monthly_rent: float,
    cash: float,
    monthly_income: float,
    annual_loan_rate: float,
    ltv_ratio: float = 0.8,
    loan_cap: float = 20000.0,
    include_opportunity_cost: bool = False,
    opportunity_rate: float = 3.0,
    maintenance_fee: float = 0.0,
) -> Dict[str, Any]:
    """단일 주거 형태(전세/반전세/월세)의 대출금, 월 이자, 기회비용, 월 실질 주거비, RIR을 계산한다."""
    deposit = max(0.0, float(deposit))
    monthly_rent = max(0.0, float(monthly_rent))
    cash = max(0.0, float(cash))
    monthly_income = max(0.0, float(monthly_income))
    annual_loan_rate = max(0.0, float(annual_loan_rate))
    opportunity_rate = max(0.0, float(opportunity_rate))
    maintenance_fee = max(0.0, float(maintenance_fee))

    # 보증금 충당을 위해 필요한 대출액
    needed_loan = max(0.0, deposit - cash)
    effective_loan_limit = min(deposit * ltv_ratio, loan_cap)
    loan_amount = min(needed_loan, effective_loan_limit)
    shortfall = max(0.0, needed_loan - loan_amount)
    is_feasible = shortfall <= 1e-6

    # 보증금에 묶인 자기 자본
    own_equity = min(cash, deposit)

    # 월 대출 이자 = 대출금 * (연이율 / 100) / 12
    monthly_interest = loan_amount * (annual_loan_rate / 100.0) / 12.0

    # 월 기회비용 = 자기 자본 * (기회비용 연수익률 / 100) / 12
    monthly_opportunity_cost = (
        own_equity * (opportunity_rate / 100.0) / 12.0
        if include_opportunity_cost
        else 0.0
    )

    # 월 실질 주거비
    monthly_effective_cost = (
        monthly_rent + monthly_interest + monthly_opportunity_cost + maintenance_fee
    )

    # RIR (%) = (월 실질 주거비 / 월 소득) * 100
    rir_percent = (
        round((monthly_effective_cost / monthly_income) * 100.0, 2)
        if monthly_income > 0
        else None
    )
    rir_grade = classify_rir(rir_percent)

    return {
        "key": option_key,
        "label": option_label,
        "deposit": round(deposit, 1),
        "monthly_rent": round(monthly_rent, 1),
        "own_equity": round(own_equity, 1),
        "needed_loan": round(needed_loan, 1),
        "effective_loan_limit": round(effective_loan_limit, 1),
        "loan_amount": round(loan_amount, 1),
        "shortfall": round(shortfall, 1),
        "is_feasible": is_feasible,
        "annual_loan_rate": round(annual_loan_rate, 2),
        "monthly_interest": round(monthly_interest, 2),
        "monthly_opportunity_cost": round(monthly_opportunity_cost, 2),
        "maintenance_fee": round(maintenance_fee, 1),
        "monthly_effective_cost": round(monthly_effective_cost, 2),
        "rir_percent": rir_percent,
        "rir_grade": rir_grade,
    }


def calculate_breakeven_rate(
    opt_a: Dict[str, Any],
    opt_b: Dict[str, Any],
    include_opportunity_cost: bool = False,
) -> Optional[float]:
    """
    두 선택지(예: 전세 vs 월세)의 월 실질 주거비가 같아지는 손익분기 대출 금리(%)를 계산한다.
    두 선택지 모두 현재 대출 한도 내에서 실행 가능하고 대출액 차이가 있을 때 유효한 값을 반환한다.
    """
    loan_diff = opt_a["loan_amount"] - opt_b["loan_amount"]
    if abs(loan_diff) < 1e-6:
        return None

    fixed_a = opt_a["monthly_rent"] + opt_a["maintenance_fee"] + (
        opt_a["monthly_opportunity_cost"] if include_opportunity_cost else 0.0
    )
    fixed_b = opt_b["monthly_rent"] + opt_b["maintenance_fee"] + (
        opt_b["monthly_opportunity_cost"] if include_opportunity_cost else 0.0
    )

    breakeven = ((fixed_b - fixed_a) * 1200.0) / loan_diff
    return round(breakeven, 2)


def generate_rate_curve(
    options_spec: Dict[str, Dict[str, float]],
    cash: float,
    monthly_income: float,
    ltv_ratio: float = 0.8,
    loan_cap: float = 20000.0,
    include_opportunity_cost: bool = False,
    opportunity_rate: float = 3.0,
    rate_min: float = 1.0,
    rate_max: float = 7.0,
    rate_step: float = 0.5,
) -> Dict[str, Any]:
    """금리 구간별 전세·반전세·월세 월 실질 주거비 변화 곡선을 생성한다."""
    rates: List[float] = []
    cur = rate_min
    while cur <= rate_max + 1e-9:
        rates.append(round(cur, 2))
        cur += rate_step

    series: Dict[str, List[float]] = {k: [] for k in options_spec}
    for r in rates:
        for key, spec in options_spec.items():
            res = calculate_option_cost(
                option_key=key,
                option_label=spec["label"],
                deposit=spec["deposit"],
                monthly_rent=spec["monthly_rent"],
                cash=cash,
                monthly_income=monthly_income,
                annual_loan_rate=r,
                ltv_ratio=ltv_ratio,
                loan_cap=loan_cap,
                include_opportunity_cost=include_opportunity_cost,
                opportunity_rate=opportunity_rate,
            )
            series[key].append(res["monthly_effective_cost"])

    return {"rates": rates, "series": series}


def compare_housing_options(
    options_spec: Dict[str, Dict[str, float]],
    cash: float,
    monthly_income: float,
    annual_loan_rate: float,
    ltv_ratio: float = 0.8,
    loan_cap: float = 20000.0,
    include_opportunity_cost: bool = False,
    opportunity_rate: float = 3.0,
) -> Dict[str, Any]:
    """
    전세·반전세·월세 3가지 옵션을 일괄 계산하고 최적 선택지, 절감액, 손익분기 금리를 반환한다.
    """
    results: Dict[str, Dict[str, Any]] = {}
    for key, spec in options_spec.items():
        results[key] = calculate_option_cost(
            option_key=key,
            option_label=spec["label"],
            deposit=spec["deposit"],
            monthly_rent=spec["monthly_rent"],
            cash=cash,
            monthly_income=monthly_income,
            annual_loan_rate=annual_loan_rate,
            ltv_ratio=ltv_ratio,
            loan_cap=loan_cap,
            include_opportunity_cost=include_opportunity_cost,
            opportunity_rate=opportunity_rate,
        )

    feasible_list = [v for v in results.values() if v["is_feasible"]]
    if feasible_list:
        best = min(feasible_list, key=lambda x: x["monthly_effective_cost"])
        worst_feasible = max(feasible_list, key=lambda x: x["monthly_effective_cost"])
        savings_vs_worst = round(
            worst_feasible["monthly_effective_cost"] - best["monthly_effective_cost"], 2
        )
    else:
        best = None
        savings_vs_worst = 0.0

    # 전세 vs 월세, 반전세 vs 월세 손익분기 금리
    breakeven_jeonse_vs_wolse = None
    breakeven_banjeonse_vs_wolse = None
    if "jeonse" in results and "wolse" in results:
        breakeven_jeonse_vs_wolse = calculate_breakeven_rate(
            results["jeonse"], results["wolse"], include_opportunity_cost
        )
    if "banjeonse" in results and "wolse" in results:
        breakeven_banjeonse_vs_wolse = calculate_breakeven_rate(
            results["banjeonse"], results["wolse"], include_opportunity_cost
        )

    # 금리 변화 곡선
    rate_curve = generate_rate_curve(
        options_spec=options_spec,
        cash=cash,
        monthly_income=monthly_income,
        ltv_ratio=ltv_ratio,
        loan_cap=loan_cap,
        include_opportunity_cost=include_opportunity_cost,
        opportunity_rate=opportunity_rate,
    )

    return {
        "inputs": {
            "cash": round(float(cash), 1),
            "monthly_income": round(float(monthly_income), 1),
            "annual_loan_rate": round(float(annual_loan_rate), 2),
            "ltv_ratio": ltv_ratio,
            "loan_cap": loan_cap,
            "include_opportunity_cost": include_opportunity_cost,
            "opportunity_rate": round(float(opportunity_rate), 2),
        },
        "options": results,
        "best_option": best["key"] if best else None,
        "best_option_label": best["label"] if best else "자금 부족 (대출 한도 초과)",
        "best_monthly_cost": best["monthly_effective_cost"] if best else None,
        "best_rir_percent": best["rir_percent"] if best else None,
        "savings_vs_worst": savings_vs_worst,
        "breakeven": {
            "jeonse_vs_wolse": breakeven_jeonse_vs_wolse,
            "banjeonse_vs_wolse": breakeven_banjeonse_vs_wolse,
        },
        "rate_curve": rate_curve,
    }
