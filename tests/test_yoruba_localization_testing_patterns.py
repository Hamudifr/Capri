"""Tests for yoruba_localization_testing_patterns."""

import pytest

from capri_runtime import yoruba_localization_testing_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_ORTHOGRAPHY, m.AREA_RENDERING, m.AREA_SEMANTICS,
        m.AREA_FALLBACK, m.AREA_REVIEW, m.AREA_REMEDIATION,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_ORTHOGRAPHY", "AREA_RENDERING", "AREA_SEMANTICS",
        "AREA_FALLBACK", "AREA_REVIEW", "AREA_REMEDIATION",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('verify yoruba orthography with diacritics') == m.AREA_ORTHOGRAPHY
    assert m.classify_pattern_area('verify rendering and glyph support for the language') == m.AREA_RENDERING
    assert m.classify_pattern_area('review semantic accuracy of the translation') == m.AREA_SEMANTICS
    assert m.classify_pattern_area('use english fallback for untranslated strings') == m.AREA_FALLBACK
    assert m.classify_pattern_area('run fluent speaker review before release') == m.AREA_REVIEW
    assert m.classify_pattern_area('apply remediation and rerun visual checks') == m.AREA_REMEDIATION


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_ORTHOGRAPHY) == m.IDIOMS[m.AREA_ORTHOGRAPHY]
    assert m.select_idiom(m.AREA_RENDERING) == m.IDIOMS[m.AREA_RENDERING]
    assert m.select_idiom(m.AREA_SEMANTICS) == m.IDIOMS[m.AREA_SEMANTICS]
    assert m.select_idiom(m.AREA_FALLBACK) == m.IDIOMS[m.AREA_FALLBACK]
    assert m.select_idiom(m.AREA_REVIEW) == m.IDIOMS[m.AREA_REVIEW]
    assert m.select_idiom(m.AREA_REMEDIATION) == m.IDIOMS[m.AREA_REMEDIATION]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('diacritics or tone marks stripped for display', ['diacritics_stripped'])),
        (('an untranslated placeholder shipped in yoruba', ['placeholder_untranslated'])),
        (('unreviewed auto-translation shipped', ['auto_translation_shipped'])),
        (('rtl layout is assumed for the yoruba interface', ['rtl_layout_assumption'])),
        (('a literal word-for-word translation used', ['literal_translation'])),
        (('fonts or rendering not tested for yoruba characters', ['font_not_tested'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The yoruba strings keep their diacritics, the rendering is verified, and a fluent speaker reviews before release.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_yoruba_localization_testing_code('The yoruba strings keep their diacritics, the rendering is verified, and a fluent speaker reviews before release.')
    assert review.area == m.classify_pattern_area('The yoruba strings keep their diacritics, the rendering is verified, and a fluent speaker reviews before release.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_yoruba_localization_testing_code('The yoruba strings keep their diacritics, the rendering is verified, and a fluent speaker reviews before release.')
    out = m.format_review(review)
    assert "# Yoruba Localization Testing Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['diacritics or tone marks stripped for display', 'an untranslated placeholder shipped in yoruba', 'unreviewed auto-translation shipped', 'rtl layout is assumed for the yoruba interface', 'a literal word-for-word translation used', 'fonts or rendering not tested for yoruba characters'])
    review = m.review_yoruba_localization_testing_code(code)
    assert set(review.anti_patterns) == {'placeholder_untranslated', 'diacritics_stripped', 'auto_translation_shipped', 'font_not_tested', 'literal_translation', 'rtl_layout_assumption'}


def test_yoruba_localization_testing_patterns_yoruba_orthography_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_yoruba_orthography_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_yoruba_orthography_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_yoruba_localization_testing_patterns_rendering_verification_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_rendering_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_rendering_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_yoruba_localization_testing_patterns_semantic_accuracy_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_semantic_accuracy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_semantic_accuracy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_yoruba_localization_testing_patterns_english_fallback_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_english_fallback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_english_fallback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_yoruba_localization_testing_patterns_fluent_speaker_review_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_fluent_speaker_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_fluent_speaker_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_yoruba_localization_testing_patterns_remediation_process_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_remediation_process_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_remediation_process_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_yoruba_localization_testing_patterns_anti_diacritics_stripped_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_anti_diacritics_stripped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_anti_diacritics_stripped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_yoruba_localization_testing_patterns_anti_placeholder_untranslated_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_anti_placeholder_untranslated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_anti_placeholder_untranslated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_yoruba_localization_testing_patterns_anti_auto_translation_shipped_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_anti_auto_translation_shipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_anti_auto_translation_shipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_yoruba_localization_testing_patterns_anti_rtl_layout_assumption_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_anti_rtl_layout_assumption_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_anti_rtl_layout_assumption_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_yoruba_localization_testing_patterns_anti_literal_translation_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_anti_literal_translation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_anti_literal_translation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_yoruba_localization_testing_patterns_anti_font_not_tested_decision():
    import capri_runtime.yoruba_localization_testing_patterns as m
    r1 = m.yoruba_localization_testing_patterns_anti_font_not_tested_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.yoruba_localization_testing_patterns_anti_font_not_tested_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
