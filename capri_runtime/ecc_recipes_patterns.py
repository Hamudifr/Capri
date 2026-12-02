"""ECC Recipes patterns core (S499).

Deterministic, stdlib-only model of ECC's `ecc-recipes` skill: mapping
a described workflow to the right ECC command group with run-order and
a stop condition, or browsing command-group recipe families read live
from the commands directory. Advisory only — never executes. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> recipe area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (executing recipes, stale table, no stop condition,
  wrong family, no catalog, no warning, no singleton map, run-order
  without rationale);
* ``EccRecipesReview`` / ``review_ecc_recipes_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_FAMILY", "AREA_ORDER", "AREA_STOP", "AREA_MATCH", "AREA_CATALOG",
    "AREA_ADVISOR", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "EccRecipesReview", "review_ecc_recipes_code", "format_review",
]

AREA_FAMILY = "family_classification"
AREA_ORDER = "run_order"
AREA_STOP = "stop_condition"
AREA_MATCH = "match_mode"
AREA_CATALOG = "catalog_mode"
AREA_ADVISOR = "advisory_boundary"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FAMILY: "Classify commands into families by prefix and singleton map",
    AREA_ORDER: "Run-order block for the matched family",
    AREA_STOP: "Explicit stop condition (max-runs, completion-signal, review-passes)",
    AREA_MATCH: "Match mode: map a workflow description to the best family",
    AREA_CATALOG: "Catalog mode: list every command-group recipe family",
    AREA_ADVISOR: "Advisory only — never execute the matched commands",
}

IDIOMS: Dict[str, str] = {
    AREA_FAMILY: "Group commands by prefix rule; map singletons by hand, live-read",
    AREA_ORDER: "Give the exact command sequence for the matched family",
    AREA_STOP: "Always state an explicit stop condition",
    AREA_MATCH: "Restate the workflow, pick the best 1-2 families with reasons",
    AREA_CATALOG: "Output the family table with member count, meaning, run-order",
    AREA_ADVISOR: "Print the plan; never run the matched commands",
}


def _executing_recipes(code: str) -> bool:
    return bool(re.search(r"(?i)(recipe|workflow|command.?group)", code)) and bool(
        re.search(r"(?i)(execute|run|run.*matched|launch)", code)
    ) and not bool(re.search(r"(?i)(advisory|never.*run|print)", code))


def _stale_table(code: str) -> bool:
    return bool(re.search(r"(?i)(family|prefix|table|command)", code)) and bool(
        re.search(r"(?i)(hardcode|hard.?coded|stale|frozen)", code)
    ) and not bool(re.search(r"(?i)(live.?read|derived|current)", code))


def _no_stop_condition(code: str) -> bool:
    return bool(re.search(r"(?i)(run.?order|recipe|command)", code)) and bool(
        re.search(r"(?i)(stop|complete|finish)", code)
    ) and not bool(re.search(r"(?i)(stop.?when|max.?runs|completion.?signal|review.?pass)", code))


def _wrong_family(code: str) -> bool:
    return bool(re.search(r"(?i)(family|command.?group|recipe)", code)) and bool(
        re.search(r"(?i)(wrong|mismatch|incorrect)", code)
    ) and not bool(re.search(r"(?i)(re-pick|correct|rematch)", code))


def _no_catalog(code: str) -> bool:
    return bool(re.search(r"(?i)(catalog|list|all.*families)", code)) and bool(
        re.search(r"(?i)(recipe|command)", code)
    ) and not bool(re.search(r"(?i)(table|member|family)", code))


def _no_warning(code: str) -> bool:
    return bool(re.search(r"(?i)(loop|autonomous|loop-start)", code)) and bool(
        re.search(r"(?i)(recipe|run.?order|command)", code)
    ) and not bool(re.search(r"(?i)(warning|backstop|max.?iteration|burn)", code))


def _no_singleton_map(code: str) -> bool:
    return bool(re.search(r"(?i)(singleton|singleton map)", code)) and bool(
        re.search(r"(?i)(missing|not.?mapped|ignored)", code)
    ) and not bool(re.search(r"(?i)(map|list|one-line)", code))


def _order_without_rationale(code: str) -> bool:
    return bool(re.search(r"(?i)(run.?order|command.?sequence)", code)) and bool(
        re.search(r"(?i)(no.?why|no.?reason|unjustified)", code)
    ) and not bool(re.search(r"(?i)(rationale|because|reason)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "executing_recipes": "Executing the matched commands instead of advisory output",
    "stale_table": "Hardcoded or stale family table",
    "no_stop_condition": "Run-order without an explicit stop condition",
    "wrong_family": "Matching a workflow to the wrong command family",
    "no_catalog": "Catalog mode without the family table",
    "no_warning": "Autonomous loop recipe without a burn warning/backstop",
    "no_singleton_map": "Commands missing from the singleton map",
    "order_without_rationale": "Run-order given without why it fits",
}
_ANTI_CHECKS = {
    "executing_recipes": _executing_recipes,
    "stale_table": _stale_table,
    "no_stop_condition": _no_stop_condition,
    "wrong_family": _wrong_family,
    "no_catalog": _no_catalog,
    "no_warning": _no_warning,
    "no_singleton_map": _no_singleton_map,
    "order_without_rationale": _order_without_rationale,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_FAMILY: ("family classification", "family", "prefix", "singleton map"),
        AREA_ORDER: ("run order", "run-order", "command sequence"),
        AREA_STOP: ("stop condition", "stop when", "completion signal"),
        AREA_MATCH: ("match mode", "match a workflow", "recipe match"),
        AREA_CATALOG: ("catalog mode", "catalog", "list all"),
        AREA_ADVISOR: ("advisory", "advisory only", "never executes"),
    }
    for area in (AREA_FAMILY, AREA_ORDER, AREA_STOP, AREA_MATCH, AREA_CATALOG, AREA_ADVISOR):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_FAMILY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_FAMILY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class EccRecipesReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ecc_recipes_code(code: str) -> EccRecipesReview:
    area = classify_pattern_area(code)
    return EccRecipesReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: EccRecipesReview) -> str:
    lines = ["# ECC Recipes Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
