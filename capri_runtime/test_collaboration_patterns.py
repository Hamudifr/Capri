"""Test collaboration governance core (S440).

Deterministic, stdlib-only model of ECC's `test-collaboration` skill:
inventorying and governing a project's test assets, connecting
requirements, business rules, risks, bugs, and cross-boundary contracts
to stable TEST-IDs and executable evidence. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> governance
  area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (mirroring every test function, treating counts as
  evidence, deleting/weakening tests for green, guessing ambiguous
  criteria, stale generated contract assets, snapshot-only assertions,
  separate green client/server without one contract);
* ``TestCollaborationReview`` / ``review_test_collaboration_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_INVENTORY", "AREA_TESTID", "AREA_BUG_REGRESSION",
    "AREA_CONTRACT", "AREA_EVIDENCE", "AREA_DESIGN", "PATTERN_AREAS",
    "IDIOMS", "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "TestCollaborationReview",
    "review_test_collaboration_code", "format_review",
]

AREA_INVENTORY = "test_inventory"
AREA_TESTID = "test_id_registry"
AREA_BUG_REGRESSION = "bug_regression_protection"
AREA_CONTRACT = "contract_testing"
AREA_EVIDENCE = "evidence_review"
AREA_DESIGN = "test_design_discipline"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INVENTORY: "inventorying existing test assets by module and level",
    AREA_TESTID: "converting requirements/rules/risks into TEST-IDs",
    AREA_BUG_REGRESSION: "turning bugs into regression protection",
    AREA_CONTRACT: "driving cross-boundary tests from one contract",
    AREA_EVIDENCE: "reviewing test evidence before marking covered",
    AREA_DESIGN: "test design discipline and invariant assertions",
}

IDIOMS: Dict[str, str] = {
    AREA_INVENTORY: "Inventory by module/suite and classify required, missing, duplicate, or stale",
    AREA_TESTID: "Assign stable TEST-IDs linking sources to behavior, level, and evidence",
    AREA_BUG_REGRESSION: "Reproduce the real failure shape and link a TEST-ID or a manual exit",
    AREA_CONTRACT: "Drive consumer/provider/integration tests from one machine-readable contract",
    AREA_EVIDENCE: "Verify the test exists, asserts behavior, exits 0, and matches the TEST-ID",
    AREA_DESIGN: "Assert invariants and relationships, not fragile snapshots or counts",
}


def _mirror_every_test(code: str) -> bool:
    return bool(re.search(r"(?i)(mirror|copy).*(test function|every test|success criteria)", code)) and bool(
        re.search(r"(?i)(registry|tests\.md|test-id)", code)
    )


def _count_as_evidence(code: str) -> bool:
    return bool(re.search(r"(?i)(test count|file existence|green ci|green build)", code)) and bool(
        re.search(r"(?i)(sufficient|proves|evidence|coverage)", code)
    )


def _delete_weaken_for_green(code: str) -> bool:
    return bool(re.search(r"(?i)(delete|remove|weaken|quarantine|skip).*(test)", code)) and bool(
        re.search(r"(?i)(to get green|to pass|without|no (record|risk)|manual exit)", code)
    )


def _guess_ambiguous_criteria(code: str) -> bool:
    return bool(re.search(r"(?i)(ambiguous|unclear|guess|assume|guess the)", code)) and bool(
        re.search(r"(?i)(criteria|success criteria|requirement|spec)", code)
    )


def _stale_contract_assets(code: str) -> bool:
    return bool(re.search(r"(?i)(generated|mock|fixture|type).*(stale|inconsistent|out of date)", code)) and bool(
        re.search(r"(?i)(contract|schema|openapi|protobuf|graphql)", code)
    )


def _snapshot_only_assertions(code: str) -> bool:
    return bool(re.search(r"(?i)(snapshot|tomatchsnapshot|fixed count|version literal)", code)) and bool(
        re.search(r"(?i)(assert|evidence|covered)", code)
    ) and not bool(re.search(r"(?i)(invariant|relationship|behavior|behaviour)", code))


def _separate_green_no_contract(code: str) -> bool:
    return bool(re.search(r"(?i)(green client|separate (green|client|server)|client and server)", code)) and bool(
        re.search(r"(?i)(prove|compatible|compat|contract)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "mirror_every_test": "mirroring every test function or copying success criteria into the registry",
    "count_as_evidence": "treating test count, file existence, or green CI as sufficient evidence",
    "delete_weaken_for_green": "deleting or weakening tests merely to get green",
    "guess_ambiguous_criteria": "guessing ambiguous success criteria instead of clarifying",
    "stale_contract_assets": "stale or inconsistent generated contract assets",
    "snapshot_only_assertions": "snapshot-only or count-only assertions instead of behavior",
    "separate_green_no_contract": "separate green client/server tests without one contract",
}
_ANTI_CHECKS = {
    "mirror_every_test": _mirror_every_test,
    "count_as_evidence": _count_as_evidence,
    "delete_weaken_for_green": _delete_weaken_for_green,
    "guess_ambiguous_criteria": _guess_ambiguous_criteria,
    "stale_contract_assets": _stale_contract_assets,
    "snapshot_only_assertions": _snapshot_only_assertions,
    "separate_green_no_contract": _separate_green_no_contract,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_INVENTORY: ("test inventory", "inventory", "test asset", "gap analysis"),
        AREA_TESTID: ("test-id", "test id", "requirement", "business rule", "risk"),
        AREA_BUG_REGRESSION: ("bug", "defect", "regression protection", "bug fix"),
        AREA_CONTRACT: ("contract testing", "cross-boundary", "consumer provider", "machine-readable contract"),
        AREA_EVIDENCE: ("evidence review", "verification evidence", "covered", "exit code"),
        AREA_DESIGN: ("test design", "invariant", "design discipline", "assertions"),
    }
    for area in (AREA_INVENTORY, AREA_TESTID, AREA_BUG_REGRESSION, AREA_CONTRACT, AREA_EVIDENCE, AREA_DESIGN):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_INVENTORY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INVENTORY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class TestCollaborationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_test_collaboration_code(code: str) -> TestCollaborationReview:
    area = classify_pattern_area(code)
    return TestCollaborationReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: TestCollaborationReview) -> str:
    lines = ["# Test Collaboration Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
