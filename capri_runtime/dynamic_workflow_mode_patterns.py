"""Dynamic Workflow Mode patterns core (S494).

Deterministic, stdlib-only model of ECC's `dynamic-workflow-mode`
skill: producing a task-local harness template (Objective / Inputs /
Outputs / Eval / Handoff) with action-to-tool bindings and an entity
scope, plus an eval gate table with a deterministic pass condition. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> template area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (memory-built, non-eval gate, action not bound, scope
  mismatch, template drift, prompt copy, no deterministic pass,
  stale bindings);
* ``DynamicWorkflowModeReview`` /
  ``review_dynamic_workflow_mode_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TEMPLATE", "AREA_ACTIONS", "AREA_SCOPE", "AREA_GATE", "AREA_EVAL",
    "AREA_HANDOFF", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DynamicWorkflowModeReview", "review_dynamic_workflow_mode_code",
    "format_review",
]

AREA_TEMPLATE = "harness_template"
AREA_ACTIONS = "action_bindings"
AREA_SCOPE = "entity_scope"
AREA_GATE = "eval_gate"
AREA_EVAL = "eval_check"
AREA_HANDOFF = "handoff"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TEMPLATE: "Task-local harness template: Objective/Inputs/Outputs/Eval/Handoff",
    AREA_ACTIONS: "Action-to-tool bindings for each task action",
    AREA_SCOPE: "Entity scope limiting task authority",
    AREA_GATE: "Eval gate table gating completion",
    AREA_EVAL: "Eval checks with deterministic pass condition",
    AREA_HANDOFF: "Handoff: who continues, what changes, what is deferred",
}

IDIOMS: Dict[str, str] = {
    AREA_TEMPLATE: "Write the task-local template in full before acting",
    AREA_ACTIONS: "Bind every action to a specific tool",
    AREA_SCOPE: "Restrict the task to the declared entity scope",
    AREA_GATE: "Gate completion on the eval check table",
    AREA_EVAL: "Define eval checks with a deterministic pass condition",
    AREA_HANDOFF: "Hand off concisely: owner, next action, deferred items",
}


def _memory_built(code: str) -> bool:
    return bool(re.search(r"(?i)(template|workflow|harness)", code)) and bool(
        re.search(r"(?i)(from.?memory|memory.?only|recall)", code)
    ) and not bool(re.search(r"(?i)(objective|inputs|outputs|eval|handoff)", code))


def _non_eval_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(gate|complete|done|finish)", code)) and bool(
        re.search(r"(?i)(workflow|template|task)", code)
    ) and not bool(re.search(r"(?i)(eval|eval.?gate|eval.?check)", code))


def _action_not_bound(code: str) -> bool:
    return bool(re.search(r"(?i)(action|tool|bind)", code)) and bool(
        re.search(r"(?i)(workflow|template|task)", code)
    ) and not bool(re.search(r"(?i)(bind|bound|action.?to.?tool)", code))


def _scope_mismatch(code: str) -> bool:
    return bool(re.search(r"(?i)(scope|entity)", code)) and bool(
        re.search(r"(?i)(workflow|task|action)", code)
    ) and bool(re.search(r"(?i)(exceed|outside|beyond|unauthorized)", code))


def _template_drift(code: str) -> bool:
    return bool(re.search(r"(?i)(template|workflow)", code)) and bool(
        re.search(r"(?i)(drift|stale|old|outdated)", code)
    ) and not bool(re.search(r"(?i)(refresh|update|reload)", code))


def _prompt_copy(code: str) -> bool:
    return bool(re.search(r"(?i)(prompt|instruction)", code)) and bool(
        re.search(r"(?i)(copy|paste|duplicate|whole.*prompt)", code)
    ) and not bool(re.search(r"(?i)(condense|summarize|delegation)", code))


def _no_deterministic_pass(code: str) -> bool:
    return bool(re.search(r"(?i)(eval|pass|gate)", code)) and bool(
        re.search(r"(?i)(workflow|task)", code)
    ) and not bool(re.search(r"(?i)(deterministic|pass.?condition|fixed.*pass|fixed.*fail)", code))


def _stale_bindings(code: str) -> bool:
    return bool(re.search(r"(?i)(binding|bindings|action.?tool)", code)) and bool(
        re.search(r"(?i)(stale|old|outdated|wrong)", code)
    ) and not bool(re.search(r"(?i)(refresh|update|re.?bind)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "memory_built": "Template built from memory instead of a written task-local one",
    "non_eval_gate": "Completion gated without an eval check",
    "action_not_bound": "Actions not bound to tools",
    "scope_mismatch": "Task acts outside its declared entity scope",
    "template_drift": "Template drifts stale against the task",
    "prompt_copy": "Copying full prompts instead of delegating concisely",
    "no_deterministic_pass": "Eval gate without a deterministic pass condition",
    "stale_bindings": "Action-to-tool bindings stale or wrong",
}
_ANTI_CHECKS = {
    "memory_built": _memory_built,
    "non_eval_gate": _non_eval_gate,
    "action_not_bound": _action_not_bound,
    "scope_mismatch": _scope_mismatch,
    "template_drift": _template_drift,
    "prompt_copy": _prompt_copy,
    "no_deterministic_pass": _no_deterministic_pass,
    "stale_bindings": _stale_bindings,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TEMPLATE: ("harness template", "template", "objective inputs outputs"),
        AREA_ACTIONS: ("action bindings", "action-to-tool", "action tool"),
        AREA_SCOPE: ("entity scope", "scope", "authority"),
        AREA_GATE: ("eval gate", "gate", "completion gate"),
        AREA_EVAL: ("eval check", "eval", "deterministic pass"),
        AREA_HANDOFF: ("handoff", "deferred", "next action"),
    }
    for area in (AREA_TEMPLATE, AREA_ACTIONS, AREA_SCOPE, AREA_GATE, AREA_EVAL, AREA_HANDOFF):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TEMPLATE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TEMPLATE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class DynamicWorkflowModeReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_dynamic_workflow_mode_code(code: str) -> DynamicWorkflowModeReview:
    area = classify_pattern_area(code)
    return DynamicWorkflowModeReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DynamicWorkflowModeReview) -> str:
    lines = ["# Dynamic Workflow Mode Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
