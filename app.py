import os
import logging
from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv

from data_loader import (
    get_data_status,
    get_macro_indicators,
    get_methodology_metadata,
    get_presets,
    get_region_by_code,
    get_regional_housing_data,
)
from housing_calc import compare_housing_options

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)


def _is_key_configured(env_name: str, placeholder: str) -> bool:
    """환경변수 API Key가 실제 값으로 설정되었는지 여부만 안전하게 판별한다."""
    val = os.getenv(env_name, "").strip()
    return bool(val and val != placeholder and len(val) > 5)


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/health", methods=["GET"])
def health():
    """서버 상태 및 공공 API Key 설정 여부만 boolean으로 반환 (키 값 노출 금지)"""
    has_molit_key = _is_key_configured("MOLIT_API_KEY", "your_molit_api_key_here")
    has_kosis_key = _is_key_configured("KOSIS_API_KEY", "your_kosis_api_key_here")
    has_ecos_key = _is_key_configured("ECOS_API_KEY", "your_ecos_api_key_here")

    logger.info(
        "[REQUEST] GET /health (molit=%s, kosis=%s, ecos=%s)",
        has_molit_key,
        has_kosis_key,
        has_ecos_key,
    )
    return jsonify({
        "status": "ok",
        "service": "youth-housing-app",
        "has_molit_key": has_molit_key,
        "has_kosis_key": has_kosis_key,
        "has_ecos_key": has_ecos_key,
    }), 200


@app.route("/api/init", methods=["GET"])
def api_init():
    """초기 화면 구성을 위한 데이터 상태, 기준 지표, 지역 목록, 프리셋, 메타데이터를 반환한다."""
    return jsonify({
        "data_status": get_data_status(),
        "macro": get_macro_indicators(),
        "regions": get_regional_housing_data(),
        "presets": get_presets(),
        "metadata": get_methodology_metadata(),
    }), 200


@app.route("/api/calculate", methods=["POST"])
def api_calculate():
    """사용자 조건(보유 현금, 월 소득, 금리, 정책금리/기회비용 토글, 지역)으로 주거비·RIR·손익분기·지역비교를 계산한다."""
    payload = request.get_json(silent=True) or {}
    macro = get_macro_indicators()

    region_code = str(payload.get("region_code", "11620"))
    region = get_region_by_code(region_code)

    cash = float(payload.get("cash", 3000.0))
    monthly_income = float(payload.get("monthly_income", macro["youth_median_income"]))
    use_policy_loan = bool(payload.get("use_policy_loan", False))
    include_opportunity_cost = bool(payload.get("include_opportunity_cost", False))
    opportunity_rate = float(
        payload.get("opportunity_rate", macro["opportunity_deposit_rate"])
    )

    if use_policy_loan:
        annual_loan_rate = float(
            payload.get("annual_loan_rate", macro["policy_loan_rate"])
        )
        loan_cap = float(macro["policy_loan_cap"])
    else:
        annual_loan_rate = float(
            payload.get("annual_loan_rate", macro["base_jeonse_loan_rate"])
        )
        loan_cap = float(macro["general_loan_cap"])

    ltv_ratio = float(macro.get("ltv_ratio", 0.8))

    options_spec = {
        "jeonse": region["jeonse"],
        "banjeonse": region["banjeonse"],
        "wolse": region["wolse"],
    }

    main_result = compare_housing_options(
        options_spec=options_spec,
        cash=cash,
        monthly_income=monthly_income,
        annual_loan_rate=annual_loan_rate,
        ltv_ratio=ltv_ratio,
        loan_cap=loan_cap,
        include_opportunity_cost=include_opportunity_cost,
        opportunity_rate=opportunity_rate,
    )

    # 탭 3: 수도권 전체 지역 비교 동시 산출
    regional_comparison = []
    for reg in get_regional_housing_data():
        reg_spec = {
            "jeonse": reg["jeonse"],
            "banjeonse": reg["banjeonse"],
            "wolse": reg["wolse"],
        }
        reg_comp = compare_housing_options(
            options_spec=reg_spec,
            cash=cash,
            monthly_income=monthly_income,
            annual_loan_rate=annual_loan_rate,
            ltv_ratio=ltv_ratio,
            loan_cap=loan_cap,
            include_opportunity_cost=include_opportunity_cost,
            opportunity_rate=opportunity_rate,
        )
        regional_comparison.append({
            "region_code": reg["region_code"],
            "region_name": reg["region_name"],
            "area_group": reg["area_group"],
            "best_option": reg_comp["best_option"],
            "best_option_label": reg_comp["best_option_label"],
            "best_monthly_cost": reg_comp["best_monthly_cost"],
            "best_rir_percent": reg_comp["best_rir_percent"],
            "jeonse_cost": reg_comp["options"]["jeonse"]["monthly_effective_cost"],
            "banjeonse_cost": reg_comp["options"]["banjeonse"]["monthly_effective_cost"],
            "wolse_cost": reg_comp["options"]["wolse"]["monthly_effective_cost"],
            "jeonse_feasible": reg_comp["options"]["jeonse"]["is_feasible"],
        })

    return jsonify({
        "region": {
            "region_code": region["region_code"],
            "region_name": region["region_name"],
            "area_group": region["area_group"],
            "area_desc": region["area_desc"],
        },
        "result": main_result,
        "regional_comparison": regional_comparison,
    }), 200


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    port = int(os.getenv("PORT", "5000"))
    logger.info("[START] Flask 서버 구동: http://127.0.0.1:%d (debug=%s)", port, debug_mode)
    app.run(host="127.0.0.1", port=port, debug=debug_mode)
