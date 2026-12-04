"""Contract First patterns core (S671).

Deterministic, stdlib-only model of ECC's `contract-first` skill: contract-first development that defines one canonical contract per boundary, generates consumer types, and verifies provider responses The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (provider_guesswork, duplicate_truth, types_as_only_proof, private_field_change, contract_after_impl, unsafe_ref_resolution);
* ``ContractFirstReview`` / ``review_contract_first_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_CANONICAL", "AREA_CONSUMER", "AREA_DEFINE", "AREA_GENERATE", "AREA_VERIFY", "AREA_INTEGRATE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ContractFirstReview", "review_contract_first_code", "format_review",
"contract_first_patterns_canonical_artifact_decision", "contract_first_patterns_consumer_jobs_decision", "contract_first_patterns_define_contract_decision", "contract_first_patterns_generate_types_decision", "contract_first_patterns_verify_provider_decision", "contract_first_patterns_integrate_decision", "contract_first_patterns_anti_provider_guesswork_decision", "contract_first_patterns_anti_duplicate_truth_decision", "contract_first_patterns_anti_types_as_only_proof_decision", "contract_first_patterns_anti_private_field_change_decision", "contract_first_patterns_anti_contract_after_impl_decision", "contract_first_patterns_anti_unsafe_ref_resolution_decision", ]

AREA_CANONICAL = "canonical_artifact"
AREA_CONSUMER = "consumer_jobs"
AREA_DEFINE = "define_contract"
AREA_GENERATE = "generate_types"
AREA_VERIFY = "verify_provider"
AREA_INTEGRATE = "integrate"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CANONICAL: 'Canonical artifact: choose one canonical contract artifact per boundary',
    AREA_CONSUMER: 'Consumer jobs: describe consumer jobs before defining the contract',
    AREA_DEFINE: 'Define contract: define the smallest useful contract with constraints',
    AREA_GENERATE: 'Generate types: generate consumer types from the contract',
    AREA_VERIFY: 'Verify provider: verify provider responses against the contract',
    AREA_INTEGRATE: 'Integrate: integrate by comparing both sides against the artifact',
}

IDIOMS: Dict[str, str] = {
    AREA_CANONICAL: 'Choose one canonical contract artifact per boundary',
    AREA_CONSUMER: 'Describe consumer jobs before defining the contract',
    AREA_DEFINE: 'Define the smallest useful contract with constraints',
    AREA_GENERATE: 'Generate consumer types from the contract',
    AREA_VERIFY: 'Verify provider responses against the contract',
    AREA_INTEGRATE: 'Integrate by comparing both sides to the artifact',
}

ANTI_PATTERNS: Dict[str, str] = {
    'provider_guesswork': 'Leak the database shape directly to consumers',
    'duplicate_truth': 'Maintain the payload shape in multiple independent copies',
    'types_as_only_proof': 'Use compile-time types as the only proof of compatibility',
    'private_field_change': 'Rename a private field without changing the contract',
    'contract_after_impl': 'Generate the contract only after both sides finish',
    'unsafe_ref_resolution': 'Resolve contract refs from untrusted origins',
}

def _check_provider_guesswork(code: str) -> bool:
    if not re.search(r"the\ database\ shape\ leaked\ directly\ to\ consumers", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconsumer\ needs\ defined\ before\ provider\ implementation\b", code, re.IGNORECASE)

def _check_duplicate_truth(code: str) -> bool:
    if not re.search(r"the\ payload\ shape\ maintained\ in\ multiple\ independent\ copies", code, re.IGNORECASE):
        return False
    return not re.search(r"\bone\ canonical\ contract\ artifact\ per\ boundary\b", code, re.IGNORECASE)

def _check_types_as_only_proof(code: str) -> bool:
    if not re.search(r"compile\-time\ types\ used\ as\ the\ only\ proof\ of\ compatibility", code, re.IGNORECASE):
        return False
    return not re.search(r"\bserialized\ responses\ validated\ against\ the\ contract\b", code, re.IGNORECASE)

def _check_private_field_change(code: str) -> bool:
    if not re.search(r"a\ private\ field\ renamed\ without\ changing\ the\ contract", code, re.IGNORECASE):
        return False
    return not re.search(r"\bfield\ renames\ routed\ through\ the\ contract\ change\ protocol\b", code, re.IGNORECASE)

def _check_contract_after_impl(code: str) -> bool:
    if not re.search(r"the\ contract\ generated\ only\ after\ both\ sides\ finish", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcontract\ defined\ before\ parallel\ implementation\ begins\b", code, re.IGNORECASE)

def _check_unsafe_ref_resolution(code: str) -> bool:
    if not re.search(r"contract\ refs\ resolved\ from\ untrusted\ origins", code, re.IGNORECASE):
        return False
    return not re.search(r"\brefs\ resolved\ only\ from\ allowlisted\ repository\ paths\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'provider_guesswork': _check_provider_guesswork,
    'duplicate_truth': _check_duplicate_truth,
    'types_as_only_proof': _check_types_as_only_proof,
    'private_field_change': _check_private_field_change,
    'contract_after_impl': _check_contract_after_impl,
    'unsafe_ref_resolution': _check_unsafe_ref_resolution
}

_CLASSIFY_SIGNALS = {
    AREA_CANONICAL: ['canonical contract', 'one canonical'],
    AREA_CONSUMER: ['consumer jobs', 'describe consumer'],
    AREA_DEFINE: ['smallest useful', 'with constraints'],
    AREA_GENERATE: ['generate consumer types', 'consumer types from'],
    AREA_VERIFY: ['provider responses', 'responses against'],
    AREA_INTEGRATE: ['both sides to', 'compare both sides'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_CANONICAL, AREA_CONSUMER, AREA_DEFINE, AREA_GENERATE, AREA_VERIFY, AREA_INTEGRATE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_CANONICAL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CANONICAL])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def contract_first_patterns_canonical_artifact_decision(ok: bool) -> dict:
    """Decide the canonical_artifact decision.

    Grounded in the contract_first_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"canonical_artifact": bool, "reason": str}``.
    """
    if ok:
        return {"canonical_artifact": True, "reason": "Choose one canonical contract artifact per boundary"}
    return {"canonical_artifact": False, "reason": "the canonical_artifact idiom is not satisfied"}
def contract_first_patterns_consumer_jobs_decision(ok: bool) -> dict:
    """Decide the consumer_jobs decision.

    Grounded in the contract_first_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"consumer_jobs": bool, "reason": str}``.
    """
    if ok:
        return {"consumer_jobs": True, "reason": "Describe consumer jobs before defining the contract"}
    return {"consumer_jobs": False, "reason": "the consumer_jobs idiom is not satisfied"}
def contract_first_patterns_define_contract_decision(ok: bool) -> dict:
    """Decide the define_contract decision.

    Grounded in the contract_first_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"define_contract": bool, "reason": str}``.
    """
    if ok:
        return {"define_contract": True, "reason": "Define the smallest useful contract with constraints"}
    return {"define_contract": False, "reason": "the define_contract idiom is not satisfied"}
def contract_first_patterns_generate_types_decision(ok: bool) -> dict:
    """Decide the generate_types decision.

    Grounded in the contract_first_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"generate_types": bool, "reason": str}``.
    """
    if ok:
        return {"generate_types": True, "reason": "Generate consumer types from the contract"}
    return {"generate_types": False, "reason": "the generate_types idiom is not satisfied"}
def contract_first_patterns_verify_provider_decision(ok: bool) -> dict:
    """Decide the verify_provider decision.

    Grounded in the contract_first_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verify_provider": bool, "reason": str}``.
    """
    if ok:
        return {"verify_provider": True, "reason": "Verify provider responses against the contract"}
    return {"verify_provider": False, "reason": "the verify_provider idiom is not satisfied"}
def contract_first_patterns_integrate_decision(ok: bool) -> dict:
    """Decide the integrate decision.

    Grounded in the contract_first_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"integrate": bool, "reason": str}``.
    """
    if ok:
        return {"integrate": True, "reason": "Integrate by comparing both sides to the artifact"}
    return {"integrate": False, "reason": "the integrate idiom is not satisfied"}
def contract_first_patterns_anti_provider_guesswork_decision(clean: bool) -> dict:
    """Decide the contract_first_patterns anti-provider_guesswork decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Leak the database shape directly to consumers"}
    return {"clean": False, "reason": "anti-pattern present: Leak the database shape directly to consumers"}
def contract_first_patterns_anti_duplicate_truth_decision(clean: bool) -> dict:
    """Decide the contract_first_patterns anti-duplicate_truth decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Maintain the payload shape in multiple independent copies"}
    return {"clean": False, "reason": "anti-pattern present: Maintain the payload shape in multiple independent copies"}
def contract_first_patterns_anti_types_as_only_proof_decision(clean: bool) -> dict:
    """Decide the contract_first_patterns anti-types_as_only_proof decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use compile-time types as the only proof of compatibility"}
    return {"clean": False, "reason": "anti-pattern present: Use compile-time types as the only proof of compatibility"}
def contract_first_patterns_anti_private_field_change_decision(clean: bool) -> dict:
    """Decide the contract_first_patterns anti-private_field_change decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Rename a private field without changing the contract"}
    return {"clean": False, "reason": "anti-pattern present: Rename a private field without changing the contract"}
def contract_first_patterns_anti_contract_after_impl_decision(clean: bool) -> dict:
    """Decide the contract_first_patterns anti-contract_after_impl decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Generate the contract only after both sides finish"}
    return {"clean": False, "reason": "anti-pattern present: Generate the contract only after both sides finish"}
def contract_first_patterns_anti_unsafe_ref_resolution_decision(clean: bool) -> dict:
    """Decide the contract_first_patterns anti-unsafe_ref_resolution decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Resolve contract refs from untrusted origins"}
    return {"clean": False, "reason": "anti-pattern present: Resolve contract refs from untrusted origins"}


@dataclass(frozen=True)
class ContractFirstReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_contract_first_code(code: str) -> ContractFirstReview:
    area = classify_pattern_area(code)
    return ContractFirstReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ContractFirstReview) -> str:
    lines = ["# Contract First Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
