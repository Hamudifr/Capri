"""Vercel Agent Skills patterns core (S789).

Deterministic, stdlib-only model of vercel-labs/agent-skills — a
collection of skills for AI coding agents: packaged instructions and
scripts that extend agent capabilities, following the Agent Skills
format. The skills are audit/optimization skills that collect metrics
first, then investigate only what the metrics point to, and apply
prioritized rules. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, review, and
executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (metrics_skipped, investigation_unscoped, rules_unprioritized,
  format_noncompliant, script_missing, audit_untargeted);
* ``skill_domain_decision(domain)`` -> the Vercel skill domain;
* ``audit_approach_decision(metrics_first)`` -> the audit approach;
* ``investigation_scope_decision(scoped)`` -> the investigation-scope
  decision;
* ``rule_priority_decision(prioritized)`` -> the rule-priority decision;
* ``format_compliance_decision(compliant)`` -> the format decision;
* ``VercelSkillsReview`` / ``review_vercel_skills_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/vercel-skills/``): README.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DOMAINS", "AREA_AUDIT", "AREA_INVESTIGATION", "AREA_RULES",
    "AREA_FORMAT", "AREA_SCRIPT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "SKILL_DOMAINS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "skill_domain_decision", "audit_approach_decision",
    "investigation_scope_decision", "rule_priority_decision",
    "format_compliance_decision",
    "script_decision", "route_decision", "actionable_decision",
    "metrics_decision", "optimization_decision", "deployment_decision",
    "packaged_format_decision", "optimization_focus_decision", "audit_focus_decision",
    "cost_audit_decision", "route_investigation_decision", "reliability_audit_decision",
    "VercelSkillsReview", "review_vercel_skills_code", "format_review",
    "rule_category_decision",
    "audit_sequence_decision",
    "content_type_decision",
    "react_native_category_decision",
    "web_design_category_decision",
    "writing_handbook_decision",
]

AREA_DOMAINS = "domains"
AREA_AUDIT = "audit"
AREA_INVESTIGATION = "investigation"
AREA_RULES = "rules"
AREA_FORMAT = "format"
AREA_SCRIPT = "script"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DOMAINS: "Domains: the skill domains — cost/performance optimization, React practices, design, writing",
    AREA_AUDIT: "Audit: the metrics-first audit approach that collects data before investigating",
    AREA_INVESTIGATION: "Investigation: scoping the investigation to only what the metrics point to",
    AREA_RULES: "Rules: the prioritized rule sets applied by the skills",
    AREA_FORMAT: "Format: compliance with the Agent Skills format",
    AREA_SCRIPT: "Script: the bundled script that performs the skill's collection or checks",
}

IDIOMS: Dict[str, str] = {
    AREA_DOMAINS: "Place the skill in its domain (optimization, React, design, writing).",
    AREA_AUDIT: "Collect metrics first, then investigate — data before diagnosis.",
    AREA_INVESTIGATION: "Scope the investigation to only the routes and files the metrics point to.",
    AREA_RULES: "Apply a prioritized rule set ordered by impact.",
    AREA_FORMAT: "Keep the skill compliant with the Agent Skills format.",
    AREA_SCRIPT: "Bundle the script that performs the skill's collection and checks.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "metrics_skipped": {
        "description": "An audit that investigates before collecting metrics, so it is ungrounded",
        "affirm": r"audit that investigates before collecting metrics|metrics skipped|investigates without metrics",
        "guard": r"metrics collected first|collects metrics before investigating|data before diagnosis",
    },
    "investigation_unscoped": {
        "description": "An investigation that scans everything, not just what the metrics point to",
        "affirm": r"investigation that scans everything|investigation not scoped|investigates all routes blindly",
        "guard": r"investigation scoped to the metrics|scoped investigation|investigates only pointed-to routes",
    },
    "rules_unprioritized": {
        "description": "A rule set that is not prioritized by impact, so effort is misdirected",
        "affirm": r"rule set not prioritized|rules not ordered by impact|unprioritized rules",
        "guard": r"rules prioritized by impact|prioritized rule set|rules ordered by impact",
    },
    "format_noncompliant": {
        "description": "A skill that is not compliant with the Agent Skills format, so it cannot be loaded",
        "affirm": r"skill not compliant with the format|format noncompliant|skill off the agent skills format",
        "guard": r"skill compliant with the format|format-compliant skill|follows the agent skills format",
    },
    "script_missing": {
        "description": "A skill missing the script that performs its collection or checks",
        "affirm": r"skill missing the script|script not bundled|no script for the skill",
        "guard": r"script bundled|script present|script for the skill",
    },
    "audit_untargeted": {
        "description": "An audit with no clear target, so it does not know what it is optimizing",
        "affirm": r"audit with no clear target|audit target unclear|audit with no objective",
        "guard": r"audit with a clear target|targeted audit|audit objective defined",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

SKILL_DOMAINS = ("optimization", "react", "design", "writing", "deployment")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_SCRIPT, ("script", "scripts", "bundled script", "collection script", "checks script")),
    (AREA_FORMAT, ("format", "agent skills format", "compliant", "format compliance")),
    (AREA_RULES, ("rule", "rules", "rule set", "prioritized", "ordered by impact")),
    (AREA_INVESTIGATION, ("investigation", "investigate", "scope the investigation", "pointed-to routes", "scan everything")),
    (AREA_AUDIT, ("audit", "auditing", "metrics first", "collect metrics", "optimize")),
    (AREA_DOMAINS, ("domain", "optimization", "react", "design", "writing", "deployment", "skill domain")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Vercel Skills area, most-specific first.

    Defaults to ``domains`` — the skill placement — when no keyword
    matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_DOMAINS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_DOMAINS])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def skill_domain_decision(domain: str) -> str:
    """Decide the Vercel skill domain.

    Mirrors Vercel's skill domains: optimization, react, design,
    writing, deployment.

    Args:
        domain: the skill domain description.

    Returns:
        One of the skill domains, defaulting to ``optimization``.
    """
    d = str(domain or "").strip().lower()
    if "react" in d or "next" in d or "frontend" in d:
        return {"skill_domain": "react", "reason": "Decide the Vercel skill domain."}
    if "design" in d or "ui" in d or "ux" in d:
        return {"skill_domain": "design", "reason": "Decide the Vercel skill domain."}
    if "writing" in d or "docs" in d or "prose" in d:
        return {"skill_domain": "writing", "reason": "Decide the Vercel skill domain."}
    if "deploy" in d or "deployment" in d or "cli" in d:
        return {"skill_domain": "deployment", "reason": "Decide the Vercel skill domain."}
    return {"skill_domain": "optimization", "reason": "Decide the Vercel skill domain."}


def audit_approach_decision(metrics_first: bool) -> Dict[str, object]:
    """Decide the audit-approach decision.

    Mirrors Vercel's metrics-first audit: collect metrics before
    investigating.

    Args:
        metrics_first: whether metrics are collected first.

    Returns:
        A dict: ``{"metrics_first", "reason"}``.
    """
    if metrics_first:
        return {"metrics_first": True,
                "reason": "metrics collected first; diagnosis is data-grounded"}
    return {"metrics_first": False,
            "reason": "metrics not collected first; the audit is ungrounded"}


def investigation_scope_decision(scoped: bool) -> Dict[str, object]:
    """Decide the investigation-scope decision.

    Mirrors Vercel's scoped investigation: investigate only what the
    metrics point to.

    Args:
        scoped: whether the investigation is scoped to the metrics.

    Returns:
        A dict: ``{"scoped", "reason"}``.
    """
    if scoped:
        return {"scoped": True,
                "reason": "investigation scoped to the routes and files the metrics point to"}
    return {"scoped": False,
            "reason": "investigation scans everything; not scoped to the metrics"}


def rule_priority_decision(prioritized: bool) -> Dict[str, object]:
    """Decide the rule-priority decision.

    Mirrors Vercel's prioritized rule sets ordered by impact.

    Args:
        prioritized: whether the rules are prioritized by impact.

    Returns:
        A dict: ``{"prioritized", "reason"}``.
    """
    if prioritized:
        return {"prioritized": True,
                "reason": "rules prioritized by impact; effort is directed to the highest-impact items"}
    return {"prioritized": False,
            "reason": "rules not prioritized; effort is misdirected"}


def format_compliance_decision(compliant: bool) -> Dict[str, object]:
    """Decide the format-compliance decision.

    Mirrors Vercel's Agent Skills format compliance.

    Args:
        compliant: whether the skill is format-compliant.

    Returns:
        A dict: ``{"compliant", "reason"}``.
    """
    if compliant:
        return {"compliant": True,
                "reason": "skill complies with the Agent Skills format; it can be loaded"}
    return {"compliant": False,
            "reason": "skill is not format-compliant; it cannot be loaded"}


def script_decision(has_scripts: bool) -> Dict[str, object]:
    """Decide the Vercel script-bundling decision.

    Mirrors Vercel's skills: packaged instructions and scripts extend
    agent capabilities.

    Args:
        has_scripts: whether the skill bundles scripts.

    Returns:
        A dict: ``{"scripted", "reason"}``.
    """
    if has_scripts:
        return {"scripted": True,
                "reason": "skill bundles scripts alongside its instructions"}
    return {"scripted": False,
            "reason": "skill bundles no scripts; only instructions are present"}


def route_decision(pointed: bool) -> Dict[str, object]:
    """Decide the Vercel route-pointing decision.

    Mirrors Vercel's scoped investigation: the investigation is pointed
    at the specific routes the metrics flagged.

    Args:
        pointed: whether the investigation is pointed at specific routes.

    Returns:
        A dict: ``{"pointed", "reason"}``.
    """
    if pointed:
        return {"pointed": True,
                "reason": "investigation pointed at the flagged routes; the audit is focused"}
    return {"pointed": False,
            "reason": "investigation not pointed at specific routes; the audit is unfocused"}


def actionable_decision(actionable: bool) -> Dict[str, object]:
    """Decide the Vercel actionable-output decision.

    Mirrors Vercel's skills: the audit produces prioritized, actionable
    findings the agent can act on.

    Args:
        actionable: whether the findings are actionable.

    Returns:
        A dict: ``{"actionable", "reason"}``.
    """
    if actionable:
        return {"actionable": True,
                "reason": "findings are prioritized and actionable; the agent can act on them"}
    return {"actionable": False,
            "reason": "findings are not actionable; the agent cannot act on them"}


def metrics_decision(metrics_driven: bool) -> Dict[str, object]:
    """Decide the Vercel metrics-driven decision.

    Mirrors Vercel's metrics-first audits: the skill is driven by
    collected metrics rather than guesswork.

    Args:
        metrics_driven: whether the skill is metrics-driven.

    Returns:
        A dict: ``{"metrics_driven", "reason"}``.
    """
    if metrics_driven:
        return {"metrics_driven": True,
                "reason": "skill is metrics-driven; its guidance is grounded in collected data"}
    return {"metrics_driven": False,
            "reason": "skill is not metrics-driven; its guidance is not grounded in data"}


def optimization_decision(optimized: bool) -> Dict[str, object]:
    """Decide the Vercel optimization decision.

    Mirrors Vercel's skill domains: optimization skills focus on
    improving performance, react, design, or other targets.

    Args:
        optimized: whether the skill is optimization-focused.

    Returns:
        A dict: ``{"optimization", "reason"}``.
    """
    if optimized:
        return {"optimization": True,
                "reason": "skill is optimization-focused; it targets performance or quality gains"}
    return {"optimization": False,
            "reason": "skill is not optimization-focused; it targets a different domain"}


def deployment_decision(deployment: bool) -> Dict[str, object]:
    """Decide the Vercel deployment decision.

    Mirrors Vercel's skill domains: deployment skills cover shipping,
    hosting, and operating the application.

    Args:
        deployment: whether the skill is deployment-focused.

    Returns:
        A dict: ``{"deployment", "reason"}``.
    """
    if deployment:
        return {"deployment": True,
                "reason": "skill is deployment-focused; it covers shipping and operating the app"}
    return {"deployment": False,
            "reason": "skill is not deployment-focused; it targets a different domain"}


def packaged_format_decision(packaged: bool) -> Dict[str, object]:
    """Decide the Vercel Skills packaged-format decision.

    Mirrors Vercel Agent Skills: they are packaged instructions and
    scripts that follow the Agent Skills format.

    Args:
        packaged: whether the skill is packaged in the Agent Skills format.

    Returns:
        A dict: ``{"packaged", "reason"}``.
    """
    if packaged:
        return {"packaged": True,
                "reason": "skill packaged as instructions and scripts in the Agent Skills format"}
    return {"packaged": False,
            "reason": "skill is not packaged in the Agent Skills format"}


def optimization_focus_decision(optimization_focused: bool) -> Dict[str, object]:
    """Decide the Vercel Skills optimization-focus decision.

    Mirrors Vercel's ``vercel-optimize`` skill: it focuses on
    performance optimization and improvements.

    Args:
        optimization_focused: whether the skill is optimization-focused.

    Returns:
        A dict: ``{"focus", "reason"}``.
    """
    if optimization_focused:
        return {"focus": "optimization",
                "reason": "skill is optimization-focused; it targets performance improvements"}
    return {"focus": "general",
            "reason": "skill is not optimization-focused; it targets a general domain"}


def audit_focus_decision(audit_focused: bool) -> Dict[str, object]:
    """Decide the Vercel Skills audit-focus decision.

    Mirrors Vercel's audit skills: a metrics-first audit inspects the
    app and produces a prioritized list of improvements.

    Args:
        audit_focused: whether the skill is audit-focused.

    Returns:
        A dict: ``{"focus", "reason"}``.
    """
    if audit_focused:
        return {"focus": "audit",
                "reason": "skill is audit-focused; it inspects the app and produces prioritized improvements"}
    return {"focus": "general",
            "reason": "skill is not audit-focused; it targets a general domain"}


def cost_audit_decision(cost_focused: bool) -> Dict[str, object]:
    """Decide the Vercel Skills cost-audit decision.

    Mirrors Vercel's vercel-optimize: the audit covers cost, including
    billing opportunities and function usage, alongside performance.

    Args:
        cost_focused: whether the audit is cost-focused.

    Returns:
        A dict: ``{"cost_focused", "reason"}``.
    """
    if cost_focused:
        return {"cost_focused": True,
                "reason": "audit is cost-focused; billing and function usage are covered"}
    return {"cost_focused": False,
            "reason": "audit is not cost-focused; cost and billing are not covered"}


def route_investigation_decision(route_focused: bool) -> Dict[str, object]:
    """Decide the Vercel Skills route-investigation decision.

    Mirrors Vercel's vercel-optimize: after collecting metrics, the
    audit investigates only the routes and files those metrics point to.

    Args:
        route_focused: whether the investigation is route-focused.

    Returns:
        A dict: ``{"route_focused", "reason"}``.
    """
    if route_focused:
        return {"route_focused": True,
                "reason": "investigation is route-focused; only metric-pointed routes are inspected"}
    return {"route_focused": False,
            "reason": "investigation is not route-focused; it inspects broadly"}


def reliability_audit_decision(reliability_focused: bool) -> Dict[str, object]:
    """Decide the Vercel Skills reliability-audit decision.

    Mirrors Vercel's vercel-optimize: the audit covers reliability
    alongside cost, performance, caching, and function usage.

    Args:
        reliability_focused: whether the audit is reliability-focused.

    Returns:
        A dict: ``{"reliability_focused", "reason"}``.
    """
    if reliability_focused:
        return {"reliability_focused": True,
                "reason": "audit is reliability-focused; reliability is covered"}
    return {"reliability_focused": False,
            "reason": "audit is not reliability-focused; reliability is not covered"}


def rule_category_decision(category: str) -> Dict[str, object]:
    """Decide the rule_category_decision decision.

Mirrors Vercel's skills: each skill's rules are grouped into
prioritized categories.

    Args:
        category: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "waterfalls": "Eliminating waterfalls is a critical category",
        "bundle": "Bundle size optimization is a critical category",
        "accessibility": "Accessibility is a core web-design category",
        "typography": "Typography is a writing-guidelines category",
    }
    key = category.strip().lower()
    return {"category": key,
            "reason": choices.get(key, "unrecognised rule category; general review used")}



def audit_sequence_decision(sequenced: bool) -> Dict[str, object]:
    """Decide the audit_sequence_decision decision.

Mirrors Vercel's optimize skill: it collects metrics first, then
investigates only the routes the metrics point to.

    Args:
        sequenced: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if sequenced:
        return {"sequenced": True,
                "reason": "audit collects metrics first, then investigates pointed routes"}
    return {"sequenced": False,
            "reason": "audit investigates without a metrics-first sequence"}



def content_type_decision(ctype: str) -> Dict[str, object]:
    """Decide the content_type_decision decision.

Mirrors Vercel's writing guidelines: content is typed as tutorial,
how-to, reference or conceptual.

    Args:
        ctype: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "tutorial": "tutorial content type",
        "how_to": "how-to content type",
        "reference": "reference content type",
        "conceptual": "conceptual content type",
    }
    key = ctype.strip().lower()
    return {"content_type": key,
            "reason": choices.get(key, "unrecognised content type; general prose review")}


def react_native_category_decision(grouped: bool) -> Dict[str, object]:
    """Decide the react_native_category_decision decision.

Mirrors Vercel's react-native-guidelines: rules are grouped across
performance, architecture and platform categories.

    Args:
        grouped: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if grouped:
        return {"grouped": True,
                "reason": "react-native rules grouped across performance, architecture and platform"}
    return {"grouped": False,
            "reason": "react-native rules not grouped by category"}



def web_design_category_decision(covered: bool) -> Dict[str, object]:
    """Decide the web_design_category_decision decision.

Mirrors Vercel's web-design-guidelines: 100+ rules across
accessibility, performance and UX categories.

    Args:
        covered: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if covered:
        return {"covered": True,
                "reason": "web-design rules cover accessibility, performance and UX"}
    return {"covered": False,
            "reason": "web-design rules not covering the core categories"}



def writing_handbook_decision(audited: bool) -> Dict[str, object]:
    """Decide the writing_handbook_decision decision.

Mirrors Vercel's writing-guidelines: prose is audited against the
writing handbook.

    Args:
        audited: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if audited:
        return {"audited": True,
                "reason": "prose audited against the writing handbook"}
    return {"audited": False,
            "reason": "prose not audited against the writing handbook"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class VercelSkillsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_vercel_skills_code(text: str) -> VercelSkillsReview:
    """Review a Vercel Skills concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return VercelSkillsReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: VercelSkillsReview) -> str:
    """Render a VercelSkillsReview as a short deterministic report."""
    lines = [f"Vercel Skills review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
