"""Continuous Learning v2 patterns core (S504).

Deterministic, stdlib-only model of ECC's `continuous-learning-v2`
skill: the instinct-based learning system that observes sessions via
PreToolUse/PostToolUse hooks, creates atomic instincts with confidence
scoring (0.3-0.9), and evolves them into skills/commands/agents with
project-scoped storage (v2.1) and global promotion. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> learning area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (global-only storage, no confidence scoring, no scope
  isolation, hook duplication, stale instincts, over-promotion,
  instinct without evidence);
* ``ContinuousLearningV2Review`` / ``review_continuous_learning_v2_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_MODEL", "AREA_OBSERVATION", "AREA_SCOPE", "AREA_CONFIDENCE", "AREA_EVOLUTION",
    "AREA_PROMOTION", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ContinuousLearningV2Review", "review_continuous_learning_v2_code",
    "format_review",
"continuous_learning_v2_patterns_instinct_model_decision", "continuous_learning_v2_patterns_observation_hooks_decision", "continuous_learning_v2_patterns_project_scope_decision", "continuous_learning_v2_patterns_confidence_scoring_decision", "continuous_learning_v2_patterns_evolution_decision", "continuous_learning_v2_patterns_promotion_decision", "continuous_learning_v2_patterns_anti_global_only_storage_decision", "continuous_learning_v2_patterns_anti_no_confidence_decision", "continuous_learning_v2_patterns_anti_no_scope_isolation_decision", "continuous_learning_v2_patterns_anti_hook_duplication_decision", "continuous_learning_v2_patterns_anti_stale_instincts_decision", "continuous_learning_v2_patterns_anti_over_promotion_decision", "continuous_learning_v2_patterns_anti_no_evidence_decision", ]

AREA_MODEL = "instinct_model"
AREA_OBSERVATION = "observation_hooks"
AREA_SCOPE = "project_scope"
AREA_CONFIDENCE = "confidence_scoring"
AREA_EVOLUTION = "evolution"
AREA_PROMOTION = "promotion"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODEL: "Instinct model: atomic trigger+action with domain tags and evidence",
    AREA_OBSERVATION: "Observation hooks: PreToolUse/PostToolUse capture (100% reliable)",
    AREA_SCOPE: "Project scope: project-scoped instincts isolated by project hash",
    AREA_CONFIDENCE: "Confidence scoring: 0.3 tentative to 0.9 near-certain weighted",
    AREA_EVOLUTION: "Evolution: instincts cluster into skills, commands, or agents",
    AREA_PROMOTION: "Promotion: project instincts promoted to global after 2+ projects",
}

IDIOMS: Dict[str, str] = {
    AREA_MODEL: "Keep instincts atomic: one trigger, one action, evidence-backed",
    AREA_OBSERVATION: "Capture via PreToolUse/PostToolUse hooks, never probabilistic skills",
    AREA_SCOPE: "Isolate instincts per project; detect the project before storing",
    AREA_CONFIDENCE: "Weight every instinct 0.3-0.9 and decay on contradiction",
    AREA_EVOLUTION: "Cluster related instincts into skills/commands/agents via /evolve",
    AREA_PROMOTION: "Promote to global only when seen in 2+ projects",
}


def _global_only_storage(code: str) -> bool:
    return bool(re.search(r"(?i)(instinct|storage|store)", code)) and bool(
        re.search(r"(?i)(global\w*\s*only|global.?scope.?only|everything.*global)", code)
    ) and not bool(re.search(r"(?i)(project.?scoped|project.?isolation|scoped.*per.?project)", code))


def _no_confidence(code: str) -> bool:
    return bool(re.search(r"(?i)(instinct|learned)", code)) and bool(
        re.search(r"(?i)(no.?confidence|without.*confidence|unweighted)", code)
    ) and not bool(re.search(r"(?i)(0\.\d|has.*confidence|with.*confidence.*score|confidence.*range)", code))


def _no_scope_isolation(code: str) -> bool:
    return bool(re.search(r"(?i)(instinct|learned|storage|scope|project)", code)) and bool(
        re.search(r"(?i)(cross.?project|contamination|leaks?.*project)", code)
    ) and not bool(re.search(r"(?i)(with\s+isolation|isolated.*scope|scope.?aware|with\s+project.?isolation)", code))


def _hook_duplication(code: str) -> bool:
    return bool(re.search(r"(?i)(hook|observe)", code)) and bool(
        re.search(r"(?i)(duplicate|twice|double.?execution)", code)
    ) and not bool(re.search(r"(?i)(plugin|single.?registration|remove.*duplicate)", code))


def _stale_instincts(code: str) -> bool:
    return bool(re.search(r"(?i)(instinct)", code)) and bool(
        re.search(r"(?i)(stale|old|outdated|contradicted)", code)
    ) and not bool(re.search(r"(?i)(decay|refresh|update|evolve)", code))


def _over_promotion(code: str) -> bool:
    return bool(re.search(r"(?i)(promot)", code)) and bool(
        re.search(r"(?i)(every|all|unbounded|too.?early)", code)
    ) and not bool(re.search(r"(?i)(2.?projects|seen.?in|threshold|criteria)", code))


def _no_evidence(code: str) -> bool:
    return bool(re.search(r"(?i)(instinct)", code)) and bool(
        re.search(r"(?i)(no.?evidence|without.*evidence|guess)", code)
    ) and not bool(re.search(r"(?i)(with\s+evidence|evidence.?backed|observed.*evidence|session.?observation)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "global_only_storage": "Instincts stored globally only, risking cross-project mixing",
    "no_confidence": "Instincts without confidence scoring",
    "no_scope_isolation": "Cross-project contamination with no scope isolation",
    "hook_duplication": "Observation hooks registered twice causing double execution",
    "stale_instincts": "Instincts left stale or contradicted without decay",
    "over_promotion": "Promoting instincts to global before the 2-project rule",
    "no_evidence": "Instincts created without session-observation evidence",
}
_ANTI_CHECKS = {
    "global_only_storage": _global_only_storage,
    "no_confidence": _no_confidence,
    "no_scope_isolation": _no_scope_isolation,
    "hook_duplication": _hook_duplication,
    "stale_instincts": _stale_instincts,
    "over_promotion": _over_promotion,
    "no_evidence": _no_evidence,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_MODEL: ("instinct model", "instinct", "atomic behavior"),
        AREA_OBSERVATION: ("observation hooks", "pretooluse", "posttooluse", "observe"),
        AREA_SCOPE: ("project scope", "project-scoped", "scope isolation"),
        AREA_CONFIDENCE: ("confidence scoring", "confidence", "weighted"),
        AREA_EVOLUTION: ("evolution", "evolve", "cluster into skills"),
        AREA_PROMOTION: ("promotion", "promote", "global scope"),
    }
    for area in (AREA_MODEL, AREA_OBSERVATION, AREA_SCOPE, AREA_CONFIDENCE, AREA_EVOLUTION, AREA_PROMOTION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MODEL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_MODEL])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def continuous_learning_v2_patterns_instinct_model_decision(ok: bool) -> dict:
    """Decide the instinct_model decision.

    Grounded in the continuous_learning_v2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"instinct_model": bool, "reason": str}``.
    """
    if ok:
        return {"instinct_model": True, "reason": "Keep instincts atomic: one trigger, one action, evidence-backed"}
    return {"instinct_model": False, "reason": "the instinct_model idiom is not satisfied"}
def continuous_learning_v2_patterns_observation_hooks_decision(ok: bool) -> dict:
    """Decide the observation_hooks decision.

    Grounded in the continuous_learning_v2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"observation_hooks": bool, "reason": str}``.
    """
    if ok:
        return {"observation_hooks": True, "reason": "Capture via PreToolUse/PostToolUse hooks, never probabilistic skills"}
    return {"observation_hooks": False, "reason": "the observation_hooks idiom is not satisfied"}
def continuous_learning_v2_patterns_project_scope_decision(ok: bool) -> dict:
    """Decide the project_scope decision.

    Grounded in the continuous_learning_v2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"project_scope": bool, "reason": str}``.
    """
    if ok:
        return {"project_scope": True, "reason": "Isolate instincts per project; detect the project before storing"}
    return {"project_scope": False, "reason": "the project_scope idiom is not satisfied"}
def continuous_learning_v2_patterns_confidence_scoring_decision(ok: bool) -> dict:
    """Decide the confidence_scoring decision.

    Grounded in the continuous_learning_v2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"confidence_scoring": bool, "reason": str}``.
    """
    if ok:
        return {"confidence_scoring": True, "reason": "Weight every instinct 0.3-0.9 and decay on contradiction"}
    return {"confidence_scoring": False, "reason": "the confidence_scoring idiom is not satisfied"}
def continuous_learning_v2_patterns_evolution_decision(ok: bool) -> dict:
    """Decide the evolution decision.

    Grounded in the continuous_learning_v2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evolution": bool, "reason": str}``.
    """
    if ok:
        return {"evolution": True, "reason": "Cluster related instincts into skills/commands/agents via /evolve"}
    return {"evolution": False, "reason": "the evolution idiom is not satisfied"}
def continuous_learning_v2_patterns_promotion_decision(ok: bool) -> dict:
    """Decide the promotion decision.

    Grounded in the continuous_learning_v2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"promotion": bool, "reason": str}``.
    """
    if ok:
        return {"promotion": True, "reason": "Promote to global only when seen in 2+ projects"}
    return {"promotion": False, "reason": "the promotion idiom is not satisfied"}
def continuous_learning_v2_patterns_anti_global_only_storage_decision(clean: bool) -> dict:
    """Decide the continuous_learning_v2_patterns anti-global_only_storage decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Instincts stored globally only, risking cross-project mixing"}
    return {"clean": False, "reason": "anti-pattern present: Instincts stored globally only, risking cross-project mixing"}
def continuous_learning_v2_patterns_anti_no_confidence_decision(clean: bool) -> dict:
    """Decide the continuous_learning_v2_patterns anti-no_confidence decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Instincts without confidence scoring"}
    return {"clean": False, "reason": "anti-pattern present: Instincts without confidence scoring"}
def continuous_learning_v2_patterns_anti_no_scope_isolation_decision(clean: bool) -> dict:
    """Decide the continuous_learning_v2_patterns anti-no_scope_isolation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Cross-project contamination with no scope isolation"}
    return {"clean": False, "reason": "anti-pattern present: Cross-project contamination with no scope isolation"}
def continuous_learning_v2_patterns_anti_hook_duplication_decision(clean: bool) -> dict:
    """Decide the continuous_learning_v2_patterns anti-hook_duplication decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Observation hooks registered twice causing double execution"}
    return {"clean": False, "reason": "anti-pattern present: Observation hooks registered twice causing double execution"}
def continuous_learning_v2_patterns_anti_stale_instincts_decision(clean: bool) -> dict:
    """Decide the continuous_learning_v2_patterns anti-stale_instincts decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Instincts left stale or contradicted without decay"}
    return {"clean": False, "reason": "anti-pattern present: Instincts left stale or contradicted without decay"}
def continuous_learning_v2_patterns_anti_over_promotion_decision(clean: bool) -> dict:
    """Decide the continuous_learning_v2_patterns anti-over_promotion decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Promoting instincts to global before the 2-project rule"}
    return {"clean": False, "reason": "anti-pattern present: Promoting instincts to global before the 2-project rule"}
def continuous_learning_v2_patterns_anti_no_evidence_decision(clean: bool) -> dict:
    """Decide the continuous_learning_v2_patterns anti-no_evidence decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Instincts created without session-observation evidence"}
    return {"clean": False, "reason": "anti-pattern present: Instincts created without session-observation evidence"}


@dataclass(frozen=True)
class ContinuousLearningV2Review:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_continuous_learning_v2_code(code: str) -> ContinuousLearningV2Review:
    area = classify_pattern_area(code)
    return ContinuousLearningV2Review(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ContinuousLearningV2Review) -> str:
    lines = ["# Continuous Learning v2 Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
