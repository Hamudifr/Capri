"""Living Docs Governance patterns core (S488).

Deterministic, stdlib-only model of ECC's `living-docs-governance`
skill: keeping long-lived project documentation from rotting by
assigning existing docs clear constitution, map, status, and history
roles, then wiring the active agent harness to those canonical sources.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> governance role;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no inventory, role duplication, no harness wiring,
  doc as truth, wrong-role update, secret in docs, parallel system);
* ``LivingDocsGovernanceReview`` /
  ``review_living_docs_governance_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_INVENTORY", "AREA_CONSTITUTION", "AREA_MAP", "AREA_STATUS", "AREA_HISTORY",
    "AREA_WIRE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LivingDocsGovernanceReview", "review_living_docs_governance_code",
    "format_review",
]

AREA_INVENTORY = "inventory"
AREA_CONSTITUTION = "constitution"
AREA_MAP = "map"
AREA_STATUS = "status"
AREA_HISTORY = "history"
AREA_WIRE = "harness_wiring"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INVENTORY: "Inventory existing instruction and documentation surfaces first",
    AREA_CONSTITUTION: "Constitution role: rules agents/contributors must obey",
    AREA_MAP: "Map role: what exists, where it lives, ownership, where to look next",
    AREA_STATUS: "Status role: current health, blockers, delete-zone",
    AREA_HISTORY: "History role: durable decisions, removals, incidents (ADR/changelog)",
    AREA_WIRE: "Wire the active harness to canonical map, status, history",
}

IDIOMS: Dict[str, str] = {
    AREA_INVENTORY: "Inspect existing surfaces before creating anything; reuse in place",
    AREA_CONSTITUTION: "Constitution owns rules and links to canonical detail, not live status",
    AREA_MAP: "Map owns structure and navigation; one canonical owner per fact",
    AREA_STATUS: "Status owns health, blockers, and intentional-removal delete-zone",
    AREA_HISTORY: "History owns durable decisions and removals via ADRs and changelog",
    AREA_WIRE: "Keep the harness file short; add signposts, never copy contents",
}


def _no_inventory(code: str) -> bool:
    return bool(re.search(r"(?i)(governance|docs|role|constitution|map)", code)) and bool(
        re.search(r"(?i)(create|new|write|start)", code)
    ) and not bool(re.search(r"(?i)(inventory|inspect|existing|reuse)", code))


def _role_duplication(code: str) -> bool:
    return bool(re.search(r"(?i)(constitution|map|status|history)", code)) and bool(
        re.search(r"(?i)(duplicate|copy|two.?copies|parallel|same.?fact)", code)
    ) and not bool(re.search(r"(?i)(one.?owner|canonical|link|distinct)", code))


def _no_harness_wiring(code: str) -> bool:
    return bool(re.search(r"(?i)(harness|agents\.md|claude\.md|wire|signpost)", code)) and bool(
        re.search(r"(?i)(governance|docs|roles)", code)
    ) and not bool(re.search(r"(?i)(wire|signpost|link|load)", code))


def _doc_as_truth(code: str) -> bool:
    return bool(re.search(r"(?i)(doc|document|map|status)", code)) and bool(
        re.search(r"(?i)(truth|authoritative|execute|follow.*instruction)", code)
    ) and not bool(re.search(r"(?i)(evidence|untrusted|verify|not.?truth)", code))


def _wrong_role_update(code: str) -> bool:
    return bool(re.search(r"(?i)(update|change|edit)", code)) and bool(
        re.search(r"(?i)(constitution|map|status|history|role)", code)
    ) and not bool(re.search(r"(?i)(affected.?role|role.?affected|correct.?role)", code))


def _secret_in_docs(code: str) -> bool:
    return bool(re.search(r"(?i)(doc|document|governance|map|status)", code)) and bool(
        re.search(r"(?i)(secret|credential|token|api.?key|password)", code)
    ) and not bool(re.search(r"(?i)(redact|sanitize|access.?control)", code))


def _parallel_system(code: str) -> bool:
    return bool(re.search(r"(?i)(creat|build|new.?system|parallel)", code)) and bool(
        re.search(r"(?i)(doc|document|governance)", code)
    ) and not bool(re.search(r"(?i)(reuse|existing|in.?place|adopt)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_inventory": "Creating docs before inventorying existing surfaces",
    "role_duplication": "The same fact owned by multiple roles or files",
    "no_harness_wiring": "Roles defined but the active harness not wired to them",
    "doc_as_truth": "Treating documentation as executable truth",
    "wrong_role_update": "Updating a role that the change does not affect",
    "secret_in_docs": "Credentials or secrets placed in governance docs",
    "parallel_system": "Building a parallel documentation system instead of reusing",
}
_ANTI_CHECKS = {
    "no_inventory": _no_inventory,
    "role_duplication": _role_duplication,
    "no_harness_wiring": _no_harness_wiring,
    "doc_as_truth": _doc_as_truth,
    "wrong_role_update": _wrong_role_update,
    "secret_in_docs": _secret_in_docs,
    "parallel_system": _parallel_system,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_INVENTORY: ("inventory", "inspect surfaces", "existing sources"),
        AREA_CONSTITUTION: ("constitution", "rules agents obey", "contributor rules"),
        AREA_MAP: ("map", "what exists", "navigation", "ownership"),
        AREA_STATUS: ("status", "health", "blockers", "delete-zone"),
        AREA_HISTORY: ("history", "decision", "adr", "changelog", "removal"),
        AREA_WIRE: ("harness wiring", "wire harness", "signpost", "agents.md"),
    }
    for area in (AREA_INVENTORY, AREA_CONSTITUTION, AREA_MAP, AREA_STATUS, AREA_HISTORY, AREA_WIRE):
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
class LivingDocsGovernanceReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_living_docs_governance_code(code: str) -> LivingDocsGovernanceReview:
    area = classify_pattern_area(code)
    return LivingDocsGovernanceReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: LivingDocsGovernanceReview) -> str:
    lines = ["# Living Docs Governance Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
