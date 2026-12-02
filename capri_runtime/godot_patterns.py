"""Godot 4 GDScript patterns core (S431).

Deterministic, stdlib-only model of ECC's `godot-patterns` skill: idiomatic
Godot 4 GDScript patterns (static typing, scene/node design, signals,
resources, autoloads, input, lifecycle safety). The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> pattern area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (untyped vars, child reaching up, logic in Nodes, hard
  get_node paths, signals for hot data, mutating shared resources,
  autoload per-level state, free() instead of queue_free(), missing
  is_instance_valid checks);
* ``GodotReview`` / ``review_godot_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TYPING", "AREA_SCENE_NODES", "AREA_SIGNALS", "AREA_RESOURCES",
    "AREA_AUTOLOADS", "AREA_INPUT", "AREA_LIFECYCLE", "PATTERN_AREAS",
    "IDIOMS", "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "GodotReview", "review_godot_code", "format_review",
]

AREA_TYPING = "static_typing"
AREA_SCENE_NODES = "scene_node_design"
AREA_SIGNALS = "signals"
AREA_RESOURCES = "resources"
AREA_AUTOLOADS = "autoloads"
AREA_INPUT = "input_lifecycle"
AREA_LIFECYCLE = "lifecycle_safety"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TYPING: "typed GDScript (parameters, returns, typed arrays/dicts)",
    AREA_SCENE_NODES: "scene tree design, call down / signal up",
    AREA_SIGNALS: "signal connections, one-shot, bind, teardown",
    AREA_RESOURCES: "Resources for data, duplicate before mutating",
    AREA_AUTOLOADS: "autoloads as global state, minimal public API",
    AREA_INPUT: "InputMap actions, physics/process callbacks",
    AREA_LIFECYCLE: "queue_free, is_instance_valid after await",
}

IDIOMS: Dict[str, str] = {
    AREA_TYPING: "Type everything: annotate parameters/returns and use typed arrays/dicts",
    AREA_SCENE_NODES: "Call down, signal up; use %UniqueName or exported targets, not hard paths",
    AREA_SIGNALS: "Connect with Callable, use CONNECT_ONE_SHOT for one-shot, disconnect on teardown",
    AREA_RESOURCES: "Store data in Resources; duplicate() before mutating shared .tres",
    AREA_AUTOLOADS: "Use few autoloads, treat each as a documented public API",
    AREA_INPUT: "Define InputMap actions; use _physics_process for movement, _process for visuals",
    AREA_LIFECYCLE: "Use queue_free() and check is_instance_valid() after every await",
}


def _untyped_vars(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*var\s+\w+\s*(?:=|:)", code)) and not bool(
        re.search(r"(?m)^\s*var\s+\w+\s*:\s*\w+", code)
    ) and bool(re.search(r"(?m)^\s*var\s+\w+\s*=", code))


def _child_reaching_up(code: str) -> bool:
    return bool(re.search(r"(?i)get_parent\s*\(", code)) and bool(
        re.search(r"(?i)\.(call|emit|set_|get_)\w*\s*\(", code)
    )


def _logic_in_nodes(code: str) -> bool:
    return bool(re.search(r"(?i)extends\s+(Node|Node2D|Node3D|CharacterBody2D|Area2D)", code)) and bool(
        re.search(r"(?i)func\s+\w+\s*\([^)]*\)\s*(->|:)\s*\w+\s*:", code)
    ) and not bool(re.search(r"(?i)extends\s+(RefCounted|Resource)", code))


def _hard_get_node_paths(code: str) -> bool:
    return bool(re.search(r'get_node\s*\(\s*["\'].*(/|\.\.)', code))


def _signals_for_hot_data(code: str) -> bool:
    return bool(re.search(r"(?i)signal\s+\w+", code)) and bool(
        re.search(r"(?i)_process|_physics_process", code)
    ) and bool(re.search(r"(?i)\.emit\s*\(", code))


def _mutating_shared_resource(code: str) -> bool:
    return bool(re.search(r"(?i)\.tres|\.res", code)) and bool(
        re.search(r"(?i)\.(set|assign|[a-z_]+)\s*=\s*", code)
    ) and not bool(re.search(r"(?i)duplicate\s*\(", code))


def _autoload_per_level_state(code: str) -> bool:
    return bool(re.search(r"(?i)autoload", code)) and bool(
        re.search(r"(?i)(level|scene|player|enemy)\s*(state|data|pos)", code)
    )


def _free_instead_of_queue_free(code: str) -> bool:
    return bool(re.search(r"(?<!queue_)\.free\s*\(", code)) and not bool(
        re.search(r"(?i)queue_free", code)
    )


def _missing_instance_valid(code: str) -> bool:
    return bool(re.search(r"(?i)await\s+.*timeout|await\s+.*signal", code)) and bool(
        re.search(r"(?i)\b(take_damage|set_[a-z_]+|get_[a-z_]+|call[a-z_]*)\s*\(", code)
    ) and not bool(re.search(r"(?i)is_instance_valid", code))


ANTI_PATTERNS: Dict[str, str] = {
    "untyped_vars": "untyped var declarations",
    "child_reaching_up": "child reaching up to its parent",
    "logic_in_nodes": "game logic in Nodes instead of RefCounted/Resource",
    "hard_get_node_paths": "hard get_node paths that break on tree changes",
    "signals_for_hot_data": "using signals for hot per-frame data",
    "mutating_shared_resource": "mutating a shared Resource without duplicate()",
    "autoload_per_level_state": "autoload holding per-level state that must reset",
    "free_instead_of_queue_free": "using free() instead of queue_free()",
    "missing_instance_valid": "using a node after await without is_instance_valid",
}
_ANTI_CHECKS = {
    "untyped_vars": _untyped_vars,
    "child_reaching_up": _child_reaching_up,
    "logic_in_nodes": _logic_in_nodes,
    "hard_get_node_paths": _hard_get_node_paths,
    "signals_for_hot_data": _signals_for_hot_data,
    "mutating_shared_resource": _mutating_shared_resource,
    "autoload_per_level_state": _autoload_per_level_state,
    "free_instead_of_queue_free": _free_instead_of_queue_free,
    "missing_instance_valid": _missing_instance_valid,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TYPING: ("static typing", "typed", "type annotation", "typed array", "typed dictionary"),
        AREA_SCENE_NODES: ("scene", "node", "scene tree", "call down", "signal up"),
        AREA_SIGNALS: ("signal", "signals", "connect", "one-shot", "callable"),
        AREA_RESOURCES: ("resource", "resources", ".tres", "data storage"),
        AREA_AUTOLOADS: ("autoload", "autoloads", "singleton", "global state"),
        AREA_INPUT: ("input", "inputmap", "physics_process", "process callback", "input action"),
        AREA_LIFECYCLE: ("lifecycle", "queue_free", "is_instance_valid", "teardown", "freed object"),
    }
    for area in (AREA_TYPING, AREA_SCENE_NODES, AREA_SIGNALS, AREA_RESOURCES,
                 AREA_AUTOLOADS, AREA_INPUT, AREA_LIFECYCLE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TYPING


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TYPING])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class GodotReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_godot_code(code: str) -> GodotReview:
    area = classify_pattern_area(code)
    return GodotReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: GodotReview) -> str:
    lines = ["# Godot Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
