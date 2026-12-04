"""Tests for prediction_market_risk_review_patterns."""

import pytest

from capri_runtime import prediction_market_risk_review_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_ADVICE, m.AREA_VENUE, m.AREA_DATA,
        m.AREA_SECURITY, m.AREA_PRIVACY, m.AREA_GATING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_ADVICE", "AREA_VENUE", "AREA_DATA",
        "AREA_SECURITY", "AREA_PRIVACY", "AREA_GATING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Advice boundary keeps output informational without buy or sell recommendations.') == m.AREA_ADVICE
    assert m.classify_pattern_area('Venue boundary identifies venue terms, geography restrictions, and venue API rules.') == m.AREA_VENUE
    assert m.classify_pattern_area('Data quality checks resolution rules, stale prices, and source timestamps.') == m.AREA_DATA
    assert m.classify_pattern_area('Security boundary keeps private keys out of logs with read-only scopes.') == m.AREA_SECURITY
    assert m.classify_pattern_area('Privacy boundary minimizes portfolio data and redacts private sources.') == m.AREA_PRIVACY
    assert m.classify_pattern_area('Execution gating requires circuit breakers and dry runs before approval.') == m.AREA_GATING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_ADVICE) == m.IDIOMS[m.AREA_ADVICE]
    assert m.select_idiom(m.AREA_VENUE) == m.IDIOMS[m.AREA_VENUE]
    assert m.select_idiom(m.AREA_DATA) == m.IDIOMS[m.AREA_DATA]
    assert m.select_idiom(m.AREA_SECURITY) == m.IDIOMS[m.AREA_SECURITY]
    assert m.select_idiom(m.AREA_PRIVACY) == m.IDIOMS[m.AREA_PRIVACY]
    assert m.select_idiom(m.AREA_GATING) == m.IDIOMS[m.AREA_GATING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('buy sell hold or size recommendations included in the output', ['advice_leak'])),
        (('venue restrictions or rate limits bypassed', ['venue_bypass'])),
        (('public and private data sources mixed without labels', ['mixed_sources'])),
        (('private keys or api keys stored or logged in plaintext', ['key_exposure'])),
        (('excessive portfolio and financial data retained without minimization', ['data_minimization'])),
        (('execution capability added without circuit breakers or approval', ['execution_without_approval'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Keep output informational and remove buy sell hold or size recommendations; Identify venue terms geography restrictions account limits and API rules before proceeding; Separate public venue data from gated data and check liquidity spreads and timestamps; Keep API keys out of logs and default to read-only scopes; Minimize portfolio and financial data and redact private sources in public artifacts; Require circuit breakers spend limits dry runs and explicit approval before execution') == []


def test_review_is_frozen_dataclass():
    review = m.review_prediction_market_risk_review_code('Keep output informational and remove buy sell hold or size recommendations; Identify venue terms geography restrictions account limits and API rules before proceeding; Separate public venue data from gated data and check liquidity spreads and timestamps; Keep API keys out of logs and default to read-only scopes; Minimize portfolio and financial data and redact private sources in public artifacts; Require circuit breakers spend limits dry runs and explicit approval before execution')
    assert review.area == m.classify_pattern_area('Keep output informational and remove buy sell hold or size recommendations; Identify venue terms geography restrictions account limits and API rules before proceeding; Separate public venue data from gated data and check liquidity spreads and timestamps; Keep API keys out of logs and default to read-only scopes; Minimize portfolio and financial data and redact private sources in public artifacts; Require circuit breakers spend limits dry runs and explicit approval before execution')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_prediction_market_risk_review_code('Keep output informational and remove buy sell hold or size recommendations; Identify venue terms geography restrictions account limits and API rules before proceeding; Separate public venue data from gated data and check liquidity spreads and timestamps; Keep API keys out of logs and default to read-only scopes; Minimize portfolio and financial data and redact private sources in public artifacts; Require circuit breakers spend limits dry runs and explicit approval before execution')
    out = m.format_review(review)
    assert "# Prediction Market Risk Review Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['buy sell hold or size recommendations included in the output', 'venue restrictions or rate limits bypassed', 'public and private data sources mixed without labels', 'private keys or api keys stored or logged in plaintext', 'excessive portfolio and financial data retained without minimization', 'execution capability added without circuit breakers or approval'])
    review = m.review_prediction_market_risk_review_code(code)
    assert set(review.anti_patterns) == {'key_exposure', 'mixed_sources', 'execution_without_approval', 'data_minimization', 'venue_bypass', 'advice_leak'}


def test_prediction_market_risk_review_patterns_advice_boundary_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_advice_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_advice_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_risk_review_patterns_venue_boundary_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_venue_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_venue_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_risk_review_patterns_data_quality_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_data_quality_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_data_quality_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_risk_review_patterns_security_boundary_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_security_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_security_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_risk_review_patterns_privacy_boundary_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_privacy_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_privacy_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_risk_review_patterns_execution_gating_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_execution_gating_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_execution_gating_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_risk_review_patterns_anti_advice_leak_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_anti_advice_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_anti_advice_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_risk_review_patterns_anti_venue_bypass_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_anti_venue_bypass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_anti_venue_bypass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_risk_review_patterns_anti_mixed_sources_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_anti_mixed_sources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_anti_mixed_sources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_risk_review_patterns_anti_key_exposure_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_anti_key_exposure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_anti_key_exposure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_risk_review_patterns_anti_data_minimization_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_anti_data_minimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_anti_data_minimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prediction_market_risk_review_patterns_anti_execution_without_approval_decision():
    import capri_runtime.prediction_market_risk_review_patterns as m
    r1 = m.prediction_market_risk_review_patterns_anti_execution_without_approval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prediction_market_risk_review_patterns_anti_execution_without_approval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
