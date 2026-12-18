"""Deterministic pattern rules for the ito-training skill (S611).

Adopts the ito-training ECC skill: a fail-closed availability check and
documentation handoff for ML training on a completed Itô compute booking,
with strict entitlement, manifest, and confirmation gates.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_BOUNDARY", "AREA_ENTITLEMENT", "AREA_MANIFEST", "AREA_CONFIRMATION",
    "AREA_LIFECYCLE", "AREA_STAGES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ItoTrainingReview", "review_ito_training_code", "format_review",
"ito_training_patterns_boundary_check_decision", "ito_training_patterns_entitlement_gate_decision", "ito_training_patterns_manifest_preparation_decision", "ito_training_patterns_confirmation_gates_decision", "ito_training_patterns_lifecycle_recovery_decision", "ito_training_patterns_stage_reporting_decision", "ito_training_patterns_anti_local_trainer_substitute_decision", "ito_training_patterns_anti_entitlement_from_memory_decision", "ito_training_patterns_anti_secret_in_manifest_decision", "ito_training_patterns_anti_confirmation_skipped_decision", "ito_training_patterns_anti_retry_without_status_decision", "ito_training_patterns_anti_failed_gate_overridden_decision", ]

AREA_BOUNDARY = "boundary_check"
AREA_ENTITLEMENT = "entitlement_gate"
AREA_MANIFEST = "manifest_preparation"
AREA_CONFIRMATION = "confirmation_gates"
AREA_LIFECYCLE = "lifecycle_recovery"
AREA_STAGES = "stage_reporting"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BOUNDARY: "Boundary check: reject train before resolving the credential-bearing client while training is unavailable",
    AREA_ENTITLEMENT: "Entitlement gate: require a server-verified completed booking as proof of training eligibility",
    AREA_MANIFEST: "Manifest preparation: reviewed immutable manifest with budget ceiling and deterministic digest",
    AREA_CONFIRMATION: "Confirmation gates: single-use confirmation, idempotency key, and server-side validation before run creation",
    AREA_LIFECYCLE: "Lifecycle recovery: bounded timeouts, status lookup by idempotency key before retry",
    AREA_STAGES: "Stage reporting: report stage gates honestly and never override a failed eval gate",
}

IDIOMS: Dict[str, str] = {
    AREA_BOUNDARY: "Stop before authentication and report the missing capability instead of substituting a trainer",
    AREA_ENTITLEMENT: "Require fresh server-verified eligibility bound to account, booking, and topology",
    AREA_MANIFEST: "Bind the manifest digest and budget ceiling into the confirmation before any mutation",
    AREA_CONFIRMATION: "Gate run creation behind confirmation, idempotency, and server-side validation",
    AREA_LIFECYCLE: "Query status by idempotency key before retrying after an ambiguous failure",
    AREA_STAGES: "Report each stage gate honestly and never override a failed eval gate",
}


def _local_trainer_substitute(code: str) -> bool:
    return bool(re.search(r"(?i)(substitute|trainer|train)", code)) and bool(
        re.search(r"(?i)(substitute.*local.*trainer|local.*train.*runner|local.*ssh.*train)", code)
    ) and not bool(re.search(r"(?i)(reject.*train|no.*local.*substitute)", code))


def _entitlement_from_memory(code: str) -> bool:
    return bool(re.search(r"(?i)(entitlement|booking|eligibility)", code)) and bool(
        re.search(r"(?i)(entitlement.*from.*memory|rfq.*as.*proof|quote.*as.*entitlement|ssh.*as.*proof)", code)
    ) and not bool(re.search(r"(?i)(server-verified|fresh.*eligibility)", code))


def _secret_in_manifest(code: str) -> bool:
    return bool(re.search(r"(?i)(manifest|key|token|secret|dataset)", code)) and bool(
        re.search(r"(?i)(key.*in.*manifest|token.*in.*manifest|secret.*in.*arguments|dataset.*credential.*in.*logs)", code)
    ) and not bool(re.search(r"(?i)(no.*secret.*in.*manifest|secrets.*excluded)", code))


def _confirmation_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(confirmation|run|create)", code)) and bool(
        re.search(r"(?i)(run.*created.*without.*confirmation|confirmation.*skipped|no.*idempotency.*key)", code)
    ) and not bool(re.search(r"(?i)(confirmation.*required|idempotency.*key.*set)", code))


def _retry_without_status(code: str) -> bool:
    return bool(re.search(r"(?i)(retry|failure|status)", code)) and bool(
        re.search(r"(?i)(retry.*without.*status|second.*run.*on.*lost.*response|retry.*immediately)", code)
    ) and not bool(re.search(r"(?i)(status.*by.*idempotency.*key|status.*before.*retry)", code))


def _failed_gate_overridden(code: str) -> bool:
    return bool(re.search(r"(?i)(gate|eval|stage)", code)) and bool(
        re.search(r"(?i)(override.*failed.*gate|failed.*eval.*gate.*skipped|gate.*ignored)", code)
    ) and not bool(re.search(r"(?i)(gate.*honored|failed.*gate.*stops)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "local_trainer_substitute": "A local trainer or runner substitutes for the canonical training path",
    "entitlement_from_memory": "Entitlement is inferred from memory, an RFQ, a quote, or SSH access instead of the backend",
    "secret_in_manifest": "A raw key, token, or dataset credential appears in the manifest, arguments, or logs",
    "confirmation_skipped": "A training run is created without single-use confirmation and an idempotency key",
    "retry_without_status": "The run is retried without querying status by idempotency key first",
    "failed_gate_overridden": "A failed eval or stage gate is overridden instead of stopping the run",
}

_ANTI_CHECKS = {
    "local_trainer_substitute": _local_trainer_substitute,
    "entitlement_from_memory": _entitlement_from_memory,
    "secret_in_manifest": _secret_in_manifest,
    "confirmation_skipped": _confirmation_skipped,
    "retry_without_status": _retry_without_status,
    "failed_gate_overridden": _failed_gate_overridden,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_BOUNDARY: ("boundary", "available", "reject", "stop"),
        AREA_ENTITLEMENT: ("entitlement", "booking", "eligibility"),
        AREA_MANIFEST: ("manifest", "digest", "budget ceiling"),
        AREA_CONFIRMATION: ("confirmation", "idempotency", "gate"),
        AREA_LIFECYCLE: ("lifecycle", "recovery", "timeout", "status"),
        AREA_STAGES: ("stage", "gate", "eval", "checkpoint"),
    }
    for area in (AREA_BOUNDARY, AREA_ENTITLEMENT, AREA_MANIFEST,
                 AREA_CONFIRMATION, AREA_LIFECYCLE, AREA_STAGES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_BOUNDARY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_BOUNDARY])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def ito_training_patterns_boundary_check_decision(ok: bool) -> dict:
    """Decide the boundary_check decision.

    Grounded in the ito_training_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"boundary_check": bool, "reason": str}``.
    """
    if ok:
        return {"boundary_check": True, "reason": "Stop before authentication and report the missing capability instead of substituting a trainer"}
    return {"boundary_check": False, "reason": "the boundary_check idiom is not satisfied"}
def ito_training_patterns_entitlement_gate_decision(ok: bool) -> dict:
    """Decide the entitlement_gate decision.

    Grounded in the ito_training_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"entitlement_gate": bool, "reason": str}``.
    """
    if ok:
        return {"entitlement_gate": True, "reason": "Require fresh server-verified eligibility bound to account, booking, and topology"}
    return {"entitlement_gate": False, "reason": "the entitlement_gate idiom is not satisfied"}
def ito_training_patterns_manifest_preparation_decision(ok: bool) -> dict:
    """Decide the manifest_preparation decision.

    Grounded in the ito_training_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"manifest_preparation": bool, "reason": str}``.
    """
    if ok:
        return {"manifest_preparation": True, "reason": "Bind the manifest digest and budget ceiling into the confirmation before any mutation"}
    return {"manifest_preparation": False, "reason": "the manifest_preparation idiom is not satisfied"}
def ito_training_patterns_confirmation_gates_decision(ok: bool) -> dict:
    """Decide the confirmation_gates decision.

    Grounded in the ito_training_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"confirmation_gates": bool, "reason": str}``.
    """
    if ok:
        return {"confirmation_gates": True, "reason": "Gate run creation behind confirmation, idempotency, and server-side validation"}
    return {"confirmation_gates": False, "reason": "the confirmation_gates idiom is not satisfied"}
def ito_training_patterns_lifecycle_recovery_decision(ok: bool) -> dict:
    """Decide the lifecycle_recovery decision.

    Grounded in the ito_training_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"lifecycle_recovery": bool, "reason": str}``.
    """
    if ok:
        return {"lifecycle_recovery": True, "reason": "Query status by idempotency key before retrying after an ambiguous failure"}
    return {"lifecycle_recovery": False, "reason": "the lifecycle_recovery idiom is not satisfied"}
def ito_training_patterns_stage_reporting_decision(ok: bool) -> dict:
    """Decide the stage_reporting decision.

    Grounded in the ito_training_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"stage_reporting": bool, "reason": str}``.
    """
    if ok:
        return {"stage_reporting": True, "reason": "Report each stage gate honestly and never override a failed eval gate"}
    return {"stage_reporting": False, "reason": "the stage_reporting idiom is not satisfied"}
def ito_training_patterns_anti_local_trainer_substitute_decision(clean: bool) -> dict:
    """Decide the ito_training_patterns anti-local_trainer_substitute decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A local trainer or runner substitutes for the canonical training path"}
    return {"clean": False, "reason": "anti-pattern present: A local trainer or runner substitutes for the canonical training path"}
def ito_training_patterns_anti_entitlement_from_memory_decision(clean: bool) -> dict:
    """Decide the ito_training_patterns anti-entitlement_from_memory decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Entitlement is inferred from memory, an RFQ, a quote, or SSH access instead of the backend"}
    return {"clean": False, "reason": "anti-pattern present: Entitlement is inferred from memory, an RFQ, a quote, or SSH access instead of the backend"}
def ito_training_patterns_anti_secret_in_manifest_decision(clean: bool) -> dict:
    """Decide the ito_training_patterns anti-secret_in_manifest decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A raw key, token, or dataset credential appears in the manifest, arguments, or logs"}
    return {"clean": False, "reason": "anti-pattern present: A raw key, token, or dataset credential appears in the manifest, arguments, or logs"}
def ito_training_patterns_anti_confirmation_skipped_decision(clean: bool) -> dict:
    """Decide the ito_training_patterns anti-confirmation_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A training run is created without single-use confirmation and an idempotency key"}
    return {"clean": False, "reason": "anti-pattern present: A training run is created without single-use confirmation and an idempotency key"}
def ito_training_patterns_anti_retry_without_status_decision(clean: bool) -> dict:
    """Decide the ito_training_patterns anti-retry_without_status decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The run is retried without querying status by idempotency key first"}
    return {"clean": False, "reason": "anti-pattern present: The run is retried without querying status by idempotency key first"}
def ito_training_patterns_anti_failed_gate_overridden_decision(clean: bool) -> dict:
    """Decide the ito_training_patterns anti-failed_gate_overridden decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A failed eval or stage gate is overridden instead of stopping the run"}
    return {"clean": False, "reason": "anti-pattern present: A failed eval or stage gate is overridden instead of stopping the run"}


@dataclass(frozen=True)
class ItoTrainingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ito_training_code(code: str) -> ItoTrainingReview:
    area = classify_pattern_area(code)
    return ItoTrainingReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: ItoTrainingReview) -> str:
    lines = [
        "# Itô Training Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
