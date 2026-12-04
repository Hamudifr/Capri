"""Tests for error_handling_patterns."""

import pytest

from capri_runtime import error_handling_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_TYPED, m.AREA_BOUNDARY, m.AREA_RETRY,
        m.AREA_CIRCUIT, m.AREA_MESSAGES, m.AREA_CONTRACT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_TYPED", "AREA_BOUNDARY", "AREA_RETRY",
        "AREA_CIRCUIT", "AREA_MESSAGES", "AREA_CONTRACT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Typed errors define error hierarchies with error codes and structured values.') == m.AREA_TYPED
    assert m.classify_pattern_area('Error boundaries fail fast and loudly at the boundary where errors occur.') == m.AREA_BOUNDARY
    assert m.classify_pattern_area('Retry logic uses bounded retries with exponential backoff strategy.') == m.AREA_RETRY
    assert m.classify_pattern_area('Circuit breakers guard unreliable external dependencies with failure thresholds.') == m.AREA_CIRCUIT
    assert m.classify_pattern_area('User messages show friendly text to users and log full developer context server-side.') == m.AREA_MESSAGES
    assert m.classify_pattern_area('Error contracts document every error code a client may receive in the API.') == m.AREA_CONTRACT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_TYPED) == m.IDIOMS[m.AREA_TYPED]
    assert m.select_idiom(m.AREA_BOUNDARY) == m.IDIOMS[m.AREA_BOUNDARY]
    assert m.select_idiom(m.AREA_RETRY) == m.IDIOMS[m.AREA_RETRY]
    assert m.select_idiom(m.AREA_CIRCUIT) == m.IDIOMS[m.AREA_CIRCUIT]
    assert m.select_idiom(m.AREA_MESSAGES) == m.IDIOMS[m.AREA_MESSAGES]
    assert m.select_idiom(m.AREA_CONTRACT) == m.IDIOMS[m.AREA_CONTRACT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('catch blocks that silently swallow errors without handling', ['swallow_errors'])),
        (('string error messages used instead of typed error values', ['string_errors'])),
        (('retries attempted without bounds or backoff strategy', ['unbounded_retry'])),
        (('developer error details exposed to end users', ['user_leak'])),
        (('error codes not documented for API consumers', ['missing_error_contract'])),
        (('errors propagating without boundary handling or circuit breakers', ['cascade_failure'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Errors are typed and surfaced at boundaries, retries are bounded with backoff, circuit breakers guard dependencies, and user messages stay friendly while full context is logged.') == []


def test_review_is_frozen_dataclass():
    review = m.review_error_handling_code('Errors are typed and surfaced at boundaries, retries are bounded with backoff, circuit breakers guard dependencies, and user messages stay friendly while full context is logged.')
    assert review.area == m.classify_pattern_area('Errors are typed and surfaced at boundaries, retries are bounded with backoff, circuit breakers guard dependencies, and user messages stay friendly while full context is logged.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_error_handling_code('Errors are typed and surfaced at boundaries, retries are bounded with backoff, circuit breakers guard dependencies, and user messages stay friendly while full context is logged.')
    out = m.format_review(review)
    assert "# Error Handling Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['catch blocks that silently swallow errors without handling', 'string error messages used instead of typed error values', 'retries attempted without bounds or backoff strategy', 'developer error details exposed to end users', 'error codes not documented for API consumers', 'errors propagating without boundary handling or circuit breakers'])
    review = m.review_error_handling_code(code)
    assert set(review.anti_patterns) == {'swallow_errors', 'missing_error_contract', 'user_leak', 'cascade_failure', 'string_errors', 'unbounded_retry'}


def test_error_handling_patterns_typed_errors_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_typed_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_typed_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_error_handling_patterns_error_boundaries_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_error_boundaries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_error_boundaries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_error_handling_patterns_retry_logic_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_retry_logic_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_retry_logic_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_error_handling_patterns_circuit_breakers_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_circuit_breakers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_circuit_breakers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_error_handling_patterns_user_messages_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_user_messages_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_user_messages_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_error_handling_patterns_error_contracts_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_error_contracts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_error_contracts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_error_handling_patterns_anti_swallow_errors_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_anti_swallow_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_anti_swallow_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_error_handling_patterns_anti_string_errors_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_anti_string_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_anti_string_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_error_handling_patterns_anti_unbounded_retry_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_anti_unbounded_retry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_anti_unbounded_retry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_error_handling_patterns_anti_user_leak_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_anti_user_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_anti_user_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_error_handling_patterns_anti_missing_error_contract_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_anti_missing_error_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_anti_missing_error_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_error_handling_patterns_anti_cascade_failure_decision():
    import capri_runtime.error_handling_patterns as m
    r1 = m.error_handling_patterns_anti_cascade_failure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.error_handling_patterns_anti_cascade_failure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
