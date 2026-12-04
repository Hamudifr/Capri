"""Recursive Decision Ledger patterns core (S728).

Deterministic, stdlib-only model of ECC's `recursive-decision-ledger` skill: Recursive rollout workflow with an append-only decision ledger of trials, marks, coherence checks, and promotion gates so recursive confidence never auto-approves live actions The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (no_ledger, certainty_claim, unmarked_candidates, stale_prior, live_auto_promote, drama_summary);
* ``RecursiveDecisionLedgerReview`` / ``review_recursive_decision_ledger_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_LEDGER", "AREA_ROLLOUT", "AREA_MARKS", "AREA_COHERENCE", "AREA_PROMOTION", "AREA_SUMMARY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RecursiveDecisionLedgerReview", "review_recursive_decision_ledger_code", "format_review",
"recursive_decision_ledger_patterns_ledger_contract_decision", "recursive_decision_ledger_patterns_rollout_loop_decision", "recursive_decision_ledger_patterns_decision_marks_decision", "recursive_decision_ledger_patterns_coherence_marks_decision", "recursive_decision_ledger_patterns_promotion_gates_decision", "recursive_decision_ledger_patterns_summary_shape_decision", "recursive_decision_ledger_patterns_anti_no_ledger_decision", "recursive_decision_ledger_patterns_anti_certainty_claim_decision", "recursive_decision_ledger_patterns_anti_unmarked_candidates_decision", "recursive_decision_ledger_patterns_anti_stale_prior_decision", "recursive_decision_ledger_patterns_anti_live_auto_promote_decision", "recursive_decision_ledger_patterns_anti_drama_summary_decision", ]

AREA_LEDGER = "ledger_contract"
AREA_ROLLOUT = "rollout_loop"
AREA_MARKS = "decision_marks"
AREA_COHERENCE = "coherence_marks"
AREA_PROMOTION = "promotion_gates"
AREA_SUMMARY = "summary_shape"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LEDGER: 'Ledger contract: append-only records of rollouts, marks, and promotion gates',
    AREA_ROLLOUT: 'Rollout loop: load prior ledger, capture fresh info, run bounded search, and append artifacts',
    AREA_MARKS: 'Decision marks: accept, watch, reject, decay, and needs-replay marks on candidates',
    AREA_COHERENCE: 'Coherence marks: ensemble and recursive matches against the prior winner',
    AREA_PROMOTION: 'Promotion gates: replay, freshness, risk, and approval gates before live promotion',
    AREA_SUMMARY: 'Summary shape: lead with the decision and the next gate, not the drama',
}

IDIOMS: Dict[str, str] = {
    AREA_LEDGER: 'Keep an append-only ledger with rollout ids prior winners and fresh information',
    AREA_ROLLOUT: 'Run the bounded rollout loop and append artifacts before summarizing',
    AREA_MARKS: 'Mark every candidate accept watch reject decay or needs replay',
    AREA_COHERENCE: 'Record coherence marks comparing ensemble and recursive results to the prior winner',
    AREA_PROMOTION: 'Default to paper or dry run and promote only when gates and approval pass',
    AREA_SUMMARY: 'Lead the summary with the decision and the next gate',
}

ANTI_PATTERNS: Dict[str, str] = {
    'no_ledger': 'Rollouts without a ledger',
    'certainty_claim': 'Recursive loop claimed as certainty',
    'unmarked_candidates': 'Candidates left unmarked',
    'stale_prior': 'Stale prior winner kept without replay',
    'live_auto_promote': 'Live action auto-promoted by recursion',
    'drama_summary': 'Summary leading with drama instead of decision',
}

def _check_no_ledger(code: str) -> bool:
    if not re.search(r"rollouts\ executed\ without\ an\ append-only\ decision\ ledger", code, re.IGNORECASE):
        return False
    return not re.search(r"\brollouts\ recorded\ in\ an\ append-only\ decision\ ledger\b", code, re.IGNORECASE)

def _check_certainty_claim(code: str) -> bool:
    if not re.search(r"recursive\ loop\ claimed\ to\ prove\ certainty\ or\ auto-approve", code, re.IGNORECASE):
        return False
    return not re.search(r"\brecursive\ confidence\ treated\ as\ evidence\ not\ approval\b", code, re.IGNORECASE)

def _check_unmarked_candidates(code: str) -> bool:
    if not re.search(r"candidates\ promoted\ without\ decision\ marks\ recorded", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcandidates\ marked\ accept\ watch\ or\ reject\ before\ promotion\b", code, re.IGNORECASE)

def _check_stale_prior(code: str) -> bool:
    if not re.search(r"prior\ winner\ kept\ without\ replay\ or\ freshness\ checks", code, re.IGNORECASE):
        return False
    return not re.search(r"\bprior\ winner\ re-checked\ with\ replay\ and\ freshness\ gates\b", code, re.IGNORECASE)

def _check_live_auto_promote(code: str) -> bool:
    if not re.search(r"live\ action\ auto-promoted\ by\ recursive\ confidence\ alone", code, re.IGNORECASE):
        return False
    return not re.search(r"\blive\ action\ gated\ by\ explicit\ user\ approval\b", code, re.IGNORECASE)

def _check_drama_summary(code: str) -> bool:
    if not re.search(r"summary\ leading\ with\ drama\ instead\ of\ the\ decision\ and\ next\ gate", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsummary\ leading\ with\ the\ decision\ and\ the\ next\ gate\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'no_ledger': _check_no_ledger,
    'certainty_claim': _check_certainty_claim,
    'unmarked_candidates': _check_unmarked_candidates,
    'stale_prior': _check_stale_prior,
    'live_auto_promote': _check_live_auto_promote,
    'drama_summary': _check_drama_summary
}

_CLASSIFY_SIGNALS = {
    AREA_LEDGER: ['ledger contract', 'decision ledger', 'append-only ledger'],
    AREA_ROLLOUT: ['rollout loop', 'bounded search', 'rollout steps'],
    AREA_MARKS: ['decision marks', 'candidate marks', 'accept watch'],
    AREA_COHERENCE: ['coherence marks', 'ensemble match', 'prior winner'],
    AREA_PROMOTION: ['promotion gates', 'promotion rules', 'live promotion'],
    AREA_SUMMARY: ['summary shape', 'decision summary', 'next gate'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_LEDGER, AREA_ROLLOUT, AREA_MARKS, AREA_COHERENCE, AREA_PROMOTION, AREA_SUMMARY):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_LEDGER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_LEDGER])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def recursive_decision_ledger_patterns_ledger_contract_decision(ok: bool) -> dict:
    """Decide the ledger_contract decision.

    Grounded in the recursive_decision_ledger_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ledger_contract": bool, "reason": str}``.
    """
    if ok:
        return {"ledger_contract": True, "reason": "Keep an append-only ledger with rollout ids prior winners and fresh information"}
    return {"ledger_contract": False, "reason": "the ledger_contract idiom is not satisfied"}
def recursive_decision_ledger_patterns_rollout_loop_decision(ok: bool) -> dict:
    """Decide the rollout_loop decision.

    Grounded in the recursive_decision_ledger_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rollout_loop": bool, "reason": str}``.
    """
    if ok:
        return {"rollout_loop": True, "reason": "Run the bounded rollout loop and append artifacts before summarizing"}
    return {"rollout_loop": False, "reason": "the rollout_loop idiom is not satisfied"}
def recursive_decision_ledger_patterns_decision_marks_decision(ok: bool) -> dict:
    """Decide the decision_marks decision.

    Grounded in the recursive_decision_ledger_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"decision_marks": bool, "reason": str}``.
    """
    if ok:
        return {"decision_marks": True, "reason": "Mark every candidate accept watch reject decay or needs replay"}
    return {"decision_marks": False, "reason": "the decision_marks idiom is not satisfied"}
def recursive_decision_ledger_patterns_coherence_marks_decision(ok: bool) -> dict:
    """Decide the coherence_marks decision.

    Grounded in the recursive_decision_ledger_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"coherence_marks": bool, "reason": str}``.
    """
    if ok:
        return {"coherence_marks": True, "reason": "Record coherence marks comparing ensemble and recursive results to the prior winner"}
    return {"coherence_marks": False, "reason": "the coherence_marks idiom is not satisfied"}
def recursive_decision_ledger_patterns_promotion_gates_decision(ok: bool) -> dict:
    """Decide the promotion_gates decision.

    Grounded in the recursive_decision_ledger_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"promotion_gates": bool, "reason": str}``.
    """
    if ok:
        return {"promotion_gates": True, "reason": "Default to paper or dry run and promote only when gates and approval pass"}
    return {"promotion_gates": False, "reason": "the promotion_gates idiom is not satisfied"}
def recursive_decision_ledger_patterns_summary_shape_decision(ok: bool) -> dict:
    """Decide the summary_shape decision.

    Grounded in the recursive_decision_ledger_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"summary_shape": bool, "reason": str}``.
    """
    if ok:
        return {"summary_shape": True, "reason": "Lead the summary with the decision and the next gate"}
    return {"summary_shape": False, "reason": "the summary_shape idiom is not satisfied"}
def recursive_decision_ledger_patterns_anti_no_ledger_decision(clean: bool) -> dict:
    """Decide the recursive_decision_ledger_patterns anti-no_ledger decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Rollouts without a ledger"}
    return {"clean": False, "reason": "anti-pattern present: Rollouts without a ledger"}
def recursive_decision_ledger_patterns_anti_certainty_claim_decision(clean: bool) -> dict:
    """Decide the recursive_decision_ledger_patterns anti-certainty_claim decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Recursive loop claimed as certainty"}
    return {"clean": False, "reason": "anti-pattern present: Recursive loop claimed as certainty"}
def recursive_decision_ledger_patterns_anti_unmarked_candidates_decision(clean: bool) -> dict:
    """Decide the recursive_decision_ledger_patterns anti-unmarked_candidates decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Candidates left unmarked"}
    return {"clean": False, "reason": "anti-pattern present: Candidates left unmarked"}
def recursive_decision_ledger_patterns_anti_stale_prior_decision(clean: bool) -> dict:
    """Decide the recursive_decision_ledger_patterns anti-stale_prior decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Stale prior winner kept without replay"}
    return {"clean": False, "reason": "anti-pattern present: Stale prior winner kept without replay"}
def recursive_decision_ledger_patterns_anti_live_auto_promote_decision(clean: bool) -> dict:
    """Decide the recursive_decision_ledger_patterns anti-live_auto_promote decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Live action auto-promoted by recursion"}
    return {"clean": False, "reason": "anti-pattern present: Live action auto-promoted by recursion"}
def recursive_decision_ledger_patterns_anti_drama_summary_decision(clean: bool) -> dict:
    """Decide the recursive_decision_ledger_patterns anti-drama_summary decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Summary leading with drama instead of decision"}
    return {"clean": False, "reason": "anti-pattern present: Summary leading with drama instead of decision"}


@dataclass(frozen=True)
class RecursiveDecisionLedgerReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_recursive_decision_ledger_code(code: str) -> RecursiveDecisionLedgerReview:
    area = classify_pattern_area(code)
    return RecursiveDecisionLedgerReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: RecursiveDecisionLedgerReview) -> str:
    lines = ["# Recursive Decision Ledger Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
