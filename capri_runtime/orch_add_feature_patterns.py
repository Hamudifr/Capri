"""Orchestrate Add Feature patterns core (S507).

Deterministic, stdlib-only model of ECC's `orch-add-feature` skill:
a thin wrapper over the shared `orch-pipeline` engine that
bootstraps a new capability from a gap. Phase mask 0 -> 1 -> 2 -> 4 ->
5 -> 6 (skip 3, no scaffold for an existing repo), two human gates
(Gate 1 plan approval, Gate 2 pre-commit), and TDD-first. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> phase area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (skipped Gate 1, pre-implementation commit, missing
  TDD, skipped research, stale plan after Gate 1, unscoped phases);
* ``OrchAddFeatureReview`` / ``review_orch_add_feature_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PHASES", "AREA_GATES", "AREA_TDD", "AREA_INPUT", "AREA_OUTPUT", "AREA_GATE2",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OrchAddFeatureReview", "review_orch_add_feature_code", "format_review",
]

AREA_PHASES = "phase_mask"
AREA_GATES = "human_gates"
AREA_TDD = "tdd_first"
AREA_INPUT = "gap_intake"
AREA_OUTPUT = "feature_output"
AREA_GATE2 = "commit_gate"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PHASES: "Phase mask: 0 -> 1 -> 2 -> 4 -> 5 -> 6 (skip 3 scaffold)",
    AREA_GATES: "Human gates: Gate 1 plan approval, Gate 2 pre-commit",
    AREA_TDD: "TDD-first: write the failing test before implementation",
    AREA_INPUT: "Gap intake: a clear statement that the capability does not exist",
    AREA_OUTPUT: "Feature output: new capability, conventional feat commit",
    AREA_GATE2: "Commit gate: commit only after Gate 2 confirmation",
}

IDIOMS: Dict[str, str] = {
    AREA_PHASES: "Run the phase mask in order; skip phase 3 for existing repos",
    AREA_GATES: "Stop at Gate 1 for plan approval and Gate 2 before commit",
    AREA_TDD: "Write the failing test first; implementation follows until green",
    AREA_INPUT: "Confirm a genuine gap before starting the pipeline",
    AREA_OUTPUT: "Ship the feature with a conventional commit and passing tests",
    AREA_GATE2: "Never commit before Gate 2 confirmation",
}


def _skip_gate1(code: str) -> bool:
    return bool(re.search(r"(?i)(plan|gate)", code)) and bool(
        re.search(r"(?i)(skip.*gate|gate.?1.*skip|skip.*plan)", code)
    ) and not bool(re.search(r"(?i)(approve|gate.?1.*approve)", code))


def _pre_impl_commit(code: str) -> bool:
    return bool(re.search(r"(?i)(implement|code|feature|commit)", code)) and bool(
        re.search(r"(?i)(commit.*before.*implement|commit.*before.*gate|pre.?implementation.*commit)", code)
    ) and not bool(re.search(r"(?i)(gate.?2.*approved|approved.*before.*commit|confirm.*before.*commit|pre.?commit.*confirmed)", code))


def _missing_tdd(code: str) -> bool:
    return bool(re.search(r"(?i)(feature|implement|test)", code)) and bool(
        re.search(r"(?i)(no.?tdd|skip.*tdd|test.?last|after.?implementation)", code)
    ) and not bool(re.search(r"(?i)(failing.*test|tdd.?first|test.?first)", code))


def _skipped_research(code: str) -> bool:
    return bool(re.search(r"(?i)(research|phase.?1)", code)) and bool(
        re.search(r"(?i)(skip.*research|no.?research|unresearched)", code)
    ) and not bool(re.search(r"(?i)(with.*research|research.*done|research.*performed|research.*phase.*ran)", code))


def _stale_plan(code: str) -> bool:
    return bool(re.search(r"(?i)(plan|gate.?1)", code)) and bool(
        re.search(r"(?i)(stale.*plan|plan.*changed.*after|modify.*after.*approval)", code)
    ) and not bool(re.search(r"(?i)(re.?plan|refresh.*plan|re-?approve)", code))


def _unscoped_phases(code: str) -> bool:
    return bool(re.search(r"(?i)(phase|mask)", code)) and bool(
        re.search(r"(?i)(unscoped|out.?of.?order|random.*order)", code)
    ) and not bool(re.search(r"(?i)(in.?order|mask.*0|proper.*order|sequential.*order)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "skipped_gate1": "Implementation started without Gate 1 plan approval",
    "pre_impl_commit": "Commit before implementation or before Gate 2",
    "missing_tdd": "Implementation without TDD-first (failing test first)",
    "skipped_research": "Phase 1 research skipped for a non-trivial feature",
    "stale_plan": "Plan modified after Gate 1 approval",
    "unscoped_phases": "Phases run out of order or without the phase mask",
}
_ANTI_CHECKS = {
    "skipped_gate1": _skip_gate1,
    "pre_impl_commit": _pre_impl_commit,
    "missing_tdd": _missing_tdd,
    "skipped_research": _skipped_research,
    "stale_plan": _stale_plan,
    "unscoped_phases": _unscoped_phases,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PHASES: ("phase mask", "phase 0", "phase mask 0", "skip 3"),
        AREA_GATES: ("human gates", "gate 1", "gate 2", "gates"),
        AREA_TDD: ("tdd-first", "tdd", "failing test"),
        AREA_INPUT: ("gap intake", "capability gap", "does not exist"),
        AREA_OUTPUT: ("feature output", "feat commit", "new capability"),
        AREA_GATE2: ("commit gate", "pre-commit", "commit gate"),
    }
    for area in (AREA_PHASES, AREA_GATES, AREA_TDD, AREA_INPUT, AREA_OUTPUT, AREA_GATE2):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PHASES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PHASES])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class OrchAddFeatureReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_orch_add_feature_code(code: str) -> OrchAddFeatureReview:
    area = classify_pattern_area(code)
    return OrchAddFeatureReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: OrchAddFeatureReview) -> str:
    lines = ["# Orchestrate Add Feature Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
