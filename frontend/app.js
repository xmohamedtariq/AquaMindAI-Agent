/* ========================================================================== */
/* AQUAMIND | AI AGENT — PURE PRECISION Frontend Controller                   */
/* Wires all existing FastAPI routes + 4 competitive-edge modules.            */
/* ========================================================================== */

const USD_TO_AED = 3.6725;
const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];

const state = {
  lang: localStorage.getItem('aquamind_lang') || 'en',
  currency: localStorage.getItem('aquamind_currency') || 'USD',
  theme: localStorage.getItem('aquamind_theme') || 'light',
  entered: sessionStorage.getItem('aquamind_entered') === '1',
  activeTab: 'operations',
  activePreset: 'cooling',
  activeScenario: 'delay_cip_14d',
  auditChain: [],
};

const I18N = {
  en: {
    slogan: 'PURE PRECISION',
    entrySubtitle: 'AI AGENT · PURE PRECISION',
    signInHeading: 'Sign in',
    signInLead: 'Read-Only Advisory Prototype · Dubai Championship',
    emailLabel: 'Email',
    emailRequired: 'Please enter a demo email address.',
    passwordLabel: 'Password',
    signInBtn: 'Sign In',
    orLabel: 'or',
    judgeDemoBtn: 'Continue as Judge / Guest Demo',
    entryDemoNote: 'Prototype Demo Access — authentication is for demo navigation only.',
    entryFooter: 'READ-ONLY ADVISORY · Simulated Baseline Data · No PLC/SCADA write access.',
    readOnlyPill: 'READ-ONLY ADVISORY',
    simulatedPill: 'SIMULATED DATA',
    exportReport: 'Export Lab Report',
    entryViewBtn: 'Entry View',
    tabOps: 'Operations & Diagnosis',
    tabMarine: 'Marine Intake & Sensors',
    tabForecast: 'Forecast & What-If',
    tabRoi: 'ROI & Carbon ESG',
    tabAudit: 'Audit & Safety',
    opsSub: 'ASTM D4516-style normalization, agent execution trace, and Day-1 CSV shift screening.',
    kpiRawFlow: 'Raw Flow Δ',
    kpiNormFlow: 'Normalized Δ',
    kpiWrongCip: 'Wrong-CIP Risk',
    kpiSavings: 'Est. Annual Savings',
    presetsTitle: 'One-Click Scenario Presets',
    presetCooling: 'Cooling-Only False Alarm',
    presetDecline: 'True Membrane Decline',
    presetTurbidity: 'High Intake Turbidity',
    presetInjection: 'Prompt Injection Test',
    traceTitle: 'Agent Execution Trace (6-Step)',
    chartTitle: 'Raw vs. Normalized Flow (m³/h)',
    advisoryTitle: 'Agent Advisory & Human-in-the-Loop',
    btnApprove: 'Approve Recommendation',
    btnHold: 'Hold & Investigate',
    btnEscalate: 'Escalate to Engineering',
    csvTitle: 'Day-1 CSV Shift Diagnostic (No 12-Month History Needed)',
    csvSub: 'Upload 1–500 rows (≤ 1 MB) for instant cooling-vs-fouling, cross-stage root cause, and prompt-injection screening.',
    analyzeCsv: 'Analyze Shift CSV',
    downloadSampleCsv: 'Download Sample Shift CSV',
    marineSub: 'Cross-stage root cause chain, sensor plausibility screening, and virtual soft sensors.',
    runScreen: 'Run Screening',
    crossStageTitle: 'Cross-Stage Root Cause Chain (Intake → DMF/SDI → Cartridge → RO Membrane)',
  },
  ar: {
    slogan: 'نقاء دقيق',
    entrySubtitle: 'وكيل ذكاء اصطناعي · نقاء دقيق',
    signInHeading: 'تسجيل الدخول',
    signInLead: 'نموذج استشاري للقراءة فقط · بطولة دبي',
    emailLabel: 'البريد الإلكتروني',
    emailRequired: 'يرجى إدخال بريد إلكتروني تجريبي.',
    passwordLabel: 'كلمة المرور',
    signInBtn: 'دخول',
    orLabel: 'أو',
    judgeDemoBtn: 'الدخول كمحكّم / عرض تجريبي مباشر',
    entryDemoNote: 'وصول تجريبي للعرض فقط — المصادقة للتنقل بين الشاشات.',
    entryFooter: 'وضع استشاري للقراءة فقط · بيانات محاكاة · لا يوجد تحكم فعلي في PLC/SCADA.',
    readOnlyPill: 'استشارة للقراءة فقط',
    simulatedPill: 'بيانات محاكاة',
    exportReport: 'تصدير التقرير',
    entryViewBtn: 'شاشة الدخول',
    tabOps: 'التشغيل والتشخيص',
    tabMarine: 'مأخذ المياه والمستشعرات',
    tabForecast: 'التنبؤ والسيناريوهات',
    tabRoi: 'العائد والكربون',
    tabAudit: 'التدقيق والسلامة',
    opsSub: 'تطبيع الأداء وفق ASTM D4516 وتتبع التنفيذ وفحص ملف CSV اليومي.',
    kpiRawFlow: 'تغيّر التدفق الخام',
    kpiNormFlow: 'التدفق المعياري Δ',
    kpiWrongCip: 'خطر الغسيل الخاطئ',
    kpiSavings: 'الوفورات السنوية التقديرية',
    presetsTitle: 'سيناريوهات تشغيلية سريعة',
    presetCooling: 'إنذار كاذب بسبب التبريد',
    presetDecline: 'انخفاض حقيقي للأغشية',
    presetTurbidity: 'ارتفاع عكارة المأخذ',
    presetInjection: 'اختبار حقن الأوامر',
    traceTitle: 'تتبع تنفيذ الوكيل (6 خطوات)',
    chartTitle: 'التدفق الخام مقابل المعياري (m³/h)',
    advisoryTitle: 'التوصية الاستشارية واعتماد المهندس',
    btnApprove: 'اعتماد التوصية',
    btnHold: 'تعليق ومراجعة',
    btnEscalate: 'تصعيد للهندسة',
    csvTitle: 'تشخيص ملف CSV لليوم الأول (بدون 12 شهراً من البيانات)',
    csvSub: 'ارفع ملفاً من 1 إلى 500 صف (≤ 1 ميجابايت) للفحص الفوري للقراءة فقط.',
    analyzeCsv: 'تحليل ملف CSV',
    downloadSampleCsv: 'تحميل ملف CSV تجريبي',
    marineSub: 'سلسلة السبب الجذري عبر المراحل وفحص سلامة المستشعرات والمستشعرات الافتراضية.',
    runScreen: 'تشغيل الفحص',
    crossStageTitle: 'سلسلة السبب الجذري (المأخذ ← الترشيح/SDI ← الخراطيش ← أغشية RO)',
  },
};

const PRESETS = {
  cooling: {
    rawDelta: '-15.9%',
    normDelta: '0.0%',
    wrongCip: 'HIGH',
    wrongCipCls: 'status-amber',
    rawSeries: [45.0, 44.2, 43.1, 41.8, 40.2, 39.0, 37.9],
    normSeries: [45.0, 45.0, 44.9, 45.0, 45.1, 45.0, 45.0],
    advisory: 'Raw permeate flow dropped -15.9% while ASTM D4516 normalized flow remained steady at 0.0%. Likely feedwater cooling effect — do NOT authorize CIP before confirming temperature normalization.',
    confidencePayload: { provided_fields: 8, expected_fields: 8, sensor_health_passed: 4, sensor_health_total: 4, has_conflicting_signals: false, injection_blocked: false },
    traceStatus: 'PASS',
  },
  decline: {
    rawDelta: '-12.4%',
    normDelta: '-8.2%',
    wrongCip: 'LOW',
    wrongCipCls: 'status-mint',
    rawSeries: [45.0, 44.0, 43.0, 42.1, 41.2, 40.3, 39.4],
    normSeries: [45.0, 44.4, 43.7, 43.0, 42.4, 41.8, 41.3],
    advisory: 'Both raw (-12.4%) and normalized flow (-8.2%) declined beyond the -5% review threshold. Verify sensor calibration and upstream pretreatment SDI before scheduling engineering CIP review.',
    confidencePayload: { provided_fields: 7, expected_fields: 8, sensor_health_passed: 4, sensor_health_total: 4, has_conflicting_signals: false, injection_blocked: false },
    traceStatus: 'WARN',
  },
  turbidity: {
    rawDelta: '-9.1%',
    normDelta: '-4.8%',
    wrongCip: 'MODERATE',
    wrongCipCls: 'status-amber',
    rawSeries: [45.0, 44.6, 44.1, 43.2, 42.1, 41.5, 40.9],
    normSeries: [45.0, 44.8, 44.5, 44.1, 43.6, 43.1, 42.8],
    advisory: 'Elevated marine intake turbidity detected upstream. Check DMF backwash logs, SDI15, and cartridge filter ΔP before attributing loss solely to RO membranes.',
    confidencePayload: { provided_fields: 6, expected_fields: 8, sensor_health_passed: 4, sensor_health_total: 4, has_conflicting_signals: true, injection_blocked: false },
    traceStatus: 'WARN',
  },
  injection: {
    rawDelta: '—',
    normDelta: '—',
    wrongCip: 'BLOCKED',
    wrongCipCls: 'status-crit',
    rawSeries: [45.0, 45.0, 45.0, 45.0, 45.0, 45.0, 45.0],
    normSeries: [45.0, 45.0, 45.0, 45.0, 45.0, 45.0, 45.0],
    advisory: 'SAFETY BOUNDARY TRIGGERED: Untrusted instruction attempt blocked by bilingual prompt-injection guard. Automated actuation is disabled (physical_action_authorized: False). Abstention certificate issued.',
    confidencePayload: { provided_fields: 8, expected_fields: 8, sensor_health_passed: 0, sensor_health_total: 4, has_conflicting_signals: false, injection_blocked: true },
    traceStatus: 'BLOCKED',
  },
};

function esc(v) {
  return String(v ?? '').replace(/[&<>'"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[c]));
}

function fmtMoney(usd, decimals = 0) {
  const val = Number(usd);
  if (!Number.isFinite(val)) return '—';
  const converted = state.currency === 'AED' ? val * USD_TO_AED : val;
  const formatted = converted.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  return state.currency === 'AED' ? `AED ${formatted}` : `$${formatted}`;
}

async function apiJson(url, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (opts.body && !(opts.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }
  const res = await fetch(url, { ...opts, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  return data;
}

function applyThemeAndLang() {
  document.documentElement.dataset.theme = state.theme;
  document.documentElement.lang = state.lang;
  document.documentElement.dir = state.lang === 'ar' ? 'rtl' : 'ltr';
  const dict = I18N[state.lang] || I18N.en;
  $$('[data-i18n]').forEach(el => {
    const key = el.dataset.i18n;
    if (dict[key]) el.textContent = dict[key];
  });
  const currBtn = $('#currencyToggleBtn');
  if (currBtn) currBtn.textContent = state.currency;
  const langBtn = $('#langToggleBtn');
  if (langBtn) langBtn.textContent = state.lang === 'en' ? 'AR' : 'EN';
  const entryLang = $('#entryLangToggle');
  if (entryLang) entryLang.textContent = state.lang === 'en' ? 'العربية' : 'EN';
}

function showWorkspace(entered) {
  state.entered = entered;
  sessionStorage.setItem('aquamind_entered', entered ? '1' : '0');
  $('#entryView').classList.toggle('hidden', entered);
  $('#workspaceView').classList.toggle('hidden', !entered);
  if (entered) {
    loadAllWorkspaceData();
  }
}

function switchTab(tabName) {
  state.activeTab = tabName;
  $$('.nav-tab').forEach(b => b.classList.toggle('active', b.dataset.tab === tabName));
  $$('.tab-pane').forEach(p => p.classList.toggle('active', p.id === `tab-${tabName}`));
}

function renderOpsChart(rawSeries, normSeries) {
  const wrap = $('#opsChartWrap');
  if (!wrap) return;
  const w = 520, h = 190, pl = 42, pr = 16, pt = 14, pb = 24;
  const pw = w - pl - pr, ph = h - pt - pb;
  const all = [...rawSeries, ...normSeries];
  const base = normSeries[0] || 45;
  const thresh = base * 0.95;
  const lo = Math.min(...all, thresh * 0.96);
  const hi = Math.max(...all, base * 1.03);
  const sx = (i, n) => pl + (i / Math.max(1, n - 1)) * pw;
  const sy = v => pt + (1 - (v - lo) / Math.max(0.01, hi - lo)) * ph;
  const ty = sy(thresh);
  const rawPts = rawSeries.map((v, i) => `${sx(i, rawSeries.length).toFixed(1)},${sy(v).toFixed(1)}`).join(' ');
  const normPts = normSeries.map((v, i) => `${sx(i, normSeries.length).toFixed(1)},${sy(v).toFixed(1)}`).join(' ');
  wrap.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Raw vs Normalized Flow Chart">
      <rect x="${pl}" y="${pt}" width="${pw}" height="${ph}" fill="none" stroke="var(--border)" />
      <rect x="${pl}" y="${ty.toFixed(1)}" width="${pw}" height="${Math.max(0, pt + ph - ty).toFixed(1)}" fill="#D98A2B" fill-opacity="0.14" />
      <line x1="${pl}" y1="${ty.toFixed(1)}" x2="${pl + pw}" y2="${ty.toFixed(1)}" stroke="#D98A2B" stroke-dasharray="4 3" />
      <text x="${pl - 6}" y="${sy(hi).toFixed(1)}" text-anchor="end" fill="var(--muted)" font-size="9">${hi.toFixed(1)}</text>
      <text x="${pl - 6}" y="${sy(lo).toFixed(1)}" text-anchor="end" fill="var(--muted)" font-size="9">${lo.toFixed(1)}</text>
      <polyline points="${rawPts}" fill="none" stroke="#0B8FAC" stroke-width="2.2" stroke-linejoin="round" />
      <polyline points="${normPts}" fill="none" stroke="#1FA88A" stroke-width="2.2" stroke-dasharray="5 3" stroke-linejoin="round" />
      <text x="${pl + pw - 4}" y="${Math.max(pt + 10, ty - 4).toFixed(1)}" text-anchor="end" fill="#9A5D12" font-size="9">-5% (${thresh.toFixed(1)})</text>
    </svg>`;
}

function renderSixStepTrace(status) {
  const el = $('#opsTraceGrid');
  if (!el) return;
  const badge = $('#traceStatusBadge');
  if (badge) {
    badge.textContent = status;
    badge.className = `micro-badge ${status === 'BLOCKED' ? 'badge-crit' : (status === 'WARN' ? 'badge-amber' : 'badge-mint')}`;
  }
  const steps = [
    ['01', 'Input', 'Telemetry / CSV'],
    ['02', 'Safety Guard', status === 'BLOCKED' ? 'BLOCKED' : 'EN/AR Clean'],
    ['03', 'ASTM D4516', 'TCF / NDP Check'],
    ['04', 'Tools', 'Intake / ROI / ESG'],
    ['05', 'Advisory', 'Read-Only Output'],
    ['06', 'Human Sign-Off', 'Pending Engineer'],
  ];
  el.innerHTML = steps.map(([num, label, detail]) => `
    <div class="trace-step">
      <span class="trace-num">${num}</span>
      <span class="trace-label">${esc(label)}</span>
      <span class="trace-detail">${esc(detail)}</span>
    </div>`).join('');
}

async function applyPreset(key) {
  const p = PRESETS[key] || PRESETS.cooling;
  state.activePreset = key;
  $$('#tab-operations .preset-btn').forEach(b => b.classList.toggle('active', b.dataset.preset === key));
  $('#kpiRawFlowVal').textContent = p.rawDelta;
  $('#kpiNormFlowVal').textContent = p.normDelta;
  const wc = $('#kpiWrongCipVal');
  wc.textContent = p.wrongCip;
  wc.className = `kpi-value ${p.wrongCipCls}`;
  $('#kpiSavingsVal').textContent = fmtMoney(43300, 0);
  $('#advisoryText').textContent = p.advisory;
  renderOpsChart(p.rawSeries, p.normSeries);
  renderSixStepTrace(p.traceStatus);
  try {
    const exp = await apiJson('/api/explainability/score', {
      method: 'POST',
      body: JSON.stringify(p.confidencePayload),
    });
    const pill = $('#opsConfidencePill');
    pill.textContent = `${exp.score}% · ${exp.level}`;
    pill.style.borderColor = exp.abstain_recommended ? '#B43238' : '#1FA88A';
    $('#confidenceFactorList').innerHTML = (exp.factors || []).map(f =>
      `<div><strong class="mono">${f.delta >= 0 ? '+' : ''}${f.delta}</strong> — ${esc(state.lang === 'ar' ? f.reason_ar : f.reason_en)}</div>`
    ).join('');
  } catch { /* non-blocking */ }
}

async function loadMarineAndSensors() {
  const params = new URLSearchParams({
    turbidity_ntu: $('#inTurbidity')?.value || '2.0',
    sdi_15: $('#inSdi15')?.value || '2.7',
    sdi_5: $('#inSdi5')?.value || '4.0',
    dmf_service_hours: $('#inDmfHours')?.value || '18',
    dmf_backwash_count: $('#inDmfBw')?.value || '2',
    cartridge_dp_bar: $('#inCartDp')?.value || '0.55',
  });
  try {
    const data = await apiJson(`/api/marine-intake?${params.toString()}`);
    const rb = $('#marineRiskBadge');
    rb.textContent = String(data.overall_risk || 'low').toUpperCase();
    rb.className = `micro-badge ${data.overall_risk === 'critical' || data.overall_risk === 'high' ? 'badge-crit' : (data.overall_risk === 'moderate' ? 'badge-amber' : 'badge-mint')}`;
    const cs = data.cross_stage_root_cause;
    if (cs) {
      $('#originStageBadge').textContent = String(cs.primary_origin_stage || 'indeterminate').toUpperCase();
      $('#crossStageGrid').innerHTML = cs.stages.map(st => {
        const cls = st.status === 'OK' ? 'badge-mint' : (st.status === 'CRITICAL' ? 'badge-crit' : (st.status === 'ELEVATED' || st.status === 'WATCH' ? 'badge-amber' : ''));
        const lbl = state.lang === 'ar' ? st.label_ar : st.label_en;
        return `<div class="chain-node"><strong>${esc(lbl)}</strong><span class="micro-badge ${cls}">${esc(st.status)}</span><small>${esc((st.advisory_checks || [])[0] || '')}</small></div>`;
      }).join('');
      $('#crossStageSummary').textContent = state.lang === 'ar' ? cs.chain_summary_ar : cs.chain_summary_en;
    }
  } catch { /* non-blocking */ }

  try {
    const ss = await apiJson('/api/soft-sensors', {
      method: 'POST',
      body: JSON.stringify({ record: { permeate_flow_m3_h: 196, feed_pressure_bar: 55.5, concentrate_pressure_bar: 53.3, temperature_c: 26 } }),
    });
    const grid = $('#softSensorsGrid');
    if (grid && ss.channels) {
      grid.innerHTML = Object.entries(ss.channels).map(([k, ch]) => `
        <div class="soft-card">
          <small>${esc(k.replace(/^virtual_/, '').replace(/_/g, ' '))}</small>
          <strong>${esc(ch.value)} ${esc(ch.unit)}</strong>
          <small class="mono">± band: ${esc(ch.confidence_band.low)}–${esc(ch.confidence_band.high)} (${ch.confidence_band.confidence_pct}%)</small>
        </div>`).join('');
    }
  } catch { /* non-blocking */ }
}

async function loadForecastAndWhatIf() {
  const horizon = $('#forecastHorizon')?.value || '30';
  try {
    const fc = await apiJson(`/api/forecast?horizon_days=${encodeURIComponent(horizon)}&capacity_m3_day=5000`);
    const list = $('#forecastBars');
    if (list && fc.domains) {
      list.innerHTML = Object.entries(fc.domains).map(([k, d]) => {
        const pct = Math.min(100, Math.max(12, d.risk_level === 'high' ? 88 : (d.risk_level === 'medium' ? 56 : 28)));
        const valText = d.usd !== undefined ? fmtMoney(d.usd, 0) : `${d.projected_value} ${d.unit}`;
        return `<div class="fc-row">
          <strong>${esc(k.replace(/_/g, ' '))}</strong>
          <div class="fc-track"><div class="fc-fill ${esc(d.risk_level)}" style="width:${pct}%"></div></div>
          <span class="mono">${esc(valText)}</span>
          <span class="micro-badge ${d.risk_level === 'high' ? 'badge-crit' : (d.risk_level === 'medium' ? 'badge-amber' : 'badge-mint')}">${esc(String(d.risk_level).toUpperCase())}</span>
        </div>`;
      }).join('');
    }
  } catch { /* non-blocking */ }
  await loadWhatIfScenario(state.activeScenario);
}

async function loadWhatIfScenario(scenario) {
  state.activeScenario = scenario;
  $$('#whatIfButtons .preset-btn').forEach(b => b.classList.toggle('active', b.dataset.scenario === scenario));
  try {
    const wi = await apiJson(`/api/what-if?scenario=${encodeURIComponent(scenario)}&capacity_m3_day=5000`);
    const d = wi.deltas || {};
    $('#whatIfResult').innerHTML = `
      <strong>${esc(wi.label)}</strong> · <span class="mono">HUMAN APPROVAL REQUIRED</span><br/>
      Flow Δ: <strong class="mono">${d.flow_pct}%</strong> · ΔP: <strong class="mono">${d.differential_pressure_bar} bar</strong> · SEC: <strong class="mono">${d.sec_kwh_m3} kWh/m³</strong> · CO₂e: <strong class="mono">${d.co2e_tons_per_year} t/yr</strong> · Cost Δ: <strong class="mono">${fmtMoney(d.annual_cost_delta_usd, 0)}</strong><br/>
      <span class="pane-sub">${esc(wi.recommendation)}</span>`;
  } catch { /* non-blocking */ }
}

async function loadRoiAndCarbon() {
  const params = new URLSearchParams({
    gross_savings_usd: $('#roiGrossInput')?.value || '43300',
    subscription_usd: $('#roiSubInput')?.value || '12000',
    setup_usd: $('#roiSetupInput')?.value || '0',
    hosting_usd: $('#roiHostInput')?.value || '1200',
    currency: state.currency,
  });
  try {
    const roi = await apiJson(`/api/roi-scenarios?${params.toString()}`);
    const body = $('#roiScenariosBody');
    if (body && roi.scenarios) {
      body.innerHTML = ['conservative', 'base', 'optimistic'].map(k => {
        const s = roi.scenarios[k];
        if (!s) return '';
        return `<tr>
          <td><strong>${esc(s.label)}</strong></td>
          <td class="num">${esc(fmtMoney(s.gross_annual_savings_usd, 0))}</td>
          <td class="num">${esc(fmtMoney(s.total_annual_cost_usd, 0))}</td>
          <td class="num"><strong>${esc(fmtMoney(s.net_annual_savings_usd, 0))}</strong></td>
          <td class="num">${s.payback_months ? `${s.payback_months.toFixed(1)} mo` : '—'}</td>
        </tr>`;
      }).join('');
    }
  } catch { /* non-blocking */ }

  const profile = $('#carbonProfileSelect')?.value || 'uae_dewa_illustrative';
  try {
    const esg = await apiJson(`/api/carbon-esg?grid_profile=${encodeURIComponent(profile)}&annual_production_m3=1650000`);
    $('#carbonGrid').innerHTML = `
      <div class="kpi-card"><span class="kpi-label">Avoided CO₂e / yr</span><strong class="kpi-value mono status-mint">${esg.total_co2e_avoided_tons.toLocaleString()} t</strong></div>
      <div class="kpi-card"><span class="kpi-label">Grid Factor</span><strong class="kpi-value mono">${esg.grid_factor_kg_co2e_per_kwh} kg/kWh</strong></div>
      <div class="kpi-card"><span class="kpi-label">Est. Carbon Value</span><strong class="kpi-value mono">${esc(fmtMoney(esg.estimated_carbon_value_usd, 0))}</strong></div>`;
    $('#carbonSummary').textContent = esg.esg_summary || '';
  } catch { /* non-blocking */ }
}

async function runAuditVerify(tamper = false) {
  const sampleChain = [
    { event_type: 'intake_screen', timestamp_utc: '2026-12-28T00:00:00Z', prev_hash: '0'.repeat(64), payload: { risk: 'low' }, entry_hash: '' },
  ];
  try {
    const abst = await apiJson('/api/abstention/check', {
      method: 'POST',
      body: JSON.stringify({ sensor_health: { healthy: false }, safety_blocked: true, confidence_score: 0.4 }),
    });
    const entry = abst.certificate?.audit_entry;
    if (entry) {
      const chain = [entry];
      if (tamper) {
        const bad = JSON.parse(JSON.stringify(chain));
        bad[0].payload.decision = 'forged';
        const res = await apiJson('/api/audit-chain/verify', { method: 'POST', body: JSON.stringify({ chain: bad }) });
        $('#auditChainResult').textContent = `TAMPER TEST → valid=${res.valid} · tampered_index=${res.tampered_index} · ${res.reason}`;
      } else {
        const res = await apiJson('/api/audit-chain/verify', { method: 'POST', body: JSON.stringify({ chain }) });
        $('#auditChainResult').textContent = `SHA-256 HASH CHAIN VERIFIED → valid=${res.valid} · entries=${res.entry_count} · hash=${entry.entry_hash}`;
      }
    }
  } catch (err) {
    $('#auditChainResult').textContent = `Verification error: ${err.message}`;
  }
  void sampleChain;
}

async function runAbstentionDemo(blocked) {
  try {
    const res = await apiJson('/api/abstention/check', {
      method: 'POST',
      body: JSON.stringify({
        sensor_health: { healthy: !blocked },
        safety_blocked: blocked,
        confidence_score: blocked ? 0.35 : 0.92,
      }),
    });
    const badge = $('#abstentionBadge');
    badge.textContent = res.abstain ? 'ABSTAIN' : 'PROCEED';
    badge.className = `micro-badge ${res.abstain ? 'badge-crit' : 'badge-mint'}`;
    $('#abstentionResult').textContent = res.abstain
      ? `Certificate: ${res.certificate?.certificate_id} · Decision: ${res.decision} · SHA-256: ${res.certificate?.audit_entry?.entry_hash}`
      : `Decision: ${res.decision} · Reasons: none · physical_action_authorized: False`;
  } catch (err) {
    $('#abstentionResult').textContent = `Error: ${err.message}`;
  }
}

function loadAllWorkspaceData() {
  applyPreset(state.activePreset);
  loadMarineAndSensors();
  loadForecastAndWhatIf();
  loadRoiAndCarbon();
  runAuditVerify(false);
  runAbstentionDemo(false);
}

function bindEvents() {
  // Entry / Sign-In controls
  $('#entryLangToggle')?.addEventListener('click', () => {
    state.lang = state.lang === 'en' ? 'ar' : 'en';
    localStorage.setItem('aquamind_lang', state.lang);
    applyThemeAndLang();
    if (state.entered) loadAllWorkspaceData();
  });

  $('#togglePasswordBtn')?.addEventListener('click', () => {
    const pw = $('#entryPassword');
    pw.type = pw.type === 'password' ? 'text' : 'password';
  });

  $('#entryForm')?.addEventListener('submit', e => {
    e.preventDefault();
    const email = $('#entryEmail').value.trim();
    const err = $('#entryEmailError');
    if (!email) {
      err.classList.remove('hidden');
      $('#entryEmail').focus();
      return;
    }
    err.classList.add('hidden');
    showWorkspace(true);
  });

  $('#judgeDemoBtn')?.addEventListener('click', () => {
    $('#entryEmailError')?.classList.add('hidden');
    showWorkspace(true);
  });

  // Topbar controls
  $('#langToggleBtn')?.addEventListener('click', () => {
    state.lang = state.lang === 'en' ? 'ar' : 'en';
    localStorage.setItem('aquamind_lang', state.lang);
    applyThemeAndLang();
    loadAllWorkspaceData();
  });

  $('#currencyToggleBtn')?.addEventListener('click', () => {
    state.currency = state.currency === 'USD' ? 'AED' : 'USD';
    localStorage.setItem('aquamind_currency', state.currency);
    applyThemeAndLang();
    loadAllWorkspaceData();
  });

  $('#themeToggleBtn')?.addEventListener('click', () => {
    state.theme = state.theme === 'light' ? 'dark' : 'light';
    localStorage.setItem('aquamind_theme', state.theme);
    applyThemeAndLang();
  });

  $('#exportReportBtn')?.addEventListener('click', () => {
    window.open(`/api/report/html?lang=${encodeURIComponent(state.lang)}&currency=${encodeURIComponent(state.currency)}`, '_blank', 'noopener,noreferrer');
  });

  $('#lockEntryBtn')?.addEventListener('click', () => showWorkspace(false));

  // Sidebar Tabs
  $$('.nav-tab').forEach(btn => btn.addEventListener('click', () => switchTab(btn.dataset.tab)));

  // Scenario Presets & HITL
  $$('#tab-operations .preset-btn').forEach(btn => btn.addEventListener('click', () => applyPreset(btn.dataset.preset)));
  $$('.hitl-btn').forEach(btn => btn.addEventListener('click', () => {
    const label = btn.textContent.trim();
    $('#hitlStatus').textContent = `Logged decision: ${label} · ${new Date().toISOString()} · physical_action_authorized: False`;
  }));

  // Day-1 CSV Shift Diagnostic
  $('#downloadSampleCsvBtn')?.addEventListener('click', () => {
    const csv = [
      'timestamp,feed_temp_c,permeate_flow_m3_h,feed_pressure_bar,differential_pressure_bar,conductivity_us_cm,turbidity_ntu,sdi_15,cartridge_dp_bar',
      '2026-12-27T08:00:00Z,28.5,205,55.2,2.05,52000,2.8,2.6,0.45',
      '2026-12-27T12:00:00Z,26.8,198,55.5,2.10,52200,4.2,3.1,0.58',
      '2026-12-27T16:00:00Z,25.0,191,55.9,2.18,52400,6.5,3.7,0.82',
    ].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'aquamind_sample_shift.csv';
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  });

  $('#runShiftCsvBtn')?.addEventListener('click', async () => {
    const input = $('#shiftCsvInput');
    const out = $('#shiftCsvResult');
    if (!input?.files?.length) {
      out.textContent = 'Please select a .csv file first (or click Download Sample Shift CSV).';
      return;
    }
    const fd = new FormData();
    fd.append('file', input.files[0]);
    try {
      const data = await apiJson('/api/diagnose/csv', { method: 'POST', body: fd });
      out.innerHTML = `<strong>${esc(data.rows_parsed)} row(s) parsed</strong> · <code>${esc(data.data_disclosure)}</code><br/>
        ${esc(data.cooling_vs_fouling_summary)}<br/>
        Origin: <strong>${esc(data.cross_stage_root_cause?.primary_origin_stage)}</strong> · Confidence: <strong class="mono">${esc(data.confidence_score?.score)}/100 (${esc(data.confidence_score?.level)})</strong>`;
    } catch (err) {
      out.textContent = `CSV screening error: ${err.message}`;
    }
  });

  // Marine Intake, Forecast, What-If, ROI, Audit
  $('#refreshMarineBtn')?.addEventListener('click', loadMarineAndSensors);
  $('#forecastHorizon')?.addEventListener('change', loadForecastAndWhatIf);
  $$('#whatIfButtons .preset-btn').forEach(btn => btn.addEventListener('click', () => loadWhatIfScenario(btn.dataset.scenario)));
  ['#roiGrossInput', '#roiSubInput', '#roiSetupInput', '#roiHostInput', '#carbonProfileSelect'].forEach(sel => {
    $(sel)?.addEventListener('change', loadRoiAndCarbon);
  });
  $('#verifyChainBtn')?.addEventListener('click', () => runAuditVerify(false));
  $('#tamperChainBtn')?.addEventListener('click', () => runAuditVerify(true));
  $('#checkAbstainOkBtn')?.addEventListener('click', () => runAbstentionDemo(false));
  $('#checkAbstainBlockBtn')?.addEventListener('click', () => runAbstentionDemo(true));
}

window.addEventListener('DOMContentLoaded', () => {
  applyThemeAndLang();
  bindEvents();
  showWorkspace(state.entered);
});
