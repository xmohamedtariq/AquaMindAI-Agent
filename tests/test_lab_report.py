"""Tests for the ISO-grade bilingual RO Diagnostic Lab Report generator and API endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.tools.lab_report import (
    USD_TO_AED,
    render_lab_report_html,
    try_render_lab_report_pdf_bytes,
)
from web_app import app


def _sample_summary() -> dict:
    return {
        "filename": "synthetic_ro_test.csv",
        "normalization": {
            "status": "available",
            "delta_pct": {
                "permeate_flow_m3_h": -12.0,
                "normalized_permeate_flow_m3_h": -6.5,
                "normalized_salt_passage_pct": 4.2,
                "differential_pressure_bar": 11.0,
            },
            "series": [
                {
                    "timestamp": "2026-12-01T00:00:00Z",
                    "permeate_flow_m3_h": 100.0,
                    "normalized_permeate_flow_m3_h": 100.0,
                },
                {
                    "timestamp": "2026-12-02T00:00:00Z",
                    "permeate_flow_m3_h": 92.0,
                    "normalized_permeate_flow_m3_h": 96.0,
                },
                {
                    "timestamp": "2026-12-03T00:00:00Z",
                    "permeate_flow_m3_h": 88.0,
                    "normalized_permeate_flow_m3_h": 93.5,
                },
            ],
        },
        "sensor_health": {
            "status": "ok",
            "healthy": True,
            "issue_count": 0,
            "issues": [],
            "message": "No sensor plausibility or flatline issues detected.",
        },
        "roi_estimate": {
            "model": "ro_7_pillar_loss_reduction_v1",
            "assumptions": {
                "annual_production_m3": 1_000_000.0,
                "excess_sec_kwh_per_m3": 0.08,
                "usd_to_aed_rate": USD_TO_AED,
            },
            "breakdown_usd": {
                "avoided_energy_penalty_usd": 6400.0,
                "avoided_wrong_cip_usd": 9000.0,
                "avoided_cip_waste_disposal_usd": 1900.0,
                "avoided_downtime_usd": 9600.0,
                "deferred_membrane_replacement_usd": 6000.0,
                "saved_engineering_hours_usd": 5400.0,
                "avoided_chemical_overdosing_usd": 5000.0,
            },
            "annual_savings_usd": 43300.0,
            "net_savings_usd": 43240.0,
            "savings_per_m3_usd": 0.0433,
        },
    }


def test_en_ltr_and_ar_rtl_directions_and_headings() -> None:
    summary = _sample_summary()

    html_en = render_lab_report_html(dataset_summary=summary, lang="en", currency="USD")
    assert 'lang="en" dir="ltr"' in html_en
    assert "RO Diagnostic Lab Report" in html_en
    assert "7-Pillar Operational Loss Model" in html_en
    assert "Human-in-the-Loop Engineering Sign-Off" in html_en

    html_ar = render_lab_report_html(dataset_summary=summary, lang="ar", currency="AED")
    assert 'lang="ar" dir="rtl"' in html_ar
    assert "تقرير المختبر التشخيصي لتحلية التناضح العكسي" in html_ar
    assert "نموذج الخسائر التشغيلية ذو 7 ركائز" in html_ar
    assert "اعتماد المهندس البشري" in html_ar


def test_currency_separation_and_fx_conversion() -> None:
    summary = _sample_summary()
    expected_aed_total = f"{43300.0 * USD_TO_AED:,.2f}"

    html_aed = render_lab_report_html(dataset_summary=summary, lang="en", currency="AED")
    assert f"AED {expected_aed_total}" in html_aed
    assert f"1 USD = {USD_TO_AED:.4f} AED" in html_aed
    # Primary USD total must NOT leak into the AED report.
    assert "USD 43,300" not in html_aed
    assert "USD 6,400" not in html_aed

    html_usd = render_lab_report_html(dataset_summary=summary, lang="en", currency="USD")
    assert "USD 43,300.00" in html_usd
    assert "AED " not in html_usd


def test_required_safety_svg_audit_and_blank_signoff_elements() -> None:
    html = render_lab_report_html(
        dataset_summary=_sample_summary(),
        lang="en",
        currency="USD",
        soft_sensors={"estimated_sdi": 2.4},
        what_if={"scenario": "temp_drop_3C"},
        marine_intake={"turbidity_risk": "low"},
        abstention={"decision": "advisory_only"},
    )
    assert "<svg" in html
    assert "data:image/png;base64," in html
    assert "Permeate Crest" in html
    assert "READ-ONLY ADVISORY" in html
    assert "physical_action_authorized: False" in html
    assert "SHA-256" in html
    assert "SIMULATED / ILLUSTRATIVE" in html
    assert "VIRTUAL ESTIMATE — Requires Physical Verification" in html
    assert "Engineer Name" in html
    assert "Signature" in html
    assert "[  ] Approve    [  ] Monitor    [  ] Defer" in html
    assert "Page 1 of 3" in html
    assert "Page 2 of 3" in html
    assert "Page 3 of 3" in html


def test_invalid_lang_and_currency_default_safely() -> None:
    html = render_lab_report_html(dataset_summary=None, lang="fr", currency="EUR")
    assert 'lang="en" dir="ltr"' in html
    assert "USD" in html


def test_try_render_pdf_bytes_graceful() -> None:
    html = render_lab_report_html(dataset_summary=_sample_summary(), lang="en", currency="USD")
    pdf_bytes, mode = try_render_lab_report_pdf_bytes(html)
    assert mode in {"weasyprint", "html_print_fallback"}
    if mode == "weasyprint":
        assert pdf_bytes is not None and pdf_bytes.startswith(b"%PDF")
    else:
        assert pdf_bytes is None


@pytest.mark.parametrize(
    ("lang", "currency", "expected_dir", "expected_curr"),
    [
        ("en", "USD", 'dir="ltr"', "USD"),
        ("en", "AED", 'dir="ltr"', "AED"),
        ("ar", "USD", 'dir="rtl"', "USD"),
        ("ar", "AED", 'dir="rtl"', "AED"),
    ],
)
def test_report_api_endpoints_all_combinations(
    lang: str,
    currency: str,
    expected_dir: str,
    expected_curr: str,
) -> None:
    client = TestClient(app)

    resp_html = client.get(f"/api/report/html?lang={lang}&currency={currency}")
    assert resp_html.status_code == 200
    assert "text/html" in resp_html.headers.get("content-type", "")
    assert expected_dir in resp_html.text
    assert expected_curr in resp_html.text
    assert "READ-ONLY ADVISORY" in resp_html.text

    resp_pdf = client.get(f"/api/report/pdf?lang={lang}&currency={currency}")
    assert resp_pdf.status_code == 200
    ctype = resp_pdf.headers.get("content-type", "")
    if "application/pdf" in ctype:
        assert f"aquamind-lab-report-{lang}-{currency}.pdf" in resp_pdf.headers.get("content-disposition", "")
        assert resp_pdf.content.startswith(b"%PDF")
    else:
        assert "text/html" in ctype
        assert resp_pdf.headers.get("x-aquamind-render-mode") == "html_print_fallback"
        assert expected_dir in resp_pdf.text
