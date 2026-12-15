"""Tests for capri_runtime.motion_advanced_patterns (S469)."""

import dataclasses

import pytest

from capri_runtime.motion_advanced_patterns import (
    AREA_ANIMATES, AREA_DRAG, AREA_GESTURES, AREA_HOOKS, AREA_SVG, AREA_TEXT,
    ANTI_PATTERNS, PATTERN_AREAS, MotionAdvancedReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_motion_advanced_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("drag and drop", AREA_DRAG),
    ("gestures swipe", AREA_GESTURES),
    ("text animations", AREA_TEXT),
    ("svg animation", AREA_SVG),
    ("custom hooks", AREA_HOOKS),
    ("useAnimate imperative sequence", AREA_ANIMATES),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_drag():
    assert classify_pattern_area("unrelated") == AREA_DRAG


@pytest.mark.parametrize("area", [AREA_DRAG, AREA_GESTURES, AREA_TEXT, AREA_SVG, AREA_HOOKS, AREA_ANIMATES])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_drag_not_touch_tested():
    code = "<motion.div drag onDragEnd={handleEnd} />\n"
    assert "drag_not_touch_tested" in detect_anti_pattern(code)


def test_detect_infinite_not_paused():
    code = "<motion.div animate={{ rotate: 360 }} transition={{ repeat: Infinity }} />\n"
    assert "infinite_not_paused" in detect_anti_pattern(code)


def test_detect_no_hook_cleanup():
    code = "useEffect(() => { window.addEventListener('scroll', onScroll); }, []);\n"
    assert "no_hook_cleanup" in detect_anti_pattern(code)


def test_detect_scope_not_attached():
    code = "const [scope, animate] = useAnimate();\nanimate('x', 100);\n"
    assert "scope_ref_not_attached" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "const x = useMotionValue(0)\n"
        "useEffect(() => {\n"
        "  const h = () => {}; window.addEventListener('scroll', h)\n"
        "  return () => window.removeEventListener('scroll', h)\n"
        "}, [])\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_motion_advanced_code("<motion.div drag onDragEnd={handleEnd} />")
    assert isinstance(review, MotionAdvancedReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Motion Advanced Review" in out


def test_review_dataclass_is_frozen():
    review = review_motion_advanced_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_motion_advanced_patterns_drag_and_drop_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_drag_and_drop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_drag_and_drop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_gestures_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_gestures_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_gestures_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_text_animations_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_text_animations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_text_animations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_svg_animation_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_svg_animation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_svg_animation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_custom_hooks_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_custom_hooks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_custom_hooks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_use_animate_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_use_animate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_use_animate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_anti_drag_not_touch_tested_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_anti_drag_not_touch_tested_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_anti_drag_not_touch_tested_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_anti_infinite_not_paused_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_anti_infinite_not_paused_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_anti_infinite_not_paused_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_anti_inferred_swipe_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_anti_inferred_swipe_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_anti_inferred_swipe_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_anti_scope_ref_not_attached_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_anti_scope_ref_not_attached_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_anti_scope_ref_not_attached_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_anti_motion_value_recreated_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_anti_motion_value_recreated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_anti_motion_value_recreated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_anti_no_hook_cleanup_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_anti_no_hook_cleanup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_anti_no_hook_cleanup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_advanced_patterns_anti_unequal_path_commands_decision():
    import capri_runtime.motion_advanced_patterns as m
    r1 = m.motion_advanced_patterns_anti_unequal_path_commands_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_advanced_patterns_anti_unequal_path_commands_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
