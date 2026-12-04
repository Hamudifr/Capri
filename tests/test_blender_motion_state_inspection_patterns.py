"""Tests for capri_runtime.blender_motion_state_inspection_patterns (S564)."""

import dataclasses

import pytest

from capri_runtime.blender_motion_state_inspection_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_AXES, AREA_CONTACT, AREA_FRAMES,
    AREA_INTEGRITY, AREA_INVENTORY, AREA_SKELETON,
    BlenderMotionStateInspectionReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_blender_motion_state_inspection_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("scene inventory meshes", AREA_INVENTORY),
    ("skeleton bone armature", AREA_SKELETON),
    ("orientation axes forward", AREA_AXES),
    ("frame sampling animation", AREA_FRAMES),
    ("model integrity baseline", AREA_INTEGRITY),
    ("foot contact penetration", AREA_CONTACT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_inventory():
    assert classify_pattern_area("unrelated") == AREA_INVENTORY


@pytest.mark.parametrize("area", [AREA_AXES, AREA_CONTACT, AREA_FRAMES, AREA_INTEGRITY, AREA_INVENTORY, AREA_SKELETON])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_INVENTORY)


@pytest.mark.parametrize("anti,code", [
    ("screenshot_only_judgment", "judge from screenshot only"),
    ("baseline_baked_away", "bake away baseline before recorded"),
    ("proportions_modified", "modify proportions to force pose"),
    ("helper_deleted", "delete helper objects without record"),
    ("single_camera_proof", "one camera angle as proof"),
    ("axes_assumed", "assume forward axis without check"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "screenshot_only_judgment": "structured state extracted from viewport",
        "baseline_baked_away": "baseline recorded before changes",
        "proportions_modified": "retarget instead of proportion change",
        "helper_deleted": "helper objects recorded and preserved",
        "single_camera_proof": "multiple angles and contact measured",
        "axes_assumed": "head feet torso checked for axes",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_blender_motion_state_inspection_code("scene inventory meshes")
    assert isinstance(review, BlenderMotionStateInspectionReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_AXES


def test_review_clean_code_no_anti_patterns():
    review = review_blender_motion_state_inspection_code("structured state extracted from viewport")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_blender_motion_state_inspection_code("one camera angle as proof")
    text = format_review(review)
    assert "Blender Motion State Inspection Review" in text
    assert review.area in text
    assert "single_camera_proof" in text


def test_blender_motion_state_inspection_patterns_scene_inventory_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_scene_inventory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_scene_inventory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blender_motion_state_inspection_patterns_skeleton_identification_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_skeleton_identification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_skeleton_identification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blender_motion_state_inspection_patterns_orientation_axes_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_orientation_axes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_orientation_axes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blender_motion_state_inspection_patterns_frame_sampling_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_frame_sampling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_frame_sampling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blender_motion_state_inspection_patterns_model_integrity_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_model_integrity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_model_integrity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blender_motion_state_inspection_patterns_contact_diagnosis_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_contact_diagnosis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_contact_diagnosis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blender_motion_state_inspection_patterns_anti_screenshot_only_judgment_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_anti_screenshot_only_judgment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_anti_screenshot_only_judgment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blender_motion_state_inspection_patterns_anti_baseline_baked_away_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_anti_baseline_baked_away_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_anti_baseline_baked_away_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blender_motion_state_inspection_patterns_anti_proportions_modified_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_anti_proportions_modified_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_anti_proportions_modified_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blender_motion_state_inspection_patterns_anti_helper_deleted_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_anti_helper_deleted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_anti_helper_deleted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blender_motion_state_inspection_patterns_anti_single_camera_proof_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_anti_single_camera_proof_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_anti_single_camera_proof_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blender_motion_state_inspection_patterns_anti_axes_assumed_decision():
    import capri_runtime.blender_motion_state_inspection_patterns as m
    r1 = m.blender_motion_state_inspection_patterns_anti_axes_assumed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blender_motion_state_inspection_patterns_anti_axes_assumed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
