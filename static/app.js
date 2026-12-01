(() => {
  const state = {
    macro: null,
    regions: [],
    presets: [],
    activePresetId: null,
    latestData: null,
    charts: {
      comparison: null,
      breakeven: null,
      region: null,
    },
  };

  const els = {
    statusBadge: document.getElementById("data-status-badge"),
    statusText: document.getElementById("data-status-text"),
    tickerBaseRate: document.getElementById("ticker-base-rate"),
    tickerPolicyRate: document.getElementById("ticker-policy-rate"),
    tickerIncome: document.getElementById("ticker-income"),
    tickerOppRate: document.getElementById("ticker-opp-rate"),
    tickerPeriod: document.getElementById("ticker-period"),
    presetButtons: document.getElementById("preset-buttons"),
    regionSelect: document.getElementById("region-select"),
    housingTypeSelect: document.getElementById("housing-type-select"),
    regionAreaDesc: document.getElementById("region-area-desc"),
    cashSlider: document.getElementById("cash-slider"),
    cashValue: document.getElementById("cash-value"),
    incomeSlider: document.getElementById("income-slider"),
    incomeValue: document.getElementById("income-value"),
    rateSlider: document.getElementById("rate-slider"),
    rateValue: document.getElementById("rate-value"),
    policyBadge: document.getElementById("policy-badge"),
    policyToggle: document.getElementById("policy-toggle"),
    oppToggle: document.getElementById("opp-toggle"),
    conclusionBadge: document.getElementById("conclusion-badge"),
    conclusionHeadline: document.getElementById("conclusion-headline"),
    conclusionSub: document.getElementById("conclusion-sub"),
    rirTrafficValue: document.getElementById("rir-traffic-value"),
    optionCards: document.getElementById("option-cards"),
    breakevenSummary: document.getElementById("breakeven-summary"),
    regionTableBody: document.getElementById("region-table-body"),
    metaSources: document.getElementById("metadata-sources"),
    metaPreprocessing: document.getElementById("metadata-preprocessing"),
    metaFinding: document.getElementById("metadata-finding"),
    metaLimitation: document.getElementById("metadata-limitation"),
    verificationLogBox: document.getElementById("verification-log-box"),
    copyFullLogBtn: document.getElementById("copy-full-log-btn"),
    copySummaryLogBtn: document.getElementById("copy-summary-log-btn"),
    copyToast: document.getElementById("copy-toast"),
    exportChartPngBtn: document.getElementById("export-chart-png-btn"),
    chatbotFab: document.getElementById("chatbot-fab"),
    chatbotPanel: document.getElementById("chatbot-panel"),
    chatbotClose: document.getElementById("chatbot-close"),
    chatbotContextBar: document.getElementById("chatbot-context-bar"),
    chatbotMessages: document.getElementById("chatbot-messages"),
    chatbotQuickChips: document.getElementById("chatbot-quick-chips"),
    chatbotForm: document.getElementById("chatbot-form"),
    chatbotInput: document.getElementById("chatbot-input"),
  };

  function fmtManwon(val) {
    if (val === null || val === undefined) return "-";
    return `${Number(val).toLocaleString("ko-KR", { maximumFractionDigits: 1 })}만원`;
  }

  function syncPolicySliderState() {
    const isPolicy = els.policyToggle.checked;
    els.rateSlider.disabled = isPolicy;
    els.policyBadge.classList.toggle("hidden", !isPolicy);
  }

  function updateSliderLabels() {
    els.cashValue.textContent = fmtManwon(els.cashSlider.value);
    els.incomeValue.textContent = fmtManwon(els.incomeSlider.value);
    els.rateValue.textContent = `${Number(els.rateSlider.value).toFixed(2)}%`;
    syncPolicySliderState();
  }

  function setupTabs() {
    const btns = document.querySelectorAll(".tab-btn");
    const panels = document.querySelectorAll(".tab-panel");
    btns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.tab;
        btns.forEach((b) => b.classList.remove("active"));
        panels.forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(target).classList.add("active");
      });
    });
  }

  function renderInitData(data) {
    state.macro = data.macro;
    state.regions = data.regions;
    state.presets = data.presets;

    const isVerified = data.data_status.mode === "verified";
    els.statusBadge.className = `status-badge ${isVerified ? "status-verified" : "status-sample"}`;
    els.statusText.textContent = data.data_status.badge_text;

    els.tickerBaseRate.textContent = `${data.macro.base_jeonse_loan_rate.toFixed(2)}%`;
    els.tickerPolicyRate.textContent = `${data.macro.policy_loan_rate.toFixed(2)}%`;
    els.tickerIncome.textContent = fmtManwon(data.macro.youth_median_income);
    els.tickerOppRate.textContent = `${data.macro.opportunity_deposit_rate.toFixed(2)}%`;
    els.tickerPeriod.textContent = data.macro.reference_period;

    els.regionSelect.innerHTML = "";
    data.regions.forEach((reg) => {
      const opt = document.createElement("option");
      opt.value = reg.region_code;
      opt.textContent = `${reg.region_name} (${reg.area_group})`;
      els.regionSelect.appendChild(opt);
    });

    // 좌측 패널 내 칩 형태 프리셋
    els.presetButtons.innerHTML = "";
    data.presets.forEach((preset, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `preset-chip ${idx === 0 ? "active" : ""}`;
      btn.dataset.presetId = preset.id;
      btn.title = preset.subtitle;
      btn.textContent = preset.title;
      btn.addEventListener("click", () => applyPreset(preset.id));
      els.presetButtons.appendChild(btn);
    });

    renderMetadata(data.metadata);

    if (data.presets.length > 0) {
      applyPreset(data.presets[0].id);
    } else {
      updateSliderLabels();
      runCalculation();
    }
  }

  function renderMetadata(meta) {
    els.metaSources.innerHTML = "";
    (meta.sources || []).forEach((src) => {
      const div = document.createElement("div");
      div.className = "source-item";
      div.innerHTML = `
        <strong>${src.name}</strong>
        <div>기간: ${src.period}</div>
        <div>범위: ${src.scope}</div>
      `;
      els.metaSources.appendChild(div);
    });
    els.metaPreprocessing.textContent = meta.preprocessing_notes || "-";
    els.metaFinding.textContent = meta.key_finding || "-";
    els.metaLimitation.textContent = meta.limitation || "-";
  }

  function applyPreset(presetId) {
    const preset = state.presets.find((p) => p.id === presetId);
    if (!preset) return;
    state.activePresetId = presetId;

    document.querySelectorAll(".preset-chip").forEach((b) => {
      b.classList.toggle("active", b.dataset.presetId === presetId);
    });

    els.regionSelect.value = preset.region_code;
    els.cashSlider.value = preset.cash;
    els.incomeSlider.value = preset.monthly_income;
    els.rateSlider.value = preset.annual_loan_rate;
    els.policyToggle.checked = Boolean(preset.use_policy_loan);
    els.oppToggle.checked = Boolean(preset.include_opportunity_cost);

    updateSliderLabels();
    runCalculation();
  }

  function clearActivePreset() {
    state.activePresetId = null;
    document.querySelectorAll(".preset-chip").forEach((b) => b.classList.remove("active"));
  }

  async function runCalculation() {
    const payload = {
      region_code: els.regionSelect.value,
      housing_type: els.housingTypeSelect ? els.housingTypeSelect.value : "all",
      cash: Number(els.cashSlider.value),
      monthly_income: Number(els.incomeSlider.value),
      annual_loan_rate: Number(els.rateSlider.value),
      use_policy_loan: els.policyToggle.checked,
      include_opportunity_cost: els.oppToggle.checked,
    };

    const res = await fetch("/api/calculate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.status === 401) {
      window.location.href = "/login";
      return;
    }
    if (!res.ok) return;

    const data = await res.json();
    state.latestData = data;

    const shareTxt =
      data.region.pure_jeonse_ratio_pct !== null && data.region.pure_jeonse_ratio_pct !== undefined
        ? ` · 순수전세 비중 ${data.region.pure_jeonse_ratio_pct}% (${data.region.sample_count}건)`
        : "";
    els.regionAreaDesc.textContent = `${data.region.area_group} · ${data.region.area_desc}${shareTxt}`;
    renderConclusion(data);
    renderTab1(data);
    renderTab2(data);
    renderTab3(data);
    renderVerificationLog(data);
    updateChatbotContext(data);
  }

  function renderRirTrafficLight(rirPercent) {
    const segs = document.querySelectorAll(".rir-seg");
    segs.forEach((s) => s.classList.remove("active"));

    if (rirPercent === null || rirPercent === undefined) {
      els.rirTrafficValue.textContent = "산출 불가";
      return;
    }

    let level = "burden";
    if (rirPercent <= 20.0) level = "safe";
    else if (rirPercent <= 30.0) level = "moderate";

    els.rirTrafficValue.textContent = `${rirPercent}%`;
    const activeSeg = document.querySelector(`.rir-seg[data-level="${level}"]`);
    if (activeSeg) activeSeg.classList.add("active");
  }

  function renderConclusion(data) {
    const r = data.result;
    const infeasibleNotes = Object.values(r.options)
      .filter((o) => !o.is_feasible)
      .map((o) => `${o.label}(현금 ${fmtManwon(o.shortfall)} 추가 필요)`);

    if (r.best_option) {
      els.conclusionBadge.textContent = `최적 선택지: ${r.best_option_label}`;
      els.conclusionHeadline.textContent =
        `${data.region.region_name} 기준, '${r.best_option_label}'가 월 ${fmtManwon(r.best_monthly_cost)} (RIR ${r.best_rir_percent}%)으로 가장 유리합니다.`;
      const be = r.breakeven.jeonse_vs_wolse;
      const beText = be !== null ? ` 전세-월세 손익분기 금리는 연 ${be}%입니다.` : "";
      const exclText = infeasibleNotes.length
        ? ` ※ 자금 부족 제외: ${infeasibleNotes.join(", ")}`
        : "";
      els.conclusionSub.textContent =
        `실행 가능한 대안 중 최고 비용 대비 월 ${fmtManwon(r.savings_vs_worst)}을 절감할 수 있습니다.${beText}${exclText}`;
      renderRirTrafficLight(r.best_rir_percent);
    } else {
      els.conclusionBadge.textContent = "자금/대출 한도 주의";
      els.conclusionHeadline.textContent =
        `${data.region.region_name} 기준, 현재 보유 현금과 대출 한도로 실행 가능한 선택지가 없습니다.`;
      els.conclusionSub.textContent = infeasibleNotes.length
        ? `자금 부족 내역: ${infeasibleNotes.join(", ")}`
        : "보유 현금을 늘리거나 보증금이 낮은 지역/유형을 선택해 보세요.";
      renderRirTrafficLight(null);
    }
  }

  function renderTab1(data) {
    const opts = data.result.options;
    const keys = ["jeonse", "banjeonse", "wolse"];
    const labels = keys.map((k) => opts[k].label);
    const costs = keys.map((k) => opts[k].monthly_effective_cost);
    const rirs = keys.map((k) => opts[k].rir_percent || 0);

    const ctx = document.getElementById("comparison-chart").getContext("2d");
    if (state.charts.comparison) state.charts.comparison.destroy();
    state.charts.comparison = new Chart(ctx, {
      data: {
        labels,
        datasets: [
          {
            type: "bar",
            label: "월 실질 주거비 (만원)",
            data: costs,
            backgroundColor: ["#2563eb", "#0ea5e9", "#64748b"],
            borderRadius: 8,
            yAxisID: "y",
          },
          {
            type: "line",
            label: "RIR (%)",
            data: rirs,
            borderColor: "#dc2626",
            backgroundColor: "#dc2626",
            borderWidth: 3,
            pointRadius: 5,
            yAxisID: "y1",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true,
            title: { display: true, text: "월 실질 주거비 (만원)" },
          },
          y1: {
            beginAtZero: true,
            position: "right",
            grid: { drawOnChartArea: false },
            title: { display: true, text: "RIR (%)" },
          },
        },
      },
    });

    els.optionCards.innerHTML = "";
    keys.forEach((k) => {
      const o = opts[k];
      const isBest = data.result.best_option === k;
      const card = document.createElement("div");
      card.className = `option-card ${isBest ? "is-best" : ""}`;
      card.innerHTML = `
        <div class="option-card-header">
          <span class="option-card-title">${o.label} ${isBest ? "★ 최적" : ""}</span>
          <span class="rir-pill rir-${o.rir_grade.level}">RIR ${o.rir_percent ?? "-"}% (${o.rir_grade.label})</span>
        </div>
        <div class="option-cost">월 ${fmtManwon(o.monthly_effective_cost)}</div>
        <ul class="option-meta-list">
          <li><span>보증금 / 월세</span><strong>${fmtManwon(o.deposit)} / ${fmtManwon(o.monthly_rent)}</strong></li>
          <li><span>실행 대출액</span><strong>${fmtManwon(o.loan_amount)}</strong></li>
          <li><span>월 대출 이자 (${o.annual_loan_rate}%)</span><strong>${fmtManwon(o.monthly_interest)}</strong></li>
          <li><span>월 기회비용</span><strong>${fmtManwon(o.monthly_opportunity_cost)}</strong></li>
        </ul>
        ${!o.is_feasible ? `<div class="shortfall-warn">자금 부족 (현금 ${fmtManwon(o.shortfall)} 추가 필요)</div>` : ""}
      `;
      els.optionCards.appendChild(card);
    });
  }

  function renderTab2(data) {
    const curve = data.result.rate_curve;
    const ctx = document.getElementById("breakeven-chart").getContext("2d");
    if (state.charts.breakeven) state.charts.breakeven.destroy();

    state.charts.breakeven = new Chart(ctx, {
      type: "line",
      data: {
        labels: curve.rates.map((r) => `${r.toFixed(1)}%`),
        datasets: [
          {
            label: "전세 월 실질 주거비",
            data: curve.series.jeonse,
            borderColor: "#2563eb",
            backgroundColor: "rgba(37, 99, 235, 0.1)",
            borderWidth: 3,
            tension: 0.2,
          },
          {
            label: "반전세 월 실질 주거비",
            data: curve.series.banjeonse,
            borderColor: "#059669",
            backgroundColor: "rgba(5, 150, 105, 0.1)",
            borderWidth: 3,
            tension: 0.2,
          },
          {
            label: "월세 월 실질 주거비",
            data: curve.series.wolse,
            borderColor: "#d97706",
            backgroundColor: "rgba(217, 119, 6, 0.1)",
            borderWidth: 3,
            borderDash: [6, 4],
            tension: 0.2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true,
            title: { display: true, text: "월 실질 주거비 (만원)" },
          },
          x: {
            title: { display: true, text: "연 대출 금리" },
          },
        },
      },
    });

    const beJ = data.result.breakeven.jeonse_vs_wolse;
    const beB = data.result.breakeven.banjeonse_vs_wolse;
    els.breakevenSummary.innerHTML = `
      <div class="card breakeven-card">
        <h4>전세 vs 월세 손익분기 금리</h4>
        <div class="breakeven-rate">${beJ !== null ? `연 ${beJ}%` : "교차점 없음"}</div>
        <p class="breakeven-desc">대출 금리가 이 수준보다 낮으면 전세가, 높으면 월세가 월 실질 주거비 면에서 유리합니다.</p>
      </div>
      <div class="card breakeven-card">
        <h4>반전세 vs 월세 손익분기 금리</h4>
        <div class="breakeven-rate">${beB !== null ? `연 ${beB}%` : "교차점 없음"}</div>
        <p class="breakeven-desc">고금리 국면에서는 전세보다 반전세·월세가 방어력을 갖는 구간을 확인할 수 있습니다.</p>
      </div>
    `;
  }

  function renderTab3(data) {
    const rows = data.regional_comparison || [];
    const ctx = document.getElementById("region-chart").getContext("2d");
    if (state.charts.region) state.charts.region.destroy();

    state.charts.region = new Chart(ctx, {
      type: "bar",
      data: {
        labels: rows.map((r) => r.region_name),
        datasets: [
          {
            label: "전세",
            data: rows.map((r) => r.jeonse_cost),
            backgroundColor: "#2563eb",
            borderRadius: 6,
          },
          {
            label: "반전세",
            data: rows.map((r) => r.banjeonse_cost),
            backgroundColor: "#059669",
            borderRadius: 6,
          },
          {
            label: "월세",
            data: rows.map((r) => r.wolse_cost),
            backgroundColor: "#d97706",
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true,
            title: { display: true, text: "월 실질 주거비 (만원)" },
          },
        },
      },
    });

    els.regionTableBody.innerHTML = "";
    rows.forEach((r) => {
      const tr = document.createElement("tr");
      const shareStr =
        r.pure_jeonse_ratio_pct !== null && r.pure_jeonse_ratio_pct !== undefined
          ? `${r.pure_jeonse_ratio_pct}%`
          : "샘플";
      tr.innerHTML = `
        <td><strong>${r.region_name}</strong></td>
        <td>${shareStr}</td>
        <td>${fmtManwon(r.jeonse_cost)} ${r.jeonse_feasible ? "" : "(자금부족)"}</td>
        <td>${fmtManwon(r.banjeonse_cost)}</td>
        <td>${fmtManwon(r.wolse_cost)}</td>
        <td><strong>${r.best_option_label}</strong></td>
        <td>${r.best_rir_percent !== null ? `${r.best_rir_percent}%` : "-"}</td>
      `;
      els.regionTableBody.appendChild(tr);
    });
  }

  function buildVerificationLogText(data, summaryOnly = false) {
    if (!data || !data.logs) return "로그 데이터가 없습니다.";
    const rawLog = data.logs.raw_verification || {};
    const trace = data.logs.realtime_trace || {};
    const rep = rawLog.representative_calculation || {};
    const clean = rawLog.cleaning_stats || {};

    const summaryLines = [
      "[대표 수치 검증 요약]",
      `- 실행 시각: ${rawLog.executed_at_kst || "-"}`,
      `- 분석 기간: ${rawLog.analysis_period || "-"} (소형 기준: 전용 ${rawLog.max_area_sqm ?? "-"}㎡ 이하)`,
      `- 유효 표본: 총 ${clean.total_valid ?? 0}건 (원본 ${clean.total_raw ?? 0}건 중 결측/이상치/면적초과 ${clean.removed_total ?? 0}건 제거)`,
      rep.formula_summary ? `- 원자료 대표 수식: ${rep.formula_summary}` : "- 원자료 대표 수식: (표본 없음)",
      `- 현재 화면 결론: ${trace.region_name} (${trace.housing_type}) · 현금 ${fmtManwon(trace.inputs?.cash)} · 소득 ${fmtManwon(trace.inputs?.monthly_income)} · 금리 ${trace.inputs?.annual_loan_rate}% → 최적 '${trace.best_option}' (월 ${fmtManwon(trace.best_monthly_cost)}, RIR ${trace.best_rir_percent}%)`,
    ];

    if (summaryOnly) {
      return summaryLines.join("\n");
    }

    const sourceLines = (rawLog.raw_sources || []).map(
      (s) => `  · ${s.source} | 기간: ${s.period} | 상태: ${s.status} | 원본 ${s.raw_count}건 → 유효 ${s.valid_count}건`
    );

    const stepLines = (trace.steps || []).map(
      (st) =>
        `  · [${st.option}] 보증금 ${st.deposit}만 / 월세 ${st.monthly_rent}만\n` +
        `    대출: ${st.loan_formula}\n` +
        `    이자: ${st.interest_formula}\n` +
        `    월 실질 주거비: ${st.effective_cost_formula}\n` +
        `    RIR: ${st.rir_numerator} / ${st.rir_denominator} × 100 = ${st.rir_percent}%` +
        (st.is_feasible ? "" : ` (자금 부족: ${st.shortfall}만원 추가 필요)`)
    );

    return [
      "============================================================",
      "1) 원자료 출처 & 수집 요약",
      "============================================================",
      `실행 시각(KST): ${rawLog.executed_at_kst || "-"}`,
      `분석 기간: ${rawLog.analysis_period || "-"} (전용 ${rawLog.max_area_sqm ?? "-"}㎡ 이하)`,
      `정제 통계: 원본 ${clean.total_raw ?? 0}건 -> 유효 ${clean.total_valid ?? 0}건 (결측 ${clean.removed_missing ?? 0}, 이상치 ${clean.removed_outlier ?? 0}, 면적초과 ${clean.removed_area_over_limit ?? 0})`,
      ...sourceLines,
      "",
      "============================================================",
      "2) 원자료 직접 계산 대표 수치 & 수식 검증 로그",
      "============================================================",
      rep.formula_summary || "(원자료 대표 수치 없음)",
      rep.pure_jeonse_denominator
        ? `  · 순수전세 비중(분자/분모): ${rep.pure_jeonse_numerator} / ${rep.pure_jeonse_denominator} = ${rep.pure_jeonse_ratio_pct}%`
        : "  · 순수전세 비중(분자/분모): 샘플 모드 (원자료 수집 후 산출)",
      `  · RIR 검증(분자/분모): ${rep.jeonse_rir_numerator ?? "-"} / ${rep.jeonse_rir_denominator ?? "-"} × 100 = ${rep.jeonse_rir_pct ?? "-"}%`,
      "",
      "============================================================",
      "3) 현재 화면 차트 / 계산 조건 스냅샷",
      "============================================================",
      `URL: ${window.location.href}`,
      `지역: ${trace.region_name} | 주택유형: ${trace.housing_type}`,
      `입력: 보유현금 ${fmtManwon(trace.inputs?.cash)}, 월소득 ${fmtManwon(trace.inputs?.monthly_income)}, 대출금리 ${trace.inputs?.annual_loan_rate}%, 기회비용 반영=${trace.inputs?.include_opportunity_cost}`,
      `결론: 최적 '${trace.best_option}' (월 ${fmtManwon(trace.best_monthly_cost)}, RIR ${trace.best_rir_percent}%) | 전세-월세 손익분기 금리: ${trace.breakeven_jeonse_vs_wolse ?? "-"}%`,
      ...stepLines,
    ].join("\n");
  }

  function renderVerificationLog(data) {
    if (!els.verificationLogBox) return;
    els.verificationLogBox.textContent = buildVerificationLogText(data, false);
  }

  async function copyToClipboard(text) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
      } else {
        const ta = document.createElement("textarea");
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
      }
      if (els.copyToast) {
        els.copyToast.classList.remove("hidden");
        setTimeout(() => els.copyToast.classList.add("hidden"), 2000);
      }
    } catch (err) {
      console.error("클립보드 복사 실패:", err);
    }
  }

  function setupExportAndLogActions() {
    if (els.copyFullLogBtn) {
      els.copyFullLogBtn.addEventListener("click", () => {
        const txt = buildVerificationLogText(state.latestData, false);
        copyToClipboard(txt);
      });
    }
    if (els.copySummaryLogBtn) {
      els.copySummaryLogBtn.addEventListener("click", () => {
        const txt = buildVerificationLogText(state.latestData, true);
        copyToClipboard(txt);
      });
    }
    if (els.exportChartPngBtn) {
      els.exportChartPngBtn.addEventListener("click", () => {
        if (!state.charts.comparison) return;
        const url = state.charts.comparison.toBase64Image("image/png", 1.0);
        const link = document.createElement("a");
        link.href = url;
        link.download = `youth-housing-chart-${Date.now()}.png`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      });
    }
  }

  function updateChatbotContext(data) {
    if (!data) return;
    const inp = data.result.inputs;
    const bestLabel = data.result.best_option_label;
    els.chatbotContextBar.textContent =
      `${data.region.region_name} · 현금 ${fmtManwon(inp.cash)} · 소득 ${fmtManwon(inp.monthly_income)} · 금리 ${inp.annual_loan_rate}% · 최적: ${bestLabel}`;
  }

  function appendChatMessage(text, sender) {
    const div = document.createElement("div");
    div.className = `chat-msg ${sender === "user" ? "chat-msg-user" : "chat-msg-bot"}`;
    div.textContent = text;
    els.chatbotMessages.appendChild(div);
    els.chatbotMessages.scrollTop = els.chatbotMessages.scrollHeight;
  }

  function sendChatMessage(rawText) {
    const text = (rawText || "").trim();
    if (!text) return;

    appendChatMessage(text, "user");
    els.chatbotInput.value = "";

    // 추후 AI API 연동 시 state.latestData 컨텍스트를 함께 전송할 예정
    const contextSnapshot = state.latestData
      ? {
          region: state.latestData.region.region_name,
          inputs: state.latestData.result.inputs,
          best_option: state.latestData.result.best_option_label,
        }
      : null;

    void contextSnapshot;
    appendChatMessage(
      "AI 챗봇 API 연동 대기 중입니다. (현재 설정된 조건은 정상 인식됨)",
      "bot"
    );
  }

  function setupChatbot() {
    els.chatbotFab.addEventListener("click", () => {
      els.chatbotPanel.classList.toggle("hidden");
      if (!els.chatbotPanel.classList.contains("hidden")) {
        els.chatbotInput.focus();
      }
    });

    els.chatbotClose.addEventListener("click", () => {
      els.chatbotPanel.classList.add("hidden");
    });

    els.chatbotQuickChips.querySelectorAll(".quick-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        sendChatMessage(chip.dataset.q || chip.textContent);
      });
    });

    els.chatbotForm.addEventListener("submit", (e) => {
      e.preventDefault();
      sendChatMessage(els.chatbotInput.value);
    });
  }

  function bindEvents() {
    [els.cashSlider, els.incomeSlider, els.rateSlider].forEach((slider) => {
      slider.addEventListener("input", () => {
        clearActivePreset();
        updateSliderLabels();
        runCalculation();
      });
    });

    els.regionSelect.addEventListener("change", () => {
      clearActivePreset();
      runCalculation();
    });

    if (els.housingTypeSelect) {
      els.housingTypeSelect.addEventListener("change", () => {
        runCalculation();
      });
    }

    els.policyToggle.addEventListener("change", () => {
      clearActivePreset();
      if (els.policyToggle.checked && state.macro) {
        els.rateSlider.value = state.macro.policy_loan_rate;
      } else if (state.macro) {
        els.rateSlider.value = state.macro.base_jeonse_loan_rate;
      }
      updateSliderLabels();
      runCalculation();
    });

    els.oppToggle.addEventListener("change", () => {
      clearActivePreset();
      runCalculation();
    });
  }

  async function init() {
    setupTabs();
    setupChatbot();
    setupExportAndLogActions();
    bindEvents();
    const res = await fetch("/api/init");
    if (res.status === 401) {
      window.location.href = "/login";
      return;
    }
    if (!res.ok) return;
    const data = await res.json();
    renderInitData(data);
  }

  init();
})();
