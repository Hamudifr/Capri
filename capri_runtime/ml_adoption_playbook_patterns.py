"""Deterministic pattern rules for the ml-adoption-playbook skill (S623).

Adopts the ml-adoption-playbook ECC skill: adding machine learning to a
non-ML codebase — problem framing, data readiness, architectural
decoupling, baseline implementation, and MLOps handoff.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_FRAMING", "AREA_DATA", "AREA_ARCH", "AREA_MODEL", "AREA_HANDOFF",
    "AREA_WORKFLOW",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MlAdoptionPlaybookReview", "review_ml_adoption_playbook_code",
    "format_review",
"ml_adoption_playbook_patterns_problem_framing_decision", "ml_adoption_playbook_patterns_data_readiness_decision", "ml_adoption_playbook_patterns_architecture_decoupling_decision", "ml_adoption_playbook_patterns_model_implementation_decision", "ml_adoption_playbook_patterns_handoff_mlops_decision", "ml_adoption_playbook_patterns_agent_workflow_decision", "ml_adoption_playbook_patterns_anti_heuristic_skipped_decision", "ml_adoption_playbook_patterns_anti_leakage_unchecked_decision", "ml_adoption_playbook_patterns_anti_tight_coupling_decision", "ml_adoption_playbook_patterns_anti_pseudocode_only_decision", "ml_adoption_playbook_patterns_anti_no_evaluation_script_decision", "ml_adoption_playbook_patterns_anti_skip_clarification_decision", ]

AREA_FRAMING = "problem_framing"
AREA_DATA = "data_readiness"
AREA_ARCH = "architecture_decoupling"
AREA_MODEL = "model_implementation"
AREA_HANDOFF = "handoff_mlops"
AREA_WORKFLOW = "agent_workflow"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FRAMING: "Problem framing: heuristic check, business metric, and mistake budget before model code",
    AREA_DATA: "Data readiness: audit sources, define a data contract, and prevent leakage",
    AREA_ARCH: "Architectural decoupling: API boundary, fallback mechanisms, and feature flags",
    AREA_MODEL: "Model implementation: start simple, reproducible, with automated evidence",
    AREA_HANDOFF: "MLOps handoff: experiment tracking, model registry, and CI/CD evaluation",
    AREA_WORKFLOW: "Agent workflow: clarify first, draft contracts, write interfaces before training loops",
}

IDIOMS: Dict[str, str] = {
    AREA_FRAMING: "Frame the why and how with a metric and a mistake budget before writing model code",
    AREA_DATA: "Audit data, define the contract, and prevent leakage before training",
    AREA_ARCH: "Decouple the model behind an API or service with fallbacks and flags",
    AREA_MODEL: "Build a reproducible baseline with tests for transforms and inference",
    AREA_HANDOFF: "Hand off to MLOps with experiment tracking and CI evaluation",
    AREA_WORKFLOW: "Ask, draft, decouple, then implement — in that order",
}


def _heuristic_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(heuristic|rule.?based|simple)", code)) and bool(
        re.search(r"(?i)(heuristic.*skipped|rule.?based.*check.*skipped|simple.*solution.*ignored)", code)
    ) and not bool(re.search(r"(?i)(heuristic.*checked|rule.?based.*tried)", code))


def _leakage_unchecked(code: str) -> bool:
    return bool(re.search(r"(?i)(leakage|data.?split|train.?test)", code)) and bool(
        re.search(r"(?i)(leakage.*not.*checked|data.*split.*leaks|future.*information.*leaks)", code)
    ) and not bool(re.search(r"(?i)(leakage.*prevented|split.*checked)", code))


def _tight_coupling(code: str) -> bool:
    return bool(re.search(r"(?i)(coupling|inference|business.?logic)", code)) and bool(
        re.search(r"(?i)(tightly.*coupled|inference.*embedded.*in.*logic|model.*inlined.*in.*handler)", code)
    ) and not bool(re.search(r"(?i)(decoupled|api.*boundary|service.*boundary)", code))


def _pseudocode_only(code: str) -> bool:
    return bool(re.search(r"(?i)(code|scaffold|script)", code)) and bool(
        re.search(r"(?i)(pseudocode.*only|illustration.*instead.*of.*code|no.*runnable.*code)", code)
    ) and not bool(re.search(r"(?i)(runnable|runs|tested)", code))


def _no_evaluation_script(code: str) -> bool:
    return bool(re.search(r"(?i)(model|evaluation|baseline)", code)) and bool(
        re.search(r"(?i)(no.*evaluation.*script|model.*accepted.*without.*eval|baseline.*comparison.*missing)", code)
    ) and not bool(re.search(r"(?i)(evaluation.*script|baseline.*comparison)", code))


def _skip_clarification(code: str) -> bool:
    return bool(re.search(r"(?i)(clarify|question|phase)", code)) and bool(
        re.search(r"(?i)(skip.*clarifying.*questions|phase.*1.*skipped|clarify.*before.*architecture.*ignored)", code)
    ) and not bool(re.search(r"(?i)(clarifying.*questions.*asked|phase.*1.*completed)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "heuristic_skipped": "The simple heuristic check is skipped before choosing ML",
    "leakage_unchecked": "Data leakage is not checked in the proposed data split",
    "tight_coupling": "Model inference is tightly coupled to core business logic",
    "pseudocode_only": "Only pseudocode is delivered instead of runnable code",
    "no_evaluation_script": "A model is accepted without an evaluation script against a baseline",
    "skip_clarification": "Clarifying questions are skipped before proposing architectures",
}

_ANTI_CHECKS = {
    "heuristic_skipped": _heuristic_skipped,
    "leakage_unchecked": _leakage_unchecked,
    "tight_coupling": _tight_coupling,
    "pseudocode_only": _pseudocode_only,
    "no_evaluation_script": _no_evaluation_script,
    "skip_clarification": _skip_clarification,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_FRAMING: ("framing", "metric", "mistake budget", "feasibility"),
        AREA_DATA: ("data", "leakage", "contract", "split"),
        AREA_ARCH: ("decoupl", "architecture", "api boundary", "fallback", "feature flag"),
        AREA_MODEL: ("model", "training", "baseline", "reproducib"),
        AREA_HANDOFF: ("mlops", "handoff", "experiment tracking", "ci/cd"),
        AREA_WORKFLOW: ("agent workflow", "clarify", "draft", "order"),
    }
    for area in (AREA_FRAMING, AREA_DATA, AREA_ARCH, AREA_MODEL,
                 AREA_HANDOFF, AREA_WORKFLOW):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_FRAMING


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_FRAMING])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def ml_adoption_playbook_patterns_problem_framing_decision(ok: bool) -> dict:
    """Decide the problem_framing decision.

    Grounded in the ml_adoption_playbook_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"problem_framing": bool, "reason": str}``.
    """
    if ok:
        return {"problem_framing": True, "reason": "Frame the why and how with a metric and a mistake budget before writing model code"}
    return {"problem_framing": False, "reason": "the problem_framing idiom is not satisfied"}
def ml_adoption_playbook_patterns_data_readiness_decision(ok: bool) -> dict:
    """Decide the data_readiness decision.

    Grounded in the ml_adoption_playbook_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_readiness": bool, "reason": str}``.
    """
    if ok:
        return {"data_readiness": True, "reason": "Audit data, define the contract, and prevent leakage before training"}
    return {"data_readiness": False, "reason": "the data_readiness idiom is not satisfied"}
def ml_adoption_playbook_patterns_architecture_decoupling_decision(ok: bool) -> dict:
    """Decide the architecture_decoupling decision.

    Grounded in the ml_adoption_playbook_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"architecture_decoupling": bool, "reason": str}``.
    """
    if ok:
        return {"architecture_decoupling": True, "reason": "Decouple the model behind an API or service with fallbacks and flags"}
    return {"architecture_decoupling": False, "reason": "the architecture_decoupling idiom is not satisfied"}
def ml_adoption_playbook_patterns_model_implementation_decision(ok: bool) -> dict:
    """Decide the model_implementation decision.

    Grounded in the ml_adoption_playbook_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"model_implementation": bool, "reason": str}``.
    """
    if ok:
        return {"model_implementation": True, "reason": "Build a reproducible baseline with tests for transforms and inference"}
    return {"model_implementation": False, "reason": "the model_implementation idiom is not satisfied"}
def ml_adoption_playbook_patterns_handoff_mlops_decision(ok: bool) -> dict:
    """Decide the handoff_mlops decision.

    Grounded in the ml_adoption_playbook_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"handoff_mlops": bool, "reason": str}``.
    """
    if ok:
        return {"handoff_mlops": True, "reason": "Hand off to MLOps with experiment tracking and CI evaluation"}
    return {"handoff_mlops": False, "reason": "the handoff_mlops idiom is not satisfied"}
def ml_adoption_playbook_patterns_agent_workflow_decision(ok: bool) -> dict:
    """Decide the agent_workflow decision.

    Grounded in the ml_adoption_playbook_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"agent_workflow": bool, "reason": str}``.
    """
    if ok:
        return {"agent_workflow": True, "reason": "Ask, draft, decouple, then implement \u2014 in that order"}
    return {"agent_workflow": False, "reason": "the agent_workflow idiom is not satisfied"}
def ml_adoption_playbook_patterns_anti_heuristic_skipped_decision(clean: bool) -> dict:
    """Decide the ml_adoption_playbook_patterns anti-heuristic_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The simple heuristic check is skipped before choosing ML"}
    return {"clean": False, "reason": "anti-pattern present: The simple heuristic check is skipped before choosing ML"}
def ml_adoption_playbook_patterns_anti_leakage_unchecked_decision(clean: bool) -> dict:
    """Decide the ml_adoption_playbook_patterns anti-leakage_unchecked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Data leakage is not checked in the proposed data split"}
    return {"clean": False, "reason": "anti-pattern present: Data leakage is not checked in the proposed data split"}
def ml_adoption_playbook_patterns_anti_tight_coupling_decision(clean: bool) -> dict:
    """Decide the ml_adoption_playbook_patterns anti-tight_coupling decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Model inference is tightly coupled to core business logic"}
    return {"clean": False, "reason": "anti-pattern present: Model inference is tightly coupled to core business logic"}
def ml_adoption_playbook_patterns_anti_pseudocode_only_decision(clean: bool) -> dict:
    """Decide the ml_adoption_playbook_patterns anti-pseudocode_only decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Only pseudocode is delivered instead of runnable code"}
    return {"clean": False, "reason": "anti-pattern present: Only pseudocode is delivered instead of runnable code"}
def ml_adoption_playbook_patterns_anti_no_evaluation_script_decision(clean: bool) -> dict:
    """Decide the ml_adoption_playbook_patterns anti-no_evaluation_script decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A model is accepted without an evaluation script against a baseline"}
    return {"clean": False, "reason": "anti-pattern present: A model is accepted without an evaluation script against a baseline"}
def ml_adoption_playbook_patterns_anti_skip_clarification_decision(clean: bool) -> dict:
    """Decide the ml_adoption_playbook_patterns anti-skip_clarification decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Clarifying questions are skipped before proposing architectures"}
    return {"clean": False, "reason": "anti-pattern present: Clarifying questions are skipped before proposing architectures"}


@dataclass(frozen=True)
class MlAdoptionPlaybookReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ml_adoption_playbook_code(code: str) -> MlAdoptionPlaybookReview:
    area = classify_pattern_area(code)
    return MlAdoptionPlaybookReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: MlAdoptionPlaybookReview) -> str:
    lines = [
        "# ML Adoption Playbook Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
