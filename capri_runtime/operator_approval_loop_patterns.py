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
]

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
