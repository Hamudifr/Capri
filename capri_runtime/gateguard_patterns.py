"""GateGuard patterns core (S684).

Deterministic, stdlib-only model of ECC's `gateguard` skill: A pre-tool-use fact-forcing gate that denies the first edit or write attempt until the agent presents concrete facts, then allows retry The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (self_evaluation, skip_schema_check, gate_every_bash, pre_answer, wrong_exempt_glob, no_retry);
* ``GateGuardReview`` / ``review_gateguard_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_GATE", "AREA_FACTS", "AREA_SCHEMA", "AREA_EXEMPT", "AREA_DENIAL", "AREA_RETRY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "GateGuardReview", "review_gateguard_code", "format_review",
"gateguard_patterns_pre_edit_gating_decision", "gateguard_patterns_fact_forcing_decision", "gateguard_patterns_data_schema_checks_decision", "gateguard_patterns_exemption_config_decision", "gateguard_patterns_denial_handling_decision", "gateguard_patterns_retry_flow_decision", "gateguard_patterns_anti_self_evaluation_decision", "gateguard_patterns_anti_skip_schema_check_decision", "gateguard_patterns_anti_gate_every_bash_decision", "gateguard_patterns_anti_pre_answer_decision", "gateguard_patterns_anti_wrong_exempt_glob_decision", "gateguard_patterns_anti_no_retry_decision", ]

AREA_GATE = "pre_edit_gating"
AREA_FACTS = "fact_forcing"
AREA_SCHEMA = "data_schema_checks"
AREA_EXEMPT = "exemption_config"
AREA_DENIAL = "denial_handling"
AREA_RETRY = "retry_flow"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GATE: 'Pre-edit gating: deny first Edit/Write/Bash until facts are presented',
    AREA_FACTS: 'Fact forcing: require concrete facts like importers, data schemas, and user instructions',
    AREA_SCHEMA: 'Data schema checks: verify data structure before editing',
    AREA_EXEMPT: 'Exemption config: configure exempt globs and path patterns',
    AREA_DENIAL: 'Denial handling: block, show evidence, and allow retry after facts',
    AREA_RETRY: 'Retry flow: allow retry after presenting facts and investigation',
}

IDIOMS: Dict[str, str] = {
    AREA_GATE: 'Let the gate fire naturally before the first edit',
    AREA_FACTS: 'Present concrete facts: importers, schemas, and user instructions',
    AREA_SCHEMA: 'Check the data schema with redacted values before editing',
    AREA_EXEMPT: 'Configure exemptions via environment variable globs',
    AREA_DENIAL: 'Block with evidence and a clear message',
    AREA_RETRY: 'Allow retry after investigation and fact presentation',
}

ANTI_PATTERNS: Dict[str, str] = {
    'self_evaluation': 'Use self-evaluation instead of fact forcing',
    'skip_schema_check': 'Skip data schema verification',
    'gate_every_bash': 'Gate every single bash command',
    'pre_answer': 'Pre-answer gate questions instead of investigating',
    'wrong_exempt_glob': 'Exempt .git or broad metadata globs',
    'no_retry': 'Block without allowing retry after facts',
}

def _check_self_evaluation(code: str) -> bool:
    if not re.search(r"self-evaluation\ used\ instead\ of\ fact-forcing\ the\ gate", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconcrete\ facts\ presented\ to\ satisfy\ the\ gate\b", code, re.IGNORECASE)

def _check_skip_schema_check(code: str) -> bool:
    if not re.search(r"data\ schema\ verification\ skipped\ before\ editing", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdata\ schema\ checked\ with\ redacted\ values\ before\ editing\b", code, re.IGNORECASE)

def _check_gate_every_bash(code: str) -> bool:
    if not re.search(r"every\ single\ bash\ command\ gated\ without\ cadence\ balance", code, re.IGNORECASE):
        return False
    return not re.search(r"\broutine\ bash\ gated\ once\ per\ session,\ destructive\ every\ time\b", code, re.IGNORECASE)

def _check_pre_answer(code: str) -> bool:
    if not re.search(r"gate\ questions\ pre-answered\ instead\ of\ investigating\ first", code, re.IGNORECASE):
        return False
    return not re.search(r"\bgate\ allowed\ to\ fire\ naturally\ through\ investigation\b", code, re.IGNORECASE)

def _check_wrong_exempt_glob(code: str) -> bool:
    if not re.search(r"git\ or\ broad\ metadata\ globs\ exempted\ from\ the\ gate", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexemptions\ configured\ with\ recursive\ patterns\ for\ build\ artifacts\b", code, re.IGNORECASE)

def _check_no_retry(code: str) -> bool:
    if not re.search(r"gate\ blocks\ without\ allowing\ retry\ after\ facts\ are\ presented", code, re.IGNORECASE):
        return False
    return not re.search(r"\bretry\ allowed\ after\ concrete\ facts\ are\ presented\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'self_evaluation': _check_self_evaluation,
    'skip_schema_check': _check_skip_schema_check,
    'gate_every_bash': _check_gate_every_bash,
    'pre_answer': _check_pre_answer,
    'wrong_exempt_glob': _check_wrong_exempt_glob,
    'no_retry': _check_no_retry
}

_CLASSIFY_SIGNALS = {
    AREA_GATE: ['pre-edit gating', 'deny first edit', 'first write attempt', 'gate fire'],
    AREA_FACTS: ['fact forcing', 'present concrete facts', 'importers', 'user instructions'],
    AREA_SCHEMA: ['data schema checks', 'data schema', 'redacted values', 'schema verification'],
    AREA_EXEMPT: ['exemption config', 'exempt globs', 'path patterns', 'environment variable'],
    AREA_DENIAL: ['denial handling', 'block with evidence', 'clear message', 'denial'],
    AREA_RETRY: ['retry flow', 'allow retry', 'fact presentation', 'retry after'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_GATE, AREA_FACTS, AREA_SCHEMA, AREA_EXEMPT, AREA_DENIAL, AREA_RETRY):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_GATE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_GATE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def gateguard_patterns_pre_edit_gating_decision(ok: bool) -> dict:
    """Decide the pre_edit_gating decision.

    Grounded in the gateguard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pre_edit_gating": bool, "reason": str}``.
    """
    if ok:
        return {"pre_edit_gating": True, "reason": "Let the gate fire naturally before the first edit"}
    return {"pre_edit_gating": False, "reason": "the pre_edit_gating idiom is not satisfied"}
def gateguard_patterns_fact_forcing_decision(ok: bool) -> dict:
    """Decide the fact_forcing decision.

    Grounded in the gateguard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fact_forcing": bool, "reason": str}``.
    """
    if ok:
        return {"fact_forcing": True, "reason": "Present concrete facts: importers, schemas, and user instructions"}
    return {"fact_forcing": False, "reason": "the fact_forcing idiom is not satisfied"}
def gateguard_patterns_data_schema_checks_decision(ok: bool) -> dict:
    """Decide the data_schema_checks decision.

    Grounded in the gateguard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_schema_checks": bool, "reason": str}``.
    """
    if ok:
        return {"data_schema_checks": True, "reason": "Check the data schema with redacted values before editing"}
    return {"data_schema_checks": False, "reason": "the data_schema_checks idiom is not satisfied"}
def gateguard_patterns_exemption_config_decision(ok: bool) -> dict:
    """Decide the exemption_config decision.

    Grounded in the gateguard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"exemption_config": bool, "reason": str}``.
    """
    if ok:
        return {"exemption_config": True, "reason": "Configure exemptions via environment variable globs"}
    return {"exemption_config": False, "reason": "the exemption_config idiom is not satisfied"}
def gateguard_patterns_denial_handling_decision(ok: bool) -> dict:
    """Decide the denial_handling decision.

    Grounded in the gateguard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"denial_handling": bool, "reason": str}``.
    """
    if ok:
        return {"denial_handling": True, "reason": "Block with evidence and a clear message"}
    return {"denial_handling": False, "reason": "the denial_handling idiom is not satisfied"}
def gateguard_patterns_retry_flow_decision(ok: bool) -> dict:
    """Decide the retry_flow decision.

    Grounded in the gateguard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"retry_flow": bool, "reason": str}``.
    """
    if ok:
        return {"retry_flow": True, "reason": "Allow retry after investigation and fact presentation"}
    return {"retry_flow": False, "reason": "the retry_flow idiom is not satisfied"}
def gateguard_patterns_anti_self_evaluation_decision(clean: bool) -> dict:
    """Decide the gateguard_patterns anti-self_evaluation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use self-evaluation instead of fact forcing"}
    return {"clean": False, "reason": "anti-pattern present: Use self-evaluation instead of fact forcing"}
def gateguard_patterns_anti_skip_schema_check_decision(clean: bool) -> dict:
    """Decide the gateguard_patterns anti-skip_schema_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skip data schema verification"}
    return {"clean": False, "reason": "anti-pattern present: Skip data schema verification"}
def gateguard_patterns_anti_gate_every_bash_decision(clean: bool) -> dict:
    """Decide the gateguard_patterns anti-gate_every_bash decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Gate every single bash command"}
    return {"clean": False, "reason": "anti-pattern present: Gate every single bash command"}
def gateguard_patterns_anti_pre_answer_decision(clean: bool) -> dict:
    """Decide the gateguard_patterns anti-pre_answer decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Pre-answer gate questions instead of investigating"}
    return {"clean": False, "reason": "anti-pattern present: Pre-answer gate questions instead of investigating"}
def gateguard_patterns_anti_wrong_exempt_glob_decision(clean: bool) -> dict:
    """Decide the gateguard_patterns anti-wrong_exempt_glob decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Exempt .git or broad metadata globs"}
    return {"clean": False, "reason": "anti-pattern present: Exempt .git or broad metadata globs"}
def gateguard_patterns_anti_no_retry_decision(clean: bool) -> dict:
    """Decide the gateguard_patterns anti-no_retry decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Block without allowing retry after facts"}
    return {"clean": False, "reason": "anti-pattern present: Block without allowing retry after facts"}


@dataclass(frozen=True)
class GateGuardReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_gateguard_code(code: str) -> GateGuardReview:
    area = classify_pattern_area(code)
    return GateGuardReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: GateGuardReview) -> str:
    lines = ["# GateGuard Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
