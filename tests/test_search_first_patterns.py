"""Tests for capri_runtime.search_first_patterns (S555)."""

import dataclasses

import pytest

from capri_runtime.search_first_patterns import (
    AREA_PREFLIGHT, AREA_GUIDANCE, AREA_DOMAIN, AREA_VERIFY, AREA_HISTORY, AREA_CASES,
    ANTI_PATTERNS, PATTERN_AREAS, SearchFirstReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_search_first_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("tool preflight confirm tools", AREA_PREFLIGHT),
    ("guidance selection adopt extend", AREA_GUIDANCE),
    ("domain search research", AREA_DOMAIN),
    ("tool verification dependency", AREA_VERIFY),
    ("search history document", AREA_HISTORY),
    ("recipes preferences constraints", AREA_CASES),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_preflight():
    assert classify_pattern_area("unrelated") == AREA_PREFLIGHT


@pytest.mark.parametrize("area", [AREA_PREFLIGHT, AREA_GUIDANCE, AREA_DOMAIN, AREA_VERIFY, AREA_HISTORY, AREA_CASES])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_PREFLIGHT)


@pytest.mark.parametrize("anti,code", [
    ("code_before_search", "write the code before searching the domain"),
    ("stale_memory", "rely on stale memory instead of searching"),
    ("skip_preflight", "skip preflight"),
    ("no_tool_verification", "tool without verification"),
    ("guidance_undocumented", "use guidance without documenting it"),
    ("package_from_memory", "select packages from memory without checking"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "code_before_search": "search the domain before writing code",
        "stale_memory": "search to verify instead of recalling from memory",
        "skip_preflight": "run the tool preflight first",
        "no_tool_verification": "verify the tool and dependency before using",
        "guidance_undocumented": "document the guidance source",
        "package_from_memory": "verify the package against the registry",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_search_first_code("tool preflight confirm tools")
    assert isinstance(review, SearchFirstReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_CASES


def test_review_clean_code_no_anti_patterns():
    review = review_search_first_code("run the tool preflight first")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_search_first_code("skip preflight")
    text = format_review(review)
    assert "Search First Review" in text
    assert review.area in text
    assert "skip_preflight" in text


def test_search_first_patterns_tool_preflight_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_tool_preflight_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_tool_preflight_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_first_patterns_guidance_selection_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_guidance_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_guidance_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_first_patterns_domain_search_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_domain_search_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_domain_search_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_first_patterns_tool_verification_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_tool_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_tool_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_first_patterns_search_history_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_search_history_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_search_history_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_first_patterns_guidance_cases_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_guidance_cases_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_guidance_cases_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_first_patterns_anti_code_before_search_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_anti_code_before_search_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_anti_code_before_search_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_first_patterns_anti_stale_memory_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_anti_stale_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_anti_stale_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_first_patterns_anti_skip_preflight_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_anti_skip_preflight_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_anti_skip_preflight_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_first_patterns_anti_no_tool_verification_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_anti_no_tool_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_anti_no_tool_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_first_patterns_anti_guidance_undocumented_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_anti_guidance_undocumented_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_anti_guidance_undocumented_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_first_patterns_anti_package_from_memory_decision():
    import capri_runtime.search_first_patterns as m
    r1 = m.search_first_patterns_anti_package_from_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_first_patterns_anti_package_from_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
