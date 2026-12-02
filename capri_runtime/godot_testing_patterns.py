"""Godot 4 testing patterns core (S432).

Deterministic, stdlib-only model of ECC's `godot-testing` skill: testing
Godot 4 GDScript projects (zero-dependency headless check scene, gdUnit4
and GUT suites, scene-runner tests, signal assertions, CI commands). The
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> testing area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (logic in Nodes, missing import step, mixing frameworks,
  non-headless tests, not freeing nodes, mocking the class under test,
  brittle assertions);
* ``GodotTestingReview`` / ``review_godot_testing_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_LOGIC", "AREA_SCENE", "AREA_CHECK_SCENE", "AREA_GDUNET4",
    "AREA_GUT", "AREA_CI", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "GodotTestingReview", "review_godot_testing_code", "format_review",
]

AREA_LOGIC = "logic_tests"
AREA_SCENE = "scene_tests"
AREA_CHECK_SCENE = "check_scene"
AREA_GDUNET4 = "gdunit4"
AREA_GUT = "gut"
AREA_CI = "ci_headless"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LOGIC: "layer-1 logic tests in RefCounted/Resource classes",
    AREA_SCENE: "layer-2 scene tests with a scene runner",
    AREA_CHECK_SCENE: "zero-dependency headless check scene",
    AREA_GDUNET4: "gdUnit4 suites, mocks, signal monitors",
    AREA_GUT: "GUT suites with autofree",
    AREA_CI: "headless CI commands (--import, --quit-after)",
}

IDIOMS: Dict[str, str] = {
    AREA_LOGIC: "Write most tests as headless logic tests in RefCounted/Resource classes",
    AREA_SCENE: "Use a scene runner to load scenes, drive input, and assert on nodes",
    AREA_CHECK_SCENE: "Use a check scene that sets the process exit code for CI",
    AREA_GDUNET4: "Use gdUnit4 fluent assertions, monitor_signals, and auto_free",
    AREA_GUT: "Use GUT with autofree and assert_eq",
    AREA_CI: "Run --import first, then headless tests; cache the .godot folder",
}


def _logic_in_nodes(code: str) -> bool:
    return bool(re.search(r"(?i)extends\s+(Node|Node2D|Node3D|CharacterBody2D)", code)) and bool(
        re.search(r"(?i)func\s+test_", code)
    )


def _missing_import_step(code: str) -> bool:
    return bool(re.search(r"(?i)godot\s+--headless", code)) and bool(
        re.search(r"(?i)res://tests|res://addons", code)
    ) and not bool(re.search(r"(?i)--import", code))


def _mixing_frameworks(code: str) -> bool:
    return bool(re.search(r"(?i)GdUnitTestSuite", code)) and bool(re.search(r"(?i)GutTest", code))


def _non_headless_tests(code: str) -> bool:
    return bool(re.search(r"(?i)simulate_(action|frames)", code)) and not bool(
        re.search(r"(?i)xvfb|virtual|headless", code)
    )


def _not_freeing_nodes(code: str) -> bool:
    return bool(re.search(r"(?i)(Node\.new|Node2D\.new|CharacterBody2D\.new)", code)) and bool(
        re.search(r"(?i)func\s+test_", code)
    ) and not bool(re.search(r"(?i)(auto_free|autofree|free\s*\(|queue_free)", code))


def _mocking_class_under_test(code: str) -> bool:
    return bool(re.search(r"(?i)mock\s*\(", code)) and bool(
        re.search(r"(?m)^\s*(class|class_name)\s+\w+", code)
    )


def _brittle_assertions(code: str) -> bool:
    return bool(re.search(r"(?i)assert.*[\"'].*[\"']", code)) and bool(
        re.search(r"(?i)func\s+test_", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "logic_in_nodes": "writing logic tests against Node classes",
    "missing_import_step": "running headless tests without the --import step",
    "mixing_frameworks": "mixing gdUnit4 and GUT frameworks",
    "non_headless_tests": "simulate_* tests without a display/xvfb",
    "not_freeing_nodes": "creating nodes in tests without freeing them",
    "mocking_class_under_test": "mocking the class under test",
    "brittle_assertions": "brittle string-based assertions",
}
_ANTI_CHECKS = {
    "logic_in_nodes": _logic_in_nodes,
    "missing_import_step": _missing_import_step,
    "mixing_frameworks": _mixing_frameworks,
    "non_headless_tests": _non_headless_tests,
    "not_freeing_nodes": _not_freeing_nodes,
    "mocking_class_under_test": _mocking_class_under_test,
    "brittle_assertions": _brittle_assertions,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_LOGIC: ("logic test", "refcounted", "resource class", "pure rules", "headless logic"),
        AREA_SCENE: ("scene test", "scene runner", "simulate", "loads a scene"),
        AREA_CHECK_SCENE: ("check scene", "zero-dependency", "verify_logic", "exit code"),
        AREA_GDUNET4: ("gdunit4", "gdunit", "monitor_signals", "fluent assertion"),
        AREA_GUT: ("gut", "guttest", "autofree"),
        AREA_CI: ("ci", "headless", "--import", "--quit-after", "import cache"),
    }
    for area in (AREA_LOGIC, AREA_SCENE, AREA_CHECK_SCENE, AREA_GDUNET4, AREA_GUT, AREA_CI):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_LOGIC


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_LOGIC])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class GodotTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_godot_testing_code(code: str) -> GodotTestingReview:
    area = classify_pattern_area(code)
    return GodotTestingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: GodotTestingReview) -> str:
    lines = ["# Godot Testing Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
