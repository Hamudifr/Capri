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
]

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
