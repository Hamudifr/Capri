"""Operator Approval Loop patterns core (S506).

Deterministic, stdlib-only model of ECC's `operator-approval-loop`
skill: the approval contract for agent-drafted outbound messages.
Approving means a human (or trusted system) signs the exact
submission text and authorizes its release — not looking over a
draft and hoping the agent sends it. The pipeline enforces a baseline
gate (unsigned-contract refusal, force/unavailable stamps), and the
claim -> begin_dispatch -> complete flow with epoch validation,
replay detection, and snapshot drift checks. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> contract area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (unsigned contract, force stamp, stale epoch,
  replayed claim, drifted snapshot, unavailable completion, auto-send);
* ``OperatorApprovalLoopReview`` / ``review_operator_approval_loop_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONTRACT", "AREA_BASELINE", "AREA_EPOCH", "AREA_DISPATCH", "AREA_CLAIM",
    "AREA_SNAPSHOT", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OperatorApprovalLoopReview", "review_operator_approval_loop_code",
    "format_review",
"operator_approval_loop_patterns_approval_contract_decision", "operator_approval_loop_patterns_baseline_gate_decision", "operator_approval_loop_patterns_epoch_validation_decision", "operator_approval_loop_patterns_dispatch_flow_decision", "operator_approval_loop_patterns_claim_lifecycle_decision", "operator_approval_loop_patterns_snapshot_drift_decision", "operator_approval_loop_patterns_anti_unsigned_contract_decision", "operator_approval_loop_patterns_anti_force_stamp_decision", "operator_approval_loop_patterns_anti_stale_epoch_decision", "operator_approval_loop_patterns_anti_replayed_claim_decision", "operator_approval_loop_patterns_anti_drifted_snapshot_decision", "operator_approval_loop_patterns_anti_unavailable_completion_decision", "operator_approval_loop_patterns_anti_auto_send_decision", ]

AREA_CONTRACT = "approval_contract"
AREA_BASELINE = "baseline_gate"
AREA_EPOCH = "epoch_validation"
AREA_DISPATCH = "dispatch_flow"
AREA_CLAIM = "claim_lifecycle"
AREA_SNAPSHOT = "snapshot_drift"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONTRACT: "Contract objects: obligation, draft sha256, decision, snapshot, claim",
    AREA_BASELINE: "Baseline gate: unsigned-contract refusal before dispatch",
    AREA_EPOCH: "Epoch validation: snapshot epoch must match the dispatch epoch",
    AREA_DISPATCH: "Dispatch flow: claim -> begin_dispatch -> complete with validation",
    AREA_CLAIM: "Claim lifecycle: single claim, completion recorded, replay detection",
    AREA_SNAPSHOT: "Snapshot drift: submission matches the approved sha256 snapshot",
}

IDIOMS: Dict[str, str] = {
    AREA_CONTRACT: "Approve the exact submission text via the contract objects",
    AREA_BASELINE: "Refuse dispatch when the contract is unsigned or force-stamped",
    AREA_EPOCH: "Validate the snapshot epoch against the dispatch epoch",
    AREA_DISPATCH: "Run claim, begin_dispatch, complete with validation each time",
    AREA_CLAIM: "Allow a single claim; reject replayed or duplicated claims",
    AREA_SNAPSHOT: "Compare the submission against the approved snapshot hash",
}


def _unsigned_contract(code: str) -> bool:
    return bool(re.search(r"(?i)(contract|approval)", code)) and bool(
        re.search(r"(?i)(unsigned|no.?signature|missing.*signature|without.*signature)", code)
    ) and not bool(re.search(r"(?i)(signed.*contract|signed.*approval|contract.*signed|has.*signature)", code))


def _force_stamp(code: str) -> bool:
    return bool(re.search(r"(?i)(stamp|approve)", code)) and bool(
        re.search(r"(?i)(force|forced)", code)
    ) and not bool(re.search(r"(?i)(force.?approved|only.?with.*explicit)", code))


def _stale_epoch(code: str) -> bool:
    return bool(re.search(r"(?i)(epoch|dispatch)", code)) and bool(
        re.search(r"(?i)(stale|old.?epoch|mismatch)", code)
    ) and not bool(re.search(r"(?i)(epoch.*validated|validated.*epoch|epochs.*agree|current.?epoch)", code))


def _replayed_claim(code: str) -> bool:
    return bool(re.search(r"(?i)(claim|dispatch)", code)) and bool(
        re.search(r"(?i)(replay|re-?claim|duplicate)", code)
    ) and not bool(re.search(r"(?i)(single.?claim|reject|once.?per)", code))


def _drifted_snapshot(code: str) -> bool:
    return bool(re.search(r"(?i)(snapshot|sha256|submission)", code)) and bool(
        re.search(r"(?i)(drift|modified|tampered|changed)", code)
    ) and not bool(re.search(r"(?i)(match|unchanged|exact)", code))


def _unavailable_completion(code: str) -> bool:
    return bool(re.search(r"(?i)(complete|delivery)", code)) and bool(
        re.search(r"(?i)(unavailable|never.?completes|missing.*completion)", code)
    ) and not bool(re.search(r"(?i)(record.*completion|completion.*recorded|log)", code))


def _auto_send(code: str) -> bool:
    return bool(re.search(r"(?i)(send|dispatch)", code)) and bool(
        re.search(r"(?i)(auto.?send|auto.?dispatch|without.*approval)", code)
    ) and not bool(re.search(r"(?i)(approval.*required|approved|human)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "unsigned_contract": "Dispatch attempted without a signed contract",
    "force_stamp": "Force/unavailable stamps overriding approval state",
    "stale_epoch": "Dispatch with a stale epoch mismatch",
    "replayed_claim": "Replayed or duplicated claim lifecycle",
    "drifted_snapshot": "Submission drifted from the approved snapshot",
    "unavailable_completion": "Delivery with no completion record",
    "auto_send": "Auto-sending without human approval",
}
_ANTI_CHECKS = {
    "unsigned_contract": _unsigned_contract,
    "force_stamp": _force_stamp,
    "stale_epoch": _stale_epoch,
    "replayed_claim": _replayed_claim,
    "drifted_snapshot": _drifted_snapshot,
    "unavailable_completion": _unavailable_completion,
    "auto_send": _auto_send,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CONTRACT: ("approval contract", "contract objects", "obligation", "sha256"),
        AREA_BASELINE: ("baseline gate", "unsigned contract", "baseline"),
        AREA_EPOCH: ("epoch validation", "epoch", "dispatch epoch"),
        AREA_DISPATCH: ("dispatch flow", "claim begin dispatch", "dispatch flow"),
        AREA_CLAIM: ("claim lifecycle", "claim", "replay"),
        AREA_SNAPSHOT: ("snapshot drift", "snapshot", "submission text"),
    }
    for area in (AREA_CONTRACT, AREA_BASELINE, AREA_EPOCH, AREA_DISPATCH, AREA_CLAIM, AREA_SNAPSHOT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONTRACT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CONTRACT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def operator_approval_loop_patterns_approval_contract_decision(ok: bool) -> dict:
    """Decide the approval_contract decision.

    Grounded in the operator_approval_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"approval_contract": bool, "reason": str}``.
    """
    if ok:
        return {"approval_contract": True, "reason": "Approve the exact submission text via the contract objects"}
    return {"approval_contract": False, "reason": "the approval_contract idiom is not satisfied"}
def operator_approval_loop_patterns_baseline_gate_decision(ok: bool) -> dict:
    """Decide the baseline_gate decision.

    Grounded in the operator_approval_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"baseline_gate": bool, "reason": str}``.
    """
    if ok:
        return {"baseline_gate": True, "reason": "Refuse dispatch when the contract is unsigned or force-stamped"}
    return {"baseline_gate": False, "reason": "the baseline_gate idiom is not satisfied"}
def operator_approval_loop_patterns_epoch_validation_decision(ok: bool) -> dict:
    """Decide the epoch_validation decision.

    Grounded in the operator_approval_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"epoch_validation": bool, "reason": str}``.
    """
    if ok:
        return {"epoch_validation": True, "reason": "Validate the snapshot epoch against the dispatch epoch"}
    return {"epoch_validation": False, "reason": "the epoch_validation idiom is not satisfied"}
def operator_approval_loop_patterns_dispatch_flow_decision(ok: bool) -> dict:
    """Decide the dispatch_flow decision.

    Grounded in the operator_approval_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dispatch_flow": bool, "reason": str}``.
    """
    if ok:
        return {"dispatch_flow": True, "reason": "Run claim, begin_dispatch, complete with validation each time"}
    return {"dispatch_flow": False, "reason": "the dispatch_flow idiom is not satisfied"}
def operator_approval_loop_patterns_claim_lifecycle_decision(ok: bool) -> dict:
    """Decide the claim_lifecycle decision.

    Grounded in the operator_approval_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"claim_lifecycle": bool, "reason": str}``.
    """
    if ok:
        return {"claim_lifecycle": True, "reason": "Allow a single claim; reject replayed or duplicated claims"}
    return {"claim_lifecycle": False, "reason": "the claim_lifecycle idiom is not satisfied"}
def operator_approval_loop_patterns_snapshot_drift_decision(ok: bool) -> dict:
    """Decide the snapshot_drift decision.

    Grounded in the operator_approval_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"snapshot_drift": bool, "reason": str}``.
    """
    if ok:
        return {"snapshot_drift": True, "reason": "Compare the submission against the approved snapshot hash"}
    return {"snapshot_drift": False, "reason": "the snapshot_drift idiom is not satisfied"}
def operator_approval_loop_patterns_anti_unsigned_contract_decision(clean: bool) -> dict:
    """Decide the operator_approval_loop_patterns anti-unsigned_contract decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dispatch attempted without a signed contract"}
    return {"clean": False, "reason": "anti-pattern present: Dispatch attempted without a signed contract"}
def operator_approval_loop_patterns_anti_force_stamp_decision(clean: bool) -> dict:
    """Decide the operator_approval_loop_patterns anti-force_stamp decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Force/unavailable stamps overriding approval state"}
    return {"clean": False, "reason": "anti-pattern present: Force/unavailable stamps overriding approval state"}
def operator_approval_loop_patterns_anti_stale_epoch_decision(clean: bool) -> dict:
    """Decide the operator_approval_loop_patterns anti-stale_epoch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dispatch with a stale epoch mismatch"}
    return {"clean": False, "reason": "anti-pattern present: Dispatch with a stale epoch mismatch"}
def operator_approval_loop_patterns_anti_replayed_claim_decision(clean: bool) -> dict:
    """Decide the operator_approval_loop_patterns anti-replayed_claim decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Replayed or duplicated claim lifecycle"}
    return {"clean": False, "reason": "anti-pattern present: Replayed or duplicated claim lifecycle"}
def operator_approval_loop_patterns_anti_drifted_snapshot_decision(clean: bool) -> dict:
    """Decide the operator_approval_loop_patterns anti-drifted_snapshot decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Submission drifted from the approved snapshot"}
    return {"clean": False, "reason": "anti-pattern present: Submission drifted from the approved snapshot"}
def operator_approval_loop_patterns_anti_unavailable_completion_decision(clean: bool) -> dict:
    """Decide the operator_approval_loop_patterns anti-unavailable_completion decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Delivery with no completion record"}
    return {"clean": False, "reason": "anti-pattern present: Delivery with no completion record"}
def operator_approval_loop_patterns_anti_auto_send_decision(clean: bool) -> dict:
    """Decide the operator_approval_loop_patterns anti-auto_send decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Auto-sending without human approval"}
    return {"clean": False, "reason": "anti-pattern present: Auto-sending without human approval"}


@dataclass(frozen=True)
class OperatorApprovalLoopReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_operator_approval_loop_code(code: str) -> OperatorApprovalLoopReview:
    area = classify_pattern_area(code)
    return OperatorApprovalLoopReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: OperatorApprovalLoopReview) -> str:
    lines = ["# Operator Approval Loop Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
