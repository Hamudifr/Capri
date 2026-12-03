"""Plankton Code Quality patterns core (S537).

Deterministic, stdlib-only model of ECC's `plankton-code-quality`
skill: a write-time lint/format hook that enforces repository code
quality with a three-phase model — Phase 1 reject unformatted code
before writing, Phase 2 run lint after writing, Phase 3 run lint on
the whole project, with a model-routing table (Haiku for fast checks,
Sonnet for refactoring) and an oxlint complexity ratchet. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> quality area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (write first format later, skip lint, no phase 3,
  no model routing, no ratchet, blanket suppression, unmeasured
  ceiling, broad scope without ratchet),
* ``PlanktonCodeQualityReview`` / ``review_plankton_code_quality_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PHASE1", "AREA_PHASE2", "AREA_PHASE3", "AREA_ROUTING", "AREA_RATCHET", "AREA_CONFIG",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PlanktonCodeQualityReview", "review_plankton_code_quality_code", "format_review",
]

AREA_PHASE1 = "phase_1_pre_write"
AREA_PHASE2 = "phase_2_post_write"
AREA_PHASE3 = "phase_3_full_lint"
AREA_ROUTING = "model_routing"
AREA_RATCHET = "complexity_ratchet"
AREA_CONFIG = "config"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PHASE1: "Phase 1: reject unformatted code before writing; never write then format",
    AREA_PHASE2: "Phase 2: run the project linter after each write",
    AREA_PHASE3: "Phase 3: run lint over the whole project at the end of the work",
    AREA_ROUTING: "Model routing: fast checks route to Haiku, refactoring to Sonnet",
    AREA_RATCHET: "Complexity ratchet: enforce a measured ceiling, never grandfather or blanket-suppress",
    AREA_CONFIG: "Config: one lint configuration per project, no duplicate config files",
}

IDIOMS: Dict[str, str] = {
    AREA_PHASE1: "Reject unformatted code before writing, never write then format",
    AREA_PHASE2: "Run the project linter after each write",
    AREA_PHASE3: "Run lint over the whole project at the end of the work",
    AREA_ROUTING: "Route fast checks to Haiku and refactoring to Sonnet",
    AREA_RATCHET: "Enforce a measured complexity ceiling; never grandfather or blanket-suppress",
    AREA_CONFIG: "Keep a single lint configuration per project",
}


def _write_first_format_later(code: str) -> bool:
    return bool(re.search(r"(?i)(write|format)", code)) and bool(
        re.search(r"(?i)(write.*first.*format.*later|format.*after.*write.*always)", code)
    ) and not bool(re.search(r"(?i)(reject.*unformatted|format.*before.*write)", code))


def _skip_lint(code: str) -> bool:
    return bool(re.search(r"(?i)(lint|hook)", code)) and bool(
        re.search(r"(?i)(skip.*lint|no.*lint.*run|lint.*omitted)", code)
    ) and not bool(re.search(r"(?i)(run.*lint.*each|lint.*runs?.*(now|each|before)|lint.*executed)", code))


def _no_phase3(code: str) -> bool:
    return bool(re.search(r"(?i)(phase|lint)", code)) and bool(
        re.search(r"(?i)(no.*phase.*3|skip.*full.*lint|phase.*3.*omitted)", code)
    ) and not bool(re.search(r"(?i)(phase.*3.*run|phase.*3.*completed|full.*lint.*run)", code))


def _no_model_routing(code: str) -> bool:
    return bool(re.search(r"(?i)(model|routing)", code)) and bool(
        re.search(r"(?i)(no.*model.*routing|model.*routing.*omitted|routing.*skip)", code)
    ) and not bool(re.search(r"(?i)(model.*routing.*applied|route.*haiku.*sonnet|model.*routing.*configured)", code))


def _no_ratchet(code: str) -> bool:
    return bool(re.search(r"(?i)(ratchet|ceiling|complexity)", code)) and bool(
        re.search(r"(?i)(no.*ratchet|ratchet.*omitted|ceiling.*not.*enforced)", code)
    ) and not bool(re.search(r"(?i)(ratchet.*ceiling.*set|measured.*ceiling.*applied|ratchet.*ceiling.*configured)", code))


def _blanket_suppression(code: str) -> bool:
    return bool(re.search(r"(?i)(suppress|disable)", code)) and bool(
        re.search(r"(?i)(blanket.*suppress|suppress.*all|disable.*everywhere)", code)
    ) and not bool(re.search(r"(?i)(fix.*or.*leave|no.*blanket)", code))


def _unmeasured_ceiling(code: str) -> bool:
    return bool(re.search(r"(?i)(ceiling|threshold)", code)) and bool(
        re.search(r"(?i)(unmeasured.*ceiling|ceiling.*without.*measure|arbitrary.*ceiling)", code)
    ) and not bool(re.search(r"(?i)(ceiling.*measured.*first|measure.*the.*ceiling|ceiling.*from.*measurement)", code))


def _broad_no_ratchet(code: str) -> bool:
    return bool(re.search(r"(?i)(scope|project)", code)) and bool(
        re.search(r"(?i)(broad.*scope.*no.*ratchet|scope.*without.*ceiling)", code)
    ) and not bool(re.search(r"(?i)(ratchet.*applied.*to.*scope|ceiling.*applied.*to.*scope)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "write_first_format_later": "Writing code first and formatting later instead of rejecting unformatted code",
    "skip_lint": "Skipping the lint run after a write",
    "no_phase3": "Missing the phase-3 full-project lint",
    "no_model_routing": "No model routing for fast checks and refactoring",
    "no_ratchet": "No complexity ratchet or ceiling enforcement",
    "blanket_suppression": "Blanket suppression of lint violations",
    "unmeasured_ceiling": "Setting a complexity ceiling without measuring the codebase",
    "broad_no_ratchet": "Applying lint broadly without a ratchet ceiling",
}
_ANTI_CHECKS = {
    "write_first_format_later": _write_first_format_later,
    "skip_lint": _skip_lint,
    "no_phase3": _no_phase3,
    "no_model_routing": _no_model_routing,
    "no_ratchet": _no_ratchet,
    "blanket_suppression": _blanket_suppression,
    "unmeasured_ceiling": _unmeasured_ceiling,
    "broad_no_ratchet": _broad_no_ratchet,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PHASE1: ("phase 1", "pre-write", "reject unformatted", "before writing"),
        AREA_PHASE2: ("phase 2", "post-write", "after each write", "after write"),
        AREA_PHASE3: ("phase 3", "full lint", "whole project", "full-project"),
        AREA_ROUTING: ("model routing", "haiku", "sonnet", "fast checks"),
        AREA_RATCHET: ("complexity ratchet", "ratchet", "ceiling", "complexity"),
        AREA_CONFIG: ("config", "configuration", "config file"),
    }
    for area in (AREA_PHASE1, AREA_PHASE2, AREA_PHASE3, AREA_ROUTING, AREA_RATCHET, AREA_CONFIG):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PHASE1


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PHASE1])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class PlanktonCodeQualityReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_plankton_code_quality_code(code: str) -> PlanktonCodeQualityReview:
    area = classify_pattern_area(code)
    return PlanktonCodeQualityReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: PlanktonCodeQualityReview) -> str:
    lines = ["# Plankton Code Quality Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
