"""Tests for capri_runtime.flox_environments_patterns (S594)."""

import dataclasses

import pytest

from capri_runtime.flox_environments_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_HOOKS, AREA_MANIFEST, AREA_PACKAGES,
    AREA_PROFILE, AREA_SERVICES, AREA_SHARING, FloxEnvironmentsReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_flox_environments_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("define the manifest structure sections", AREA_MANIFEST),
    ("install packages with version pins", AREA_PACKAGES),
    ("write fast idempotent on-activate hooks", AREA_HOOKS),
    ("add user commands to the profile", AREA_PROFILE),
    ("declare postgres and redis services", AREA_SERVICES),
    ("share the environment via floxhub and git", AREA_SHARING),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_manifest():
    assert classify_pattern_area("unrelated") == AREA_MANIFEST


@pytest.mark.parametrize("area", [AREA_HOOKS, AREA_MANIFEST, AREA_PACKAGES, AREA_PROFILE, AREA_SERVICES, AREA_SHARING])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_MANIFEST)


@pytest.mark.parametrize("anti,code", [
    ("absolute_paths", "hardcode absolute path in manifest vars"),
    ("exit_in_hook", "use exit in the on-activate hook"),
    ("secrets_in_manifest", "store api key secret in the manifest"),
    ("slow_hook", "slow hook without idempotency guard"),
    ("user_cmd_in_hook", "put user command in the hook"),
    ("env_not_committed", "environment not committed to git"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "absolute_paths": "flox env project variables used in vars",
        "exit_in_hook": "return used instead of exit in the hook",
        "secrets_in_manifest": "secrets passed at runtime instead of manifest",
        "slow_hook": "hook guarded with idempotency check",
        "user_cmd_in_hook": "user commands placed in the profile",
        "env_not_committed": "flox directory committed to git",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_flox_environments_code("define the manifest structure sections")
    assert isinstance(review, FloxEnvironmentsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SHARING


def test_review_clean_code_no_anti_patterns():
    review = review_flox_environments_code("flox env project variables used in vars")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_flox_environments_code("store api key secret in the manifest")
    text = format_review(review)
    assert "Flox Environments Review" in text
    assert review.area in text
    assert "secrets_in_manifest" in text
