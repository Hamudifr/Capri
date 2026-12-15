"""Tests for production_audit_patterns."""

import pytest

from capri_runtime import production_audit_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SURFACE, m.AREA_SECURITY, m.AREA_DATA,
        m.AREA_PAYMENTS, m.AREA_OPERATIONS, m.AREA_SCORING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SURFACE", "AREA_SECURITY", "AREA_DATA",
        "AREA_PAYMENTS", "AREA_OPERATIONS", "AREA_SCORING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Release surface establishes what is shipping and gathers the evidence base.') == m.AREA_SURFACE
    assert m.classify_pattern_area('Security and auth enforce server-side auth and prevent secret exposure.') == m.AREA_SECURITY
    assert m.classify_pattern_area('Data integrity stages migrations safely and makes writes idempotent.') == m.AREA_DATA
    assert m.classify_pattern_area('Payments webhooks verify webhook signatures and webhook idempotency.') == m.AREA_PAYMENTS
    assert m.classify_pattern_area('Operations readiness proves clean checkout startup with health checks.') == m.AREA_OPERATIONS
    assert m.classify_pattern_area('Scoring bands cap the score when launch blockers exist.') == m.AREA_SCORING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SURFACE) == m.IDIOMS[m.AREA_SURFACE]
    assert m.select_idiom(m.AREA_SECURITY) == m.IDIOMS[m.AREA_SECURITY]
    assert m.select_idiom(m.AREA_DATA) == m.IDIOMS[m.AREA_DATA]
    assert m.select_idiom(m.AREA_PAYMENTS) == m.IDIOMS[m.AREA_PAYMENTS]
    assert m.select_idiom(m.AREA_OPERATIONS) == m.IDIOMS[m.AREA_OPERATIONS]
    assert m.select_idiom(m.AREA_SCORING) == m.IDIOMS[m.AREA_SCORING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('unpinned remote scanner or package run as the default audit path', ['remote_scanner_default'])),
        (('repository data uploaded to external services without explicit approval', ['data_upload'])),
        (('score produced without naming the evidence checked', ['score_without_evidence'])),
        (('green ci treated as production readiness without risk review', ['green_ci_assumed'])),
        (('audit ending with a generic let me know closing', ['generic_ending'])),
        (('webhook payload parsed without signature verification', ['unverified_webhook'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Establish the release surface and gather local evidence before scoring; Enforce auth server-side and keep secrets out of bundles and logs; Stage destructive migrations safely and make writes and webhooks idempotent; Verify webhook signatures before parsing and separate test and live credentials; Prove clean-checkout startup and document deploy rollback and incident paths; Score to force prioritization and cap the score when blockers exist') == []


def test_review_is_frozen_dataclass():
    review = m.review_production_audit_code('Establish the release surface and gather local evidence before scoring; Enforce auth server-side and keep secrets out of bundles and logs; Stage destructive migrations safely and make writes and webhooks idempotent; Verify webhook signatures before parsing and separate test and live credentials; Prove clean-checkout startup and document deploy rollback and incident paths; Score to force prioritization and cap the score when blockers exist')
    assert review.area == m.classify_pattern_area('Establish the release surface and gather local evidence before scoring; Enforce auth server-side and keep secrets out of bundles and logs; Stage destructive migrations safely and make writes and webhooks idempotent; Verify webhook signatures before parsing and separate test and live credentials; Prove clean-checkout startup and document deploy rollback and incident paths; Score to force prioritization and cap the score when blockers exist')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_production_audit_code('Establish the release surface and gather local evidence before scoring; Enforce auth server-side and keep secrets out of bundles and logs; Stage destructive migrations safely and make writes and webhooks idempotent; Verify webhook signatures before parsing and separate test and live credentials; Prove clean-checkout startup and document deploy rollback and incident paths; Score to force prioritization and cap the score when blockers exist')
    out = m.format_review(review)
    assert "# Production Audit Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['unpinned remote scanner or package run as the default audit path', 'repository data uploaded to external services without explicit approval', 'score produced without naming the evidence checked', 'green ci treated as production readiness without risk review', 'audit ending with a generic let me know closing', 'webhook payload parsed without signature verification'])
    review = m.review_production_audit_code(code)
    assert set(review.anti_patterns) == {'remote_scanner_default', 'green_ci_assumed', 'unverified_webhook', 'score_without_evidence', 'generic_ending', 'data_upload'}


def test_production_audit_patterns_release_surface_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_release_surface_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_release_surface_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_production_audit_patterns_security_auth_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_security_auth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_security_auth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_production_audit_patterns_data_integrity_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_data_integrity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_data_integrity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_production_audit_patterns_payments_webhooks_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_payments_webhooks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_payments_webhooks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_production_audit_patterns_operations_readiness_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_operations_readiness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_operations_readiness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_production_audit_patterns_scoring_bands_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_scoring_bands_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_scoring_bands_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_production_audit_patterns_anti_remote_scanner_default_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_anti_remote_scanner_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_anti_remote_scanner_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_production_audit_patterns_anti_data_upload_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_anti_data_upload_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_anti_data_upload_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_production_audit_patterns_anti_score_without_evidence_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_anti_score_without_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_anti_score_without_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_production_audit_patterns_anti_green_ci_assumed_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_anti_green_ci_assumed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_anti_green_ci_assumed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_production_audit_patterns_anti_generic_ending_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_anti_generic_ending_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_anti_generic_ending_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_production_audit_patterns_anti_unverified_webhook_decision():
    import capri_runtime.production_audit_patterns as m
    r1 = m.production_audit_patterns_anti_unverified_webhook_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.production_audit_patterns_anti_unverified_webhook_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
