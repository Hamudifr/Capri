"""Tests for capri_runtime.deepseek_harness_setup_patterns (S582)."""

import dataclasses

import pytest

from capri_runtime.deepseek_harness_setup_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_HOOKS, AREA_LIMITS, AREA_MOUNT,
    AREA_SKILLS, AREA_UPDATE, AREA_VALIDATION, DeepseekHarnessSetupReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_deepseek_harness_setup_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("link ECC skills into native skill roots", AREA_SKILLS),
    ("generate hooks config through the bridge", AREA_HOOKS),
    ("mount with a bare insert in cordis patch", AREA_MOUNT),
    ("validate with a config dump and stderr check", AREA_VALIDATION),
    ("update the checkout and regenerate config", AREA_UPDATE),
    ("check DSH surface limits and status", AREA_LIMITS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_skills():
    assert classify_pattern_area("unrelated") == AREA_SKILLS


@pytest.mark.parametrize("area", [AREA_HOOKS, AREA_LIMITS, AREA_MOUNT, AREA_SKILLS, AREA_UPDATE, AREA_VALIDATION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SKILLS)


@pytest.mark.parametrize("anti,code", [
    ("manual_conversion", "convert skills manually by hand"),
    ("hook_bypass", "wire hooks without going through the bridge"),
    ("silent_drop_accept", "loader drop accepted silently"),
    ("stale_hook_path", "stale hook path after checkout moved"),
    ("stale_link", "update without relinking skills"),
    ("wrong_root_priority", "link into a lower priority root"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "manual_conversion": "skills use native discovery without conversion",
        "hook_bypass": "hooks wired through the bridge",
        "silent_drop_accept": "stderr checked and entry id confirmed in dump",
        "stale_hook_path": "hooks regenerated after the checkout moved",
        "stale_link": "skills relinked after the update",
        "wrong_root_priority": "higher priority root used for linking",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_deepseek_harness_setup_code("link ECC skills into native skill roots")
    assert isinstance(review, DeepseekHarnessSetupReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_LIMITS


def test_review_clean_code_no_anti_patterns():
    review = review_deepseek_harness_setup_code("skills use native discovery without conversion")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_deepseek_harness_setup_code("wire hooks without going through the bridge")
    text = format_review(review)
    assert "Deepseek Harness Setup Review" in text
    assert review.area in text
    assert "hook_bypass" in text
