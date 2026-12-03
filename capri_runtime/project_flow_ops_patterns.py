"""Project Flow Ops patterns core (S519).

Deterministic, stdlib-only model of ECC's `project-flow-ops` skill:
operating execution flow across GitHub and Linear — triaging issues
and PRs, linking active work, keeping GitHub public-facing while
Linear remains the internal execution layer. Every item lands in one
of four states: merge, port/rebuild, close, or park. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> ops area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (merge from title, CI red ignored, mechanical Linear
  mirroring, external features not rebuilt, blocker hidden,
  unclassified item, public/internal inconsistency),
* ``ProjectFlowOpsReview`` / ``review_project_flow_ops_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PUBLIC", "AREA_INTERNAL", "AREA_CLASSIFY", "AREA_LINEAR", "AREA_CONSISTENCY",
    "AREA_REVIEW", "AREA_OUTPUT", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ProjectFlowOpsReview", "review_project_flow_ops_code", "format_review",
]

AREA_PUBLIC = "public_surface"
AREA_INTERNAL = "internal_lane"
AREA_CLASSIFY = "classification"
AREA_LINEAR = "linear_decision"
AREA_CONSISTENCY = "consistency"
AREA_REVIEW = "review_rules"
AREA_OUTPUT = "output_format"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PUBLIC: "Public surface: GitHub issues/PRs are the public and community truth",
    AREA_INTERNAL: "Internal lane: Linear tracks active scheduled execution",
    AREA_CLASSIFY: "Classification: merge, port/rebuild, close, or park",
    AREA_LINEAR: "Linear decision: create/update only for active, delegated, scheduled work",
    AREA_CONSISTENCY: "Consistency: GitHub says what happens; Linear tracks owner and lane",
    AREA_REVIEW: "Review rules: never merge from trust alone; CI red is a blocker",
    AREA_OUTPUT: "Output format: public status, classification, linear action, next move",
}

IDIOMS: Dict[str, str] = {
    AREA_PUBLIC: "Read the GitHub public surface first",
    AREA_INTERNAL: "Keep Linear as the internal execution truth only",
    AREA_CLASSIFY: "Put every item in merge, port/rebuild, close, or park",
    AREA_LINEAR: "Mirror to Linear only when work is active, delegated, or scheduled",
    AREA_CONSISTENCY: "Keep GitHub and Linear consistent for active work",
    AREA_REVIEW: "Classify and fix CI red; never merge on trust alone",
    AREA_OUTPUT: "Return the four-part output format",
}


def _merge_from_title(code: str) -> bool:
    return bool(re.search(r"(?i)(merge|pr)", code)) and bool(
        re.search(r"(?i)(merge.*from.*title|trust.*only|title.*only)", code)
    ) and not bool(re.search(r"(?i)(full.*diff|review)", code))


def _ci_red_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(ci|red)", code)) and bool(
        re.search(r"(?i)(red.*ignore|pretend|ignore.*red|red.*merge)", code)
    ) and not bool(re.search(r"(?i)(fix|block|classif)", code))


def _mechanical_mirror(code: str) -> bool:
    return bool(re.search(r"(?i)(linear|mirror)", code)) and bool(
        re.search(r"(?i)(mirror.*everything|mechanical|all.*issues.*linear)", code)
    ) and not bool(re.search(r"(?i)(only.*active|warranted|decision)", code))


def _external_not_rebuilt(code: str) -> bool:
    return bool(re.search(r"(?i)(external.*source|external)", code)) and bool(
        re.search(r"(?i)(not.*rebuilt|skip.*rebuild|value.*but.*not.*self.?contained)", code)
    ) and not bool(re.search(r"(?i)(rebuild|re-?land)", code))


def _blocker_hidden(code: str) -> bool:
    return bool(re.search(r"(?i)(blocker|direction)", code)) and bool(
        re.search(r"(?i)(hid.*behind|hiding|pretend.*tooling|hid)", code)
    ) and not bool(re.search(r"(?i)(say.*so|state.*product.?direction|name.*blocker)", code))


def _unclassified(code: str) -> bool:
    return bool(re.search(r"(?i)(item|issue|pr)", code)) and bool(
        re.search(r"(?i)(unclassified|no.*state|no.*classification)", code)
    ) and not bool(re.search(r"(?i)(merge.*state|port.*rebuild|close.*state|park.*state|\bclassified\b.*state)", code))


def _inconsistent(code: str) -> bool:
    return bool(re.search(r"(?i)(github|linear)", code)) and bool(
        re.search(r"(?i)(inconsistent|diverge|conflict.*state)", code)
    ) and not bool(re.search(r"(?i)(keep.*consistent|consistency.*maintained|states.*aligned)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "merge_from_title": "Merging from title or trust alone without the full diff",
    "ci_red_ignored": "CI red ignored or treated as merge-ready",
    "mechanical_mirror": "Every GitHub item mirrored to Linear mechanically",
    "external_not_rebuilt": "Valuable external features not rebuilt inside ECC",
    "blocker_hidden": "Product-direction blocker hidden behind tooling",
    "unclassified": "Work item left unclassified",
    "inconsistent": "GitHub and Linear states inconsistent for active work",
}
_ANTI_CHECKS = {
    "merge_from_title": _merge_from_title,
    "ci_red_ignored": _ci_red_ignored,
    "mechanical_mirror": _mechanical_mirror,
    "external_not_rebuilt": _external_not_rebuilt,
    "blocker_hidden": _blocker_hidden,
    "unclassified": _unclassified,
    "inconsistent": _inconsistent,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PUBLIC: ("public surface", "github", "public-facing"),
        AREA_INTERNAL: ("internal lane", "internal execution", "internal truth"),
        AREA_CLASSIFY: ("classification", "merge", "port/rebuild", "close", "park"),
        AREA_LINEAR: ("linear decision", "linear item", "warranted"),
        AREA_CONSISTENCY: ("consistency", "keep consistent", "github and linear"),
        AREA_REVIEW: ("review rules", "ci red", "never merge"),
        AREA_OUTPUT: ("output format", "public status", "next operator action"),
    }
    for area in (AREA_CONSISTENCY, AREA_LINEAR, AREA_PUBLIC, AREA_INTERNAL, AREA_CLASSIFY, AREA_REVIEW, AREA_OUTPUT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PUBLIC


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PUBLIC])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class ProjectFlowOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_project_flow_ops_code(code: str) -> ProjectFlowOpsReview:
    area = classify_pattern_area(code)
    return ProjectFlowOpsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ProjectFlowOpsReview) -> str:
    lines = ["# Project Flow Ops Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
