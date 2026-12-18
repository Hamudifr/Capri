"""Tests for ui_demo_patterns."""

import pytest

from capri_runtime import ui_demo_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_DISCOVER, m.AREA_REHEARSE, m.AREA_CURSOR,
        m.AREA_PACING, m.AREA_REVEAL, m.AREA_EXPORT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_DISCOVER", "AREA_REHEARSE", "AREA_CURSOR",
        "AREA_PACING", "AREA_REVEAL", "AREA_EXPORT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('run the discovery phase over the actual ui') == m.AREA_DISCOVER
    assert m.classify_pattern_area('run the rehearse phase with visible element checks') == m.AREA_REHEARSE
    assert m.classify_pattern_area('inject the cursor overlay before the first action') == m.AREA_CURSOR
    assert m.classify_pattern_area('control pacing with visible delays and pauses') == m.AREA_PACING
    assert m.classify_pattern_area('reveal content with subtitles and smooth scroll') == m.AREA_REVEAL
    assert m.classify_pattern_area('save the video to a stable output path') == m.AREA_EXPORT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_DISCOVER) == m.IDIOMS[m.AREA_DISCOVER]
    assert m.select_idiom(m.AREA_REHEARSE) == m.IDIOMS[m.AREA_REHEARSE]
    assert m.select_idiom(m.AREA_CURSOR) == m.IDIOMS[m.AREA_CURSOR]
    assert m.select_idiom(m.AREA_PACING) == m.IDIOMS[m.AREA_PACING]
    assert m.select_idiom(m.AREA_REVEAL) == m.IDIOMS[m.AREA_REVEAL]
    assert m.select_idiom(m.AREA_EXPORT) == m.IDIOMS[m.AREA_EXPORT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('the flow scripted before discovery of the actual ui', ['script_before_discover'])),
        (('the recording runs without a rehearsal pass', ['record_before_rehearse'])),
        (('the catch block swallows errors with no output', ['silent_catch'])),
        (('navigation happens and the re-injection step is skipped', ['cursor_not_reinjected'])),
        (('page screenshots are used to build the demo instead of a video', ['page_screenshot_instead'])),
        (('input types assumed without being discovered', ['assume_inputs_without_reading'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The rehearsal passes with all selectors, then the recording runs with a visible cursor and subtitle transitions.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_ui_demo_code('The rehearsal passes with all selectors, then the recording runs with a visible cursor and subtitle transitions.')
    assert review.area == m.classify_pattern_area('The rehearsal passes with all selectors, then the recording runs with a visible cursor and subtitle transitions.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_ui_demo_code('The rehearsal passes with all selectors, then the recording runs with a visible cursor and subtitle transitions.')
    out = m.format_review(review)
    assert "# UI Demo Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['the flow scripted before discovery of the actual ui', 'the recording runs without a rehearsal pass', 'the catch block swallows errors with no output', 'navigation happens and the re-injection step is skipped', 'page screenshots are used to build the demo instead of a video', 'input types assumed without being discovered'])
    review = m.review_ui_demo_code(code)
    assert set(review.anti_patterns) == {'record_before_rehearse', 'page_screenshot_instead', 'silent_catch', 'assume_inputs_without_reading', 'cursor_not_reinjected', 'script_before_discover'}


def test_ui_demo_patterns_discovery_phase_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_discovery_phase_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_discovery_phase_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_demo_patterns_rehearse_phase_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_rehearse_phase_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_rehearse_phase_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_demo_patterns_cursor_overlay_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_cursor_overlay_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_cursor_overlay_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_demo_patterns_pacing_control_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_pacing_control_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_pacing_control_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_demo_patterns_reveal_scripting_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_reveal_scripting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_reveal_scripting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_demo_patterns_export_saving_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_export_saving_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_export_saving_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_demo_patterns_anti_script_before_discover_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_anti_script_before_discover_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_anti_script_before_discover_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_demo_patterns_anti_record_before_rehearse_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_anti_record_before_rehearse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_anti_record_before_rehearse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_demo_patterns_anti_silent_catch_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_anti_silent_catch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_anti_silent_catch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_demo_patterns_anti_cursor_not_reinjected_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_anti_cursor_not_reinjected_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_anti_cursor_not_reinjected_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_demo_patterns_anti_page_screenshot_instead_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_anti_page_screenshot_instead_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_anti_page_screenshot_instead_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_demo_patterns_anti_assume_inputs_without_reading_decision():
    import capri_runtime.ui_demo_patterns as m
    r1 = m.ui_demo_patterns_anti_assume_inputs_without_reading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_demo_patterns_anti_assume_inputs_without_reading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
