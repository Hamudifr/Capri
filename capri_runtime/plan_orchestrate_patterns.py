"""Plan Orchestrate patterns core (S493).

Deterministic, stdlib-only model of ECC's `plan-orchestrate` skill:
emitting one ECC slash command per plan step, with a fail-closed
gate that only allows scope-carrying commands (`/orch-add-feature`,
`/orch-fix-defect`, `/orch-change-feature`, `/orch-refine-code`,
`/plan`) and rejects everything else as `BLOCKED`. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> orchestration area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (unscoped command, wrong command map, bare step text,
  non-plan step, unprompted free-form, no plan source, plan without
  step ids, ignores blocked steps);
* ``PlanOrchestrateReview`` / ``review_plan_orchestrate_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_GATE", "AREA_SCOPE_MAP", "AREA_STEP_TEXT", "AREA_EXECUTION",
    "AREA_PLAN_SOURCE", "AREA_BLOCKED", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "PlanOrchestrateReview",
    "review_plan_orchestrate_code", "format_review",
]

AREA_GATE = "fail_closed_gate"
AREA_SCOPE_MAP = "scope_command_map"
AREA_STEP_TEXT = "step_prompt_text"
AREA_EXECUTION = "per_step_execution"
AREA_PLAN_SOURCE = "plan_source"
AREA_BLOCKED = "blocked_steps"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GATE: "Emit only scope-carrying commands; fail closed with BLOCKED otherwise",
    AREA_SCOPE_MAP: "Map each plan step to one scope-carrying orch command",
    AREA_STEP_TEXT: "Step descriptions start with [Plan: <path>#step-<id>]",
    AREA_EXECUTION: "Execute one command per step, wait for completion before next",
    AREA_PLAN_SOURCE: "Read plan from written plan artifacts, never memory",
    AREA_BLOCKED: "Unmapped, unsafe, or no-plan commands return BLOCKED",
}

IDIOMS: Dict[str, str] = {
    AREA_GATE: "Only scope-carrying commands pass; everything else fails closed",
    AREA_SCOPE_MAP: "Map step scope to the matching orch command and flag ambiguity",
    AREA_STEP_TEXT: "Preserve exact step text with the [Plan: path#step-id] prefix",
    AREA_EXECUTION: "Run one command per step, waiting for completion",
    AREA_PLAN_SOURCE: "Read the plan from its artifact and steps with ids",
    AREA_BLOCKED: "Return BLOCKED with the reason and continue with next step",
}


def _unscoped_command(code: str) -> bool:
    return bool(re.search(r"(?i)(command|orch|slash)", code)) and bool(
        re.search(r"(?i)(emit|invoke|execute|run|call)", code)
    ) and not bool(re.search(r"(?i)(scope.?carrying|allowed|gate|allowed.?command)", code))


def _wrong_command_map(code: str) -> bool:
    return bool(re.search(r"(?i)(orch|command|step)", code)) and bool(
        re.search(r"(?i)(map|map.*command|command.*map)", code)
    ) and not bool(re.search(r"(?i)(scope.?carrying|orch-add-feature|orch-fix-defect|orch-change-feature|orch-refine-code)", code))


def _bare_step_text(code: str) -> bool:
    return bool(re.search(r"(?i)(step|description)", code)) and bool(
        re.search(r"(?i)(command|prompt)", code)
    ) and not bool(re.search(r"(?i)(plan:|#step-|plan.?path)", code))


def _non_plan_step(code: str) -> bool:
    return bool(re.search(r"(?i)(step)", code)) and bool(
        re.search(r"(?i)(orch|execute|run)", code)
    ) and not bool(re.search(r"(?i)(plan|planned|step.?id)", code))


def _unprompted_freeform(code: str) -> bool:
    return bool(re.search(r"(?i)(execute|run|invoke)", code)) and bool(
        re.search(r"(?i)(free.?form|prompt.?only|no.?command)", code)
    ) and not bool(re.search(r"(?i)(orch|command|scope)", code))


def _no_plan_source(code: str) -> bool:
    return bool(re.search(r"(?i)(plan|orchestrat)", code)) and bool(
        re.search(r"(?i)(read|source)", code)
    ) and not bool(re.search(r"(?i)(plan.?artifact|written plan|plan.?file|memory)", code))


def _plan_without_step_ids(code: str) -> bool:
    return bool(re.search(r"(?i)(plan|steps)", code)) and bool(
        re.search(r"(?i)(no.?id|missing.?id|no.?step)", code)
    ) and not bool(re.search(r"(?i)(step.?id|step.?<.?id.?>|id.*step)", code))


def _ignores_blocked_steps(code: str) -> bool:
    return bool(re.search(r"(?i)(blocked|block)", code)) and bool(
        re.search(r"(?i)(step|command|skip|ignore)", code)
    ) and not bool(re.search(r"(?i)(continue|report|reason|fail.?closed)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "unscoped_command": "Executing commands that are not scope-carrying",
    "wrong_command_map": "Mapping steps to commands outside the scope-carrying set",
    "bare_step_text": "Step descriptions without the [Plan: path#step-id] prefix",
    "non_plan_step": "Executing a step that carries no plan context",
    "unprompted_freeform": "Executing free-form prompts without a command",
    "no_plan_source": "Orchestrating from memory instead of a written plan",
    "plan_without_step_ids": "Plan steps without step IDs",
    "ignores_blocked_steps": "Blocked steps ignored instead of reported and continued",
}
_ANTI_CHECKS = {
    "unscoped_command": _unscoped_command,
    "wrong_command_map": _wrong_command_map,
    "bare_step_text": _bare_step_text,
    "non_plan_step": _non_plan_step,
    "unprompted_freeform": _unprompted_freeform,
    "no_plan_source": _no_plan_source,
    "plan_without_step_ids": _plan_without_step_ids,
    "ignores_blocked_steps": _ignores_blocked_steps,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_GATE: ("fail closed gate", "gate", "scope-carrying"),
        AREA_SCOPE_MAP: ("scope command map", "command map", "map each step"),
        AREA_STEP_TEXT: ("step prompt text", "step text", "step description", "[plan"),
        AREA_EXECUTION: ("per step execution", "execute one command", "wait for completion"),
        AREA_PLAN_SOURCE: ("plan source", "written plan", "plan artifact"),
        AREA_BLOCKED: ("blocked steps", "blocked", "unmapped", "return blocked"),
    }
    for area in (AREA_BLOCKED, AREA_GATE, AREA_SCOPE_MAP, AREA_STEP_TEXT, AREA_EXECUTION, AREA_PLAN_SOURCE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_GATE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_GATE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class PlanOrchestrateReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_plan_orchestrate_code(code: str) -> PlanOrchestrateReview:
    area = classify_pattern_area(code)
    return PlanOrchestrateReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: PlanOrchestrateReview) -> str:
    lines = ["# Plan Orchestrate Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
