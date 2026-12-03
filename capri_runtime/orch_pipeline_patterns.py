"""Orchestrate Pipeline patterns core (S511).

Deterministic, stdlib-only model of ECC's `orch-pipeline` skill: the
shared gated Research-Plan-TDD-Review-Commit engine behind the
`orch-*` family. Phases 0-6, the size classifier (trivial/small/
standard/large), the agent/command map, security-review triggers, and
the two human gates (plan approval, commit confirmation). The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> pipeline area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (skipped gate, no size classifier, unbounded scope,
  skipped security trigger, hand-rolled phase work, missing
  handoff artifacts, non-conventional commits);
* ``OrchPipelineReview`` / ``review_orch_pipeline_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PHASES", "AREA_SIZE", "AREA_GATES", "AREA_AGENTS", "AREA_SECURITY", "AREA_HANDOFF",
    "AREA_COMMITS", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OrchPipelineReview", "review_orch_pipeline_code", "format_review",
]

AREA_PHASES = "phase_flow"
AREA_SIZE = "size_classifier"
AREA_GATES = "human_gates"
AREA_AGENTS = "agent_map"
AREA_SECURITY = "security_trigger"
AREA_HANDOFF = "handoff_artifacts"
AREA_COMMITS = "conventional_commits"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PHASES: "Phase flow: 0 Intake, 1 Research, 2 Plan, 4 TDD, 5 Review, 6 Commit",
    AREA_SIZE: "Size classifier: trivial / small / standard / large tiers",
    AREA_GATES: "Human gates: Gate 1 after Plan, Gate 2 before Commit",
    AREA_AGENTS: "Agent map: planner, tdd-guide, code-reviewer, security-reviewer",
    AREA_SECURITY: "Security trigger: auth, input, queries, paths, APIs, crypto, secrets",
    AREA_HANDOFF: "Handoff artifacts: task_list and planning docs are the state",
    AREA_COMMITS: "Conventional commits: one per logical chunk",
}

IDIOMS: Dict[str, str] = {
    AREA_PHASES: "Run phases in order; each phase delegates to its agent",
    AREA_SIZE: "Score size on three signals and take the highest tier",
    AREA_GATES: "Stop at both gates; the pipeline is gated, not autonomous",
    AREA_AGENTS: "Delegate each phase to the matching ECC agent",
    AREA_SECURITY: "Pull in security-reviewer on any security-trigger touch",
    AREA_HANDOFF: "Carry no hidden state; planning docs are the handoff",
    AREA_COMMITS: "Commit conventionally, one logical change per commit",
}


def _skipped_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(gate)", code)) and bool(
        re.search(r"(?i)(skip.*gate|bypass.*gate|no.*gate)", code)
    ) and not bool(re.search(r"(?i)(approve|honor|confirm)", code))


def _no_size_classifier(code: str) -> bool:
    return bool(re.search(r"(?i)(size|tier|blast)", code)) and bool(
        re.search(r"(?i)(no.*size|skip.*size|ignore.*tier)", code)
    ) and not bool(re.search(r"(?i)(size.*classif.*ran|classif.*size.*ran|tier.*scored|scored.*tier)", code))


def _unbounded_scope(code: str) -> bool:
    return bool(re.search(r"(?i)(scope|phase)", code)) and bool(
        re.search(r"(?i)(unbounded|unscoped|no.*limit)", code)
    ) and not bool(re.search(r"(?i)(\bscoped\b|with.*scope|\bbound\b.*scope|scope.*defined|limit.*set)", code))


def _skipped_security(code: str) -> bool:
    return bool(re.search(r"(?i)(security|trigger)", code)) and bool(
        re.search(r"(?i)(skip.*security|omit.*security.?review|no.*security.?reviewer)", code)
    ) and not bool(re.search(r"(?i)(with.*security.?review|security.?review.*ran|security.?reviewer.*added)", code))


def _hand_rolled_phases(code: str) -> bool:
    return bool(re.search(r"(?i)(phase|implement)", code)) and bool(
        re.search(r"(?i)(inline|hand.?roll|do.*it.*in.?line)", code)
    ) and not bool(re.search(r"(?i)(delegate|agent)", code))


def _missing_handoff(code: str) -> bool:
    return bool(re.search(r"(?i)(handoff|task.?list)", code)) and bool(
        re.search(r"(?i)(missing.*handoff|no.*handoff|hidden.*state)", code)
    ) and not bool(re.search(r"(?i)(task.?list|planning.*doc|artifact)", code))


def _bad_commits(code: str) -> bool:
    return bool(re.search(r"(?i)(commit)", code)) and bool(
        re.search(r"(?i)(non.?conventional|free.?form|no.*message|misc)", code)
    ) and not bool(re.search(r"(?i)(conventional.*commit|feat:|fix:|refactor:)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "skipped_gate": "A human gate skipped or bypassed",
    "no_size_classifier": "Work proceeds without a size tier",
    "unbounded_scope": "Scope or phases left unbounded",
    "skipped_security": "Security trigger touched without security-reviewer",
    "hand_rolled_phases": "Phase work done inline instead of delegated",
    "missing_handoff": "No handoff artifacts; hidden pipeline state",
    "bad_commits": "Non-conventional commits or missing commit messages",
}
_ANTI_CHECKS = {
    "skipped_gate": _skipped_gate,
    "no_size_classifier": _no_size_classifier,
    "unbounded_scope": _unbounded_scope,
    "skipped_security": _skipped_security,
    "hand_rolled_phases": _hand_rolled_phases,
    "missing_handoff": _missing_handoff,
    "bad_commits": _bad_commits,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PHASES: ("phase flow", "phases", "research plan tdd"),
        AREA_SIZE: ("size classifier", "size", "tier"),
        AREA_GATES: ("human gates", "gate 1", "gate 2", "gated"),
        AREA_AGENTS: ("agent map", "agents", "planner", "tdd-guide"),
        AREA_SECURITY: ("security trigger", "security-reviewer", "trigger"),
        AREA_HANDOFF: ("handoff artifacts", "task_list", "handoff"),
        AREA_COMMITS: ("conventional commits", "commit"),
    }
    for area in (AREA_PHASES, AREA_SIZE, AREA_GATES, AREA_AGENTS, AREA_SECURITY, AREA_HANDOFF, AREA_COMMITS):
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
class OrchPipelineReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_orch_pipeline_code(code: str) -> OrchPipelineReview:
    area = classify_pattern_area(code)
    return OrchPipelineReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: OrchPipelineReview) -> str:
    lines = ["# Orchestrate Pipeline Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
