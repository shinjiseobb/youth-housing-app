(() => {
  const state = {
    macro: null,
    regions: [],
    presets: [],
    activePresetId: null,
    latestData: null,
    selectedRegionCode: "11620",
    activeSido: "서울특별시",
    searchQuery: "",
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
    regionPickerWrap: document.getElementById("region-picker-wrap"),
    regionPickerBtn: document.getElementById("region-picker-btn"),
    regionPickerLabel: document.getElementById("region-picker-label"),
    regionPopover: document.getElementById("region-popover"),
    regionSearchInput: document.getElementById("region-search-input"),
    sidoList: document.getElementById("sido-list"),
    districtList: document.getElementById("district-list"),
    housingTypeSelect: document.getElementById("housing-type-select"),
    mgmtFeeSelect: document.getElementById("mgmt-fee-select"),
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
    conclusionNaverBtn: document.getElementById("conclusion-naver-btn"),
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

  const BASE62_CHARS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

  const COLLECTED_REGION_CODES = new Set([
    "11620", "11440", "11590", "11200", "11680",
    "41117", "41135", "28237", "28177",
  ]);

  // 수도권 전체 시·군·구 (서울 25구 + 인천 10군·구 + 경기 31시·군 행정구 포함)
  const SUDOKWON_DISTRICTS = {
    "서울특별시": [
      { code: "11110", name: "종로구", lat: 37.5730, lng: 126.9794 },
      { code: "11140", name: "중구", lat: 37.5641, lng: 126.9979 },
      { code: "11170", name: "용산구", lat: 37.5326, lng: 126.9906 },
      { code: "11200", name: "성동구", lat: 37.5633, lng: 127.0371 },
      { code: "11215", name: "광진구", lat: 37.5385, lng: 127.0823 },
      { code: "11230", name: "동대문구", lat: 37.5744, lng: 127.0396 },
      { code: "11260", name: "중랑구", lat: 37.6066, lng: 127.0927 },
      { code: "11290", name: "성북구", lat: 37.5894, lng: 127.0167 },
      { code: "11305", name: "강북구", lat: 37.6396, lng: 127.0257 },
      { code: "11320", name: "도봉구", lat: 37.6688, lng: 127.0471 },
      { code: "11350", name: "노원구", lat: 37.6542, lng: 127.0568 },
      { code: "11380", name: "은평구", lat: 37.6027, lng: 126.9291 },
      { code: "11410", name: "서대문구", lat: 37.5791, lng: 126.9368 },
      { code: "11440", name: "마포구", lat: 37.5663, lng: 126.9019 },
      { code: "11470", name: "양천구", lat: 37.5169, lng: 126.8664 },
      { code: "11500", name: "강서구", lat: 37.5509, lng: 126.8495 },
      { code: "11530", name: "구로구", lat: 37.4954, lng: 126.8874 },
      { code: "11545", name: "금천구", lat: 37.4569, lng: 126.8955 },
      { code: "11560", name: "영등포구", lat: 37.5264, lng: 126.8962 },
      { code: "11590", name: "동작구", lat: 37.5124, lng: 126.9393 },
      { code: "11620", name: "관악구", lat: 37.4784, lng: 126.9516 },
      { code: "11650", name: "서초구", lat: 37.4837, lng: 127.0324 },
      { code: "11680", name: "강남구", lat: 37.5172, lng: 127.0473 },
      { code: "11710", name: "송파구", lat: 37.5145, lng: 127.1059 },
      { code: "11740", name: "강동구", lat: 37.5301, lng: 127.1238 },
    ],
    "인천광역시": [
      { code: "28110", name: "중구", lat: 37.4738, lng: 126.6217 },
      { code: "28140", name: "동구", lat: 37.4739, lng: 126.6432 },
      { code: "28177", name: "미추홀구", lat: 37.4636, lng: 126.6503 },
      { code: "28185", name: "연수구", lat: 37.4102, lng: 126.6784 },
      { code: "28200", name: "남동구", lat: 37.4473, lng: 126.7315 },
      { code: "28237", name: "부평구", lat: 37.5074, lng: 126.7218 },
      { code: "28245", name: "계양구", lat: 37.5374, lng: 126.7377 },
      { code: "28260", name: "서구", lat: 37.5454, lng: 126.6760 },
      { code: "28710", name: "강화군", lat: 37.7465, lng: 126.4881 },
      { code: "28720", name: "옹진군", lat: 37.4465, lng: 126.6367 },
    ],
    "경기도": [
      { code: "41111", name: "수원시 장안구", lat: 37.3039, lng: 127.0102 },
      { code: "41113", name: "수원시 권선구", lat: 37.2576, lng: 126.9718 },
      { code: "41115", name: "수원시 팔달구", lat: 37.2825, lng: 127.0200 },
      { code: "41117", name: "수원시 영통구", lat: 37.2596, lng: 127.0465 },
      { code: "41131", name: "성남시 수정구", lat: 37.4503, lng: 127.1456 },
      { code: "41133", name: "성남시 중원구", lat: 37.4316, lng: 127.1370 },
      { code: "41135", name: "성남시 분당구", lat: 37.3827, lng: 127.1189 },
      { code: "41461", name: "용인시 처인구", lat: 37.2343, lng: 127.2016 },
      { code: "41463", name: "용인시 기흥구", lat: 37.2804, lng: 127.1149 },
      { code: "41465", name: "용인시 수지구", lat: 37.3221, lng: 127.0977 },
      { code: "41281", name: "고양시 덕양구", lat: 37.6376, lng: 126.8321 },
      { code: "41285", name: "고양시 일산동구", lat: 37.6584, lng: 126.7749 },
      { code: "41287", name: "고양시 일산서구", lat: 37.6753, lng: 126.7506 },
      { code: "41271", name: "안산시 상록구", lat: 37.3012, lng: 126.8466 },
      { code: "41273", name: "안산시 단원구", lat: 37.3193, lng: 126.8122 },
      { code: "41171", name: "안양시 만안구", lat: 37.3865, lng: 126.9325 },
      { code: "41173", name: "안양시 동안구", lat: 37.3925, lng: 126.9511 },
      { code: "41590", name: "화성시", lat: 37.1995, lng: 126.8312 },
      { code: "41190", name: "부천시", lat: 37.5034, lng: 126.7660 },
      { code: "41360", name: "남양주시", lat: 37.6360, lng: 127.2165 },
      { code: "41220", name: "평택시", lat: 36.9921, lng: 127.1129 },
      { code: "41390", name: "시흥시", lat: 37.3801, lng: 126.8030 },
      { code: "41480", name: "파주시", lat: 37.7599, lng: 126.7802 },
      { code: "41150", name: "의정부시", lat: 37.7381, lng: 127.0337 },
      { code: "41570", name: "김포시", lat: 37.6152, lng: 126.7156 },
      { code: "41610", name: "광주시", lat: 37.4294, lng: 127.2551 },
      { code: "41210", name: "광명시", lat: 37.4786, lng: 126.8644 },
      { code: "41410", name: "군포시", lat: 37.3617, lng: 126.9352 },
      { code: "41450", name: "하남시", lat: 37.5393, lng: 127.2149 },
      { code: "41370", name: "오산시", lat: 37.1498, lng: 127.0772 },
      { code: "41630", name: "양주시", lat: 37.7853, lng: 127.0459 },
      { code: "41500", name: "이천시", lat: 37.2723, lng: 127.4350 },
      { code: "41310", name: "구리시", lat: 37.5943, lng: 127.1296 },
      { code: "41550", name: "안성시", lat: 37.0080, lng: 127.2797 },
      { code: "41650", name: "포천시", lat: 37.8949, lng: 127.2003 },
      { code: "41430", name: "의왕시", lat: 37.3449, lng: 126.9683 },
      { code: "41830", name: "양평군", lat: 37.4917, lng: 127.4876 },
      { code: "41670", name: "여주시", lat: 37.2983, lng: 127.6374 },
      { code: "41250", name: "동두천시", lat: 37.9035, lng: 127.0605 },
      { code: "41820", name: "가평군", lat: 37.8315, lng: 127.5095 },
      { code: "41290", name: "과천시", lat: 37.4292, lng: 126.9877 },
      { code: "41800", name: "연천군", lat: 38.0965, lng: 127.0750 },
    ],
  };

  function findDistrictByCode(code) {
    for (const [sido, list] of Object.entries(SUDOKWON_DISTRICTS)) {
      const found = list.find((d) => d.code === code);
      if (found) return { sido, ...found };
    }
    return { sido: "서울특별시", ...SUDOKWON_DISTRICTS["서울특별시"][20] };
  }

  const NAVER_REAL_ESTATE_TYPES = {
    all: "A01-A02-A05-A06-A07-C02-C01-C03",
    officetel: "A02",
    rowhouse: "C02",
    detached: "C01-C03",
    apt: "A01",
  };

  function encodeBase62Coord(val) {
    let num = Math.round(val * 1e7) + 2000000000;
    if (num <= 0) return "0";
    let encoded = "";
    while (num > 0) {
      encoded = BASE62_CHARS[num % 62] + encoded;
      num = Math.floor(num / 62);
    }
    return encoded;
  }

  function encodeNaverCenter(lat, lng) {
    return `${encodeBase62Coord(lng)}-${encodeBase62Coord(lat)}`;
  }

  function buildNaverLandUrl(optionKey) {
    const district = findDistrictByCode(state.selectedRegionCode);
    const housingType = els.housingTypeSelect?.value || "all";
    const data = state.latestData;
    const isCollected = COLLECTED_REGION_CODES.has(district.code);
    const opt = isCollected ? data?.result?.options?.[optionKey] : null;
    const inputs = data?.result?.inputs || {};

    const tradeType = optionKey === "jeonse" ? "B1" : "B2";
    const realEstateTypes = NAVER_REAL_ESTATE_TYPES[housingType] || NAVER_REAL_ESTATE_TYPES.all;

    const cash = Number(inputs.cash ?? els.cashSlider.value ?? 0);
    const loanCap = Number(inputs.loan_cap ?? (els.policyToggle.checked ? 12000 : 20000));
    const deposit = opt ? Number(opt.deposit || 0) : cash + loanCap;
    const monthlyRent = opt ? Number(opt.monthly_rent || 0) : 70;

    const maxDepositManwon = Math.max(1000, Math.min(deposit * 1.2, cash + loanCap));
    const warrantyMaxWon = Math.round(maxDepositManwon) * 10000;

    const params = new URLSearchParams({
      tradeTypes: tradeType,
      realEstateTypes,
      warrantyPrice: `0-${warrantyMaxWon}`,
      space: "0-60",
      center: encodeNaverCenter(district.lat, district.lng),
      zoom: "13",
    });

    if (tradeType === "B2") {
      const rentMaxWon = Math.max(30, Math.round(monthlyRent * 1.2)) * 10000;
      params.set("rentPrice", `0-${rentMaxWon}`);
    }

    const mgmtFeeManwon = els.mgmtFeeSelect ? els.mgmtFeeSelect.value : "";
    if (mgmtFeeManwon) {
      params.set("managementFee", `0-${Number(mgmtFeeManwon) * 10000}`);
    }

    return `https://fin.land.naver.com/map?${params.toString()}`;
  }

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

  function updatePickerLabel() {
    const d = findDistrictByCode(state.selectedRegionCode);
    els.regionPickerLabel.textContent = `📍 ${d.sido} ${d.name}`;
  }

  function renderSidoList() {
    els.sidoList.innerHTML = "";
    Object.keys(SUDOKWON_DISTRICTS).forEach((sido) => {
      const li = document.createElement("li");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `sido-item ${state.activeSido === sido ? "active" : ""}`;
      btn.textContent = sido;
      btn.addEventListener("click", () => {
        state.activeSido = sido;
        renderSidoList();
        renderDistrictList();
      });
      li.appendChild(btn);
      els.sidoList.appendChild(li);
    });
  }

  function renderDistrictList() {
    els.districtList.innerHTML = "";
    const q = state.searchQuery.trim().toLowerCase();

    let items = [];
    if (q) {
      Object.entries(SUDOKWON_DISTRICTS).forEach(([sido, list]) => {
        list.forEach((d) => {
          if (`${sido} ${d.name}`.toLowerCase().includes(q)) {
            items.push({ sido, ...d });
          }
        });
      });
    } else {
      const list = SUDOKWON_DISTRICTS[state.activeSido] || [];
      items = list.map((d) => ({ sido: state.activeSido, ...d }));
    }

    if (items.length === 0) {
      const empty = document.createElement("li");
      empty.className = "district-empty";
      empty.textContent = "검색 결과가 없습니다.";
      els.districtList.appendChild(empty);
      return;
    }

    items.forEach((item) => {
      const li = document.createElement("li");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `district-item ${state.selectedRegionCode === item.code ? "active" : ""}`;
      const isCollected = COLLECTED_REGION_CODES.has(item.code);
      const labelTxt = q ? `${item.sido.replace("특별시", "").replace("광역시", "")} ${item.name}` : item.name;
      btn.innerHTML = `
        <span>${labelTxt}</span>
        ${isCollected ? '<span class="rir-collected-badge">★ RIR 분석</span>' : ""}
      `;
      btn.addEventListener("click", () => {
        selectRegionCode(item.code);
        closeRegionPopover();
        clearActivePreset();
        runCalculation();
      });
      li.appendChild(btn);
      els.districtList.appendChild(li);
    });
  }

  function selectRegionCode(code) {
    const d = findDistrictByCode(code);
    state.selectedRegionCode = d.code;
    state.activeSido = d.sido;
    updatePickerLabel();
    renderSidoList();
    renderDistrictList();
  }

  function openRegionPopover() {
    els.regionPopover.classList.remove("hidden");
    els.regionPickerBtn.setAttribute("aria-expanded", "true");
    state.searchQuery = "";
    if (els.regionSearchInput) {
      els.regionSearchInput.value = "";
      els.regionSearchInput.focus();
    }
    renderSidoList();
    renderDistrictList();
  }

  function closeRegionPopover() {
    els.regionPopover.classList.add("hidden");
    els.regionPickerBtn.setAttribute("aria-expanded", "false");
  }

  function setupRegionPicker() {
    els.regionPickerBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      if (els.regionPopover.classList.contains("hidden")) {
        openRegionPopover();
      } else {
        closeRegionPopover();
      }
    });

    if (els.regionPopover) {
      els.regionPopover.addEventListener("click", (e) => {
        e.stopPropagation();
      });
    }

    if (els.regionSearchInput) {
      els.regionSearchInput.addEventListener("input", (e) => {
        state.searchQuery = e.target.value;
        renderDistrictList();
      });
    }

    document.addEventListener("click", (e) => {
      if (els.regionPickerWrap && !els.regionPickerWrap.contains(e.target)) {
        closeRegionPopover();
      }
    });

    selectRegionCode(state.selectedRegionCode);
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

    selectRegionCode(preset.region_code);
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
    const isCollected = COLLECTED_REGION_CODES.has(state.selectedRegionCode);
    const payload = {
      region_code: isCollected ? state.selectedRegionCode : "11620",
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

    if (!isCollected) {
      const d = findDistrictByCode(state.selectedRegionCode);
      els.regionAreaDesc.textContent = "실거래 미수집 지역 — 네이버 부동산 맞춤 매물 탐색 가능";
      renderUncollectedConclusion(d);
      renderTab1(data, false);
      renderTab2(data);
      renderTab3(data);
      renderVerificationLog(data);
      updateChatbotContext(data, d);
      return;
    }

    const shareTxt =
      data.region.pure_jeonse_ratio_pct !== null && data.region.pure_jeonse_ratio_pct !== undefined
        ? ` · 순수전세 비중 ${data.region.pure_jeonse_ratio_pct}% (${data.region.sample_count}건)`
        : "";
    els.regionAreaDesc.textContent = `${data.region.area_group} · ${data.region.area_desc}${shareTxt}`;
    renderConclusion(data);
    renderTab1(data, true);
    renderTab2(data);
    renderTab3(data);
    renderVerificationLog(data);
    updateChatbotContext(data, null);
  }

  function renderRirTrafficLight(rirPercent) {
    const segs = document.querySelectorAll(".rir-seg");
    segs.forEach((s) => s.classList.remove("active"));

    if (rirPercent === null || rirPercent === undefined) {
      els.rirTrafficValue.textContent = "미수집 지역";
      return;
    }

    let level = "burden";
    if (rirPercent <= 20.0) level = "safe";
    else if (rirPercent <= 30.0) level = "moderate";

    els.rirTrafficValue.textContent = `${rirPercent}%`;
    const activeSeg = document.querySelector(`.rir-seg[data-level="${level}"]`);
    if (activeSeg) activeSeg.classList.add("active");
  }

  function renderUncollectedConclusion(district) {
    els.conclusionBadge.textContent = "실거래 미수집 지역";
    if (els.conclusionNaverBtn) {
      els.conclusionNaverBtn.href = buildNaverLandUrl("wolse");
      els.conclusionNaverBtn.classList.remove("hidden");
    }
    els.conclusionHeadline.textContent =
      `${district.sido} ${district.name} — 실거래 미수집 지역 (네이버 부동산 맞춤 매물 탐색 가능)`;
    els.conclusionSub.textContent =
      "보유 현금·대출 한도·주택 유형·관리비 상한 조건이 네이버 부동산 매물 필터에 자동 반영됩니다. (하단 차트는 기준 지역 참고용)";
    renderRirTrafficLight(null);
  }

  function renderConclusion(data) {
    const r = data.result;
    const infeasibleNotes = Object.values(r.options)
      .filter((o) => !o.is_feasible)
      .map((o) => `${o.label}(현금 ${fmtManwon(o.shortfall)} 추가 필요)`);

    if (r.best_option) {
      els.conclusionBadge.textContent = `최적 선택지: ${r.best_option_label}`;
      if (els.conclusionNaverBtn) {
        els.conclusionNaverBtn.href = buildNaverLandUrl(r.best_option);
        els.conclusionNaverBtn.classList.remove("hidden");
      }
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
      if (els.conclusionNaverBtn) {
        els.conclusionNaverBtn.classList.add("hidden");
      }
      els.conclusionHeadline.textContent =
        `${data.region.region_name} 기준, 현재 보유 현금과 대출 한도로 실행 가능한 선택지가 없습니다.`;
      els.conclusionSub.textContent = infeasibleNotes.length
        ? `자금 부족 내역: ${infeasibleNotes.join(", ")}`
        : "보유 현금을 늘리거나 보증금이 낮은 지역/유형을 선택해 보세요.";
      renderRirTrafficLight(null);
    }
  }

  function renderTab1(data, isCollected = true) {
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
      const isBest = isCollected && data.result.best_option === k;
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
        <a class="naver-land-card-btn" href="${buildNaverLandUrl(k)}" target="_blank" rel="noopener noreferrer">매물 보기 ↗</a>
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

  function updateChatbotContext(data, uncollectedDistrict) {
    if (!data) return;
    const inp = data.result.inputs;
    if (uncollectedDistrict) {
      els.chatbotContextBar.textContent =
        `${uncollectedDistrict.sido} ${uncollectedDistrict.name} (미수집) · 현금 ${fmtManwon(inp.cash)} · 소득 ${fmtManwon(inp.monthly_income)} · 금리 ${inp.annual_loan_rate}%`;
      return;
    }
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

  function refreshNaverLinksOnly() {
    if (!state.latestData) return;
    const isCollected = COLLECTED_REGION_CODES.has(state.selectedRegionCode);
    if (!isCollected) {
      const d = findDistrictByCode(state.selectedRegionCode);
      renderUncollectedConclusion(d);
    } else {
      renderConclusion(state.latestData);
    }
    renderTab1(state.latestData, isCollected);
  }

  function bindEvents() {
    [els.cashSlider, els.incomeSlider, els.rateSlider].forEach((slider) => {
      slider.addEventListener("input", () => {
        clearActivePreset();
        updateSliderLabels();
        runCalculation();
      });
    });

    if (els.housingTypeSelect) {
      els.housingTypeSelect.addEventListener("change", () => {
        runCalculation();
      });
    }

    if (els.mgmtFeeSelect) {
      els.mgmtFeeSelect.addEventListener("change", () => {
        refreshNaverLinksOnly();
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
    setupRegionPicker();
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
