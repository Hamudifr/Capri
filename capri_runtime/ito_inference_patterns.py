"""Deterministic pattern rules for the ito-inference skill (S610).

Adopts the ito-inference ECC skill: a fail-closed availability check and
documentation handoff for model serving on a completed Itô compute
booking, with strict entitlement, manifest, and confirmation gates.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_BOUNDARY", "AREA_ENTITLEMENT", "AREA_MANIFEST", "AREA_CONFIRMATION",
    "AREA_LIFECYCLE", "AREA_REPORTING",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ItoInferenceReview", "review_ito_inference_code", "format_review",
]

AREA_BOUNDARY = "boundary_check"
AREA_ENTITLEMENT = "entitlement_gate"
AREA_MANIFEST = "manifest_preparation"
AREA_CONFIRMATION = "confirmation_gates"
AREA_LIFECYCLE = "lifecycle_recovery"
AREA_REPORTING = "honest_reporting"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BOUNDARY: "Boundary check: reject serve before resolving the credential-bearing client while serving is unavailable",
    AREA_ENTITLEMENT: "Entitlement gate: require a server-verified completed booking as proof of serving eligibility",
    AREA_MANIFEST: "Manifest preparation: reviewable immutable manifest with deterministic digest and safe file handling",
    AREA_CONFIRMATION: "Confirmation gates: single-use confirmation, idempotency key, and server-side validation before workload creation",
    AREA_LIFECYCLE: "Lifecycle recovery: bounded timeouts, status lookup by idempotency key before retry",
    AREA_REPORTING: "Honest reporting: report ready only after health, identity, and canary checks pass",
}

IDIOMS: Dict[str, str] = {
    AREA_BOUNDARY: "Stop before authentication and report the missing capability instead of substituting a runner",
    AREA_ENTITLEMENT: "Require fresh server-verified eligibility bound to account, booking, and topology",
    AREA_MANIFEST: "Hash the opened manifest descriptor and bind the digest into the confirmation",
    AREA_CONFIRMATION: "Gate workload creation behind confirmation, idempotency, and server-side validation",
    AREA_LIFECYCLE: "Query status by idempotency key before retrying after an ambiguous failure",
    AREA_REPORTING: "Report ready only after health, model identity, and canary inference all pass",
}


def _local_runner_substitute(code: str) -> bool:
    return bool(re.search(r"(?i)(substitute|runner|ssh|serve)", code)) and bool(
        re.search(r"(?i)(substitute.*local.*runner|local.*ssh.*helper|local.*ito-serve.*draft)", code)
    ) and not bool(re.search(r"(?i)(reject.*serve|no.*local.*substitute)", code))


def _entitlement_from_memory(code: str) -> bool:
    return bool(re.search(r"(?i)(entitlement|booking|eligibility)", code)) and bool(
        re.search(r"(?i)(entitlement.*from.*memory|rfq.*as.*proof|quote.*as.*entitlement|ssh.*as.*proof)", code)
    ) and not bool(re.search(r"(?i)(server-verified|fresh.*eligibility)", code))


def _secret_in_manifest(code: str) -> bool:
    return bool(re.search(r"(?i)(manifest|key|token|secret)", code)) and bool(
        re.search(r"(?i)(key.*in.*manifest|token.*in.*manifest|secret.*in.*arguments|bearer.*in.*logs)", code)
    ) and not bool(re.search(r"(?i)(no.*secret.*in.*manifest|secrets.*excluded)", code))


def _confirmation_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(confirmation|workload|create)", code)) and bool(
        re.search(r"(?i)(workload.*created.*without.*confirmation|confirmation.*skipped|no.*idempotency.*key)", code)
    ) and not bool(re.search(r"(?i)(confirmation.*required|idempotency.*key.*set)", code))


def _retry_without_status(code: str) -> bool:
    return bool(re.search(r"(?i)(retry|failure|status)", code)) and bool(
        re.search(r"(?i)(retry.*without.*status|second.*workload.*on.*lost.*response|retry.*immediately)", code)
    ) and not bool(re.search(r"(?i)(status.*by.*idempotency.*key|status.*before.*retry)", code))


def _ready_claimed_early(code: str) -> bool:
    return bool(re.search(r"(?i)(ready|health|canary)", code)) and bool(
        re.search(r"(?i)(ready.*claimed.*before.*health|endpoint.*live.*before.*checks|ready.*without.*canary)", code)
    ) and not bool(re.search(r"(?i)(ready.*after.*health|canary.*passed)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "local_runner_substitute": "A local runner, SSH helper, or draft ito-serve substitutes for the canonical serving path",
    "entitlement_from_memory": "Entitlement is inferred from memory, an RFQ, a quote, or SSH access instead of the backend",
    "secret_in_manifest": "A raw key, SSH key, or bearer token appears in the manifest, arguments, or logs",
    "confirmation_skipped": "A workload is created without single-use confirmation and an idempotency key",
    "retry_without_status": "The workload is retried without querying status by idempotency key first",
    "ready_claimed_early": "The endpoint is reported ready before health, identity, and canary checks pass",
}

_ANTI_CHECKS = {
    "local_runner_substitute": _local_runner_substitute,
    "entitlement_from_memory": _entitlement_from_memory,
    "secret_in_manifest": _secret_in_manifest,
    "confirmation_skipped": _confirmation_skipped,
    "retry_without_status": _retry_without_status,
    "ready_claimed_early": _ready_claimed_early,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_BOUNDARY: ("boundary", "available", "reject", "stop"),
        AREA_ENTITLEMENT: ("entitlement", "booking", "eligibility"),
        AREA_MANIFEST: ("manifest", "digest", "checksum"),
        AREA_CONFIRMATION: ("confirmation", "idempotency", "gate"),
        AREA_LIFECYCLE: ("lifecycle", "recovery", "timeout", "status"),
        AREA_REPORTING: ("report", "ready", "health", "canary"),
    }
    for area in (AREA_BOUNDARY, AREA_ENTITLEMENT, AREA_MANIFEST,
                 AREA_CONFIRMATION, AREA_LIFECYCLE, AREA_REPORTING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_BOUNDARY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_BOUNDARY])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class ItoInferenceReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ito_inference_code(code: str) -> ItoInferenceReview:
    area = classify_pattern_area(code)
    return ItoInferenceReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: ItoInferenceReview) -> str:
    lines = [
        "# Itô Inference Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
