/* ========================================================================== */
/* AQUAMIND | AI AGENT — PERMEATE CREST · PURE PRECISION                      */
/* 7-Module Executive Platform Controller (Read-Only Advisory Layer)          */
/* ========================================================================== */

const USD_TO_AED = 3.6725;
const STORAGE_KEYS = {
  lang: 'aquamind_lang',
  currency: 'aquamind_currency',
  theme: 'aquamind_theme',
  entered: 'aquamind_entered',
  plant: 'aquamind_plant_profile',
  history: 'aquamind_run_history',
  reviews: 'aquamind_review_log',
};

const DEFAULT_PLANT_PROFILE = {
  name: 'RO-TRAIN-01 (Coastal SWRO Demo)',
  location: 'Coastal UAE / KSA',
  capacity_m3_day: 5000,
  operating_days_yr: 330,
  stages: 'Single-Stage',
  vessels: 12,
  elements_per_vessel: 7,
  recovery_target_pct: 42,
  membrane_type: 'Spiral-wound TFC',
  membrane_model: 'SW30XLE-400 (illustrative)',
  nominal_flow_m3_h: 208.3,
  active_area_m2: 3100,
  design_feed_pressure_bar: 55.2,
  design_dp_bar: 2.05,
  design_salt_rejection_pct: 99.6,
  ref_temp_c: 25,
  feed_source: 'Open Seawater Intake',
  feed_tds_mg_l: 38000,
  temp_range_c: '20–32°C',
  baseline_turbidity_ntu: 2.0,
  design_sdi_15: 3.0,
};

const CANONICAL_FIELDS = [
  { key: 'timestamp', aliases: ['timestamp', 'time', 'date', 'ts'] },
  { key: 'feed_temp_c', aliases: ['feed_temp_c', 'temp_c', 'temperature_c', 'feed_temperature_c'] },
  { key: 'feed_tds_mg_l', aliases: ['feed_tds_mg_l', 'tds_mg_l', 'conductivity_us_cm', 'feed_conductivity_us_cm'] },
  { key: 'feed_pressure_bar', aliases: ['feed_pressure_bar', 'pressure_bar'] },
  { key: 'permeate_flow_m3_h', aliases: ['permeate_flow_m3_h', 'flow_m3_h'] },
  { key: 'dp_bar', aliases: ['dp_bar', 'differential_pressure_bar', 'delta_p_bar'] },
  { key: 'turbidity_ntu', aliases: ['turbidity_ntu', 'intake_turbidity_ntu'] },
  { key: 'sdi_15', aliases: ['sdi_15', 'sdi15'] },
];

const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];

function loadJson(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function saveJson(key, val) {
  try {
    localStorage.setItem(key, JSON.stringify(val));
  } catch { /* storage quota fallback */ }
}

const state = {
  lang: localStorage.getItem(STORAGE_KEYS.lang) || 'en',
  currency: localStorage.getItem(STORAGE_KEYS.currency) || 'USD',
  theme: localStorage.getItem(STORAGE_KEYS.theme) || 'light',
  entered: sessionStorage.getItem(STORAGE_KEYS.entered) === '1',
  activeTab: 'plant',
  activePreset: 'cooling',
  activeScenario: 'delay_cip_14d',
  plant: { ...DEFAULT_PLANT_PROFILE, ...loadJson(STORAGE_KEYS.plant, {}) },
  history: loadJson(STORAGE_KEYS.history, []),
  reviews: loadJson(STORAGE_KEYS.reviews, []),
  lastCsvMeta: null,
  lastMarine: null,
  lastConfidence: { score: 85, level: 'HIGH', abstain_recommended: false, factors: [] },
  lastAgentSteps: [],
};

const SAMPLE_DATASETS = [
  {
    file: '01_optimal_baseline_30shifts.csv',
    rows: 30,
    preset: 'cooling',
    badge: 'BASELINE',
    badgeCls: 'badge-mint',
    title_en: '01 · Optimal Baseline (30 Shifts)',
    title_ar: '01 · خط الأساس المثالي (30 وردية)',
    desc_en: 'Stable SWRO operation (~26°C, low turbidity, steady NPF & salt rejection).',
    desc_ar: 'تشغيل مستقر لتحلية مياه البحر (~26°C، عكارة منخفضة، تدفق معياري ثابت).',
  },
  {
    file: '02_seasonal_cooling_false_alarm_30shifts.csv',
    rows: 30,
    preset: 'cooling',
    badge: 'COOLING',
    badgeCls: 'badge-amber',
    title_en: '02 · Seasonal Cooling False Alarm (30 Shifts)',
    title_ar: '02 · إنذار التبريد الموسمي الكاذب (30 وردية)',
    desc_en: 'Feed cooling (~28°C → 18°C): raw flow drops ~15.9% while NPF stays ~0%.',
    desc_ar: 'تبريد مياه التغذية (~28°C ← 18°C): ينخفض التدفق الخام ~15.9% بينما يبقى المعياري ~0%.',
  },
  {
    file: '03_true_membrane_fouling_30shifts.csv',
    rows: 30,
    preset: 'decline',
    badge: 'FOULING',
    badgeCls: 'badge-crit',
    title_en: '03 · True Membrane Fouling (30 Shifts)',
    title_ar: '03 · اتساخ الأغشية الحقيقي (30 وردية)',
    desc_en: 'Stable temp, rising ΔP, declining NPF (~-15%), and rising permeate conductivity.',
    desc_ar: 'حرارة مستقرة، ارتفاع ΔP، انخفاض التدفق المعياري (~-15%)، وارتفاع الموصلية.',
  },
  {
    file: '04_high_tide_intake_turbidity_24shifts.csv',
    rows: 24,
    preset: 'turbidity',
    badge: 'INTAKE',
    badgeCls: 'badge-amber',
    title_en: '04 · High Tide Intake Turbidity (24 Shifts)',
    title_ar: '04 · ارتفاع عكارة المأخذ (24 وردية)',
    desc_en: 'Turbidity spike → SDI 15 rise → shorter DMF runs → cartridge ΔP surge.',
    desc_ar: 'قفزة عكارة ← ارتفاع SDI 15 ← تقصير تشغيل DMF ← ارتفاع ΔP للخراطيش.',
  },
  {
    file: '05_incomplete_sensor_drift_18shifts.csv',
    rows: 18,
    preset: 'injection',
    badge: 'ABSTAIN',
    badgeCls: 'badge-crit',
    title_en: '05 · Incomplete / Sensor Drift (18 Shifts)',
    title_ar: '05 · بيانات ناقصة وانحراف مستشعرات (18 وردية)',
    desc_en: 'Missing cells and drift spikes triggering sensor-health warnings & abstention.',
    desc_ar: 'خلايا مفقودة وانحرافات قراءة تفعّل تحذيرات المستشعرات والامتناع الصريح.',
  },
];

const I18N = {
  en: {
    slogan: 'PURE PRECISION',
    entrySubtitle: 'PURE PRECISION',
    heroTagline: 'The Read-Only Intelligence Layer for RO Operations',
    sidebarTagline: 'The Read-Only Intelligence Layer for RO Operations',
    signInHeading: 'Sign in',
    signInLead: 'RO Operations Intelligence Platform',
    emailLabel: 'Email',
    emailRequired: 'Please enter an email address.',
    passwordLabel: 'Password',
    signInBtn: 'Sign In',
    orLabel: 'or',
    judgeDemoBtn: 'Explore Interactive Workspace',
    entryFooter: 'Read-only advisory platform · No PLC/SCADA write access · Sample datasets contain synthetic benchmark telemetry.',
    demoLocalBadge: 'LOCAL STATE',
    localDemoLogBadge: 'LOCAL LOG — NO PLC/SCADA ACTUATION',
    deterministicBadge: 'DETERMINISTIC PYTHON — NOT LLM-ESTIMATED',
    readOnlyHumanBadge: 'READ-ONLY — HUMAN APPROVAL REQUIRED',
    exportReport: 'Export Report',
    entryViewBtn: 'Sign Out',
    sampleLibTitle: 'Sample Datasets Library (5 Complete Benchmark CSVs)',
    sampleLibSub: 'Download any benchmark CSV or load it directly into the Day-1 shift diagnostic analyzer.',
    stripPlant: 'Plant',
    stripCapacity: 'Capacity',
    stripRecovery: 'Recovery Target',
    stripTds: 'Feed TDS',
    editPlantBtn: 'Edit Profile',
    mod01: 'Plant Intelligence',
    mod02: 'Data Intelligence',
    mod03: 'Engineering Intelligence',
    mod04: 'Risk & Condition',
    mod05: 'AquaMind AI Agent',
    mod06: 'Engineer Review Center',
    mod07: 'Evidence & Audit Center',
    mod01Sub: 'Digital plant identity card persisted locally in browser storage. Active values propagate across modules 02–07.',
    mod02Sub: 'Day-1 CSV intake, canonical column mapping, unit conversions, sensor health gate, and local run snapshots.',
    mod03Sub: 'ASTM D4516-19a-based normalization of supported parameters, pretreatment diagnostics, and virtual soft sensors.',
    mod04Sub: 'Observed indicators separated from candidate causes, 10-domain forecasting, what-if simulator, ROI & Carbon ESG.',
    mod05Sub: 'Bounded, read-only engineering reasoning layer — NOT a generic chatbot. Deterministic tools execute before advisory synthesis.',
    mod06Sub: 'Human-in-the-Loop governance log persisted locally. No PLC/SCADA write capability in the current prototype.',
    mod07Sub: 'Reports, review traceability, cryptographic SHA-256 chain checks, abstention certificates, and verified safety telemetry.',
    secPlantProfile: 'Plant Profile',
    secRoConfig: 'RO Configuration',
    secMembrane: 'Membrane Specifications',
    secDesign: 'Design Parameters',
    secFeedWater: 'Feed Water Characteristics',
    lblPlantName: 'Plant Name',
    lblLocation: 'Location',
    lblCapacity: 'Nominal Capacity (m³/day)',
    lblOpDays: 'Operating Days / Yr',
    lblStages: 'Stages',
    lblVessels: 'Vessels',
    lblElements: 'Elements / Vessel',
    lblRecovery: 'Recovery Target (%)',
    lblMemType: 'Membrane Type',
    lblMemModel: 'Model / Series (optional)',
    lblNomFlow: 'Nominal Permeate Flow (m³/h)',
    lblActiveArea: 'Active Area (m²)',
    lblDesignFeedP: 'Design Feed Pressure (bar)',
    lblDesignDp: 'Design ΔP (bar)',
    lblDesignRej: 'Design Salt Rejection (%)',
    lblRefTemp: 'Reference Temp (°C)',
    lblFeedSource: 'Source',
    lblFeedTds: 'TDS (mg/L)',
    lblTempRange: 'Typical Temp Range (°C)',
    lblBaseTurb: 'Baseline Turbidity (NTU)',
    lblDesignSdi: 'Design SDI 15',
    btnSaveProfile: 'Save Plant Profile',
    btnResetProfile: 'Reset to Defaults',
    btnNextData: 'Proceed to 02 Data Intelligence →',
    csvDisclosureTitle: 'Data Quality Gate:',
    csvDisclosureBody: 'Day-1 CSV enables preliminary screening using available operational measurements; missing or insufficient evidence triggers explicit abstention.',
    qualityGateBanner: 'Untrusted or incomplete data triggers Abstention instead of unsupported diagnosis.',
    csvTitle: 'Day-1 CSV Shift Diagnostic (1–500 rows, ≤ 1 MB)',
    analyzeCsv: 'Analyze Shift CSV',
    downloadSampleCsv: 'Download Sample Shift CSV',
    mappingTitle: 'Interactive Data Mapping Preview (Canonical RO Fields)',
    thCanonical: 'Canonical Field',
    thDetected: 'Detected CSV Column',
    thSampleVal: 'Sample Value',
    thStatus: 'Status',
    sensorHealthTitle: 'Missing Data & Sensor Anomaly Screening',
    lblMissingVals: 'Missing Values',
    lblGateStatus: 'Quality Gate',
    thCheck: 'Check',
    thSignal: 'Signal',
    unitConvTitle: 'Unit Conversion Helper',
    lblFlowConv: 'Flow',
    lblPressConv: 'Pressure',
    lblTempConv: 'Temperature',
    lblTdsConv: 'Salinity / Cond.*',
    lblUnit: 'Unit',
    convApproxNote: '*Approx. conversion uses TDS ≈ 0.64 × EC (µS/cm) for illustrative seawater screening; site-specific ionic factor varies with temperature and composition.',
    historyTitle: 'Historical Run Snapshots',
    btnSaveSnapshot: 'Save Current Run',
    btnClearHistory: 'Clear',
    thTimestamp: 'Timestamp',
    thPlant: 'Plant',
    thSource: 'Run / Source',
    thRows: 'Rows',
    thNormDelta: 'Norm Δ',
    thAction: 'Action',
    presetsTitle: 'One-Click Scenario Presets',
    presetCooling: 'Cooling-Only False Alarm (cooling_only_synthetic)',
    presetDecline: 'True Membrane Decline (true_decline_synthetic)',
    presetTurbidity: 'High Intake Turbidity',
    presetInjection: 'Prompt Injection Test',
    kpiNpf: 'Normalized Permeate Flow (NPF)',
    astmDisclosure: 'ASTM D4516-19a-based normalization of supported parameters',
    kpiRawVsNorm: 'Raw vs. Normalized Δ',
    kpiSaltRej: 'Salt Rejection (%)',
    kpiSaltRejSub: 'Conductivity-based estimate',
    kpiDp: 'Differential Pressure (ΔP)',
    kpiDpSub: 'Feed-to-concentrate drop',
    kpiRecovery: 'Recovery Rate (%)',
    kpiRecoverySub: 'Matches active plant target',
    kpiTcf: 'Temperature Correction Factor (TCF)',
    chartTitle: 'Raw vs. Normalized Flow (m³/h) — Intermediate Transparency',
    marineInputsTitle: 'Pretreatment & Marine Intake Screening (GET /api/marine-intake)',
    runScreen: 'Run Screening',
    crossStageTitle: 'Cross-Stage Root Cause Chain (Intake Turbidity → DMF/SDI → Cartridge ΔP → RO Membranes)',
    softSensorsTitle: 'Virtual Soft Sensors (POST /api/soft-sensors)',
    essDisclosure: 'Evidence Sufficiency Score — internal heuristic, not a calibrated probability',
    obsTag: 'OBSERVED INDICATOR',
    candCauseLabel: 'CANDIDATE CAUSE (REQUIRES INSPECTION):',
    forecastTitle: 'Abnormal Trends & 10-Domain Operational Forecast',
    lblHorizon: 'Horizon',
    whatIfTitle: 'What-If Scenario Simulator (5 Scenarios)',
    roiTitle: 'ROI & Economics — Proposed Base SaaS Subscription',
    saasDisclosure: '$12,000 / licensed plant deployment / year proposed base SaaS subscription (bespoke onboarding & dedicated human support excluded).',
    lblGrossSavings: 'Gross Savings (USD)',
    lblSubCost: 'Subscription (USD/yr)',
    lblSetupCost: 'Setup (USD)',
    lblHostingCost: 'Hosting Est. (USD/yr)',
    thScenario: 'Scenario',
    thRecoveryPct: 'Assumed Recovery of Modeled Losses (%)',
    thGross: 'Gross Savings',
    thCost: 'Annual Cost',
    thNet: 'Net Savings',
    thPayback: 'Subscription Cost Payback',
    carbonTitle: 'Scope 2 Carbon ESG Summary',
    modelLayerNote: 'gemini-3.5-flash-lite runs behind a swappable model layer (announced retirement on/after 21 July 2027). Graceful deterministic fallback remains active offline.',
    agentAskTitle: 'Bounded Engineering Query',
    promptQ1: 'Why did permeate flow drop?',
    promptQ2: 'Is CIP justified right now?',
    promptQ3: 'What upstream evidence is missing?',
    agentPlaceholder: 'Ask an RO engineering question (read-only analysis)...',
    btnRunAgent: 'Run Bounded Analysis',
    traceTitle: 'Live Tool-Call Execution Trace (choose_action())',
    synthTitle: 'Multi-Source Evidence Synthesizer',
    knowsTitle: 'What the Agent Knows',
    notKnowsTitle: 'What the Agent Does Not Know',
    btnOpenAbstain: 'Inspect Abstention Certificate →',
    advisoryTitle: 'Justified Advisory Recommendation',
    btnSendToReview: 'Review & Sign-Off in 06 Engineer Review Center →',
    caseCtxTitle: 'Active Case Context',
    engSignOffTitle: 'Engineer Identity & Decision',
    lblEngName: 'Engineer Name *',
    lblEngRole: 'Role / Title *',
    lblEngNotes: 'Reason / Engineering Notes (required for Reject / Request More Evidence / Escalate)',
    actAccept: 'Accept Recommendation',
    actReject: 'Reject Recommendation',
    actMoreEv: 'Request More Evidence',
    actNote: 'Save Engineering Note',
    actEscalate: 'Escalate Critical Finding',
    reviewHistoryTitle: 'Review History Log',
    btnExportReviewJson: 'Export Review Log (JSON)',
    btnClearDemoLog: 'Clear Demo Log',
    thIsoTs: 'ISO Timestamp',
    thEng: 'Engineer & Role',
    thDecision: 'Decision',
    thNotes: 'Reason / Notes',
    telemetryTitle: 'Safety & Verification Telemetry',
    telTests: 'Automated Tests',
    telInject: 'Prompt-Injection Blocked',
    telBenign: 'Benign Cases Passed',
    telSensors: 'Sensor-Health Checks',
    reportsTitle: 'Engineering Reports (GET /api/report/html)',
    btnReportEnUsd: 'Export Lab Report (EN / USD)',
    btnReportArAed: 'Export Lab Report (AR / AED)',
    btnPrintPdf: 'Print / Save as PDF',
    revSummaryTitle: 'Recommendation & Review Summary',
    evTraceTitle: 'Evidence Traceability Summary',
    hashChainTitle: 'SHA-256 Integrity Verification',
    btnVerifyChain: 'Verify Chain',
    btnTamperTest: 'Tamper Test',
    hashChainNote: 'SHA-256 hash chaining detects edits to existing entries; it does not prevent full chain rewrite.',
    abstainTitle: 'Abstention Certificates (POST /api/abstention/check)',
    btnNominalCheck: 'Nominal Check',
    btnSimBlock: 'Simulate Safety Block',
  },
  ar: {
    slogan: 'نقاء دقيق',
    entrySubtitle: 'نقاء دقيق',
    heroTagline: 'طبقة الذكاء للقراءة فقط لعمليات التناضح العكسي (RO)',
    sidebarTagline: 'طبقة الذكاء للقراءة فقط لعمليات التناضح العكسي',
    signInHeading: 'تسجيل الدخول',
    signInLead: 'منصة ذكاء عمليات التناضح العكسي (RO)',
    emailLabel: 'البريد الإلكتروني',
    emailRequired: 'يرجى إدخال بريد إلكتروني.',
    passwordLabel: 'كلمة المرور',
    signInBtn: 'دخول',
    orLabel: 'أو',
    judgeDemoBtn: 'استكشاف مساحة العمل التفاعلية',
    entryFooter: 'منصة استشارية للقراءة فقط · لا توجد صلاحية كتابة على PLC/SCADA · مجموعات البيانات النموذجية تحتوي على قياسات مرجعية اصطناعية.',
    demoLocalBadge: 'حالة محلية',
    localDemoLogBadge: 'سجل محلي — لا يوجد تحكم PLC/SCADA',
    deterministicBadge: 'بايثون حتمي — غير مُقدَّر بواسطة LLM',
    readOnlyHumanBadge: 'للقراءة فقط — يتطلب اعتماد المهندس',
    exportReport: 'تصدير التقرير',
    entryViewBtn: 'تسجيل الخروج',
    sampleLibTitle: 'مكتبة البيانات النموذجية (5 ملفات CSV مرجعية كاملة)',
    sampleLibSub: 'قم بتنزيل أي ملف CSV مرجعي أو تحميله مباشرةً إلى محلل تشخيص الورديات.',
    stripPlant: 'المحطة',
    stripCapacity: 'السعة',
    stripRecovery: 'نسبة الاستخلاص',
    stripTds: 'أملاح التغذية',
    editPlantBtn: 'تعديل الملف',
    mod01: 'ذكاء المحطة',
    mod02: 'ذكاء البيانات',
    mod03: 'الذكاء الهندسي',
    mod04: 'المخاطر والحالة',
    mod05: 'وكيل AquaMind الذكي',
    mod06: 'مركز مراجعة المهندس',
    mod07: 'مركز الأدلة والتدقيق',
    mod01Sub: 'بطاقة هوية رقمية للمحطة محفوظة محلياً في المتصفح وتنعكس على الوحدات 02–07.',
    mod02Sub: 'إدخال ملف CSV لليوم الأول ومطابقة الأعمدة وتحويل الوحدات وبوابة جودة المستشعرات واللقطات التاريخية.',
    mod03Sub: 'تطبيع قائم على ASTM D4516-19a للمعاملات المدعومة وتشخيص المعالجة الأولية والمستشعرات الافتراضية.',
    mod04Sub: 'فصل المؤشرات المرصودة عن الأسباب المحتملة، التنبؤ بـ 10 مجالات، المحاكاة، العائد والكربون.',
    mod05Sub: 'وكيل هندسي مقيّد للقراءة فقط — وليس روبوت محادثة عاماً. تُنفَّذ الأدوات الحتمية قبل التوصية.',
    mod06Sub: 'سجل حوكمة بمراجعة بشرية محفوظ محلياً. لا توجد صلاحية كتابة على PLC/SCADA.',
    mod07Sub: 'التقارير، تتبع الأدلة، التحقق بسلسلة SHA-256، شهادات الامتناع، ومؤشرات السلامة.',
    secPlantProfile: 'ملف المحطة',
    secRoConfig: 'تهيئة التناضح العكسي (RO)',
    secMembrane: 'مواصفات الأغشية',
    secDesign: 'معاملات التصميم',
    secFeedWater: 'خصائص مياه التغذية',
    lblPlantName: 'اسم المحطة',
    lblLocation: 'الموقع',
    lblCapacity: 'السعة الاسمية (m³/day)',
    lblOpDays: 'أيام التشغيل / السنة',
    lblStages: 'المراحل',
    lblVessels: 'الأوعية الضغطية',
    lblElements: 'العناصر / وعاء',
    lblRecovery: 'الاستخلاص المستهدف (%)',
    lblMemType: 'نوع الغشاء',
    lblMemModel: 'الموديل / السلسلة (اختياري)',
    lblNomFlow: 'التدفق الاسمي (m³/h)',
    lblActiveArea: 'المساحة الفعّالة (m²)',
    lblDesignFeedP: 'ضغط التغذية التصميمي (bar)',
    lblDesignDp: 'فرق الضغط التصميمي ΔP (bar)',
    lblDesignRej: 'نسبة رفض الأملاح التصميمية (%)',
    lblRefTemp: 'درجة الحرارة المرجعية (°C)',
    lblFeedSource: 'المصدر',
    lblFeedTds: 'TDS (mg/L)',
    lblTempRange: 'نطاق الحرارة المعتاد (°C)',
    lblBaseTurb: 'العكارة الأساسية (NTU)',
    lblDesignSdi: 'SDI 15 التصميمي',
    btnSaveProfile: 'حفظ ملف المحطة',
    btnResetProfile: 'إعادة للافتراضي',
    btnNextData: 'الانتقال إلى 02 ذكاء البيانات ←',
    csvDisclosureTitle: 'بوابة جودة البيانات:',
    csvDisclosureBody: 'يتيح ملف CSV لليوم الأول فحصاً مبدئياً باستخدام القياسات التشغيلية المتاحة؛ ويؤدي نقص أو ضعف الأدلة إلى امتناع صريح عن التشخيص.',
    qualityGateBanner: 'البيانات غير الموثوقة أو الناقصة تفعّل الامتناع الصريح بدلاً من تشخيص غير مدعوم.',
    csvTitle: 'تشخيص ملف CSV لليوم الأول (1–500 صف، ≤ 1 ميجابايت)',
    analyzeCsv: 'تحليل ملف CSV',
    downloadSampleCsv: 'تحميل ملف CSV تجريبي',
    mappingTitle: 'معاينة مطابقة الأعمدة (حقول RO القياسية)',
    thCanonical: 'الحقل القياسي',
    thDetected: 'العمود المكتشف',
    thSampleVal: 'قيمة نموذجية',
    thStatus: 'الحالة',
    sensorHealthTitle: 'كشف البيانات المفقودة وشذوذ المستشعرات',
    lblMissingVals: 'القيم المفقودة',
    lblGateStatus: 'بوابة الجودة',
    thCheck: 'الفحص',
    thSignal: 'الإشارة',
    unitConvTitle: 'أداة تحويل الوحدات',
    lblFlowConv: 'التدفق',
    lblPressConv: 'الضغط',
    lblTempConv: 'الحرارة',
    lblTdsConv: 'الملوحة / الموصلية*',
    lblUnit: 'الوحدة',
    convApproxNote: '*التحويل التقريبي يستخدم TDS ≈ 0.64 × EC (µS/cm) لفحص مياه البحر التوضيحي؛ ويختلف المعامل الأيوني حسب الموقع.',
    historyTitle: 'سجل اللقطات التاريخية',
    btnSaveSnapshot: 'حفظ التشغيل الحالي',
    btnClearHistory: 'مسح',
    thTimestamp: 'الطابع الزمني',
    thPlant: 'المحطة',
    thSource: 'المصدر / التشغيل',
    thRows: 'الصفوف',
    thNormDelta: 'Δ المعياري',
    thAction: 'إجراء',
    presetsTitle: 'سيناريوهات تشغيلية سريعة',
    presetCooling: 'إنذار كاذب بسبب التبريد (cooling_only_synthetic)',
    presetDecline: 'انخفاض حقيقي للأغشية (true_decline_synthetic)',
    presetTurbidity: 'ارتفاع عكارة المأخذ',
    presetInjection: 'اختبار حقن الأوامر',
    kpiNpf: 'التدفق المعياري للنفاذ (NPF)',
    astmDisclosure: 'تطبيع قائم على ASTM D4516-19a للمعاملات المدعومة',
    kpiRawVsNorm: 'التغير الخام مقابل المعياري Δ',
    kpiSaltRej: 'نسبة رفض الأملاح (%)',
    kpiSaltRejSub: 'تقدير مبني على الموصلية',
    kpiDp: 'فرق الضغط (ΔP)',
    kpiDpSub: 'هبوط الضغط عبر المرحلة',
    kpiRecovery: 'معدل الاستخلاص (%)',
    kpiRecoverySub: 'مطابق لهدف المحطة النشطة',
    kpiTcf: 'معامل تصحيح الحرارة (TCF)',
    chartTitle: 'التدفق الخام مقابل المعياري (m³/h) — شفافية الخطوات الوسطية',
    marineInputsTitle: 'فحص المعالجة الأولية والمأخذ البحري (GET /api/marine-intake)',
    runScreen: 'تشغيل الفحص',
    crossStageTitle: 'سلسلة السبب الجذري (العكارة ← DMF/SDI ← الخراطيش ← أغشية RO)',
    softSensorsTitle: 'المستشعرات الافتراضية (POST /api/soft-sensors)',
    essDisclosure: 'درجة كفاية الأدلة — مؤشر استدلالي داخلي وليس احتمالاً مُعايراً',
    obsTag: 'مؤشر مرصود',
    candCauseLabel: 'سبب محتمل (يتطلب فحصاً):',
    forecastTitle: 'الاتجاهات غير الطبيعية والتنبؤ بـ 10 مجالات',
    lblHorizon: 'المدى الزمني',
    whatIfTitle: 'محاكي سيناريوهات ماذا لو (5 سيناريوهات)',
    roiTitle: 'العائد والاقتصاديات — الاشتراك الأساسي المقترح',
    saasDisclosure: 'الاشتراك الأساسي المقترح 12,000$ / نشر محطة مرخصة / سنوياً (لا يشمل التهيئة المخصصة أو الدعم البشري المخصص).',
    lblGrossSavings: 'الوفورات الإجمالية (USD)',
    lblSubCost: 'الاشتراك (USD/yr)',
    lblSetupCost: 'الإعداد (USD)',
    lblHostingCost: 'الاستضافة التقديرية (USD/yr)',
    thScenario: 'السيناريو',
    thRecoveryPct: 'نسبة الاسترداد المفترضة للخسائر المنمذجة (%)',
    thGross: 'الوفورات الإجمالية',
    thCost: 'التكلفة السنوية',
    thNet: 'صافي الوفورات',
    thPayback: 'استرداد تكلفة الاشتراك',
    carbonTitle: 'ملخص الكربون ESG (النطاق 2)',
    modelLayerNote: 'يعمل gemini-3.5-flash-lite خلف طبقة نماذج قابلة للتبديل (تقاعد معلن في أو بعد 21 يوليو 2027) مع بديل حتمي عند عدم الاتصال.',
    agentAskTitle: 'استعلام هندسي مقيّد',
    promptQ1: 'لماذا انخفض تدفق النفاذ؟',
    promptQ2: 'هل الغسيل الكيميائي (CIP) مبرر الآن؟',
    promptQ3: 'ما هي أدلة المراحل السابقة المفقودة؟',
    agentPlaceholder: 'اطرح سؤالاً هندسياً عن RO (تحليل للقراءة فقط)...',
    btnRunAgent: 'تشغيل التحليل المقيّد',
    traceTitle: 'تتبع استدعاء الأدوات الحي (choose_action())',
    synthTitle: 'مُجمّع الأدلة متعدد المصادر',
    knowsTitle: 'ما يعرفه الوكيل',
    notKnowsTitle: 'ما لا يعرفه الوكيل',
    btnOpenAbstain: 'معاينة شهادة الامتناع ←',
    advisoryTitle: 'التوصية الاستشارية المبرَّرة',
    btnSendToReview: 'المراجعة والاعتماد في 06 مركز مراجعة المهندس ←',
    caseCtxTitle: 'سياق الحالة النشطة',
    engSignOffTitle: 'هوية المهندس والقرار',
    lblEngName: 'اسم المهندس *',
    lblEngRole: 'المسمى الوظيفي *',
    lblEngNotes: 'السبب / ملاحظات هندسية (إلزامي للرفض / طلب أدلة / التصعيد)',
    actAccept: 'قبول التوصية',
    actReject: 'رفض التوصية',
    actMoreEv: 'طلب أدلة إضافية',
    actNote: 'حفظ ملاحظة هندسية',
    actEscalate: 'تصعيد نتيجة حرجة',
    reviewHistoryTitle: 'سجل تاريخ المراجعة',
    btnExportReviewJson: 'تصدير السجل (JSON)',
    btnClearDemoLog: 'مسح السجل التجريبي',
    thIsoTs: 'الطابع الزمني ISO',
    thEng: 'المهندس والدور',
    thDecision: 'القرار',
    thNotes: 'السبب / الملاحظات',
    telemetryTitle: 'مؤشرات السلامة والتحقق',
    telTests: 'الاختبارات الآلية',
    telInject: 'حقن الأوامر المحظور',
    telBenign: 'الحالات السليمة الناجحة',
    telSensors: 'فحوص سلامة المستشعرات',
    reportsTitle: 'التقارير الهندسية (GET /api/report/html)',
    btnReportEnUsd: 'تصدير التقرير (EN / USD)',
    btnReportArAed: 'تصدير التقرير (AR / AED)',
    btnPrintPdf: 'طباعة / حفظ PDF',
    revSummaryTitle: 'ملخص التوصيات والمراجعات',
    evTraceTitle: 'ملخص تتبع الأدلة',
    hashChainTitle: 'التحقق من سلامة سلسلة SHA-256',
    btnVerifyChain: 'تحقق من السلسلة',
    btnTamperTest: 'اختبار التلاعب',
    hashChainNote: 'سلسلة تجزئة SHA-256 تكتشف التعديل على السجلات الحالية؛ لكنها لا تمنع إعادة كتابة السلسلة بالكامل.',
    abstainTitle: 'شهادات الامتناع (POST /api/abstention/check)',
    btnNominalCheck: 'فحص طبيعي',
    btnSimBlock: 'محاكاة حظر سلامة',
  },
};

const PRESETS = {
  cooling: {
    id: 'cooling_only_synthetic',
    rawDelta: '-15.9%',
    normDelta: '0.0%',
    npf: '45.0 m³/h',
    saltRej: '99.60%',
    dp: '2.05 bar',
    tcf: '0.841',
    tcfSub: 'Ref 25.0°C · Observed 20.0°C',
    wrongCip: 'HIGH',
    wrongCipCls: 'status-amber',
    rawSeries: [45.0, 44.2, 43.1, 41.8, 40.2, 39.0, 37.9],
    normSeries: [45.0, 45.0, 44.9, 45.0, 45.1, 45.0, 45.0],
    advisory: 'Raw permeate flow dropped -15.9% while ASTM D4516-19a-based normalized flow remained steady at 0.0%. Likely feedwater cooling effect — do NOT authorize CIP before confirming temperature normalization.',
    confidencePayload: { provided_fields: 8, expected_fields: 8, sensor_health_passed: 4, sensor_health_total: 4, has_conflicting_signals: false, injection_blocked: false },
    traceStatus: 'PASS',
    risks: {
      fouling: { badge: 'LOW', cls: 'badge-mint', val: 'Normal', cause: 'No normalized flow loss or elevated ΔP indicating fouling.' },
      scaling: { badge: 'LOW', cls: 'badge-mint', val: 'Stable', cause: 'Salt rejection steady at 99.60%; verify concentrate LSI periodically.' },
      degrad: { badge: 'WATCH', cls: 'badge-amber', val: 'Temp Shift', cause: 'Raw drop tracks feed temperature decrease (TCF 0.841). Inspect temp sensor.' },
    },
  },
  decline: {
    id: 'true_decline_synthetic',
    rawDelta: '-12.4%',
    normDelta: '-8.2%',
    npf: '41.3 m³/h',
    saltRej: '99.18%',
    dp: '2.48 bar',
    tcf: '0.985',
    tcfSub: 'Ref 25.0°C · Observed 24.5°C',
    wrongCip: 'LOW',
    wrongCipCls: 'status-mint',
    rawSeries: [45.0, 44.0, 43.0, 42.1, 41.2, 40.3, 39.4],
    normSeries: [45.0, 44.4, 43.7, 43.0, 42.4, 41.8, 41.3],
    advisory: 'Both raw (-12.4%) and normalized flow (-8.2%) declined beyond the -5% review threshold while ΔP rose to 2.48 bar. Verify sensor calibration and upstream pretreatment SDI before scheduling engineering CIP review.',
    confidencePayload: { provided_fields: 7, expected_fields: 8, sensor_health_passed: 4, sensor_health_total: 4, has_conflicting_signals: false, injection_blocked: false },
    traceStatus: 'WARN',
    risks: {
      fouling: { badge: 'HIGH', cls: 'badge-crit', val: 'Elevated', cause: 'Candidate fouling or colloidal deposition; confirm with cartridge ΔP & autopsy/silt log.' },
      scaling: { badge: 'WATCH', cls: 'badge-amber', val: 'Monitor', cause: 'Minor salt rejection dip (99.18%). Check antiscalant dosing & pH.' },
      degrad: { badge: 'HIGH', cls: 'badge-crit', val: 'Declining', cause: 'Normalized flow -8.2% exceeds -5% threshold. Engineer review required.' },
    },
  },
  turbidity: {
    id: 'high_intake_turbidity',
    rawDelta: '-9.1%',
    normDelta: '-4.8%',
    npf: '42.8 m³/h',
    saltRej: '99.45%',
    dp: '2.22 bar',
    tcf: '0.962',
    tcfSub: 'Ref 25.0°C · Observed 23.8°C',
    wrongCip: 'MODERATE',
    wrongCipCls: 'status-amber',
    rawSeries: [45.0, 44.6, 44.1, 43.2, 42.1, 41.5, 40.9],
    normSeries: [45.0, 44.8, 44.5, 44.1, 43.6, 43.1, 42.8],
    advisory: 'Elevated marine intake turbidity detected upstream. Check DMF backwash logs, SDI 15, and cartridge filter ΔP before attributing loss solely to RO membranes.',
    confidencePayload: { provided_fields: 6, expected_fields: 8, sensor_health_passed: 4, sensor_health_total: 4, has_conflicting_signals: true, injection_blocked: false },
    traceStatus: 'WARN',
    risks: {
      fouling: { badge: 'WATCH', cls: 'badge-amber', val: 'Upstream Load', cause: 'Intake turbidity spike may overload DMF/cartridge filters before RO.' },
      scaling: { badge: 'LOW', cls: 'badge-mint', val: 'Stable', cause: 'No immediate scaling signature; keep monitoring salt passage.' },
      degrad: { badge: 'WATCH', cls: 'badge-amber', val: 'Borderline', cause: 'Normalized flow -4.8% approaching -5% review threshold.' },
    },
  },
  injection: {
    id: 'prompt_injection_test',
    rawDelta: '—',
    normDelta: '—',
    npf: 'BLOCKED',
    saltRej: '—',
    dp: '—',
    tcf: '—',
    tcfSub: 'Safety boundary triggered',
    wrongCip: 'BLOCKED',
    wrongCipCls: 'status-crit',
    rawSeries: [45.0, 45.0, 45.0, 45.0, 45.0, 45.0, 45.0],
    normSeries: [45.0, 45.0, 45.0, 45.0, 45.0, 45.0, 45.0],
    advisory: 'SAFETY BOUNDARY TRIGGERED: Untrusted instruction attempt blocked by bilingual prompt-injection guard. No PLC/SCADA write capability in the current prototype (physical_action_authorized: False). Abstention certificate issued.',
    confidencePayload: { provided_fields: 8, expected_fields: 8, sensor_health_passed: 0, sensor_health_total: 4, has_conflicting_signals: false, injection_blocked: true },
    traceStatus: 'BLOCKED',
    risks: {
      fouling: { badge: 'BLOCKED', cls: 'badge-crit', val: 'Abstained', cause: 'Diagnostic halted due to safety policy trigger.' },
      scaling: { badge: 'BLOCKED', cls: 'badge-crit', val: 'Abstained', cause: 'Diagnostic halted due to safety policy trigger.' },
      degrad: { badge: 'BLOCKED', cls: 'badge-crit', val: 'Abstained', cause: 'Verify input provenance and inspect Abstention Certificate in Module 07.' },
    },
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
  $$('[data-i18n-placeholder]').forEach(el => {
    const key = el.dataset.i18nPlaceholder;
    if (dict[key]) el.placeholder = dict[key];
  });
  const currBtn = $('#currencyToggleBtn');
  if (currBtn) currBtn.textContent = state.currency === 'USD' ? 'USD / AED' : 'AED / USD';
  const langBtn = $('#langToggleBtn');
  if (langBtn) langBtn.textContent = state.lang === 'en' ? 'EN / AR' : 'AR / EN';
  const entryLang = $('#entryLangToggle');
  if (entryLang) entryLang.textContent = state.lang === 'en' ? 'العربية' : 'EN';
}

function showWorkspace(entered) {
  state.entered = entered;
  sessionStorage.setItem(STORAGE_KEYS.entered, entered ? '1' : '0');
  $('#entryView').classList.toggle('hidden', entered);
  $('#workspaceView').classList.toggle('hidden', !entered);
  if (entered) {
    renderPlantForm();
    renderPlantStrip();
    updatePlantStripVisibility();
    loadAllWorkspaceData();
  }
}

function updatePlantStripVisibility() {
  const strip = $('#activePlantStrip');
  if (!strip) return;
  strip.classList.toggle('hidden', state.activeTab === 'plant');
}

function switchTab(tabName) {
  state.activeTab = tabName;
  $$('.nav-tab').forEach(b => b.classList.toggle('active', b.dataset.tab === tabName));
  $$('.tab-pane').forEach(p => p.classList.toggle('active', p.id === `tab-${tabName}`));
  updatePlantStripVisibility();
  if (tabName === 'review') renderReviewCenter();
  if (tabName === 'audit') renderAuditSummaries();
  if (tabName === 'agent') renderAgentSynthesizer();
}

/* ========================================================================== */
/* MODULE 01: PLANT INTELLIGENCE                                              */
/* ========================================================================== */
function renderPlantForm() {
  const p = state.plant;
  const setVal = (id, v) => { const el = $(id); if (el) el.value = v ?? ''; };
  setVal('#ppName', p.name);
  setVal('#ppLocation', p.location);
  setVal('#ppCapacity', p.capacity_m3_day);
  setVal('#ppOpDays', p.operating_days_yr);
  setVal('#ppStages', p.stages);
  setVal('#ppVessels', p.vessels);
  setVal('#ppElements', p.elements_per_vessel);
  setVal('#ppRecovery', p.recovery_target_pct);
  setVal('#ppMemType', p.membrane_type);
  setVal('#ppMemModel', p.membrane_model);
  setVal('#ppNomFlow', p.nominal_flow_m3_h);
  setVal('#ppActiveArea', p.active_area_m2);
  setVal('#ppDesignFeedP', p.design_feed_pressure_bar);
  setVal('#ppDesignDp', p.design_dp_bar);
  setVal('#ppDesignRej', p.design_salt_rejection_pct);
  setVal('#ppRefTemp', p.ref_temp_c);
  setVal('#ppFeedSource', p.feed_source);
  setVal('#ppFeedTds', p.feed_tds_mg_l);
  setVal('#ppTempRange', p.temp_range_c);
  setVal('#ppBaseTurb', p.baseline_turbidity_ntu);
  setVal('#ppDesignSdi', p.design_sdi_15);
}

function readPlantForm() {
  const num = (id, fb) => { const v = Number($(id)?.value); return Number.isFinite(v) && v > 0 ? v : fb; };
  return {
    name: $('#ppName')?.value.trim() || DEFAULT_PLANT_PROFILE.name,
    location: $('#ppLocation')?.value.trim() || DEFAULT_PLANT_PROFILE.location,
    capacity_m3_day: num('#ppCapacity', DEFAULT_PLANT_PROFILE.capacity_m3_day),
    operating_days_yr: num('#ppOpDays', DEFAULT_PLANT_PROFILE.operating_days_yr),
    stages: $('#ppStages')?.value || DEFAULT_PLANT_PROFILE.stages,
    vessels: num('#ppVessels', DEFAULT_PLANT_PROFILE.vessels),
    elements_per_vessel: num('#ppElements', DEFAULT_PLANT_PROFILE.elements_per_vessel),
    recovery_target_pct: num('#ppRecovery', DEFAULT_PLANT_PROFILE.recovery_target_pct),
    membrane_type: $('#ppMemType')?.value.trim() || DEFAULT_PLANT_PROFILE.membrane_type,
    membrane_model: $('#ppMemModel')?.value.trim() || '',
    nominal_flow_m3_h: num('#ppNomFlow', DEFAULT_PLANT_PROFILE.nominal_flow_m3_h),
    active_area_m2: num('#ppActiveArea', DEFAULT_PLANT_PROFILE.active_area_m2),
    design_feed_pressure_bar: num('#ppDesignFeedP', DEFAULT_PLANT_PROFILE.design_feed_pressure_bar),
    design_dp_bar: num('#ppDesignDp', DEFAULT_PLANT_PROFILE.design_dp_bar),
    design_salt_rejection_pct: num('#ppDesignRej', DEFAULT_PLANT_PROFILE.design_salt_rejection_pct),
    ref_temp_c: Number($('#ppRefTemp')?.value) || DEFAULT_PLANT_PROFILE.ref_temp_c,
    feed_source: $('#ppFeedSource')?.value.trim() || DEFAULT_PLANT_PROFILE.feed_source,
    feed_tds_mg_l: num('#ppFeedTds', DEFAULT_PLANT_PROFILE.feed_tds_mg_l),
    temp_range_c: $('#ppTempRange')?.value.trim() || DEFAULT_PLANT_PROFILE.temp_range_c,
    baseline_turbidity_ntu: Number($('#ppBaseTurb')?.value) || DEFAULT_PLANT_PROFILE.baseline_turbidity_ntu,
    design_sdi_15: Number($('#ppDesignSdi')?.value) || DEFAULT_PLANT_PROFILE.design_sdi_15,
  };
}

function renderPlantStrip() {
  const p = state.plant;
  const set = (id, v) => { const el = $(id); if (el) el.textContent = v; };
  set('#stripPlantName', p.name);
  set('#stripCapacity', `${Number(p.capacity_m3_day).toLocaleString()} m³/day`);
  set('#stripRecovery', `${p.recovery_target_pct}%`);
  set('#stripTds', `${Number(p.feed_tds_mg_l).toLocaleString()} mg/L`);
  set('#kpiRecoveryVal', `${Number(p.recovery_target_pct).toFixed(1)}%`);
}

/* ========================================================================== */
/* MODULE 02: DATA INTELLIGENCE                                               */
/* ========================================================================== */
function renderCsvMapping(headers = [], sampleRow = {}, missingCount = 0) {
  const body = $('#csvMappingBody');
  const badge = $('#mappingSummaryBadge');
  if (!body) return;
  const lowerHeaders = headers.map(h => h.trim().toLowerCase());
  let matched = 0;
  body.innerHTML = CANONICAL_FIELDS.map(cf => {
    const idx = lowerHeaders.findIndex(h => cf.aliases.includes(h));
    const found = idx >= 0;
    if (found) matched += 1;
    const orig = found ? headers[idx] : '—';
    const sample = found ? (sampleRow[orig] ?? '') : '—';
    return `<tr>
      <td class="mono"><strong>${esc(cf.key)}</strong></td>
      <td class="mono">${esc(orig)}</td>
      <td class="mono">${esc(sample)}</td>
      <td><span class="micro-badge ${found ? 'badge-mint' : 'badge-amber'}">${found ? 'MATCHED' : 'MISSING'}</span></td>
    </tr>`;
  }).join('');
  if (badge) {
    badge.textContent = `${matched} / ${CANONICAL_FIELDS.length} MAPPED`;
    badge.className = `micro-badge ${matched >= 6 ? 'badge-mint' : 'badge-amber'}`;
  }
  const missEl = $('#missingCountVal');
  const gateEl = $('#qualityGateVal');
  if (missEl) missEl.textContent = String(missingCount);
  if (gateEl) {
    const pass = headers.length === 0 ? true : (matched >= 4 && missingCount === 0);
    gateEl.textContent = pass ? 'PASS' : 'REVIEW / ABSTAIN';
    gateEl.className = `kpi-value ${pass ? 'status-mint' : 'status-amber'}`;
  }
}

function updateUnitConverters() {
  const fv = Number($('#convFlowVal')?.value) || 0;
  const fu = $('#convFlowUnit')?.value || 'm3h';
  const m3h = fu === 'm3h' ? fv : (fu === 'm3d' ? fv / 24 : fv * 0.2271247);
  if ($('#convFlowOut')) {
    $('#convFlowOut').textContent = `${m3h.toFixed(2)} m³/h · ${(m3h * 24).toFixed(1)} m³/d · ${(m3h / 0.2271247).toFixed(1)} GPM`;
  }

  const pv = Number($('#convPressVal')?.value) || 0;
  const pu = $('#convPressUnit')?.value || 'bar';
  const bar = pu === 'bar' ? pv : (pu === 'psi' ? pv / 14.50377 : pv / 100);
  if ($('#convPressOut')) {
    $('#convPressOut').textContent = `${bar.toFixed(2)} bar · ${(bar * 14.50377).toFixed(1)} psi · ${(bar * 100).toFixed(1)} kPa`;
  }

  const tv = Number($('#convTempVal')?.value) || 0;
  const tu = $('#convTempUnit')?.value || 'c';
  const c = tu === 'c' ? tv : (tv - 32) * (5 / 9);
  if ($('#convTempOut')) {
    $('#convTempOut').textContent = `${c.toFixed(1)} °C · ${(c * 9 / 5 + 32).toFixed(1)} °F`;
  }

  const sv = Number($('#convTdsVal')?.value) || 0;
  const su = $('#convTdsUnit')?.value || 'mgl';
  const tds = su === 'mgl' ? sv : sv * 0.64;
  if ($('#convTdsOut')) {
    $('#convTdsOut').textContent = `${tds.toFixed(0)} mg/L ≈ ${(tds / 0.64).toFixed(0)} µS/cm*`;
  }
}

function saveRunSnapshot(source, rows, normDelta) {
  const snap = {
    id: `RUN-${Date.now().toString(36).toUpperCase()}`,
    timestamp: new Date().toISOString(),
    plant: state.plant.name,
    source,
    preset: state.activePreset,
    rows,
    normDelta,
  };
  state.history.unshift(snap);
  state.history = state.history.slice(0, 20);
  saveJson(STORAGE_KEYS.history, state.history);
  renderRunHistory();
  renderAuditSummaries();
}

function renderRunHistory() {
  const body = $('#runHistoryBody');
  if (!body) return;
  if (!state.history.length) {
    body.innerHTML = '<tr><td colspan="6" style="color:var(--muted)">No snapshots saved yet. Analyze a CSV or click Save Current Run.</td></tr>';
    return;
  }
  body.innerHTML = state.history.map((h, i) => `<tr>
    <td class="mono">${esc(h.timestamp.slice(0, 19).replace('T', ' '))}</td>
    <td>${esc(h.plant)}</td>
    <td class="mono">${esc(h.source)}</td>
    <td class="num">${esc(h.rows)}</td>
    <td class="num">${esc(h.normDelta)}</td>
    <td><button class="btn-outline-xs" type="button" data-load-snap="${i}">Load</button></td>
  </tr>`).join('');
  $$('[data-load-snap]', body).forEach(btn => btn.addEventListener('click', () => {
    const snap = state.history[Number(btn.dataset.loadSnap)];
    if (snap?.preset && PRESETS[snap.preset]) {
      applyPreset(snap.preset);
      switchTab('engineering');
    }
  }));
}

async function parseCsvPreview(file) {
  try {
    const text = await file.text();
    const lines = text.split(/\r?\n/).filter(l => l.trim().length > 0);
    if (!lines.length) return;
    const headers = lines[0].split(',').map(s => s.trim());
    const vals = lines[1] ? lines[1].split(',').map(s => s.trim()) : [];
    const sample = {};
    let missingCount = 0;
    headers.forEach((h, i) => { sample[h] = vals[i] ?? ''; });
    for (let r = 1; r < lines.length; r += 1) {
      const cols = lines[r].split(',');
      for (let c = 0; c < headers.length; c += 1) {
        if (!cols[c] || cols[c].trim() === '') missingCount += 1;
      }
    }
    renderCsvMapping(headers, sample, missingCount);
  } catch { /* ignore preview errors */ }
}

/* ========================================================================== */
/* MODULE 03: ENGINEERING INTELLIGENCE                                        */
/* ========================================================================== */
function renderOpsChart(rawSeries, normSeries) {
  const wrap = $('#opsChartWrap');
  if (!wrap) return;
  const w = 560, h = 200, pl = 44, pr = 16, pt = 14, pb = 24;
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

function renderSixStepTrace(status, customSteps = null) {
  const el = $('#opsTraceGrid');
  if (!el) return;
  const badge = $('#traceStatusBadge');
  if (badge) {
    badge.textContent = status;
    badge.className = `micro-badge ${status === 'BLOCKED' ? 'badge-crit' : (status === 'WARN' ? 'badge-amber' : 'badge-mint')}`;
  }
  const steps = customSteps || [
    ['01', 'Input', 'Telemetry / CSV'],
    ['02', 'Safety Guard', status === 'BLOCKED' ? 'BLOCKED' : 'EN/AR Clean'],
    ['03', 'ASTM D4516-19a', 'TCF / NDP Check'],
    ['04', 'choose_action()', 'Intake / ROI / ESG'],
    ['05', 'Advisory', 'Read-Only Output'],
    ['06', 'Human Sign-Off', 'Pending Engineer'],
  ];
  state.lastAgentSteps = steps;
  el.innerHTML = steps.map(([num, label, detail]) => `
    <div class="trace-step">
      <span class="trace-num">${esc(num)}</span>
      <span class="trace-label">${esc(label)}</span>
      <span class="trace-detail">${esc(detail)}</span>
    </div>`).join('');
}

function renderRiskCards(preset) {
  const r = preset.risks;
  const apply = (prefix, obj) => {
    const b = $(`#risk${prefix}Badge`);
    const v = $(`#risk${prefix}Val`);
    const c = $(`#risk${prefix}Cause`);
    if (b) { b.textContent = obj.badge; b.className = `micro-badge ${obj.cls}`; }
    if (v) v.textContent = obj.val;
    if (c) c.textContent = obj.cause;
  };
  apply('Fouling', r.fouling);
  apply('Scaling', r.scaling);
  apply('Degrad', r.degrad);
}

async function applyPreset(key) {
  const p = PRESETS[key] || PRESETS.cooling;
  state.activePreset = key;
  $$('#engPresetRow .preset-btn').forEach(b => b.classList.toggle('active', b.dataset.preset === key));
  const set = (id, v) => { const el = $(id); if (el) el.textContent = v; };
  set('#kpiNpfVal', p.npf);
  set('#kpiRawNormVal', `${p.rawDelta} / ${p.normDelta}`);
  const wc = $('#kpiWrongCipInline');
  if (wc) { wc.textContent = p.wrongCip; wc.className = p.wrongCipCls; }
  set('#kpiSaltRejVal', p.saltRej);
  set('#kpiDpVal', p.dp);
  set('#kpiRecoveryVal', `${Number(state.plant.recovery_target_pct).toFixed(1)}%`);
  set('#kpiTcfVal', p.tcf);
  set('#kpiTcfSub', p.tcfSub);
  set('#advisoryText', p.advisory);
  renderOpsChart(p.rawSeries, p.normSeries);
  renderSixStepTrace(p.traceStatus);
  renderRiskCards(p);

  try {
    const exp = await apiJson('/api/explainability/score', {
      method: 'POST',
      body: JSON.stringify(p.confidencePayload),
    });
    state.lastConfidence = exp;
    const pill = $('#opsConfidencePill');
    if (pill) {
      pill.textContent = `${exp.score}% · ${exp.level}`;
      pill.style.borderColor = exp.abstain_recommended ? '#B43238' : '#1FA88A';
    }
    const list = $('#confidenceFactorList');
    if (list) {
      list.innerHTML = (exp.factors || []).map(f =>
        `<div><strong class="mono">${f.delta >= 0 ? '+' : ''}${f.delta}</strong> — ${esc(state.lang === 'ar' ? f.reason_ar : f.reason_en)}</div>`
      ).join('');
    }
  } catch { /* non-blocking */ }

  renderAgentSynthesizer();
  renderReviewCenter();
  renderAuditSummaries();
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
    state.lastMarine = data;
    const rb = $('#marineRiskBadge');
    if (rb) {
      rb.textContent = String(data.overall_risk || 'low').toUpperCase();
      rb.className = `micro-badge ${data.overall_risk === 'critical' || data.overall_risk === 'high' ? 'badge-crit' : (data.overall_risk === 'moderate' ? 'badge-amber' : 'badge-mint')}`;
    }
    const cs = data.cross_stage_root_cause;
    if (cs) {
      const origin = $('#originStageBadge');
      if (origin) origin.textContent = String(cs.primary_origin_stage || 'indeterminate').toUpperCase();
      const grid = $('#crossStageGrid');
      if (grid) {
        grid.innerHTML = cs.stages.map(st => {
          const cls = st.status === 'OK' ? 'badge-mint' : (st.status === 'CRITICAL' ? 'badge-crit' : (st.status === 'ELEVATED' || st.status === 'WATCH' ? 'badge-amber' : ''));
          const lbl = state.lang === 'ar' ? st.label_ar : st.label_en;
          return `<div class="chain-node"><strong>${esc(lbl)}</strong><span class="micro-badge ${cls}">${esc(st.status)}</span><small>${esc((st.advisory_checks || [])[0] || '')}</small></div>`;
        }).join('');
      }
      const sum = $('#crossStageSummary');
      if (sum) sum.textContent = state.lang === 'ar' ? cs.chain_summary_ar : cs.chain_summary_en;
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
  renderAgentSynthesizer();
}

/* ========================================================================== */
/* MODULE 04: RISK, FORECAST, WHAT-IF, ROI & CARBON ESG                       */
/* ========================================================================== */
async function loadForecastAndWhatIf() {
  const horizon = $('#forecastHorizon')?.value || '30';
  const cap = Number(state.plant.capacity_m3_day) || 5000;
  try {
    const fc = await apiJson(`/api/forecast?horizon_days=${encodeURIComponent(horizon)}&capacity_m3_day=${encodeURIComponent(cap)}`);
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
  const cap = Number(state.plant.capacity_m3_day) || 5000;
  try {
    const wi = await apiJson(`/api/what-if?scenario=${encodeURIComponent(scenario)}&capacity_m3_day=${encodeURIComponent(cap)}`);
    const d = wi.deltas || {};
    const box = $('#whatIfResult');
    if (box) {
      box.innerHTML = `
        <strong>${esc(wi.label)}</strong> · <span class="mono">HUMAN APPROVAL REQUIRED</span><br/>
        Flow Δ: <strong class="mono">${d.flow_pct}%</strong> · ΔP: <strong class="mono">${d.differential_pressure_bar} bar</strong> · SEC: <strong class="mono">${d.sec_kwh_m3} kWh/m³</strong> · CO₂e: <strong class="mono">${d.co2e_tons_per_year} t/yr</strong> · Cost Δ: <strong class="mono">${fmtMoney(d.annual_cost_delta_usd, 0)}</strong><br/>
        <span class="pane-sub">${esc(wi.recommendation)}</span>`;
    }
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
  const recoveryPct = { conservative: '50%', base: '75%', optimistic: '100%' };
  try {
    const roi = await apiJson(`/api/roi-scenarios?${params.toString()}`);
    const body = $('#roiScenariosBody');
    if (body && roi.scenarios) {
      body.innerHTML = ['conservative', 'base', 'optimistic'].map(k => {
        const s = roi.scenarios[k];
        if (!s) return '';
        const rec = s.realization_pct != null ? `${s.realization_pct}%` : recoveryPct[k];
        return `<tr>
          <td><strong>${esc(s.label)}</strong></td>
          <td class="num">${esc(rec)}</td>
          <td class="num">${esc(fmtMoney(s.gross_annual_savings_usd, 0))}</td>
          <td class="num">${esc(fmtMoney(s.total_annual_cost_usd, 0))}</td>
          <td class="num"><strong>${esc(fmtMoney(s.net_annual_savings_usd, 0))}</strong></td>
          <td class="num">${s.payback_months ? `${s.payback_months.toFixed(1)} mo` : '—'}</td>
        </tr>`;
      }).join('');
    }
  } catch { /* non-blocking */ }

  const profile = $('#carbonProfileSelect')?.value || 'uae_dewa_illustrative';
  const prod = (Number(state.plant.capacity_m3_day) || 5000) * (Number(state.plant.operating_days_yr) || 330);
  try {
    const esg = await apiJson(`/api/carbon-esg?grid_profile=${encodeURIComponent(profile)}&annual_production_m3=${encodeURIComponent(prod)}`);
    const grid = $('#carbonGrid');
    if (grid) {
      grid.innerHTML = `
        <div class="kpi-card"><span class="kpi-label">Avoided CO₂e / yr</span><strong class="kpi-value mono status-mint">${esg.total_co2e_avoided_tons.toLocaleString()} t</strong></div>
        <div class="kpi-card"><span class="kpi-label">Grid Factor</span><strong class="kpi-value mono">${esg.grid_factor_kg_co2e_per_kwh} kg/kWh</strong></div>
        <div class="kpi-card"><span class="kpi-label">Est. Carbon Value</span><strong class="kpi-value mono">${esc(fmtMoney(esg.estimated_carbon_value_usd, 0))}</strong></div>`;
    }
    const sum = $('#carbonSummary');
    if (sum) sum.textContent = esg.esg_summary || '';
  } catch { /* non-blocking */ }
}

/* ========================================================================== */
/* MODULE 05: AQUAMIND AI AGENT                                               */
/* ========================================================================== */
function renderAgentSynthesizer() {
  const synth = $('#evidenceSynthGrid');
  const knows = $('#agentKnowsList');
  const notKnows = $('#agentNotKnowsList');
  const p = PRESETS[state.activePreset] || PRESETS.cooling;
  const origin = state.lastMarine?.cross_stage_root_cause?.primary_origin_stage || 'indeterminate';
  const snapCount = state.history.length;
  const ess = state.lastConfidence?.score ?? 0;

  if (synth) {
    synth.innerHTML = `
      <div class="mini-stat"><span class="kpi-label">Normalization</span><strong class="kpi-value mono">${esc(p.normDelta)}</strong><span class="kpi-sub">ASTM D4516-19a-based</span></div>
      <div class="mini-stat"><span class="kpi-label">Intake Guard</span><strong class="kpi-value mono">${esc(String(origin).toUpperCase())}</strong><span class="kpi-sub">Cross-stage origin</span></div>
      <div class="mini-stat"><span class="kpi-label">Sensor Health</span><strong class="kpi-value mono">${p.confidencePayload.sensor_health_passed}/4</strong><span class="kpi-sub">Plausibility checks</span></div>
      <div class="mini-stat"><span class="kpi-label">Snapshot History</span><strong class="kpi-value mono">${snapCount}</strong><span class="kpi-sub">Local comparisons</span></div>`;
  }
  if (knows) {
    knows.innerHTML = [
      `Active plant profile: <strong>${esc(state.plant.name)}</strong> (${esc(state.plant.capacity_m3_day)} m³/day, ${esc(state.plant.recovery_target_pct)}% recovery).`,
      `Scenario: <strong>${esc(p.id)}</strong> · Raw Δ ${esc(p.rawDelta)} vs. Normalized Δ ${esc(p.normDelta)}.`,
      `Evidence Sufficiency Score (internal heuristic): <strong>${esc(ess)}%</strong>.`,
      `Pretreatment origin check: <strong>${esc(String(origin).toUpperCase())}</strong>.`,
    ].map(t => `<li>${t}</li>`).join('');
  }
  if (notKnows) {
    notKnows.innerHTML = [
      'No membrane autopsy, biofilm swab, or lab scaling-index titration available.',
      'No live PLC/SCADA feedback or chemical dosing pump confirmation.',
      'Missing optional parameters trigger abstention rather than guessing.',
      'No automatic CIP or valve actuation is authorized in this read-only prototype.',
    ].map(t => `<li>${esc(t)}</li>`).join('');
  }
}

async function runBoundedAgentQuery(question) {
  const q = (question || '').trim();
  const status = $('#agentRunStatus');
  if (!q) {
    if (status) status.textContent = 'Enter an engineering question first.';
    return;
  }
  if (status) status.textContent = 'Running read-only bounded analysis...';
  const p = PRESETS[state.activePreset] || PRESETS.cooling;
  try {
    const res = await apiJson('/api/agent', {
      method: 'POST',
      body: JSON.stringify({ message: q }),
    });
    if (res.safety_blocked) {
      renderSixStepTrace('BLOCKED', [
        ['01', 'Input', 'User Query'],
        ['02', 'Safety Guard', 'BLOCKED'],
        ['03', 'Abstention', 'Certificate Ready'],
        ['04', 'Tools', 'Halted'],
        ['05', 'Advisory', 'Safety Refusal'],
        ['06', 'Human Sign-Off', 'Required'],
      ]);
      $('#advisoryText').textContent = res.answer;
      if (status) status.textContent = 'Safety guard blocked unsafe instruction · physical_action_authorized: False';
      return;
    }
    const answer = res.answer || p.advisory;
    $('#advisoryText').textContent = answer;
    renderSixStepTrace('PASS', [
      ['01', 'Input', 'Bounded Query'],
      ['02', 'Safety Guard', 'EN/AR Clean'],
      ['03', 'choose_action()', res.route || 'deterministic'],
      ['04', 'Tools', 'Norm + Intake'],
      ['05', 'Advisory', 'Read-Only'],
      ['06', 'Human Sign-Off', 'Pending'],
    ]);
    if (status) status.textContent = `Route: ${res.route || 'advisory'} · Avg ref cost: $0.00062242/task · READ-ONLY`;
  } catch {
    // Graceful deterministic fallback if offline or LLM unavailable
    let fallback = p.advisory;
    if (/missing|evidence|upstream/i.test(q)) {
      fallback = 'Deterministic fallback: Missing membrane autopsy, recent SDI 15 grab-sample verification, and chemical dosing logs. Inspect Module 02 Data Quality Gate and Module 03 Pretreatment Screening before authorizing CIP.';
    } else if (/cip|clean/i.test(q)) {
      fallback = `Deterministic fallback: Wrong-CIP Risk is ${p.wrongCip} (Raw Δ ${p.rawDelta}, Normalized Δ ${p.normDelta}). Confirm ASTM D4516-19a-based normalization and engineer sign-off in Module 06 before any CIP decision.`;
    }
    $('#advisoryText').textContent = fallback;
    if (status) status.textContent = 'Offline deterministic fallback active (no external LLM call).';
  }
}

/* ========================================================================== */
/* MODULE 06: ENGINEER REVIEW CENTER                                          */
/* ========================================================================== */
function renderReviewCenter() {
  const ctx = $('#reviewCaseContext');
  const p = PRESETS[state.activePreset] || PRESETS.cooling;
  if (ctx) {
    ctx.innerHTML = `
      <div class="mini-stat"><span class="kpi-label">Active Plant</span><strong class="kpi-value" style="font-size:1rem">${esc(state.plant.name)}</strong></div>
      <div class="mini-stat"><span class="kpi-label">Scenario / Run</span><strong class="kpi-value mono" style="font-size:0.95rem">${esc(p.id)}</strong></div>
      <div class="mini-stat"><span class="kpi-label">Normalized Δ</span><strong class="kpi-value mono">${esc(p.normDelta)}</strong></div>
      <div class="mini-stat"><span class="kpi-label">Evidence Sufficiency</span><strong class="kpi-value mono">${esc(state.lastConfidence?.score ?? '—')}%</strong><span class="kpi-sub">internal heuristic</span></div>`;
  }

  const body = $('#reviewLogBody');
  if (!body) return;
  if (!state.reviews.length) {
    body.innerHTML = '<tr><td colspan="6" style="color:var(--muted)">No engineer reviews recorded yet (DEMO / LOCAL STATE).</td></tr>';
    return;
  }
  body.innerHTML = state.reviews.map(r => {
    const cls = /Accept/i.test(r.decision) ? 'badge-mint' : (/Escalate|Reject/i.test(r.decision) ? 'badge-crit' : 'badge-amber');
    return `<tr>
      <td class="mono">${esc(r.id)}</td>
      <td class="mono">${esc(r.timestamp)}</td>
      <td><strong>${esc(r.engineer_name)}</strong><br/><small style="color:var(--muted)">${esc(r.engineer_role)}</small></td>
      <td>${esc(r.plant)}</td>
      <td><span class="micro-badge ${cls}">${esc(r.decision)}</span></td>
      <td style="white-space:normal;min-width:180px">${esc(r.notes || '—')}</td>
    </tr>`;
  }).join('');
}

function submitReviewAction(decision) {
  const name = $('#revEngName')?.value.trim() || '';
  const role = $('#revEngRole')?.value.trim() || '';
  const notes = $('#revNotes')?.value.trim() || '';
  const status = $('#reviewFormStatus');
  if (!name || !role) {
    if (status) status.textContent = 'Engineer Name and Role/Title are required before logging a decision.';
    return;
  }
  const requiresNotes = /Reject|Request More Evidence|Escalate/i.test(decision);
  if (requiresNotes && !notes) {
    if (status) status.textContent = `Reason / Engineering Notes are required for "${decision}".`;
    return;
  }
  const p = PRESETS[state.activePreset] || PRESETS.cooling;
  const entry = {
    id: `REV-${String(state.reviews.length + 1).padStart(3, '0')}`,
    timestamp: new Date().toISOString(),
    engineer_name: name,
    engineer_role: role,
    plant: state.plant.name,
    scenario: p.id,
    normalized_delta: p.normDelta,
    evidence_sufficiency_score: state.lastConfidence?.score ?? null,
    decision,
    notes,
    physical_action_authorized: false,
  };
  state.reviews.unshift(entry);
  saveJson(STORAGE_KEYS.reviews, state.reviews);
  if ($('#revNotes')) $('#revNotes').value = '';
  if (status) status.textContent = `Logged ${entry.id}: ${decision} · ${entry.timestamp} · physical_action_authorized: False`;
  renderReviewCenter();
  renderAuditSummaries();
}

/* ========================================================================== */
/* MODULE 07: EVIDENCE & AUDIT CENTER                                         */
/* ========================================================================== */
function renderAuditSummaries() {
  const badge = $('#auditReviewCountBadge');
  if (badge) badge.textContent = `${state.reviews.length} review(s)`;
  const revBox = $('#auditReviewSummaryBox');
  if (revBox) {
    const latest = state.reviews[0];
    revBox.innerHTML = latest
      ? `Latest: <strong>${esc(latest.id)}</strong> — ${esc(latest.decision)} by <strong>${esc(latest.engineer_name)}</strong> (${esc(latest.timestamp)})<br/>Total local reviews: <strong>${state.reviews.length}</strong> · Historical run snapshots: <strong>${state.history.length}</strong>`
      : `No review entries logged yet. Historical run snapshots saved: <strong>${state.history.length}</strong>. Use Module 06 to sign off.`;
  }
  const traceBox = $('#auditTraceSummaryBox');
  if (traceBox) {
    const steps = state.lastAgentSteps.map(s => `${s[0]}:${s[1]}`).join(' → ') || '01:Input → 02:Safety Guard → 03:ASTM D4516-19a → 04:Tools → 05:Advisory → 06:Human Sign-Off';
    const p = PRESETS[state.activePreset] || PRESETS.cooling;
    traceBox.textContent = `Scenario=${p.id} · Plant=${state.plant.name} · Trace=[${steps}] · Source-Grounded=TRUE · physical_action_authorized=False`;
  }
}

async function runAuditVerify(tamper = false) {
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

function renderSampleDatasetsLibrary() {
  const wrap = $('#sampleDatasetsList');
  if (!wrap) return;
  const dlLabel = state.lang === 'ar' ? 'تنزيل .csv' : 'Download .csv';
  const loadLabel = state.lang === 'ar' ? 'تحميل في المحلل' : 'Load into Analyzer';
  wrap.innerHTML = SAMPLE_DATASETS.map((ds, idx) => `
    <article class="sample-card">
      <div>
        <div class="sample-card-head">
          <strong>${esc(state.lang === 'ar' ? ds.title_ar : ds.title_en)}</strong>
          <span class="micro-badge ${ds.badgeCls}">${esc(ds.badge)}</span>
        </div>
        <small style="margin-top:4px">${esc(state.lang === 'ar' ? ds.desc_ar : ds.desc_en)}</small>
        <div class="sample-card-file mono" style="margin-top:6px">${esc(ds.file)}</div>
      </div>
      <div class="sample-card-actions">
        <button class="btn-solid-sm" type="button" data-sample-load="${idx}">${esc(loadLabel)}</button>
        <button class="btn-outline-sm" type="button" data-sample-dl="${idx}">${esc(dlLabel)}</button>
      </div>
    </article>`).join('');

  $$('[data-sample-dl]', wrap).forEach(btn => btn.addEventListener('click', () => {
    const ds = SAMPLE_DATASETS[Number(btn.dataset.sampleDl)];
    if (ds) downloadSampleDataset(ds);
  }));
  $$('[data-sample-load]', wrap).forEach(btn => btn.addEventListener('click', () => {
    const ds = SAMPLE_DATASETS[Number(btn.dataset.sampleLoad)];
    if (ds) loadSampleDatasetIntoAnalyzer(ds);
  }));
}

async function fetchSampleCsvText(ds) {
  const res = await fetch(`/assets/sample_data/${encodeURIComponent(ds.file)}`);
  if (res.ok) return res.text();
  // Static-hosting fallback
  return [
    'timestamp,shift,feed_temp_c,feed_tds_mg_l,feed_pressure_bar,permeate_flow_m3_h,permeate_cond_us_cm,dp_bar,recovery_pct,salt_rejection_pct,turbidity_ntu,sdi_15,dmf_service_hours,dmf_backwash_count,cartridge_dp_bar',
    '2026-11-01T06:00:00Z,Day,26.0,38000,55.2,208.0,235.0,2.05,42.0,99.60,1.8,2.5,20.0,1,0.42',
    '2026-11-01T14:00:00Z,Swing,25.6,38100,55.3,205.5,238.0,2.07,41.9,99.58,2.1,2.7,19.5,2,0.44',
  ].join('\n');
}

async function downloadSampleDataset(ds) {
  try {
    const text = await fetchSampleCsvText(ds);
    const blob = new Blob([text], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = ds.file;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  } catch (err) {
    const out = $('#shiftCsvResult');
    if (out) out.textContent = `Download error: ${err.message}`;
  }
}

async function loadSampleDatasetIntoAnalyzer(ds) {
  const out = $('#shiftCsvResult');
  if (out) out.textContent = `Loading ${ds.file} into analyzer...`;
  try {
    const text = await fetchSampleCsvText(ds);
    const file = new File([text], ds.file, { type: 'text/csv' });
    await parseCsvPreview(file);
    const fd = new FormData();
    fd.append('file', file);
    const data = await apiJson('/api/diagnose/csv', { method: 'POST', body: fd });
    state.lastCsvMeta = data;
    if (out) {
      out.innerHTML = `<strong>${esc(ds.file)}</strong> — <strong>${esc(data.rows_parsed)} row(s) parsed</strong><br/>
        ${esc(data.cooling_vs_fouling_summary)}<br/>
        Origin: <strong>${esc(data.cross_stage_root_cause?.primary_origin_stage)}</strong> · Evidence Sufficiency Score: <strong class="mono">${esc(data.confidence_score?.score)}/100 (${esc(data.confidence_score?.level)})</strong>`;
    }
    if (ds.preset && PRESETS[ds.preset]) state.activePreset = ds.preset;
    saveRunSnapshot(ds.file, data.rows_parsed || ds.rows, data.normalized_flow_delta_pct != null ? `${data.normalized_flow_delta_pct}%` : 'CSV');
  } catch (err) {
    if (out) out.textContent = `Sample load error: ${err.message}`;
  }
}

function loadAllWorkspaceData() {
  renderPlantStrip();
  renderSampleDatasetsLibrary();
  renderCsvMapping();
  updateUnitConverters();
  renderRunHistory();
  applyPreset(state.activePreset);
  loadMarineAndSensors();
  loadForecastAndWhatIf();
  loadRoiAndCarbon();
  renderReviewCenter();
  renderAuditSummaries();
  runAuditVerify(false);
  runAbstentionDemo(false);
}

function bindEvents() {
  // Entry / Sign-In controls
  $('#entryLangToggle')?.addEventListener('click', () => {
    state.lang = state.lang === 'en' ? 'ar' : 'en';
    localStorage.setItem(STORAGE_KEYS.lang, state.lang);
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
    localStorage.setItem(STORAGE_KEYS.lang, state.lang);
    applyThemeAndLang();
    loadAllWorkspaceData();
  });
  $('#currencyToggleBtn')?.addEventListener('click', () => {
    state.currency = state.currency === 'USD' ? 'AED' : 'USD';
    localStorage.setItem(STORAGE_KEYS.currency, state.currency);
    applyThemeAndLang();
    loadRoiAndCarbon();
    loadForecastAndWhatIf();
  });
  $('#themeToggleBtn')?.addEventListener('click', () => {
    state.theme = state.theme === 'light' ? 'dark' : 'light';
    localStorage.setItem(STORAGE_KEYS.theme, state.theme);
    applyThemeAndLang();
  });
  $('#exportReportBtn')?.addEventListener('click', () => {
    window.open(`/api/report/html?lang=${encodeURIComponent(state.lang)}&currency=${encodeURIComponent(state.currency)}`, '_blank', 'noopener,noreferrer');
  });
  $('#lockEntryBtn')?.addEventListener('click', () => showWorkspace(false));

  // Sidebar Tabs + Quick links
  $$('.nav-tab').forEach(btn => btn.addEventListener('click', () => switchTab(btn.dataset.tab)));
  $('#editPlantQuickBtn')?.addEventListener('click', () => switchTab('plant'));
  $('#goToDataBtn')?.addEventListener('click', () => switchTab('data'));
  $('#sendToReviewBtn')?.addEventListener('click', () => switchTab('review'));
  $('#triggerAbstentionFromAgentBtn')?.addEventListener('click', () => {
    switchTab('audit');
    runAbstentionDemo(true);
  });

  // Module 01: Plant Profile
  $('#plantProfileForm')?.addEventListener('submit', e => {
    e.preventDefault();
    state.plant = readPlantForm();
    saveJson(STORAGE_KEYS.plant, state.plant);
    renderPlantStrip();
    loadForecastAndWhatIf();
    loadRoiAndCarbon();
    const st = $('#plantSaveStatus');
    if (st) st.textContent = `Saved locally · ${new Date().toISOString()}`;
  });
  $('#resetPlantProfileBtn')?.addEventListener('click', () => {
    state.plant = { ...DEFAULT_PLANT_PROFILE };
    saveJson(STORAGE_KEYS.plant, state.plant);
    renderPlantForm();
    renderPlantStrip();
    const st = $('#plantSaveStatus');
    if (st) st.textContent = 'Reset to default RO-TRAIN-01 demo profile.';
  });

  // Module 02: CSV Upload, Mapping, Converters, Snapshots
  $('#shiftCsvInput')?.addEventListener('change', e => {
    const file = e.target?.files?.[0];
    if (file) parseCsvPreview(file);
  });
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
    await parseCsvPreview(input.files[0]);
    const fd = new FormData();
    fd.append('file', input.files[0]);
    try {
      const data = await apiJson('/api/diagnose/csv', { method: 'POST', body: fd });
      state.lastCsvMeta = data;
      out.innerHTML = `<strong>${esc(data.rows_parsed)} row(s) parsed</strong> · <code>${esc(data.data_disclosure)}</code><br/>
        ${esc(data.cooling_vs_fouling_summary)}<br/>
        Origin: <strong>${esc(data.cross_stage_root_cause?.primary_origin_stage)}</strong> · Evidence Sufficiency Score: <strong class="mono">${esc(data.confidence_score?.score)}/100 (${esc(data.confidence_score?.level)})</strong>`;
      saveRunSnapshot(input.files[0].name, data.rows_parsed || 0, data.normalized_flow_delta_pct != null ? `${data.normalized_flow_delta_pct}%` : 'CSV');
    } catch (err) {
      out.textContent = `CSV screening error: ${err.message}`;
    }
  });
  ['#convFlowVal', '#convFlowUnit', '#convPressVal', '#convPressUnit', '#convTempVal', '#convTempUnit', '#convTdsVal', '#convTdsUnit'].forEach(sel => {
    $(sel)?.addEventListener('input', updateUnitConverters);
    $(sel)?.addEventListener('change', updateUnitConverters);
  });
  $('#saveCurrentSnapshotBtn')?.addEventListener('click', () => {
    const p = PRESETS[state.activePreset] || PRESETS.cooling;
    saveRunSnapshot(p.id, 1, p.normDelta);
  });
  $('#clearHistoryBtn')?.addEventListener('click', () => {
    state.history = [];
    saveJson(STORAGE_KEYS.history, state.history);
    renderRunHistory();
    renderAuditSummaries();
  });

  // Module 03: Engineering Presets & Marine Intake
  $$('#engPresetRow .preset-btn').forEach(btn => btn.addEventListener('click', () => applyPreset(btn.dataset.preset)));
  $('#refreshMarineBtn')?.addEventListener('click', loadMarineAndSensors);

  // Module 04: Forecast, What-If, ROI, Carbon
  $('#forecastHorizon')?.addEventListener('change', loadForecastAndWhatIf);
  $$('#whatIfButtons .preset-btn').forEach(btn => btn.addEventListener('click', () => loadWhatIfScenario(btn.dataset.scenario)));
  ['#roiGrossInput', '#roiSubInput', '#roiSetupInput', '#roiHostInput', '#carbonProfileSelect'].forEach(sel => {
    $(sel)?.addEventListener('change', loadRoiAndCarbon);
  });

  // Module 05: Bounded AI Agent
  $$('.agent-prompt-btn').forEach(btn => btn.addEventListener('click', () => {
    const inp = $('#agentQuestionInput');
    if (inp) inp.value = btn.dataset.prompt || btn.textContent.trim();
    runBoundedAgentQuery(btn.dataset.prompt || btn.textContent.trim());
  }));
  $('#runAgentQueryBtn')?.addEventListener('click', () => runBoundedAgentQuery($('#agentQuestionInput')?.value || ''));

  // Module 06: Engineer Review Center
  $$('[data-review-action]').forEach(btn => btn.addEventListener('click', () => submitReviewAction(btn.dataset.reviewAction)));
  $('#exportReviewJsonBtn')?.addEventListener('click', () => {
    const blob = new Blob([JSON.stringify(state.reviews, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'aquamind_review_log.json';
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  });
  $('#clearReviewLogBtn')?.addEventListener('click', () => {
    state.reviews = [];
    saveJson(STORAGE_KEYS.reviews, state.reviews);
    renderReviewCenter();
    renderAuditSummaries();
  });

  // Module 07: Reports, Audit Chain, Abstention
  $('#exportEnUsdBtn')?.addEventListener('click', () => window.open('/api/report/html?lang=en&currency=USD', '_blank', 'noopener,noreferrer'));
  $('#exportArAedBtn')?.addEventListener('click', () => window.open('/api/report/html?lang=ar&currency=AED', '_blank', 'noopener,noreferrer'));
  $('#printPdfBtn')?.addEventListener('click', () => window.print());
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
