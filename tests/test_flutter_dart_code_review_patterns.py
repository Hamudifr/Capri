"""Tests for capri_runtime.flutter_dart_code_review_patterns (S595)."""

import dataclasses

import pytest

from capri_runtime.flutter_dart_code_review_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_DART, AREA_PERFORMANCE,
    AREA_SECURITY, AREA_STATE, AREA_TESTING, AREA_WIDGETS,
    FlutterDartCodeReviewReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_flutter_dart_code_review_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("stateless widget composition patterns", AREA_WIDGETS),
    ("dart idioms and lint analyzer rules", AREA_DART),
    ("state management with provider bloc", AREA_STATE),
    ("performance with listview.builder and cache", AREA_PERFORMANCE),
    ("test coverage for the build", AREA_TESTING),
    ("security with secret storage handling", AREA_SECURITY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_widget():
    assert classify_pattern_area("unrelated") == AREA_WIDGETS


@pytest.mark.parametrize("area", [AREA_DART, AREA_PERFORMANCE, AREA_SECURITY, AREA_STATE, AREA_TESTING, AREA_WIDGETS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_WIDGETS)


@pytest.mark.parametrize("anti,code", [
    ("build_logic", "put build logic in the widget body"),
    ("boolean_flags", "boolean flags with multiple meanings"),
    ("root_setstate", "setstate called from the root widget"),
    ("no_dispose", "timer never disposed in dispose"),
    ("unkeyed_list", "list items without keys"),
    ("unsafe_storage", "secrets stored in plain text shared prefs"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "build_logic": "layout code kept out of the widget body",
        "boolean_flags": "flags with per case treatment",
        "root_setstate": "setstate pushed down into widgets",
        "no_dispose": "dispose disposed in dispose lifecycle",
        "unkeyed_list": "keys provided for list items",
        "unsafe_storage": "secrets moved out of shared prefs",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_flutter_dart_code_review_code("stateless widget composition patterns")
    assert isinstance(review, FlutterDartCodeReviewReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SECURITY


def test_review_clean_code_no_anti_patterns():
    review = review_flutter_dart_code_review_code("layout code kept out of the widget body")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_flutter_dart_code_review_code("list items without keys")
    text = format_review(review)
    assert "Flutter Dart Code Review Review" in text
    assert review.area in text
    assert "unkeyed_list" in text


def test_flutter_dart_code_review_patterns_widget_practices_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_widget_practices_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_widget_practices_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flutter_dart_code_review_patterns_dart_idioms_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_dart_idioms_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_dart_idioms_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flutter_dart_code_review_patterns_state_management_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_state_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_state_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flutter_dart_code_review_patterns_performance_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flutter_dart_code_review_patterns_testing_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flutter_dart_code_review_patterns_security_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flutter_dart_code_review_patterns_anti_build_logic_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_anti_build_logic_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_anti_build_logic_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flutter_dart_code_review_patterns_anti_boolean_flags_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_anti_boolean_flags_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_anti_boolean_flags_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flutter_dart_code_review_patterns_anti_root_setstate_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_anti_root_setstate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_anti_root_setstate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flutter_dart_code_review_patterns_anti_no_dispose_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_anti_no_dispose_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_anti_no_dispose_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flutter_dart_code_review_patterns_anti_unkeyed_list_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_anti_unkeyed_list_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_anti_unkeyed_list_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flutter_dart_code_review_patterns_anti_unsafe_storage_decision():
    import capri_runtime.flutter_dart_code_review_patterns as m
    r1 = m.flutter_dart_code_review_patterns_anti_unsafe_storage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flutter_dart_code_review_patterns_anti_unsafe_storage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
