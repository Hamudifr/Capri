"""Tests for taste_patterns."""

import pytest

from capri_runtime import taste_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_GENRE, m.AREA_MOOD, m.AREA_PALETTE,
        m.AREA_GRAMMAR, m.AREA_BEAT, m.AREA_PIPELINE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_GENRE", "AREA_MOOD", "AREA_PALETTE",
        "AREA_GRAMMAR", "AREA_BEAT", "AREA_PIPELINE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('pick one primary genre family before rendering') == m.AREA_GENRE
    assert m.classify_pattern_area('distill the mood and grade system from reference reels') == m.AREA_MOOD
    assert m.classify_pattern_area('hold one vivid color per shot in the palette') == m.AREA_PALETTE
    assert m.classify_pattern_area('apply the editing grammar of hard cuts and macros') == m.AREA_GRAMMAR
    assert m.classify_pattern_area('lock every hard edge to the song tempo with beat math') == m.AREA_BEAT
    assert m.classify_pattern_area('chain the taste to distribution pipeline') == m.AREA_PIPELINE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_GENRE) == m.IDIOMS[m.AREA_GENRE]
    assert m.select_idiom(m.AREA_MOOD) == m.IDIOMS[m.AREA_MOOD]
    assert m.select_idiom(m.AREA_PALETTE) == m.IDIOMS[m.AREA_PALETTE]
    assert m.select_idiom(m.AREA_GRAMMAR) == m.IDIOMS[m.AREA_GRAMMAR]
    assert m.select_idiom(m.AREA_BEAT) == m.IDIOMS[m.AREA_BEAT]
    assert m.select_idiom(m.AREA_PIPELINE) == m.IDIOMS[m.AREA_PIPELINE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('taste direction decided only at the end after generations and edits', ['taste_decided_last'])),
        (('many looks used instead of one style across the piece', ['coherence_broken'])),
        (('a cut lands off the beat in the tempo section', ['cut_not_on_beat'])),
        (('the pipeline keeps every generation and generates extra material instead of editing', ['generate_not_edit'])),
        (('ui chrome and status bars left in the final frame', ['chrome_uncropped'])),
        (('mixed aspect ratios used in one timeline', ['mixed_aspect'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern("One look is executed across every shot and every hard cut snaps to the song's beat.") == ()


def test_review_is_frozen_dataclass():
    review = m.review_taste_code("One look is executed across every shot and every hard cut snaps to the song's beat.")
    assert review.area == m.classify_pattern_area("One look is executed across every shot and every hard cut snaps to the song's beat.")
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_taste_code("One look is executed across every shot and every hard cut snaps to the song's beat.")
    out = m.format_review(review)
    assert "# Taste Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['taste direction decided only at the end after generations and edits', 'many looks used instead of one style across the piece', 'a cut lands off the beat in the tempo section', 'the pipeline keeps every generation and generates extra material instead of editing', 'ui chrome and status bars left in the final frame', 'mixed aspect ratios used in one timeline'])
    review = m.review_taste_code(code)
    assert set(review.anti_patterns) == {'coherence_broken', 'mixed_aspect', 'cut_not_on_beat', 'generate_not_edit', 'taste_decided_last', 'chrome_uncropped'}


def test_taste_patterns_genre_selection_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_genre_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_genre_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_patterns_mood_system_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_mood_system_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_mood_system_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_patterns_palette_light_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_palette_light_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_palette_light_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_patterns_editing_grammar_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_editing_grammar_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_editing_grammar_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_patterns_beat_math_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_beat_math_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_beat_math_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_patterns_pipeline_chain_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_pipeline_chain_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_pipeline_chain_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_patterns_anti_taste_decided_last_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_anti_taste_decided_last_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_anti_taste_decided_last_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_patterns_anti_coherence_broken_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_anti_coherence_broken_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_anti_coherence_broken_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_patterns_anti_cut_not_on_beat_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_anti_cut_not_on_beat_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_anti_cut_not_on_beat_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_patterns_anti_generate_not_edit_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_anti_generate_not_edit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_anti_generate_not_edit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_patterns_anti_chrome_uncropped_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_anti_chrome_uncropped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_anti_chrome_uncropped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_patterns_anti_mixed_aspect_decision():
    import capri_runtime.taste_patterns as m
    r1 = m.taste_patterns_anti_mixed_aspect_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_patterns_anti_mixed_aspect_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
