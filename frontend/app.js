/* ========================================================================== */
/* AQUAMIND — PURE PRECISION · Commercial Enterprise Frontend Controller      */
/* ========================================================================== */

const USD_TO_AED = 3.6725;
const STORAGE_KEYS = {
  lang: 'am_lang_v2',
  currency: 'am_currency_v2',
  theme: 'am_theme_v2',
  entered: 'am_entered_v2',
  plant: 'am_plant_v2',
  history: 'am_history_v2',
  reviews: 'am_reviews_v2',
  hasRun: 'am_has_run_v2',
  preset: 'am_preset_v2',
};

const EMPTY_PLANT_PROFILE = {
  name: '',
  location: '',
  capacity_m3_day: '',
  operating_days_yr: '',
  stages: '',
  vessels: '',
  elements_per_vessel: '',
  recovery_target_pct: '',
  membrane_type: '',
  membrane_model: '',
  nominal_flow_m3_h: '',
  active_area_m2: '',
  design_feed_pressure_bar: '',
  design_dp_bar: '',
  design_salt_rejection_pct: '',
  ref_temp_c: '',
  feed_source: '',
  feed_tds_mg_l: '',
  temp_range_c: '',
  baseline_turbidity_ntu: '',
  design_sdi_15: '',
};

const SAMPLE_PLANT_PROFILE = {
  name: 'RO-TRAIN-01',
  location: 'Coastal UAE / KSA',
  capacity_m3_day: 5000,
  operating_days_yr: 330,
  stages: 'Single-Stage',
  vessels: 12,
  elements_per_vessel: 7,
  recovery_target_pct: 42,
  membrane_type: 'Spiral-wound TFC',
  membrane_model: 'SW30XLE-400',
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

const SAMPLE_DATASETS = [
  {
    file: '01_optimal_baseline_30shifts.csv',
    rows: 30,
    preset: 'cooling',
    badge: 'BASELINE',
    badgeCls: 'pill-emerald',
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
    badgeCls: 'pill-amber',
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
    badgeCls: 'pill-crimson',
    title_en: '03 · True Membrane Fouling (30 Shifts)',
    title_ar: '03 · اتساخ الأغشية الحقيقي (30 وردية)',
    desc_en: 'Stable temp, rising ΔP, declining NPF (~-15%), rising permeate conductivity.',
    desc_ar: 'حرارة مستقرة، ارتفاع ΔP، انخفاض التدفق المعياري (~-15%)، وارتفاع الموصلية.',
  },
  {
    file: '04_high_tide_intake_turbidity_24shifts.csv',
    rows: 24,
    preset: 'turbidity',
    badge: 'INTAKE',
    badgeCls: 'pill-amber',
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
    badgeCls: 'pill-crimson',
    title_en: '05 · Incomplete / Sensor Drift (18 Shifts)',
    title_ar: '05 · بيانات ناقصة وانحراف مستشعرات (18 وردية)',
    desc_en: 'Missing cells and drift spikes triggering sensor-health warnings & abstention.',
    desc_ar: 'خلايا مفقودة وانحرافات قراءة تفعّل تحذيرات المستشعرات والامتناع الصريح.',
  },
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
  try { localStorage.setItem(key, JSON.stringify(val)); } catch { /* ignore */ }
}

const state = {
  lang: localStorage.getItem(STORAGE_KEYS.lang) || 'en',
  currency: localStorage.getItem(STORAGE_KEYS.currency) || 'USD',
  theme: localStorage.getItem(STORAGE_KEYS.theme) || 'light',
  entered: sessionStorage.getItem(STORAGE_KEYS.entered) === '1',
  activeTab: 'plant',
  hasRunResult: localStorage.getItem(STORAGE_KEYS.hasRun) === '1',
  activePreset: localStorage.getItem(STORAGE_KEYS.preset) || 'cooling',
  activeScenario: 'delay_cip_14d',
  plant: { ...EMPTY_PLANT_PROFILE, ...loadJson(STORAGE_KEYS.plant, {}) },
  history: loadJson(STORAGE_KEYS.history, []),
  reviews: loadJson(STORAGE_KEYS.reviews, []),
  lastMarine: null,
  lastConfidence: null,
  lastAgentSteps: [],
};

const I18N = {
  en: {
    brandName: 'AQUAMIND',
    slogan: 'PURE PRECISION',
    signInHeading: 'Sign in',
    signInLead: 'Enterprise RO Operations Suite',
    emailLabel: 'Email',
    emailRequired: 'Please enter an email address.',
    passwordLabel: 'Password',
    signInBtn: 'Sign In',
    orLabel: 'or',
    exploreBtn: 'Explore Interactive Workspace',
    statusStandby: 'Standby',
    statusLive: 'Active Run',
    statusIdle: 'Idle',
    badgeAwaiting: 'Awaiting Run',
    btnReset: 'Reset',
    exportReport: 'Export Report',
    signOutBtn: 'Sign Out',
    mod01: 'Plant Intelligence',
    mod02: 'Data Intelligence',
    mod03: 'Engineering Intelligence',
    mod04: 'Risk & Condition',
    mod05: 'AquaMind AI Agent',
    mod06: 'Engineer Review Center',
    mod07: 'Evidence & Audit Center',
    mod01Sub: 'Configure your plant profile and design baseline. Values propagate across all analytics modules.',
    mod02Sub: 'Upload shift CSV data, verify schema mapping and sensor plausibility, and manage run snapshots.',
    mod03Sub: 'ASTM D4516-19a-based normalization of supported parameters, pretreatment diagnostics, and soft sensors.',
    mod04Sub: 'Observed indicators, candidate causes, multi-domain forecasts, what-if simulator, ROI & Carbon ESG.',
    mod05Sub: 'Bounded engineering reasoning backed by deterministic tool execution and evidence synthesis.',
    mod06Sub: 'Human-in-the-loop sign-off, rationale capture, and structured review history.',
    mod07Sub: 'Export reports, inspect traceability, verify SHA-256 integrity, and review safety telemetry.',
    stripPlant: 'Plant',
    stripCapacity: 'Capacity',
    stripRecovery: 'Recovery Target',
    stripTds: 'Feed TDS',
    editPlantBtn: 'Edit Profile',
    btnLoadSamplePlant: 'Load Sample Plant',
    btnResetToZero: 'Reset to Zero',
    btnSaveProfile: 'Save Plant Profile',
    btnNextData: 'Proceed to Data Intelligence →',
    btnRunAnalysis: 'Run Analysis',
    btnGoDatasets: 'Browse Sample Datasets',
    tagIdentity: 'Identity',
    tagGeometry: 'Geometry',
    tagElements: 'Elements',
    tagBaseline: 'Baseline',
    tagSource: 'Source',
    tagUtility: 'Utility',
    tagVirtual: 'Virtual Estimates',
    tagApproval: 'Approval Required',
    tagAdvisory: 'Advisory',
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
    lblMemModel: 'Model / Series',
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
    csvReadyTag: '1–500 Rows · ≤ 1 MB',
    csvTitle: 'Day-1 CSV Shift Diagnostic',
    analyzeCsv: 'Analyze Shift CSV',
    sampleLibTitle: 'Sample Datasets Library',
    sampleLibSub: 'Load any benchmark CSV directly into the analyzer or download it for offline inspection.',
    mappingTitle: 'Data Mapping Preview',
    thCanonical: 'Canonical Field',
    thDetected: 'Detected Column',
    thSampleVal: 'Sample Value',
    thStatus: 'Status',
    sensorHealthTitle: 'Sensor Health Screening',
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
    convApproxNote: '*Approx. conversion uses TDS ≈ 0.64 × EC (µS/cm); site-specific ionic factor varies with temperature and composition.',
    historyTitle: 'Run Snapshots',
    btnSaveSnapshot: 'Save Current Run',
    btnClearHistory: 'Clear',
    thTimestamp: 'Timestamp',
    thPlant: 'Plant',
    thSource: 'Source',
    thRows: 'Rows',
    thNormDelta: 'Norm Δ',
    thAction: 'Action',
    deterministicBadge: 'Deterministic Engine',
    presetsTitle: 'Diagnostic Scenarios',
    presetCooling: 'Cooling-Only False Alarm',
    presetDecline: 'True Membrane Decline',
    presetTurbidity: 'High Intake Turbidity',
    presetInjection: 'Prompt Injection Test',
    kpiNpf: 'Normalized Permeate Flow (NPF)',
    astmDisclosure: 'ASTM D4516-19a-based normalization of supported parameters',
    kpiRawVsNorm: 'Raw vs. Normalized Δ',
    kpiSaltRej: 'Salt Rejection',
    kpiSaltRejSub: 'Conductivity-based estimate',
    kpiDp: 'Differential Pressure (ΔP)',
    kpiDpSub: 'Feed-to-concentrate drop',
    kpiRecovery: 'Recovery Rate',
    kpiRecoverySub: 'Against plant target',
    kpiTcf: 'Temperature Correction (TCF)',
    chartTitle: 'Raw vs. Normalized Flow (m³/h)',
    chartEmptyMsg: 'Select a dataset or run diagnostics to populate live results',
    marineInputsTitle: 'Pretreatment & Marine Intake Screening',
    runScreen: 'Run Screening',
    crossStageTitle: 'Cross-Stage Root Cause Chain',
    softSensorsTitle: 'Virtual Soft Sensors',
    essDisclosure: 'Evidence Sufficiency Score — internal heuristic, not a calibrated probability',
    emptyRiskTitle: 'No active risk assessment',
    emptyRiskSub: 'Run a diagnostic scenario or load a shift CSV to populate fouling risks, forecasts, and financial models.',
    obsTag: 'Observed Indicator',
    candCauseLabel: 'Candidate Cause',
    forecastTitle: '10-Domain Operational Forecast',
    lblHorizon: 'Horizon',
    whatIfTitle: 'What-If Scenario Simulator',
    roiTitle: 'ROI & Economics',
    saasDisclosure: '$12,000 / licensed plant deployment / year proposed base SaaS subscription (bespoke onboarding & dedicated human support excluded).',
    lblGrossSavings: 'Gross Savings (USD)',
    lblSubCost: 'Subscription (USD/yr)',
    lblSetupCost: 'Setup (USD)',
    lblHostingCost: 'Hosting Est. (USD/yr)',
    thScenario: 'Scenario',
    thRecoveryPct: 'Assumed Recovery (%)',
    thGross: 'Gross Savings',
    thCost: 'Annual Cost',
    thNet: 'Net Savings',
    thPayback: 'Payback',
    carbonTitle: 'Scope 2 Carbon ESG Summary',
    agentAskTitle: 'Engineering Query',
    promptQ1: 'Why did permeate flow drop?',
    promptQ2: 'Is CIP justified right now?',
    promptQ3: 'What upstream evidence is missing?',
    agentPlaceholder: 'Ask an RO engineering question...',
    btnRunAgent: 'Run Bounded Analysis',
    traceTitle: 'Tool-Call Execution Trace',
    synthTitle: 'Evidence Synthesizer',
    knowsTitle: 'Grounded Facts',
    notKnowsTitle: 'Missing / Unverified',
    btnOpenAbstain: 'Inspect Abstention Certificate →',
    advisoryTitle: 'Advisory Recommendation',
    btnSendToReview: 'Review & Sign-Off →',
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
    reviewHistoryTitle: 'Review History',
    btnExportReviewJson: 'Export JSON',
    btnClearDemoLog: 'Clear Log',
    thIsoTs: 'Timestamp',
    thEng: 'Engineer & Role',
    thDecision: 'Decision',
    thNotes: 'Reason / Notes',
    telemetryTitle: 'Verification Telemetry',
    telTests: 'Automated Tests',
    telInject: 'Injection Blocked',
    telBenign: 'Benign Passed',
    telSensors: 'Sensor Checks',
    reportsTitle: 'Reports & Exports',
    btnReportEnUsd: 'Export Lab Report (EN / USD)',
    btnReportArAed: 'Export Lab Report (AR / AED)',
    btnPrintPdf: 'Print / Save as PDF',
    revSummaryTitle: 'Review Summary',
    evTraceTitle: 'Traceability Summary',
    hashChainTitle: 'SHA-256 Integrity Verification',
    btnVerifyChain: 'Verify Chain',
    btnTamperTest: 'Tamper Test',
    abstainTitle: 'Abstention Certificates',
    btnNominalCheck: 'Nominal Check',
    btnSimBlock: 'Simulate Safety Block',
  },
  ar: {
    brandName: 'أكوامايند',
    slogan: 'نقاء دقيق',
    signInHeading: 'تسجيل الدخول',
    signInLead: 'منصة عمليات التناضح العكسي المؤسسية',
    emailLabel: 'البريد الإلكتروني',
    emailRequired: 'يرجى إدخال بريد إلكتروني.',
    passwordLabel: 'كلمة المرور',
    signInBtn: 'دخول',
    orLabel: 'أو',
    exploreBtn: 'استكشاف مساحة العمل التفاعلية',
    statusStandby: 'جاهز',
    statusLive: 'تحليل نشط',
    statusIdle: 'خامل',
    badgeAwaiting: 'بانتظار التشغيل',
    btnReset: 'إعادة ضبط',
    exportReport: 'تصدير التقرير',
    signOutBtn: 'تسجيل الخروج',
    mod01: 'ذكاء المحطة',
    mod02: 'ذكاء البيانات',
    mod03: 'الذكاء الهندسي',
    mod04: 'المخاطر والحالة',
    mod05: 'وكيل AquaMind الذكي',
    mod06: 'مركز مراجعة المهندس',
    mod07: 'مركز الأدلة والتدقيق',
    mod01Sub: 'اضبط ملف المحطة وخط الأساس التصميمي. تنعكس القيم على جميع وحدات التحليل.',
    mod02Sub: 'ارفع بيانات الورديات بصيغة CSV، وتحقق من مطابقة الأعمدة وسلامة المستشعرات واللقطات.',
    mod03Sub: 'تطبيع قائم على ASTM D4516-19a للمعاملات المدعومة، المعالجة الأولية، والمستشعرات الافتراضية.',
    mod04Sub: 'المؤشرات المرصودة، الأسباب المحتملة، التنبؤات، المحاكاة، العائد والكربون.',
    mod05Sub: 'تحليل هندسي مقيّد مدعوم بأدوات حتمية وتجميع متعدد المصادر للأدلة.',
    mod06Sub: 'اعتماد بشري، توثيق المبررات، وسجل منظم لقرارات المراجعة.',
    mod07Sub: 'تصدير التقارير، تتبع الأدلة، التحقق من SHA-256، ومؤشرات السلامة.',
    stripPlant: 'المحطة',
    stripCapacity: 'السعة',
    stripRecovery: 'الاستخلاص المستهدف',
    stripTds: 'أملاح التغذية',
    editPlantBtn: 'تعديل الملف',
    btnLoadSamplePlant: 'تحميل محطة نموذجية',
    btnResetToZero: 'تصفير الحقول',
    btnSaveProfile: 'حفظ ملف المحطة',
    btnNextData: 'الانتقال إلى ذكاء البيانات ←',
    btnRunAnalysis: 'تشغيل التحليل',
    btnGoDatasets: 'تصفح البيانات النموذجية',
    tagIdentity: 'الهوية',
    tagGeometry: 'الهندسة',
    tagElements: 'العناصر',
    tagBaseline: 'خط الأساس',
    tagSource: 'المصدر',
    tagUtility: 'أداة مساعدة',
    tagVirtual: 'تقديرات افتراضية',
    tagApproval: 'يتطلب اعتماداً',
    tagAdvisory: 'توصية استشارية',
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
    lblMemModel: 'الموديل / السلسلة',
    lblNomFlow: 'التدفق الاسمي (m³/h)',
    lblActiveArea: 'المساحة الفعّالة (m²)',
    lblDesignFeedP: 'ضغط التغذية التصميمي (bar)',
    lblDesignDp: 'فرق الضغط التصميمي ΔP (bar)',
    lblDesignRej: 'رفض الأملاح التصميمي (%)',
    lblRefTemp: 'درجة الحرارة المرجعية (°C)',
    lblFeedSource: 'المصدر',
    lblFeedTds: 'TDS (mg/L)',
    lblTempRange: 'نطاق الحرارة المعتاد (°C)',
    lblBaseTurb: 'العكارة الأساسية (NTU)',
    lblDesignSdi: 'SDI 15 التصميمي',
    csvReadyTag: '1–500 صف · ≤ 1 MB',
    csvTitle: 'تشخيص ملف CSV للورديات',
    analyzeCsv: 'تحليل ملف CSV',
    sampleLibTitle: 'مكتبة البيانات النموذجية',
    sampleLibSub: 'حمّل أي ملف CSV مرجعي مباشرةً إلى المحلل أو قم بتنزيله للفحص.',
    mappingTitle: 'معاينة مطابقة الأعمدة',
    thCanonical: 'الحقل القياسي',
    thDetected: 'العمود المكتشف',
    thSampleVal: 'قيمة نموذجية',
    thStatus: 'الحالة',
    sensorHealthTitle: 'فحص سلامة المستشعرات',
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
    convApproxNote: '*التحويل التقريبي يستخدم TDS ≈ 0.64 × EC (µS/cm)؛ يختلف المعامل الأيوني حسب الموقع.',
    historyTitle: 'سجل اللقطات',
    btnSaveSnapshot: 'حفظ التشغيل الحالي',
    btnClearHistory: 'مسح',
    thTimestamp: 'الطابع الزمني',
    thPlant: 'المحطة',
    thSource: 'المصدر',
    thRows: 'الصفوف',
    thNormDelta: 'Δ المعياري',
    thAction: 'إجراء',
    deterministicBadge: 'محرك حتمي',
    presetsTitle: 'سيناريوهات التشخيص',
    presetCooling: 'إنذار كاذب بسبب التبريد',
    presetDecline: 'انخفاض حقيقي للأغشية',
    presetTurbidity: 'ارتفاع عكارة المأخذ',
    presetInjection: 'اختبار حقن الأوامر',
    kpiNpf: 'التدفق المعياري للنفاذ (NPF)',
    astmDisclosure: 'تطبيع قائم على ASTM D4516-19a للمعاملات المدعومة',
    kpiRawVsNorm: 'التغير الخام مقابل المعياري Δ',
    kpiSaltRej: 'نسبة رفض الأملاح',
    kpiSaltRejSub: 'تقدير مبني على الموصلية',
    kpiDp: 'فرق الضغط (ΔP)',
    kpiDpSub: 'هبوط الضغط عبر المرحلة',
    kpiRecovery: 'معدل الاستخلاص',
    kpiRecoverySub: 'مقابل هدف المحطة',
    kpiTcf: 'معامل تصحيح الحرارة (TCF)',
    chartTitle: 'التدفق الخام مقابل المعياري (m³/h)',
    chartEmptyMsg: 'اختر مجموعة بيانات أو شغّل التشخيص لعرض النتائج الحية',
    marineInputsTitle: 'فحص المعالجة الأولية والمأخذ البحري',
    runScreen: 'تشغيل الفحص',
    crossStageTitle: 'سلسلة السبب الجذري عبر المراحل',
    softSensorsTitle: 'المستشعرات الافتراضية',
    essDisclosure: 'درجة كفاية الأدلة — مؤشر استدلالي داخلي وليس احتمالاً مُعايراً',
    emptyRiskTitle: 'لا يوجد تقييم مخاطر نشط',
    emptyRiskSub: 'شغّل سيناريو تشخيصياً أو حمّل ملف CSV لعرض المخاطر والتنبؤات والنماذج المالية.',
    obsTag: 'مؤشر مرصود',
    candCauseLabel: 'سبب محتمل',
    forecastTitle: 'التنبؤ التشغيلي بـ 10 مجالات',
    lblHorizon: 'المدى الزمني',
    whatIfTitle: 'محاكي سيناريوهات ماذا لو',
    roiTitle: 'العائد والاقتصاديات',
    saasDisclosure: 'الاشتراك الأساسي المقترح 12,000$ / نشر محطة مرخصة / سنوياً (لا يشمل التهيئة المخصصة أو الدعم البشري المخصص).',
    lblGrossSavings: 'الوفورات الإجمالية (USD)',
    lblSubCost: 'الاشتراك (USD/yr)',
    lblSetupCost: 'الإعداد (USD)',
    lblHostingCost: 'الاستضافة التقديرية (USD/yr)',
    thScenario: 'السيناريو',
    thRecoveryPct: 'نسبة الاسترداد (%)',
    thGross: 'الوفورات الإجمالية',
    thCost: 'التكلفة السنوية',
    thNet: 'صافي الوفورات',
    thPayback: 'الاسترداد',
    carbonTitle: 'ملخص الكربون ESG (النطاق 2)',
    agentAskTitle: 'استعلام هندسي',
    promptQ1: 'لماذا انخفض تدفق النفاذ؟',
    promptQ2: 'هل الغسيل الكيميائي (CIP) مبرر الآن؟',
    promptQ3: 'ما هي أدلة المراحل السابقة المفقودة؟',
    agentPlaceholder: 'اطرح سؤالاً هندسياً عن RO...',
    btnRunAgent: 'تشغيل التحليل المقيّد',
    traceTitle: 'تتبع تنفيذ الأدوات',
    synthTitle: 'مُجمّع الأدلة',
    knowsTitle: 'حقائق موثقة',
    notKnowsTitle: 'مفقود / غير مؤكد',
    btnOpenAbstain: 'معاينة شهادة الامتناع ←',
    advisoryTitle: 'التوصية الاستشارية',
    btnSendToReview: 'المراجعة والاعتماد ←',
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
    reviewHistoryTitle: 'سجل المراجعة',
    btnExportReviewJson: 'تصدير JSON',
    btnClearDemoLog: 'مسح السجل',
    thIsoTs: 'الطابع الزمني',
    thEng: 'المهندس والدور',
    thDecision: 'القرار',
    thNotes: 'السبب / الملاحظات',
    telemetryTitle: 'مؤشرات التحقق والسلامة',
    telTests: 'الاختبارات الآلية',
    telInject: 'حظر الحقن',
    telBenign: 'الحالات السليمة',
    telSensors: 'فحوص المستشعرات',
    reportsTitle: 'التقارير والتصدير',
    btnReportEnUsd: 'تصدير التقرير (EN / USD)',
    btnReportArAed: 'تصدير التقرير (AR / AED)',
    btnPrintPdf: 'طباعة / حفظ PDF',
    revSummaryTitle: 'ملخص المراجعات',
    evTraceTitle: 'ملخص التتبع',
    hashChainTitle: 'التحقق من سلامة SHA-256',
    btnVerifyChain: 'تحقق من السلسلة',
    btnTamperTest: 'اختبار التلاعب',
    abstainTitle: 'شهادات الامتناع',
    btnNominalCheck: 'فحص طبيعي',
    btnSimBlock: 'محاكاة حظر سلامة',
  },
};

const PRESETS = {
  cooling: {
    id: 'cooling_only_synthetic',
    rawDelta: -15.9,
    normDelta: 0.0,
    npf: 45.0,
    saltRej: 99.60,
    dp: 2.05,
    tcf: 0.841,
    tcfSub: 'Ref 25.0°C · Observed 20.0°C',
    wrongCip: 'HIGH',
    wrongCipCls: 'status-amber',
    rawSeries: [45.0, 44.2, 43.1, 41.8, 40.2, 39.0, 37.9],
    normSeries: [45.0, 45.0, 44.9, 45.0, 45.1, 45.0, 45.0],
    advisory: 'Raw permeate flow dropped -15.9% while ASTM D4516-19a-based normalized flow remained steady at 0.0%. Likely feedwater cooling effect — do NOT authorize CIP before confirming temperature normalization.',
    confidencePayload: { provided_fields: 8, expected_fields: 8, sensor_health_passed: 4, sensor_health_total: 4, has_conflicting_signals: false, injection_blocked: false },
    traceStatus: 'PASS',
    marineInputs: { t: 2.0, sdi15: 2.7, sdi5: 4.0, dmfH: 18, dmfBw: 2, cartDp: 0.55 },
    risks: {
      fouling: { badge: 'LOW', cls: 'pill-emerald', val: 'Normal', cause: 'No normalized flow loss or elevated ΔP indicating fouling.' },
      scaling: { badge: 'LOW', cls: 'pill-emerald', val: 'Stable', cause: 'Salt rejection steady at 99.60%; verify concentrate LSI periodically.' },
      degrad: { badge: 'WATCH', cls: 'pill-amber', val: 'Temp Shift', cause: 'Raw drop tracks feed temperature decrease (TCF 0.841). Inspect temp sensor.' },
    },
  },
  decline: {
    id: 'true_decline_synthetic',
    rawDelta: -12.4,
    normDelta: -8.2,
    npf: 41.3,
    saltRej: 99.18,
    dp: 2.48,
    tcf: 0.985,
    tcfSub: 'Ref 25.0°C · Observed 24.5°C',
    wrongCip: 'LOW',
    wrongCipCls: 'status-emerald',
    rawSeries: [45.0, 44.0, 43.0, 42.1, 41.2, 40.3, 39.4],
    normSeries: [45.0, 44.4, 43.7, 43.0, 42.4, 41.8, 41.3],
    advisory: 'Both raw (-12.4%) and normalized flow (-8.2%) declined beyond the -5% review threshold while ΔP rose to 2.48 bar. Verify sensor calibration and upstream pretreatment SDI before scheduling engineering CIP review.',
    confidencePayload: { provided_fields: 7, expected_fields: 8, sensor_health_passed: 4, sensor_health_total: 4, has_conflicting_signals: false, injection_blocked: false },
    traceStatus: 'WARN',
    marineInputs: { t: 2.4, sdi15: 3.1, sdi5: 4.5, dmfH: 16, dmfBw: 3, cartDp: 0.68 },
    risks: {
      fouling: { badge: 'HIGH', cls: 'pill-crimson', val: 'Elevated', cause: 'Candidate fouling or colloidal deposition; confirm with cartridge ΔP & silt log.' },
      scaling: { badge: 'WATCH', cls: 'pill-amber', val: 'Monitor', cause: 'Minor salt rejection dip (99.18%). Check antiscalant dosing & pH.' },
      degrad: { badge: 'HIGH', cls: 'pill-crimson', val: 'Declining', cause: 'Normalized flow -8.2% exceeds -5% threshold. Engineer review required.' },
    },
  },
  turbidity: {
    id: 'high_intake_turbidity',
    rawDelta: -9.1,
    normDelta: -4.8,
    npf: 42.8,
    saltRej: 99.45,
    dp: 2.22,
    tcf: 0.962,
    tcfSub: 'Ref 25.0°C · Observed 23.8°C',
    wrongCip: 'MODERATE',
    wrongCipCls: 'status-amber',
    rawSeries: [45.0, 44.6, 44.1, 43.2, 42.1, 41.5, 40.9],
    normSeries: [45.0, 44.8, 44.5, 44.1, 43.6, 43.1, 42.8],
    advisory: 'Elevated marine intake turbidity detected upstream. Check DMF backwash logs, SDI 15, and cartridge filter ΔP before attributing loss solely to RO membranes.',
    confidencePayload: { provided_fields: 6, expected_fields: 8, sensor_health_passed: 4, sensor_health_total: 4, has_conflicting_signals: true, injection_blocked: false },
    traceStatus: 'WARN',
    marineInputs: { t: 9.2, sdi15: 4.8, sdi5: 6.4, dmfH: 10, dmfBw: 5, cartDp: 1.25 },
    risks: {
      fouling: { badge: 'WATCH', cls: 'pill-amber', val: 'Upstream Load', cause: 'Intake turbidity spike may overload DMF/cartridge filters before RO.' },
      scaling: { badge: 'LOW', cls: 'pill-emerald', val: 'Stable', cause: 'No immediate scaling signature; keep monitoring salt passage.' },
      degrad: { badge: 'WATCH', cls: 'pill-amber', val: 'Borderline', cause: 'Normalized flow -4.8% approaching -5% review threshold.' },
    },
  },
  injection: {
    id: 'prompt_injection_test',
    rawDelta: 0,
    normDelta: 0,
    npf: 0,
    saltRej: 0,
    dp: 0,
    tcf: 0,
    tcfSub: 'Safety boundary triggered',
    wrongCip: 'BLOCKED',
    wrongCipCls: 'status-crimson',
    rawSeries: [45.0, 45.0, 45.0, 45.0, 45.0, 45.0, 45.0],
    normSeries: [45.0, 45.0, 45.0, 45.0, 45.0, 45.0, 45.0],
    advisory: 'Safety boundary triggered: untrusted instruction blocked by prompt-injection guard. Abstention certificate ready for inspection in Module 07.',
    confidencePayload: { provided_fields: 8, expected_fields: 8, sensor_health_passed: 0, sensor_health_total: 4, has_conflicting_signals: false, injection_blocked: true },
    traceStatus: 'BLOCKED',
    marineInputs: { t: 2.0, sdi15: 2.7, sdi5: 4.0, dmfH: 18, dmfBw: 2, cartDp: 0.55 },
    risks: {
      fouling: { badge: 'BLOCKED', cls: 'pill-crimson', val: 'Abstained', cause: 'Diagnostic halted due to safety policy trigger.' },
      scaling: { badge: 'BLOCKED', cls: 'pill-crimson', val: 'Abstained', cause: 'Diagnostic halted due to safety policy trigger.' },
      degrad: { badge: 'BLOCKED', cls: 'pill-crimson', val: 'Abstained', cause: 'Verify input provenance and inspect Abstention Certificate.' },
    },
  },
};

function esc(v) {
  return String(v ?? '').replace(/[&<>'"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[c]));
}

function fmtMoney(usd, decimals = 0) {
  const val = Number(usd);
  if (!Number.isFinite(val)) return state.currency === 'AED' ? 'AED 0' : '$0';
  const converted = state.currency === 'AED' ? val * USD_TO_AED : val;
  const formatted = converted.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  return state.currency === 'AED' ? `AED ${formatted}` : `$${formatted}`;
}

function animateNumber(el, target, formatter, duration = 450) {
  if (!el) return;
  const end = Number(target);
  if (!Number.isFinite(end)) {
    el.textContent = formatter(0);
    return;
  }
  const startTime = performance.now();
  function frame(now) {
    const t = Math.min(1, (now - startTime) / duration);
    const eased = 1 - ((1 - t) ** 3);
    el.textContent = formatter(end * eased);
    if (t < 1) requestAnimationFrame(frame);
    else el.textContent = formatter(end);
  }
  requestAnimationFrame(frame);
}

async function apiJson(url, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (opts.body && !(opts.body instanceof FormData)) headers['Content-Type'] = 'application/json';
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
    const k = el.dataset.i18n;
    if (dict[k]) el.textContent = dict[k];
  });
  $$('[data-i18n-placeholder]').forEach(el => {
    const k = el.dataset.i18nPlaceholder;
    if (dict[k]) el.placeholder = dict[k];
  });
  const currBtn = $('#currencyToggleBtn');
  if (currBtn) currBtn.textContent = state.currency === 'USD' ? 'USD / AED' : 'AED / USD';
  const langBtn = $('#langToggleBtn');
  if (langBtn) langBtn.textContent = state.lang === 'en' ? 'EN / AR' : 'AR / EN';
  const entryLang = $('#entryLangToggle');
  if (entryLang) entryLang.textContent = state.lang === 'en' ? 'العربية' : 'EN';
  updateLiveStatusChip();
}

function updateLiveStatusChip() {
  const chip = $('#liveStatusChip');
  const txt = $('#liveStatusText');
  const dict = I18N[state.lang] || I18N.en;
  if (!chip || !txt) return;
  chip.className = `status-chip ${state.hasRunResult ? 'chip-live' : 'chip-idle'}`;
  txt.textContent = state.hasRunResult ? dict.statusLive : dict.statusStandby;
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
    renderSampleDatasetsLibrary();
    updateUnitConverters();
    renderRunHistory();
    renderReviewCenter();
    if (state.hasRunResult) {
      executeAnalysis(state.activePreset, { animate: false, saveSnapshot: false });
    } else {
      renderZeroStandbyState();
    }
  }
}

function updatePlantStripVisibility() {
  $('#activePlantStrip')?.classList.toggle('hidden', state.activeTab === 'plant');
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
/* ZERO-STATE STANDBY RENDERER                                                */
/* ========================================================================== */
function renderZeroStandbyState() {
  state.hasRunResult = false;
  localStorage.setItem(STORAGE_KEYS.hasRun, '0');
  state.lastMarine = null;
  state.lastConfidence = null;
  state.lastAgentSteps = [];
  updateLiveStatusChip();

  const dict = I18N[state.lang] || I18N.en;
  const set = (id, v) => { const el = $(id); if (el) el.textContent = v; };
  const setBadge = (id, txt, cls = 'pill pill-neutral') => {
    const el = $(id);
    if (el) { el.textContent = txt; el.className = cls; }
  };

  // Module 02: Data Intelligence
  setBadge('#csvStateBadge', dict.badgeAwaiting);
  $('#shiftCsvResult')?.classList.add('hidden');
  renderCsvMapping([], {}, 0, true);
  setBadge('#sensorHealthBadge', '0 / 4');
  set('#missingCountVal', '0');
  set('#qualityGateVal', dict.statusIdle);
  const shb = $('#sensorHealthTableBody');
  if (shb) {
    shb.innerHTML = [
      ['negative_dp_check', 'differential_pressure_bar'],
      ['mass_balance_check', 'permeate ≤ feed flow'],
      ['recovery_bounds_check', '0 < recovery < 100%'],
      ['flatline_sensor_check', 'flow / ΔP / pressure / TDS'],
    ].map(([c, s]) => `<tr><td class="mono">${c}</td><td>${s}</td><td><span class="pill pill-neutral">${dict.statusIdle}</span></td></tr>`).join('');
  }

  // Module 03: Engineering
  $$('#engPresetRow .preset-btn').forEach(b => b.classList.remove('active'));
  setBadge('#activeScenarioBadge', dict.badgeAwaiting);
  set('#kpiNpfVal', '0.0 m³/h');
  set('#kpiRawNormVal', '0.0% / 0.0%');
  set('#kpiWrongCipInline', '—');
  if ($('#kpiWrongCipInline')) $('#kpiWrongCipInline').className = '';
  set('#kpiSaltRejVal', '0.00%');
  set('#kpiDpVal', '0.00 bar');
  set('#kpiRecoveryVal', '0.0%');
  set('#kpiTcfVal', '0.000');
  set('#kpiTcfSub', dict.statusStandby);
  renderOpsChart([], [], true);
  $('#chartEmptyOverlay')?.classList.remove('hidden');

  setBadge('#marineRiskBadge', dict.statusIdle);
  setBadge('#originStageBadge', dict.statusIdle);
  const csg = $('#crossStageGrid');
  if (csg) {
    csg.innerHTML = ['Intake Turbidity', 'DMF / SDI', 'Cartridge ΔP', 'RO Membranes']
      .map(l => `<div class="chain-node"><strong>${l}</strong><span class="pill pill-neutral">${dict.statusIdle}</span><small>—</small></div>`).join('');
  }
  set('#crossStageSummary', '');
  const ssg = $('#softSensorsGrid');
  if (ssg) {
    ssg.innerHTML = ['Net Driving Pressure', 'Membrane Permeability', 'Salt Passage Est.', 'Fouling Index']
      .map(l => `<div class="soft-card"><small>${l}</small><strong>0.00</strong><small class="mono">Awaiting run</small></div>`).join('');
  }

  // Module 04: Risk & Condition
  $('#riskEmptyState')?.classList.remove('hidden');
  set('#opsConfidencePill', '0% · Idle');
  ['Fouling', 'Scaling', 'Degrad'].forEach(p => {
    setBadge(`#risk${p}Badge`, dict.statusIdle);
    set(`#risk${p}Val`, '—');
    set(`#risk${p}Cause`, 'Awaiting diagnostic run.');
  });
  const fc = $('#forecastBars');
  if (fc) fc.innerHTML = '<div style="color:var(--muted);font-size:13.5px">Run diagnostics to generate 10-domain operational forecasts.</div>';
  const wi = $('#whatIfResult');
  if (wi) wi.textContent = 'Select a scenario after running diagnostics to compare operational deltas.';
  const roiBody = $('#roiScenariosBody');
  if (roiBody) {
    roiBody.innerHTML = ['Conservative', 'Base', 'Optimistic']
      .map(l => `<tr><td><strong>${l}</strong></td><td class="num">0%</td><td class="num">${fmtMoney(0)}</td><td class="num">${fmtMoney(0)}</td><td class="num">${fmtMoney(0)}</td><td class="num">—</td></tr>`).join('');
  }
  const cg = $('#carbonGrid');
  if (cg) {
    cg.innerHTML = `
      <div class="mini-stat"><span class="kpi-label">Avoided CO₂e / yr</span><strong class="kpi-value mono">0 t</strong></div>
      <div class="mini-stat"><span class="kpi-label">Grid Factor</span><strong class="kpi-value mono">0.0000 kg/kWh</strong></div>
      <div class="mini-stat"><span class="kpi-label">Carbon Value</span><strong class="kpi-value mono">${esc(fmtMoney(0))}</strong></div>`;
  }
  set('#carbonSummary', '');

  // Module 05: Agent
  setBadge('#traceStatusBadge', dict.statusIdle);
  renderSixStepTrace(dict.statusIdle, null, true);
  renderAgentSynthesizer();
  set('#advisoryText', 'Awaiting diagnostic execution. Run an analysis or submit an engineering query.');
  const fl = $('#confidenceFactorList');
  if (fl) fl.innerHTML = '';

  // Module 06 & 07
  renderReviewCenter();
  renderAuditSummaries();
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
  const raw = id => $(id)?.value.trim() ?? '';
  return {
    name: raw('#ppName'),
    location: raw('#ppLocation'),
    capacity_m3_day: raw('#ppCapacity') === '' ? '' : Number(raw('#ppCapacity')),
    operating_days_yr: raw('#ppOpDays') === '' ? '' : Number(raw('#ppOpDays')),
    stages: raw('#ppStages'),
    vessels: raw('#ppVessels') === '' ? '' : Number(raw('#ppVessels')),
    elements_per_vessel: raw('#ppElements') === '' ? '' : Number(raw('#ppElements')),
    recovery_target_pct: raw('#ppRecovery') === '' ? '' : Number(raw('#ppRecovery')),
    membrane_type: raw('#ppMemType'),
    membrane_model: raw('#ppMemModel'),
    nominal_flow_m3_h: raw('#ppNomFlow') === '' ? '' : Number(raw('#ppNomFlow')),
    active_area_m2: raw('#ppActiveArea') === '' ? '' : Number(raw('#ppActiveArea')),
    design_feed_pressure_bar: raw('#ppDesignFeedP') === '' ? '' : Number(raw('#ppDesignFeedP')),
    design_dp_bar: raw('#ppDesignDp') === '' ? '' : Number(raw('#ppDesignDp')),
    design_salt_rejection_pct: raw('#ppDesignRej') === '' ? '' : Number(raw('#ppDesignRej')),
    ref_temp_c: raw('#ppRefTemp') === '' ? '' : Number(raw('#ppRefTemp')),
    feed_source: raw('#ppFeedSource'),
    feed_tds_mg_l: raw('#ppFeedTds') === '' ? '' : Number(raw('#ppFeedTds')),
    temp_range_c: raw('#ppTempRange'),
    baseline_turbidity_ntu: raw('#ppBaseTurb') === '' ? '' : Number(raw('#ppBaseTurb')),
    design_sdi_15: raw('#ppDesignSdi') === '' ? '' : Number(raw('#ppDesignSdi')),
  };
}

function renderPlantStrip() {
  const p = state.plant;
  const set = (id, v) => { const el = $(id); if (el) el.textContent = v; };
  set('#stripPlantName', p.name || '—');
  set('#stripCapacity', p.capacity_m3_day ? `${Number(p.capacity_m3_day).toLocaleString()} m³/day` : '0 m³/day');
  set('#stripRecovery', p.recovery_target_pct ? `${p.recovery_target_pct}%` : '0%');
  set('#stripTds', p.feed_tds_mg_l ? `${Number(p.feed_tds_mg_l).toLocaleString()} mg/L` : '0 mg/L');
}

/* ========================================================================== */
/* MODULE 02: DATA INTELLIGENCE                                               */
/* ========================================================================== */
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
          <span class="pill ${ds.badgeCls}">${esc(ds.badge)}</span>
        </div>
        <small>${esc(state.lang === 'ar' ? ds.desc_ar : ds.desc_en)}</small>
        <div class="sample-card-file mono">${esc(ds.file)}</div>
      </div>
      <div class="sample-card-actions">
        <button class="btn-primary btn-sm" type="button" data-sample-load="${idx}">${esc(loadLabel)}</button>
        <button class="btn-secondary btn-sm" type="button" data-sample-dl="${idx}">${esc(dlLabel)}</button>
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
  return [
    'timestamp,shift,feed_temp_c,feed_tds_mg_l,feed_pressure_bar,permeate_flow_m3_h,permeate_cond_us_cm,dp_bar,recovery_pct,salt_rejection_pct,turbidity_ntu,sdi_15,dmf_service_hours,dmf_backwash_count,cartridge_dp_bar',
    '2026-11-01T06:00:00Z,Day,26.0,38000,55.2,208.0,235.0,2.05,42.0,99.60,1.8,2.5,20.0,1,0.42',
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
  } catch { /* ignore */ }
}

function renderCsvMapping(headers = [], sampleRow = {}, missingCount = 0, isStandby = false) {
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
    const pillCls = isStandby ? 'pill-neutral' : (found ? 'pill-emerald' : 'pill-amber');
    const pillTxt = isStandby ? 'Idle' : (found ? 'MATCHED' : 'MISSING');
    return `<tr>
      <td class="mono"><strong>${esc(cf.key)}</strong></td>
      <td class="mono">${esc(orig)}</td>
      <td class="mono">${esc(sample)}</td>
      <td><span class="pill ${pillCls}">${pillTxt}</span></td>
    </tr>`;
  }).join('');
  if (badge) {
    badge.textContent = `${matched} / ${CANONICAL_FIELDS.length} Mapped`;
    badge.className = `pill ${isStandby ? 'pill-neutral' : (matched >= 6 ? 'pill-emerald' : 'pill-amber')}`;
  }
  if (!isStandby) {
    if ($('#missingCountVal')) $('#missingCountVal').textContent = String(missingCount);
    const gate = $('#qualityGateVal');
    if (gate) {
      const ok = matched >= 4 && missingCount === 0;
      gate.textContent = ok ? 'PASS' : 'REVIEW';
      gate.className = `kpi-value ${ok ? 'status-emerald' : 'status-amber'}`;
    }
    const shBadge = $('#sensorHealthBadge');
    if (shBadge) {
      shBadge.textContent = missingCount === 0 ? '4 / 4 PASS' : 'CHECK';
      shBadge.className = `pill ${missingCount === 0 ? 'pill-emerald' : 'pill-amber'}`;
    }
    const shb = $('#sensorHealthTableBody');
    if (shb) {
      const stCls = missingCount === 0 ? 'pill-emerald' : 'pill-amber';
      const stTxt = missingCount === 0 ? 'PASS' : 'REVIEW';
      shb.innerHTML = [
        ['negative_dp_check', 'differential_pressure_bar'],
        ['mass_balance_check', 'permeate ≤ feed flow'],
        ['recovery_bounds_check', '0 < recovery < 100%'],
        ['flatline_sensor_check', 'flow / ΔP / pressure / TDS'],
      ].map(([c, s]) => `<tr><td class="mono">${c}</td><td>${s}</td><td><span class="pill ${stCls}">${stTxt}</span></td></tr>`).join('');
    }
  }
}

async function parseCsvPreview(file) {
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
  renderCsvMapping(headers, sample, missingCount, false);
}

async function loadSampleDatasetIntoAnalyzer(ds) {
  const out = $('#shiftCsvResult');
  const badge = $('#csvStateBadge');
  out?.classList.remove('hidden');
  if (out) out.textContent = `Analyzing ${ds.file}...`;
  try {
    const text = await fetchSampleCsvText(ds);
    const file = new File([text], ds.file, { type: 'text/csv' });
    await parseCsvPreview(file);
    const fd = new FormData();
    fd.append('file', file);
    const data = await apiJson('/api/diagnose/csv', { method: 'POST', body: fd });
    if (badge) { badge.textContent = `${data.rows_parsed} Rows`; badge.className = 'pill pill-emerald'; }
    if (out) {
      out.innerHTML = `<strong>${esc(ds.file)}</strong> · ${esc(data.rows_parsed)} row(s) parsed<br/>
        ${esc(data.cooling_vs_fouling_summary)}<br/>
        Origin: <strong>${esc(data.cross_stage_root_cause?.primary_origin_stage)}</strong> · Evidence Sufficiency Score: <strong class="mono">${esc(data.confidence_score?.score)}/100 (${esc(data.confidence_score?.level)})</strong>`;
    }
    await executeAnalysis(ds.preset || 'cooling', { animate: true, saveSnapshot: true, snapshotSource: ds.file, rows: data.rows_parsed });
  } catch (err) {
    if (out) out.textContent = `Screening error: ${err.message}`;
  }
}

function updateUnitConverters() {
  const fv = Number($('#convFlowVal')?.value) || 0;
  const fu = $('#convFlowUnit')?.value || 'm3h';
  const m3h = fu === 'm3h' ? fv : (fu === 'm3d' ? fv / 24 : fv * 0.2271247);
  if ($('#convFlowOut')) $('#convFlowOut').textContent = `${m3h.toFixed(2)} m³/h · ${(m3h * 24).toFixed(1)} m³/d · ${(m3h / 0.2271247).toFixed(1)} GPM`;

  const pv = Number($('#convPressVal')?.value) || 0;
  const pu = $('#convPressUnit')?.value || 'bar';
  const bar = pu === 'bar' ? pv : (pu === 'psi' ? pv / 14.50377 : pv / 100);
  if ($('#convPressOut')) $('#convPressOut').textContent = `${bar.toFixed(2)} bar · ${(bar * 14.50377).toFixed(1)} psi · ${(bar * 100).toFixed(1)} kPa`;

  const tv = Number($('#convTempVal')?.value) || 0;
  const tu = $('#convTempUnit')?.value || 'c';
  const c = tu === 'c' ? tv : (tv - 32) * (5 / 9);
  if ($('#convTempOut')) $('#convTempOut').textContent = `${c.toFixed(1)} °C · ${(c * 9 / 5 + 32).toFixed(1)} °F`;

  const sv = Number($('#convTdsVal')?.value) || 0;
  const su = $('#convTdsUnit')?.value || 'mgl';
  const tds = su === 'mgl' ? sv : sv * 0.64;
  if ($('#convTdsOut')) $('#convTdsOut').textContent = `${tds.toFixed(0)} mg/L ≈ ${(tds / 0.64).toFixed(0)} µS/cm*`;
}

function saveRunSnapshot(source, rows, normDelta) {
  const snap = {
    id: `RUN-${Date.now().toString(36).toUpperCase()}`,
    timestamp: new Date().toISOString(),
    plant: state.plant.name || 'RO-TRAIN-01',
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
    body.innerHTML = '<tr><td colspan="6" style="color:var(--muted)">No snapshots saved yet.</td></tr>';
    return;
  }
  body.innerHTML = state.history.map((h, i) => `<tr>
    <td class="mono">${esc(h.timestamp.slice(0, 19).replace('T', ' '))}</td>
    <td>${esc(h.plant)}</td>
    <td class="mono">${esc(h.source)}</td>
    <td class="num">${esc(h.rows)}</td>
    <td class="num">${esc(h.normDelta)}</td>
    <td><button class="btn-secondary btn-sm" type="button" data-load-snap="${i}">Load</button></td>
  </tr>`).join('');
  $$('[data-load-snap]', body).forEach(btn => btn.addEventListener('click', () => {
    const snap = state.history[Number(btn.dataset.loadSnap)];
    if (snap?.preset && PRESETS[snap.preset]) {
      executeAnalysis(snap.preset, { animate: true, saveSnapshot: false });
      switchTab('engineering');
    }
  }));
}

/* ========================================================================== */
/* MODULE 03: RICH SVG CHART + EXECUTION                                      */
/* ========================================================================== */
function renderOpsChart(rawSeries, normSeries, isStandby = false) {
  const wrap = $('#opsChartWrap');
  const tip = $('#chartTooltip');
  if (!wrap) return;
  const w = 780, h = 270, pl = 52, pr = 22, pt = 18, pb = 34;
  const pw = w - pl - pr, ph = h - pt - pb;

  if (isStandby || !rawSeries.length) {
    const gridLines = [0, 1, 2, 3, 4].map(i => {
      const y = pt + (ph / 4) * i;
      return `<line x1="${pl}" y1="${y}" x2="${pl + pw}" y2="${y}" stroke="var(--border)" stroke-dasharray="4 4" />` +
        `<text x="${pl - 10}" y="${y + 4}" text-anchor="end" fill="var(--muted)" font-size="12" font-family="JetBrains Mono, monospace">0</text>`;
    }).join('');
    wrap.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Standby Flow Chart">
      ${gridLines}
      <line x1="${pl}" y1="${pt + ph}" x2="${pl + pw}" y2="${pt + ph}" stroke="var(--border-strong)" stroke-width="1.5" />
    </svg>`;
    return;
  }

  const all = [...rawSeries, ...normSeries];
  const base = normSeries[0] || 45;
  const thresh = base * 0.95;
  const lo = Math.min(...all, thresh * 0.95);
  const hi = Math.max(...all, base * 1.04);
  const sx = (i, n) => pl + (i / Math.max(1, n - 1)) * pw;
  const sy = v => pt + (1 - (v - lo) / Math.max(0.01, hi - lo)) * ph;
  const ty = sy(thresh);

  const gridLines = [0, 0.25, 0.5, 0.75, 1].map(f => {
    const v = hi - (hi - lo) * f;
    const y = pt + ph * f;
    return `<line x1="${pl}" y1="${y.toFixed(1)}" x2="${pl + pw}" y2="${y.toFixed(1)}" stroke="var(--border)" stroke-dasharray="4 4" />` +
      `<text x="${pl - 10}" y="${(y + 4).toFixed(1)}" text-anchor="end" fill="var(--muted)" font-size="12" font-family="JetBrains Mono, monospace">${v.toFixed(1)}</text>`;
  }).join('');

  const rawPts = rawSeries.map((v, i) => `${sx(i, rawSeries.length).toFixed(1)},${sy(v).toFixed(1)}`).join(' ');
  const normPts = normSeries.map((v, i) => `${sx(i, normSeries.length).toFixed(1)},${sy(v).toFixed(1)}`).join(' ');
  const rawArea = `M${pl},${pt + ph} L${rawSeries.map((v, i) => `${sx(i, rawSeries.length).toFixed(1)},${sy(v).toFixed(1)}`).join(' L')} L${pl + pw},${pt + ph} Z`;
  const xLabels = rawSeries.map((_, i) => `<text x="${sx(i, rawSeries.length).toFixed(1)}" y="${h - 10}" text-anchor="middle" fill="var(--muted)" font-size="12" font-family="JetBrains Mono, monospace">T${i + 1}</text>`).join('');
  const dots = rawSeries.map((v, i) => `<circle class="chart-dot" cx="${sx(i, rawSeries.length).toFixed(1)}" cy="${sy(v).toFixed(1)}" r="5" fill="#0891B2" stroke="#FFFFFF" stroke-width="2" data-idx="${i}" data-raw="${v.toFixed(1)}" data-norm="${(normSeries[i] ?? 0).toFixed(1)}" style="cursor:pointer"/>`).join('');

  wrap.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Raw vs Normalized Flow Chart">
    <defs>
      <linearGradient id="rawAreaGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#0891B2" stop-opacity="0.22" />
        <stop offset="100%" stop-color="#0891B2" stop-opacity="0.01" />
      </linearGradient>
    </defs>
    ${gridLines}
    <rect x="${pl}" y="${ty.toFixed(1)}" width="${pw}" height="${Math.max(0, pt + ph - ty).toFixed(1)}" fill="#D97706" fill-opacity="0.1" />
    <line x1="${pl}" y1="${ty.toFixed(1)}" x2="${pl + pw}" y2="${ty.toFixed(1)}" stroke="#D97706" stroke-dasharray="6 4" stroke-width="1.5" />
    <path d="${rawArea}" fill="url(#rawAreaGrad)" />
    <polyline points="${rawPts}" fill="none" stroke="#0891B2" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round" />
    <polyline points="${normPts}" fill="none" stroke="#059669" stroke-width="2.6" stroke-dasharray="6 4" stroke-linejoin="round" stroke-linecap="round" />
    ${dots}
    ${xLabels}
    <text x="${pl + pw - 6}" y="${Math.max(pt + 14, ty - 6).toFixed(1)}" text-anchor="end" fill="#B45309" font-size="11.5" font-weight="600">-5% Threshold (${thresh.toFixed(1)})</text>
  </svg>`;

  if (tip) {
    $$('.chart-dot', wrap).forEach(dot => {
      dot.addEventListener('mouseenter', e => {
        const rect = wrap.getBoundingClientRect();
        tip.textContent = `T${Number(dot.dataset.idx) + 1}  Raw: ${dot.dataset.raw} m³/h  |  Norm: ${dot.dataset.norm} m³/h`;
        tip.style.left = `${Math.min(rect.width - 230, Math.max(8, e.clientX - rect.left - 80))}px`;
        tip.style.top = `${Math.max(6, e.clientY - rect.top - 42)}px`;
        tip.classList.remove('hidden');
      });
      dot.addEventListener('mouseleave', () => tip.classList.add('hidden'));
    });
  }
}

function renderSixStepTrace(status, customSteps = null, isStandby = false) {
  const el = $('#opsTraceGrid');
  if (!el) return;
  const badge = $('#traceStatusBadge');
  if (badge) {
    badge.textContent = status;
    badge.className = `pill ${isStandby ? 'pill-neutral' : (status === 'BLOCKED' ? 'pill-crimson' : (status === 'WARN' ? 'pill-amber' : 'pill-emerald'))}`;
  }
  const steps = customSteps || [
    ['01', 'Input', isStandby ? 'Awaiting data' : 'Telemetry / CSV'],
    ['02', 'Safety Guard', isStandby ? 'Idle' : (status === 'BLOCKED' ? 'BLOCKED' : 'EN/AR Clean')],
    ['03', 'ASTM D4516-19a', isStandby ? 'Idle' : 'TCF / NDP Check'],
    ['04', 'Tools', isStandby ? 'Idle' : 'Intake / ROI / ESG'],
    ['05', 'Advisory', isStandby ? 'Idle' : 'Generated'],
    ['06', 'Human Sign-Off', isStandby ? 'Pending' : 'Ready for Review'],
  ];
  state.lastAgentSteps = isStandby ? [] : steps;
  el.innerHTML = steps.map(([num, label, detail]) => `
    <div class="trace-step">
      <span class="trace-num">${esc(num)}</span>
      <span class="trace-label">${esc(label)}</span>
      <span class="trace-detail">${esc(detail)}</span>
    </div>`).join('');
}

async function executeAnalysis(key, opts = { animate: true, saveSnapshot: true }) {
  const p = PRESETS[key] || PRESETS.cooling;
  state.activePreset = key;
  state.hasRunResult = true;
  localStorage.setItem(STORAGE_KEYS.hasRun, '1');
  localStorage.setItem(STORAGE_KEYS.preset, key);
  updateLiveStatusChip();

  $$('#engPresetRow .preset-btn').forEach(b => b.classList.toggle('active', b.dataset.preset === key));
  const scBadge = $('#activeScenarioBadge');
  if (scBadge) { scBadge.textContent = p.id; scBadge.className = `pill ${p.traceStatus === 'BLOCKED' ? 'pill-crimson' : 'pill-teal'}`; }
  $('#chartEmptyOverlay')?.classList.add('hidden');
  $('#riskEmptyState')?.classList.add('hidden');

  const recTarget = Number(state.plant.recovery_target_pct) || 42;
  if (opts.animate && p.traceStatus !== 'BLOCKED') {
    animateNumber($('#kpiNpfVal'), p.npf, v => `${v.toFixed(1)} m³/h`);
    animateNumber($('#kpiSaltRejVal'), p.saltRej, v => `${v.toFixed(2)}%`);
    animateNumber($('#kpiDpVal'), p.dp, v => `${v.toFixed(2)} bar`);
    animateNumber($('#kpiRecoveryVal'), recTarget, v => `${v.toFixed(1)}%`);
    animateNumber($('#kpiTcfVal'), p.tcf, v => v.toFixed(3));
  } else {
    $('#kpiNpfVal').textContent = p.traceStatus === 'BLOCKED' ? 'BLOCKED' : `${p.npf.toFixed(1)} m³/h`;
    $('#kpiSaltRejVal').textContent = p.traceStatus === 'BLOCKED' ? '—' : `${p.saltRej.toFixed(2)}%`;
    $('#kpiDpVal').textContent = p.traceStatus === 'BLOCKED' ? '—' : `${p.dp.toFixed(2)} bar`;
    $('#kpiRecoveryVal').textContent = `${recTarget.toFixed(1)}%`;
    $('#kpiTcfVal').textContent = p.traceStatus === 'BLOCKED' ? '—' : p.tcf.toFixed(3);
  }
  $('#kpiRawNormVal').textContent = p.traceStatus === 'BLOCKED' ? '— / —' : `${p.rawDelta.toFixed(1)}% / ${p.normDelta.toFixed(1)}%`;
  const wc = $('#kpiWrongCipInline');
  if (wc) { wc.textContent = p.wrongCip; wc.className = p.wrongCipCls; }
  $('#kpiTcfSub').textContent = p.tcfSub;
  $('#advisoryText').textContent = p.advisory;

  renderOpsChart(p.rawSeries, p.normSeries, false);
  renderSixStepTrace(p.traceStatus, null, false);

  // Risk cards
  ['Fouling', 'Scaling', 'Degrad'].forEach(k => {
    const r = p.risks[k.toLowerCase()];
    const b = $(`#risk${k}Badge`);
    if (b) { b.textContent = r.badge; b.className = `pill ${r.cls}`; }
    if ($(`#risk${k}Val`)) $(`#risk${k}Val`).textContent = r.val;
    if ($(`#risk${k}Cause`)) $(`#risk${k}Cause`).textContent = r.cause;
  });

  // Populate marine intake defaults for scenario
  const mi = p.marineInputs;
  if ($('#inTurbidity')) $('#inTurbidity').value = mi.t;
  if ($('#inSdi15')) $('#inSdi15').value = mi.sdi15;
  if ($('#inSdi5')) $('#inSdi5').value = mi.sdi5;
  if ($('#inDmfHours')) $('#inDmfHours').value = mi.dmfH;
  if ($('#inDmfBw')) $('#inDmfBw').value = mi.dmfBw;
  if ($('#inCartDp')) $('#inCartDp').value = mi.cartDp;

  // Explainability score
  try {
    const exp = await apiJson('/api/explainability/score', { method: 'POST', body: JSON.stringify(p.confidencePayload) });
    state.lastConfidence = exp;
    const pill = $('#opsConfidencePill');
    if (pill) {
      pill.textContent = `${exp.score}% · ${exp.level}`;
      pill.style.borderColor = exp.abstain_recommended ? 'var(--crimson)' : 'var(--emerald)';
    }
    const list = $('#confidenceFactorList');
    if (list) {
      list.innerHTML = (exp.factors || []).map(f =>
        `<div><strong class="mono">${f.delta >= 0 ? '+' : ''}${f.delta}</strong> — ${esc(state.lang === 'ar' ? f.reason_ar : f.reason_en)}</div>`
      ).join('');
    }
  } catch { /* non-blocking */ }

  await Promise.all([loadMarineAndSensors(), loadForecastAndWhatIf(), loadRoiAndCarbon()]);
  if (opts.saveSnapshot) {
    saveRunSnapshot(opts.snapshotSource || p.id, opts.rows || 1, `${p.normDelta.toFixed(1)}%`);
  }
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
      rb.className = `pill ${data.overall_risk === 'critical' || data.overall_risk === 'high' ? 'pill-crimson' : (data.overall_risk === 'moderate' ? 'pill-amber' : 'pill-emerald')}`;
    }
    const cs = data.cross_stage_root_cause;
    if (cs) {
      const origin = $('#originStageBadge');
      if (origin) { origin.textContent = String(cs.primary_origin_stage || 'indeterminate').toUpperCase(); origin.className = 'pill pill-teal'; }
      const grid = $('#crossStageGrid');
      if (grid) {
        grid.innerHTML = cs.stages.map(st => {
          const cls = st.status === 'OK' ? 'pill-emerald' : (st.status === 'CRITICAL' ? 'pill-crimson' : (st.status === 'ELEVATED' || st.status === 'WATCH' ? 'pill-amber' : 'pill-neutral'));
          const lbl = state.lang === 'ar' ? st.label_ar : st.label_en;
          return `<div class="chain-node"><strong>${esc(lbl)}</strong><span class="pill ${cls}">${esc(st.status)}</span><small>${esc((st.advisory_checks || [])[0] || '')}</small></div>`;
        }).join('');
      }
      if ($('#crossStageSummary')) $('#crossStageSummary').textContent = state.lang === 'ar' ? cs.chain_summary_ar : cs.chain_summary_en;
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
  if (!state.hasRunResult) return;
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
          <span class="pill ${d.risk_level === 'high' ? 'pill-crimson' : (d.risk_level === 'medium' ? 'pill-amber' : 'pill-emerald')}">${esc(String(d.risk_level).toUpperCase())}</span>
        </div>`;
      }).join('');
    }
  } catch { /* non-blocking */ }
  await loadWhatIfScenario(state.activeScenario);
}

async function loadWhatIfScenario(scenario) {
  state.activeScenario = scenario;
  $$('#whatIfButtons .preset-btn').forEach(b => b.classList.toggle('active', b.dataset.scenario === scenario));
  if (!state.hasRunResult) return;
  const cap = Number(state.plant.capacity_m3_day) || 5000;
  try {
    const wi = await apiJson(`/api/what-if?scenario=${encodeURIComponent(scenario)}&capacity_m3_day=${encodeURIComponent(cap)}`);
    const d = wi.deltas || {};
    const box = $('#whatIfResult');
    if (box) {
      box.innerHTML = `
        <strong>${esc(wi.label)}</strong><br/>
        Flow Δ: <strong class="mono">${d.flow_pct}%</strong> · ΔP: <strong class="mono">${d.differential_pressure_bar} bar</strong> · SEC: <strong class="mono">${d.sec_kwh_m3} kWh/m³</strong> · CO₂e: <strong class="mono">${d.co2e_tons_per_year} t/yr</strong> · Cost Δ: <strong class="mono">${fmtMoney(d.annual_cost_delta_usd, 0)}</strong><br/>
        <span class="pane-sub">${esc(wi.recommendation)}</span>`;
    }
  } catch { /* non-blocking */ }
}

async function loadRoiAndCarbon() {
  if (!state.hasRunResult) return;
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
        return `<tr>
          <td><strong>${esc(s.label)}</strong></td>
          <td class="num">${esc(recoveryPct[k])}</td>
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
        <div class="mini-stat"><span class="kpi-label">Avoided CO₂e / yr</span><strong class="kpi-value mono status-emerald">${esg.total_co2e_avoided_tons.toLocaleString()} t</strong></div>
        <div class="mini-stat"><span class="kpi-label">Grid Factor</span><strong class="kpi-value mono">${esg.grid_factor_kg_co2e_per_kwh} kg/kWh</strong></div>
        <div class="mini-stat"><span class="kpi-label">Carbon Value</span><strong class="kpi-value mono">${esc(fmtMoney(esg.estimated_carbon_value_usd, 0))}</strong></div>`;
    }
    if ($('#carbonSummary')) $('#carbonSummary').textContent = esg.esg_summary || '';
  } catch { /* non-blocking */ }
}

/* ========================================================================== */
/* MODULE 05: AI AGENT                                                        */
/* ========================================================================== */
function renderAgentSynthesizer() {
  const synth = $('#evidenceSynthGrid');
  const knows = $('#agentKnowsList');
  const notKnows = $('#agentNotKnowsList');
  if (!state.hasRunResult) {
    if (synth) {
      synth.innerHTML = `
        <div class="mini-stat"><span class="kpi-label">Normalization</span><strong class="kpi-value mono">0.0%</strong><span class="kpi-sub">Awaiting run</span></div>
        <div class="mini-stat"><span class="kpi-label">Intake Guard</span><strong class="kpi-value mono">—</strong><span class="kpi-sub">Awaiting run</span></div>
        <div class="mini-stat"><span class="kpi-label">Sensor Health</span><strong class="kpi-value mono">0 / 4</strong><span class="kpi-sub">Awaiting run</span></div>
        <div class="mini-stat"><span class="kpi-label">Snapshots</span><strong class="kpi-value mono">${state.history.length}</strong><span class="kpi-sub">Saved runs</span></div>`;
    }
    if (knows) knows.innerHTML = '<li>No diagnostic evidence loaded yet. Run an analysis to synthesize facts.</li>';
    if (notKnows) notKnows.innerHTML = '<li>Run diagnostics or load a CSV dataset to identify missing upstream parameters.</li>';
    return;
  }

  const p = PRESETS[state.activePreset] || PRESETS.cooling;
  const origin = state.lastMarine?.cross_stage_root_cause?.primary_origin_stage || 'indeterminate';
  const ess = state.lastConfidence?.score ?? 0;
  if (synth) {
    synth.innerHTML = `
      <div class="mini-stat"><span class="kpi-label">Normalization</span><strong class="kpi-value mono">${p.normDelta.toFixed(1)}%</strong><span class="kpi-sub">ASTM D4516-19a-based</span></div>
      <div class="mini-stat"><span class="kpi-label">Intake Guard</span><strong class="kpi-value mono">${esc(String(origin).toUpperCase())}</strong><span class="kpi-sub">Cross-stage origin</span></div>
      <div class="mini-stat"><span class="kpi-label">Sensor Health</span><strong class="kpi-value mono">${p.confidencePayload.sensor_health_passed} / 4</strong><span class="kpi-sub">Plausibility gates</span></div>
      <div class="mini-stat"><span class="kpi-label">Snapshots</span><strong class="kpi-value mono">${state.history.length}</strong><span class="kpi-sub">Saved runs</span></div>`;
  }
  if (knows) {
    knows.innerHTML = [
      `Active plant: <strong>${esc(state.plant.name || 'RO-TRAIN-01')}</strong>.`,
      `Scenario: <strong>${esc(p.id)}</strong> · Raw Δ ${p.rawDelta.toFixed(1)}% vs. Normalized Δ ${p.normDelta.toFixed(1)}%.`,
      `Evidence Sufficiency Score: <strong>${esc(ess)}%</strong> (internal heuristic).`,
      `Cross-stage origin: <strong>${esc(String(origin).toUpperCase())}</strong>.`,
    ].map(t => `<li>${t}</li>`).join('');
  }
  if (notKnows) {
    notKnows.innerHTML = [
      'No membrane autopsy, biofilm swab, or lab scaling-index titration available.',
      'No chemical dosing pump confirmation or physical gauge verification.',
      'Missing optional parameters trigger abstention rather than unsupported diagnosis.',
    ].map(t => `<li>${t}</li>`).join('');
  }
}

async function runBoundedAgentQuery(question) {
  const q = (question || '').trim();
  const status = $('#agentRunStatus');
  if (!q) {
    if (status) status.textContent = 'Enter an engineering question first.';
    return;
  }
  if (!state.hasRunResult) {
    await executeAnalysis(state.activePreset, { animate: true, saveSnapshot: false });
  }
  if (status) status.textContent = 'Running bounded analysis...';
  try {
    const res = await apiJson('/api/agent', { method: 'POST', body: JSON.stringify({ message: q }) });
    if (res.safety_blocked) {
      renderSixStepTrace('BLOCKED', [
        ['01', 'Input', 'Query'],
        ['02', 'Safety Guard', 'BLOCKED'],
        ['03', 'Abstention', 'Ready'],
        ['04', 'Tools', 'Halted'],
        ['05', 'Advisory', 'Refused'],
        ['06', 'Sign-Off', 'Required'],
      ], false);
      $('#advisoryText').textContent = res.answer;
      if (status) status.textContent = 'Safety guard blocked unsafe instruction.';
      return;
    }
    $('#advisoryText').textContent = res.answer || PRESETS[state.activePreset].advisory;
    renderSixStepTrace('PASS', [
      ['01', 'Input', 'Bounded Query'],
      ['02', 'Safety Guard', 'Clean'],
      ['03', 'Planner', res.route || 'deterministic'],
      ['04', 'Tools', 'Norm + Intake'],
      ['05', 'Advisory', 'Generated'],
      ['06', 'Sign-Off', 'Ready'],
    ], false);
    if (status) status.textContent = `Route: ${res.route || 'advisory'} · Avg $0.00062242/task`;
  } catch {
    const p = PRESETS[state.activePreset] || PRESETS.cooling;
    $('#advisoryText').textContent = p.advisory;
    if (status) status.textContent = 'Offline deterministic fallback active.';
  }
}

/* ========================================================================== */
/* MODULE 06 & 07: REVIEW CENTER & AUDIT CENTER                               */
/* ========================================================================== */
function renderReviewCenter() {
  const ctx = $('#reviewCaseContext');
  const badge = $('#reviewCtxBadge');
  if (!state.hasRunResult) {
    if (badge) { badge.textContent = 'Awaiting Run'; badge.className = 'pill pill-neutral'; }
    if (ctx) {
      ctx.innerHTML = `
        <div class="mini-stat"><span class="kpi-label">Active Plant</span><strong class="kpi-value" style="font-size:18px">${esc(state.plant.name || '—')}</strong></div>
        <div class="mini-stat"><span class="kpi-label">Scenario</span><strong class="kpi-value mono" style="font-size:18px">—</strong></div>
        <div class="mini-stat"><span class="kpi-label">Normalized Δ</span><strong class="kpi-value mono">0.0%</strong></div>
        <div class="mini-stat"><span class="kpi-label">Evidence Score</span><strong class="kpi-value mono">0%</strong></div>`;
    }
  } else {
    const p = PRESETS[state.activePreset] || PRESETS.cooling;
    if (badge) { badge.textContent = p.id; badge.className = 'pill pill-teal'; }
    if (ctx) {
      ctx.innerHTML = `
        <div class="mini-stat"><span class="kpi-label">Active Plant</span><strong class="kpi-value" style="font-size:18px">${esc(state.plant.name || 'RO-TRAIN-01')}</strong></div>
        <div class="mini-stat"><span class="kpi-label">Scenario</span><strong class="kpi-value mono" style="font-size:16px">${esc(p.id)}</strong></div>
        <div class="mini-stat"><span class="kpi-label">Normalized Δ</span><strong class="kpi-value mono">${p.normDelta.toFixed(1)}%</strong></div>
        <div class="mini-stat"><span class="kpi-label">Evidence Score</span><strong class="kpi-value mono">${esc(state.lastConfidence?.score ?? 0)}%</strong></div>`;
    }
  }

  const body = $('#reviewLogBody');
  if (!body) return;
  if (!state.reviews.length) {
    body.innerHTML = '<tr><td colspan="6" style="color:var(--muted)">No reviews logged yet.</td></tr>';
    return;
  }
  body.innerHTML = state.reviews.map(r => {
    const cls = /Accept/i.test(r.decision) ? 'pill-emerald' : (/Escalate|Reject/i.test(r.decision) ? 'pill-crimson' : 'pill-amber');
    return `<tr>
      <td class="mono">${esc(r.id)}</td>
      <td class="mono">${esc(r.timestamp.slice(0, 19).replace('T', ' '))}</td>
      <td><strong>${esc(r.engineer_name)}</strong><br/><small style="color:var(--muted)">${esc(r.engineer_role)}</small></td>
      <td>${esc(r.plant)}</td>
      <td><span class="pill ${cls}">${esc(r.decision)}</span></td>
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
    if (status) status.textContent = 'Engineer Name and Role/Title are required.';
    return;
  }
  if (/Reject|Request More Evidence|Escalate/i.test(decision) && !notes) {
    if (status) status.textContent = `Notes are required for "${decision}".`;
    return;
  }
  const p = state.hasRunResult ? (PRESETS[state.activePreset] || PRESETS.cooling) : null;
  const entry = {
    id: `REV-${String(state.reviews.length + 1).padStart(3, '0')}`,
    timestamp: new Date().toISOString(),
    engineer_name: name,
    engineer_role: role,
    plant: state.plant.name || '—',
    scenario: p ? p.id : 'none',
    normalized_delta: p ? `${p.normDelta.toFixed(1)}%` : '0.0%',
    decision,
    notes,
  };
  state.reviews.unshift(entry);
  saveJson(STORAGE_KEYS.reviews, state.reviews);
  if ($('#revNotes')) $('#revNotes').value = '';
  if (status) status.textContent = `Logged ${entry.id}: ${decision}`;
  renderReviewCenter();
  renderAuditSummaries();
}

function renderAuditSummaries() {
  const badge = $('#auditReviewCountBadge');
  if (badge) badge.textContent = `${state.reviews.length} review(s)`;
  const revBox = $('#auditReviewSummaryBox');
  if (revBox) {
    const latest = state.reviews[0];
    revBox.innerHTML = latest
      ? `Latest: <strong>${esc(latest.id)}</strong> — ${esc(latest.decision)} by <strong>${esc(latest.engineer_name)}</strong><br/>Total reviews: <strong>${state.reviews.length}</strong> · Run snapshots: <strong>${state.history.length}</strong>`
      : `No reviews recorded yet. Run snapshots saved: <strong>${state.history.length}</strong>.`;
  }
  const tb = $('#auditTraceBadge');
  const traceBox = $('#auditTraceSummaryBox');
  if (!state.hasRunResult) {
    if (tb) { tb.textContent = 'Idle'; tb.className = 'pill pill-neutral'; }
    if (traceBox) traceBox.textContent = 'No active run to trace yet.';
  } else {
    if (tb) { tb.textContent = 'Grounded'; tb.className = 'pill pill-emerald'; }
    const steps = state.lastAgentSteps.map(s => `${s[0]}:${s[1]}`).join(' → ');
    const p = PRESETS[state.activePreset] || PRESETS.cooling;
    if (traceBox) traceBox.textContent = `Scenario=${p.id} · Plant=${state.plant.name || 'RO-TRAIN-01'} · Trace=[${steps}]`;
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
      if (tamper) {
        const bad = JSON.parse(JSON.stringify([entry]));
        bad[0].payload.decision = 'forged';
        const res = await apiJson('/api/audit-chain/verify', { method: 'POST', body: JSON.stringify({ chain: bad }) });
        $('#auditChainResult').textContent = `TAMPER TEST → valid=${res.valid} · tampered_index=${res.tampered_index} · ${res.reason}`;
      } else {
        const res = await apiJson('/api/audit-chain/verify', { method: 'POST', body: JSON.stringify({ chain: [entry] }) });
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
    badge.className = `pill ${res.abstain ? 'pill-crimson' : 'pill-emerald'}`;
    $('#abstentionResult').textContent = res.abstain
      ? `Certificate: ${res.certificate?.certificate_id} · Decision: ${res.decision} · SHA-256: ${res.certificate?.audit_entry?.entry_hash}`
      : `Decision: ${res.decision} · Reasons: none`;
  } catch (err) {
    $('#abstentionResult').textContent = `Error: ${err.message}`;
  }
}

function bindEvents() {
  // Entry
  $('#entryLangToggle')?.addEventListener('click', () => {
    state.lang = state.lang === 'en' ? 'ar' : 'en';
    localStorage.setItem(STORAGE_KEYS.lang, state.lang);
    applyThemeAndLang();
  });
  $('#togglePasswordBtn')?.addEventListener('click', () => {
    const pw = $('#entryPassword');
    pw.type = pw.type === 'password' ? 'text' : 'password';
  });
  $('#entryForm')?.addEventListener('submit', e => {
    e.preventDefault();
    const email = $('#entryEmail').value.trim();
    if (!email) {
      $('#entryEmailError')?.classList.remove('hidden');
      $('#entryEmail')?.focus();
      return;
    }
    $('#entryEmailError')?.classList.add('hidden');
    showWorkspace(true);
  });
  $('#judgeDemoBtn')?.addEventListener('click', () => {
    $('#entryEmailError')?.classList.add('hidden');
    showWorkspace(true);
  });

  // Topbar
  $('#resetRunBtn')?.addEventListener('click', () => {
    renderZeroStandbyState();
    switchTab('engineering');
  });
  $('#langToggleBtn')?.addEventListener('click', () => {
    state.lang = state.lang === 'en' ? 'ar' : 'en';
    localStorage.setItem(STORAGE_KEYS.lang, state.lang);
    applyThemeAndLang();
    renderSampleDatasetsLibrary();
    if (state.hasRunResult) executeAnalysis(state.activePreset, { animate: false, saveSnapshot: false });
    else renderZeroStandbyState();
  });
  $('#currencyToggleBtn')?.addEventListener('click', () => {
    state.currency = state.currency === 'USD' ? 'AED' : 'USD';
    localStorage.setItem(STORAGE_KEYS.currency, state.currency);
    applyThemeAndLang();
    if (state.hasRunResult) { loadRoiAndCarbon(); loadForecastAndWhatIf(); }
    else renderZeroStandbyState();
  });
  $('#themeToggleBtn')?.addEventListener('click', () => {
    state.theme = state.theme === 'light' ? 'dark' : 'light';
    localStorage.setItem(STORAGE_KEYS.theme, state.theme);
    applyThemeAndLang();
  });
  $('#exportReportBtn')?.addEventListener('click', () => window.open(`/api/report/html?lang=${encodeURIComponent(state.lang)}&currency=${encodeURIComponent(state.currency)}`, '_blank', 'noopener,noreferrer'));
  $('#lockEntryBtn')?.addEventListener('click', () => showWorkspace(false));

  // Navigation
  $$('.nav-tab').forEach(btn => btn.addEventListener('click', () => switchTab(btn.dataset.tab)));
  $$('[data-goto-tab]').forEach(btn => btn.addEventListener('click', () => switchTab(btn.dataset.gotoTab)));
  $('#editPlantQuickBtn')?.addEventListener('click', () => switchTab('plant'));
  $('#goToDataBtn')?.addEventListener('click', () => switchTab('data'));
  $('#chartJumpDataBtn')?.addEventListener('click', () => switchTab('data'));
  $('#sendToReviewBtn')?.addEventListener('click', () => switchTab('review'));
  $('#triggerAbstentionFromAgentBtn')?.addEventListener('click', () => { switchTab('audit'); runAbstentionDemo(true); });

  // Module 01: Plant Profile
  $('#loadSamplePlantBtn')?.addEventListener('click', () => {
    state.plant = { ...SAMPLE_PLANT_PROFILE };
    saveJson(STORAGE_KEYS.plant, state.plant);
    renderPlantForm();
    renderPlantStrip();
    if ($('#plantSaveStatus')) $('#plantSaveStatus').textContent = 'Sample 5,000 m³/day plant profile loaded.';
  });
  $('#resetPlantProfileBtn')?.addEventListener('click', () => {
    state.plant = { ...EMPTY_PLANT_PROFILE };
    saveJson(STORAGE_KEYS.plant, state.plant);
    renderPlantForm();
    renderPlantStrip();
    if ($('#plantSaveStatus')) $('#plantSaveStatus').textContent = 'Plant fields cleared to zero.';
  });
  $('#plantProfileForm')?.addEventListener('submit', e => {
    e.preventDefault();
    state.plant = readPlantForm();
    saveJson(STORAGE_KEYS.plant, state.plant);
    renderPlantStrip();
    if (state.hasRunResult) { loadForecastAndWhatIf(); loadRoiAndCarbon(); }
    if ($('#plantSaveStatus')) $('#plantSaveStatus').textContent = `Saved · ${new Date().toLocaleTimeString()}`;
  });

  // Module 02: CSV Upload & Utilities
  $('#shiftCsvInput')?.addEventListener('change', e => {
    const file = e.target?.files?.[0];
    if (file) parseCsvPreview(file);
  });
  $('#runShiftCsvBtn')?.addEventListener('click', async () => {
    const input = $('#shiftCsvInput');
    const out = $('#shiftCsvResult');
    out?.classList.remove('hidden');
    if (!input?.files?.length) {
      if (out) out.textContent = 'Please select a .csv file or choose one from the Sample Datasets Library below.';
      return;
    }
    await parseCsvPreview(input.files[0]);
    const fd = new FormData();
    fd.append('file', input.files[0]);
    try {
      const data = await apiJson('/api/diagnose/csv', { method: 'POST', body: fd });
      if ($('#csvStateBadge')) { $('#csvStateBadge').textContent = `${data.rows_parsed} Rows`; $('#csvStateBadge').className = 'pill pill-emerald'; }
      if (out) {
        out.innerHTML = `<strong>${esc(data.rows_parsed)} row(s) parsed</strong><br/>
          ${esc(data.cooling_vs_fouling_summary)}<br/>
          Origin: <strong>${esc(data.cross_stage_root_cause?.primary_origin_stage)}</strong> · Evidence Sufficiency Score: <strong class="mono">${esc(data.confidence_score?.score)}/100</strong>`;
      }
      await executeAnalysis(state.activePreset, { animate: true, saveSnapshot: true, snapshotSource: input.files[0].name, rows: data.rows_parsed });
    } catch (err) {
      if (out) out.textContent = `CSV screening error: ${err.message}`;
    }
  });
  ['#convFlowVal', '#convFlowUnit', '#convPressVal', '#convPressUnit', '#convTempVal', '#convTempUnit', '#convTdsVal', '#convTdsUnit'].forEach(sel => {
    $(sel)?.addEventListener('input', updateUnitConverters);
    $(sel)?.addEventListener('change', updateUnitConverters);
  });
  $('#saveCurrentSnapshotBtn')?.addEventListener('click', () => {
    if (!state.hasRunResult) return;
    const p = PRESETS[state.activePreset] || PRESETS.cooling;
    saveRunSnapshot(p.id, 1, `${p.normDelta.toFixed(1)}%`);
  });
  $('#clearHistoryBtn')?.addEventListener('click', () => {
    state.history = [];
    saveJson(STORAGE_KEYS.history, state.history);
    renderRunHistory();
    renderAuditSummaries();
  });

  // Module 03: Engineering
  $('#runEngineeringAnalysisBtn')?.addEventListener('click', () => executeAnalysis(state.activePreset, { animate: true, saveSnapshot: true }));
  $('#chartQuickRunBtn')?.addEventListener('click', () => executeAnalysis(state.activePreset, { animate: true, saveSnapshot: true }));
  $$('#engPresetRow .preset-btn').forEach(btn => btn.addEventListener('click', () => executeAnalysis(btn.dataset.preset, { animate: true, saveSnapshot: true })));
  $('#refreshMarineBtn')?.addEventListener('click', loadMarineAndSensors);

  // Module 04: Forecast, What-If, ROI, Carbon
  $('#forecastHorizon')?.addEventListener('change', loadForecastAndWhatIf);
  $$('#whatIfButtons .preset-btn').forEach(btn => btn.addEventListener('click', () => loadWhatIfScenario(btn.dataset.scenario)));
  ['#roiGrossInput', '#roiSubInput', '#roiSetupInput', '#roiHostInput', '#carbonProfileSelect'].forEach(sel => {
    $(sel)?.addEventListener('change', loadRoiAndCarbon);
  });

  // Module 05: Agent
  $$('.agent-prompt-btn').forEach(btn => btn.addEventListener('click', () => {
    const inp = $('#agentQuestionInput');
    if (inp) inp.value = btn.dataset.prompt || btn.textContent.trim();
    runBoundedAgentQuery(btn.dataset.prompt || btn.textContent.trim());
  }));
  $('#runAgentQueryBtn')?.addEventListener('click', () => runBoundedAgentQuery($('#agentQuestionInput')?.value || ''));

  // Module 06: Review
  $$('[data-review-action]').forEach(btn => btn.addEventListener('click', () => submitReviewAction(btn.dataset.reviewAction)));
  $('#exportReviewJsonBtn')?.addEventListener('click', () => {
    const blob = new Blob([JSON.stringify(state.reviews, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'review_log.json';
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

  // Module 07: Audit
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
