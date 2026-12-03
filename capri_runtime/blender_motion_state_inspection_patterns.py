"""Blender Motion State Inspection patterns core (S564).

Deterministic, stdlib-only model of ECC's
`blender-motion-state-inspection` skill: inspecting Blender characters,
rigs, poses, animation retargeting, ground contact, facing direction,
and model-vs-motion alignment using structured state extraction before
judging from screenshots. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> inspection area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (screenshot-only judgment, baseline baked away,
  proportions modified, helper objects deleted, single-camera proof,
  axes assumed without checking);
* ``BlenderMotionStateInspectionReview`` /
  ``review_blender_motion_state_inspection_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_INVENTORY", "AREA_SKELETON", "AREA_AXES", "AREA_FRAMES",
    "AREA_INTEGRITY", "AREA_CONTACT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BlenderMotionStateInspectionReview", "review_blender_motion_state_inspection_code", "format_review",
]

AREA_INVENTORY = "scene_inventory"
AREA_SKELETON = "skeleton_identification"
AREA_AXES = "orientation_axes"
AREA_FRAMES = "frame_sampling"
AREA_INTEGRITY = "model_integrity"
AREA_CONTACT = "contact_diagnosis"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INVENTORY: "Scene inventory: meshes, armatures, empties, cameras, lights, modifiers, parenting, hidden objects",
    AREA_SKELETON: "Skeleton identification: pose bones, head/tail, roll, parent chains, semantic bone mapping",
    AREA_AXES: "Orientation axes: forward, up, side axes from pelvis, spine, shoulders, feet and root motion",
    AREA_FRAMES: "Frame sampling: first, middle, contact, airborne, extreme frames with root and pelvis data",
    AREA_INTEGRITY: "Model integrity: clean baseline shape, materials, skinning preserved before retargeting",
    AREA_CONTACT: "Contact diagnosis: ground penetration, foot sliding, leg crossover, twist damage, scale drift",
}

IDIOMS: Dict[str, str] = {
    AREA_INVENTORY: "Inventory the scene and separate character meshes from helper geometry first",
    AREA_SKELETON: "Map semantic bones and flag missing left/right pairs before judging motion",
    AREA_AXES: "Derive axes from multiple body parts and root motion together",
    AREA_FRAMES: "Sample the frames most likely to expose contact and orientation errors",
    AREA_INTEGRITY: "Confirm the clean baseline before blaming retargeting",
    AREA_CONTACT: "Diagnose contact issues with measured per-frame world positions",
}


def _screenshot_only_judgment(code: str) -> bool:
    return bool(re.search(r"(?i)(screenshot|render|viewport)", code)) and bool(
        re.search(r"(?i)(judge.*from.*screenshot.*only|screenshot.*only.*proof|viewport.*only.*verdict)", code)
    ) and not bool(re.search(r"(?i)(structured.*state.*extracted|exporter.*run|bpy.*script)", code))


def _baseline_baked_away(code: str) -> bool:
    return bool(re.search(r"(?i)(baseline|clean.*pose|bake)", code)) and bool(
        re.search(r"(?i)(bake.*away.*baseline|baseline.*baked.*before.*recorded|clean.*baseline.*lost)", code)
    ) and not bool(re.search(r"(?i)(baseline.*recorded.*before.*bake|baseline.*preserved.*before.*bake)", code))


def _proportions_modified(code: str) -> bool:
    return bool(re.search(r"(?i)(proportion|mesh.*edit|scale)", code)) and bool(
        re.search(r"(?i)(modify.*proportions.*force.*pose|proportions.*changed.*match.*pose)", code)
    ) and not bool(re.search(r"(?i)(retarget.*instead|constraint.*fix|pose.*without.*proportion)", code))


def _helper_deleted(code: str) -> bool:
    return bool(re.search(r"(?i)(helper|proxy|empty)", code)) and bool(
        re.search(r"(?i)(delete.*helper.*without.*record|helper.*objects.*deleted.*unrecorded)", code)
    ) and not bool(re.search(r"(?i)(helper.*recorded|helper.*reason.*documented)", code))


def _single_camera_proof(code: str) -> bool:
    return bool(re.search(r"(?i)(camera|angle|view)", code)) and bool(
        re.search(r"(?i)(one.*camera.*angle.*proof|single.*camera.*as.*proof|one.*render.*angle.*proof)", code)
    ) and not bool(re.search(r"(?i)(multiple.*angles|contact.*measured|structured.*evidence)", code))


def _axes_assumed(code: str) -> bool:
    return bool(re.search(r"(?i)(axes|forward|up|facing)", code)) and bool(
        re.search(r"(?i)(assume.*forward.*without.*check|axes.*assumed.*no.*check|forward.*assumed.*no.*check)", code)
    ) and not bool(re.search(r"(?i)(head.*feet.*torso.*checked|axes.*verified|root.*motion.*checked)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "screenshot_only_judgment": "Judging animated 3D assets from screenshots alone without structured state",
    "baseline_baked_away": "Baking away the clean baseline before recording it",
    "proportions_modified": "Modifying body proportions to force pose matching",
    "helper_deleted": "Deleting helper or proxy objects without recording why they are not part of the character",
    "single_camera_proof": "Using one rendered camera angle as proof that a pose is correct",
    "axes_assumed": "Assuming an avatar's forward or up axis without checking head, feet, torso, and root motion",
}
_ANTI_CHECKS = {
    "screenshot_only_judgment": _screenshot_only_judgment,
    "baseline_baked_away": _baseline_baked_away,
    "proportions_modified": _proportions_modified,
    "helper_deleted": _helper_deleted,
    "single_camera_proof": _single_camera_proof,
    "axes_assumed": _axes_assumed,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_INVENTORY: ("inventory", "scene", "meshes", "objects"),
        AREA_SKELETON: ("skeleton", "bone", "armature", "rig", "joints"),
        AREA_AXES: ("axis", "axes", "orientation", "forward", "facing", "up vector"),
        AREA_FRAMES: ("frame", "sampling", "animation", "keyframe"),
        AREA_INTEGRITY: ("integrity", "baseline", "mesh", "skinning", "materials"),
        AREA_CONTACT: ("contact", "foot", "penetration", "slide", "crossover", "twist"),
    }
    for area in (AREA_INVENTORY, AREA_SKELETON, AREA_AXES, AREA_FRAMES, AREA_INTEGRITY, AREA_CONTACT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_INVENTORY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INVENTORY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class BlenderMotionStateInspectionReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_blender_motion_state_inspection_code(code: str) -> BlenderMotionStateInspectionReview:
    area = classify_pattern_area(code)
    return BlenderMotionStateInspectionReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: BlenderMotionStateInspectionReview) -> str:
    lines = ["# Blender Motion State Inspection Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
