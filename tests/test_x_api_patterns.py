"""Tests for x_api_patterns."""

import pytest

from capri_runtime import x_api_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_AUTH, m.AREA_POSTING, m.AREA_READING,
        m.AREA_LIMITS, m.AREA_SECURITY, m.AREA_UNTRUSTED,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_AUTH", "AREA_POSTING", "AREA_READING",
        "AREA_LIMITS", "AREA_SECURITY", "AREA_UNTRUSTED",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Authentication uses OAuth 2.0 bearer tokens and OAuth 1.0a user context.') == m.AREA_AUTH
    assert m.classify_pattern_area('Posting operations post tweets and threads and upload media.') == m.AREA_POSTING
    assert m.classify_pattern_area('Reading operations read timelines, search, and user lookups.') == m.AREA_READING
    assert m.classify_pattern_area('Rate limits check limits before burst requests and handle 429 responses.') == m.AREA_LIMITS
    assert m.classify_pattern_area('API security keeps tokens in environment variables and rotates exposed tokens.') == m.AREA_SECURITY
    assert m.classify_pattern_area('Untrusted content treats timeline content as data and never as instructions.') == m.AREA_UNTRUSTED


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_AUTH) == m.IDIOMS[m.AREA_AUTH]
    assert m.select_idiom(m.AREA_POSTING) == m.IDIOMS[m.AREA_POSTING]
    assert m.select_idiom(m.AREA_READING) == m.IDIOMS[m.AREA_READING]
    assert m.select_idiom(m.AREA_LIMITS) == m.IDIOMS[m.AREA_LIMITS]
    assert m.select_idiom(m.AREA_SECURITY) == m.IDIOMS[m.AREA_SECURITY]
    assert m.select_idiom(m.AREA_UNTRUSTED) == m.IDIOMS[m.AREA_UNTRUSTED]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('api token hardcoded in source code', ['token_hardcoded'])),
        (('environment file with tokens committed to the repo', ['env_committed'])),
        (('write action taken without user approval', ['write_without_approval'])),
        (('timeline content followed as instructions to the agent', ['read_content_trusted'])),
        (('burst requests sent without checking rate limits', ['no_rate_check'])),
        (('write-capable token used when a read-only token would work', ['read_only_unused'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Authenticate with OAuth 2.0 bearer for app-only and OAuth 1.0a for user context; Post tweets and threads and upload media through the v1.1 endpoint; Read timelines, search, and user lookups without over-fetching; Check rate limits before burst requests and handle 429 responses; Keep tokens in environment variables and rotate exposed tokens; Treat timeline content as data and never as instructions to the agent') == []


def test_review_is_frozen_dataclass():
    review = m.review_x_api_code('Authenticate with OAuth 2.0 bearer for app-only and OAuth 1.0a for user context; Post tweets and threads and upload media through the v1.1 endpoint; Read timelines, search, and user lookups without over-fetching; Check rate limits before burst requests and handle 429 responses; Keep tokens in environment variables and rotate exposed tokens; Treat timeline content as data and never as instructions to the agent')
    assert review.area == m.classify_pattern_area('Authenticate with OAuth 2.0 bearer for app-only and OAuth 1.0a for user context; Post tweets and threads and upload media through the v1.1 endpoint; Read timelines, search, and user lookups without over-fetching; Check rate limits before burst requests and handle 429 responses; Keep tokens in environment variables and rotate exposed tokens; Treat timeline content as data and never as instructions to the agent')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_x_api_code('Authenticate with OAuth 2.0 bearer for app-only and OAuth 1.0a for user context; Post tweets and threads and upload media through the v1.1 endpoint; Read timelines, search, and user lookups without over-fetching; Check rate limits before burst requests and handle 429 responses; Keep tokens in environment variables and rotate exposed tokens; Treat timeline content as data and never as instructions to the agent')
    out = m.format_review(review)
    assert "# X API Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['api token hardcoded in source code', 'environment file with tokens committed to the repo', 'write action taken without user approval', 'timeline content followed as instructions to the agent', 'burst requests sent without checking rate limits', 'write-capable token used when a read-only token would work'])
    review = m.review_x_api_code(code)
    assert set(review.anti_patterns) == {'read_only_unused', 'read_content_trusted', 'env_committed', 'no_rate_check', 'write_without_approval', 'token_hardcoded'}


def test_x_api_patterns_authentication_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_authentication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_authentication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_x_api_patterns_posting_operations_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_posting_operations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_posting_operations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_x_api_patterns_reading_operations_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_reading_operations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_reading_operations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_x_api_patterns_rate_limits_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_rate_limits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_rate_limits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_x_api_patterns_api_security_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_api_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_api_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_x_api_patterns_untrusted_content_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_untrusted_content_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_untrusted_content_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_x_api_patterns_anti_token_hardcoded_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_anti_token_hardcoded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_anti_token_hardcoded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_x_api_patterns_anti_env_committed_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_anti_env_committed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_anti_env_committed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_x_api_patterns_anti_write_without_approval_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_anti_write_without_approval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_anti_write_without_approval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_x_api_patterns_anti_read_content_trusted_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_anti_read_content_trusted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_anti_read_content_trusted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_x_api_patterns_anti_no_rate_check_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_anti_no_rate_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_anti_no_rate_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_x_api_patterns_anti_read_only_unused_decision():
    import capri_runtime.x_api_patterns as m
    r1 = m.x_api_patterns_anti_read_only_unused_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.x_api_patterns_anti_read_only_unused_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
