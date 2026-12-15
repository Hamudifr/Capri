"""Orchestrate Build MVP patterns core (S508).

Deterministic, stdlib-only model of ECC's `orch-build-mvp` skill:
bootstrapping a working MVP from a design or spec document (SDD,
PRD, system_design). Reads the doc, plans thin vertical slices,
scaffolds the first end-to-end slice, then drives a generator-
evaluator build loop (GAN harness) with review and gated feature
commits. Phase mask 0 -> 1 -> 2 -> 3 -> 4 -> 5 -> 6; Gate 1 (slice
plan) and Gate 2 (pre-commit). The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> build area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (breadth-first slices, skipped spec read, missing
  GAN harness, skipped Gate 1, unscoped eval mode, commit before
  Gate 2);
* ``OrchBuildMvpReview`` / ``review_orch_build_mvp_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SPEC", "AREA_SLICES", "AREA_GAN", "AREA_GATES", "AREA_COMMITS", "AREA_EVAL_MODE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OrchBuildMvpReview", "review_orch_build_mvp_code", "format_review",
"orch_build_mvp_patterns_spec_intake_decision", "orch_build_mvp_patterns_vertical_slices_decision", "orch_build_mvp_patterns_gan_harness_decision", "orch_build_mvp_patterns_human_gates_decision", "orch_build_mvp_patterns_feat_commits_decision", "orch_build_mvp_patterns_eval_mode_decision", "orch_build_mvp_patterns_anti_breadth_first_slices_decision", "orch_build_mvp_patterns_anti_skipped_spec_read_decision", "orch_build_mvp_patterns_anti_missing_gan_harness_decision", "orch_build_mvp_patterns_anti_skipped_gate1_decision", "orch_build_mvp_patterns_anti_bad_eval_mode_decision", "orch_build_mvp_patterns_anti_commit_before_gate2_decision", ]

AREA_SPEC = "spec_intake"
AREA_SLICES = "vertical_slices"
AREA_GAN = "gan_harness"
AREA_GATES = "human_gates"
AREA_COMMITS = "feat_commits"
AREA_EVAL_MODE = "eval_mode"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SPEC: "Spec intake: read the SDD/PRD, extract scope, locked decisions, features",
    AREA_SLICES: "Vertical slices: thin end-to-end paths, not all-models-then-all-views",
    AREA_GAN: "GAN harness: spec.md + eval-rubric + /gan-build --skip-planner loop",
    AREA_GATES: "Human gates: Gate 1 slice-plan approval, Gate 2 pre-commit",
    AREA_COMMITS: "Feat commits: scaffold and each slice committed separately",
    AREA_EVAL_MODE: "Eval mode: playwright for UI, code-only for non-UI slices",
}

IDIOMS: Dict[str, str] = {
    AREA_SPEC: "Read the spec doc first; extract scope, locked decisions, and features",
    AREA_SLICES: "Order thin vertical slices; one end-to-end path before more",
    AREA_GAN: "Reuse the GAN harness; drive generator -> evaluator until it passes",
    AREA_GATES: "Stop at Gate 1 for the slice plan and Gate 2 before each commit",
    AREA_COMMITS: "Commit scaffold and each slice as separate feat commits",
    AREA_EVAL_MODE: "Pick playwright for UI slices and code-only for the rest",
}


def _breadth_first(code: str) -> bool:
    return bool(re.search(r"(?i)(slice|slice.?plan)", code)) and bool(
        re.search(r"(?i)(all.?models.?then|all.?views|breadth.?first|flat.*list)", code)
    ) and not bool(re.search(r"(?i)(vertical|end.?to.?end|one.?path)", code))


def _skip_spec(code: str) -> bool:
    return bool(re.search(r"(?i)(spec|sdd|prd)", code)) and bool(
        re.search(r"(?i)(skip.*spec|skip.*read|not.?read.*spec|no.?spec.?read)", code)
    ) and not bool(re.search(r"(?i)(read.*spec.*first|spec.*read.*first|ingest.*spec|read.*spec.*done)", code))


def _no_gan(code: str) -> bool:
    return bool(re.search(r"(?i)(build|loop|iteration|hand.?roll|gan)", code)) and bool(
        re.search(r"(?i)(hand.?roll|manual.?iterate|no.?gan)", code)
    ) and not bool(re.search(r"(?i)(gan.?harness|gan-build|generator.?evaluator)", code))


def _skip_gate1(code: str) -> bool:
    return bool(re.search(r"(?i)(gate|plan)", code)) and bool(
        re.search(r"(?i)(skip.*gate|gate.?1.*skip|skip.*slice.*plan)", code)
    ) and not bool(re.search(r"(?i)(approve|gate.?1.*approve)", code))


def _bad_eval_mode(code: str) -> bool:
    return bool(re.search(r"(?i)(eval.?mode|playwright|code.?only)", code)) and bool(
        re.search(r"(?i)(wrong.?eval|playwright.*non.?ui|eval.*mismatch)", code)
    ) and not bool(re.search(r"(?i)(eval.*matched|matched.*eval|choose.*eval|eval.*chosen|non.?ui.*code.?only)", code))


def _commit_before_gate2(code: str) -> bool:
    return bool(re.search(r"(?i)(commit|slice)", code)) and bool(
        re.search(r"(?i)(commit.*before.*confirm|commit.*without.*confirmation|skip.*gate.?2.*commit)", code)
    ) and not bool(re.search(r"(?i)(confirmed.*before.*commit|gate.?2.*confirmed|confirm.*before.*commit)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "breadth_first_slices": "Slices planned breadth-first instead of thin vertical paths",
    "skipped_spec_read": "MVP built without reading the design/spec doc",
    "missing_gan_harness": "Hand-rolling the build loop instead of the GAN harness",
    "skipped_gate1": "Building before Gate 1 slice-plan approval",
    "bad_eval_mode": "Eval mode mismatched to the slice (playwright on non-UI)",
    "commit_before_gate2": "Committing before Gate 2 confirmation",
}
_ANTI_CHECKS = {
    "breadth_first_slices": _breadth_first,
    "skipped_spec_read": _skip_spec,
    "missing_gan_harness": _no_gan,
    "skipped_gate1": _skip_gate1,
    "bad_eval_mode": _bad_eval_mode,
    "commit_before_gate2": _commit_before_gate2,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SPEC: ("spec intake", "spec doc", "sdd", "prd", "design doc"),
        AREA_SLICES: ("vertical slices", "slices", "end-to-end path"),
        AREA_GAN: ("gan harness", "gan build", "generator evaluator"),
        AREA_GATES: ("human gates", "gate 1", "gate 2", "slice plan approval"),
        AREA_COMMITS: ("feat commits", "commit", "feat commit"),
        AREA_EVAL_MODE: ("eval mode", "playwright", "code-only"),
    }
    for area in (AREA_GATES, AREA_SPEC, AREA_SLICES, AREA_GAN, AREA_COMMITS, AREA_EVAL_MODE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SPEC


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SPEC])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def orch_build_mvp_patterns_spec_intake_decision(ok: bool) -> dict:
    """Decide the spec_intake decision.

    Grounded in the orch_build_mvp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"spec_intake": bool, "reason": str}``.
    """
    if ok:
        return {"spec_intake": True, "reason": "Read the spec doc first; extract scope, locked decisions, and features"}
    return {"spec_intake": False, "reason": "the spec_intake idiom is not satisfied"}
def orch_build_mvp_patterns_vertical_slices_decision(ok: bool) -> dict:
    """Decide the vertical_slices decision.

    Grounded in the orch_build_mvp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"vertical_slices": bool, "reason": str}``.
    """
    if ok:
        return {"vertical_slices": True, "reason": "Order thin vertical slices; one end-to-end path before more"}
    return {"vertical_slices": False, "reason": "the vertical_slices idiom is not satisfied"}
def orch_build_mvp_patterns_gan_harness_decision(ok: bool) -> dict:
    """Decide the gan_harness decision.

    Grounded in the orch_build_mvp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"gan_harness": bool, "reason": str}``.
    """
    if ok:
        return {"gan_harness": True, "reason": "Reuse the GAN harness; drive generator -> evaluator until it passes"}
    return {"gan_harness": False, "reason": "the gan_harness idiom is not satisfied"}
def orch_build_mvp_patterns_human_gates_decision(ok: bool) -> dict:
    """Decide the human_gates decision.

    Grounded in the orch_build_mvp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"human_gates": bool, "reason": str}``.
    """
    if ok:
        return {"human_gates": True, "reason": "Stop at Gate 1 for the slice plan and Gate 2 before each commit"}
    return {"human_gates": False, "reason": "the human_gates idiom is not satisfied"}
def orch_build_mvp_patterns_feat_commits_decision(ok: bool) -> dict:
    """Decide the feat_commits decision.

    Grounded in the orch_build_mvp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"feat_commits": bool, "reason": str}``.
    """
    if ok:
        return {"feat_commits": True, "reason": "Commit scaffold and each slice as separate feat commits"}
    return {"feat_commits": False, "reason": "the feat_commits idiom is not satisfied"}
def orch_build_mvp_patterns_eval_mode_decision(ok: bool) -> dict:
    """Decide the eval_mode decision.

    Grounded in the orch_build_mvp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"eval_mode": bool, "reason": str}``.
    """
    if ok:
        return {"eval_mode": True, "reason": "Pick playwright for UI slices and code-only for the rest"}
    return {"eval_mode": False, "reason": "the eval_mode idiom is not satisfied"}
def orch_build_mvp_patterns_anti_breadth_first_slices_decision(clean: bool) -> dict:
    """Decide the orch_build_mvp_patterns anti-breadth_first_slices decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Slices planned breadth-first instead of thin vertical paths"}
    return {"clean": False, "reason": "anti-pattern present: Slices planned breadth-first instead of thin vertical paths"}
def orch_build_mvp_patterns_anti_skipped_spec_read_decision(clean: bool) -> dict:
    """Decide the orch_build_mvp_patterns anti-skipped_spec_read decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: MVP built without reading the design/spec doc"}
    return {"clean": False, "reason": "anti-pattern present: MVP built without reading the design/spec doc"}
def orch_build_mvp_patterns_anti_missing_gan_harness_decision(clean: bool) -> dict:
    """Decide the orch_build_mvp_patterns anti-missing_gan_harness decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hand-rolling the build loop instead of the GAN harness"}
    return {"clean": False, "reason": "anti-pattern present: Hand-rolling the build loop instead of the GAN harness"}
def orch_build_mvp_patterns_anti_skipped_gate1_decision(clean: bool) -> dict:
    """Decide the orch_build_mvp_patterns anti-skipped_gate1 decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Building before Gate 1 slice-plan approval"}
    return {"clean": False, "reason": "anti-pattern present: Building before Gate 1 slice-plan approval"}
def orch_build_mvp_patterns_anti_bad_eval_mode_decision(clean: bool) -> dict:
    """Decide the orch_build_mvp_patterns anti-bad_eval_mode decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Eval mode mismatched to the slice (playwright on non-UI)"}
    return {"clean": False, "reason": "anti-pattern present: Eval mode mismatched to the slice (playwright on non-UI)"}
def orch_build_mvp_patterns_anti_commit_before_gate2_decision(clean: bool) -> dict:
    """Decide the orch_build_mvp_patterns anti-commit_before_gate2 decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Committing before Gate 2 confirmation"}
    return {"clean": False, "reason": "anti-pattern present: Committing before Gate 2 confirmation"}


@dataclass(frozen=True)
class OrchBuildMvpReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_orch_build_mvp_code(code: str) -> OrchBuildMvpReview:
    area = classify_pattern_area(code)
    return OrchBuildMvpReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: OrchBuildMvpReview) -> str:
    lines = ["# Orchestrate Build MVP Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
