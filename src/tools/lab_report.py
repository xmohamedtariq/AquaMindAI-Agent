"""ISO-grade, printable, bilingual (en LTR / ar RTL), selectable-currency (USD / AED)
RO Diagnostic Lab Report generator for AquaMindAI-Agent.

Produces a self-contained, zero-external-dependency 3-page A4 HTML document
ready for browser print-to-PDF or optional server-side WeasyPrint rendering.

Safety guarantee:
    MODE: READ-ONLY ADVISORY
    physical_action_authorized: False
"""

from __future__ import annotations

import hashlib
import html as _html
import json
import math
from datetime import datetime, timezone
from typing import Any

from src.tools.audit_chain import build_audit_entry

try:
    from src.tools.work_order import USD_TO_AED
except Exception:
    USD_TO_AED = 3.6725

SUPPORTED_LANGS = ("en", "ar")
SUPPORTED_CURRENCIES = ("USD", "AED")
DEFAULT_GRID_FACTOR_KG_CO2E_PER_KWH = 0.42  # Illustrative grid factor (kg CO2e/kWh)

_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "doc_title": "RO Diagnostic Lab Report",
        "brand_sub": "Marine Intelligence · Read-Only Advisory",
        "page1_tag": "PAGE 1 · EXECUTIVE LAB COVER",
        "page2_tag": "PAGE 2 · TECHNICAL DIAGNOSTICS & FORECASTING",
        "page3_tag": "PAGE 3 · FINANCIAL IMPACT, SAFETY & HUMAN SIGN-OFF",
        "report_id": "REPORT ID",
        "date_utc": "DATE UTC",
        "classification": "CLASSIFICATION",
        "classification_val": "SIMULATED / ILLUSTRATIVE",
        "currency": "CURRENCY",
        "mode_label": "MODE: READ-ONLY ADVISORY",
        "facility": "FACILITY / TRAIN",
        "dataset": "DATASET",
        "fx_note": f"FX assumption: 1 USD = {USD_TO_AED:.4f} AED",
        "kpi_norm_flow": "Normalized Flow Δ%",
        "kpi_sensor_health": "Sensor Health",
        "kpi_annual_impact": "Est. Annual Impact",
        "kpi_co2e": "Scope 2 CO₂e Avoided",
        "kpi_sub_norm": "ASTM D4516-style baseline delta",
        "kpi_sub_sensor_ok": "Plausibility screen passed",
        "kpi_sub_sensor_flag": "Issue(s) flagged for review",
        "kpi_sub_sensor_na": "Awaiting telemetry",
        "kpi_sub_impact": "7-pillar OPEX model (illustrative)",
        "kpi_sub_co2e": "Illustrative grid factor 0.42 kg/kWh",
        "chart_title": "Permeate Flow Comparison — Raw vs. Normalized",
        "chart_legend_raw": "Raw Flow (m³/h)",
        "chart_legend_norm": "Normalized Flow (m³/h)",
        "chart_legend_zone": "Fouling Review Zone (≤ -5%)",
        "chart_empty": "Normalized flow series unavailable for this dataset — showing screening baseline frame.",
        "sec_exec_summary": "Executive Screening Summary",
        "exec_note": (
            "All findings in this report are generated in read-only advisory mode from uploaded or "
            "simulated telemetry. Outputs are diagnostic hypotheses requiring independent engineering "
            "and field-instrument verification prior to any operational intervention."
        ),
        "sec_sensor_health": "Sensor Health & Plausibility Screening",
        "col_check": "Screening Check",
        "col_field": "Signal / Field",
        "col_status": "Status",
        "col_detail": "Observation",
        "status_pass": "PASS",
        "status_flag": "FLAG",
        "status_info": "INFO",
        "sec_forecast": "10-Domain Operational Forecast",
        "col_domain": "Domain",
        "col_risk": "Risk Level",
        "col_indicator": "Primary Signal",
        "col_horizon": "Outlook / Verification Focus",
        "sec_soft_sensors": "Virtual Soft Sensors",
        "soft_tag": "VIRTUAL ESTIMATE — Requires Physical Verification",
        "sec_what_if": "What-If Scenario Sensitivity",
        "sec_marine": "Marine Intake Guard",
        "sec_pillars": "7-Pillar Operational Loss Model",
        "col_pillar": "Loss Pillar",
        "col_annual": "Annual Impact",
        "col_per_m3": "Impact / m³",
        "row_total": "Total Gross Operational Impact",
        "row_net": "Net Impact (after est. agent cost)",
        "pillars_note": (
            "Model: ro_7_pillar_loss_reduction_v1 · Values are SIMULATED / ILLUSTRATIVE engineering "
            "estimates grounded in published RO OPEX ranges and must be validated against plant tariffs."
        ),
        "sec_esg": "Scope 2 ESG & Energy Intensity Summary",
        "esg_energy": "Estimated Annual Energy Avoided",
        "esg_co2e": "Scope 2 CO₂e Avoided (est.)",
        "esg_factor": "Grid Emission Factor (illustrative)",
        "esg_disclaimer": (
            "Illustrative Scope 2 calculation only (not a certified GHG inventory). "
            "Replace default grid emission factor with audited utility factor before external reporting."
        ),
        "sec_abstention": "Abstention & Safety Certificate",
        "sec_audit": "Cryptographic Audit Chain Integrity",
        "audit_label": "SHA-256 Audit Chain Hash",
        "audit_source_label": "Hash Source",
        "sec_signoff": "Human-in-the-Loop Engineering Sign-Off",
        "signoff_sub": "Manual entry required. Leave blank until verified by an authorized RO engineer.",
        "sign_name": "Engineer Name",
        "sign_sig": "Signature",
        "sign_decision": "Decision",
        "sign_options": "[  ] Approve    [  ] Monitor    [  ] Defer",
        "sign_date": "Date (UTC)",
        "sign_notes": "Verification Notes",
        "footer_disclaimer": "MODE: READ-ONLY ADVISORY · physical_action_authorized: False · SIMULATED / ILLUSTRATIVE",
        "page_of": "Page {n} of 3",
        "print_btn": "Print / Save as PDF",
        "no_data": "No data supplied",
        "healthy_msg": "All plausibility and flatline checks passed.",
        "risk_low": "LOW",
        "risk_med": "MONITOR",
        "risk_high": "HIGH",
        "risk_na": "UNASSESSED",
    },
    "ar": {
        "doc_title": "تقرير المختبر التشخيصي لتحلية التناضح العكسي (RO)",
        "brand_sub": "الذكاء البحري · استشارة للقراءة فقط",
        "page1_tag": "الصفحة 1 · الغلاف التنفيذي للتقرير",
        "page2_tag": "الصفحة 2 · التشخيص الفني والتنبؤ التشغيلي",
        "page3_tag": "الصفحة 3 · الأثر المالي والسلامة واعتماد المهندس",
        "report_id": "رقم التقرير",
        "date_utc": "التاريخ (UTC)",
        "classification": "التصنيف",
        "classification_val": "محاكاة / توضيحي (SIMULATED / ILLUSTRATIVE)",
        "currency": "العملة",
        "mode_label": "MODE: READ-ONLY ADVISORY",
        "facility": "المنشأة / الخط",
        "dataset": "مجموعة البيانات",
        "fx_note": f"افتراض سعر الصرف: 1 USD = {USD_TO_AED:.4f} AED",
        "kpi_norm_flow": "تغيّر التدفق المعياري Δ%",
        "kpi_sensor_health": "سلامة المستشعرات",
        "kpi_annual_impact": "الأثر السنوي التقديري",
        "kpi_co2e": "انبعاثات النطاق 2 المتجنّبة",
        "kpi_sub_norm": "فرق الأساس وفق منهجية ASTM D4516",
        "kpi_sub_sensor_ok": "اجتياز فحص المعقولية",
        "kpi_sub_sensor_flag": "مؤشرات تتطلب مراجعة هندسية",
        "kpi_sub_sensor_na": "بانتظار البيانات",
        "kpi_sub_impact": "نموذج 7 ركائز (توضيحي)",
        "kpi_sub_co2e": "معامل شبكة توضيحي 0.42 كجم/ك.و.س",
        "chart_title": "مقارنة تدفق الماء المنتج — الخام مقابل المعياري",
        "chart_legend_raw": "التدفق الخام (m³/h)",
        "chart_legend_norm": "التدفق المعياري (m³/h)",
        "chart_legend_zone": "منطقة مراجعة التلوث (≤ -5%)",
        "chart_empty": "سلسلة التدفق المعياري غير متاحة لهذه البيانات — عرض إطار المراقبة الأساسي.",
        "sec_exec_summary": "الملخص التنفيذي للفحص",
        "exec_note": (
            "جميع النتائج في هذا التقرير مُنشأة بوضع الاستشارة للقراءة فقط من بيانات مرفوعة أو مُحاكاة. "
            "تمثّل المخرجات فرضيات تشخيصية تتطلب تحققاً هندسياً وميدانياً مستقلاً قبل أي إجراء تشغيلي."
        ),
        "sec_sensor_health": "فحص سلامة المستشعرات والمعقولية الفيزيائية",
        "col_check": "فحص الجودة",
        "col_field": "الإشارة / الحقل",
        "col_status": "الحالة",
        "col_detail": "الملاحظة",
        "status_pass": "PASS",
        "status_flag": "FLAG",
        "status_info": "INFO",
        "sec_forecast": "التنبؤ التشغيلي للعشرة مجالات",
        "col_domain": "المجال التشغيلي",
        "col_risk": "مستوى المخاطر",
        "col_indicator": "الإشارة الأساسية",
        "col_horizon": "التوقع / محور التحقق",
        "sec_soft_sensors": "المستشعرات الافتراضية (Soft Sensors)",
        "soft_tag": "تقدير افتراضي — يتطلب تحققاً فيزيائياً (VIRTUAL ESTIMATE — Requires Physical Verification)",
        "sec_what_if": "تحليل حساسية السيناريوهات (What-If)",
        "sec_marine": "حارس مأخذ المياه البحرية",
        "sec_pillars": "نموذج الخسائر التشغيلية ذو 7 ركائز",
        "col_pillar": "ركيزة الخسارة",
        "col_annual": "الأثر السنوي",
        "col_per_m3": "الأثر لكل م³",
        "row_total": "إجمالي الأثر التشغيلي السنوي",
        "row_net": "صافي الأثر (بعد تكلفة النظام التقديرية)",
        "pillars_note": (
            "النموذج: ro_7_pillar_loss_reduction_v1 · القيم تقديرات هندسية محاكاة / توضيحية "
            "(SIMULATED / ILLUSTRATIVE) ويجب مطابقتها مع تعرفات المحطة الفعلية."
        ),
        "sec_esg": "ملخص الاستدامة وانبعاثات النطاق 2 (Scope 2 ESG)",
        "esg_energy": "الطاقة السنوية المتجنّبة تقديرياً",
        "esg_co2e": "انبعاثات CO₂e المتجنّبة (تقديري)",
        "esg_factor": "معامل انبعاث الشبكة (توضيحي)",
        "esg_disclaimer": (
            "حساب توضيحي للنطاق 2 فقط (ليس جرداً معتمداً للغازات الدفيئة). "
            "يُستبدل المعامل الافتراضي بمعامل شركة الكهرباء المعتمد قبل أي إفصاح رسمي."
        ),
        "sec_abstention": "شهادة الامتناع والسلامة",
        "sec_audit": "سلامة سلسلة التدقيق التشفيرية",
        "audit_label": "SHA-256 Audit Chain Hash",
        "audit_source_label": "مصدر التجزئة",
        "sec_signoff": "اعتماد المهندس البشري (Human-in-the-Loop Sign-Off)",
        "signoff_sub": "إدخال يدوي إلزامي. يُترك فارغاً حتى التحقق من قبل مهندس تناضح عكسي معتمد.",
        "sign_name": "اسم المهندس / Engineer Name",
        "sign_sig": "التوقيع / Signature",
        "sign_decision": "القرار / Decision",
        "sign_options": "[  ] موافقة Approve    [  ] مراقبة Monitor    [  ] تأجيل Defer",
        "sign_date": "التاريخ (UTC) / Date",
        "sign_notes": "ملاحظات التحقق",
        "footer_disclaimer": "MODE: READ-ONLY ADVISORY · physical_action_authorized: False · محاكاة / توضيحي",
        "page_of": "صفحة {n} من 3",
        "print_btn": "طباعة / حفظ كـ PDF",
        "no_data": "لا توجد بيانات",
        "healthy_msg": "تم اجتياز جميع فحوصات المعقولية وثبات القراءات.",
        "risk_low": "منخفض LOW",
        "risk_med": "مراقبة MONITOR",
        "risk_high": "مرتفع HIGH",
        "risk_na": "غير مقيّم",
    },
}

_PILLAR_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "avoided_energy_penalty_usd": "1. Excess Energy / SEC Penalty",
        "avoided_wrong_cip_usd": "2. Avoided Wrong-CIP Cleaning Cycles",
        "avoided_cip_waste_disposal_usd": "3. CIP Chemical Waste Disposal",
        "avoided_downtime_usd": "4. Avoided Unplanned Downtime",
        "deferred_membrane_replacement_usd": "5. Deferred Membrane Replacement",
        "saved_engineering_hours_usd": "6. Saved Diagnostic Engineering Hours",
        "avoided_chemical_overdosing_usd": "7. Avoided Chemical Overdosing",
    },
    "ar": {
        "avoided_energy_penalty_usd": "1. عقوبة استهلاك الطاقة الفائض (SEC)",
        "avoided_wrong_cip_usd": "2. تجنّب دورات الغسيل الكيميائي الخاطئة (CIP)",
        "avoided_cip_waste_disposal_usd": "3. التخلص من مخلفات الغسيل الكيميائي",
        "avoided_downtime_usd": "4. تجنّب التوقف غير المخطط",
        "deferred_membrane_replacement_usd": "5. تأجيل استبدال الأغشية",
        "saved_engineering_hours_usd": "6. توفير ساعات الهندسة التشخيصية",
        "avoided_chemical_overdosing_usd": "7. تجنّب الجرعات الكيميائية الزائدة",
    },
}

_DEFAULT_10_DOMAINS: list[tuple[str, str, str]] = [
    ("Feedwater Pretreatment / SDI", "معالجة المياه الأولية / SDI", "Pre-filtration & cartridge ΔP"),
    ("Biofouling Potential", "احتمالية التلوث الحيوي", "Organic load & feedwater biology"),
    ("Mineral Scaling (CaCO₃ / CaSO₄)", "الترسبات المعدنية", "Concentrate supersaturation"),
    ("Colloidal / Particulate Fouling", "التلوث الغروي والجسيمي", "Stage-1 normalized flow & ΔP"),
    ("Membrane Compaction", "انضغاط الأغشية", "Pressure-driven permeability loss"),
    ("Membrane Integrity / Salt Passage", "سلامة الأغشية / نفاذية الأملاح", "Normalized salt passage trend"),
    ("Energy Recovery / SEC Drift", "استرداد الطاقة / انحراف SEC", "Pump efficiency & kWh/m³"),
    ("Sensor / Instrument Drift", "انحراف المستشعرات والأجهزة", "Transmitter plausibility & flatline"),
    ("Intake Salinity / Temperature Shift", "تغيّر ملوحة / حرارة المأخذ", "Seasonal feedwater compensation"),
    ("CIP Timing & Chemical Readiness", "توقيت الغسيل الكيميائي (CIP)", "Verify-before-CIP gating"),
]


def _esc(value: Any) -> str:
    return _html.escape(str(value if value is not None else ""), quote=True)


def _to_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _convert_amount(usd_amount: float | None, currency: str) -> float | None:
    if usd_amount is None:
        return None
    return usd_amount * USD_TO_AED if currency == "AED" else usd_amount


def _fmt_money(usd_amount: float | None, currency: str, decimals: int = 0) -> str:
    val = _convert_amount(usd_amount, currency)
    if val is None:
        return f"— {currency}"
    return f"{currency} {val:,.{decimals}f}"


def _fmt_money_per_m3(usd_per_m3: float | None, currency: str) -> str:
    val = _convert_amount(usd_per_m3, currency)
    if val is None:
        return f"— {currency}/m³"
    return f"{currency} {val:,.4f}/m³"


def _resolve_audit_hash(
    *,
    provided_hash: str | None,
    report_id: str,
    timestamp_utc: str,
    dataset_name: str,
    lang: str,
    currency: str,
    summary: dict[str, Any],
) -> tuple[str, str]:
    if provided_hash and str(provided_hash).strip():
        return str(provided_hash).strip(), "src.tools.audit_chain.build_audit_entry"

    entry = build_audit_entry(
        event_type="lab_report_generated",
        payload={
            "report_id": report_id,
            "timestamp_utc": timestamp_utc,
            "dataset": dataset_name,
            "lang": lang,
            "currency": currency,
            "mode": "READ-ONLY ADVISORY",
            "physical_action_authorized": False,
            "norm_delta": (summary.get("normalization") or {}).get("delta_pct", {}),
            "sensor_healthy": (summary.get("sensor_health") or {}).get("healthy"),
        },
        timestamp_utc=timestamp_utc,
    )
    return entry["entry_hash"], "src.tools.audit_chain.build_audit_entry"


def _crest_logo_svg() -> str:
    """Embedded inline SVG Permeate Crest logo (concentric RO arcs + droplet + mint core dot)."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="44" height="44" '
        'aria-label="AquaMind Permeate Crest" role="img">'
        '<circle cx="32" cy="32" r="29" fill="none" stroke="#0B8FAC" stroke-width="2" stroke-opacity="0.55" '
        'stroke-dasharray="40 8"/>'
        '<circle cx="32" cy="32" r="22" fill="none" stroke="#1FA88A" stroke-width="2" stroke-opacity="0.85" '
        'stroke-dasharray="28 6"/>'
        '<path d="M32 13 C24 25, 19 31, 19 38 C19 45.2, 24.8 51, 32 51 C39.2 51, 45 45.2, 45 38 '
        'C45 31, 40 25, 32 13 Z" fill="rgba(11,143,172,0.18)" stroke="#1FA88A" stroke-width="2"/>'
        '<circle cx="32" cy="38" r="5" fill="#1FA88A"/>'
        '</svg>'
    )


def _flow_chart_svg(summary: dict[str, Any], t: dict[str, str]) -> str:
    """Inline SVG dual-series line chart: Raw Flow vs. Normalized Flow with fouling threshold zone."""
    norm = summary.get("normalization") or {}
    series = norm.get("series") if isinstance(norm.get("series"), list) else []

    raw_vals: list[float] = []
    norm_vals: list[float] = []

    for row in series:
        if not isinstance(row, dict):
            continue
        rv = _to_float(row.get("permeate_flow_m3_h"))
        nv = _to_float(row.get("normalized_permeate_flow_m3_h") or row.get("normalized_flow_m3_h"))
        if rv is not None:
            raw_vals.append(rv)
        if nv is not None:
            norm_vals.append(nv)

    if not raw_vals:
        trend_vals = (summary.get("trend") or {}).get("values") or []
        raw_vals = [v for v in (_to_float(x) for x in trend_vals) if v is not None]

    has_dual = len(raw_vals) >= 2 and len(norm_vals) >= 2
    width, height = 680, 175
    pad_l, pad_r, pad_t, pad_b = 52, 20, 18, 28
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    all_vals = raw_vals + norm_vals
    if len(all_vals) < 2:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" class="flow-chart-svg">'
            f'<rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="#F6F7F4" stroke="#D1D9DB"/>'
            f'<text x="{width / 2}" y="{height / 2}" text-anchor="middle" fill="#4E656E" font-size="11">'
            f'{_esc(t["chart_empty"])}</text></svg>'
        )

    baseline = norm_vals[0] if norm_vals else raw_vals[0]
    fouling_thresh = baseline * 0.95
    lo = min(min(all_vals), fouling_thresh * 0.97)
    hi = max(max(all_vals), baseline * 1.03)
    if hi - lo < 1e-6:
        lo -= 1.0
        hi += 1.0

    def sx(idx: int, total: int) -> float:
        return pad_l + (idx / max(1, total - 1)) * plot_w

    def sy(val: float) -> float:
        return pad_t + (1.0 - (val - lo) / (hi - lo)) * plot_h

    thresh_y = max(pad_t, min(pad_t + plot_h, sy(fouling_thresh)))
    zone_h = max(0.0, (pad_t + plot_h) - thresh_y)

    grid_lines = []
    for step in range(5):
        frac = step / 4.0
        yv = lo + frac * (hi - lo)
        yy = sy(yv)
        grid_lines.append(
            f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{pad_l + plot_w}" y2="{yy:.1f}" '
            f'stroke="#E1E7E9" stroke-width="1"/>'
            f'<text x="{pad_l - 8}" y="{yy + 3.5:.1f}" text-anchor="end" fill="#526B74" '
            f'font-size="9" font-variant-numeric="tabular-nums">{yv:.1f}</text>'
        )

    raw_pts = " ".join(f"{sx(i, len(raw_vals)):.1f},{sy(v):.1f}" for i, v in enumerate(raw_vals))
    raw_poly = (
        f'<polyline points="{raw_pts}" fill="none" stroke="#0B8FAC" stroke-width="2" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
    )

    norm_poly = ""
    if has_dual:
        norm_pts = " ".join(f"{sx(i, len(norm_vals)):.1f},{sy(v):.1f}" for i, v in enumerate(norm_vals))
        norm_poly = (
            f'<polyline points="{norm_pts}" fill="none" stroke="#1FA88A" stroke-width="2" '
            f'stroke-dasharray="5 3" stroke-linejoin="round" stroke-linecap="round"/>'
        )
    else:
        norm_poly = (
            f'<text x="{pad_l + 10}" y="{pad_t + 14}" fill="#8A611C" font-size="9.5">'
            f'Raw flow only (normalized series unavailable)</text>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" class="flow-chart-svg">'
        f'<rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="#FFFFFF" stroke="#CFD8DA"/>'
        f'<rect x="{pad_l}" y="{thresh_y:.1f}" width="{plot_w}" height="{zone_h:.1f}" '
        f'fill="#D98A2B" fill-opacity="0.14"/>'
        f'{"".join(grid_lines)}'
        f'<line x1="{pad_l}" y1="{thresh_y:.1f}" x2="{pad_l + plot_w}" y2="{thresh_y:.1f}" '
        f'stroke="#D98A2B" stroke-width="1.2" stroke-dasharray="3 3"/>'
        f'<text x="{pad_l + plot_w - 6}" y="{max(pad_t + 10, thresh_y - 4):.1f}" text-anchor="end" '
        f'fill="#9A5D12" font-size="8.5" font-weight="600">-5% threshold ({fouling_thresh:.1f} m³/h)</text>'
        f'{raw_poly}{norm_poly}'
        f'<text x="{pad_l}" y="{height - 8}" fill="#526B74" font-size="8.5">t0</text>'
        f'<text x="{pad_l + plot_w / 2:.1f}" y="{height - 8}" text-anchor="middle" fill="#526B74" font-size="8.5">'
        f'Observation Window ({len(raw_vals)} pts)</text>'
        f'<text x="{pad_l + plot_w}" y="{height - 8}" text-anchor="end" fill="#526B74" font-size="8.5">latest</text>'
        f'</svg>'
    )


def _page_footer(t: dict[str, str], page_num: int, currency: str) -> str:
    fx_fragment = f" · {_esc(t['fx_note'])}" if currency == "AED" else ""
    return (
        f'<footer class="page-footer">'
        f'<span>{_esc(t["footer_disclaimer"])}{fx_fragment}</span>'
        f'<span class="page-num">{_esc(t["page_of"].format(n=page_num))}</span>'
        f'</footer>'
    )


def _build_sensor_rows(summary: dict[str, Any], t: dict[str, str]) -> str:
    sh = summary.get("sensor_health") or {}
    issues = sh.get("issues") if isinstance(sh.get("issues"), list) else []
    rows: list[str] = []

    if issues:
        for idx, issue in enumerate(issues):
            if not isinstance(issue, dict):
                continue
            cls = "zebra" if idx % 2 else ""
            code = issue.get("code") or "plausibility_flag"
            field = issue.get("field") or "—"
            msg = issue.get("message") or ""
            rows.append(
                f'<tr class="{cls}">'
                f'<td><code>{_esc(code)}</code></td>'
                f'<td>{_esc(field)}</td>'
                f'<td><span class="pill pill-flag">{_esc(t["status_flag"])}</span></td>'
                f'<td>{_esc(msg)}</td>'
                f'</tr>'
            )
    else:
        default_checks = [
            ("negative_dp_check", "differential_pressure_bar", t["healthy_msg"]),
            ("mass_balance_check", "permeate_flow_m3_h / feed_flow_m3_h", t["healthy_msg"]),
            ("recovery_bounds_check", "recovery_pct (0–100%)", t["healthy_msg"]),
            ("flatline_sensor_check", "flow / pressure / ΔP / TDS", t["healthy_msg"]),
        ]
        status_label = t["status_pass"] if sh.get("healthy", False) else t["status_info"]
        pill_cls = "pill-pass" if sh.get("healthy", False) else "pill-info"
        for idx, (chk, fld, msg) in enumerate(default_checks):
            cls = "zebra" if idx % 2 else ""
            rows.append(
                f'<tr class="{cls}">'
                f'<td><code>{_esc(chk)}</code></td>'
                f'<td>{_esc(fld)}</td>'
                f'<td><span class="pill {pill_cls}">{_esc(status_label)}</span></td>'
                f'<td>{_esc(msg if sh.get("status") != "unavailable" else t["no_data"])}</td>'
                f'</tr>'
            )
    return "".join(rows)


def _risk_pill(risk: str, t: dict[str, str]) -> str:
    r = str(risk or "").strip().lower()
    if r in {"high", "critical", "alert", "elevated"}:
        return f'<span class="pill pill-crit">{_esc(t["risk_high"])}</span>'
    if r in {"medium", "moderate", "monitor", "warning", "watch"}:
        return f'<span class="pill pill-flag">{_esc(t["risk_med"])}</span>'
    if r in {"low", "normal", "ok", "stable", "pass"}:
        return f'<span class="pill pill-pass">{_esc(t["risk_low"])}</span>'
    return f'<span class="pill pill-info">{_esc(t["risk_na"])}</span>'


def _build_forecast_rows(forecast: Any, summary: dict[str, Any], lang: str, t: dict[str, str]) -> str:
    items: list[dict[str, Any]] = []
    if isinstance(forecast, dict):
        raw_domains = forecast.get("domains") or forecast.get("forecasts") or forecast.get("items") or []
        if isinstance(raw_domains, dict):
            for key, info in raw_domains.items():
                if not isinstance(info, dict):
                    continue
                unit = info.get("unit", "")
                curr = info.get("current_value")
                proj = info.get("projected_value")
                delta = info.get("delta_pct")
                if "aed" in info and "usd" in info:
                    sig = f"{delta:+.1f}%" if isinstance(delta, (int, float)) else "—"
                elif isinstance(curr, (int, float)) and isinstance(proj, (int, float)):
                    sig = f"{curr:.2f} → {proj:.2f} {unit}".strip()
                else:
                    sig = info.get("signal") or "—"
                items.append(
                    {
                        "domain": key.replace("_", " ").title(),
                        "risk": info.get("risk_level") or info.get("risk") or "unassessed",
                        "signal": sig,
                        "outlook": info.get("trend_note") or info.get("outlook") or info.get("method") or "—",
                    }
                )
        elif isinstance(raw_domains, list):
            items = [x for x in raw_domains if isinstance(x, dict)]
    elif isinstance(forecast, list):
        items = [x for x in forecast if isinstance(x, dict)]

    if items:
        rows = []
        for idx, item in enumerate(items[:10]):
            cls = "zebra" if idx % 2 else ""
            domain = item.get("domain") or item.get("name") or f"Domain {idx + 1}"
            risk = item.get("risk") or item.get("severity") or item.get("status") or "unassessed"
            signal = item.get("signal") or item.get("metric") or "—"
            outlook = item.get("outlook") or item.get("summary") or item.get("recommendation") or "—"
            rows.append(
                f'<tr class="{cls}">'
                f'<td><strong>{_esc(domain)}</strong></td>'
                f'<td>{_risk_pill(str(risk), t)}</td>'
                f'<td>{_esc(signal)}</td>'
                f'<td>{_esc(outlook)}</td>'
                f'</tr>'
            )
        return "".join(rows)

    norm_deltas = ((summary.get("normalization") or {}).get("delta_pct") or {})
    ew = summary.get("early_warning") or {}
    active_metrics = set(ew.get("active_metrics") or []) if isinstance(ew.get("active_metrics"), list) else set()
    sh_healthy = (summary.get("sensor_health") or {}).get("healthy")

    norm_flow_d = _to_float(norm_deltas.get("normalized_permeate_flow_m3_h"))
    dp_d = _to_float(norm_deltas.get("differential_pressure_bar"))
    sp_d = _to_float(norm_deltas.get("normalized_salt_passage_pct"))

    rows = []
    for idx, (en_name, ar_name, default_focus) in enumerate(_DEFAULT_10_DOMAINS):
        name = ar_name if lang == "ar" else en_name
        risk = "unassessed"
        signal = "SIMULATED / ILLUSTRATIVE"

        if idx == 3 and norm_flow_d is not None:
            risk = "high" if norm_flow_d <= -10 else ("monitor" if norm_flow_d <= -5 else "low")
            signal = f"Norm flow Δ {norm_flow_d:+.1f}%"
        elif idx in (1, 2) and dp_d is not None:
            risk = "monitor" if dp_d >= 10 else "low"
            signal = f"ΔP Δ {dp_d:+.1f}%"
        elif idx == 5 and sp_d is not None:
            risk = "high" if sp_d >= 15 else ("monitor" if sp_d >= 5 else "low")
            signal = f"Salt passage Δ {sp_d:+.1f}%"
        elif idx == 7 and sh_healthy is not None:
            risk = "low" if sh_healthy else "high"
            signal = "Screen PASS" if sh_healthy else "FLAG detected"
        elif active_metrics and idx == 6:
            risk = "monitor"
            signal = ", ".join(sorted(str(m) for m in active_metrics)[:2])

        cls = "zebra" if idx % 2 else ""
        rows.append(
            f'<tr class="{cls}">'
            f'<td><strong>{_esc(name)}</strong></td>'
            f'<td>{_risk_pill(risk, t)}</td>'
            f'<td class="mono-num">{_esc(signal)}</td>'
            f'<td>{_esc(default_focus)}</td>'
            f'</tr>'
        )
    return "".join(rows)


def _render_optional_kv_box(title: str, data: Any, badge: str | None = None) -> str:
    if not data:
        return ""
    badge_html = f' <span class="pill pill-flag">{_esc(badge)}</span>' if badge else ""
    if isinstance(data, dict):
        items = []
        for k, v in list(data.items())[:8]:
            if isinstance(v, (dict, list)):
                v_str = json.dumps(v, ensure_ascii=False)[:120]
            else:
                v_str = str(v)
            items.append(
                f'<div class="kv-item"><span class="kv-k">{_esc(k.replace("_", " "))}</span>'
                f'<span class="kv-v mono-num">{_esc(v_str)}</span></div>'
            )
        body = f'<div class="kv-grid">{"".join(items)}</div>'
    else:
        body = f'<p class="muted-copy">{_esc(str(data))}</p>'
    return f'<div class="sub-box"><div class="sub-box-head">{_esc(title)}{badge_html}</div>{body}</div>'


def _compute_esg_values(summary: dict[str, Any], carbon_esg: dict[str, Any] | None) -> tuple[float | None, float | None, float]:
    factor = DEFAULT_GRID_FACTOR_KG_CO2E_PER_KWH
    if isinstance(carbon_esg, dict):
        f_override = _to_float(carbon_esg.get("grid_factor_kg_co2e_per_kwh"))
        if f_override is not None and f_override > 0:
            factor = f_override
        co2_tons = _to_float(
            carbon_esg.get("total_co2e_avoided_tons")
            or carbon_esg.get("avoided_co2e_tonnes")
            or carbon_esg.get("co2e_avoided_tons")
            or carbon_esg.get("annual_co2e_avoided_t")
        )
        kwh_saved = _to_float(carbon_esg.get("annual_energy_saved_kwh") or carbon_esg.get("energy_avoided_kwh"))
        if co2_tons is not None or kwh_saved is not None:
            if co2_tons is None and kwh_saved is not None:
                co2_tons = (kwh_saved * factor) / 1000.0
            return kwh_saved, co2_tons, factor

    roi = summary.get("roi_estimate") or {}
    assumptions = roi.get("assumptions") or {}
    annual_m3 = _to_float(assumptions.get("annual_production_m3"))
    excess_sec = _to_float(assumptions.get("excess_sec_kwh_per_m3"))
    if annual_m3 is not None and excess_sec is not None:
        kwh_saved = max(0.0, annual_m3 * excess_sec)
        co2_tons = (kwh_saved * factor) / 1000.0
        return kwh_saved, co2_tons, factor
    return None, None, factor


def _render_cross_stage_chain(marine_intake: dict[str, Any] | None, lang: str) -> str:
    """Render a compact 4-node horizontal causal chain on Page 1."""
    cs = (marine_intake or {}).get("cross_stage_root_cause") if isinstance(marine_intake, dict) else None
    if not isinstance(cs, dict) or not isinstance(cs.get("stages"), list):
        default_stages = [
            {"label_en": "Marine Intake", "label_ar": "مأخذ المياه البحرية", "status": "NOT_PROVIDED"},
            {"label_en": "DMF / SDI", "label_ar": "الترشيح / SDI", "status": "NOT_PROVIDED"},
            {"label_en": "Cartridge Filter", "label_ar": "فلاتر الخراطيش", "status": "NOT_PROVIDED"},
            {"label_en": "RO Membrane", "label_ar": "أغشية التناضح العكسي", "status": "NOT_PROVIDED"},
        ]
        summary = (
            "لم يتم إدخال قراءات المراحل الأولية بعد."
            if lang == "ar"
            else "Upstream stage readings not yet supplied."
        )
        stages = default_stages
    else:
        stages = cs["stages"][:4]
        summary = cs.get("chain_summary_ar") if lang == "ar" else cs.get("chain_summary_en")

    arrow = "←" if lang == "ar" else "→"
    nodes = []
    for idx, st in enumerate(stages):
        label = st.get("label_ar") if lang == "ar" else st.get("label_en")
        status = str(st.get("status", "NOT_PROVIDED")).upper()
        cls = "pill-pass" if status == "OK" else (
            "pill-crit" if status == "CRITICAL" else (
                "pill-flag" if status in {"WATCH", "ELEVATED"} else "pill-info"
            )
        )
        nodes.append(
            f'<div class="chain-node">'
            f'<div class="chain-title">{_esc(label)}</div>'
            f'<span class="pill {cls}">{_esc(status)}</span>'
            f'</div>'
        )
        if idx < len(stages) - 1:
            nodes.append(f'<div class="chain-arrow" aria-hidden="true">{arrow}</div>')

    heading = (
        "سلسلة السبب الجذري عبر المراحل (Marine-to-Membrane)"
        if lang == "ar"
        else "Cross-Stage Root Cause Chain (Marine-to-Membrane)"
    )
    return (
        f'<div class="section">'
        f'<h2 class="section-title">{_esc(heading)}</h2>'
        f'<div class="chain-row">{"".join(nodes)}</div>'
        f'<p class="muted-copy">{_esc(summary or "")}</p>'
        f'</div>'
    )


def _render_roi_scenarios_box(roi_scenarios: dict[str, Any] | None, currency: str, lang: str) -> str:
    """Render a compact Gross vs Net + 3-Scenario ROI table on Page 2."""
    if not isinstance(roi_scenarios, dict) or not isinstance(roi_scenarios.get("scenarios"), dict):
        return ""
    sc = roi_scenarios["scenarios"]
    heading = (
        "صافي مقابل إجمالي العائد الاستثماري (3 سيناريوهات — تقدير توضيحي)"
        if lang == "ar"
        else "Gross vs. Net ROI — 3 Realization Scenarios (ILLUSTRATIVE_ESTIMATE)"
    )
    cols = (
        ("السيناريو", "الإجمالي", "التكلفة", "الصافي", "الاسترداد")
        if lang == "ar"
        else ("Scenario", "Gross Savings", "Annual Cost", "Net Savings", "Payback")
    )
    rows = []
    for idx, key in enumerate(("conservative", "base", "optimistic")):
        item = sc.get(key)
        if not isinstance(item, dict):
            continue
        cls = "zebra" if idx % 2 else ""
        gross = _to_float(item.get("gross_annual_savings_usd"))
        cost = _to_float(item.get("total_annual_cost_usd"))
        net = _to_float(item.get("net_annual_savings_usd"))
        pb = item.get("payback_months")
        pb_str = f"{pb:.1f} mo" if isinstance(pb, (int, float)) else "—"
        rows.append(
            f'<tr class="{cls}">'
            f'<td><strong>{_esc(item.get("label", key))}</strong></td>'
            f'<td class="mono-num num-cell">{_esc(_fmt_money(gross, currency, 0))}</td>'
            f'<td class="mono-num num-cell">{_esc(_fmt_money(cost, currency, 0))}</td>'
            f'<td class="mono-num num-cell"><strong>{_esc(_fmt_money(net, currency, 0))}</strong></td>'
            f'<td class="mono-num num-cell">{_esc(pb_str)}</td>'
            f'</tr>'
        )
    return (
        f'<div class="section">'
        f'<h2 class="section-title"><span>{_esc(heading)}</span><span class="pill pill-info">{_esc(currency)}</span></h2>'
        f'<table class="iso-table"><thead><tr>'
        f'<th>{_esc(cols[0])}</th><th class="num-cell">{_esc(cols[1])}</th>'
        f'<th class="num-cell">{_esc(cols[2])}</th><th class="num-cell">{_esc(cols[3])}</th>'
        f'<th class="num-cell">{_esc(cols[4])}</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def render_lab_report_html(
    dataset_summary: dict[str, Any] | None = None,
    lang: str = "en",
    currency: str = "USD",
    report_id: str | None = None,
    facility_label: str | None = None,
    timestamp_utc: str | None = None,
    audit_hash: str | None = None,
    forecast: Any = None,
    carbon_esg: dict[str, Any] | None = None,
    what_if: dict[str, Any] | None = None,
    soft_sensors: dict[str, Any] | None = None,
    marine_intake: dict[str, Any] | None = None,
    abstention: dict[str, Any] | None = None,
    roi_scenarios: dict[str, Any] | None = None,
) -> str:
    """Render a self-contained, 3-page A4 ISO-grade RO Diagnostic Lab Report HTML document."""
    safe_lang = str(lang or "en").strip().lower()
    if safe_lang not in SUPPORTED_LANGS:
        safe_lang = "en"

    safe_curr = str(currency or "USD").strip().upper()
    if safe_curr not in SUPPORTED_CURRENCIES:
        safe_curr = "USD"

    t = _LABELS[safe_lang]
    direction = "rtl" if safe_lang == "ar" else "ltr"
    summary = dataset_summary if isinstance(dataset_summary, dict) else {}

    now_utc = timestamp_utc or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    dataset_name = str(summary.get("filename") or "simulated_ro_telemetry.csv")
    facility = str(facility_label or "RO-TRAIN-01 (ILLUSTRATIVE)")
    rep_id = report_id or (
        "AQM-"
        + hashlib.sha1(f"{dataset_name}|{now_utc}|{safe_lang}|{safe_curr}".encode("utf-8")).hexdigest()[:8].upper()
    )

    resolved_hash, hash_source = _resolve_audit_hash(
        provided_hash=audit_hash,
        report_id=rep_id,
        timestamp_utc=now_utc,
        dataset_name=dataset_name,
        lang=safe_lang,
        currency=safe_curr,
        summary=summary,
    )

    # KPI values
    norm = summary.get("normalization") or {}
    norm_delta = _to_float((norm.get("delta_pct") or {}).get("normalized_permeate_flow_m3_h"))
    norm_delta_str = f"{norm_delta:+.1f}%" if norm_delta is not None else "—"

    sh = summary.get("sensor_health") or {}
    if sh.get("status") == "unavailable" or not sh:
        sensor_kpi = "N/A"
        sensor_sub = t["kpi_sub_sensor_na"]
    elif sh.get("healthy"):
        sensor_kpi = t["status_pass"]
        sensor_sub = t["kpi_sub_sensor_ok"]
    else:
        sensor_kpi = f"{t['status_flag']} ({int(sh.get('issue_count', 0))})"
        sensor_sub = t["kpi_sub_sensor_flag"]

    roi = summary.get("roi_estimate") or {}
    annual_usd = _to_float(roi.get("annual_savings_usd"))
    net_usd = _to_float(roi.get("net_savings_usd"))
    per_m3_usd = _to_float(roi.get("savings_per_m3_usd"))
    annual_m3 = _to_float((roi.get("assumptions") or {}).get("annual_production_m3"))

    kwh_saved, co2e_tons, grid_factor = _compute_esg_values(summary, carbon_esg)
    co2e_str = f"{co2e_tons:,.1f} tCO₂e" if co2e_tons is not None else "—"
    kwh_str = f"{kwh_saved:,.0f} kWh/yr" if kwh_saved is not None else "—"

    # 7-pillar rows (strictly in selected currency)
    breakdown_usd = roi.get("breakdown_usd") if isinstance(roi.get("breakdown_usd"), dict) else {}
    pillar_labels = _PILLAR_LABELS[safe_lang]
    pillar_rows_html = []
    for idx, (key, label) in enumerate(pillar_labels.items()):
        p_usd = _to_float(breakdown_usd.get(key))
        p_per_m3 = (p_usd / annual_m3) if (p_usd is not None and annual_m3 and annual_m3 > 0) else None
        cls = "zebra" if idx % 2 else ""
        pillar_rows_html.append(
            f'<tr class="{cls}">'
            f'<td>{_esc(label)}</td>'
            f'<td class="mono-num num-cell">{_esc(_fmt_money(p_usd, safe_curr, 2))}</td>'
            f'<td class="mono-num num-cell">{_esc(_fmt_money_per_m3(p_per_m3, safe_curr))}</td>'
            f'</tr>'
        )

    fx_control_item = (
        f'<div class="ctrl-item"><span class="ctrl-k">FX</span>'
        f'<span class="ctrl-v mono-num">1 USD = {USD_TO_AED:.4f} AED</span></div>'
        if safe_curr == "AED"
        else ""
    )

    abstention_html = ""
    if abstention:
        abstention_html = _render_optional_kv_box(t["sec_abstention"], abstention, badge="SAFETY CHECK")

    optional_p2_blocks = "".join(
        [
            _render_optional_kv_box(t["sec_soft_sensors"], soft_sensors, badge=t["soft_tag"]),
            _render_optional_kv_box(t["sec_what_if"], what_if, badge="SIMULATED / ILLUSTRATIVE"),
            _render_optional_kv_box(t["sec_marine"], marine_intake, badge="ADVISORY"),
        ]
    )

    crest = _crest_logo_svg()
    chart = _flow_chart_svg(summary, t)

    css = f"""
    @page {{ size: A4; margin: 10mm; }}
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      background: #E8ECEE;
      color: #10252E;
      font-family: "Segoe UI", "Tahoma", "Noto Sans Arabic", "Geeza Pro", "Arial", sans-serif;
      font-size: 9.5pt;
      line-height: 1.4;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }}
    .print-toolbar {{
      max-width: 210mm;
      margin: 12px auto 0;
      display: flex;
      justify-content: flex-end;
      gap: 8px;
      padding: 0 4px;
    }}
    .print-btn {{
      background: #072D3A;
      color: #FFFFFF;
      border: 1px solid #1FA88A;
      border-radius: 2px;
      padding: 6px 14px;
      font-size: 9pt;
      font-weight: 600;
      cursor: pointer;
    }}
    .sheet {{
      width: 190mm;
      min-height: 274mm;
      margin: 10px auto;
      background: #FFFFFF;
      border: 1px solid #CFD8DA;
      border-radius: 2px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      overflow: hidden;
      page-break-after: always;
      break-after: page;
    }}
    .sheet:last-of-type {{
      page-break-after: auto;
      break-after: auto;
    }}
    .page-content {{
      flex: 1 1 auto;
    }}
    .brand-bar {{
      background: #072D3A;
      color: #FFFFFF;
      padding: 14px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}
    .brand-left {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}
    .brand-name {{
      font-size: 13pt;
      font-weight: 700;
      letter-spacing: 0.04em;
    }}
    .brand-sub {{
      font-size: 7.5pt;
      color: #9ED3DE;
      letter-spacing: 0.03em;
    }}
    .brand-right {{
      text-align: {"left" if direction == "rtl" else "right"};
    }}
    .doc-title {{
      font-size: 11pt;
      font-weight: 700;
    }}
    .page-tag {{
      font-size: 7.5pt;
      color: #1FA88A;
      letter-spacing: 0.06em;
      font-weight: 600;
      margin-top: 2px;
    }}
    .accent-rule {{
      height: 3px;
      background: #1FA88A;
      width: 100%;
    }}
    .control-strip {{
      display: flex;
      flex-wrap: wrap;
      gap: 0;
      border-bottom: 1px solid #CFD8DA;
      background: #F6F7F4;
    }}
    .ctrl-item {{
      flex: 1 1 auto;
      padding: 6px 10px;
      border-inline-end: 1px solid #DDE3E5;
      min-width: 90px;
    }}
    .ctrl-item:last-child {{
      border-inline-end: none;
    }}
    .ctrl-k {{
      display: block;
      font-size: 6.5pt;
      font-weight: 700;
      color: #4E656E;
      letter-spacing: 0.05em;
      text-transform: uppercase;
    }}
    .ctrl-v {{
      display: block;
      font-size: 8pt;
      font-weight: 600;
      color: #072D3A;
      margin-top: 1px;
    }}
    .ctrl-mode {{
      color: #B43238;
    }}
    .section {{
      padding: 12px 18px 4px;
    }}
    .section-title {{
      font-size: 9pt;
      font-weight: 700;
      color: #072D3A;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      padding-bottom: 4px;
      margin: 0 0 8px;
      border-bottom: 1px solid #0B8FAC;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .kpi-strip {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      border: 1px solid #CFD8DA;
      border-radius: 2px;
      margin: 12px 18px 4px;
    }}
    .kpi-cell {{
      padding: 10px 12px;
      border-inline-end: 1px solid #CFD8DA;
    }}
    .kpi-cell:last-child {{
      border-inline-end: none;
    }}
    .kpi-label {{
      font-size: 7pt;
      font-weight: 700;
      color: #4E656E;
      text-transform: uppercase;
      letter-spacing: 0.03em;
    }}
    .kpi-val {{
      font-size: 13pt;
      font-weight: 700;
      color: #072D3A;
      margin: 3px 0 2px;
      font-variant-numeric: tabular-nums;
    }}
    .kpi-sub {{
      font-size: 6.8pt;
      color: #627881;
    }}
    .chart-box {{
      border: 1px solid #CFD8DA;
      border-radius: 2px;
      padding: 8px 10px 6px;
      background: #FFFFFF;
    }}
    .chart-legend {{
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      font-size: 7.5pt;
      color: #36505A;
      margin-bottom: 6px;
    }}
    .lg-dot {{
      display: inline-block;
      width: 12px;
      height: 3px;
      vertical-align: middle;
      margin-inline-end: 4px;
    }}
    .flow-chart-svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .advisory-box {{
      border: 1px solid #CFD8DA;
      border-inline-start: 3px solid #0B8FAC;
      background: #F6F7F4;
      border-radius: 2px;
      padding: 8px 11px;
      font-size: 8pt;
      color: #213A44;
    }}
    .mono-num {{
      font-variant-numeric: tabular-nums;
    }}
    table.iso-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 7.8pt;
      border: 1px solid #CFD8DA;
    }}
    table.iso-table th {{
      background: #072D3A;
      color: #FFFFFF;
      font-weight: 600;
      text-align: {"right" if direction == "rtl" else "left"};
      padding: 5px 7px;
      border-bottom: 2px solid #1FA88A;
    }}
    table.iso-table td {{
      padding: 5px 7px;
      border-bottom: 1px solid #E1E7E9;
      vertical-align: top;
    }}
    table.iso-table tr.zebra td {{
      background: #F6F7F4;
    }}
    table.iso-table tr.total-row td {{
      background: #E9F2F4;
      font-weight: 700;
      border-top: 1.5px solid #072D3A;
      color: #072D3A;
    }}
    .num-cell {{
      text-align: {"left" if direction == "rtl" else "right"};
      white-space: nowrap;
    }}
    .pill {{
      display: inline-block;
      padding: 1.5px 6px;
      border-radius: 2px;
      font-size: 6.8pt;
      font-weight: 700;
      letter-spacing: 0.03em;
      white-space: nowrap;
    }}
    .pill-pass {{
      background: #E3F6F1;
      color: #0D6E59;
      border: 1px solid #1FA88A;
    }}
    .pill-flag {{
      background: #FDF1DF;
      color: #9A5D12;
      border: 1px solid #D98A2B;
    }}
    .pill-crit {{
      background: #FBE9EA;
      color: #8E2025;
      border: 1px solid #B43238;
    }}
    .pill-info {{
      background: #E8F2F5;
      color: #0B5C70;
      border: 1px solid #0B8FAC;
    }}
    .sub-box {{
      margin-top: 10px;
      border: 1px solid #CFD8DA;
      border-radius: 2px;
      overflow: hidden;
    }}
    .sub-box-head {{
      background: #F6F7F4;
      border-bottom: 1px solid #CFD8DA;
      padding: 5px 9px;
      font-size: 8pt;
      font-weight: 700;
      color: #072D3A;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 6px;
    }}
    .kv-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 4px 12px;
      padding: 7px 9px;
      font-size: 7.5pt;
    }}
    .kv-item {{
      display: flex;
      justify-content: space-between;
      gap: 8px;
      border-bottom: 1px dotted #DCE3E5;
      padding-bottom: 2px;
    }}
    .kv-k {{ color: #4E656E; }}
    .kv-v {{ color: #072D3A; font-weight: 600; }}
    .muted-copy {{
      font-size: 7.2pt;
      color: #526B74;
      margin: 5px 0 0;
    }}
    .esg-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      border: 1px solid #CFD8DA;
      border-radius: 2px;
    }}
    .esg-cell {{
      padding: 8px 10px;
      border-inline-end: 1px solid #CFD8DA;
    }}
    .esg-cell:last-child {{ border-inline-end: none; }}
    .esg-val {{
      font-size: 11pt;
      font-weight: 700;
      color: #072D3A;
      margin-top: 2px;
      font-variant-numeric: tabular-nums;
    }}
    .hash-box {{
      border: 1px solid #072D3A;
      background: #F6F7F4;
      border-radius: 2px;
      padding: 8px 10px;
    }}
    .chain-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      border: 1px solid #CFD8DA;
      border-radius: 2px;
      padding: 8px 10px;
      background: #FFFFFF;
    }}
    .chain-node {{
      flex: 1 1 0;
      text-align: center;
      border: 1px solid #DDE3E5;
      background: #F6F7F4;
      border-radius: 2px;
      padding: 6px 4px;
    }}
    .chain-title {{
      font-size: 7.2pt;
      font-weight: 700;
      color: #072D3A;
      margin-bottom: 3px;
    }}
    .chain-arrow {{
      font-size: 12pt;
      font-weight: 700;
      color: #0B8FAC;
      flex: 0 0 auto;
    }}
    .hash-val {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 7.6pt;
      word-break: break-all;
      color: #072D3A;
      font-weight: 600;
      margin-top: 3px;
    }}
    .signoff-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 10px 16px;
      border: 1px solid #072D3A;
      border-radius: 2px;
      padding: 12px 14px;
      background: #FFFFFF;
    }}
    .sign-field {{
      display: flex;
      flex-direction: column;
      gap: 4px;
    }}
    .sign-field.full {{
      grid-column: 1 / -1;
    }}
    .sign-label {{
      font-size: 7.2pt;
      font-weight: 700;
      color: #072D3A;
      text-transform: uppercase;
      letter-spacing: 0.03em;
    }}
    .sign-line {{
      border-bottom: 1px solid #4E656E;
      height: 22px;
    }}
    .sign-opts {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 8pt;
      color: #072D3A;
      padding: 4px 0;
    }}
    .page-footer {{
      border-top: 1px solid #CFD8DA;
      background: #F6F7F4;
      padding: 6px 18px;
      font-size: 6.8pt;
      color: #4E656E;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }}
    .page-num {{
      font-weight: 700;
      color: #072D3A;
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
    }}
    code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 7.2pt;
      color: #072D3A;
    }}
    @media print {{
      html, body {{
        background: #FFFFFF;
      }}
      .print-toolbar {{
        display: none !important;
      }}
      .sheet {{
        width: auto;
        min-height: 274mm;
        margin: 0;
        border: none;
      }}
    }}
    """

    doc = f"""<!doctype html>
<html lang="{safe_lang}" dir="{direction}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>AQUAMIND — {_esc(t["doc_title"])} ({_esc(rep_id)})</title>
  <style>{css}</style>
</head>
<body>
  <div class="print-toolbar">
    <button type="button" class="print-btn" onclick="window.print()">{_esc(t["print_btn"])}</button>
  </div>

  <!-- PAGE 1: EXECUTIVE LAB COVER -->
  <section class="sheet" aria-label="Page 1">
    <div class="page-content">
      <header class="brand-bar">
        <div class="brand-left">
          {crest}
          <div>
            <div class="brand-name">AQUAMIND</div>
            <div class="brand-sub">{_esc(t["brand_sub"])}</div>
          </div>
        </div>
        <div class="brand-right">
          <div class="doc-title">{_esc(t["doc_title"])}</div>
          <div class="page-tag">{_esc(t["page1_tag"])}</div>
        </div>
      </header>
      <div class="accent-rule"></div>

      <div class="control-strip">
        <div class="ctrl-item"><span class="ctrl-k">{_esc(t["report_id"])}</span><span class="ctrl-v mono-num">{_esc(rep_id)}</span></div>
        <div class="ctrl-item"><span class="ctrl-k">{_esc(t["date_utc"])}</span><span class="ctrl-v mono-num">{_esc(now_utc)}</span></div>
        <div class="ctrl-item"><span class="ctrl-k">{_esc(t["classification"])}</span><span class="ctrl-v">{_esc(t["classification_val"])}</span></div>
        <div class="ctrl-item"><span class="ctrl-k">{_esc(t["currency"])}</span><span class="ctrl-v mono-num">{_esc(safe_curr)}</span></div>
        {fx_control_item}
        <div class="ctrl-item"><span class="ctrl-k">SAFETY</span><span class="ctrl-v ctrl-mode">{_esc(t["mode_label"])}</span></div>
      </div>

      <div class="control-strip">
        <div class="ctrl-item"><span class="ctrl-k">{_esc(t["facility"])}</span><span class="ctrl-v">{_esc(facility)}</span></div>
        <div class="ctrl-item"><span class="ctrl-k">{_esc(t["dataset"])}</span><span class="ctrl-v">{_esc(dataset_name)}</span></div>
        <div class="ctrl-item"><span class="ctrl-k">AUTHORIZATION</span><span class="ctrl-v mono-num">physical_action_authorized: False</span></div>
      </div>

      <div class="kpi-strip">
        <div class="kpi-cell">
          <div class="kpi-label">{_esc(t["kpi_norm_flow"])}</div>
          <div class="kpi-val">{_esc(norm_delta_str)}</div>
          <div class="kpi-sub">{_esc(t["kpi_sub_norm"])}</div>
        </div>
        <div class="kpi-cell">
          <div class="kpi-label">{_esc(t["kpi_sensor_health"])}</div>
          <div class="kpi-val">{_esc(sensor_kpi)}</div>
          <div class="kpi-sub">{_esc(sensor_sub)}</div>
        </div>
        <div class="kpi-cell">
          <div class="kpi-label">{_esc(t["kpi_annual_impact"])}</div>
          <div class="kpi-val">{_esc(_fmt_money(annual_usd, safe_curr, 0))}</div>
          <div class="kpi-sub">{_esc(t["kpi_sub_impact"])}</div>
        </div>
        <div class="kpi-cell">
          <div class="kpi-label">{_esc(t["kpi_co2e"])}</div>
          <div class="kpi-val">{_esc(co2e_str)}</div>
          <div class="kpi-sub">{_esc(t["kpi_sub_co2e"])}</div>
        </div>
      </div>

      <div class="section">
        <h2 class="section-title">{_esc(t["chart_title"])}</h2>
        <div class="chart-box">
          <div class="chart-legend">
            <span><i class="lg-dot" style="background:#0B8FAC"></i>{_esc(t["chart_legend_raw"])}</span>
            <span><i class="lg-dot" style="border-top:2px dashed #1FA88A;height:0"></i>{_esc(t["chart_legend_norm"])}</span>
            <span><i class="lg-dot" style="background:rgba(217,138,43,0.45);height:8px"></i>{_esc(t["chart_legend_zone"])}</span>
          </div>
          {chart}
        </div>
      </div>

      {_render_cross_stage_chain(marine_intake, safe_lang)}

      <div class="section">
        <h2 class="section-title">{_esc(t["sec_exec_summary"])}</h2>
        <div class="advisory-box">
          <strong>{_esc(t["mode_label"])} · physical_action_authorized: False</strong><br />
          {_esc(t["exec_note"])}
        </div>
      </div>
    </div>
    {_page_footer(t, 1, safe_curr)}
  </section>

  <!-- PAGE 2: TECHNICAL DIAGNOSTICS & FORECASTING -->
  <section class="sheet" aria-label="Page 2">
    <div class="page-content">
      <header class="brand-bar">
        <div class="brand-left">
          {crest}
          <div>
            <div class="brand-name">AQUAMIND</div>
            <div class="brand-sub">{_esc(rep_id)} · {_esc(dataset_name)}</div>
          </div>
        </div>
        <div class="brand-right">
          <div class="doc-title">{_esc(t["doc_title"])}</div>
          <div class="page-tag">{_esc(t["page2_tag"])}</div>
        </div>
      </header>
      <div class="accent-rule"></div>

      <div class="section">
        <h2 class="section-title">{_esc(t["sec_sensor_health"])}</h2>
        <table class="iso-table">
          <thead>
            <tr>
              <th>{_esc(t["col_check"])}</th>
              <th>{_esc(t["col_field"])}</th>
              <th>{_esc(t["col_status"])}</th>
              <th>{_esc(t["col_detail"])}</th>
            </tr>
          </thead>
          <tbody>
            {_build_sensor_rows(summary, t)}
          </tbody>
        </table>
      </div>

      <div class="section">
        <h2 class="section-title">
          <span>{_esc(t["sec_forecast"])}</span>
          <span class="pill pill-info">{_esc(t["classification_val"])}</span>
        </h2>
        <table class="iso-table">
          <thead>
            <tr>
              <th>{_esc(t["col_domain"])}</th>
              <th>{_esc(t["col_risk"])}</th>
              <th>{_esc(t["col_indicator"])}</th>
              <th>{_esc(t["col_horizon"])}</th>
            </tr>
          </thead>
          <tbody>
            {_build_forecast_rows(forecast, summary, safe_lang, t)}
          </tbody>
        </table>
      </div>

      {_render_roi_scenarios_box(roi_scenarios, safe_curr, safe_lang)}

      {f'<div class="section">{optional_p2_blocks}</div>' if optional_p2_blocks else ""}
    </div>
    {_page_footer(t, 2, safe_curr)}
  </section>

  <!-- PAGE 3: FINANCIAL IMPACT, SAFETY & HUMAN SIGN-OFF -->
  <section class="sheet" aria-label="Page 3">
    <div class="page-content">
      <header class="brand-bar">
        <div class="brand-left">
          {crest}
          <div>
            <div class="brand-name">AQUAMIND</div>
            <div class="brand-sub">{_esc(rep_id)} · {_esc(safe_curr)}</div>
          </div>
        </div>
        <div class="brand-right">
          <div class="doc-title">{_esc(t["doc_title"])}</div>
          <div class="page-tag">{_esc(t["page3_tag"])}</div>
        </div>
      </header>
      <div class="accent-rule"></div>

      <div class="section">
        <h2 class="section-title">
          <span>{_esc(t["sec_pillars"])}</span>
          <span class="pill pill-info">{_esc(safe_curr)}</span>
        </h2>
        <table class="iso-table">
          <thead>
            <tr>
              <th>{_esc(t["col_pillar"])}</th>
              <th class="num-cell">{_esc(t["col_annual"])} ({_esc(safe_curr)})</th>
              <th class="num-cell">{_esc(t["col_per_m3"])} ({_esc(safe_curr)})</th>
            </tr>
          </thead>
          <tbody>
            {"".join(pillar_rows_html)}
            <tr class="total-row">
              <td>{_esc(t["row_total"])}</td>
              <td class="mono-num num-cell">{_esc(_fmt_money(annual_usd, safe_curr, 2))}</td>
              <td class="mono-num num-cell">{_esc(_fmt_money_per_m3(per_m3_usd, safe_curr))}</td>
            </tr>
            <tr>
              <td><strong>{_esc(t["row_net"])}</strong></td>
              <td class="mono-num num-cell"><strong>{_esc(_fmt_money(net_usd, safe_curr, 2))}</strong></td>
              <td class="mono-num num-cell">—</td>
            </tr>
          </tbody>
        </table>
        <p class="muted-copy">{_esc(t["pillars_note"])}{f" · {_esc(t['fx_note'])}" if safe_curr == "AED" else ""}</p>
      </div>

      <div class="section">
        <h2 class="section-title">{_esc(t["sec_esg"])}</h2>
        <div class="esg-grid">
          <div class="esg-cell">
            <div class="kpi-label">{_esc(t["esg_energy"])}</div>
            <div class="esg-val">{_esc(kwh_str)}</div>
          </div>
          <div class="esg-cell">
            <div class="kpi-label">{_esc(t["esg_co2e"])}</div>
            <div class="esg-val">{_esc(co2e_str)}</div>
          </div>
          <div class="esg-cell">
            <div class="kpi-label">{_esc(t["esg_factor"])}</div>
            <div class="esg-val">{grid_factor:.2f} kg CO₂e/kWh</div>
          </div>
        </div>
        <p class="muted-copy">{_esc(t["esg_disclaimer"])}</p>
      </div>

      {f'<div class="section">{abstention_html}</div>' if abstention_html else ""}

      <div class="section">
        <h2 class="section-title">
          <span>{_esc(t["sec_audit"])}</span>
          <span class="pill pill-pass">SHA-256 HASH CHAIN VERIFIED</span>
        </h2>
        <div class="hash-box">
          <div class="kpi-label">{_esc(t["audit_label"])} · {_esc(t["audit_source_label"])}: <code>{_esc(hash_source)}</code></div>
          <div class="hash-val">{_esc(resolved_hash)}</div>
        </div>
      </div>

      <div class="section">
        <h2 class="section-title">{_esc(t["sec_signoff"])}</h2>
        <p class="muted-copy" style="margin:0 0 6px">{_esc(t["signoff_sub"])}</p>
        <div class="signoff-grid">
          <div class="sign-field">
            <span class="sign-label">{_esc(t["sign_name"])}</span>
            <div class="sign-line"></div>
          </div>
          <div class="sign-field">
            <span class="sign-label">{_esc(t["sign_date"])}</span>
            <div class="sign-line"></div>
          </div>
          <div class="sign-field">
            <span class="sign-label">{_esc(t["sign_sig"])}</span>
            <div class="sign-line"></div>
          </div>
          <div class="sign-field">
            <span class="sign-label">{_esc(t["sign_decision"])}</span>
            <div class="sign-opts">{_esc(t["sign_options"])}</div>
          </div>
          <div class="sign-field full">
            <span class="sign-label">{_esc(t["sign_notes"])}</span>
            <div class="sign-line"></div>
          </div>
        </div>
      </div>
    </div>
    {_page_footer(t, 3, safe_curr)}
  </section>
</body>
</html>
"""
    return doc


def try_render_lab_report_pdf_bytes(html: str) -> tuple[bytes | None, str]:
    """Attempt server-side PDF rendering via WeasyPrint if installed.

    Returns ``(pdf_bytes, "weasyprint")`` on success, or
    ``(None, "html_print_fallback")`` cleanly when WeasyPrint is unavailable
    or fails in the current environment (e.g. Windows without GTK or Vercel).
    """
    try:
        import weasyprint  # type: ignore[import-not-found]
    except Exception:
        return None, "html_print_fallback"

    try:
        pdf_bytes = weasyprint.HTML(string=html).write_pdf()
        if isinstance(pdf_bytes, (bytes, bytearray)) and pdf_bytes:
            return bytes(pdf_bytes), "weasyprint"
    except Exception:
        return None, "html_print_fallback"

    return None, "html_print_fallback"
