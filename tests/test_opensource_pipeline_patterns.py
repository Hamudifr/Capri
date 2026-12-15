"""Tests for opensource_pipeline_patterns."""

import pytest

from capri_runtime import opensource_pipeline_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_FORK, m.AREA_SANITIZE, m.AREA_PACKAGE,
        m.AREA_APPROVAL, m.AREA_SECRETS, m.AREA_STAGING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_FORK", "AREA_SANITIZE", "AREA_PACKAGE",
        "AREA_APPROVAL", "AREA_SECRETS", "AREA_STAGING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Forking forks the private project before release preparation.') == m.AREA_FORK
    assert m.classify_pattern_area('Sanitization runs the sanitizer as the safety gate before packaging.') == m.AREA_SANITIZE
    assert m.classify_pattern_area('Packaging packages the sanitized project for public release.') == m.AREA_PACKAGE
    assert m.classify_pattern_area('User approval requires user approval before pushing to GitHub.') == m.AREA_APPROVAL
    assert m.classify_pattern_area('Secret handling parameterizes secrets rather than deleting them.') == m.AREA_SECRETS
    assert m.classify_pattern_area('Staging review uses the staging directory for review before publishing.') == m.AREA_STAGING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_FORK) == m.IDIOMS[m.AREA_FORK]
    assert m.select_idiom(m.AREA_SANITIZE) == m.IDIOMS[m.AREA_SANITIZE]
    assert m.select_idiom(m.AREA_PACKAGE) == m.IDIOMS[m.AREA_PACKAGE]
    assert m.select_idiom(m.AREA_APPROVAL) == m.IDIOMS[m.AREA_APPROVAL]
    assert m.select_idiom(m.AREA_SECRETS) == m.IDIOMS[m.AREA_SECRETS]
    assert m.select_idiom(m.AREA_STAGING) == m.IDIOMS[m.AREA_STAGING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('code pushed to github without user approval', ['push_without_approval'])),
        (('sanitizer skipped during the open source pipeline', ['skip_sanitizer'])),
        (('pipeline proceeds after sanitizer failure without fixing critical findings', ['proceed_after_fail'])),
        (('pushed with multiple commits or uncommitted changes', ['multi_commit_push'])),
        (('env files pem files or credentials left in the staging directory', ['leftover_secrets'])),
        (('secrets deleted instead of parameterized preserving functionality', ['delete_secrets'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The open source pipeline forks the project, runs the sanitizer as the safety gate, packages the sanitized project, requires user approval before pushing, parameterizes secrets, and uses staging for review.') == []


def test_review_is_frozen_dataclass():
    review = m.review_opensource_pipeline_code('The open source pipeline forks the project, runs the sanitizer as the safety gate, packages the sanitized project, requires user approval before pushing, parameterizes secrets, and uses staging for review.')
    assert review.area == m.classify_pattern_area('The open source pipeline forks the project, runs the sanitizer as the safety gate, packages the sanitized project, requires user approval before pushing, parameterizes secrets, and uses staging for review.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_opensource_pipeline_code('The open source pipeline forks the project, runs the sanitizer as the safety gate, packages the sanitized project, requires user approval before pushing, parameterizes secrets, and uses staging for review.')
    out = m.format_review(review)
    assert "# Open Source Pipeline Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['code pushed to github without user approval', 'sanitizer skipped during the open source pipeline', 'pipeline proceeds after sanitizer failure without fixing critical findings', 'pushed with multiple commits or uncommitted changes', 'env files pem files or credentials left in the staging directory', 'secrets deleted instead of parameterized preserving functionality'])
    review = m.review_opensource_pipeline_code(code)
    assert set(review.anti_patterns) == {'proceed_after_fail', 'push_without_approval', 'delete_secrets', 'skip_sanitizer', 'multi_commit_push', 'leftover_secrets'}


def test_opensource_pipeline_patterns_forking_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_forking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_forking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_opensource_pipeline_patterns_sanitization_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_sanitization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_sanitization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_opensource_pipeline_patterns_packaging_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_packaging_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_packaging_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_opensource_pipeline_patterns_user_approval_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_user_approval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_user_approval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_opensource_pipeline_patterns_secret_handling_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_secret_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_secret_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_opensource_pipeline_patterns_staging_review_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_staging_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_staging_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_opensource_pipeline_patterns_anti_push_without_approval_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_anti_push_without_approval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_anti_push_without_approval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_opensource_pipeline_patterns_anti_skip_sanitizer_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_anti_skip_sanitizer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_anti_skip_sanitizer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_opensource_pipeline_patterns_anti_proceed_after_fail_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_anti_proceed_after_fail_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_anti_proceed_after_fail_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_opensource_pipeline_patterns_anti_multi_commit_push_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_anti_multi_commit_push_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_anti_multi_commit_push_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_opensource_pipeline_patterns_anti_leftover_secrets_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_anti_leftover_secrets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_anti_leftover_secrets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_opensource_pipeline_patterns_anti_delete_secrets_decision():
    import capri_runtime.opensource_pipeline_patterns as m
    r1 = m.opensource_pipeline_patterns_anti_delete_secrets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opensource_pipeline_patterns_anti_delete_secrets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
