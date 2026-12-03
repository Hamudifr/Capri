"""Intent-Driven Development patterns core (S692).

Deterministic, stdlib-only model of ECC's `intent-driven-development` skill: Turning ambiguous or high-impact changes into scoped, verifiable acceptance criteria before or alongside implementation The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (ceremony, unverifiable_ac, over_asking, skip_context, no_risk_review, stale_handoff);
* ``IntentDrivenDevelopmentReview`` / ``review_intent_driven_development_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_INSPECT", "AREA_DEPTH", "AREA_QUESTIONS", "AREA_CRITERIA", "AREA_RISK", "AREA_HANDOFF",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "context_coverage", "depth_decision", "question_decision",
    "acceptance_criterion_valid", "risk_review_required",
    "handoff_reconciled", "business_constraint_classify",
    "IntentDrivenDevelopmentReview", "review_intent_driven_development_code", "format_review",
]

AREA_INSPECT = "context_inspection"
AREA_DEPTH = "depth_selection"
AREA_QUESTIONS = "minimal_questions"
AREA_CRITERIA = "observable_criteria"
AREA_RISK = "risk_review"
AREA_HANDOFF = "handoff_artifacts"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INSPECT: 'Context inspection: read repo, docs, schemas, and test infrastructure first',
    AREA_DEPTH: 'Depth selection: choose Quick Capture or Full Acceptance Brief by risk',
    AREA_QUESTIONS: 'Minimal questions: ask only what cannot be inferred and materially changes scope',
    AREA_CRITERIA: 'Observable criteria: write AC-NNN with starting condition, trigger, and outcome',
    AREA_RISK: 'Risk review: review security, data, migration, and integration risks',
    AREA_HANDOFF: 'Handoff artifacts: prepare verifiable handoffs, reconcile current state',
}

IDIOMS: Dict[str, str] = {
    AREA_INSPECT: 'Inspect context first before asking any question',
    AREA_DEPTH: 'Choose depth based on the risk profile',
    AREA_QUESTIONS: 'Ask only questions that cannot be inferred',
    AREA_CRITERIA: 'Write observable acceptance criteria with starting conditions',
    AREA_RISK: 'Review risks for high-impact changes',
    AREA_HANDOFF: 'Prepare handoffs with reconciled current state',
}

ANTI_PATTERNS: Dict[str, str] = {
    'ceremony': 'Turn specification into ceremony',
    'unverifiable_ac': 'Write unverifiable acceptance criteria',
    'over_asking': 'Ask questions whose answers are inferable',
    'skip_context': 'Ask before inspecting context',
    'no_risk_review': 'Skip risk review for high-impact changes',
    'stale_handoff': 'Handoff without reconciling current state',
}

def _check_ceremony(code: str) -> bool:
    if not re.search(r"specification\ turned\ into\ unnecessary\ ceremony\ instead\ of\ useful\ criteria", code, re.IGNORECASE):
        return False
    return not re.search(r"\bacceptance\ criteria\ written\ without\ ceremony\b", code, re.IGNORECASE)

def _check_unverifiable_ac(code: str) -> bool:
    if not re.search(r"acceptance\ criteria\ written\ that\ cannot\ be\ verified\ or\ tested", code, re.IGNORECASE):
        return False
    return not re.search(r"\bacceptance\ criteria\ written\ to\ be\ observable\ and\ verifiable\b", code, re.IGNORECASE)

def _check_over_asking(code: str) -> bool:
    if not re.search(r"questions\ asked\ whose\ answers\ can\ be\ inferred\ from\ context", code, re.IGNORECASE):
        return False
    return not re.search(r"\bonly\ questions\ asked\ that\ cannot\ be\ inferred\ from\ context\b", code, re.IGNORECASE)

def _check_skip_context(code: str) -> bool:
    if not re.search(r"questions\ asked\ before\ inspecting\ the\ available\ context", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcontext\ inspected\ before\ asking\ any\ question\b", code, re.IGNORECASE)

def _check_no_risk_review(code: str) -> bool:
    if not re.search(r"risk\ review\ skipped\ for\ high-impact\ security\ data\ or\ migration\ changes", code, re.IGNORECASE):
        return False
    return not re.search(r"\brisk\ review\ performed\ for\ all\ high-impact\ changes\b", code, re.IGNORECASE)

def _check_stale_handoff(code: str) -> bool:
    if not re.search(r"handoff\ prepared\ without\ reconciling\ the\ current\ issue\ state", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhandoff\ prepared\ with\ reconciled\ current\ state\ and\ evidence\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'ceremony': _check_ceremony,
    'unverifiable_ac': _check_unverifiable_ac,
    'over_asking': _check_over_asking,
    'skip_context': _check_skip_context,
    'no_risk_review': _check_no_risk_review,
    'stale_handoff': _check_stale_handoff
}

_CLASSIFY_SIGNALS = {
    AREA_INSPECT: ['context inspection', 'read repo', 'inspect context', 'docs schemas'],
    AREA_DEPTH: ['depth selection', 'quick capture', 'full acceptance brief', 'risk profile'],
    AREA_QUESTIONS: ['minimal questions', 'ask only', 'cannot be inferred', 'materially changes scope'],
    AREA_CRITERIA: ['observable criteria', 'ac-nnn', 'starting condition', 'verifiable criteria'],
    AREA_RISK: ['risk review', 'security data migration', 'high-impact changes', 'risk profile'],
    AREA_HANDOFF: ['handoff artifacts', 'verifiable handoffs', 'reconcile current', 'handoff'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_INSPECT, AREA_DEPTH, AREA_QUESTIONS, AREA_CRITERIA, AREA_RISK, AREA_HANDOFF):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_INSPECT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INSPECT])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


# --- Executable distillations (S756 deepening) ---------------------------
# Deterministic decision functions grounded in the ECC intent-driven-development
# skill's operating rules. Each maps a concern in one pattern area to a computed
# decision, so the discipline is a guard you can run rather than prose.

# The technical context source categories the skill says to inspect first,
# each with the alias keywords that count as covering it.
_CONTEXT_CATEGORIES = {
    "repo": ("repo", "repository"),
    "docs": ("docs", "documentation"),
    "schemas": ("schema", "schemas"),
    "tests": ("test", "tests", "test infrastructure"),
}

# Risk signals that trigger a Full Acceptance Brief (security, data, migration,
# cross-system, compliance, cost, or a requested handoff).
_FULL_BRIEF_TRIGGERS = ("security", "privacy", "data", "migration",
                        "cross-system", "compliance", "cost", "handoff",
                        "ambiguous", "external")

# Risk areas that require an explicit risk review / user confirmation.
_BLOCKING_RISK_AREAS = ("security", "privacy", "data", "migration",
                        "compatibility", "api", "cost", "external",
                        "destructive", "compliance")

# Vague terms the skill forbids in acceptance criteria without observable
# evidence (word-boundary matched so "security" is not flagged as "secure").
_VAGUE_TERMS = ("correctly", "securely", "fast", "intuitive", "robust", "secure")

# Business/product constraint keywords that must never be inferred from code.
_BUSINESS_KEYWORDS = ("pricing", "tier", "limit", "sla", "retention",
                      "compliance", "regulatory", "priority", "target user",
                      "business rule", "contractual", "quota")


def context_coverage(inspected_sources):
    """Assess whether context inspection covered the required technical sources.

    Mirrors the skill's "inspect the repository, docs, schemas, and test
    infrastructure first" rule.

    Args:
        inspected_sources: the context sources inspected (strings).

    Returns:
        A dict: ``{"covered", "missing", "inspected"}``.
    """
    inspected = {str(s).lower() for s in inspected_sources}
    covered, missing = [], []
    for category, aliases in _CONTEXT_CATEGORIES.items():
        # A category is covered if any inspected source mentions any alias.
        if any(any(alias in s for s in inspected) for alias in aliases):
            covered.append(category)
        else:
            missing.append(category)
    return {"covered": sorted(covered), "missing": sorted(missing),
            "covered_all": not missing}


def depth_decision(risk_signals):
    """Choose Quick Capture or Full Acceptance Brief from the risk profile.

    Mirrors the skill's "Choose The Depth": Full Brief for security, data,
    migration, cross-system, compliance, cost, or handoff; Quick Capture for
    low/moderate-risk changes.

    Args:
        risk_signals: the risk signals present (strings).

    Returns:
        A dict: ``{"depth", "triggers", "reason"}`` where depth is
        ``"full_acceptance_brief"`` or ``"quick_capture"``.
    """
    signals = {str(s).lower() for s in risk_signals}
    triggers = sorted(signals & set(_FULL_BRIEF_TRIGGERS))
    if triggers:
        return {"depth": "full_acceptance_brief", "triggers": triggers,
                "reason": "high-impact risk signals require a full brief"}
    return {"depth": "quick_capture", "triggers": [],
            "reason": "low or moderate risk permits quick capture"}


def question_decision(question, inferable=False, material=True):
    """Decide whether a question should be asked.

    Mirrors the skill's "ask only questions whose answers cannot be inferred
    and that materially change scope or behavior."

    Args:
        question: the question text.
        inferable: whether the answer can be inferred from context.
        material: whether the answer materially changes scope or behavior.

    Returns:
        A dict: ``{"ask", "reason"}``.
    """
    if inferable:
        return {"ask": False, "reason": "answer can be inferred from context"}
    if not material:
        return {"ask": False, "reason": "does not materially change scope or behavior"}
    return {"ask": True, "reason": "answer cannot be inferred and materially changes scope"}


def acceptance_criterion_valid(criterion):
    """Validate an acceptance criterion against the skill's Pass/Fail rubric.

    A criterion must have a scenario/starting condition, an action/trigger, an
    expected observable result, and a named verification method, and must not
    use vague terms without observable evidence.

    Args:
        criterion: the AC text.

    Returns:
        A dict: ``{"valid", "vague", "missing", "reason"}``.
    """
    c = criterion.lower()
    has_scenario = any(k in c for k in ("scenario", "starting condition", "given ", "when "))
    has_action = any(k in c for k in ("action", "trigger", "click", "on ", "when "))
    has_expected = "expected" in c
    has_verification = any(k in c for k in ("verification", "test", "check", "review",
                                            "manual", "automated", "integration"))
    vague = []
    for term in _VAGUE_TERMS:
        if re.search(r"\b" + re.escape(term) + r"\b", c):
            vague.append(term)
    missing = []
    if not has_scenario:
        missing.append("scenario")
    if not has_action:
        missing.append("action")
    if not has_expected:
        missing.append("expected")
    if not has_verification:
        missing.append("verification")
    if vague:
        return {"valid": False, "vague": vague, "missing": missing,
                "reason": "vague terms without observable evidence"}
    if missing:
        return {"valid": False, "vague": [], "missing": missing,
                "reason": "missing required parts: " + ", ".join(missing)}
    return {"valid": True, "vague": [], "missing": [],
            "reason": "observable and verifiable"}


def risk_review_required(risk_signals):
    """Decide whether a risk review / user confirmation is required.

    Mirrors the skill's rule that explicit confirmation is required when an
    unresolved decision could create material security exposure, data loss,
    irreversible migration, contractual/API breakage, cost, or destructive action.

    Args:
        risk_signals: the risk signals present (strings).

    Returns:
        A dict: ``{"required", "risk_areas"}``.
    """
    signals = {str(s).lower() for s in risk_signals}
    areas = sorted(signals & set(_BLOCKING_RISK_AREAS))
    return {"required": bool(areas), "risk_areas": areas}


def handoff_reconciled(claimed_complete, verified_evidence):
    """Decide whether a handoff is reconciled against verified evidence.

    Mirrors the skill's rule that verified progress must be supported by checked
    evidence, not merely by a completion claim.

    Args:
        claimed_complete: phases claimed complete.
        verified_evidence: phases with checked evidence.

    Returns:
        A dict: ``{"ready", "verified", "unverified"}``.
    """
    claimed = {str(c).lower() for c in claimed_complete}
    verified = {str(v).lower() for v in verified_evidence}
    unverified = sorted(claimed - verified)
    return {"ready": not unverified,
            "verified": sorted(claimed & verified),
            "unverified": unverified}


def business_constraint_classify(fact):
    """Classify a "discovered fact" as technical or a business constraint.

    Mirrors the skill's operating rule that business/product constraints must
    be supplied by the user or a product artifact, never inferred from code.

    Args:
        fact: the discovered-fact statement.

    Returns:
        A dict: ``{"kind", "keywords", "treatment"}`` where kind is
        ``"business_constraint"`` or ``"technical_fact"``.
    """
    t = str(fact).lower()
    hit = [k for k in _BUSINESS_KEYWORDS if k in t]
    if hit:
        return {"kind": "business_constraint", "keywords": hit,
                "treatment": "supplied or assumed, never inferred from code"}
    return {"kind": "technical_fact", "keywords": [],
            "treatment": "discoverable from repository"}


@dataclass(frozen=True)
class IntentDrivenDevelopmentReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_intent_driven_development_code(code: str) -> IntentDrivenDevelopmentReview:
    area = classify_pattern_area(code)
    return IntentDrivenDevelopmentReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: IntentDrivenDevelopmentReview) -> str:
    lines = ["# Intent-Driven Development Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
