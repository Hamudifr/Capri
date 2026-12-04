"""Tests for i18n_sync_patterns."""

import pytest

from capri_runtime import i18n_sync_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SOURCE, m.AREA_TERMS, m.AREA_SYNC,
        m.AREA_VALIDATION, m.AREA_MISSING, m.AREA_STALE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SOURCE", "AREA_TERMS", "AREA_SYNC",
        "AREA_VALIDATION", "AREA_MISSING", "AREA_STALE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Source key usage tracks source key usage and key lifecycle across locale files.') == m.AREA_SOURCE
    assert m.classify_pattern_area('Terminology management maintains a glossary for consistent project vocabulary.') == m.AREA_TERMS
    assert m.classify_pattern_area('Translation sync synchronizes locale files across all languages.') == m.AREA_SYNC
    assert m.classify_pattern_area('Focused validation validates translations with focused checks.') == m.AREA_VALIDATION
    assert m.classify_pattern_area('Missing keys detects and reports untranslated keys and missing translation keys.') == m.AREA_MISSING
    assert m.classify_pattern_area('Stale translations prunes stale translations and detects drift.') == m.AREA_STALE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SOURCE) == m.IDIOMS[m.AREA_SOURCE]
    assert m.select_idiom(m.AREA_TERMS) == m.IDIOMS[m.AREA_TERMS]
    assert m.select_idiom(m.AREA_SYNC) == m.IDIOMS[m.AREA_SYNC]
    assert m.select_idiom(m.AREA_VALIDATION) == m.IDIOMS[m.AREA_VALIDATION]
    assert m.select_idiom(m.AREA_MISSING) == m.IDIOMS[m.AREA_MISSING]
    assert m.select_idiom(m.AREA_STALE) == m.IDIOMS[m.AREA_STALE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('unused keys left in locale files without cleanup', ['orphan_keys'])),
        (('keys present in source but missing translations', ['missing_translation'])),
        (('same term translated inconsistently across locales', ['inconsistent_terminology'])),
        (('locale files synced manually instead of through tooling', ['manual_sync'])),
        (('keys added without validating the source string', ['unvalidated_source'])),
        (('stale translations left in locale files', ['stale_keys'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Locale files are synced through tooling, source keys are tracked and validated, terminology stays consistent, and stale or missing translations are reported.') == []


def test_review_is_frozen_dataclass():
    review = m.review_i18n_sync_code('Locale files are synced through tooling, source keys are tracked and validated, terminology stays consistent, and stale or missing translations are reported.')
    assert review.area == m.classify_pattern_area('Locale files are synced through tooling, source keys are tracked and validated, terminology stays consistent, and stale or missing translations are reported.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_i18n_sync_code('Locale files are synced through tooling, source keys are tracked and validated, terminology stays consistent, and stale or missing translations are reported.')
    out = m.format_review(review)
    assert "# i18n Sync Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['unused keys left in locale files without cleanup', 'keys present in source but missing translations', 'same term translated inconsistently across locales', 'locale files synced manually instead of through tooling', 'keys added without validating the source string', 'stale translations left in locale files'])
    review = m.review_i18n_sync_code(code)
    assert set(review.anti_patterns) == {'stale_keys', 'manual_sync', 'inconsistent_terminology', 'missing_translation', 'orphan_keys', 'unvalidated_source'}


def test_i18n_sync_patterns_source_key_usage_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_source_key_usage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_source_key_usage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_i18n_sync_patterns_terminology_management_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_terminology_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_terminology_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_i18n_sync_patterns_translation_sync_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_translation_sync_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_translation_sync_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_i18n_sync_patterns_focused_validation_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_focused_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_focused_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_i18n_sync_patterns_missing_keys_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_missing_keys_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_missing_keys_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_i18n_sync_patterns_stale_translations_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_stale_translations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_stale_translations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_i18n_sync_patterns_anti_orphan_keys_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_anti_orphan_keys_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_anti_orphan_keys_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_i18n_sync_patterns_anti_missing_translation_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_anti_missing_translation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_anti_missing_translation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_i18n_sync_patterns_anti_inconsistent_terminology_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_anti_inconsistent_terminology_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_anti_inconsistent_terminology_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_i18n_sync_patterns_anti_manual_sync_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_anti_manual_sync_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_anti_manual_sync_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_i18n_sync_patterns_anti_unvalidated_source_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_anti_unvalidated_source_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_anti_unvalidated_source_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_i18n_sync_patterns_anti_stale_keys_decision():
    import capri_runtime.i18n_sync_patterns as m
    r1 = m.i18n_sync_patterns_anti_stale_keys_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.i18n_sync_patterns_anti_stale_keys_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
