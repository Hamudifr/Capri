"""Blueprint patterns core (S565).

Deterministic, stdlib-only model of ECC's `blueprint` skill: turning a
one-line objective into a step-by-step construction plan for
multi-session, multi-agent engineering projects — one-PR-sized steps
with self-contained context briefs, a dependency graph with parallel
step detection, an adversarial review gate, and a plan mutation
protocol. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> blueprint area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (single-PR scope, no context brief, no review gate,
  no dependency graph, no rollback plan, no mutation protocol);
* ``BlueprintReview`` / ``review_blueprint_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SCOPE", "AREA_STEPS", "AREA_BRIEFS", "AREA_DEPS", "AREA_REVIEW", "AREA_MUTATION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BlueprintReview", "review_blueprint_code", "format_review",
"blueprint_patterns_scope_selection_decision", "blueprint_patterns_step_breakdown_decision", "blueprint_patterns_context_briefs_decision", "blueprint_patterns_dependency_graph_decision", "blueprint_patterns_review_gate_decision", "blueprint_patterns_mutation_protocol_decision", "blueprint_patterns_anti_single_pr_scope_decision", "blueprint_patterns_anti_no_context_brief_decision", "blueprint_patterns_anti_no_review_gate_decision", "blueprint_patterns_anti_no_dependency_graph_decision", "blueprint_patterns_anti_no_rollback_plan_decision", "blueprint_patterns_anti_no_mutation_protocol_decision", ]

AREA_SCOPE = "scope_selection"
AREA_STEPS = "step_breakdown"
AREA_BRIEFS = "context_briefs"
AREA_DEPS = "dependency_graph"
AREA_REVIEW = "review_gate"
AREA_MUTATION = "mutation_protocol"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCOPE: "Scope selection: confirm a multi-PR objective before planning; decline single-PR tasks",
    AREA_STEPS: "Step breakdown: one-PR-sized steps with verification commands and exit criteria",
    AREA_BRIEFS: "Context briefs: each step self-contained so a fresh agent can execute it cold",
    AREA_DEPS: "Dependency graph: edges, parallel/serial ordering, and parallel step detection",
    AREA_REVIEW: "Review gate: adversarial strongest-model review against checklist and anti-patterns",
    AREA_MUTATION: "Mutation protocol: formal split, insert, skip, reorder, abandon with audit trail",
}

IDIOMS: Dict[str, str] = {
    AREA_SCOPE: "Confirm the objective spans multiple PRs before planning",
    AREA_STEPS: "Break the objective into one-PR-sized steps with exit criteria",
    AREA_BRIEFS: "Give every step a self-contained context brief",
    AREA_DEPS: "Model dependencies and parallel steps explicitly",
    AREA_REVIEW: "Run an adversarial review gate before finalizing the plan",
    AREA_MUTATION: "Mutate plans through a formal protocol with an audit trail",
}


def _single_pr_scope(code: str) -> bool:
    return bool(re.search(r"(?i)(blueprint|plan|steps?)", code)) and bool(
        re.search(r"(?i)(single.*pr.*task|one.*pr.*no.*plan|task.*complete.*single.*pr)", code)
    ) and not bool(re.search(r"(?i)(multi.*pr|multiple.*prs|multi.*session)", code))


def _no_context_brief(code: str) -> bool:
    return bool(re.search(r"(?i)(step|plan|agent)", code)) and bool(
        re.search(r"(?i)(no.*context.*brief|step.*without.*brief|brief.*skipped)", code)
    ) and not bool(re.search(r"(?i)(context.*brief.*included|brief.*self.*contained)", code))


def _no_review_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(review|plan)", code)) and bool(
        re.search(r"(?i)(no.*adversarial.*review|review.*gate.*skipped|plan.*no.*review.*gate)", code)
    ) and not bool(re.search(r"(?i)(adversarial.*review.*run|review.*gate.*applied)", code))


def _no_dependency_graph(code: str) -> bool:
    return bool(re.search(r"(?i)(step|parallel|dependency)", code)) and bool(
        re.search(r"(?i)(no.*dependency.*graph|dependencies.*not.*mapped|parallel.*steps.*missing)", code)
    ) and not bool(re.search(r"(?i)(dependency.*graph.*built|parallel.*steps.*detected)", code))


def _no_rollback_plan(code: str) -> bool:
    return bool(re.search(r"(?i)(step|plan|rollback)", code)) and bool(
        re.search(r"(?i)(no.*rollback.*plan|rollback.*strategy.*missing|rollback.*not.*assigned)", code)
    ) and not bool(re.search(r"(?i)(rollback.*strategy.*assigned|rollback.*plan.*included)", code))


def _no_mutation_protocol(code: str) -> bool:
    return bool(re.search(r"(?i)(plan|mutation|step)", code)) and bool(
        re.search(r"(?i)(no.*mutation.*protocol|steps.*split.*no.*audit|reorder.*no.*protocol)", code)
    ) and not bool(re.search(r"(?i)(mutation.*protocol.*defined|audit.*trail.*recorded)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "single_pr_scope": "Using blueprint for a task completable in a single PR",
    "no_context_brief": "Producing steps without self-contained context briefs",
    "no_review_gate": "Finalizing a plan without the adversarial review gate",
    "no_dependency_graph": "Omitting the dependency graph and parallel step detection",
    "no_rollback_plan": "Assigning steps without a rollback strategy",
    "no_mutation_protocol": "Mutating the plan without a formal protocol and audit trail",
}
_ANTI_CHECKS = {
    "single_pr_scope": _single_pr_scope,
    "no_context_brief": _no_context_brief,
    "no_review_gate": _no_review_gate,
    "no_dependency_graph": _no_dependency_graph,
    "no_rollback_plan": _no_rollback_plan,
    "no_mutation_protocol": _no_mutation_protocol,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SCOPE: ("scope", "objective", "multi-pr", "multi-session", "when to use"),
        AREA_STEPS: ("step", "breakdown", "one-pr", "exit criteria"),
        AREA_BRIEFS: ("context brief", "brief", "cold start", "self-contained"),
        AREA_DEPS: ("dependency", "parallel", "graph", "ordering"),
        AREA_REVIEW: ("review", "adversarial", "gate", "checklist"),
        AREA_MUTATION: ("mutation", "split", "insert", "reorder", "audit trail"),
    }
    for area in (AREA_SCOPE, AREA_STEPS, AREA_BRIEFS, AREA_DEPS, AREA_REVIEW, AREA_MUTATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SCOPE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SCOPE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def blueprint_patterns_scope_selection_decision(ok: bool) -> dict:
    """Decide the scope_selection decision.

    Grounded in the blueprint_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scope_selection": bool, "reason": str}``.
    """
    if ok:
        return {"scope_selection": True, "reason": "Confirm the objective spans multiple PRs before planning"}
    return {"scope_selection": False, "reason": "the scope_selection idiom is not satisfied"}
def blueprint_patterns_step_breakdown_decision(ok: bool) -> dict:
    """Decide the step_breakdown decision.

    Grounded in the blueprint_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"step_breakdown": bool, "reason": str}``.
    """
    if ok:
        return {"step_breakdown": True, "reason": "Break the objective into one-PR-sized steps with exit criteria"}
    return {"step_breakdown": False, "reason": "the step_breakdown idiom is not satisfied"}
def blueprint_patterns_context_briefs_decision(ok: bool) -> dict:
    """Decide the context_briefs decision.

    Grounded in the blueprint_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"context_briefs": bool, "reason": str}``.
    """
    if ok:
        return {"context_briefs": True, "reason": "Give every step a self-contained context brief"}
    return {"context_briefs": False, "reason": "the context_briefs idiom is not satisfied"}
def blueprint_patterns_dependency_graph_decision(ok: bool) -> dict:
    """Decide the dependency_graph decision.

    Grounded in the blueprint_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_graph": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_graph": True, "reason": "Model dependencies and parallel steps explicitly"}
    return {"dependency_graph": False, "reason": "the dependency_graph idiom is not satisfied"}
def blueprint_patterns_review_gate_decision(ok: bool) -> dict:
    """Decide the review_gate decision.

    Grounded in the blueprint_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"review_gate": bool, "reason": str}``.
    """
    if ok:
        return {"review_gate": True, "reason": "Run an adversarial review gate before finalizing the plan"}
    return {"review_gate": False, "reason": "the review_gate idiom is not satisfied"}
def blueprint_patterns_mutation_protocol_decision(ok: bool) -> dict:
    """Decide the mutation_protocol decision.

    Grounded in the blueprint_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mutation_protocol": bool, "reason": str}``.
    """
    if ok:
        return {"mutation_protocol": True, "reason": "Mutate plans through a formal protocol with an audit trail"}
    return {"mutation_protocol": False, "reason": "the mutation_protocol idiom is not satisfied"}
def blueprint_patterns_anti_single_pr_scope_decision(clean: bool) -> dict:
    """Decide the blueprint_patterns anti-single_pr_scope decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using blueprint for a task completable in a single PR"}
    return {"clean": False, "reason": "anti-pattern present: Using blueprint for a task completable in a single PR"}
def blueprint_patterns_anti_no_context_brief_decision(clean: bool) -> dict:
    """Decide the blueprint_patterns anti-no_context_brief decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Producing steps without self-contained context briefs"}
    return {"clean": False, "reason": "anti-pattern present: Producing steps without self-contained context briefs"}
def blueprint_patterns_anti_no_review_gate_decision(clean: bool) -> dict:
    """Decide the blueprint_patterns anti-no_review_gate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Finalizing a plan without the adversarial review gate"}
    return {"clean": False, "reason": "anti-pattern present: Finalizing a plan without the adversarial review gate"}
def blueprint_patterns_anti_no_dependency_graph_decision(clean: bool) -> dict:
    """Decide the blueprint_patterns anti-no_dependency_graph decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting the dependency graph and parallel step detection"}
    return {"clean": False, "reason": "anti-pattern present: Omitting the dependency graph and parallel step detection"}
def blueprint_patterns_anti_no_rollback_plan_decision(clean: bool) -> dict:
    """Decide the blueprint_patterns anti-no_rollback_plan decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Assigning steps without a rollback strategy"}
    return {"clean": False, "reason": "anti-pattern present: Assigning steps without a rollback strategy"}
def blueprint_patterns_anti_no_mutation_protocol_decision(clean: bool) -> dict:
    """Decide the blueprint_patterns anti-no_mutation_protocol decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mutating the plan without a formal protocol and audit trail"}
    return {"clean": False, "reason": "anti-pattern present: Mutating the plan without a formal protocol and audit trail"}


@dataclass(frozen=True)
class BlueprintReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_blueprint_code(code: str) -> BlueprintReview:
    area = classify_pattern_area(code)
    return BlueprintReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: BlueprintReview) -> str:
    lines = ["# Blueprint Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
