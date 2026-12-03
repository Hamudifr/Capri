"""ECC Tools Cost Audit patterns core (S526).

Deterministic, stdlib-only model of ECC's `ecc-tools-cost-audit`
skill: tracing webhook input through hook -> queue -> worker (or CLI
invocation) -> billed request, finding expensive tool calls, applying
fix priority, and giving the operator the cheapest accurate fix. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> audit area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (blind invocation, skip tracing, cost-only fix,
  ignore duplicate, bypass queue, omit root cause, wrong priority,
  ignore degradation),
* ``EccToolsCostAuditReview`` / ``review_ecc_tools_cost_audit_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TRACE", "AREA_INPUT", "AREA_WIDTH", "AREA_FIX", "AREA_DUP", "AREA_PRIORITY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "EccToolsCostAuditReview", "review_ecc_tools_cost_audit_code", "format_review",
]

AREA_TRACE = "full_path_trace"
AREA_INPUT = "input_minimisation"
AREA_WIDTH = "request_width"
AREA_FIX = "fix_selection"
AREA_DUP = "duplicate_handling"
AREA_PRIORITY = "fix_priority"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TRACE: "Full path trace: webhook -> hook -> queue -> worker -> billed request",
    AREA_INPUT: "Input minimisation: drop keys and fields not needed by the request",
    AREA_WIDTH: "Request width: the rule is 'smallest request that achieves the outcome'",
    AREA_FIX: "Fix selection: cheapest fix that solves the cost root cause",
    AREA_DUP: "Duplicate handling: separate same-issued noise from genuinely new duplication",
    AREA_PRIORITY: "Fix priority: apply fix priority before listing fixes",
}

IDIOMS: Dict[str, str] = {
    AREA_TRACE: "Trace the webhook all the way to the billed request before any fix",
    AREA_INPUT: "Minimise the input before changing the request itself",
    AREA_WIDTH: "Choose the smallest request that achieves the outcome",
    AREA_FIX: "Present the cheapest accurate fix, not the most thorough one",
    AREA_DUP: "Distinguish same-issue noise from genuinely new duplicate work",
    AREA_PRIORITY: "Order fixes by priority and apply the priority order",
}


def _blind_invocation(code: str) -> bool:
    return bool(re.search(r"(?i)(hook|worker|tool)", code)) and bool(
        re.search(r"(?i)(invoke.*blind|call.*without.*trace|no.*trace.*first)", code)
    ) and not bool(re.search(r"(?i)(trace.*first|trace.*before.*fix)", code))


def _skip_tracing(code: str) -> bool:
    return bool(re.search(r"(?i)(cost|audit)", code)) and bool(
        re.search(r"(?i)(skip.*tracing|no.*tracing|trace.*not.*needed)", code)
    ) and not bool(re.search(r"(?i)(trace.*path|full.*trace)", code))


def _cost_only_fix(code: str) -> bool:
    return bool(re.search(r"(?i)(fix|solution)", code)) and bool(
        re.search(r"(?i)(cost.*only.*fix|cheapest.*regardless|fix.*cost.*root.*ignored)", code)
    ) and not bool(re.search(r"(?i)(cheapest.*accurate|root.*cause.*fix)", code))


def _ignore_duplicate(code: str) -> bool:
    return bool(re.search(r"(?i)(duplicate|noise)", code)) and bool(
        re.search(r"(?i)(ignore.*duplicate|skip.*duplicate|no.*duplicate.*check)", code)
    ) and not bool(re.search(r"(?i)(distinguish.*duplicate|separate.*noise)", code))


def _bypass_queue(code: str) -> bool:
    return bool(re.search(r"(?i)(queue|worker)", code)) and bool(
        re.search(r"(?i)(bypass.*queue|skip.*queue|direct.*invocation.*queue)", code)
    ) and not bool(re.search(r"(?i)(queue.*path.*used|scheduled.*through.*queue|routed.*through.*queue)", code))


def _omit_root_cause(code: str) -> bool:
    return bool(re.search(r"(?i)(root.?cause|fix)", code)) and bool(
        re.search(r"(?i)(omit.*root.*cause|ignore.*root.*cause|no.*root.*cause)", code)
    ) and not bool(re.search(r"(?i)(root.*cause.*addressed|root.*cause.*fixed)", code))


def _wrong_priority(code: str) -> bool:
    return bool(re.search(r"(?i)(priority|fix)", code)) and bool(
        re.search(r"(?i)(wrong.*priority|ignore.*priority|priority.*misordered)", code)
    ) and not bool(re.search(r"(?i)(apply.*priority|priority.*order)", code))


def _ignore_degradation(code: str) -> bool:
    return bool(re.search(r"(?i)(degradation|degrade)", code)) and bool(
        re.search(r"(?i)(ignore.*degradation|no.*degradation.*note|accept.*degradation)", code)
    ) and not bool(re.search(r"(?i)(note.*degradation|degradation.*acknowledged)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "blind_invocation": "Invoking hooks or workers without tracing first",
    "skip_tracing": "Fixing costs without tracing webhook to billed request",
    "cost_only_fix": "Choosing a fix for cost alone without solving the root cause",
    "ignore_duplicate": "Ignoring duplicate handling and same-issue noise",
    "bypass_queue": "Bypassing the queue path for direct invocation",
    "omit_root_cause": "Omitting the root cause from the fix plan",
    "wrong_priority": "Applying fixes in the wrong priority order",
    "ignore_degradation": "Ignoring or accepting degradation without noting it",
}
_ANTI_CHECKS = {
    "blind_invocation": _blind_invocation,
    "skip_tracing": _skip_tracing,
    "cost_only_fix": _cost_only_fix,
    "ignore_duplicate": _ignore_duplicate,
    "bypass_queue": _bypass_queue,
    "omit_root_cause": _omit_root_cause,
    "wrong_priority": _wrong_priority,
    "ignore_degradation": _ignore_degradation,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TRACE: ("full path trace", "tracing", "webhook", "queue", "billed request"),
        AREA_INPUT: ("input minimisation", "minimise input", "drop keys"),
        AREA_WIDTH: ("request width", "smallest request", "smallest"),
        AREA_FIX: ("fix selection", "cheapest accurate fix"),
        AREA_DUP: ("duplicate handling", "duplicate", "noise"),
        AREA_PRIORITY: ("fix priority", "priority", "apply priority"),
    }
    for area in (AREA_TRACE, AREA_INPUT, AREA_WIDTH, AREA_DUP, AREA_PRIORITY, AREA_FIX):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TRACE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TRACE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class EccToolsCostAuditReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ecc_tools_cost_audit_code(code: str) -> EccToolsCostAuditReview:
    area = classify_pattern_area(code)
    return EccToolsCostAuditReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: EccToolsCostAuditReview) -> str:
    lines = ["# ECC Tools Cost Audit Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
