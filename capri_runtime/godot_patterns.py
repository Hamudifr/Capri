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
"godot_static_typing_decision", ]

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


def godot_static_typing_decision(typed: bool) -> Dict[str, object]:
    """Decide the Godot static-typing decision.

    Mirrors the static_typing idiom: type everything — annotate
    parameters/returns and use typed arrays/dicts.

    Args:
        typed: whether parameters/returns/arrays are typed.

    Returns:
        ``{"typed": bool, "reason": str}``.
    """
    if typed:
        return {"typed": True, "reason": "parameters, returns, and arrays/dicts fully typed"}
    return {"typed": False, "reason": "untyped code; annotate parameters/returns and use typed arrays/dicts"}


def godot_scene_node_design_decision(call_down_signal_up: bool) -> Dict[str, object]:
    """Decide the Godot scene-node-design decision.

    Mirrors the scene_node_design idiom: call down, signal up; use
    %UniqueName or exported targets, not hard paths.

    Args:
        call_down_signal_up: whether nodes call down and signal up with unique names.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if call_down_signal_up:
        return {"clean": True, "reason": "nodes call down and signal up via %UniqueName or exported targets"}
    return {"clean": False, "reason": "hard node paths; call down, signal up, and use unique names/exported targets"}


def godot_signals_decision(callable_connected: bool) -> Dict[str, object]:
    """Decide the Godot signals decision.

    Mirrors the signals idiom: connect with Callable, use
    CONNECT_ONE_SHOT for one-shot, disconnect on teardown.

    Args:
        callable_connected: whether signals connect via Callable and disconnect on teardown.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if callable_connected:
        return {"clean": True, "reason": "signals connected via Callable, one-shot where needed, disconnected on teardown"}
    return {"clean": False, "reason": "signals not Callable-connected or not disconnected; fix the connection"}


def godot_resources_decision(duplicated: bool) -> Dict[str, object]:
    """Decide the Godot resources decision.

    Mirrors the resources idiom: store data in Resources; duplicate()
    before mutating shared .tres.

    Args:
        duplicated: whether shared resources are duplicated before mutation.

    Returns:
        ``{"duplicated": bool, "reason": str}``.
    """
    if duplicated:
        return {"duplicated": True, "reason": "shared resources duplicated before mutation"}
    return {"duplicated": False, "reason": "shared .tres mutated in place; duplicate() before mutating"}


def godot_autoloads_decision(few_documented: bool) -> Dict[str, object]:
    """Decide the Godot autoloads decision.

    Mirrors the autoloads idiom: use few autoloads, treat each as a
    documented public API.

    Args:
        few_documented: whether autoloads are few and documented.

    Returns:
        ``{"few_documented": bool, "reason": str}``.
    """
    if few_documented:
        return {"few_documented": True, "reason": "few autoloads, each treated as a documented public API"}
    return {"few_documented": False, "reason": "too many autoloads or undocumented; keep them few and documented"}


def godot_input_lifecycle_decision(mapped_physics: bool) -> Dict[str, object]:
    """Decide the Godot input-lifecycle decision.

    Mirrors the input_lifecycle idiom: define InputMap actions; use
    _physics_process for movement, _process for visuals.

    Args:
        mapped_physics: whether InputMap actions drive physics vs process.

    Returns:
        ``{"mapped_physics": bool, "reason": str}``.
    """
    if mapped_physics:
        return {"mapped_physics": True, "reason": "InputMap actions defined, physics for movement, process for visuals"}
    return {"mapped_physics": False, "reason": "input not InputMap-driven; define actions and split physics/process"}


def godot_lifecycle_safety_decision(queue_freed: bool) -> Dict[str, object]:
    """Decide the Godot lifecycle-safety decision.

    Mirrors the lifecycle_safety idiom: use queue_free() and check
    is_instance_valid() after every await.

    Args:
        queue_freed: whether nodes are queue_freed and validity checked after awaits.

    Returns:
        ``{"safe": bool, "reason": str}``.
    """
    if queue_freed:
        return {"safe": True, "reason": "queue_free() used and is_instance_valid() checked after every await"}
    return {"safe": False, "reason": "immediate free or unchecked validity; use queue_free() and is_instance_valid()"}


def godot_anti_untyped_vars_decision(typed: bool) -> Dict[str, object]:
    """Decide the Godot anti-untyped-vars decision.

    Args:
        typed: whether vars are typed.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if typed:
        return {"clean": True, "reason": "variables typed, no untyped vars"}
    return {"clean": False, "reason": "untyped vars; annotate everything"}


def godot_anti_child_reaching_up_decision(call_down: bool) -> Dict[str, object]:
    """Decide the Godot anti-child-reaching-up decision.

    Args:
        call_down: whether children call down, not reach up.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if call_down:
        return {"clean": True, "reason": "children call down and signal up, not reaching up"}
    return {"clean": False, "reason": "child reaching up to parents; call down and signal up instead"}


def godot_anti_logic_in_nodes_decision(logic_out: bool) -> Dict[str, object]:
    """Decide the Godot anti-logic-in-nodes decision.

    Args:
        logic_out: whether logic is out of nodes.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if logic_out:
        return {"clean": True, "reason": "logic kept out of nodes"}
    return {"clean": False, "reason": "logic bloated into nodes; move it out"}


def godot_anti_hard_get_node_paths_decision(unique: bool) -> Dict[str, object]:
    """Decide the Godot anti-hard-get-node-paths decision.

    Args:
        unique: whether node references use unique names/exported targets, not hard paths.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if unique:
        return {"clean": True, "reason": "node references use %UniqueName/exported targets, not hard paths"}
    return {"clean": False, "reason": "hard node paths; use %UniqueName or exported targets"}


def godot_anti_free_instead_of_queue_free_decision(queue_free: bool) -> Dict[str, object]:
    """Decide the Godot anti-free-instead-of-queue-free decision.

    Args:
        queue_free: whether queue_free() is used.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if queue_free:
        return {"clean": True, "reason": "queue_free() used for safe teardown"}
    return {"clean": False, "reason": "immediate free used; use queue_free() for safe teardown"}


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
