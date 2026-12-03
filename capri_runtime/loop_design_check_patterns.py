"""Loop Design Check patterns core (S505).

Deterministic, stdlib-only model of ECC's `loop-design-check` skill:
designing a goal-oriented agent loop or reviewing one for failure
modes — spinning, Goodhart-gaming the verifier, or running a wrong
answer to completion. Covers the 4-condition build gate, machine-
decidable goals, loop types (servo/regulator), plan/build/judge
skeletons, damping, and the five-failure-mode review checklist. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> design area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (vague goal, self-judging verifier, no damping,
  wrong loop type, skipped hand-run, acceptance editing, missing
  boundary conditions);
* ``LoopDesignCheckReview`` / ``review_loop_design_check_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_GATE", "AREA_GOAL", "AREA_TYPE", "AREA_SKELETON", "AREA_DAMPING",
    "AREA_LANDING", "AREA_REVIEW", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LoopDesignCheckReview", "review_loop_design_check_code", "format_review",
]

AREA_GATE = "build_gate"
AREA_GOAL = "decidable_goal"
AREA_TYPE = "loop_type"
AREA_SKELETON = "skeleton"
AREA_DAMPING = "damping"
AREA_LANDING = "landing_stages"
AREA_REVIEW = "failure_review"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GATE: "Build gate: 4 conditions (repeats, automatable verification, budget, tools)",
    AREA_GOAL: "Machine-decidable goal with boundary conditions and failure fallback",
    AREA_TYPE: "Loop type: servo, regulator, regulator-with-exit, or scheduled",
    AREA_SKELETON: "Skeleton: document-driven dispatch or plan/build/judge three roles",
    AREA_DAMPING: "Damping: retry cap, hard stop, human flips the last switch",
    AREA_LANDING: "Landing: hand-run once, harden into skill, then hang on cron",
    AREA_REVIEW: "Review: the five failure modes checklist",
}

IDIOMS: Dict[str, str] = {
    AREA_GATE: "Veto the build when any of the four conditions is missed",
    AREA_GOAL: "Define a machine-decidable done-criterion with boundaries and fallback",
    AREA_TYPE: "Pick servo for a clear done test, regulator for ongoing maintenance",
    AREA_SKELETON: "Use document-driven dispatch for maintenance, plan/build/judge for greenfield",
    AREA_DAMPING: "Add retry cap, hard stop, and a human-controlled final switch",
    AREA_LANDING: "Land in three stages: hand-run, harden, then automate",
    AREA_REVIEW: "Run the loop past each of the five failure modes",
}


def _vague_goal(code: str) -> bool:
    return bool(re.search(r"(?i)(goal|done.?criterion|exit.?condition)", code)) and bool(
        re.search(r"(?i)(vague|make.?it.?good|sharper|undecidable)", code)
    ) and not bool(re.search(r"(?i)(decidable|machine.?verifiable|yes.?no)", code))


def _self_judging(code: str) -> bool:
    return bool(re.search(r"(?i)(judge|verif|acceptance)", code)) and bool(
        re.search(r"(?i)(looks.?ok|looks.?right|defendant|self.?judg)", code)
    ) and not bool(re.search(r"(?i)(independent|deterministic|reconcile|exit.?code)", code))


def _no_damping(code: str) -> bool:
    return bool(re.search(r"(?i)(loop|feedback)", code)) and bool(
        re.search(r"(?i)(no.?damping|without.*damping|undamped|oscillat)", code)
    ) and not bool(re.search(r"(?i)(retry.?cap|hard.?stop|dampen)", code))


def _wrong_loop_type(code: str) -> bool:
    return bool(re.search(r"(?i)(loop|type)", code)) and bool(
        re.search(r"(?i)(wrong.?loop|wrong.?type|mismatched)", code)
    ) and not bool(re.search(r"(?i)(servo|regulator|correct.?type)", code))


def _skip_hand_run(code: str) -> bool:
    return bool(re.search(r"(?i)(land|automat|cron)", code)) and bool(
        re.search(r"(?i)(skip.?hand|no.?hand.?run|fully.?automatic.?day.?one)", code)
    ) and not bool(re.search(r"(?i)(hand.?run.*first|hand.?run.*done|three.?stages|with.*hand.?run)", code))


def _acceptance_editing(code: str) -> bool:
    return bool(re.search(r"(?i)(acceptance|done.?criterion)", code)) and bool(
        re.search(r"(?i)(edit.*acceptance|change.*acceptance|loosen)", code)
    ) and not bool(re.search(r"(?i)(frozen|immutable|may.?not.?edit)", code))


def _no_boundaries(code: str) -> bool:
    return bool(re.search(r"(?i)(goal|done.?criterion)", code)) and bool(
        re.search(r"(?i)(no.?boundar|without.*boundar|missing.*boundar)", code)
    ) and not bool(re.search(r"(?i)(\bwith\s+boundar|boundar.*defined|must.?not|anti.?goodhart)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "vague_goal": "Goal is a vague platitude the comparator cannot judge",
    "self_judging": "Verification done by the defendant itself (looks-ok judging)",
    "no_damping": "Feedback loop with no damping (oscillation / runaway)",
    "wrong_loop_type": "Loop type mismatched to the task shape",
    "skip_hand_run": "Going fully automatic on day one without a hand-run",
    "acceptance_editing": "Build editing the acceptance conditions to pass",
    "no_boundaries": "Goal without boundary conditions (license to cheat)",
}
_ANTI_CHECKS = {
    "vague_goal": _vague_goal,
    "self_judging": _self_judging,
    "no_damping": _no_damping,
    "wrong_loop_type": _wrong_loop_type,
    "skip_hand_run": _skip_hand_run,
    "acceptance_editing": _acceptance_editing,
    "no_boundaries": _no_boundaries,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_GATE: ("build gate", "4-condition", "four conditions", "should you build"),
        AREA_GOAL: ("decidable goal", "machine-decidable", "done criterion", "goal"),
        AREA_TYPE: ("loop type", "servo", "regulator", "loop type pick"),
        AREA_SKELETON: ("skeleton", "plan build judge", "document-driven dispatch"),
        AREA_DAMPING: ("damping", "retry cap", "hard stop"),
        AREA_LANDING: ("landing stages", "land in three", "hand-run", "cron"),
        AREA_REVIEW: ("failure review", "five failure modes", "review checklist"),
    }
    for area in (AREA_GATE, AREA_GOAL, AREA_TYPE, AREA_SKELETON, AREA_DAMPING, AREA_LANDING, AREA_REVIEW):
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
class LoopDesignCheckReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_loop_design_check_code(code: str) -> LoopDesignCheckReview:
    area = classify_pattern_area(code)
    return LoopDesignCheckReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: LoopDesignCheckReview) -> str:
    lines = ["# Loop Design Check Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
