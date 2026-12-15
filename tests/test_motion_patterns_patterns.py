"""Tests for capri_runtime.motion_patterns_patterns (S468)."""

import dataclasses

import pytest

from capri_runtime.motion_patterns_patterns import (
    AREA_EXIT, AREA_LAYOUT, AREA_MODAL, AREA_PRESENCE, AREA_STAGGER,
    AREA_TRANSITION, ANTI_PATTERNS, PATTERN_AREAS, MotionPatternsReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_motion_patterns_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("animatepresence conditional render", AREA_PRESENCE),
    ("exit animations", AREA_EXIT),
    ("page transitions", AREA_TRANSITION),
    ("layout animations", AREA_LAYOUT),
    ("stagger", AREA_STAGGER),
    ("modal a11y", AREA_MODAL),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_presence():
    assert classify_pattern_area("unrelated") == AREA_PRESENCE


@pytest.mark.parametrize("area", [AREA_PRESENCE, AREA_EXIT, AREA_TRANSITION, AREA_LAYOUT, AREA_STAGGER, AREA_MODAL])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_missing_presence():
    code = "{show && <motion.div initial={{opacity:0}} animate={{opacity:1}} />}\n"
    assert "missing_animate_presence" in detect_anti_pattern(code)


def test_detect_missing_exit():
    code = "<motion.div initial={{opacity:0}} animate={{opacity:1}} />\n"
    assert "missing_exit" in detect_anti_pattern(code)


def test_detect_no_mode_wait():
    code = "page transition AnimatePresence mode='sync'\n"
    assert "no_mode_wait" in detect_anti_pattern(code)


def test_detect_modal_without_a11y():
    code = "function Modal() { return <div role='none'>{content}</div>; }\n"
    assert "modal_without_a11y" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "<AnimatePresence mode='wait'>\n"
        "  <motion.div key={id} initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0}} />\n"
        "</AnimatePresence>\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_motion_patterns_code("<motion.div initial={{opacity:0}} animate={{opacity:1}} />")
    assert isinstance(review, MotionPatternsReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Motion Patterns Review" in out


def test_review_dataclass_is_frozen():
    review = review_motion_patterns_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_motion_patterns_patterns_animate_presence_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_animate_presence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_animate_presence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_exit_animations_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_exit_animations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_exit_animations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_page_transitions_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_page_transitions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_page_transitions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_layout_animations_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_layout_animations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_layout_animations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_stagger_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_stagger_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_stagger_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_modal_a11y_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_modal_a11y_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_modal_a11y_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_anti_missing_animate_presence_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_anti_missing_animate_presence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_anti_missing_animate_presence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_anti_missing_exit_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_anti_missing_exit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_anti_missing_exit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_anti_no_mode_wait_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_anti_no_mode_wait_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_anti_no_mode_wait_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_anti_layout_on_large_subtree_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_anti_layout_on_large_subtree_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_anti_layout_on_large_subtree_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_anti_stagger_out_of_range_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_anti_stagger_out_of_range_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_anti_stagger_out_of_range_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_anti_modal_without_a11y_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_anti_modal_without_a11y_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_anti_modal_without_a11y_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_patterns_patterns_anti_no_viewport_once_decision():
    import capri_runtime.motion_patterns_patterns as m
    r1 = m.motion_patterns_patterns_anti_no_viewport_once_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_patterns_patterns_anti_no_viewport_once_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
