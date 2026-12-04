"""Guardrails AI LLM-validation patterns core (S815).

Deterministic, stdlib-only model of Guardrails AI's LLM output-validation
framework. Guardrails wraps LLM calls in a **Guard** that runs a set of
**validators** over the output; when a validator fails, the guard takes an
**action** — **filter** (drop the failure), **reask** (ask the LLM again,
up to ``num_reasks``), or **refrain** (refuse to proceed) — and uses
**formatters** to coerce output into a **structured** form, with
**call tracing** recording the validation history.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Guardrails
  area a concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Guardrails anti-patterns;
* ``GuardrailsReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_VALIDATORS",
    "AREA_ACTIONS",
    "AREA_GUARDS",
    "AREA_FORMATTERS",
    "AREA_STRUCTURED_OUTPUT",
    "AREA_REASK",
    "AREA_TRACING",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_action_kind",
    "select_validator_kind",
    "select_formatter_kind",
    "select_reask_policy",
    "detect_anti_pattern",
    "guardrails_validators_decision",
    "guardrails_actions_decision",
    "guardrails_guards_decision",
    "guardrails_formatters_decision",
    "guardrails_structured_output_decision",
    "guardrails_reask_decision",
    "guardrails_tracing_decision",
    "guardrails_anti_validator_without_action_decision",
    "guardrails_anti_unvalidated_output_decision",
    "guardrails_anti_reask_without_limit_decision",
    "guardrails_anti_formatter_mismatch_decision",
    "guardrails_anti_silent_failure_decision",
    "guardrails_anti_untraced_guard_decision",
    "GuardrailsReview",
    "format_review",
    "GuardrailsPlan",
    "plan_validation",
    "format_plan",
]

AREA_VALIDATORS = "validators"
AREA_ACTIONS = "actions"
AREA_GUARDS = "guards"
AREA_FORMATTERS = "formatters"
AREA_STRUCTURED_OUTPUT = "structured_output"
AREA_REASK = "reask"
AREA_TRACING = "tracing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_VALIDATORS: "Define validators that check the LLM output against a rule or schema",
    AREA_ACTIONS: "Choose the action on a validator failure (filter, reask, refrain)",
    AREA_GUARDS: "Wrap an LLM call in a Guard that applies validators and actions",
    AREA_FORMATTERS: "Coerce the output into a target structure with a formatter",
    AREA_STRUCTURED_OUTPUT: "Enforce a structured output type (JSON, Pydantic, enum)",
    AREA_REASK: "Re-ask the LLM on failure, bounded by a num_reasks limit",
    AREA_TRACING: "Record the validation history and call trace for audit",
}

IDIOMS: Dict[str, str] = {
    AREA_VALIDATORS: "Write validators that fail loudly on a clear rule, with a repair hint",
    AREA_ACTIONS: "Pick filter for trivial drops, reask for recoverable failures, refrain for hard stops",
    AREA_GUARDS: "Compose the guard from focused validators and bind the action per validator",
    AREA_FORMATTERS: "Use a formatter that coerces to the target type and validates after coercion",
    AREA_STRUCTURED_OUTPUT: "Enforce structured output with a typed schema and a fallback",
    AREA_REASK: "Bound reasks with a num_reasks limit and a reask message",
    AREA_TRACING: "Enable call tracing so every validation decision is recorded",
}

_CLASSIFY_SIGNALS = {
    AREA_VALIDATORS: ("validator", "check", "rule", "validate", "schema check"),
    AREA_ACTIONS: ("action", "filter", "reask", "refrain", "on failure"),
    AREA_GUARDS: ("guard", "wrap", "llm call", "apply validators", "guard call"),
    AREA_FORMATTERS: ("formatter", "coerce", "coerce output", "target type"),
    AREA_STRUCTURED_OUTPUT: ("structured output", "structured", "json", "pydantic", "enum", "typed schema"),
    AREA_REASK: ("reask", "re-ask", "ask again", "num_reasks", "reask limit"),
    AREA_TRACING: ("tracing", "call trace", "history", "audit", "trace"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "validator_without_action": "a validator is added without a configured failure action",
    "unvalidated_output": "LLM output is released without any validator",
    "reask_without_limit": "reask is enabled without a num_reasks bound",
    "formatter_mismatch": "a formatter coerces to a type that the validator does not check",
    "silent_failure": "a validation failure is swallowed instead of acted on",
    "untraced_guard": "a guard runs without call tracing, so decisions are not auditable",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Guardrails concern into a Guardrails pattern area."""
    c = concern.strip().lower()
    for area in (AREA_VALIDATORS, AREA_ACTIONS, AREA_GUARDS, AREA_FORMATTERS,
                 AREA_STRUCTURED_OUTPUT, AREA_REASK, AREA_TRACING):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_VALIDATORS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Guardrails area."""
    return IDIOMS.get(area, IDIOMS[AREA_VALIDATORS])


def select_action_kind(failure: str) -> str:
    """Select an action kind (filter/reask/refrain) from the failure type."""
    f = failure.strip().lower()
    if "recover" in f or "retry" in f or "reask" in f:
        return "reask"
    if "hard" in f or "stop" in f or "refuse" in f or "critical" in f:
        return "refrain"
    return "filter"


def select_validator_kind(rule: str) -> str:
    """Select a validator kind (schema/range/enum/regex/custom)."""
    r = rule.strip().lower()
    if "range" in r or "min" in r or "max" in r or "bound" in r:
        return "range"
    if "enum" in r or "choice" in r or "allowed" in r:
        return "enum"
    if "regex" in r or "pattern" in r or "match" in r:
        return "regex"
    if "schema" in r or "type" in r or "structure" in r:
        return "schema"
    return "custom"


def select_formatter_kind(target: str) -> str:
    """Select a formatter kind (json/pydantic/enum/text)."""
    t = target.strip().lower()
    if "pydantic" in t or "model" in t:
        return "pydantic"
    if "enum" in t or "choice" in t:
        return "enum"
    if "text" in t or "string" in t:
        return "text"
    return "json"


def select_reask_policy(policy: str) -> str:
    """Select a reask policy (bounded/unbounded/none)."""
    p = policy.strip().lower()
    if "none" in p or "no reask" in p or "disabled" in p:
        return "none"
    if "unbounded" in p or "unlimited" in p or "infinite" in p:
        return "unbounded"
    return "bounded"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "validator_without_action": {
        "affirm": ("validator without an action", "validator no action", "validator without action", "no action on failure"),
        "guard": ("validator has an action", "action configured", "action set on failure", "action bound"),
    },
    "unvalidated_output": {
        "affirm": ("output without a validator", "unvalidated output", "no validator on output", "output released unchecked"),
        "guard": ("output validated", "validator applied", "output checked", "validator on output"),
    },
    "reask_without_limit": {
        "affirm": ("reask without a limit", "reask unbounded", "no num_reasks", "reask without bound"),
        "guard": ("reask bounded", "num_reasks set", "reask limited", "reask cap set"),
    },
    "formatter_mismatch": {
        "affirm": ("formatter mismatch", "formatter type not checked", "formatter without validator", "coerced type unchecked"),
        "guard": ("formatter matched", "type checked after coerce", "formatter validated", "coerce checked"),
    },
    "silent_failure": {
        "affirm": ("validation failure swallowed", "silent failure", "failure not acted on", "failure ignored"),
        "guard": ("failure acted on", "failure handled", "failure surfaced", "failure addressed"),
    },
    "untraced_guard": {
        "affirm": ("guard without tracing", "untraced guard", "no call trace", "decisions not audited"),
        "guard": ("guard traced", "call trace enabled", "decisions recorded", "tracing on"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def guardrails_validators_decision(ok: bool) -> dict:
    """Decide the validators decision.

    Grounded in the Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"validators": bool, "reason": str}``.
    """
    if ok:
        return {"validators": True, "reason": "Write validators that fail loudly on a clear rule, with a repair hint"}
    return {"validators": False, "reason": "the validators idiom is not satisfied"}


def guardrails_actions_decision(ok: bool) -> dict:
    """Decide the actions decision.

    Grounded in the Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"actions": bool, "reason": str}``.
    """
    if ok:
        return {"actions": True, "reason": "Pick filter for trivial drops, reask for recoverable failures, refrain for hard stops"}
    return {"actions": False, "reason": "the actions idiom is not satisfied"}


def guardrails_guards_decision(ok: bool) -> dict:
    """Decide the guards decision.

    Grounded in the Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"guards": bool, "reason": str}``.
    """
    if ok:
        return {"guards": True, "reason": "Compose the guard from focused validators and bind the action per validator"}
    return {"guards": False, "reason": "the guards idiom is not satisfied"}


def guardrails_formatters_decision(ok: bool) -> dict:
    """Decide the formatters decision.

    Grounded in the Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"formatters": bool, "reason": str}``.
    """
    if ok:
        return {"formatters": True, "reason": "Use a formatter that coerces to the target type and validates after coercion"}
    return {"formatters": False, "reason": "the formatters idiom is not satisfied"}


def guardrails_structured_output_decision(ok: bool) -> dict:
    """Decide the structured_output decision.

    Grounded in the Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"structured_output": bool, "reason": str}``.
    """
    if ok:
        return {"structured_output": True, "reason": "Enforce structured output with a typed schema and a fallback"}
    return {"structured_output": False, "reason": "the structured_output idiom is not satisfied"}


def guardrails_reask_decision(ok: bool) -> dict:
    """Decide the reask decision.

    Grounded in the Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reask": bool, "reason": str}``.
    """
    if ok:
        return {"reask": True, "reason": "Bound reasks with a num_reasks limit and a reask message"}
    return {"reask": False, "reason": "the reask idiom is not satisfied"}


def guardrails_tracing_decision(ok: bool) -> dict:
    """Decide the tracing decision.

    Grounded in the Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tracing": bool, "reason": str}``.
    """
    if ok:
        return {"tracing": True, "reason": "Enable call tracing so every validation decision is recorded"}
    return {"tracing": False, "reason": "the tracing idiom is not satisfied"}


def guardrails_anti_validator_without_action_decision(clean: bool) -> dict:
    """Decide the guardrails anti-validator_without_action decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a validator is added without a configured failure action"}
    return {"clean": False, "reason": "anti-pattern present: a validator is added without a configured failure action"}


def guardrails_anti_unvalidated_output_decision(clean: bool) -> dict:
    """Decide the guardrails anti-unvalidated_output decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: LLM output is released without any validator"}
    return {"clean": False, "reason": "anti-pattern present: LLM output is released without any validator"}


def guardrails_anti_reask_without_limit_decision(clean: bool) -> dict:
    """Decide the guardrails anti-reask_without_limit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: reask is enabled without a num_reasks bound"}
    return {"clean": False, "reason": "anti-pattern present: reask is enabled without a num_reasks bound"}


def guardrails_anti_formatter_mismatch_decision(clean: bool) -> dict:
    """Decide the guardrails anti-formatter_mismatch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a formatter coerces to a type that the validator does not check"}
    return {"clean": False, "reason": "anti-pattern present: a formatter coerces to a type that the validator does not check"}


def guardrails_anti_silent_failure_decision(clean: bool) -> dict:
    """Decide the guardrails anti-silent_failure decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a validation failure is swallowed instead of acted on"}
    return {"clean": False, "reason": "anti-pattern present: a validation failure is swallowed instead of acted on"}


def guardrails_anti_untraced_guard_decision(clean: bool) -> dict:
    """Decide the guardrails anti-untraced_guard decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a guard runs without call tracing, so decisions are not auditable"}
    return {"clean": False, "reason": "anti-pattern present: a guard runs without call tracing, so decisions are not auditable"}


@dataclass(frozen=True)
class GuardrailsReview:
    """A deterministic Guardrails validation review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: GuardrailsReview) -> str:
    """Render the Guardrails validation review report."""
    lines = ["# Guardrails Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class GuardrailsPlan:
    """A deterministic Guardrails validation plan."""

    concern: str
    area: str
    action_kind: str
    validator_kind: str
    formatter_kind: str
    reask_policy: str
    idiom: str
    anti_pattern: Optional[str]


def plan_validation(
    concern: str,
    failure: str = "",
    rule: str = "",
    target: str = "",
    policy: str = "",
) -> GuardrailsPlan:
    """Compose a deterministic Guardrails validation plan from the inputs."""
    area = classify_pattern_area(concern)
    failure_text = failure or concern
    rule_text = rule or concern
    target_text = target or concern
    policy_text = policy or concern
    hits = detect_anti_pattern(concern + " " + failure + " " + policy)
    return GuardrailsPlan(
        concern=concern,
        area=area,
        action_kind=select_action_kind(failure_text),
        validator_kind=select_validator_kind(rule_text),
        formatter_kind=select_formatter_kind(target_text),
        reask_policy=select_reask_policy(policy_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: GuardrailsPlan) -> str:
    """Render the Guardrails validation plan."""
    lines = ["# Guardrails Validation Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- action: {plan.action_kind}")
    lines.append(f"- validator: {plan.validator_kind}")
    lines.append(f"- formatter: {plan.formatter_kind}")
    lines.append(f"- reask policy: {plan.reask_policy}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
