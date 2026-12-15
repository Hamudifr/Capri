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
"dashboard_builder_patterns_operator_questions_decision", "dashboard_builder_patterns_data_sources_decision", "dashboard_builder_patterns_panel_layout_decision", "dashboard_builder_patterns_calculations_decision", "dashboard_builder_patterns_self_describing_decision", "dashboard_builder_patterns_data_freshness_decision", "dashboard_builder_patterns_anti_hardcoded_numbers_decision", "dashboard_builder_patterns_anti_missing_source_decision", "dashboard_builder_patterns_anti_magic_numbers_decision", "dashboard_builder_patterns_anti_raw_code_block_decision", "dashboard_builder_patterns_anti_generic_title_decision", "dashboard_builder_patterns_anti_wrong_period_decision", "dashboard_builder_patterns_anti_stale_data_decision", "dashboard_builder_patterns_anti_no_self_description_decision", ]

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


def dashboard_builder_patterns_operator_questions_decision(ok: bool) -> dict:
    """Decide the operator_questions decision.

    Grounded in the dashboard_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"operator_questions": bool, "reason": str}``.
    """
    if ok:
        return {"operator_questions": True, "reason": "Derive panels from operator questions, not from metric checklists"}
    return {"operator_questions": False, "reason": "the operator_questions idiom is not satisfied"}
def dashboard_builder_patterns_data_sources_decision(ok: bool) -> dict:
    """Decide the data_sources decision.

    Grounded in the dashboard_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_sources": bool, "reason": str}``.
    """
    if ok:
        return {"data_sources": True, "reason": "State the input files and required refresh before writing any panel"}
    return {"data_sources": False, "reason": "the data_sources idiom is not satisfied"}
def dashboard_builder_patterns_panel_layout_decision(ok: bool) -> dict:
    """Decide the panel_layout decision.

    Grounded in the dashboard_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"panel_layout": bool, "reason": str}``.
    """
    if ok:
        return {"panel_layout": True, "reason": "One panel per related question with a clear title"}
    return {"panel_layout": False, "reason": "the panel_layout idiom is not satisfied"}
def dashboard_builder_patterns_calculations_decision(ok: bool) -> dict:
    """Decide the calculations decision.

    Grounded in the dashboard_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"calculations": bool, "reason": str}``.
    """
    if ok:
        return {"calculations": True, "reason": "Show every calculation step with numerator, denominator, and period"}
    return {"calculations": False, "reason": "the calculations idiom is not satisfied"}
def dashboard_builder_patterns_self_describing_decision(ok: bool) -> dict:
    """Decide the self_describing decision.

    Grounded in the dashboard_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"self_describing": bool, "reason": str}``.
    """
    if ok:
        return {"self_describing": True, "reason": "Make each panel self-describing"}
    return {"self_describing": False, "reason": "the self_describing idiom is not satisfied"}
def dashboard_builder_patterns_data_freshness_decision(ok: bool) -> dict:
    """Decide the data_freshness decision.

    Grounded in the dashboard_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_freshness": bool, "reason": str}``.
    """
    if ok:
        return {"data_freshness": True, "reason": "State data freshness and staleness handling"}
    return {"data_freshness": False, "reason": "the data_freshness idiom is not satisfied"}
def dashboard_builder_patterns_anti_hardcoded_numbers_decision(clean: bool) -> dict:
    """Decide the dashboard_builder_patterns anti-hardcoded_numbers decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hardcoding metric numbers instead of computing from data"}
    return {"clean": False, "reason": "anti-pattern present: Hardcoding metric numbers instead of computing from data"}
def dashboard_builder_patterns_anti_missing_source_decision(clean: bool) -> dict:
    """Decide the dashboard_builder_patterns anti-missing_source decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A panel with no listed data source"}
    return {"clean": False, "reason": "anti-pattern present: A panel with no listed data source"}
def dashboard_builder_patterns_anti_magic_numbers_decision(clean: bool) -> dict:
    """Decide the dashboard_builder_patterns anti-magic_numbers decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using magic numbers in calculations without derivation"}
    return {"clean": False, "reason": "anti-pattern present: Using magic numbers in calculations without derivation"}
def dashboard_builder_patterns_anti_raw_code_block_decision(clean: bool) -> dict:
    """Decide the dashboard_builder_patterns anti-raw_code_block decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Emitting raw code blocks without prose descriptions"}
    return {"clean": False, "reason": "anti-pattern present: Emitting raw code blocks without prose descriptions"}
def dashboard_builder_patterns_anti_generic_title_decision(clean: bool) -> dict:
    """Decide the dashboard_builder_patterns anti-generic_title decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Generic panel titles without context"}
    return {"clean": False, "reason": "anti-pattern present: Generic panel titles without context"}
def dashboard_builder_patterns_anti_wrong_period_decision(clean: bool) -> dict:
    """Decide the dashboard_builder_patterns anti-wrong_period decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Calculating over the wrong period or window"}
    return {"clean": False, "reason": "anti-pattern present: Calculating over the wrong period or window"}
def dashboard_builder_patterns_anti_stale_data_decision(clean: bool) -> dict:
    """Decide the dashboard_builder_patterns anti-stale_data decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Accepting stale data without freshness handling"}
    return {"clean": False, "reason": "anti-pattern present: Accepting stale data without freshness handling"}
def dashboard_builder_patterns_anti_no_self_description_decision(clean: bool) -> dict:
    """Decide the dashboard_builder_patterns anti-no_self_description decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Panels that are not self-describing"}
    return {"clean": False, "reason": "anti-pattern present: Panels that are not self-describing"}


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
