"""Godot Patterns patterns core (S686).

Deterministic, stdlib-only model of ECC's `godot-patterns` skill: Idiomatic Godot 4 GDScript patterns for static typing, scene and node design, signals, resources, autoloads, and input mapping The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (untyped_everything, monolithic_script, parent_coupling, deep_node_paths, magic_numbers, mutate_shared_resource);
* ``GodotPatternsReview`` / ``review_godot_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_TYPING", "AREA_SCENES", "AREA_SIGNALS", "AREA_RESOURCES", "AREA_AUTOLOADS", "AREA_INPUT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "GodotPatternsReview", "review_godot_patterns_code", "format_review",
"godot_patterns_patterns_static_typing_decision", "godot_patterns_patterns_scene_design_decision", "godot_patterns_patterns_signals_decision", "godot_patterns_patterns_resources_decision", "godot_patterns_patterns_autoloads_decision", "godot_patterns_patterns_input_mapping_decision", "godot_patterns_patterns_anti_untyped_everything_decision", "godot_patterns_patterns_anti_monolithic_script_decision", "godot_patterns_patterns_anti_parent_coupling_decision", "godot_patterns_patterns_anti_deep_node_paths_decision", "godot_patterns_patterns_anti_magic_numbers_decision", "godot_patterns_patterns_anti_mutate_shared_resource_decision", ]

AREA_TYPING = "static_typing"
AREA_SCENES = "scene_design"
AREA_SIGNALS = "signals"
AREA_RESOURCES = "resources"
AREA_AUTOLOADS = "autoloads"
AREA_INPUT = "input_mapping"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TYPING: 'Static typing: annotate types, use type hints, and avoid untyped variables',
    AREA_SCENES: 'Scene design: split into components, RefCounted logic classes, and scene ownership',
    AREA_SIGNALS: 'Signals: emit signals for communication, avoid direct parent calls',
    AREA_RESOURCES: 'Resources: export parameters, duplicate shared resources, and use Resource files',
    AREA_AUTOLOADS: 'Autoloads: use for cross-scene services, not gameplay state',
    AREA_INPUT: 'Input mapping: use InputMap actions, not hardcoded KEY_* checks',
}

IDIOMS: Dict[str, str] = {
    AREA_TYPING: 'Annotate all types for static typing and autocomplete',
    AREA_SCENES: 'Split scenes into components and RefCounted logic classes',
    AREA_SIGNALS: 'Emit signals for communication between nodes',
    AREA_RESOURCES: 'Use @export parameters and duplicate shared resources',
    AREA_AUTOLOADS: 'Use autoloads for cross-scene services only',
    AREA_INPUT: 'Use InputMap actions for input handling',
}

ANTI_PATTERNS: Dict[str, str] = {
    'untyped_everything': 'Untyped variables and functions',
    'monolithic_script': 'One huge script instead of components',
    'parent_coupling': 'Child calls get_parent methods',
    'deep_node_paths': 'Deep get_node paths',
    'magic_numbers': 'Magic numbers in scripts',
    'mutate_shared_resource': 'Mutate shared Resource without duplicate',
}

def _check_untyped_everything(code: str) -> bool:
    if not re.search(r"untyped\ variables\ and\ functions\ used\ throughout\ scripts", code, re.IGNORECASE):
        return False
    return not re.search(r"\btypes\ annotated\ on\ all\ variables\ and\ functions\b", code, re.IGNORECASE)

def _check_monolithic_script(code: str) -> bool:
    if not re.search(r"one\ massive\ script\ used\ instead\ of\ splitting\ into\ components", code, re.IGNORECASE):
        return False
    return not re.search(r"\blogic\ split\ into\ components\ and\ refcounted\ classes\b", code, re.IGNORECASE)

def _check_parent_coupling(code: str) -> bool:
    if not re.search(r"child\ nodes\ calling\ get_parent\ methods\ directly", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsignals\ emitted\ for\ parent\ communication\b", code, re.IGNORECASE)

def _check_deep_node_paths(code: str) -> bool:
    if not re.search(r"deep\ get_node\ paths\ used\ to\ reach\ nodes", code, re.IGNORECASE):
        return False
    return not re.search(r"\bunique\ names\ and\ groups\ used\ for\ node\ access\b", code, re.IGNORECASE)

def _check_magic_numbers(code: str) -> bool:
    if not re.search(r"magic\ numbers\ used\ in\ scripts\ instead\ of\ exported\ parameters", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexported\ parameters\ or\ resources\ used\ for\ tunable\ values\b", code, re.IGNORECASE)

def _check_mutate_shared_resource(code: str) -> bool:
    if not re.search(r"shared\ resource\ mutated\ without\ duplicating\ first", code, re.IGNORECASE):
        return False
    return not re.search(r"\bshared\ resources\ duplicated\ before\ mutation\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'untyped_everything': _check_untyped_everything,
    'monolithic_script': _check_monolithic_script,
    'parent_coupling': _check_parent_coupling,
    'deep_node_paths': _check_deep_node_paths,
    'magic_numbers': _check_magic_numbers,
    'mutate_shared_resource': _check_mutate_shared_resource
}

_CLASSIFY_SIGNALS = {
    AREA_TYPING: ['static typing', 'annotate types', 'type hints', 'untyped variables'],
    AREA_SCENES: ['scene design', 'split into components', 'refcounted logic', 'scene ownership'],
    AREA_SIGNALS: ['signals', 'emit signals', 'parent communication', 'node communication'],
    AREA_RESOURCES: ['resources', 'export parameters', 'duplicate shared', 'resource files'],
    AREA_AUTOLOADS: ['autoloads', 'cross-scene services', 'gameplay state', 'autoload'],
    AREA_INPUT: ['input mapping', 'inputmap actions', 'key checks', 'input handling'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_TYPING, AREA_SCENES, AREA_SIGNALS, AREA_RESOURCES, AREA_AUTOLOADS, AREA_INPUT):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_TYPING


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TYPING])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def godot_patterns_patterns_static_typing_decision(ok: bool) -> dict:
    """Decide the static_typing decision.

    Grounded in the godot_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"static_typing": bool, "reason": str}``.
    """
    if ok:
        return {"static_typing": True, "reason": "Annotate all types for static typing and autocomplete"}
    return {"static_typing": False, "reason": "the static_typing idiom is not satisfied"}
def godot_patterns_patterns_scene_design_decision(ok: bool) -> dict:
    """Decide the scene_design decision.

    Grounded in the godot_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scene_design": bool, "reason": str}``.
    """
    if ok:
        return {"scene_design": True, "reason": "Split scenes into components and RefCounted logic classes"}
    return {"scene_design": False, "reason": "the scene_design idiom is not satisfied"}
def godot_patterns_patterns_signals_decision(ok: bool) -> dict:
    """Decide the signals decision.

    Grounded in the godot_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"signals": bool, "reason": str}``.
    """
    if ok:
        return {"signals": True, "reason": "Emit signals for communication between nodes"}
    return {"signals": False, "reason": "the signals idiom is not satisfied"}
def godot_patterns_patterns_resources_decision(ok: bool) -> dict:
    """Decide the resources decision.

    Grounded in the godot_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resources": bool, "reason": str}``.
    """
    if ok:
        return {"resources": True, "reason": "Use @export parameters and duplicate shared resources"}
    return {"resources": False, "reason": "the resources idiom is not satisfied"}
def godot_patterns_patterns_autoloads_decision(ok: bool) -> dict:
    """Decide the autoloads decision.

    Grounded in the godot_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"autoloads": bool, "reason": str}``.
    """
    if ok:
        return {"autoloads": True, "reason": "Use autoloads for cross-scene services only"}
    return {"autoloads": False, "reason": "the autoloads idiom is not satisfied"}
def godot_patterns_patterns_input_mapping_decision(ok: bool) -> dict:
    """Decide the input_mapping decision.

    Grounded in the godot_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"input_mapping": bool, "reason": str}``.
    """
    if ok:
        return {"input_mapping": True, "reason": "Use InputMap actions for input handling"}
    return {"input_mapping": False, "reason": "the input_mapping idiom is not satisfied"}
def godot_patterns_patterns_anti_untyped_everything_decision(clean: bool) -> dict:
    """Decide the godot_patterns_patterns anti-untyped_everything decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Untyped variables and functions"}
    return {"clean": False, "reason": "anti-pattern present: Untyped variables and functions"}
def godot_patterns_patterns_anti_monolithic_script_decision(clean: bool) -> dict:
    """Decide the godot_patterns_patterns anti-monolithic_script decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: One huge script instead of components"}
    return {"clean": False, "reason": "anti-pattern present: One huge script instead of components"}
def godot_patterns_patterns_anti_parent_coupling_decision(clean: bool) -> dict:
    """Decide the godot_patterns_patterns anti-parent_coupling decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Child calls get_parent methods"}
    return {"clean": False, "reason": "anti-pattern present: Child calls get_parent methods"}
def godot_patterns_patterns_anti_deep_node_paths_decision(clean: bool) -> dict:
    """Decide the godot_patterns_patterns anti-deep_node_paths decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Deep get_node paths"}
    return {"clean": False, "reason": "anti-pattern present: Deep get_node paths"}
def godot_patterns_patterns_anti_magic_numbers_decision(clean: bool) -> dict:
    """Decide the godot_patterns_patterns anti-magic_numbers decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Magic numbers in scripts"}
    return {"clean": False, "reason": "anti-pattern present: Magic numbers in scripts"}
def godot_patterns_patterns_anti_mutate_shared_resource_decision(clean: bool) -> dict:
    """Decide the godot_patterns_patterns anti-mutate_shared_resource decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mutate shared Resource without duplicate"}
    return {"clean": False, "reason": "anti-pattern present: Mutate shared Resource without duplicate"}


@dataclass(frozen=True)
class GodotPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_godot_patterns_code(code: str) -> GodotPatternsReview:
    area = classify_pattern_area(code)
    return GodotPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: GodotPatternsReview) -> str:
    lines = ["# Godot Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
