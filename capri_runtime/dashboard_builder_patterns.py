"""Dashboard Builder patterns core (S527).

Deterministic, stdlib-only model of ECC's `dashboard-builder` skill:
building operator dashboards (overview, performance, resources) from
source data files — answering the operator's questions first, using
explicit data sources, explicit calculations, and self-describing
panels. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> builder area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (hardcoded numbers, missing source, magic numbers,
  raw code block, generic title, wrong period, stale data, no
  self-description);
* ``DashboardBuilderReview`` / ``review_dashboard_builder_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_QUESTION", "AREA_DATA", "AREA_PANEL", "AREA_CALC", "AREA_DESC", "AREA_FRESH",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DashboardBuilderReview", "review_dashboard_builder_code", "format_review",
]

AREA_QUESTION = "operator_questions"
AREA_DATA = "data_sources"
AREA_PANEL = "panel_layout"
AREA_CALC = "calculations"
AREA_DESC = "self_describing"
AREA_FRESH = "data_freshness"

PATTERN_AREAS: Dict[str, str] = {
    AREA_QUESTION: "Operator questions: derive each panel from a question, not a metric list",
    AREA_DATA: "Data sources: list the input files and required refresh per dashboard",
    AREA_PANEL: "Panel layout: one panel per related question, clearly titled",
    AREA_CALC: "Calculations: list every step, numerator, denominator, and period",
    AREA_DESC: "Self-describing: title, metric, dimension, period, source for every panel",
    AREA_FRESH: "Data freshness: state the age of the data and staleness handling",
}

IDIOMS: Dict[str, str] = {
    AREA_QUESTION: "Derive panels from operator questions, not from metric checklists",
    AREA_DATA: "State the input files and required refresh before writing any panel",
    AREA_PANEL: "One panel per related question with a clear title",
    AREA_CALC: "Show every calculation step with numerator, denominator, and period",
    AREA_DESC: "Make each panel self-describing",
    AREA_FRESH: "State data freshness and staleness handling",
}


def _hardcoded_numbers(code: str) -> bool:
    return bool(re.search(r"(?i)(dashboard|panel)", code)) and bool(
        re.search(r"(?i)(hardcode.*number|hardcode.*metric|literal.*value.*panel)", code)
    ) and not bool(re.search(r"(?i)(compute.*from.*data|from.*source)", code))


def _missing_source(code: str) -> bool:
    return bool(re.search(r"(?i)(panel|metric)", code)) and bool(
        re.search(r"(?i)(no.*source|missing.*source|source.*omitted)", code)
    ) and not bool(re.search(r"(?i)(source.*listed|source.*file)", code))


def _magic_numbers(code: str) -> bool:
    return bool(re.search(r"(?i)(calc|percent|rate)", code)) and bool(
        re.search(r"(?i)(magic.*number|unexplained.*value|arbitrary.*threshold)", code)
    ) and not bool(re.search(r"(?i)(derive.*value|stated.*threshold.*source)", code))


def _raw_code_block(code: str) -> bool:
    return bool(re.search(r"(?i)(dashboard|panel)", code)) and bool(
        re.search(r"(?i)(raw.*code.*block|script.*without.*prose|no.*prose)", code)
    ) and not bool(re.search(r"(?i)(prose.*description|self.?describing)", code))


def _generic_title(code: str) -> bool:
    return bool(re.search(r"(?i)(title|panel)", code)) and bool(
        re.search(r"(?i)(generic.*title|title.*without.*context|generic.*label)", code)
    ) and not bool(re.search(r"(?i)(clear.*title|descriptive.*title)", code))


def _wrong_period(code: str) -> bool:
    return bool(re.search(r"(?i)(period|window|week|month)", code)) and bool(
        re.search(r"(?i)(wrong.*period|ignore.*period|period.*mismatch)", code)
    ) and not bool(re.search(r"(?i)(state.*period|correct.*period)", code))


def _stale_data(code: str) -> bool:
    return bool(re.search(r"(?i)(freshness|data)", code)) and bool(
        re.search(r"(?i)(ignore.*stale|stale.*accepted|no.*freshness)", code)
    ) and not bool(re.search(r"(?i)(state.*freshness|staleness.*handled)", code))


def _no_self_description(code: str) -> bool:
    return bool(re.search(r"(?i)(panel|metric)", code)) and bool(
        re.search(r"(?i)(no.*self.?desc|missing.*dimension|no.*description)", code)
    ) and not bool(re.search(r"(?i)(self.?describing|dimension.*stated)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "hardcoded_numbers": "Hardcoding metric numbers instead of computing from data",
    "missing_source": "A panel with no listed data source",
    "magic_numbers": "Using magic numbers in calculations without derivation",
    "raw_code_block": "Emitting raw code blocks without prose descriptions",
    "generic_title": "Generic panel titles without context",
    "wrong_period": "Calculating over the wrong period or window",
    "stale_data": "Accepting stale data without freshness handling",
    "no_self_description": "Panels that are not self-describing",
}
_ANTI_CHECKS = {
    "hardcoded_numbers": _hardcoded_numbers,
    "missing_source": _missing_source,
    "magic_numbers": _magic_numbers,
    "raw_code_block": _raw_code_block,
    "generic_title": _generic_title,
    "wrong_period": _wrong_period,
    "stale_data": _stale_data,
    "no_self_description": _no_self_description,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_QUESTION: ("operator questions", "questions", "answer the operator"),
        AREA_DATA: ("data sources", "input files", "refresh"),
        AREA_PANEL: ("panel layout", "panels", "panel"),
        AREA_CALC: ("calculations", "calculation", "numerator", "denominator"),
        AREA_DESC: ("self describing", "self-describing", "dimension"),
        AREA_FRESH: ("data freshness", "freshness", "staleness"),
    }
    for area in (AREA_QUESTION, AREA_DATA, AREA_PANEL, AREA_CALC, AREA_DESC, AREA_FRESH):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_QUESTION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_QUESTION])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class DashboardBuilderReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_dashboard_builder_code(code: str) -> DashboardBuilderReview:
    area = classify_pattern_area(code)
    return DashboardBuilderReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DashboardBuilderReview) -> str:
    lines = ["# Dashboard Builder Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
