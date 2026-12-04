"""ECC Contribution Review patterns core (S497).

Deterministic, stdlib-only model of ECC's `ecc-contribution-review`
skill: compiling a structured contribution-review packet via
`scripts/compile_contribution-review.py` and preparing a package for
a human reviewer. The skill never approves; a reviewer is required.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> packet area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (rewrite instead of packet, self-approval, stale
  packet, no reviewer gate, untrusted copy, manual compile, scope
  drift, unverified claim);
* ``EccContributionReviewReview`` /
  ``review_ecc_contribution_review_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PACKET", "AREA_SUMMARY", "AREA_EVIDENCE", "AREA_GATE", "AREA_OUTPUT",
    "AREA_SOURCE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "EccContributionReviewReview", "review_ecc_contribution_review_code",
    "format_review",
"ecc_contribution_review_patterns_packet_decision", "ecc_contribution_review_patterns_summary_decision", "ecc_contribution_review_patterns_evidence_decision", "ecc_contribution_review_patterns_reviewer_gate_decision", "ecc_contribution_review_patterns_output_decision", "ecc_contribution_review_patterns_source_decision", "ecc_contribution_review_patterns_anti_rewrite_instead_of_packet_decision", "ecc_contribution_review_patterns_anti_self_approval_decision", "ecc_contribution_review_patterns_anti_stale_packet_decision", "ecc_contribution_review_patterns_anti_no_reviewer_gate_decision", "ecc_contribution_review_patterns_anti_untrusted_copy_decision", "ecc_contribution_review_patterns_anti_manual_compile_decision", "ecc_contribution_review_patterns_anti_scope_drift_decision", "ecc_contribution_review_patterns_anti_unverified_claim_decision", ]

AREA_PACKET = "packet"
AREA_SUMMARY = "summary"
AREA_EVIDENCE = "evidence"
AREA_GATE = "reviewer_gate"
AREA_OUTPUT = "output"
AREA_SOURCE = "source"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PACKET: "Compile the contribution-review packet JSON via the bundled script",
    AREA_SUMMARY: "Summarize what changed and the intent in the packet",
    AREA_EVIDENCE: "List files changed, tests run, and commands used",
    AREA_GATE: "Human reviewer is required; the skill never approves",
    AREA_OUTPUT: "Output the compiled packet for the reviewer to act on",
    AREA_SOURCE: "Source the packet from git/script data, never from memory",
}

IDIOMS: Dict[str, str] = {
    AREA_PACKET: "Compile the packet with compile_contribution-review.py",
    AREA_SUMMARY: "Summarize intent and changes in the packet",
    AREA_EVIDENCE: "Include changed files, test results, and commands as evidence",
    AREA_GATE: "Present the packet to a human reviewer; never self-approve",
    AREA_OUTPUT: "Emit the structured packet as the deliverable",
    AREA_SOURCE: "Source the packet from git/script data, not memory",
}


def _rewrite_instead_of_packet(code: str) -> bool:
    return bool(re.search(r"(?i)(contribution|review|packet)", code)) and bool(
        re.search(r"(?i)(rewrite|fix|change.*code|implement)", code)
    ) and not bool(re.search(r"(?i)(compile|packet|compile_contribution)", code))


def _self_approval(code: str) -> bool:
    return bool(re.search(r"(?i)(approve|approval|merge)", code)) and bool(
        re.search(r"(?i)(contribution|review|packet)", code)
    ) and not bool(re.search(r"(?i)(reviewer|human|reviewer.?required|never.?approve)", code))


def _stale_packet(code: str) -> bool:
    return bool(re.search(r"(?i)(packet|contribution)", code)) and bool(
        re.search(r"(?i)(stale|old|outdated|unchanged)", code)
    ) and not bool(re.search(r"(?i)(refresh|re.?compile|update)", code))


def _no_reviewer_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(contribution|review|packet)", code)) and bool(
        re.search(r"(?i)(deliver|complete|finish)", code)
    ) and not bool(re.search(r"(?i)(reviewer|human|required|gate)", code))


def _untrusted_copy(code: str) -> bool:
    return bool(re.search(r"(?i)(contribution|review|packet)", code)) and bool(
        re.search(r"(?i)(copy|hand.?copy|manual.?write|parallel)", code)
    ) and not bool(re.search(r"(?i)(script|compile|source)", code))


def _manual_compile(code: str) -> bool:
    return bool(re.search(r"(?i)(compile|packet)", code)) and bool(
        re.search(r"(?i)(contribution)", code)
    ) and not bool(re.search(r"(?i)(script|compile_contribution|bundled)", code))


def _scope_drift(code: str) -> bool:
    return bool(re.search(r"(?i)(contribution|review)", code)) and bool(
        re.search(r"(?i)(scope|out.?of.?scope|unrelated)", code)
    ) and not bool(re.search(r"(?i)(focus|restrict|narrow)", code))


def _unverified_claim(code: str) -> bool:
    return bool(re.search(r"(?i)(claim|assert|summary)", code)) and bool(
        re.search(r"(?i)(contribution|review|packet)", code)
    ) and not bool(re.search(r"(?i)(verify|evidence|commands run|tests run)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "rewrite_instead_of_packet": "Rewriting code instead of compiling a review packet",
    "self_approval": "Self-approving a contribution instead of requiring a reviewer",
    "stale_packet": "Packet left stale without re-compilation",
    "no_reviewer_gate": "Packet delivered without a human reviewer gate",
    "untrusted_copy": "Hand-copying packet data instead of using the script",
    "manual_compile": "Compiling the packet manually instead of via the script",
    "scope_drift": "Review packet drifting into out-of-scope content",
    "unverified_claim": "Packet claims without verification or evidence",
}
_ANTI_CHECKS = {
    "rewrite_instead_of_packet": _rewrite_instead_of_packet,
    "self_approval": _self_approval,
    "stale_packet": _stale_packet,
    "no_reviewer_gate": _no_reviewer_gate,
    "untrusted_copy": _untrusted_copy,
    "manual_compile": _manual_compile,
    "scope_drift": _scope_drift,
    "unverified_claim": _unverified_claim,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PACKET: ("packet", "compile packet", "contribution packet"),
        AREA_SUMMARY: ("summary", "summarize changes", "intent"),
        AREA_EVIDENCE: ("evidence", "files changed", "tests run"),
        AREA_GATE: ("reviewer gate", "reviewer", "human reviewer", "never approve"),
        AREA_OUTPUT: ("output", "emit packet", "deliverable"),
        AREA_SOURCE: ("source", "git data", "script data", "not memory"),
    }
    for area in (AREA_PACKET, AREA_SUMMARY, AREA_EVIDENCE, AREA_GATE, AREA_OUTPUT, AREA_SOURCE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PACKET


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PACKET])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def ecc_contribution_review_patterns_packet_decision(ok: bool) -> dict:
    """Decide the packet decision.

    Grounded in the ecc_contribution_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"packet": bool, "reason": str}``.
    """
    if ok:
        return {"packet": True, "reason": "Compile the packet with compile_contribution-review.py"}
    return {"packet": False, "reason": "the packet idiom is not satisfied"}
def ecc_contribution_review_patterns_summary_decision(ok: bool) -> dict:
    """Decide the summary decision.

    Grounded in the ecc_contribution_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"summary": bool, "reason": str}``.
    """
    if ok:
        return {"summary": True, "reason": "Summarize intent and changes in the packet"}
    return {"summary": False, "reason": "the summary idiom is not satisfied"}
def ecc_contribution_review_patterns_evidence_decision(ok: bool) -> dict:
    """Decide the evidence decision.

    Grounded in the ecc_contribution_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evidence": bool, "reason": str}``.
    """
    if ok:
        return {"evidence": True, "reason": "Include changed files, test results, and commands as evidence"}
    return {"evidence": False, "reason": "the evidence idiom is not satisfied"}
def ecc_contribution_review_patterns_reviewer_gate_decision(ok: bool) -> dict:
    """Decide the reviewer_gate decision.

    Grounded in the ecc_contribution_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reviewer_gate": bool, "reason": str}``.
    """
    if ok:
        return {"reviewer_gate": True, "reason": "Present the packet to a human reviewer; never self-approve"}
    return {"reviewer_gate": False, "reason": "the reviewer_gate idiom is not satisfied"}
def ecc_contribution_review_patterns_output_decision(ok: bool) -> dict:
    """Decide the output decision.

    Grounded in the ecc_contribution_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"output": bool, "reason": str}``.
    """
    if ok:
        return {"output": True, "reason": "Emit the structured packet as the deliverable"}
    return {"output": False, "reason": "the output idiom is not satisfied"}
def ecc_contribution_review_patterns_source_decision(ok: bool) -> dict:
    """Decide the source decision.

    Grounded in the ecc_contribution_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"source": bool, "reason": str}``.
    """
    if ok:
        return {"source": True, "reason": "Source the packet from git/script data, not memory"}
    return {"source": False, "reason": "the source idiom is not satisfied"}
def ecc_contribution_review_patterns_anti_rewrite_instead_of_packet_decision(clean: bool) -> dict:
    """Decide the ecc_contribution_review_patterns anti-rewrite_instead_of_packet decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Rewriting code instead of compiling a review packet"}
    return {"clean": False, "reason": "anti-pattern present: Rewriting code instead of compiling a review packet"}
def ecc_contribution_review_patterns_anti_self_approval_decision(clean: bool) -> dict:
    """Decide the ecc_contribution_review_patterns anti-self_approval decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Self-approving a contribution instead of requiring a reviewer"}
    return {"clean": False, "reason": "anti-pattern present: Self-approving a contribution instead of requiring a reviewer"}
def ecc_contribution_review_patterns_anti_stale_packet_decision(clean: bool) -> dict:
    """Decide the ecc_contribution_review_patterns anti-stale_packet decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Packet left stale without re-compilation"}
    return {"clean": False, "reason": "anti-pattern present: Packet left stale without re-compilation"}
def ecc_contribution_review_patterns_anti_no_reviewer_gate_decision(clean: bool) -> dict:
    """Decide the ecc_contribution_review_patterns anti-no_reviewer_gate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Packet delivered without a human reviewer gate"}
    return {"clean": False, "reason": "anti-pattern present: Packet delivered without a human reviewer gate"}
def ecc_contribution_review_patterns_anti_untrusted_copy_decision(clean: bool) -> dict:
    """Decide the ecc_contribution_review_patterns anti-untrusted_copy decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hand-copying packet data instead of using the script"}
    return {"clean": False, "reason": "anti-pattern present: Hand-copying packet data instead of using the script"}
def ecc_contribution_review_patterns_anti_manual_compile_decision(clean: bool) -> dict:
    """Decide the ecc_contribution_review_patterns anti-manual_compile decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Compiling the packet manually instead of via the script"}
    return {"clean": False, "reason": "anti-pattern present: Compiling the packet manually instead of via the script"}
def ecc_contribution_review_patterns_anti_scope_drift_decision(clean: bool) -> dict:
    """Decide the ecc_contribution_review_patterns anti-scope_drift decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Review packet drifting into out-of-scope content"}
    return {"clean": False, "reason": "anti-pattern present: Review packet drifting into out-of-scope content"}
def ecc_contribution_review_patterns_anti_unverified_claim_decision(clean: bool) -> dict:
    """Decide the ecc_contribution_review_patterns anti-unverified_claim decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Packet claims without verification or evidence"}
    return {"clean": False, "reason": "anti-pattern present: Packet claims without verification or evidence"}


@dataclass(frozen=True)
class EccContributionReviewReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ecc_contribution_review_code(code: str) -> EccContributionReviewReview:
    area = classify_pattern_area(code)
    return EccContributionReviewReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: EccContributionReviewReview) -> str:
    lines = ["# ECC Contribution Review Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
