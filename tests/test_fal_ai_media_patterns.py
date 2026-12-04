"""Tests for capri_runtime.fal_ai_media_patterns (S592)."""

import dataclasses

import pytest

from capri_runtime.fal_ai_media_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_AUDIO, AREA_COST, AREA_DISCOVERY,
    AREA_DRIFT, AREA_IMAGE, AREA_VIDEO, FalAiMediaReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_fal_ai_media_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("generate image from text prompt", AREA_IMAGE),
    ("create video from text prompt", AREA_VIDEO),
    ("generate speech audio text to speech", AREA_AUDIO),
    ("find the right model endpoint", AREA_DISCOVERY),
    ("estimate cost before generation", AREA_COST),
    ("verify current model metadata drift", AREA_DRIFT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_image():
    assert classify_pattern_area("unrelated") == AREA_IMAGE


@pytest.mark.parametrize("area", [AREA_AUDIO, AREA_COST, AREA_DISCOVERY, AREA_DRIFT, AREA_IMAGE, AREA_VIDEO])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_IMAGE)


@pytest.mark.parametrize("anti,code", [
    ("no_cost_check", "run expensive generation without cost check"),
    ("stale_model_id", "hardcode stale model id without verification"),
    ("no_seed", "iterate prompts with no seed"),
    ("missing_upload", "edit image without upload"),
    ("aspect_mismatch", "generate with aspect mismatch to target"),
    ("drift_unchecked", "rely on drift unchecked metadata"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "no_cost_check": "cost estimated before the generation",
        "stale_model_id": "model id verified before use",
        "no_seed": "reproducible seed used for iteration",
        "missing_upload": "image uploaded before editing",
        "aspect_mismatch": "aspect ratio matched to target",
        "drift_unchecked": "model metadata fetched and verified",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_fal_ai_media_code("generate image from text prompt")
    assert isinstance(review, FalAiMediaReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_DRIFT


def test_review_clean_code_no_anti_patterns():
    review = review_fal_ai_media_code("cost estimated before the generation")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_fal_ai_media_code("run expensive generation without cost check")
    text = format_review(review)
    assert "Fal AI Media Review" in text
    assert review.area in text
    assert "no_cost_check" in text


def test_fal_ai_media_patterns_image_generation_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_image_generation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_image_generation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fal_ai_media_patterns_video_generation_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_video_generation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_video_generation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fal_ai_media_patterns_audio_generation_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_audio_generation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_audio_generation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fal_ai_media_patterns_model_discovery_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_model_discovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_model_discovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fal_ai_media_patterns_cost_estimation_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_cost_estimation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_cost_estimation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fal_ai_media_patterns_drift_awareness_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_drift_awareness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_drift_awareness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fal_ai_media_patterns_anti_no_cost_check_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_anti_no_cost_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_anti_no_cost_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fal_ai_media_patterns_anti_stale_model_id_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_anti_stale_model_id_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_anti_stale_model_id_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fal_ai_media_patterns_anti_no_seed_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_anti_no_seed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_anti_no_seed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fal_ai_media_patterns_anti_missing_upload_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_anti_missing_upload_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_anti_missing_upload_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fal_ai_media_patterns_anti_aspect_mismatch_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_anti_aspect_mismatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_anti_aspect_mismatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fal_ai_media_patterns_anti_drift_unchecked_decision():
    import capri_runtime.fal_ai_media_patterns as m
    r1 = m.fal_ai_media_patterns_anti_drift_unchecked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fal_ai_media_patterns_anti_drift_unchecked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
