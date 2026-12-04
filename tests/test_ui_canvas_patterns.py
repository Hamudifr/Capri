"""Tests for ui_canvas_patterns."""

import pytest

from capri_runtime import ui_canvas_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_MOCKUP, m.AREA_OPEN, m.AREA_FEEDBACK,
        m.AREA_APPLY, m.AREA_FINISH, m.AREA_LOOPBACK,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_MOCKUP", "AREA_OPEN", "AREA_FEEDBACK",
        "AREA_APPLY", "AREA_FINISH", "AREA_LOOPBACK",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('write one self-contained html mockup with real tokens') == m.AREA_MOCKUP
    assert m.classify_pattern_area('open the file and run the await loop in the background') == m.AREA_OPEN
    assert m.classify_pattern_area('answer chat feedback and acknowledge by id') == m.AREA_FEEDBACK
    assert m.classify_pattern_area('apply hand edits only from the payloads') == m.AREA_APPLY
    assert m.classify_pattern_area('diff the result and finish the port to the component') == m.AREA_FINISH
    assert m.classify_pattern_area('serve local files with a loopback-only server') == m.AREA_LOOPBACK


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_MOCKUP) == m.IDIOMS[m.AREA_MOCKUP]
    assert m.select_idiom(m.AREA_OPEN) == m.IDIOMS[m.AREA_OPEN]
    assert m.select_idiom(m.AREA_FEEDBACK) == m.IDIOMS[m.AREA_FEEDBACK]
    assert m.select_idiom(m.AREA_APPLY) == m.IDIOMS[m.AREA_APPLY]
    assert m.select_idiom(m.AREA_FINISH) == m.IDIOMS[m.AREA_FINISH]
    assert m.select_idiom(m.AREA_LOOPBACK) == m.IDIOMS[m.AREA_LOOPBACK]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (("the real app's url opened instead of a local mockup", ['real_app_url_opened'])),
        (('the mockup built with a framework build step', ['framework_build_mockup'])),
        (('pending edits from a chat item applied by the agent', ['pending_edits_doubled'])),
        (('a polling loop runs with a timeout rather than awaiting', ['polling_loop'])),
        (('a chat request left unanswered while the human watches', ['chat_left_unanswered'])),
        (('exported edited artifacts committed to the repository', ['edited_artifacts_committed'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The self-contained mockup is served locally, edited by hand in the canvas, and the port follows the export.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_ui_canvas_code('The self-contained mockup is served locally, edited by hand in the canvas, and the port follows the export.')
    assert review.area == m.classify_pattern_area('The self-contained mockup is served locally, edited by hand in the canvas, and the port follows the export.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_ui_canvas_code('The self-contained mockup is served locally, edited by hand in the canvas, and the port follows the export.')
    out = m.format_review(review)
    assert "# UI Canvas Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(["the real app's url opened instead of a local mockup", 'the mockup built with a framework build step', 'pending edits from a chat item applied by the agent', 'a polling loop runs with a timeout rather than awaiting', 'a chat request left unanswered while the human watches', 'exported edited artifacts committed to the repository'])
    review = m.review_ui_canvas_code(code)
    assert set(review.anti_patterns) == {'polling_loop', 'edited_artifacts_committed', 'framework_build_mockup', 'chat_left_unanswered', 'pending_edits_doubled', 'real_app_url_opened'}


def test_ui_canvas_patterns_mockup_write_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_mockup_write_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_mockup_write_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_canvas_patterns_open_listen_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_open_listen_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_open_listen_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_canvas_patterns_handle_feedback_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_handle_feedback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_handle_feedback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_canvas_patterns_apply_edits_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_apply_edits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_apply_edits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_canvas_patterns_finish_port_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_finish_port_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_finish_port_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_canvas_patterns_loopback_rules_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_loopback_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_loopback_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_canvas_patterns_anti_real_app_url_opened_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_anti_real_app_url_opened_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_anti_real_app_url_opened_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_canvas_patterns_anti_framework_build_mockup_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_anti_framework_build_mockup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_anti_framework_build_mockup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_canvas_patterns_anti_pending_edits_doubled_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_anti_pending_edits_doubled_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_anti_pending_edits_doubled_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_canvas_patterns_anti_polling_loop_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_anti_polling_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_anti_polling_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_canvas_patterns_anti_chat_left_unanswered_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_anti_chat_left_unanswered_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_anti_chat_left_unanswered_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_canvas_patterns_anti_edited_artifacts_committed_decision():
    import capri_runtime.ui_canvas_patterns as m
    r1 = m.ui_canvas_patterns_anti_edited_artifacts_committed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_canvas_patterns_anti_edited_artifacts_committed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
