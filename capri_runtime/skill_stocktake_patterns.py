"""Skill Stocktake patterns core (S533).

Deterministic, stdlib-only model of ECC's `skill-stocktake` skill:
auditing all installed skills and keeping the installed skill library
healthy — Quick Scan for daily maintenance and Full Stocktake for
seasonal reviews, with blind evaluation and a summary table. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> stocktake area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (skip mtime check, blanket verdict, vague reason,
  no overlap check, stale references, no freshness verification,
  no usage frequency, origin branching);
* ``SkillStocktakeReview`` / ``review_skill_stocktake_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SCAN", "AREA_EVAL", "AREA_VERDICT", "AREA_REASON", "AREA_TABLE", "AREA_CONSOLIDATE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SkillStocktakeReview", "review_skill_stocktake_code", "format_review",
"skill_stocktake_patterns_scan_decision", "skill_stocktake_patterns_evaluation_decision", "skill_stocktake_patterns_verdict_decision", "skill_stocktake_patterns_reason_quality_decision", "skill_stocktake_patterns_summary_table_decision", "skill_stocktake_patterns_consolidation_decision", "skill_stocktake_patterns_anti_skip_mtime_decision", "skill_stocktake_patterns_anti_blanket_verdict_decision", "skill_stocktake_patterns_anti_vague_reason_decision", "skill_stocktake_patterns_anti_no_overlap_check_decision", "skill_stocktake_patterns_anti_stale_references_decision", "skill_stocktake_patterns_anti_no_freshness_verify_decision", "skill_stocktake_patterns_anti_no_usage_frequency_decision", "skill_stocktake_patterns_anti_origin_branching_decision", ]

AREA_SCAN = "scan"
AREA_EVAL = "evaluation"
AREA_VERDICT = "verdict"
AREA_REASON = "reason_quality"
AREA_TABLE = "summary_table"
AREA_CONSOLIDATE = "consolidation"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCAN: "Scan: enumerate all skills; Quick Scan uses mtime, Full Stocktake evaluates each",
    AREA_EVAL: "Evaluation: blind checklist across actionability, scope fit, uniqueness, currency",
    AREA_VERDICT: "Verdict: Keep, Improve, Update, Retire, or Merge into a named target",
    AREA_REASON: "Reason quality: self-contained, decision-enabling reasons, never bare 'unchanged'",
    AREA_TABLE: "Summary table: skill, usage, verdict, and reason per skill",
    AREA_CONSOLIDATE: "Consolidation: confirm retire/merge/improve with the user before acting",
}

IDIOMS: Dict[str, str] = {
    AREA_SCAN: "Scan all skills; Quick Scan via mtime, Full Stocktake evaluates every skill",
    AREA_EVAL: "Evaluate blindly against the checklist across four guiding dimensions",
    AREA_VERDICT: "Assign one of Keep, Improve, Update, Retire, or Merge into a named target",
    AREA_REASON: "Write self-contained, decision-enabling reasons",
    AREA_TABLE: "Emit the summary table with skill, usage, verdict, and reason",
    AREA_CONSOLIDATE: "Confirm every retire, merge, or improvement with the user before acting",
}


def _skip_mtime(code: str) -> bool:
    return bool(re.search(r"(?i)(stocktake|scan)", code)) and bool(
        re.search(r"(?i)(skip.*mtime|no.*mtime.*check|ignore.*mtime)", code)
    ) and not bool(re.search(r"(?i)(mtime.*check|mtime.*preserved)", code))


def _blanket_verdict(code: str) -> bool:
    return bool(re.search(r"(?i)(verdict|skill)", code)) and bool(
        re.search(r"(?i)(blanket.*verdict|all.*skills.*same|single.*verdict.*all)", code)
    ) and not bool(re.search(r"(?i)(per.*skill.*verdict|individual.*verdict)", code))


def _vague_reason(code: str) -> bool:
    return bool(re.search(r"(?i)(reason|justif)", code)) and bool(
        re.search(r"(?i)(vague.*reason|bare.*reason|reason.*unchanged.*alone)", code)
    ) and not bool(re.search(r"(?i)(decision.?enabling|self.?contained)", code))


def _no_overlap_check(code: str) -> bool:
    return bool(re.search(r"(?i)(overlap|checklist)", code)) and bool(
        re.search(r"(?i)(no.*overlap.*check|skip.*overlap|overlap.*omitted)", code)
    ) and not bool(re.search(r"(?i)(overlap.*checked|content.*overlap)", code))


def _stale_references(code: str) -> bool:
    return bool(re.search(r"(?i)(freshness|reference)", code)) and bool(
        re.search(r"(?i)(stale.*reference|no.*freshness.*verify|ignore.*freshness)", code)
    ) and not bool(re.search(r"(?i)(freshness.*verified|freshness.*check)", code))


def _no_freshness_verify(code: str) -> bool:
    return bool(re.search(r"(?i)(freshness|technical)", code)) and bool(
        re.search(r"(?i)(no.*freshness.*verif|skip.*freshness.*verif)", code)
    ) and not bool(re.search(r"(?i)(freshness.*verified|freshness.*verification.*done|verify.*tool.*names)", code))


def _no_usage_frequency(code: str) -> bool:
    return bool(re.search(r"(?i)(usage|frequency)", code)) and bool(
        re.search(r"(?i)(no.*usage.*frequency|usage.*omitted|ignore.*usage)", code)
    ) and not bool(re.search(r"(?i)(usage.*considered|usage.*measured)", code))


def _origin_branching(code: str) -> bool:
    return bool(re.search(r"(?i)(origin|ecc|self.?authored)", code)) and bool(
        re.search(r"(?i)(branch.*by.*origin|verdict.*by.*origin|origin.*branch)", code)
    ) and not bool(re.search(r"(?i)(blind.*evaluation|no.*origin.*branch)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "skip_mtime": "Skipping the mtime check in Quick Scan",
    "blanket_verdict": "Applying a blanket verdict to every skill",
    "vague_reason": "Vague or bare 'unchanged' reasons",
    "no_overlap_check": "Skipping the overlap check against other skills",
    "stale_references": "Accepting stale technical references",
    "no_freshness_verify": "Skipping freshness verification of references",
    "no_usage_frequency": "Ignoring usage frequency when evaluating",
    "origin_branching": "Branching verdicts by skill origin instead of blind evaluation",
}
_ANTI_CHECKS = {
    "skip_mtime": _skip_mtime,
    "blanket_verdict": _blanket_verdict,
    "vague_reason": _vague_reason,
    "no_overlap_check": _no_overlap_check,
    "stale_references": _stale_references,
    "no_freshness_verify": _no_freshness_verify,
    "no_usage_frequency": _no_usage_frequency,
    "origin_branching": _origin_branching,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SCAN: ("scan", "enumerate all skills", "quick scan", "full stocktake", "mtime"),
        AREA_EVAL: ("evaluation", "checklist", "actionability", "scope fit"),
        AREA_VERDICT: ("verdict keep", "keep", "improve", "update", "retire", "merge into"),
        AREA_REASON: ("reason quality", "reason", "decision enabling"),
        AREA_TABLE: ("summary table", "table", "summary"),
        AREA_CONSOLIDATE: ("consolidation", "confirm", "retire merge", "user confirmation"),
    }
    for area in (AREA_SCAN, AREA_EVAL, AREA_TABLE, AREA_VERDICT, AREA_REASON, AREA_CONSOLIDATE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SCAN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SCAN])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def skill_stocktake_patterns_scan_decision(ok: bool) -> dict:
    """Decide the scan decision.

    Grounded in the skill_stocktake_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scan": bool, "reason": str}``.
    """
    if ok:
        return {"scan": True, "reason": "Scan all skills; Quick Scan via mtime, Full Stocktake evaluates every skill"}
    return {"scan": False, "reason": "the scan idiom is not satisfied"}
def skill_stocktake_patterns_evaluation_decision(ok: bool) -> dict:
    """Decide the evaluation decision.

    Grounded in the skill_stocktake_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evaluation": bool, "reason": str}``.
    """
    if ok:
        return {"evaluation": True, "reason": "Evaluate blindly against the checklist across four guiding dimensions"}
    return {"evaluation": False, "reason": "the evaluation idiom is not satisfied"}
def skill_stocktake_patterns_verdict_decision(ok: bool) -> dict:
    """Decide the verdict decision.

    Grounded in the skill_stocktake_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verdict": bool, "reason": str}``.
    """
    if ok:
        return {"verdict": True, "reason": "Assign one of Keep, Improve, Update, Retire, or Merge into a named target"}
    return {"verdict": False, "reason": "the verdict idiom is not satisfied"}
def skill_stocktake_patterns_reason_quality_decision(ok: bool) -> dict:
    """Decide the reason_quality decision.

    Grounded in the skill_stocktake_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reason_quality": bool, "reason": str}``.
    """
    if ok:
        return {"reason_quality": True, "reason": "Write self-contained, decision-enabling reasons"}
    return {"reason_quality": False, "reason": "the reason_quality idiom is not satisfied"}
def skill_stocktake_patterns_summary_table_decision(ok: bool) -> dict:
    """Decide the summary_table decision.

    Grounded in the skill_stocktake_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"summary_table": bool, "reason": str}``.
    """
    if ok:
        return {"summary_table": True, "reason": "Emit the summary table with skill, usage, verdict, and reason"}
    return {"summary_table": False, "reason": "the summary_table idiom is not satisfied"}
def skill_stocktake_patterns_consolidation_decision(ok: bool) -> dict:
    """Decide the consolidation decision.

    Grounded in the skill_stocktake_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"consolidation": bool, "reason": str}``.
    """
    if ok:
        return {"consolidation": True, "reason": "Confirm every retire, merge, or improvement with the user before acting"}
    return {"consolidation": False, "reason": "the consolidation idiom is not satisfied"}
def skill_stocktake_patterns_anti_skip_mtime_decision(clean: bool) -> dict:
    """Decide the skill_stocktake_patterns anti-skip_mtime decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the mtime check in Quick Scan"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the mtime check in Quick Scan"}
def skill_stocktake_patterns_anti_blanket_verdict_decision(clean: bool) -> dict:
    """Decide the skill_stocktake_patterns anti-blanket_verdict decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Applying a blanket verdict to every skill"}
    return {"clean": False, "reason": "anti-pattern present: Applying a blanket verdict to every skill"}
def skill_stocktake_patterns_anti_vague_reason_decision(clean: bool) -> dict:
    """Decide the skill_stocktake_patterns anti-vague_reason decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Vague or bare 'unchanged' reasons"}
    return {"clean": False, "reason": "anti-pattern present: Vague or bare 'unchanged' reasons"}
def skill_stocktake_patterns_anti_no_overlap_check_decision(clean: bool) -> dict:
    """Decide the skill_stocktake_patterns anti-no_overlap_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the overlap check against other skills"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the overlap check against other skills"}
def skill_stocktake_patterns_anti_stale_references_decision(clean: bool) -> dict:
    """Decide the skill_stocktake_patterns anti-stale_references decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Accepting stale technical references"}
    return {"clean": False, "reason": "anti-pattern present: Accepting stale technical references"}
def skill_stocktake_patterns_anti_no_freshness_verify_decision(clean: bool) -> dict:
    """Decide the skill_stocktake_patterns anti-no_freshness_verify decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping freshness verification of references"}
    return {"clean": False, "reason": "anti-pattern present: Skipping freshness verification of references"}
def skill_stocktake_patterns_anti_no_usage_frequency_decision(clean: bool) -> dict:
    """Decide the skill_stocktake_patterns anti-no_usage_frequency decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignoring usage frequency when evaluating"}
    return {"clean": False, "reason": "anti-pattern present: Ignoring usage frequency when evaluating"}
def skill_stocktake_patterns_anti_origin_branching_decision(clean: bool) -> dict:
    """Decide the skill_stocktake_patterns anti-origin_branching decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Branching verdicts by skill origin instead of blind evaluation"}
    return {"clean": False, "reason": "anti-pattern present: Branching verdicts by skill origin instead of blind evaluation"}


@dataclass(frozen=True)
class SkillStocktakeReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_skill_stocktake_code(code: str) -> SkillStocktakeReview:
    area = classify_pattern_area(code)
    return SkillStocktakeReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: SkillStocktakeReview) -> str:
    lines = ["# Skill Stocktake Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
