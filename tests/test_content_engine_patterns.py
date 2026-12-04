"""Tests for content_engine_patterns."""

import pytest

from capri_runtime import content_engine_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SOURCE, m.AREA_VOICE, m.AREA_FORMAT,
        m.AREA_STRIP, m.AREA_GATE, m.AREA_DELIVER,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SOURCE", "AREA_VOICE", "AREA_FORMAT",
        "AREA_STRIP", "AREA_GATE", "AREA_DELIVER",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('identify the source material before drafting') == m.AREA_SOURCE
    assert m.classify_pattern_area('build the voice profile from real examples') == m.AREA_VOICE
    assert m.classify_pattern_area('adapt the format to each platform') == m.AREA_FORMAT
    assert m.classify_pattern_area('strip platform slop and filler from drafts') == m.AREA_STRIP
    assert m.classify_pattern_area('run the quality gate before delivering') == m.AREA_GATE
    assert m.classify_pattern_area('return platform-native drafts with a core angle') == m.AREA_DELIVER


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SOURCE) == m.IDIOMS[m.AREA_SOURCE]
    assert m.select_idiom(m.AREA_VOICE) == m.IDIOMS[m.AREA_VOICE]
    assert m.select_idiom(m.AREA_FORMAT) == m.IDIOMS[m.AREA_FORMAT]
    assert m.select_idiom(m.AREA_STRIP) == m.IDIOMS[m.AREA_STRIP]
    assert m.select_idiom(m.AREA_GATE) == m.IDIOMS[m.AREA_GATE]
    assert m.select_idiom(m.AREA_DELIVER) == m.IDIOMS[m.AREA_DELIVER]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('content built from generic post formulas instead of source material', ['generic_formula'])),
        (('the author voice flattened into platform stereotype slop', ['platform_slop'])),
        (('generic hype language left in the final drafts', ['hype_language'])),
        (('engagement bait added without explicit user request', ['engagement_bait'])),
        (('the same copy reused across platforms without adaptation', ['duplicate_copy'])),
        (('a call to action included without being earned and approved', ['unearned_cta'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The drafts are built from source material, adapted per platform, and pass the quality gate before delivery.') == []


def test_review_is_frozen_dataclass():
    review = m.review_content_engine_code('The drafts are built from source material, adapted per platform, and pass the quality gate before delivery.')
    assert review.area == m.classify_pattern_area('The drafts are built from source material, adapted per platform, and pass the quality gate before delivery.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_content_engine_code('The drafts are built from source material, adapted per platform, and pass the quality gate before delivery.')
    out = m.format_review(review)
    assert "# Content Engine Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['content built from generic post formulas instead of source material', 'the author voice flattened into platform stereotype slop', 'generic hype language left in the final drafts', 'engagement bait added without explicit user request', 'the same copy reused across platforms without adaptation', 'a call to action included without being earned and approved'])
    review = m.review_content_engine_code(code)
    assert set(review.anti_patterns) == {'duplicate_copy', 'hype_language', 'unearned_cta', 'platform_slop', 'generic_formula', 'engagement_bait'}


def test_content_engine_patterns_identify_source_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_identify_source_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_identify_source_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_engine_patterns_voice_profile_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_voice_profile_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_voice_profile_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_engine_patterns_adapt_format_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_adapt_format_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_adapt_format_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_engine_patterns_strip_filler_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_strip_filler_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_strip_filler_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_engine_patterns_quality_gate_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_quality_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_quality_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_engine_patterns_deliver_drafts_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_deliver_drafts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_deliver_drafts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_engine_patterns_anti_generic_formula_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_anti_generic_formula_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_anti_generic_formula_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_engine_patterns_anti_platform_slop_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_anti_platform_slop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_anti_platform_slop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_engine_patterns_anti_hype_language_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_anti_hype_language_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_anti_hype_language_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_engine_patterns_anti_engagement_bait_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_anti_engagement_bait_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_anti_engagement_bait_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_engine_patterns_anti_duplicate_copy_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_anti_duplicate_copy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_anti_duplicate_copy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_content_engine_patterns_anti_unearned_cta_decision():
    import capri_runtime.content_engine_patterns as m
    r1 = m.content_engine_patterns_anti_unearned_cta_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.content_engine_patterns_anti_unearned_cta_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
