"""Competitive Report Structure patterns core (S575).

Deterministic, stdlib-only model of ECC's
`competitive-report-structure` skill: assembling scored competitor
profile cards into a decision-grade competitive report — landscape map,
competitor tiers, benchmarking matrix, white-space analysis, strategic
recommendations, and team alignment trigger questions. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> report area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no executive summary, blended total column, single
  map missing, balance unchecked, white-space asserted, no
  methodology appendix);
* ``CompetitiveReportStructureReview`` /
  ``review_competitive_report_structure_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SUMMARY", "AREA_MAP", "AREA_TIERS", "AREA_MATRIX", "AREA_WHITESPACE", "AREA_METHOD",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CompetitiveReportStructureReview", "review_competitive_report_structure_code", "format_review",
"competitive_report_structure_patterns_executive_summary_decision", "competitive_report_structure_patterns_landscape_map_decision", "competitive_report_structure_patterns_competitor_tiers_decision", "competitive_report_structure_patterns_benchmarking_matrix_decision", "competitive_report_structure_patterns_whitespace_threats_decision", "competitive_report_structure_patterns_methodology_appendix_decision", "competitive_report_structure_patterns_anti_no_executive_summary_decision", "competitive_report_structure_patterns_anti_blended_total_column_decision", "competitive_report_structure_patterns_anti_single_map_missing_decision", "competitive_report_structure_patterns_anti_balance_unchecked_decision", "competitive_report_structure_patterns_anti_whitespace_asserted_decision", "competitive_report_structure_patterns_anti_no_methodology_decision", ]

AREA_SUMMARY = "executive_summary"
AREA_MAP = "landscape_map"
AREA_TIERS = "competitor_tiers"
AREA_MATRIX = "benchmarking_matrix"
AREA_WHITESPACE = "whitespace_threats"
AREA_METHOD = "methodology_appendix"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SUMMARY: "Executive summary: 3-5 decision-first takeaways with the top moves",
    AREA_MAP: "Landscape map: multi-axis 2x2 and the client tension plot as headline map",
    AREA_TIERS: "Competitor tiers: Direct / Adjacent / Aspirational paragraphs per tier",
    AREA_MATRIX: "Benchmarking matrix: competitors x dimensions with heatmap, no blended total",
    AREA_WHITESPACE: "White-space & threats: argued white-space and honest threat assessment",
    AREA_METHOD: "Methodology appendix: dimensions, weights, sources, asserted vs proven",
}

IDIOMS: Dict[str, str] = {
    AREA_SUMMARY: "Write the executive summary decision-first, not as methodology",
    AREA_MAP: "Lead with the multi-axis maps that carry the argument",
    AREA_TIERS: "Organize tiers with a short paragraph explaining relevance",
    AREA_MATRIX: "Present dimensions separately with a heatmap, never a blended total",
    AREA_WHITESPACE: "Argue white-space from the maps and matrix, and be honest about threats",
    AREA_METHOD: "Carry sources, rubrics, and verification notes in the appendix",
}


def _no_executive_summary(code: str) -> bool:
    return bool(re.search(r"(?i)(summary|report|executive)", code)) and bool(
        re.search(r"(?i)(no.*executive.*summary|summary.*omitted|executive.*summary.*missing)", code)
    ) and not bool(re.search(r"(?i)(executive.*summary.*included|summary.*written)", code))


def _blended_total_column(code: str) -> bool:
    return bool(re.search(r"(?i)(matrix|total|column)", code)) and bool(
        re.search(r"(?i)(blended.*total.*column|total.*column.*added|blended.*score.*column)", code)
    ) and not bool(re.search(r"(?i)(dimensions.*separate|no.*blended.*total)", code))


def _single_map_missing(code: str) -> bool:
    return bool(re.search(r"(?i)(map|landscape|2x2)", code)) and bool(
        re.search(r"(?i)(no.*map.*landscape|map.*omitted|landscape.*map.*missing)", code)
    ) and not bool(re.search(r"(?i)(multi.?axis.*map|2x2.*map.*included|tension.*plot)", code))


def _balance_unchecked(code: str) -> bool:
    return bool(re.search(r"(?i)(balance|recommendation|brand)", code)) and bool(
        re.search(r"(?i)(balance.*unchecked|recommendation.*no.*balance.*check|brand.*balance.*ignored)", code)
    ) and not bool(re.search(r"(?i)(balance.*checked.*and.*confirmed|recommendation.*balance.*checked.*ok)", code))


def _whitespace_asserted(code: str) -> bool:
    return bool(re.search(r"(?i)(white.?space|position|own)", code)) and bool(
        re.search(r"(?i)(white.?space.*asserted|white.?space.*not.*argued|position.*asserted.*no.*evidence)", code)
    ) and not bool(re.search(r"(?i)(white.?space.*argued|quadrant.*confirmed)", code))


def _no_methodology(code: str) -> bool:
    return bool(re.search(r"(?i)(methodology|appendix|sources|auditable)", code)) and bool(
        re.search(r"(?i)(no.*methodology.*appendix|sources.*omitted|report.*not.*auditable)", code)
    ) and not bool(re.search(r"(?i)(methodology.*appendix|sources.*included)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_executive_summary": "Omitting the decision-first executive summary",
    "blended_total_column": "Adding a blended total column instead of separate dimensions",
    "single_map_missing": "Omitting the multi-axis landscape map",
    "balance_unchecked": "Issuing recommendations without checking the brand balance",
    "whitespace_asserted": "Asserting white-space without arguing it from maps and matrix",
    "no_methodology": "Omitting the methodology appendix that makes the report auditable",
}
_ANTI_CHECKS = {
    "no_executive_summary": _no_executive_summary,
    "blended_total_column": _blended_total_column,
    "single_map_missing": _single_map_missing,
    "balance_unchecked": _balance_unchecked,
    "whitespace_asserted": _whitespace_asserted,
    "no_methodology": _no_methodology,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SUMMARY: ("summary", "executive", "takeaways"),
        AREA_MAP: ("landscape", "2x2", "tension plot"),
        AREA_TIERS: ("tier", "tiers", "direct", "adjacent", "aspirational"),
        AREA_MATRIX: ("matrix", "benchmark", "heatmap", "dimensions"),
        AREA_WHITESPACE: ("white.?space", "threats", "quadrant", "moat"),
        AREA_METHOD: ("methodology", "appendix", "sources", "rubric", "auditable"),
    }
    for area in (AREA_SUMMARY, AREA_MAP, AREA_TIERS, AREA_MATRIX, AREA_WHITESPACE, AREA_METHOD):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SUMMARY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SUMMARY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def competitive_report_structure_patterns_executive_summary_decision(ok: bool) -> dict:
    """Decide the executive_summary decision.

    Grounded in the competitive_report_structure_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"executive_summary": bool, "reason": str}``.
    """
    if ok:
        return {"executive_summary": True, "reason": "Write the executive summary decision-first, not as methodology"}
    return {"executive_summary": False, "reason": "the executive_summary idiom is not satisfied"}
def competitive_report_structure_patterns_landscape_map_decision(ok: bool) -> dict:
    """Decide the landscape_map decision.

    Grounded in the competitive_report_structure_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"landscape_map": bool, "reason": str}``.
    """
    if ok:
        return {"landscape_map": True, "reason": "Lead with the multi-axis maps that carry the argument"}
    return {"landscape_map": False, "reason": "the landscape_map idiom is not satisfied"}
def competitive_report_structure_patterns_competitor_tiers_decision(ok: bool) -> dict:
    """Decide the competitor_tiers decision.

    Grounded in the competitive_report_structure_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"competitor_tiers": bool, "reason": str}``.
    """
    if ok:
        return {"competitor_tiers": True, "reason": "Organize tiers with a short paragraph explaining relevance"}
    return {"competitor_tiers": False, "reason": "the competitor_tiers idiom is not satisfied"}
def competitive_report_structure_patterns_benchmarking_matrix_decision(ok: bool) -> dict:
    """Decide the benchmarking_matrix decision.

    Grounded in the competitive_report_structure_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"benchmarking_matrix": bool, "reason": str}``.
    """
    if ok:
        return {"benchmarking_matrix": True, "reason": "Present dimensions separately with a heatmap, never a blended total"}
    return {"benchmarking_matrix": False, "reason": "the benchmarking_matrix idiom is not satisfied"}
def competitive_report_structure_patterns_whitespace_threats_decision(ok: bool) -> dict:
    """Decide the whitespace_threats decision.

    Grounded in the competitive_report_structure_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"whitespace_threats": bool, "reason": str}``.
    """
    if ok:
        return {"whitespace_threats": True, "reason": "Argue white-space from the maps and matrix, and be honest about threats"}
    return {"whitespace_threats": False, "reason": "the whitespace_threats idiom is not satisfied"}
def competitive_report_structure_patterns_methodology_appendix_decision(ok: bool) -> dict:
    """Decide the methodology_appendix decision.

    Grounded in the competitive_report_structure_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"methodology_appendix": bool, "reason": str}``.
    """
    if ok:
        return {"methodology_appendix": True, "reason": "Carry sources, rubrics, and verification notes in the appendix"}
    return {"methodology_appendix": False, "reason": "the methodology_appendix idiom is not satisfied"}
def competitive_report_structure_patterns_anti_no_executive_summary_decision(clean: bool) -> dict:
    """Decide the competitive_report_structure_patterns anti-no_executive_summary decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting the decision-first executive summary"}
    return {"clean": False, "reason": "anti-pattern present: Omitting the decision-first executive summary"}
def competitive_report_structure_patterns_anti_blended_total_column_decision(clean: bool) -> dict:
    """Decide the competitive_report_structure_patterns anti-blended_total_column decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Adding a blended total column instead of separate dimensions"}
    return {"clean": False, "reason": "anti-pattern present: Adding a blended total column instead of separate dimensions"}
def competitive_report_structure_patterns_anti_single_map_missing_decision(clean: bool) -> dict:
    """Decide the competitive_report_structure_patterns anti-single_map_missing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting the multi-axis landscape map"}
    return {"clean": False, "reason": "anti-pattern present: Omitting the multi-axis landscape map"}
def competitive_report_structure_patterns_anti_balance_unchecked_decision(clean: bool) -> dict:
    """Decide the competitive_report_structure_patterns anti-balance_unchecked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Issuing recommendations without checking the brand balance"}
    return {"clean": False, "reason": "anti-pattern present: Issuing recommendations without checking the brand balance"}
def competitive_report_structure_patterns_anti_whitespace_asserted_decision(clean: bool) -> dict:
    """Decide the competitive_report_structure_patterns anti-whitespace_asserted decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Asserting white-space without arguing it from maps and matrix"}
    return {"clean": False, "reason": "anti-pattern present: Asserting white-space without arguing it from maps and matrix"}
def competitive_report_structure_patterns_anti_no_methodology_decision(clean: bool) -> dict:
    """Decide the competitive_report_structure_patterns anti-no_methodology decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting the methodology appendix that makes the report auditable"}
    return {"clean": False, "reason": "anti-pattern present: Omitting the methodology appendix that makes the report auditable"}


@dataclass(frozen=True)
class CompetitiveReportStructureReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_competitive_report_structure_code(code: str) -> CompetitiveReportStructureReview:
    area = classify_pattern_area(code)
    return CompetitiveReportStructureReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CompetitiveReportStructureReview) -> str:
    lines = ["# Competitive Report Structure Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
