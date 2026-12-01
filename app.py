import hmac
import logging
import os
import secrets
from typing import Any, Dict
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from dotenv import load_dotenv

from data_loader import (
    get_data_status,
    get_housing_type_options,
    get_macro_indicators,
    get_methodology_metadata,
    get_presets,
    get_region_by_code,
    get_regional_housing_data,
    get_verification_logs,
)
from ecos_client import fetch_ecos_rates
from housing_calc import compare_housing_options

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

_PUBLIC_PATHS = {"/login", "/logout", "/health"}


@app.before_request
def require_authentication():
    """비로그인 사용자의 모든 페이지 및 API 접근을 차단한다."""
    path = request.path
    if path in _PUBLIC_PATHS or path.startswith("/static/"):
        return None
    if session.get("authenticated") is True:
        return None
    if path.startswith("/api/"):
        return jsonify({"error": "Unauthorized", "message": "로그인이 필요합니다."}), 401
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    """4자리 사이트 접속 비밀번호 인증 화면 및 검증 처리."""
    if session.get("authenticated") is True:
        return redirect(url_for("index"))

    error = None
    if request.method == "POST":
        submitted = request.form.get("password", "").strip()
        expected = os.getenv("SITE_PASSWORD", "0301")
        if hmac.compare_digest(submitted.encode("utf-8"), expected.encode("utf-8")):
            session["authenticated"] = True
            logger.info("[AUTH] 로그인 성공")
            return redirect(url_for("index"))
        logger.warning("[AUTH] 로그인 실패 (잘못된 비밀번호)")
        error = "비밀번호가 올바르지 않습니다. 다시 확인해 주세요."
        return render_template("login.html", error=error), 401

    return render_template("login.html", error=error)


@app.route("/logout", methods=["GET", "POST"])
def logout():
    """세션을 비우고 로그인 화면으로 이동한다."""
    session.clear()
    logger.info("[AUTH] 로그아웃 처리")
    return redirect(url_for("login"))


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
    has_officetel_key = _is_key_configured(
        "MOLIT_OFFICETEL_API_KEY", "your_molit_officetel_decoding_key_here"
    )
    has_rowhouse_key = _is_key_configured(
        "MOLIT_ROWHOUSE_API_KEY", "your_molit_rowhouse_decoding_key_here"
    )
    has_detached_key = _is_key_configured(
        "MOLIT_DETACHED_API_KEY", "your_molit_detached_decoding_key_here"
    )
    has_apt_key = _is_key_configured(
        "MOLIT_APT_API_KEY", "your_molit_apt_decoding_key_here"
    )
    has_ecos_key = _is_key_configured("ECOS_API_KEY", "your_ecos_api_key_here")

    logger.info(
        "[REQUEST] GET /health (officetel=%s, rowhouse=%s, detached=%s, apt=%s, ecos=%s)",
        has_officetel_key,
        has_rowhouse_key,
        has_detached_key,
        has_apt_key,
        has_ecos_key,
    )
    return jsonify({
        "status": "ok",
        "service": "youth-housing-app",
        "has_molit_officetel_key": has_officetel_key,
        "has_molit_rowhouse_key": has_rowhouse_key,
        "has_molit_detached_key": has_detached_key,
        "has_molit_apt_key": has_apt_key,
        "has_ecos_key": has_ecos_key,
    }), 200


@app.route("/api/init", methods=["GET"])
def api_init():
    """초기 화면 구성을 위한 데이터 상태, 기준 지표, 지역 목록, 주택유형, 프리셋, 메타데이터를 반환한다."""
    return jsonify({
        "data_status": get_data_status(),
        "macro": get_macro_indicators(),
        "regions": get_regional_housing_data(),
        "housing_types": get_housing_type_options(),
        "presets": get_presets(),
        "metadata": get_methodology_metadata(),
    }), 200


@app.route("/api/refresh-rates", methods=["POST", "GET"])
def api_refresh_rates():
    """ECOS API로 최신 기준금리·전세대출금리·정기예금금리를 조회해 반환한다."""
    res = fetch_ecos_rates()
    status_code = 200 if res.get("ok") else 400
    return jsonify(res), status_code


def _build_realtime_trace(region: Dict[str, Any], housing_type: str, result: Dict[str, Any]) -> Dict[str, Any]:
    """현재 사용자 입력 조건에 따른 계산 단계별 수치 트레이스를 생성한다."""
    inp = result["inputs"]
    steps = []
    for key in ("jeonse", "banjeonse", "wolse"):
        opt = result["options"][key]
        steps.append({
            "option": opt["label"],
            "deposit": opt["deposit"],
            "monthly_rent": opt["monthly_rent"],
            "loan_amount": opt["loan_amount"],
            "loan_formula": f"min(max(0, {opt['deposit']} - {inp['cash']}), {opt['effective_loan_limit']}) = {opt['loan_amount']}만원",
            "interest_formula": f"{opt['loan_amount']} × ({inp['annual_loan_rate']}% / 12) = {opt['monthly_interest']}만원",
            "opportunity_cost": opt["monthly_opportunity_cost"],
            "effective_cost_formula": f"{opt['monthly_rent']} + {opt['monthly_interest']} + {opt['monthly_opportunity_cost']} = {opt['monthly_effective_cost']}만원",
            "rir_numerator": opt["monthly_effective_cost"],
            "rir_denominator": inp["monthly_income"],
            "rir_percent": opt["rir_percent"],
            "is_feasible": opt["is_feasible"],
            "shortfall": opt["shortfall"],
        })
    return {
        "region_name": region["region_name"],
        "housing_type": housing_type,
        "inputs": inp,
        "best_option": result["best_option_label"],
        "best_monthly_cost": result["best_monthly_cost"],
        "best_rir_percent": result["best_rir_percent"],
        "breakeven_jeonse_vs_wolse": result["breakeven"]["jeonse_vs_wolse"],
        "steps": steps,
    }


@app.route("/api/logs", methods=["GET"])
def api_logs():
    """원자료 수집 및 검증 로그를 반환한다."""
    return jsonify({
        "data_status": get_data_status(),
        "verification_logs": get_verification_logs(),
    }), 200


@app.route("/api/calculate", methods=["POST"])
def api_calculate():
    """사용자 조건(보유 현금, 월 소득, 금리, 주택유형, 정책금리/기회비용 토글, 지역)으로 주거비·RIR·손익분기·지역비교를 계산한다."""
    payload = request.get_json(silent=True) or {}
    macro = get_macro_indicators()

    region_code = str(payload.get("region_code", "11620"))
    housing_type = str(payload.get("housing_type", "all"))
    region = get_region_by_code(region_code, housing_type=housing_type)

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
    for reg in get_regional_housing_data(housing_type=housing_type):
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
            "sample_count": reg.get("sample_count"),
            "pure_jeonse_ratio_pct": reg.get("pure_jeonse_ratio_pct"),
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
            "housing_type": housing_type,
            "sample_count": region.get("sample_count"),
            "pure_jeonse_ratio_pct": region.get("pure_jeonse_ratio_pct"),
        },
        "result": main_result,
        "regional_comparison": regional_comparison,
        "logs": {
            "raw_verification": get_verification_logs(),
            "realtime_trace": _build_realtime_trace(region, housing_type, main_result),
        },
    }), 200


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    port = int(os.getenv("PORT", "5000"))
    logger.info("[START] Flask 서버 구동: http://127.0.0.1:%d (debug=%s)", port, debug_mode)
    app.run(host="127.0.0.1", port=port, debug=debug_mode)
