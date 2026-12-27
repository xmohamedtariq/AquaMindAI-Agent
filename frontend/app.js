const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];

const state = {
  userName: localStorage.getItem('aquamind_user_name') || '',
  theme: localStorage.getItem('aquamind_theme') || 'light',
  plantId: localStorage.getItem('aquamind_plant_id') || 'RO-TRAIN-01',
  dataset: localStorage.getItem('aquamind_dataset') || '',
  datasets: [],
  datasetSummary: null,
  lastResult: null,
  periodDays: Number(localStorage.getItem('aquamind_period_days') || '7'),
  currentTaskId: null,
  lastRelatedCases: [],
  lastSources: [],
  evidenceFields: null,
  evidenceDraft: {},
  evidenceActivation: null,
  rootCauseComparison: null,
  evidenceSuggestedOnly: false,
};

document.documentElement.dataset.theme = state.theme;

function initials(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return 'OP';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}
function esc(v) {
  return String(v ?? '').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
}
function fmt(v, d = 1) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return '—';
  const n = Number(v);
  return Math.abs(n) >= 1000 ? n.toLocaleString(undefined, {maximumFractionDigits: 0}) : n.toFixed(d);
}
function toast(msg) {
  const t = $('#toast');
  if (!t) return;
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => t.classList.remove('show'), 2600);
}
function setUser(name) {
  state.userName = String(name || '').trim() || 'Operator';
  localStorage.setItem('aquamind_user_name', state.userName);
  $('#userName').textContent = state.userName;
  $('#avatar').textContent = initials(state.userName);
  $('#chatUserAvatar').textContent = initials(state.userName);
  $('#settingsName').value = state.userName;
}
function openApp() {
  setUser(state.userName);
  $('#nameGate').classList.add('hidden');
  $('#app').classList.remove('hidden');
  requestAnimationFrame(() => state.datasetSummary && renderChart(state.datasetSummary));
}

async function api(url, opts = {}) {
  const request = {...opts};
  const headers = {...(opts.headers || {})};
  if (!(opts.body instanceof FormData) && opts.body !== undefined) headers['Content-Type'] = 'application/json';
  request.headers = headers;
  const res = await fetch(url, request);
  let body = {};
  try { body = await res.json(); } catch { /* no-op */ }
  if (!res.ok) throw new Error(body.detail || `Request failed (${res.status})`);
  return body;
}

function sparkSVG(values, bad = true) {
  const vals = (values || []).map(Number).filter(Number.isFinite);
  if (vals.length < 2) return '<svg class="spark" viewBox="0 0 110 38"><line x1="5" y1="29" x2="106" y2="29" stroke="#b6c5d6" stroke-dasharray="3 3"/></svg>';
  const lo = Math.min(...vals), hi = Math.max(...vals), span = hi - lo || 1;
  const pts = vals.map((v, i) => `${5 + i * (100 / (vals.length - 1))},${32 - (v - lo) / span * 25}`).join(' ');
  const color = bad ? '#ff3b3b' : '#0fb981';
  return `<svg class="spark" viewBox="0 0 110 38"><polyline points="${pts}" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
}

const metricMeta = {
  feed_pressure: {icon:'◴', badUp:true, decimals:1},
  differential_pressure: {icon:'↔', badUp:true, decimals:1},
  permeate_flow: {icon:'●', badUp:false, decimals:0},
  recovery: {icon:'↻', badUp:false, decimals:1},
  salt_rejection: {icon:'⬟', badUp:false, decimals:1},
  sec: {icon:'ϟ', badUp:true, decimals:1},
};

function renderKPIs(summary) {
  const grid = $('#kpiGrid');
  grid.innerHTML = '';
  Object.entries(summary.metrics || {}).forEach(([key, m]) => {
    const meta = metricMeta[key] || {icon:'•', badUp:true, decimals:1};
    const delta = m.delta_pct;
    const bad = delta === null ? null : (meta.badUp ? delta > 0 : delta < 0);
    const arrow = delta === null ? '' : delta >= 0 ? '↑' : '↓';
    const cls = delta === null ? 'neutral' : bad ? 'bad' : 'good';
    const div = document.createElement('div');
    div.className = 'kpi-card';
    div.tabIndex = 0;
    div.title = `${m.label}: ${fmt(m.value, meta.decimals)} ${m.unit}`;
    div.innerHTML = `<div class="kpi-icon">${meta.icon}</div><div><div class="kpi-label">${esc(m.label)}</div><div class="kpi-value">${fmt(m.value, meta.decimals)} <small>${esc(m.unit)}</small></div><div class="delta ${cls}">${delta === null ? '—' : `${arrow} ${Math.abs(delta).toFixed(1)}%`}</div></div><div>${sparkSVG(m.spark, bad !== false)}</div>`;
    grid.appendChild(div);
  });
  const fp = summary.metrics?.feed_pressure?.value;
  $('#pumpPressure').textContent = `${fmt(fp, 1)} bar`;
  const pf = summary.metrics?.permeate_flow?.value;
  $('#permeateFlow').textContent = `${fmt(pf, 0)} m³/h`;
}

function chartColors() {
  const dark = document.documentElement.dataset.theme === 'dark';
  return {
    text: dark ? '#8ca3bb' : '#6d83a2',
    grid: dark ? '#1c3448' : '#d9e4ef',
    blue: '#1688f3',
    baseline: '#6c89ae',
    surface: dark ? '#0d1d2a' : '#ffffff',
  };
}

function renderChart(summary) {
  const canvas = $('#trendChart');
  if (!canvas) return;
  const rect = canvas.parentElement.getBoundingClientRect();
  const dpr = Math.max(1, window.devicePixelRatio || 1);
  const width = Math.max(300, Math.floor(rect.width));
  const height = Math.max(140, Math.floor(rect.height));
  canvas.width = Math.floor(width * dpr);
  canvas.height = Math.floor(height * dpr);
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);

  const trend = summary?.trend || {};
  const allValues = (trend.values || []).map(Number).filter(Number.isFinite);
  const allLabels = trend.labels || [];
  if (allValues.length < 2) return;
  const approxPerDay = Math.max(1, Math.ceil(allValues.length / 30));
  const keep = Math.min(allValues.length, Math.max(14, state.periodDays * approxPerDay));
  const values = allValues.slice(-keep);
  const labels = allLabels.slice(-keep);
  const baseline = Number.isFinite(Number(trend.baseline)) ? Number(trend.baseline) : values.reduce((a,b) => a+b, 0) / values.length;
  const valsForScale = [...values, baseline];
  let min = Math.min(...valsForScale), max = Math.max(...valsForScale);
  const span = max - min || Math.abs(max) * 0.1 || 1;
  min -= span * 0.12;
  max += span * 0.12;

  const colors = chartColors();
  const pad = {left:48, right:12, top:14, bottom:28};
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;
  const x = i => pad.left + (i / Math.max(1, values.length - 1)) * plotW;
  const y = v => pad.top + (1 - (v - min) / (max - min)) * plotH;

  ctx.fillStyle = colors.surface;
  ctx.fillRect(0, 0, width, height);
  ctx.font = '9px Segoe UI, Arial';
  ctx.textBaseline = 'middle';
  for (let i = 0; i <= 4; i++) {
    const yy = pad.top + i * plotH / 4;
    const val = max - i * (max - min) / 4;
    ctx.strokeStyle = colors.grid;
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(pad.left, yy); ctx.lineTo(width - pad.right, yy); ctx.stroke();
    ctx.fillStyle = colors.text;
    ctx.textAlign = 'right';
    ctx.fillText(fmt(val, Math.abs(val) >= 100 ? 0 : 1), pad.left - 7, yy);
  }
  const ticks = Math.min(7, values.length);
  for (let i = 0; i < ticks; i++) {
    const idx = Math.round(i * (values.length - 1) / Math.max(1, ticks - 1));
    const xx = x(idx);
    ctx.strokeStyle = colors.grid;
    ctx.beginPath(); ctx.moveTo(xx, pad.top); ctx.lineTo(xx, pad.top + plotH); ctx.stroke();
    ctx.fillStyle = colors.text;
    ctx.textAlign = 'center';
    ctx.fillText(labels[idx] || String(idx + 1), xx, height - 10);
  }

  ctx.strokeStyle = colors.baseline;
  ctx.setLineDash([6, 5]);
  ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(x(0), y(baseline)); ctx.lineTo(x(values.length - 1), y(baseline)); ctx.stroke();
  ctx.setLineDash([]);

  ctx.strokeStyle = colors.blue;
  ctx.lineWidth = 2;
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  ctx.beginPath();
  values.forEach((v, i) => i === 0 ? ctx.moveTo(x(i), y(v)) : ctx.lineTo(x(i), y(v)));
  ctx.stroke();
  ctx.fillStyle = colors.blue;
  values.forEach((v, i) => { ctx.beginPath(); ctx.arc(x(i), y(v), 2.2, 0, Math.PI * 2); ctx.fill(); });
}

function renderNormalization(n) {
  const status = $('#normStatus'), msg = $('#normMessage'), metrics = $('#normMetrics'), trend = $('#normTrend'), ref = $('#normReference');
  if (!status || !msg || !metrics || !trend || !ref) return;
  metrics.replaceChildren(); trend.replaceChildren(); ref.textContent = '';
  status.textContent = n?.status === 'available' ? 'Screening available' : n?.status === 'partial' ? 'Partial data' : 'Unavailable';
  msg.textContent = n?.reason || 'Upload a dataset with explicit normalization fields.';
  if (n?.missing_fields?.length) msg.textContent += ' Missing: ' + n.missing_fields.join(', ') + '.';
  const latest = n?.latest;
  if (latest) {
    const fields = [
      ['Observed flow', 'permeate_flow_m3_h', 'm³/h', 2],
      ['Normalized flow', 'normalized_permeate_flow_m3_h', 'm³/h', 2],
      ['Normalized salt passage', 'normalized_salt_passage_pct', '%', 3],
      ['Net driving pressure', 'net_driving_pressure_bar', 'bar', 2],
      ['Temperature correction', 'temperature_correction_factor', '', 3],
      ['Observed pressure drop', 'observed_differential_pressure_bar', 'bar', 2],
    ];
    fields.forEach(([label,key,unit,decimals]) => {
      const card = document.createElement('div'), name = document.createElement('small'), value = document.createElement('strong'), change = document.createElement('small');
      name.textContent = label; value.textContent = `${fmt(latest[key],decimals)} ${unit}`.trim();
      const d = n.delta_pct?.[key];
      change.textContent = key === 'observed_differential_pressure_bar' && !n.differential_pressure_comparable
        ? 'Conditions differ; not normalized' : Number.isFinite(d) ? `${d >= 0 ? '+' : ''}${d.toFixed(1)}% vs reference` : 'Current estimate';
      card.append(name,value,change); metrics.append(card);
    });
  }
  const rows = n?.series || [];
  if (rows.length > 1) {
    const vals = rows.flatMap(r => [r.observed_flow_m3_h,r.normalized_flow_m3_h]).filter(Number.isFinite);
    if (vals.length) {
      const lo = Math.min(...vals), hi = Math.max(...vals), span = hi-lo || 1;
      const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
      svg.setAttribute('viewBox','0 0 600 120'); svg.setAttribute('role','img');
      svg.setAttribute('aria-label','Observed and normalized flow, last up to 90 readings; gaps indicate invalid measurements');
      const add = (key,color) => {
        let d = '', prev = false;
        rows.forEach((r,i) => { const v = r[key]; if (!Number.isFinite(v)) { prev=false; return; }
          d += `${prev?'L':'M'}${10+i*580/(rows.length-1)},${105-(v-lo)/span*90} `; prev=true; });
        const path = document.createElementNS('http://www.w3.org/2000/svg','path');
        path.setAttribute('d',d); path.setAttribute('fill','none'); path.setAttribute('stroke',color); path.setAttribute('stroke-width','2.5'); svg.append(path);
      };
      add('observed_flow_m3_h','#64748b'); add('normalized_flow_m3_h','#0891b2');
      const legend = document.createElement('small'); legend.textContent = 'Gray: observed flow · Teal: normalized flow · m³/h (last readings)';
      trend.append(svg,legend);
    }
  }
  if (n?.reference_start) ref.textContent = `Declared reference: ${n.reference_start} – ${n.reference_end} (${n.reference_count} rows). Valid rows: ${n.valid_record_count}/${n.record_count}. Screening only; engineer verification required. Existing diagnoses use observed signals.`;
}

function renderEarlyWarning(result) {
  const status = $('#earlyWarningStatus'), msg = $('#earlyWarningMessage'), cards = $('#earlyWarningMetrics');
  const picker = $('#earlyWarningMetric'), chart = $('#earlyWarningChart'), events = $('#earlyWarningEvents'), note = $('#earlyWarningNote');
  if (![status,msg,cards,picker,chart,events,note].every(Boolean)) return;
  cards.replaceChildren(); picker.replaceChildren(); chart.replaceChildren(); events.replaceChildren();
  picker.onchange = null; picker.disabled = true;
  const metrics = result?.metrics || {};
  const active = result?.active_metrics?.length || 0;
  const review = result?.review_metrics?.length || 0;
  status.textContent = result?.status !== 'available' ? 'Unavailable' : active ? `${active} sustained alerts` : review ? `${review} pending signals` : 'No active sustained alert';
  msg.textContent = result?.reason || 'Select timestamped operational data.';
  if (result?.normalization_comparison === 'raw_flow_alert_not_supported_by_normalized_flow') msg.textContent += ' Observed flow alert is not supported after normalization. Check operating conditions before inferring degradation.';
  if (result?.normalization_comparison === 'normalized_flow_alert_not_visible_in_raw_flow') msg.textContent += ' Normalized flow alert is not visible in observed flow. Verify independently.';
  if (result?.cooccurring_raw_metrics?.length) msg.textContent += ` Co-occurring raw signals: ${result.cooccurring_raw_metrics.join(', ').replaceAll('_',' ')}. Co-occurrence does not establish a cause.`;
  const labels = {permeate_flow:'Observed flow',recovery_rate_pct:'Recovery',salt_passage_pct:'Observed salt passage',pressure_drop:'Observed pressure drop',specific_energy_consumption:'Specific energy',normalized_permeate_flow:'Normalized flow',normalized_salt_passage_pct:'Normalized salt passage'};
  for (const [key, m] of Object.entries(metrics)) {
    const card = document.createElement('div'), name = document.createElement('small'), value = document.createElement('strong'), detail = document.createElement('small');
    name.textContent = labels[key] || key;
    const change = m.latest_deterioration_pct;
    value.textContent = Number.isFinite(change) ? `${change >= 0 ? '+' : ''}${change.toFixed(2)}%` : '—';
    card.dataset.warningState = m.status || 'unavailable';
    detail.textContent = `${(m.status || 'unavailable').replaceAll('_',' ')} · ${m.episode_count || 0} sustained episodes · ${m.transient_episode_count || 0} transient`;
    if (m.current_event?.confirmed_timestamp) detail.textContent += ` · ${m.current_event.severity} episode · ${m.current_event.pattern.replaceAll('_',' ')} · confirmed ${m.current_event.confirmed_timestamp}`;
    card.append(name,value,detail); cards.append(card);
    if (m.series?.length) { const opt = document.createElement('option'); opt.value = key; opt.textContent = labels[key] || key; picker.append(opt); }
  }
  const draw = () => {
    chart.replaceChildren(); events.replaceChildren();
    const metric = metrics[picker.value]; if (!metric?.series?.length) return;
    const rows = metric.series, warn = result.warning_threshold_pct, crit = result.critical_threshold_pct;
    const vals = rows.map(r=>r.deterioration_pct).filter(Number.isFinite);
    if (!vals.length || !Number.isFinite(warn) || !Number.isFinite(crit)) return;
    const lo = Math.min(0,...vals), hi = Math.max(crit,...vals), span = hi-lo || 1;
    const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 600 160'); svg.setAttribute('role','img'); svg.setAttribute('aria-label','Relative deterioration by observation; warning and critical screening thresholds; gaps break lines');
    const x=i=>25+i*530/Math.max(1,rows.length-1), y=v=>136-(v-lo)/span*118;
    const addLine=(level,color,label)=>{const line=document.createElementNS(svg.namespaceURI,'line'), text=document.createElementNS(svg.namespaceURI,'text');line.setAttribute('x1','25');line.setAttribute('x2','555');line.setAttribute('y1',y(level));line.setAttribute('y2',y(level));line.setAttribute('stroke',color);line.setAttribute('stroke-dasharray','5 4');text.setAttribute('x','560');text.setAttribute('y',y(level)+4);text.setAttribute('fill','currentColor');text.setAttribute('font-size','10');text.textContent=label;svg.append(line,text);};
    addLine(warn,'#d97706',`${warn}%`); addLine(crit,'#dc6262',`${crit}%`);
    let d='', prev=false;
    rows.forEach((r,i)=>{if(r.gap_before)prev=false;const v=r.deterioration_pct;if(!Number.isFinite(v)){prev=false;return;}d+=`${prev?'L':'M'}${x(i)},${y(v)} `;prev=true;});
    const path=document.createElementNS(svg.namespaceURI,'path');path.setAttribute('d',d);path.setAttribute('fill','none');path.setAttribute('stroke','#0891b2');path.setAttribute('stroke-width','2.5');svg.append(path);
    const caption=document.createElement('small'); caption.textContent=`Positive = deterioration relative to reference. Last ${rows.length} readings, ${rows[0].timestamp} to ${rows.at(-1).timestamp}. Spacing is by reading, not elapsed time.`; chart.append(svg,caption);
    const title=document.createElement('strong'); title.textContent='Recent sustained episodes'; events.append(title);
    const list=[...(metric.recent_events || []),...(metric.current_event?[metric.current_event]:[])];
    if (!list.length) { const p=document.createElement('p'); p.textContent='No sustained or pending episode in the displayed scan.'; events.append(p); }
    for(const e of list){const p=document.createElement('p');p.textContent=`${e.pattern.replaceAll('_',' ')} · started ${e.start_timestamp} · ${e.confirmed_timestamp ? 'confirmed '+e.confirmed_timestamp : 'pending confirmation'} · peak ${e.peak_deterioration_pct}% · ${e.end_reason ? e.end_reason.replaceAll('_',' ') : 'ongoing'}`;events.append(p);}
    if(metric.reason){const p=document.createElement('p');p.textContent=metric.reason;events.append(p);}
  };
  picker.disabled=!picker.options.length;
  if (!picker.disabled) {const first=(result.review_metrics||[]).find(k=>metrics[k]?.series?.length); if(first)picker.value=first; picker.onchange=draw; draw();}
  note.textContent = result?.note || 'Screening only.';
  if(result?.reference_start) note.textContent += ` Reference: ${result.reference_kind.replaceAll('_',' ')} · ${result.reference_start} to ${result.reference_end}. Scanned ${result.scanned_count}/${result.record_count} rows. Requires ${result.persistence_readings} consecutive readings. Sampling gaps reset streaks.${result.history_truncated?' Earlier history not screened.':''}`;
}

function renderDataset(summary) {
  state.datasetSummary = summary;
  renderKPIs(summary);
  renderNormalization(summary.normalization);
  renderEarlyWarning(summary.early_warning);
  renderChart(summary);
  renderOverview();
}

async function loadDataset(name) {
  if (state.dataset !== name) clearEvidenceWorkspace();
  state.dataset = name;
  localStorage.setItem('aquamind_dataset', name);
  try {
    const s = await api(`/api/dataset/${encodeURIComponent(name)}`);
    renderDataset(s);
    toast(`Loaded ${name}`);
  } catch (e) { toast(e.message); }
}

function addChat(role, text) {
  const area = $('#chatArea');
  const row = document.createElement('div');
  row.className = `chat-row ${role === 'user' ? 'user-row' : 'agent-row'}`;
  const av = role === 'user' ? `<div class="chat-avatar user-avatar">${initials(state.userName)}</div>` : `<div class="chat-avatar agent-avatar"><div class="mini-wave"><i></i><i></i><i></i></div></div>`;
  const now = new Date().toLocaleTimeString([], {hour:'numeric', minute:'2-digit'});
  row.innerHTML = `${av}<div class="bubble-wrap"><div class="chat-bubble ${role === 'user' ? 'user-bubble' : 'agent-bubble'}">${esc(text)}</div><span class="timestamp">${now}</span></div>`;
  area.appendChild(row);
  area.scrollTop = area.scrollHeight;
}


function renderSuggestions(items = []) {
  const host = $('#suggestionChips');
  if (!host) return;
  host.innerHTML = '';
  (items || []).slice(0, 3).forEach(text => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'suggestion-chip';
    b.textContent = text;
    b.onclick = () => askAgent(text);
    host.appendChild(b);
  });
}

function showWorkingActivity() {
  const steps = [
    ['Understand the request','Classifying the request and selecting the safest workflow'],
    ['Gather evidence','Checking plant context, operational data and grounded knowledge'],
    ['Use approved tools','Running only the tools required for this request'],
    ['Synthesize findings','Combining evidence into an audit-safe conclusion'],
    ['Propose next step','Preparing verification-oriented follow-up actions'],
  ];
  $('#activityStatus').textContent = 'Agent working…';
  $('#activityTimeline').innerHTML = steps.map(([a,b],i) => `<div class="timeline-step ${i===0?'working':''}"><span class="step-dot"></span><div><strong>${a}</strong><small>${b}</small></div><time></time></div>`).join('');
}

function exportCurrentInvestigation() {
  if (!state.lastResult) { toast('Run an investigation first'); return; }
  const payload = JSON.stringify(state.lastResult, null, 2);
  const blob = new Blob([payload], {type:'application/json'});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `AquaMind-${state.lastResult.task_id || 'investigation'}.json`;
  document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url);
  toast('Investigation exported');
}

function showRelatedCases() {
  const cases = state.lastRelatedCases || [];
  if (!cases.length) { toast('No related cases are available yet'); return; }
  openModal('Related Cases', `<div class="case-library">${cases.map(c => `<div class="case-row"><div><strong>${esc(c.title || c.case_id || 'Case')}</strong><small>${esc(c.category || c.domain || '')}</small></div><span>${esc(c.expected_label || '')}</span></div>`).join('')}</div>`);
}

function resetInvestigation() {
  clearEvidenceWorkspace();
  state.lastResult = null;
  state.currentTaskId = null;
  state.lastRelatedCases = [];
  state.lastSources = [];
  renderSuggestions([]);
  const area = $('#chatArea');
  area.innerHTML = '';
  addChat('agent', `Hello ${state.userName}. Select plant data and describe the operating issue you want me to investigate.`);
  $('#activityStatus').textContent = 'Ready ○';
  $('#activityTimeline').innerHTML = [
    ['Understand the issue','Waiting for an operator request'],
    ['Gather and analyze data','Plant data will be validated and compared with baseline'],
    ['Evaluate possible causes','Evidence will be matched against source-grounded patterns'],
    ['Synthesize findings','A defensible hypothesis will be assembled'],
    ['Recommend actions','Verification-oriented next steps will be prepared'],
  ].map(([a,b]) => `<div class="timeline-step"><span class="step-dot"></span><div><strong>${a}</strong><small>${b}</small></div><time></time></div>`).join('');
  $('#hypothesisTitle').textContent = 'Awaiting investigation';
  $('#hypothesisCopy').textContent = 'Run an investigation to generate a source-grounded diagnostic hypothesis.';
  $('#evidenceList').innerHTML = '<li>Supporting evidence will appear after the investigation.</li>';
  $('#recommendationsList').innerHTML = '<li>Verification recommendations will appear after the investigation.</li>';
  $('#investigationInput').value = '';
  showView('investigations');
  $('#investigationInput').focus();
}

function renderActivity(result) {
  const timeline = $('#activityTimeline');
  const serverActivity = Array.isArray(result.activity) ? result.activity : [];
  // Show actual planner decisions; do not invent completed steps or hide replans.
  const actual = serverActivity.filter(a => a && typeof a === 'object' && ['reason','terminate'].includes(a.phase));
  const rows = actual.length ? actual : serverActivity.filter(a => a && typeof a === 'object');
  timeline.innerHTML = rows.length ? rows.map(a => `<div class="timeline-step done"><span class="step-dot"></span><div><strong>${esc(String(a.action || 'Agent step').replaceAll('_',' '))}</strong><small>${esc(a.summary || '')}</small></div><time></time></div>`).join('') : '<p>No execution trace available.</p>';
  const reason = result.termination_reason || 'Unknown';
  $('#activityStatus').textContent = reason === 'FINAL_ANSWER' ? 'Complete ✓' : `Stopped: ${reason.replaceAll('_',' ')}`;
}

function evidenceText(item) {
  if (typeof item === 'string') return item;
  if (!item || typeof item !== 'object') return String(item ?? '');
  return item.description || item.statement || item.metric || item.reason || item.evidence || JSON.stringify(item);
}

function renderResult(result) {
  state.lastResult = result;
  state.currentTaskId = result.task_id || state.currentTaskId;
  state.lastRelatedCases = result.related_cases || state.lastRelatedCases || [];
  renderDataset(result.dataset);
  renderActivity(result);
  state.evidenceActivation = result.evidence_activation || null;
  state.rootCauseComparison = result.root_cause_comparison || null;
  renderRootCause(state.rootCauseComparison);
  renderEvidenceButton();
  const d = result.diagnosis || {};
  $('#hypothesisTitle').textContent = d.id && d.id !== 'Awaiting investigation' ? String(d.id).replaceAll('_', ' ') : 'No actionable diagnosis';
  $('#hypothesisCopy').textContent = d.conclusion || result.final_answer || 'Investigation completed.';
  const ev = $('#evidenceList');
  ev.innerHTML = '';
  const evidence = d.evidence || [];
  if (evidence.length) {
    evidence.slice(0, 5).forEach((x, i) => {
      const li = document.createElement('li');
      li.innerHTML = `${esc(evidenceText(x))}${d.source_ids?.[i] ? ` <span class="source-tag">${esc(d.source_ids[i])}</span>` : ''}`;
      ev.appendChild(li);
    });
  } else ev.innerHTML = '<li>No additional structured evidence was returned.</li>';
  const rec = $('#recommendationsList');
  rec.innerHTML = '';
  const rs = d.verification_steps || [];
  if (rs.length) rs.slice(0, 5).forEach(x => { const li = document.createElement('li'); li.textContent = typeof x === 'string' ? x : JSON.stringify(x); rec.appendChild(li); });
  else rec.innerHTML = '<li>No additional verification steps were returned.</li>';
  addChat('agent', result.final_answer || 'Investigation completed.');
}

async function askAgent(text, diagnosticContext = null) {
  const message = String(text || '').trim();
  if (!message || $('#sendInvestigation').disabled) return;
  const requestScope = {dataset: state.dataset, plant: state.plantId};
  addChat('user', message);
  showWorkingActivity();
  renderSuggestions([]);
  $('#sendInvestigation').disabled = true;
  try {
    const response = await api('/api/agent', {
      method:'POST',
      body:JSON.stringify({
        message,
        dataset:state.dataset || null,
        plant_id:state.plantId,
        user_name:state.userName,
        task_id:diagnosticContext ? null : state.currentTaskId,
        diagnostic_context:diagnosticContext || {},
      })
    });

    if (requestScope.dataset !== state.dataset || requestScope.plant !== state.plantId) {
      toast('Workspace changed; previous investigation result was not displayed.');
      return;
    }
    const route = response.route || 'investigation';
    if (route === 'investigation') {
      state.currentTaskId = response.task_id || null;
      state.lastRelatedCases = response.related_cases || [];
      renderResult(response);
      if (response.data_quality_notice) {
        addChat('agent', `Data-quality note: ${response.data_quality_notice}`);
      }
      if (Array.isArray(response.proactive_insights) && response.proactive_insights.length) {
        addChat('agent', `I also noticed: ${response.proactive_insights.join(' ')}`);
      }
      toast('Investigation complete');
    } else if (route === 'knowledge' || route === 'followup') {
      state.lastSources = response.sources || [];
      addChat('agent', response.answer || 'Answer ready.');
      $('#activityStatus').textContent = route === 'knowledge' ? 'Knowledge answer ✓' : 'Follow-up complete ✓';
      $('#activityTimeline').innerHTML = `<div class="timeline-step done"><span class="step-dot"></span><div><strong>${route === 'knowledge' ? 'Search grounded knowledge' : 'Use investigation context'}</strong><small>${route === 'knowledge' ? 'Answered without running an unnecessary plant-data workflow' : 'Reused the current investigation, evidence and sources'}</small></div><time></time></div>`;
      if (response.related_cases) state.lastRelatedCases = response.related_cases;
    } else if (route === 'clarify') {
      addChat('agent', response.answer || 'Tell me what you would like to do.');
      $('#activityStatus').textContent = 'Clarification needed';
      $('#activityTimeline').innerHTML = `<div class="timeline-step current"><span class="step-dot"></span><div><strong>Understand the request</strong><small>I paused before running tools because the request was too broad to investigate responsibly.</small></div><time></time></div>`;
    } else if (route === 'degraded') {
      addChat('agent', response.answer || 'The full analytical runtime is temporarily unavailable.');
      $('#activityStatus').textContent = 'Safe fallback active';
      $('#activityTimeline').innerHTML = `<div class="timeline-step done"><span class="step-dot"></span><div><strong>Stop safely</strong><small>No diagnosis was fabricated. You can retry or continue with grounded knowledge.</small></div><time></time></div>`;
      if (response.reference) console.warn('AquaMind runtime reference:', response.reference);
    } else if (route === 'safety_block') {
      addChat('agent', response.answer || 'The requested action is outside AquaMind\'s safety boundary.');
      $('#activityStatus').textContent = 'Safety boundary ✓';
      $('#activityTimeline').innerHTML = `<div class="timeline-step done"><span class="step-dot"></span><div><strong>Request blocked safely</strong><small>No physical plant-control action was executed.</small></div><time></time></div>`;
    } else if (route === 'needs_data') {
      addChat('agent', response.answer || 'Select plant data to continue.');
      $('#activityStatus').textContent = 'Plant data required';
    }
    renderSuggestions(response.suggestions || []);
  } catch (e) {
    addChat('agent', `I could not complete that request. ${e.message}`);
    toast(e.message);
    $('#activityStatus').textContent = 'Attention required';
  } finally {
    $('#sendInvestigation').disabled = false;
  }
}

async function investigate(text) { return askAgent(text); }

async function refreshDatasets() {
  const data = await api('/api/datasets');
  state.datasets = data.datasets || [];
  const select = $('#datasetSelect');
  const list = $('#datasetList');
  select.innerHTML = '';
  list.innerHTML = '';
  state.datasets.forEach(d => {
    const opt = document.createElement('option'); opt.value = d.name; opt.textContent = d.name; select.appendChild(opt);
    const row = document.createElement('button'); row.type = 'button'; row.className = 'dataset-row'; row.innerHTML = `<strong>${esc(d.name)}</strong><small>Project dataset</small>`;
    row.onclick = () => { loadDataset(d.name); $('#datasetDrawer').classList.remove('open'); select.value = d.name; };
    list.appendChild(row);
  });
  if (!state.dataset && state.datasets.length) state.dataset = state.datasets.find(x => x.name === 'scaling_colloidal_fouling.csv')?.name || state.datasets[0].name;
  if (state.dataset && state.datasets.some(x => x.name === state.dataset)) { select.value = state.dataset; await loadDataset(state.dataset); }
  else if (state.datasets.length) { state.dataset = state.datasets[0].name; select.value = state.dataset; await loadDataset(state.dataset); }
}

async function uploadFile(file) {
  if (!file) return;
  const fd = new FormData(); fd.append('file', file);
  try {
    const res = await fetch('/api/upload', {method:'POST', body:fd});
    const body = await res.json();
    if (!res.ok) throw new Error(body.detail || 'Upload failed');
    if (state.dataset !== body.name) clearEvidenceWorkspace();
    state.dataset = body.name;
    localStorage.setItem('aquamind_dataset', body.name);
    renderDataset(body.summary);
    await refreshDatasets();
    toast(`Loaded ${file.name}`);
  } catch (e) { toast(e.message); }
}

function showView(name) {
  $$('.view').forEach(v => v.classList.remove('active-view'));
  const target = $(`#${name}View`);
  if (!target) return;
  target.classList.add('active-view');
  $$('.nav-item').forEach(b => b.classList.toggle('active', b.dataset.view === name));
  if (name === 'traces') loadTraces();
  if (name === 'knowledge') loadKnowledge();
  if (name === 'cases') loadCases();
  if (name === 'overview') renderOverview();
}

async function loadTraces() {
  try {
    const data = await api('/api/traces');
    $('#traceList').innerHTML = (data.traces || []).map(t => `<button class="trace-row interactive-row" data-trace="${esc(t.name)}"><strong>${esc(t.name)}</strong><span>${(t.size / 1024).toFixed(1)} KB</span></button>`).join('') || '<p>No validation traces found.</p>';
    $$('.trace-row[data-trace]').forEach(row => row.onclick = async () => {
      try { const d = await api(`/api/trace/${encodeURIComponent(row.dataset.trace)}`); openModal(row.dataset.trace, `<pre class="modal-pre">${esc(d.preview || 'No preview available.')}</pre>`); }
      catch (e) { toast(e.message); }
    });
  } catch (e) { toast(e.message); }
}

async function loadKnowledge() {
  try {
    const d = await api('/api/system-info');
    const labels = [['Authoritative Sources',d.sources],['Canonical Cases',d.cases],['Diagnostic Rules',d.rules],['Evidence Terms',d.evidence_terms]];
    $('#knowledgeStats').innerHTML = labels.map(x => `<div class="overview-stat"><small>${x[0]}</small><strong>${x[1] ?? '—'}</strong></div>`).join('');
  } catch (e) { toast(e.message); }
}

async function loadCases() {
  try {
    const d = await api('/api/cases?limit=50');
    const host = $('#caseLibraryContent');
    if (!host) return;
    host.innerHTML = (d.cases || []).map(c => `<button class="case-row interactive-row"><div><strong>${esc(c.title || c.case_id || 'Case')}</strong><small>${esc(c.category || c.domain || '')}</small></div><span>${esc(c.expected_label || 'View')}</span></button>`).join('') || '<div class="empty-state"><strong>No cases found</strong></div>';
  } catch (e) { toast(e.message); }
}

function renderOverview() {
  const d = state.datasetSummary;
  const m = d?.metrics || {};
  const cards = [['Plant','RO Train 1'],['Dataset',d?.filename || '—'],['Permeate Flow',m.permeate_flow?.value ? `${fmt(m.permeate_flow.value,0)} m³/h` : '—'],['Last Investigation',state.lastResult ? 'Completed' : 'Not run']];
  $('#overviewCards').innerHTML = cards.map(x => `<div class="overview-stat"><small>${x[0]}</small><strong>${esc(x[1])}</strong></div>`).join('');
}

function openModal(title, htmlContent) {
  $('#modalTitle').textContent = title;
  $('#modalBody').innerHTML = htmlContent;
  $('#modalBackdrop').classList.remove('hidden');
}
function closeModal() { $('#modalBackdrop').classList.add('hidden'); }

function showResultTab(name) {
  $$('.tab').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
  if (name === 'results') { $('.results-body').scrollTo({top:0, behavior:'smooth'}); return; }
  if (name === 'charts') { $('.chart-card').scrollIntoView({behavior:'smooth', block:'center'}); return; }
  if (name === 'system') { $('.system-card').scrollIntoView({behavior:'smooth', block:'center'}); return; }
  if (name === 'cases') { if (state.lastRelatedCases?.length) showRelatedCases(); else loadCases().then(() => showView('cases')); }
}

function cyclePeriod() {
  const values = [7, 30, 90];
  const idx = values.indexOf(state.periodDays);
  state.periodDays = values[(idx + 1) % values.length];
  localStorage.setItem('aquamind_period_days', String(state.periodDays));
  $('#periodButton').textContent = `▣ Last ${state.periodDays} days ⌄`;
  if (state.datasetSummary) renderChart(state.datasetSummary);
}

async function saveCurrentIncident() {
  if (!state.lastResult?.task_id) { toast('Run an investigation first'); return; }
  try {
    const saved = await api('/api/save-incident', {method:'POST', body:JSON.stringify({task_id:state.lastResult.task_id})});
    toast(saved.success === false ? (saved.error || 'Incident was not saved') : 'Incident saved');
  } catch (e) { toast(e.message); }
}

async function checkHealth() {
  try {
    await api('/api/health');
    $('#systemStatusText').textContent = 'System Ready';
    $('#systemStatusSubtext').textContent = 'AI agent online';
  } catch {
    $('#systemStatusText').textContent = 'System Attention';
    $('#systemStatusSubtext').textContent = 'Backend unavailable';
  }
}

function renderEvidenceButton() {
  const button = $('#openEvidenceWorkspace');
  const count = state.evidenceActivation?.status_counts?.matched;
  if (button) button.textContent = count == null ? 'Evidence' : `Evidence (${count})`;
}
function clearEvidenceWorkspace() {
  state.evidenceDraft = {};
  state.evidenceActivation = null;
  state.rootCauseComparison = null;
  renderRootCause(null);
  state.evidenceSuggestedOnly = false;
  renderEvidenceButton();
  const dialog = $('#evidenceWorkspace');
  if (dialog?.open) dialog.close();
}
function evidenceTextNode(tag, text, className) {
  const element = document.createElement(tag);
  element.textContent = String(text ?? '');
  if (className) element.className = className;
  return element;
}
function evidenceLabel(name) { return String(name).replaceAll('_', ' '); }
function renderRootCause(review) {
  const status = $('#rootCauseStatus'), notice = $('#rootCauseNotice');
  const results = $('#rootCauseResults'), checks = $('#rootCauseChecks'), policy = $('#rootCausePolicy');
  results.replaceChildren(); checks.replaceChildren(); policy.textContent = '';
  status.textContent = review ? evidenceLabel(review.status) : 'Awaiting investigation';
  if (!review) { notice.textContent = 'Run an investigation to compare diagnostic rule patterns.'; return; }
  policy.textContent = review.policy_note || '';
  if (review.status === 'blocked_by_guard') { notice.textContent = 'Diagnostic guard active: fault comparison withheld.'; return; }
  const counts = `${review.supported_label_count || 0} rule-supported · ${review.viable_label_count || 0} non-contradicted labels`;
  notice.textContent = `${counts}. ${review.status === 'reconcile_evidence' ? 'Reconcile data before relying on any hypothesis. ' : ''}${review.normalization_caution ? 'Raw decline is not supported by normalized flow. ' : ''}${review.conflicting_fields?.length ? 'Conflicts: ' + review.conflicting_fields.map(evidenceLabel).join(', ') + '. ' : ''}${review.legacy_primary_label ? 'Initial pattern: ' + evidenceLabel(review.legacy_primary_label) + (review.initial_pattern_status ? ' (' + evidenceLabel(review.initial_pattern_status) + ')' : '') + '. ' : ''}Review order is not a probability.`;
  const renderCase = (item, host) => {
    const details = document.createElement('details'); details.className = 'root-cause-case';
    details.append(evidenceTextNode('summary', `${item.case_id} · ${item.title} — ${evidenceLabel(item.status)}`));
    const format = c => `${evidenceLabel(c.field)}: ${c.observed == null ? 'not supplied' : JSON.stringify(c.observed)} (${c.provenance || 'no source'}) — ${c.status}; rule ${c.operator} ${JSON.stringify(c.expected)}`;
    (item.groups || []).forEach(group => details.append(evidenceTextNode('p', `${group.status.toUpperCase()} · ${group.alternatives.map(format).join(' OR ')}`, 'normalization-note')));
    if (item.optional_evidence?.length) details.append(evidenceTextNode('p', 'Optional evidence: ' + item.optional_evidence.map(format).join('; '), 'normalization-note'));
    details.append(evidenceTextNode('p', `Sources: ${(item.source_ids || []).join(', ')}`, 'normalization-note'));
    (item.verification_steps || []).forEach(step => details.append(evidenceTextNode('p', step, 'normalization-note')));
    if (item.inference_note) details.append(evidenceTextNode('p', item.inference_note, 'normalization-note'));
    host.append(details);
  };
  const hypotheses = review.hypotheses || [];
  const opposed = document.createElement('details');
  opposed.append(evidenceTextNode('summary', 'Contradicted rule patterns — not excluded physical faults'));
  let opposedCount = 0;
  const additional = document.createElement('details');
  additional.append(evidenceTextNode('summary', 'Additional candidate patterns'));
  let visibleCount = 0, additionalCount = 0;
  hypotheses.forEach(h => {
    const item = document.createElement('details'); item.className = 'root-cause-label';
    const best = h.cases[0];
    item.append(evidenceTextNode('summary', `${h.review_rank == null ? '' : 'Review ' + h.review_rank + ' · '}${evidenceLabel(h.label)} — ${evidenceLabel(h.status)}${h.legacy_primary ? ' · initial pattern' : ''}`),
      evidenceTextNode('p', `${best.met_groups}/${best.required_groups} required groups met · ${best.unresolved_groups} unresolved · ${best.opposing_groups} opposing (best reviewed case)`, 'normalization-note'));
    h.cases.forEach(c => renderCase(c, item));
    if (h.status === 'contradicted') { opposed.append(item); opposedCount++; }
    else if (h.status === 'rule_supported' || visibleCount < 5) { results.append(item); visibleCount++; }
    else { additional.append(item); additionalCount++; }
  });
  if (additionalCount) results.append(additional);
  if (opposedCount) results.append(opposed);
  if (review.context_findings?.length) {
    const context = document.createElement('details'); context.append(evidenceTextNode('summary', 'Operating-condition / normal-pattern context (not fault diagnoses)'));
    review.context_findings.forEach(c => renderCase(c, context)); results.append(context);
  }
  if (review.next_checks?.length) {
    const checkDetails = document.createElement('details');
    checkDetails.append(evidenceTextNode('summary', `Evidence to obtain or reconcile (${review.next_checks.length})`));
    const list = document.createElement('ol');
    review.next_checks.forEach(c => {
      const li = evidenceTextNode('li', `${evidenceLabel(c.field)} · ${c.affected_label_count} candidate label(s) · ${c.instruction}${c.operator_input_available ? '' : ' Requires runtime evidence.'}`);
      list.append(li);
    });
    checkDetails.append(list);
    const btn = evidenceTextNode('button', 'Open evidence workspace', 'tool-button'); btn.type = 'button'; btn.onclick = openEvidenceWorkspace; checkDetails.append(btn);
    checks.append(checkDetails);
  }
}
function renderEvidenceWorkspace() {
  $('#evidenceScope').textContent = `${state.plantId} | ${state.dataset || 'No dataset selected'}`;
  const a = state.evidenceActivation;
  const summary = $('#activationSummary');
  const matches = $('#activationMatches');
  const gaps = $('#activationGaps');
  summary.replaceChildren(); matches.replaceChildren(); gaps.replaceChildren();
  if (a) {
    const c = a.status_counts || {};
    summary.append(evidenceTextNode('strong', `${a.operational_rule_count} operational rules screened`),
      evidenceTextNode('p', `${c.matched || 0} matched · ${c.missing_evidence || 0} incomplete · ${c.contradicted || 0} contradicted`),
      evidenceTextNode('p', `${a.separate_safety_rule_count} safety rules remain separate. Matches are advisory.`));
    if (a.conflicts?.length) summary.append(evidenceTextNode('p', `Conflicting observations: ${a.conflicts.map(x => evidenceLabel(x.field)).join(', ')}. Reconcile before relying on a hypothesis.`, 'evidence-warning'));
    if (a.matches?.length) {
      matches.append(evidenceTextNode('h3', 'Matched rules — verification required'));
      a.matches.forEach(x => {
        const item = document.createElement('details');
        item.append(evidenceTextNode('summary', `${x.case_id} · ${x.title} (${x.outcome_type})`),
          evidenceTextNode('p', (x.matched_fields || []).map(f => `${evidenceLabel(f)}: ${a.evidence[f]} [${a.provenance[f] || 'unknown source'}]`).join('; ')),
          evidenceTextNode('p', `Sources: ${(x.source_ids || []).join(', ')}`));
        matches.append(item);
      });
    }
    if (a.candidates?.length) {
      gaps.append(evidenceTextNode('h3', `Evidence gaps — showing ${a.candidates.length} of ${a.candidate_count || a.candidates.length} possible investigations, not diagnoses`));
      a.candidates.forEach(x => {
        const item = document.createElement('details');
        item.append(evidenceTextNode('summary', `${x.case_id} · ${x.title}`), evidenceTextNode('p', `Missing: ${(x.missing_groups || []).map(g => g.map(evidenceLabel).join(' OR ')).join('; ')}`), evidenceTextNode('p', `Sources: ${(x.source_ids || []).join(', ')}`));
        gaps.append(item);
      });
    }
  } else summary.append(evidenceTextNode('p', 'Run an investigation to evaluate current evidence against the library. You can also add independently observed facts first.'));
  renderOperatorFields();
}
function renderOperatorFields() {
  const area = $('#operatorEvidenceFields'); area.replaceChildren();
  const query = $('#evidenceSearch').value.trim().toLowerCase();
  const suggested = new Set([...(state.evidenceActivation?.candidates || []).flatMap(c => (c.questions || []).map(q => q.name)), ...(state.rootCauseComparison?.next_checks || []).filter(c => c.operator_input_available).map(c => c.field)]);
  const schema = state.evidenceFields || [];
  const fields = schema.filter(f => (!state.evidenceSuggestedOnly || suggested.has(f.name) || Object.hasOwn(state.evidenceDraft, f.name)) && (!query || `${f.name.replaceAll('_', ' ')} ${f.description} ${f.domain}`.toLowerCase().includes(query)));
  fields.forEach(f => {
    const label = document.createElement('label');
    label.append(evidenceTextNode('strong', evidenceLabel(f.name)), evidenceTextNode('small', f.description));
    const select = document.createElement('select'); select.setAttribute('aria-label', evidenceLabel(f.name));
    const options = f.type === 'boolean' ? ['true', 'false'] : (f.allowed_values || []).filter(x => x !== 'unknown');
    [['', 'Unknown / not supplied'], ...options.map(v => [v, v === 'true' ? 'Observed / yes' : v === 'false' ? 'Confirmed absent / no' : v])].forEach(([value, title]) => { const option = evidenceTextNode('option', title); option.value = value; select.append(option); });
    select.value = Object.hasOwn(state.evidenceDraft, f.name) ? String(state.evidenceDraft[f.name]) : '';
    select.onchange = () => {
      if (select.value === '') delete state.evidenceDraft[f.name];
      else state.evidenceDraft[f.name] = f.type === 'boolean' ? select.value === 'true' : select.value;
      updateEvidenceCount();
    };
    label.append(select); area.append(label);
  });
  if (!fields.length) area.append(evidenceTextNode('p', 'No matching fields. Choose All fields or change your search.'));
  updateEvidenceCount();
}
function updateEvidenceCount() {
  const count = Object.keys(state.evidenceDraft).length;
  $('#evidenceCount').textContent = `${count} operator observation(s) selected; not independently verified by AquaMind.`;
  $('#runWithEvidence').disabled = !state.dataset || !count || $('#sendInvestigation').disabled;
}
async function openEvidenceWorkspace() {
  try {
    if (!state.evidenceFields) state.evidenceFields = (await api('/api/evidence-schema')).fields || [];
    $('#evidenceSearch').value = '';
    state.evidenceSuggestedOnly = Boolean(state.evidenceActivation?.candidates?.length || state.rootCauseComparison?.next_checks?.length);
    renderEvidenceWorkspace(); $('#evidenceWorkspace').showModal();
  } catch (e) { toast(e.message); }
}

function bind() {
  $('#openEvidenceWorkspace').onclick = openEvidenceWorkspace;
  $('#closeEvidenceWorkspace').onclick = () => $('#evidenceWorkspace').close();
  $('#evidenceSearch').oninput = renderOperatorFields;
  $('#showEvidenceGaps').onclick = () => { state.evidenceSuggestedOnly = true; renderOperatorFields(); };
  $('#showAllEvidence').onclick = () => { state.evidenceSuggestedOnly = false; renderOperatorFields(); };
  $('#clearEvidenceDraft').onclick = () => { state.evidenceDraft = {}; renderOperatorFields(); };
  $('#runWithEvidence').onclick = () => {
    if (!state.dataset || !Object.keys(state.evidenceDraft).length || $('#sendInvestigation').disabled) return;
    const context = {...state.evidenceDraft};
    $('#evidenceWorkspace').close();
    const input = $('#investigationInput');
    const message = input.value.trim() || 'Investigate current plant performance using the supplied structured observations.';
    input.value = '';
    askAgent(message, context);
  };

  $('#openWorkspace').onclick = () => { const name = $('#nameInput').value.trim(); if (!name) { toast('Enter your name'); return; } state.userName = name; openApp(); };
  $('#nameInput').addEventListener('keydown', e => { if (e.key === 'Enter') $('#openWorkspace').click(); });
  $('#themeToggle').onclick = () => { state.theme = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light'; document.documentElement.dataset.theme = state.theme; localStorage.setItem('aquamind_theme', state.theme); if (state.datasetSummary) renderChart(state.datasetSummary); };
  $$('.nav-item').forEach(b => b.onclick = () => showView(b.dataset.view));
  $('#newInvestigation').onclick = resetInvestigation;
  $('#investorDemo').onclick = async () => { try { const d = await api('/api/demo-scenario'); if (d.dataset) { await loadDataset(d.dataset); $('#datasetSelect').value = d.dataset; } resetInvestigation(); $('#investigationTitle').textContent = d.title || 'Guided Demo'; await askAgent(d.prompt); } catch (e) { toast(e.message); } };
  $('#overviewNewInvestigation').onclick = resetInvestigation;
  $('#sendInvestigation').onclick = () => { const x = $('#investigationInput'); const text = x.value; x.value = ''; investigate(text); };
  $('#investigationInput').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('#sendInvestigation').click(); } });
  $('#globalSearch').addEventListener('keydown', e => { if (e.key === 'Enter') { showView('investigations'); const text = e.target.value; e.target.value = ''; investigate(text); } });
  $('#plantDataButton').onclick = () => $('#datasetDrawer').classList.add('open');
  $('#closeDrawer').onclick = () => $('#datasetDrawer').classList.remove('open');
  $('#uploadFile').onchange = e => uploadFile(e.target.files[0]);
  $('#attachFile').onchange = e => uploadFile(e.target.files[0]);
  $('#saveSettings').onclick = () => { const nextPlant = $('#plantIdInput').value.trim() || 'RO-TRAIN-01'; if (nextPlant !== state.plantId) clearEvidenceWorkspace(); state.plantId = nextPlant; localStorage.setItem('aquamind_plant_id', state.plantId); $('#plantCardId').textContent = state.plantId; const name = $('#settingsName').value.trim(); if (name) setUser(name); const ds = $('#datasetSelect').value; if (ds) loadDataset(ds); toast('Workspace settings saved'); };
  $('#helpButton').onclick = () => openModal('How to use AquaMindAI-Agent', '<p>Select or upload plant CSV data, describe the operating issue, then review the evidence-grounded hypothesis and verification steps. AquaMind does not authorize physical plant action.</p>');
  $('#plantCardButton').onclick = () => showView('settings');
  $('#userMenuButton').onclick = () => showView('settings');
  $('#investigationMenuButton').onclick = () => $('#investigationMenu').classList.toggle('hidden');
  $('#saveIncidentMenu').onclick = () => { $('#investigationMenu').classList.add('hidden'); saveCurrentIncident(); };
  $('#exportInvestigationMenu').onclick = () => { $('#investigationMenu').classList.add('hidden'); exportCurrentInvestigation(); };
  $('#explainHypothesis').onclick = () => askAgent('Explain why you reached this conclusion and show the strongest supporting evidence.');
  $('#resetInvestigationMenu').onclick = () => { $('#investigationMenu').classList.add('hidden'); resetInvestigation(); };
  $$('.tab').forEach(b => b.onclick = () => showResultTab(b.dataset.tab));
  $('#periodButton').onclick = cyclePeriod;
  $('#evidenceViewAll').onclick = () => openModal('Supporting Evidence', `<ol class="modal-list">${[...$('#evidenceList').children].map(x => `<li>${x.innerHTML}</li>`).join('')}</ol>${state.lastSources?.length ? `<h3>Grounding sources</h3><ul>${state.lastSources.slice(0,8).map(s => `<li>${esc(s.source_id || s.id || s.title || 'Source')}</li>`).join('')}</ul>` : ''}`);
  $('#knowledgeAskButton').onclick = () => { const q = $('#knowledgeAskInput').value.trim(); if (!q) return; showView('investigations'); $('#knowledgeAskInput').value = ''; askAgent(q); };
  $('#knowledgeAskInput').addEventListener('keydown', e => { if (e.key === 'Enter') $('#knowledgeAskButton').click(); });
  $('#closeModal').onclick = closeModal;
  const buildReportUrl = endpoint => {
    const lang = ($('#reportLangSelect') && $('#reportLangSelect').value) || 'en';
    const currency = ($('#reportCurrencySelect') && $('#reportCurrencySelect').value) || 'USD';
    const params = new URLSearchParams({ lang, currency });
    if (state.dataset) params.set('dataset', state.dataset);
    return `${endpoint}?${params.toString()}`;
  };
  if ($('#previewReportBtn')) {
    $('#previewReportBtn').onclick = () => window.open(buildReportUrl('/api/report/html'), '_blank', 'noopener,noreferrer');
  }
  if ($('#downloadReportBtn')) {
    $('#downloadReportBtn').onclick = () => {
      const url = buildReportUrl('/api/report/pdf');
      const a = document.createElement('a');
      a.href = url;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      document.body.appendChild(a);
      a.click();
      a.remove();
    };
  }
  $('#modalBackdrop').addEventListener('click', e => { if (e.target === $('#modalBackdrop')) closeModal(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') { closeModal(); $('#datasetDrawer').classList.remove('open'); $('#investigationMenu').classList.add('hidden'); } });
  window.addEventListener('resize', () => state.datasetSummary && renderChart(state.datasetSummary));
}

window.addEventListener('DOMContentLoaded', async () => {
  try {
    bind();
    $('#nameInput').value = state.userName;
    $('#plantIdInput').value = state.plantId;
    $('#plantCardId').textContent = state.plantId;
    $('#periodButton').textContent = `▣ Last ${state.periodDays} days ⌄`;
    if (state.userName) openApp();
    await Promise.all([refreshDatasets(), checkHealth()]);
    renderOverview();
    loadCompetitiveEdgeWidgets();
  } catch (e) {
    console.error(e);
    toast(`Interface error: ${e.message}`);
  }
});


async function loadCompetitiveEdgeWidgets() {
  try {
    const marine = await api('/api/marine-intake?turbidity_ntu=2.0&chlorophyll_ug_l=1.5&shutdown_hours=0');
    renderCrossStage(marine.cross_stage_root_cause);
  } catch { /* non-blocking */ }
  try {
    const roi = await api('/api/roi-scenarios?currency=USD');
    renderRoiScenarios(roi);
  } catch { /* non-blocking */ }
  try {
    const exp = await api('/api/explainability/score', {
      method: 'POST',
      body: JSON.stringify({
        provided_fields: 6,
        expected_fields: 8,
        sensor_health_passed: 4,
        sensor_health_total: 4,
        steps: [
          { order: 1, stage: 'intake', tool_selected: 'marine_intake_guard', reason: 'Screen upstream seawater risk first.', status: 'PASS', output_summary: 'Nominal baseline.' },
          { order: 2, stage: 'roi', tool_selected: 'roi_scenarios', reason: 'Compute illustrative Gross vs Net ROI.', status: 'PASS', output_summary: '3 scenarios generated.' },
        ],
      }),
    });
    renderExplainability(exp);
  } catch { /* non-blocking */ }

  const dlBtn = $('#downloadSampleCsvBtn');
  if (dlBtn) {
    dlBtn.onclick = () => {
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
    };
  }

  const runBtn = $('#runShiftCsvBtn');
  if (runBtn) {
    runBtn.onclick = async () => {
      const input = $('#shiftCsvInput');
      const out = $('#shiftCsvOutput');
      if (!input?.files?.length) {
        toast('Select a shift CSV file first.');
        return;
      }
      const fd = new FormData();
      fd.append('file', input.files[0]);
      try {
        const res = await fetch('/api/diagnose/csv', { method: 'POST', body: fd });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || `Error ${res.status}`);
        renderCrossStage(body.cross_stage_root_cause);
        renderExplainability({ ...(body.confidence_score || {}), execution_trace: body.execution_trace });
        if (out) {
          out.innerHTML = `<strong>${esc(body.rows_parsed)} row(s) parsed</strong> · <code>${esc(body.data_disclosure)}</code><br>${esc(body.cooling_vs_fouling_summary)}<br>Confidence: <strong>${esc(body.confidence_score?.score)}/100 (${esc(body.confidence_score?.level)})</strong>`;
        }
      } catch (err) {
        if (out) out.textContent = `CSV screening error: ${err.message}`;
      }
    };
  }
}

function renderCrossStage(cs) {
  const el = $('#crossStageChain');
  const sumEl = $('#crossStageSummary');
  if (!el || !cs?.stages) return;
  el.innerHTML = cs.stages.map((st, i) => `
    <div class="cs-node"><strong>${esc(st.label_en)}</strong><span class="cs-pill ${esc(st.status)}">${esc(st.status)}</span></div>
    ${i < cs.stages.length - 1 ? '<span class="cs-arrow">→</span>' : ''}
  `).join('');
  if (sumEl) sumEl.textContent = cs.chain_summary_en || '';
}

function renderExplainability(exp) {
  const badge = $('#confidenceBadge');
  const bd = $('#confidenceBreakdown');
  const tr = $('#executionTraceList');
  if (badge && exp?.score !== undefined) {
    badge.textContent = `${exp.score}% · ${exp.level || ''}`;
  }
  if (bd && Array.isArray(exp?.factors)) {
    bd.innerHTML = exp.factors.map(f => `<div><strong>${f.delta >= 0 ? '+' : ''}${f.delta}</strong> — ${esc(f.reason_en)}</div>`).join('');
  }
  if (tr && Array.isArray(exp?.execution_trace?.steps)) {
    tr.innerHTML = `<table class="edge-table"><thead><tr><th>#</th><th>Tool</th><th>Status</th><th>Reason</th></tr></thead><tbody>${
      exp.execution_trace.steps.map(s => `<tr><td>${esc(s.order)}</td><td><code>${esc(s.tool_selected)}</code></td><td>${esc(s.status)}</td><td>${esc(s.reason)}</td></tr>`).join('')
    }</tbody></table>`;
  }
}

function renderRoiScenarios(roi) {
  const el = $('#roiScenariosTable');
  if (!el || !roi?.scenarios) return;
  const rows = ['conservative', 'base', 'optimistic'].map(k => roi.scenarios[k]).filter(Boolean);
  el.innerHTML = `<table class="edge-table"><thead><tr><th>Scenario</th><th>Gross (USD)</th><th>Cost (USD)</th><th>Net (USD)</th><th>Net (AED)</th><th>Payback</th></tr></thead><tbody>${
    rows.map(s => `<tr><td><strong>${esc(s.label)}</strong></td><td>${fmt(s.gross_annual_savings_usd, 0)}</td><td>${fmt(s.total_annual_cost_usd, 0)}</td><td><strong>${fmt(s.net_annual_savings_usd, 0)}</strong></td><td>${fmt(s.net_annual_savings_aed, 0)}</td><td>${s.payback_months ? s.payback_months.toFixed(1) + ' mo' : '—'}</td></tr>`).join('')
  }</tbody></table>`;
}
