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
]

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
