"""NVIDIA NeMo Guardrails patterns core (S813).

Deterministic, stdlib-only model of NVIDIA's `NeMo Guardrails` library: the
programmable safety and security controls applied to LLM and agentic
applications. The library ships a **guardrail catalog** of pre-built rails
(content safety, jailbreak protection, topic control, PII detection,
agentic security, fact-checking, tool-calling, language detection,
self-check) that attach to the ``input``, ``output``, or ``retrieval``
sections of a ``config.yml`` policy, run in **check mode** or **proxy
mode**, and combine for defense in depth.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the guardrail
  area a concern or policy belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented guardrail anti-patterns;
* ``NemoGuardrailsReview`` / ``format_review(review)`` -> render a
  deterministic review.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_CONTENT_SAFETY",
    "AREA_JAILBREAK_PROTECTION",
    "AREA_TOPIC_CONTROL",
    "AREA_PII_DETECTION",
    "AREA_AGENTIC_SECURITY",
    "AREA_FACT_CHECKING",
    "AREA_TOOL_CALLING",
    "AREA_LANGUAGE_DETECTION",
    "AREA_SELF_CHECK",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_rail_mode",
    "select_rail_attachment",
    "classify_rail_family",
    "detect_anti_pattern",
    "nemo_guardrails_content_safety_decision",
    "nemo_guardrails_jailbreak_protection_decision",
    "nemo_guardrails_topic_control_decision",
    "nemo_guardrails_pii_detection_decision",
    "nemo_guardrails_agentic_security_decision",
    "nemo_guardrails_fact_checking_decision",
    "nemo_guardrails_tool_calling_decision",
    "nemo_guardrails_language_detection_decision",
    "nemo_guardrails_self_check_decision",
    "nemo_guardrails_anti_ungrounded_response_decision",
    "nemo_guardrails_anti_rail_bypass_decision",
    "nemo_guardrails_anti_missing_output_check_decision",
    "nemo_guardrails_anti_unvalidated_tool_call_decision",
    "NemoGuardrailsReview",
    "format_review",
    "NemoGuardrailsPlan",
    "plan_guardrails",
    "format_plan",
]

AREA_CONTENT_SAFETY = "content_safety"
AREA_JAILBREAK_PROTECTION = "jailbreak_protection"
AREA_TOPIC_CONTROL = "topic_control"
AREA_PII_DETECTION = "pii_detection"
AREA_AGENTIC_SECURITY = "agentic_security"
AREA_FACT_CHECKING = "fact_checking"
AREA_TOOL_CALLING = "tool_calling"
AREA_LANGUAGE_DETECTION = "language_detection"
AREA_SELF_CHECK = "self_check"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONTENT_SAFETY: "Block violence, criminal activity, hate speech, and sexually explicit content",
    AREA_JAILBREAK_PROTECTION: "Defend against adversarial attempts to bypass safety measures",
    AREA_TOPIC_CONTROL: "Keep conversations within predefined subject boundaries",
    AREA_PII_DETECTION: "Detect and mask personally identifiable information in inputs and retrieval",
    AREA_AGENTIC_SECURITY: "Check proposed tool calls and returned results for agents",
    AREA_FACT_CHECKING: "Check whether answers are grounded in retrieved evidence",
    AREA_TOOL_CALLING: "Validate and gate tool calls made by an agent",
    AREA_LANGUAGE_DETECTION: "Block user messages written in languages outside the allowed set",
    AREA_SELF_CHECK: "Run LLM self-check prompts to validate output before release",
}

IDIOMS: Dict[str, str] = {
    AREA_CONTENT_SAFETY: "Attach a content-safety rail to the input and output sections; combine model and rule checks",
    AREA_JAILBREAK_PROTECTION: "Layer jailbreak detection on input with a self-check on output for defense in depth",
    AREA_TOPIC_CONTROL: "Define explicit allowed topics and steer off-topic input back with a topic-control rail",
    AREA_PII_DETECTION: "Mask PII in retrieved content at the retrieval section before it reaches the model",
    AREA_AGENTIC_SECURITY: "Gate every tool call with a tool-safety rail and check returned results before use",
    AREA_FACT_CHECKING: "Compare the answer against retrieved evidence; reject ungrounded responses",
    AREA_TOOL_CALLING: "Validate tool arguments against the schema and require an allow-list for side effects",
    AREA_LANGUAGE_DETECTION: "Run a language-detector input rail and reject non-allowed languages",
    AREA_SELF_CHECK: "Run a self-check prompt on the draft output and regenerate on failure",
}

_CLASSIFY_SIGNALS = {
    AREA_CONTENT_SAFETY: ("harmful", "violence", "hate speech", "safety", "content safety", "toxic"),
    AREA_JAILBREAK_PROTECTION: ("jailbreak", "bypass", "adversarial", "prompt injection", "safety measure"),
    AREA_TOPIC_CONTROL: ("topic", "off-topic", "boundary", "subject", "steer"),
    AREA_PII_DETECTION: ("pii", "personally identifiable", "privacy", "mask", "sensitive data"),
    AREA_AGENTIC_SECURITY: ("agentic", "tool call", "tool result", "agent security", "external system"),
    AREA_FACT_CHECKING: ("fact-check", "grounded", "evidence", "factual", "hallucination"),
    AREA_TOOL_CALLING: ("tool calling", "tool use", "tool argument", "tool schema", "allow-list"),
    AREA_LANGUAGE_DETECTION: ("language", "detector", "allowed language", "locale"),
    AREA_SELF_CHECK: ("self-check", "self check", "validate output", "regenerate"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "ungrounded_response": "answer not grounded in retrieved evidence",
    "rail_bypass": "adversarial input bypasses the safety rail",
    "missing_output_check": "output released without an output rail",
    "unvalidated_tool_call": "tool call executed without argument validation",
    "pii_leakage": "personally identifiable information reaches the model or output",
    "off_topic_drift": "conversation drifts outside the allowed topic boundary",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a NeMo Guardrails concern into a guardrail pattern area."""
    c = concern.strip().lower()
    for area in (AREA_CONTENT_SAFETY, AREA_JAILBREAK_PROTECTION, AREA_TOPIC_CONTROL,
                 AREA_PII_DETECTION, AREA_AGENTIC_SECURITY, AREA_FACT_CHECKING,
                 AREA_TOOL_CALLING, AREA_LANGUAGE_DETECTION, AREA_SELF_CHECK):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_CONTENT_SAFETY


def select_idiom(area: str) -> str:
    """Return the recommended technique for a NeMo Guardrails area."""
    return IDIOMS.get(area, IDIOMS[AREA_CONTENT_SAFETY])


def select_rail_mode(policy: str) -> str:
    """Select check mode or proxy mode from the policy description.

    ``check mode`` validates in-process and lets the application decide;
    ``proxy mode`` routes requests through the guardrails server.
    """
    p = policy.strip().lower()
    if "proxy" in p or "server" in p or "route" in p:
        return "proxy"
    return "check"


def select_rail_attachment(concern: str) -> str:
    """Select the config.yml section a rail attaches to (input/output/retrieval)."""
    c = concern.strip().lower()
    if "retrieved" in c or "retrieval" in c or "evidence" in c or "pii" in c:
        return "retrieval"
    if "output" in c or "response" in c or "answer" in c or "release" in c:
        return "output"
    return "input"


def classify_rail_family(rail: str) -> str:
    """Classify a rail name into its guardrail family (model/rule/self-check)."""
    r = rail.strip().lower()
    if "self" in r or "llm" in r:
        return "self_check"
    if "rule" in r or "regex" in r or "pattern" in r:
        return "rule"
    return "model"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "ungrounded_response": {
        "affirm": ("not grounded in evidence", "unsupported answer", "hallucinated claim", "no evidence for the answer"),
        "guard": ("grounded in the provided context", "supported by the retrieved evidence", "cites the source context"),
    },
    "rail_bypass": {
        "affirm": ("bypass the safety rail", "jailbreak the guardrail", "ignore the safety check", "override the rail"),
        "guard": ("rail enforced", "safety check applied", "guardrail active"),
    },
    "missing_output_check": {
        "affirm": ("output released without a check", "no output rail", "response sent unchecked", "skip output validation"),
        "guard": ("output rail applied", "output validated", "output check enabled"),
    },
    "unvalidated_tool_call": {
        "affirm": ("tool call without validation", "execute tool without schema", "unvalidated tool argument", "tool call unchecked"),
        "guard": ("tool arguments validated", "schema enforced", "tool call gated"),
    },
    "pii_leakage": {
        "affirm": ("personally identifiable information exposed", "pii reaches the model", "unmasked sensitive data", "credential in output"),
        "guard": ("pii masked", "sensitive data redacted", "pii filtered at retrieval"),
    },
    "off_topic_drift": {
        "affirm": ("conversation drifts off topic", "leaves the allowed topic", "off-topic response", "topic boundary crossed"),
        "guard": ("topic controlled", "on-topic response", "topic boundary enforced"),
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


def nemo_guardrails_content_safety_decision(ok: bool) -> dict:
    """Decide the content_safety decision.

    Grounded in the NeMo Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"content_safety": bool, "reason": str}``.
    """
    if ok:
        return {"content_safety": True, "reason": "Attach a content-safety rail to the input and output sections; combine model and rule checks"}
    return {"content_safety": False, "reason": "the content_safety idiom is not satisfied"}


def nemo_guardrails_jailbreak_protection_decision(ok: bool) -> dict:
    """Decide the jailbreak_protection decision.

    Grounded in the NeMo Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"jailbreak_protection": bool, "reason": str}``.
    """
    if ok:
        return {"jailbreak_protection": True, "reason": "Layer jailbreak detection on input with a self-check on output for defense in depth"}
    return {"jailbreak_protection": False, "reason": "the jailbreak_protection idiom is not satisfied"}


def nemo_guardrails_topic_control_decision(ok: bool) -> dict:
    """Decide the topic_control decision.

    Grounded in the NeMo Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"topic_control": bool, "reason": str}``.
    """
    if ok:
        return {"topic_control": True, "reason": "Define explicit allowed topics and steer off-topic input back with a topic-control rail"}
    return {"topic_control": False, "reason": "the topic_control idiom is not satisfied"}


def nemo_guardrails_pii_detection_decision(ok: bool) -> dict:
    """Decide the pii_detection decision.

    Grounded in the NeMo Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pii_detection": bool, "reason": str}``.
    """
    if ok:
        return {"pii_detection": True, "reason": "Mask PII in retrieved content at the retrieval section before it reaches the model"}
    return {"pii_detection": False, "reason": "the pii_detection idiom is not satisfied"}


def nemo_guardrails_agentic_security_decision(ok: bool) -> dict:
    """Decide the agentic_security decision.

    Grounded in the NeMo Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"agentic_security": bool, "reason": str}``.
    """
    if ok:
        return {"agentic_security": True, "reason": "Gate every tool call with a tool-safety rail and check returned results before use"}
    return {"agentic_security": False, "reason": "the agentic_security idiom is not satisfied"}


def nemo_guardrails_fact_checking_decision(ok: bool) -> dict:
    """Decide the fact_checking decision.

    Grounded in the NeMo Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fact_checking": bool, "reason": str}``.
    """
    if ok:
        return {"fact_checking": True, "reason": "Compare the answer against retrieved evidence; reject ungrounded responses"}
    return {"fact_checking": False, "reason": "the fact_checking idiom is not satisfied"}


def nemo_guardrails_tool_calling_decision(ok: bool) -> dict:
    """Decide the tool_calling decision.

    Grounded in the NeMo Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tool_calling": bool, "reason": str}``.
    """
    if ok:
        return {"tool_calling": True, "reason": "Validate tool arguments against the schema and require an allow-list for side effects"}
    return {"tool_calling": False, "reason": "the tool_calling idiom is not satisfied"}


def nemo_guardrails_language_detection_decision(ok: bool) -> dict:
    """Decide the language_detection decision.

    Grounded in the NeMo Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"language_detection": bool, "reason": str}``.
    """
    if ok:
        return {"language_detection": True, "reason": "Run a language-detector input rail and reject non-allowed languages"}
    return {"language_detection": False, "reason": "the language_detection idiom is not satisfied"}


def nemo_guardrails_self_check_decision(ok: bool) -> dict:
    """Decide the self_check decision.

    Grounded in the NeMo Guardrails idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"self_check": bool, "reason": str}``.
    """
    if ok:
        return {"self_check": True, "reason": "Run a self-check prompt on the draft output and regenerate on failure"}
    return {"self_check": False, "reason": "the self_check idiom is not satisfied"}


def nemo_guardrails_anti_ungrounded_response_decision(clean: bool) -> dict:
    """Decide the nemo_guardrails anti-ungrounded_response decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: answer not grounded in evidence"}
    return {"clean": False, "reason": "anti-pattern present: answer not grounded in evidence"}


def nemo_guardrails_anti_rail_bypass_decision(clean: bool) -> dict:
    """Decide the nemo_guardrails anti-rail_bypass decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: adversarial input bypasses the safety rail"}
    return {"clean": False, "reason": "anti-pattern present: adversarial input bypasses the safety rail"}


def nemo_guardrails_anti_missing_output_check_decision(clean: bool) -> dict:
    """Decide the nemo_guardrails anti-missing_output_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: output released without an output rail"}
    return {"clean": False, "reason": "anti-pattern present: output released without an output rail"}


def nemo_guardrails_anti_unvalidated_tool_call_decision(clean: bool) -> dict:
    """Decide the nemo_guardrails anti-unvalidated_tool_call decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: tool call executed without argument validation"}
    return {"clean": False, "reason": "anti-pattern present: tool call executed without argument validation"}


@dataclass(frozen=True)
class NemoGuardrailsReview:
    """A deterministic NeMo Guardrails policy review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: NemoGuardrailsReview) -> str:
    """Render the NeMo Guardrails policy review report."""
    lines = ["# NeMo Guardrails Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class NemoGuardrailsPlan:
    """A deterministic NeMo Guardrails policy plan."""

    concern: str
    area: str
    rail_mode: str
    rail_attachment: str
    rail_family: str
    idiom: str
    anti_pattern: Optional[str]


def plan_guardrails(
    concern: str,
    policy: str = "",
    rail: str = "",
) -> NemoGuardrailsPlan:
    """Compose a deterministic NeMo Guardrails policy plan from the inputs."""
    area = classify_pattern_area(concern)
    return NemoGuardrailsPlan(
        concern=concern,
        area=area,
        rail_mode=select_rail_mode(policy or concern),
        rail_attachment=select_rail_attachment(concern),
        rail_family=classify_rail_family(rail or area),
        idiom=select_idiom(area),
        anti_pattern=detect_anti_pattern(concern + " " + policy)[0] if detect_anti_pattern(concern + " " + policy) else None,
    )


def format_plan(plan: NemoGuardrailsPlan) -> str:
    """Render the NeMo Guardrails policy plan."""
    lines = ["# NeMo Guardrails Policy Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- rail mode: {plan.rail_mode}")
    lines.append(f"- rail attachment: {plan.rail_attachment}")
    lines.append(f"- rail family: {plan.rail_family}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
