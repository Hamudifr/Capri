"""Rules Distill patterns core (S733).

Deterministic, stdlib-only model of ECC's `rules-distill` skill: Scan skills to extract cross-cutting principles and distill them into rules with inventory collection, cross-read judgment, verdicts, and exclusion rules The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (single_skill_principle, vague_principle, no_risk_statement, duplicate_rules, prefiltered_read, no_batch_merge);
* ``RulesDistillReview`` / ``review_rules_distill_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_INVENTORY", "AREA_CROSSREAD", "AREA_MATCH", "AREA_VERDICT", "AREA_EXCLUDE", "AREA_MAINT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RulesDistillReview", "review_rules_distill_code", "format_review",
"rules_distill_patterns_inventory_phase_decision", "rules_distill_patterns_cross_read_phase_decision", "rules_distill_patterns_matching_verdicts_decision", "rules_distill_patterns_verdict_types_decision", "rules_distill_patterns_exclusion_rules_decision", "rules_distill_patterns_maintenance_cycle_decision", "rules_distill_patterns_anti_single_skill_principle_decision", "rules_distill_patterns_anti_vague_principle_decision", "rules_distill_patterns_anti_no_risk_statement_decision", "rules_distill_patterns_anti_duplicate_rules_decision", "rules_distill_patterns_anti_prefiltered_read_decision", "rules_distill_patterns_anti_no_batch_merge_decision", ]

AREA_INVENTORY = "inventory_phase"
AREA_CROSSREAD = "cross_read_phase"
AREA_MATCH = "matching_verdicts"
AREA_VERDICT = "verdict_types"
AREA_EXCLUDE = "exclusion_rules"
AREA_MAINT = "maintenance_cycle"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INVENTORY: 'Inventory phase: deterministic collection of the skill inventory and rules index',
    AREA_CROSSREAD: 'Cross-read phase: LLM judgment over the full skills and rules context',
    AREA_MATCH: 'Matching verdicts: candidate extraction and matching in one unified pass',
    AREA_VERDICT: 'Verdict types: append, revise, new section, new file, already covered, too specific',
    AREA_EXCLUDE: 'Exclusion rules: drop candidates already in rules or too specific',
    AREA_MAINT: 'Maintenance cycle: periodic rules maintenance after skill stocktakes',
}

IDIOMS: Dict[str, str] = {
    AREA_INVENTORY: 'Collect the skill inventory and rules index deterministically first',
    AREA_CROSSREAD: 'Cross-read the full skills and rules text without grep pre-filtering',
    AREA_MATCH: 'Extract and match candidates in one unified pass',
    AREA_VERDICT: 'Assign each candidate a verdict of append revise new section new file or excluded',
    AREA_EXCLUDE: 'Exclude candidates already covered or too specific for rules',
    AREA_MAINT: 'Run rules maintenance periodically and after installing new skills',
}

ANTI_PATTERNS: Dict[str, str] = {
    'single_skill_principle': 'Principle from a single skill promoted',
    'vague_principle': 'Non-actionable principle promoted',
    'no_risk_statement': 'Candidate without violation risk',
    'duplicate_rules': 'Duplicate of existing rules',
    'prefiltered_read': 'Pre-filtered rules read',
    'no_batch_merge': 'Batch candidates merged without dedup',
}

def _check_single_skill_principle(code: str) -> bool:
    if not re.search(r"principle\ found\ in\ a\ single\ skill\ promoted\ to\ rules", code, re.IGNORECASE):
        return False
    return not re.search(r"\bprinciples\ found\ in\ two\ or\ more\ skills\ promoted\ to\ rules\b", code, re.IGNORECASE)

def _check_vague_principle(code: str) -> bool:
    if not re.search(r"principle\ promoted\ without\ actionable\ behavior\ change", code, re.IGNORECASE):
        return False
    return not re.search(r"\bprinciples\ promoted\ only\ with\ actionable\ behavior\ change\b", code, re.IGNORECASE)

def _check_no_risk_statement(code: str) -> bool:
    if not re.search(r"candidate\ promoted\ without\ a\ clear\ violation\ risk\ statement", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcandidate\ promoted\ with\ a\ clear\ violation\ risk\ statement\b", code, re.IGNORECASE)

def _check_duplicate_rules(code: str) -> bool:
    if not re.search(r"candidate\ added\ that\ duplicates\ existing\ rules\ content", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcandidate\ checked\ against\ full\ rules\ text\ before\ adding\b", code, re.IGNORECASE)

def _check_prefiltered_read(code: str) -> bool:
    if not re.search(r"rules\ text\ pre-filtered\ with\ grep\ instead\ of\ full\ context", code, re.IGNORECASE):
        return False
    return not re.search(r"\bfull\ rules\ text\ provided\ without\ pre-filtering\b", code, re.IGNORECASE)

def _check_no_batch_merge(code: str) -> bool:
    if not re.search(r"batch\ candidates\ merged\ without\ deduplication\ across\ batches", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbatch\ candidates\ deduplicated\ across\ all\ batches\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'single_skill_principle': _check_single_skill_principle,
    'vague_principle': _check_vague_principle,
    'no_risk_statement': _check_no_risk_statement,
    'duplicate_rules': _check_duplicate_rules,
    'prefiltered_read': _check_prefiltered_read,
    'no_batch_merge': _check_no_batch_merge
}

_CLASSIFY_SIGNALS = {
    AREA_INVENTORY: ['inventory phase', 'skill inventory', 'rules index'],
    AREA_CROSSREAD: ['cross read phase', 'cross reading', 'full context'],
    AREA_MATCH: ['matching verdicts', 'verdict assignment', 'candidate matching'],
    AREA_VERDICT: ['verdict types', 'append revise', 'new file verdict'],
    AREA_EXCLUDE: ['exclusion rules', 'excluded candidates', 'too specific'],
    AREA_MAINT: ['maintenance cycle', 'periodic maintenance', 'rules maintenance'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_INVENTORY, AREA_CROSSREAD, AREA_MATCH, AREA_VERDICT, AREA_EXCLUDE, AREA_MAINT):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_INVENTORY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INVENTORY])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def rules_distill_patterns_inventory_phase_decision(ok: bool) -> dict:
    """Decide the inventory_phase decision.

    Grounded in the rules_distill_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"inventory_phase": bool, "reason": str}``.
    """
    if ok:
        return {"inventory_phase": True, "reason": "Collect the skill inventory and rules index deterministically first"}
    return {"inventory_phase": False, "reason": "the inventory_phase idiom is not satisfied"}
def rules_distill_patterns_cross_read_phase_decision(ok: bool) -> dict:
    """Decide the cross_read_phase decision.

    Grounded in the rules_distill_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cross_read_phase": bool, "reason": str}``.
    """
    if ok:
        return {"cross_read_phase": True, "reason": "Cross-read the full skills and rules text without grep pre-filtering"}
    return {"cross_read_phase": False, "reason": "the cross_read_phase idiom is not satisfied"}
def rules_distill_patterns_matching_verdicts_decision(ok: bool) -> dict:
    """Decide the matching_verdicts decision.

    Grounded in the rules_distill_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"matching_verdicts": bool, "reason": str}``.
    """
    if ok:
        return {"matching_verdicts": True, "reason": "Extract and match candidates in one unified pass"}
    return {"matching_verdicts": False, "reason": "the matching_verdicts idiom is not satisfied"}
def rules_distill_patterns_verdict_types_decision(ok: bool) -> dict:
    """Decide the verdict_types decision.

    Grounded in the rules_distill_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verdict_types": bool, "reason": str}``.
    """
    if ok:
        return {"verdict_types": True, "reason": "Assign each candidate a verdict of append revise new section new file or excluded"}
    return {"verdict_types": False, "reason": "the verdict_types idiom is not satisfied"}
def rules_distill_patterns_exclusion_rules_decision(ok: bool) -> dict:
    """Decide the exclusion_rules decision.

    Grounded in the rules_distill_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"exclusion_rules": bool, "reason": str}``.
    """
    if ok:
        return {"exclusion_rules": True, "reason": "Exclude candidates already covered or too specific for rules"}
    return {"exclusion_rules": False, "reason": "the exclusion_rules idiom is not satisfied"}
def rules_distill_patterns_maintenance_cycle_decision(ok: bool) -> dict:
    """Decide the maintenance_cycle decision.

    Grounded in the rules_distill_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"maintenance_cycle": bool, "reason": str}``.
    """
    if ok:
        return {"maintenance_cycle": True, "reason": "Run rules maintenance periodically and after installing new skills"}
    return {"maintenance_cycle": False, "reason": "the maintenance_cycle idiom is not satisfied"}
def rules_distill_patterns_anti_single_skill_principle_decision(clean: bool) -> dict:
    """Decide the rules_distill_patterns anti-single_skill_principle decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Principle from a single skill promoted"}
    return {"clean": False, "reason": "anti-pattern present: Principle from a single skill promoted"}
def rules_distill_patterns_anti_vague_principle_decision(clean: bool) -> dict:
    """Decide the rules_distill_patterns anti-vague_principle decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Non-actionable principle promoted"}
    return {"clean": False, "reason": "anti-pattern present: Non-actionable principle promoted"}
def rules_distill_patterns_anti_no_risk_statement_decision(clean: bool) -> dict:
    """Decide the rules_distill_patterns anti-no_risk_statement decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Candidate without violation risk"}
    return {"clean": False, "reason": "anti-pattern present: Candidate without violation risk"}
def rules_distill_patterns_anti_duplicate_rules_decision(clean: bool) -> dict:
    """Decide the rules_distill_patterns anti-duplicate_rules decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Duplicate of existing rules"}
    return {"clean": False, "reason": "anti-pattern present: Duplicate of existing rules"}
def rules_distill_patterns_anti_prefiltered_read_decision(clean: bool) -> dict:
    """Decide the rules_distill_patterns anti-prefiltered_read decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Pre-filtered rules read"}
    return {"clean": False, "reason": "anti-pattern present: Pre-filtered rules read"}
def rules_distill_patterns_anti_no_batch_merge_decision(clean: bool) -> dict:
    """Decide the rules_distill_patterns anti-no_batch_merge decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Batch candidates merged without dedup"}
    return {"clean": False, "reason": "anti-pattern present: Batch candidates merged without dedup"}


@dataclass(frozen=True)
class RulesDistillReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_rules_distill_code(code: str) -> RulesDistillReview:
    area = classify_pattern_area(code)
    return RulesDistillReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: RulesDistillReview) -> str:
    lines = ["# Rules Distill Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
