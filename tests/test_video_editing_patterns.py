"""Tests for video_editing_patterns."""

import pytest

from capri_runtime import video_editing_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_ORGANIZE, m.AREA_CUT, m.AREA_COMPOSE,
        m.AREA_GENERATE, m.AREA_POLISH, m.AREA_REFRAME,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_ORGANIZE", "AREA_CUT", "AREA_COMPOSE",
        "AREA_GENERATE", "AREA_POLISH", "AREA_REFRAME",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('organize footage with edls and scene detection') == m.AREA_ORGANIZE
    assert m.classify_pattern_area('cut deterministically with ffmpeg on scene boundaries') == m.AREA_CUT
    assert m.classify_pattern_area('compose the explainer timeline in remotion') == m.AREA_COMPOSE
    assert m.classify_pattern_area('generate assets only where regeneration is reliable') == m.AREA_GENERATE
    assert m.classify_pattern_area('polish with captions and music in a human editor') == m.AREA_POLISH
    assert m.classify_pattern_area('reframe to each social platform recipe') == m.AREA_REFRAME


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_ORGANIZE) == m.IDIOMS[m.AREA_ORGANIZE]
    assert m.select_idiom(m.AREA_CUT) == m.IDIOMS[m.AREA_CUT]
    assert m.select_idiom(m.AREA_COMPOSE) == m.IDIOMS[m.AREA_COMPOSE]
    assert m.select_idiom(m.AREA_GENERATE) == m.IDIOMS[m.AREA_GENERATE]
    assert m.select_idiom(m.AREA_POLISH) == m.IDIOMS[m.AREA_POLISH]
    assert m.select_idiom(m.AREA_REFRAME) == m.IDIOMS[m.AREA_REFRAME]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('everything generated instead of edited with existing footage', ['everything_generated'])),
        (('an unscripted edit is done on a generation without a script', ['generate_then_edit'])),
        (('the timeline stream-copied instead of re-encoded', ['stream_copy_timeline'])),
        (('the import happens instead of a resize of the source', ['import_over_resize'])),
        (('the same format is used for every platform', ['one_format_for_all'])),
        (('trailing silence left in the final audio', ['silence_removal_skipped'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The footage is organized first, cut deterministically on scene boundaries, and reframed per platform recipe.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_video_editing_code('The footage is organized first, cut deterministically on scene boundaries, and reframed per platform recipe.')
    assert review.area == m.classify_pattern_area('The footage is organized first, cut deterministically on scene boundaries, and reframed per platform recipe.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_video_editing_code('The footage is organized first, cut deterministically on scene boundaries, and reframed per platform recipe.')
    out = m.format_review(review)
    assert "# Video Editing Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['everything generated instead of edited with existing footage', 'an unscripted edit is done on a generation without a script', 'the timeline stream-copied instead of re-encoded', 'the import happens instead of a resize of the source', 'the same format is used for every platform', 'trailing silence left in the final audio'])
    review = m.review_video_editing_code(code)
    assert set(review.anti_patterns) == {'silence_removal_skipped', 'import_over_resize', 'everything_generated', 'stream_copy_timeline', 'one_format_for_all', 'generate_then_edit'}


def test_video_editing_patterns_organization_edl_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_organization_edl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_organization_edl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_video_editing_patterns_deterministic_cut_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_deterministic_cut_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_deterministic_cut_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_video_editing_patterns_remotion_composition_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_remotion_composition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_remotion_composition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_video_editing_patterns_generated_assets_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_generated_assets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_generated_assets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_video_editing_patterns_human_polish_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_human_polish_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_human_polish_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_video_editing_patterns_social_reframe_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_social_reframe_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_social_reframe_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_video_editing_patterns_anti_everything_generated_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_anti_everything_generated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_anti_everything_generated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_video_editing_patterns_anti_generate_then_edit_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_anti_generate_then_edit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_anti_generate_then_edit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_video_editing_patterns_anti_stream_copy_timeline_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_anti_stream_copy_timeline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_anti_stream_copy_timeline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_video_editing_patterns_anti_import_over_resize_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_anti_import_over_resize_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_anti_import_over_resize_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_video_editing_patterns_anti_one_format_for_all_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_anti_one_format_for_all_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_anti_one_format_for_all_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_video_editing_patterns_anti_silence_removal_skipped_decision():
    import capri_runtime.video_editing_patterns as m
    r1 = m.video_editing_patterns_anti_silence_removal_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.video_editing_patterns_anti_silence_removal_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
