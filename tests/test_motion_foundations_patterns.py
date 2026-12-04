"""Tests for capri_runtime.motion_foundations_patterns (S467)."""

import dataclasses

import pytest

from capri_runtime.motion_foundations_patterns import (
    AREA_A11Y, AREA_GATES, AREA_PERF, AREA_SPRINGS, AREA_SSR, AREA_TOKENS,
    ANTI_PATTERNS, PATTERN_AREAS, MotionFoundationsReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_motion_foundations_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("motion tokens", AREA_TOKENS),
    ("spring presets", AREA_SPRINGS),
    ("performance rules", AREA_PERF),
    ("accessibility", AREA_A11Y),
    ("ssr safety", AREA_SSR),
    ("animation gates", AREA_GATES),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_tokens():
    assert classify_pattern_area("unrelated") == AREA_TOKENS


@pytest.mark.parametrize("area", [AREA_TOKENS, AREA_SPRINGS, AREA_PERF, AREA_A11Y, AREA_SSR, AREA_GATES])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_framer_import():
    code = "import { motion } from 'framer-motion';\n"
    assert "framer_motion_import" in detect_anti_pattern(code)


def test_detect_animating_layout():
    code = "animate={{ width: 100, height: 50 }}\n"
    assert "animating_layout" in detect_anti_pattern(code)


def test_detect_missing_use_client():
    code = "import { motion } from 'motion/react';\nexport function Btn() { }\n"
    assert "missing_use_client" in detect_anti_pattern(code)


def test_detect_inline_springs():
    code = "transition={{ stiffness: 300, damping: 30 }}\n"
    assert "inline_springs" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "'use client'\n"
        "import { motion } from 'motion/react'\n"
        "import { springs, motionTokens } from '@/lib/motion-tokens'\n"
        "transition={springs.snappy}\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_motion_foundations_code("import { motion } from 'framer-motion';")
    assert isinstance(review, MotionFoundationsReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Motion Foundations Review" in out


def test_review_dataclass_is_frozen():
    review = review_motion_foundations_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_motion_foundations_patterns_motion_tokens_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_motion_tokens_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_motion_tokens_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_spring_presets_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_spring_presets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_spring_presets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_performance_rules_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_performance_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_performance_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_accessibility_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_accessibility_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_accessibility_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_ssr_safety_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_ssr_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_ssr_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_animation_gates_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_animation_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_animation_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_anti_framer_motion_import_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_anti_framer_motion_import_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_anti_framer_motion_import_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_anti_initial_mismatch_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_anti_initial_mismatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_anti_initial_mismatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_anti_animating_layout_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_anti_animating_layout_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_anti_animating_layout_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_anti_hardcoded_durations_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_anti_hardcoded_durations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_anti_hardcoded_durations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_anti_inline_springs_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_anti_inline_springs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_anti_inline_springs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_anti_missing_use_client_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_anti_missing_use_client_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_anti_missing_use_client_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_motion_foundations_patterns_anti_window_at_module_level_decision():
    import capri_runtime.motion_foundations_patterns as m
    r1 = m.motion_foundations_patterns_anti_window_at_module_level_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.motion_foundations_patterns_anti_window_at_module_level_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
