"""Workspace Surface Audit patterns core (S752).

Deterministic, stdlib-only model of ECC's `workspace-surface-audit` skill: Read-only workspace surface audit that inventories the available surface, benchmarks against official and installed tools, and recommends ECC-native skills, hooks, agents, and MCP servers The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (inventory_missing, name_only_benchmark, gap_unclassified, wrong_shape, unordered_output, invented_connector);
* ``WorkspaceSurfaceAuditReview`` / ``review_workspace_surface_audit_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_INVENTORY", "AREA_BENCHMARK", "AREA_GAPS", "AREA_RECOMMEND", "AREA_OUTPUT", "AREA_RULES",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "WorkspaceSurfaceAuditReview", "review_workspace_surface_audit_code", "format_review",
"workspace_surface_audit_patterns_surface_inventory_decision", "workspace_surface_audit_patterns_surface_benchmark_decision", "workspace_surface_audit_patterns_gap_analysis_decision", "workspace_surface_audit_patterns_ecc_recommendation_decision", "workspace_surface_audit_patterns_output_format_decision", "workspace_surface_audit_patterns_recommendation_rules_decision", "workspace_surface_audit_patterns_anti_inventory_missing_decision", "workspace_surface_audit_patterns_anti_name_only_benchmark_decision", "workspace_surface_audit_patterns_anti_gap_unclassified_decision", "workspace_surface_audit_patterns_anti_wrong_shape_decision", "workspace_surface_audit_patterns_anti_unordered_output_decision", "workspace_surface_audit_patterns_anti_invented_connector_decision", ]

AREA_INVENTORY = "surface_inventory"
AREA_BENCHMARK = "surface_benchmark"
AREA_GAPS = "gap_analysis"
AREA_RECOMMEND = "ecc_recommendation"
AREA_OUTPUT = "output_format"
AREA_RULES = "recommendation_rules"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INVENTORY: 'Surface inventory: active harness targets, plugins, MCP, LSP, and env-backed services',
    AREA_BENCHMARK: 'Surface benchmark: comparison against official and locally installed surfaces',
    AREA_GAPS: 'Gap analysis: parity, primitive-only, and missing-workflow classification',
    AREA_RECOMMEND: 'ECC recommendation: the ECC-native shape per gap type',
    AREA_OUTPUT: 'Output format: the five-section audit report with top next moves',
    AREA_RULES: 'Recommendation rules: value-first suggestions and wrapper-over-new rules',
}

IDIOMS: Dict[str, str] = {
    AREA_INVENTORY: 'Inventory every surface: harness targets, plugins, MCP, LSP, and env services',
    AREA_BENCHMARK: 'Benchmark the workspace against official and installed surfaces',
    AREA_GAPS: 'Classify each gap as parity, primitive-only, or missing workflow',
    AREA_RECOMMEND: 'Recommend the ECC-native shape for each gap type',
    AREA_OUTPUT: 'Return the five audit sections with the top next moves ordered by impact',
    AREA_RULES: 'Recommend at most a couple of highest-value ideas per category',
}

ANTI_PATTERNS: Dict[str, str] = {
    'inventory_missing': 'Audit with no surface inventory',
    'name_only_benchmark': 'Benchmark listing names only',
    'gap_unclassified': 'Gaps left unclassified',
    'wrong_shape': 'Recommendation of the wrong ECC shape',
    'unordered_output': 'Audit report without prioritized next moves',
    'invented_connector': 'Company-specific connector recommended',
}

def _check_inventory_missing(code: str) -> bool:
    if not re.search(r"audit run without inventorying the harness targets and tools", code, re.IGNORECASE):
        return False
    return not re.search(r"audit inventorying harness targets, plugins, MCP, and LSP first", code, re.IGNORECASE)

def _check_name_only_benchmark(code: str) -> bool:
    if not re.search(r"benchmark that lists surface names without answering what they do", code, re.IGNORECASE):
        return False
    return not re.search(r"benchmark that answers what each surface does and its parity", code, re.IGNORECASE)

def _check_gap_unclassified(code: str) -> bool:
    if not re.search(r"gaps listed without a parity, primitive, or missing classification", code, re.IGNORECASE):
        return False
    return not re.search(r"each gap classified as parity, primitive-only, or missing", code, re.IGNORECASE)

def _check_wrong_shape(code: str) -> bool:
    if not re.search(r"recommendation that ignores the preferred ECC shape for the gap", code, re.IGNORECASE):
        return False
    return not re.search(r"recommendation matched to the preferred ECC shape for the gap", code, re.IGNORECASE)

def _check_unordered_output(code: str) -> bool:
    if not re.search(r"audit report with no prioritized top next moves", code, re.IGNORECASE):
        return False
    return not re.search(r"audit report with top next moves ordered by impact", code, re.IGNORECASE)

def _check_invented_connector(code: str) -> bool:
    if not re.search(r"company-specific connector recommended without availability", code, re.IGNORECASE):
        return False
    return not re.search(r"connector recommended only when genuinely available or useful", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'inventory_missing': _check_inventory_missing,
    'name_only_benchmark': _check_name_only_benchmark,
    'gap_unclassified': _check_gap_unclassified,
    'wrong_shape': _check_wrong_shape,
    'unordered_output': _check_unordered_output,
    'invented_connector': _check_invented_connector
}

_CLASSIFY_SIGNALS = {
    AREA_INVENTORY: ['surface inventory', 'harness targets', 'mcp and lsp'],
    AREA_BENCHMARK: ['surface benchmark', 'official surfaces', 'installed surfaces'],
    AREA_GAPS: ['gap analysis', 'parity classification', 'missing workflow'],
    AREA_RECOMMEND: ['ecc recommendation', 'ecc-native shape', 'gap type'],
    AREA_OUTPUT: ['output format', 'five-section report', 'next moves'],
    AREA_RULES: ['recommendation rules', 'highest-value ideas', 'wrapper-over-new'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_INVENTORY, AREA_BENCHMARK, AREA_GAPS, AREA_RECOMMEND, AREA_OUTPUT, AREA_RULES):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_INVENTORY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INVENTORY])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def workspace_surface_audit_patterns_surface_inventory_decision(ok: bool) -> dict:
    """Decide the surface_inventory decision.

    Grounded in the workspace_surface_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"surface_inventory": bool, "reason": str}``.
    """
    if ok:
        return {"surface_inventory": True, "reason": "Inventory every surface: harness targets, plugins, MCP, LSP, and env services"}
    return {"surface_inventory": False, "reason": "the surface_inventory idiom is not satisfied"}
def workspace_surface_audit_patterns_surface_benchmark_decision(ok: bool) -> dict:
    """Decide the surface_benchmark decision.

    Grounded in the workspace_surface_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"surface_benchmark": bool, "reason": str}``.
    """
    if ok:
        return {"surface_benchmark": True, "reason": "Benchmark the workspace against official and installed surfaces"}
    return {"surface_benchmark": False, "reason": "the surface_benchmark idiom is not satisfied"}
def workspace_surface_audit_patterns_gap_analysis_decision(ok: bool) -> dict:
    """Decide the gap_analysis decision.

    Grounded in the workspace_surface_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"gap_analysis": bool, "reason": str}``.
    """
    if ok:
        return {"gap_analysis": True, "reason": "Classify each gap as parity, primitive-only, or missing workflow"}
    return {"gap_analysis": False, "reason": "the gap_analysis idiom is not satisfied"}
def workspace_surface_audit_patterns_ecc_recommendation_decision(ok: bool) -> dict:
    """Decide the ecc_recommendation decision.

    Grounded in the workspace_surface_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ecc_recommendation": bool, "reason": str}``.
    """
    if ok:
        return {"ecc_recommendation": True, "reason": "Recommend the ECC-native shape for each gap type"}
    return {"ecc_recommendation": False, "reason": "the ecc_recommendation idiom is not satisfied"}
def workspace_surface_audit_patterns_output_format_decision(ok: bool) -> dict:
    """Decide the output_format decision.

    Grounded in the workspace_surface_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"output_format": bool, "reason": str}``.
    """
    if ok:
        return {"output_format": True, "reason": "Return the five audit sections with the top next moves ordered by impact"}
    return {"output_format": False, "reason": "the output_format idiom is not satisfied"}
def workspace_surface_audit_patterns_recommendation_rules_decision(ok: bool) -> dict:
    """Decide the recommendation_rules decision.

    Grounded in the workspace_surface_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"recommendation_rules": bool, "reason": str}``.
    """
    if ok:
        return {"recommendation_rules": True, "reason": "Recommend at most a couple of highest-value ideas per category"}
    return {"recommendation_rules": False, "reason": "the recommendation_rules idiom is not satisfied"}
def workspace_surface_audit_patterns_anti_inventory_missing_decision(clean: bool) -> dict:
    """Decide the workspace_surface_audit_patterns anti-inventory_missing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Audit with no surface inventory"}
    return {"clean": False, "reason": "anti-pattern present: Audit with no surface inventory"}
def workspace_surface_audit_patterns_anti_name_only_benchmark_decision(clean: bool) -> dict:
    """Decide the workspace_surface_audit_patterns anti-name_only_benchmark decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Benchmark listing names only"}
    return {"clean": False, "reason": "anti-pattern present: Benchmark listing names only"}
def workspace_surface_audit_patterns_anti_gap_unclassified_decision(clean: bool) -> dict:
    """Decide the workspace_surface_audit_patterns anti-gap_unclassified decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Gaps left unclassified"}
    return {"clean": False, "reason": "anti-pattern present: Gaps left unclassified"}
def workspace_surface_audit_patterns_anti_wrong_shape_decision(clean: bool) -> dict:
    """Decide the workspace_surface_audit_patterns anti-wrong_shape decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Recommendation of the wrong ECC shape"}
    return {"clean": False, "reason": "anti-pattern present: Recommendation of the wrong ECC shape"}
def workspace_surface_audit_patterns_anti_unordered_output_decision(clean: bool) -> dict:
    """Decide the workspace_surface_audit_patterns anti-unordered_output decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Audit report without prioritized next moves"}
    return {"clean": False, "reason": "anti-pattern present: Audit report without prioritized next moves"}
def workspace_surface_audit_patterns_anti_invented_connector_decision(clean: bool) -> dict:
    """Decide the workspace_surface_audit_patterns anti-invented_connector decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Company-specific connector recommended"}
    return {"clean": False, "reason": "anti-pattern present: Company-specific connector recommended"}


@dataclass(frozen=True)
class WorkspaceSurfaceAuditReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_workspace_surface_audit_code(code: str) -> WorkspaceSurfaceAuditReview:
    area = classify_pattern_area(code)
    return WorkspaceSurfaceAuditReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: WorkspaceSurfaceAuditReview) -> str:
    lines = ["# Workspace Surface Audit Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
