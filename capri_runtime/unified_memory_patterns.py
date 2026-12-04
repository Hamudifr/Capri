"""Deterministic pattern rules for the unified-memory skill (S652).

Adopts the unified-memory ECC skill: ECC's Memory Vault — one place to
record durable cross-session facts, organizational knowledge, and user
preferences with evidence-tied scoping, explicit recall semantics,
and a strict privacy boundary.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_SCOPE", "AREA_SAVE", "AREA_RECALL", "AREA_CORRECT",
    "AREA_LEGACY", "AREA_PRIVACY",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "UnifiedMemoryReview", "review_unified_memory_code", "format_review",
"unified_memory_patterns_scope_selection_decision", "unified_memory_patterns_memory_saving_decision", "unified_memory_patterns_recall_semantics_decision", "unified_memory_patterns_correction_history_decision", "unified_memory_patterns_legacy_merge_decision", "unified_memory_patterns_privacy_boundary_decision", "unified_memory_patterns_anti_wrong_scope_decision", "unified_memory_patterns_anti_transcript_blob_saved_decision", "unified_memory_patterns_anti_recall_as_certainty_decision", "unified_memory_patterns_anti_overwrite_corrections_decision", "unified_memory_patterns_anti_secrets_stored_decision", "unified_memory_patterns_anti_synthetic_preferences_decision", ]

AREA_SCOPE = "scope_selection"
AREA_SAVE = "memory_saving"
AREA_RECALL = "recall_semantics"
AREA_CORRECT = "correction_history"
AREA_LEGACY = "legacy_merge"
AREA_PRIVACY = "privacy_boundary"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCOPE: "Scope selection: pick the project, team, or user scope and confirm the right one before saving",
    AREA_SAVE: "Memory saving: save high-signal facts and knowledge with clear titles and evidence metadata",
    AREA_RECALL: "Recall semantics: search and return evidence not certainty, with supersede-over-delete defaults",
    AREA_CORRECT: "Correction history: preserve corrections rather than overwriting them, using supersede entries",
    AREA_LEGACY: "Legacy merge: migrate free-form notes into memory while cleaning up old scratch files",
    AREA_PRIVACY: "Privacy boundary: never store secrets, tokens, or sensitive personal data in memory",
}

IDIOMS: Dict[str, str] = {
    AREA_SCOPE: "Pick the right scope (project, team, or user) and confirm before saving",
    AREA_SAVE: "Save high-signal facts and knowledge with clear titles and evidence metadata",
    AREA_RECALL: "Return evidence, not certainty, with supersede-over-delete defaults",
    AREA_CORRECT: "Preserve corrections with supersede entries instead of overwriting them",
    AREA_LEGACY: "Migrate free-form notes into memory and clean up legacy scratch files",
    AREA_PRIVACY: "Never store secrets, tokens, or sensitive personal data in memory",
}


def _wrong_scope(code: str) -> bool:
    return bool(re.search(r"(?i)(scope|memory)", code)) and bool(
        re.search(r"(?i)(wrong.*scope.*used|save.*without.*scope.*check|scope.*ignored.*when.*saving)", code)
    ) and not bool(re.search(r"(?i)(scope.*confirmed|scope.*checked)", code))


def _transcript_blob_saved(code: str) -> bool:
    return bool(re.search(r"(?i)(transcript|memory|save)", code)) and bool(
        re.search(r"(?i)(transcript.*blob.*saved|whole.*transcript.*stored|conversation.*dump.*saved)", code)
    ) and not bool(re.search(r"(?i)(high.?signal.*only|summarised.*entries)", code))


def _recall_as_certainty(code: str) -> bool:
    return bool(re.search(r"(?i)(recall|evidence|certainty)", code)) and bool(
        re.search(r"(?i)(recall.*presented.*as.*certainty|recall.*without.*evidence|search.*returns.*certainty)", code)
    ) and not bool(re.search(r"(?i)(evidence.*returned|incomplete.*flagged)", code))


def _overwrite_corrections(code: str) -> bool:
    return bool(re.search(r"(?i)(correct|supersede|overwrite)", code)) and bool(
        re.search(r"(?i)(corrections.*overwritten|supersede.*skipped|history.*overwritten)", code)
    ) and not bool(re.search(r"(?i)(supersede.*entries|corrections.*preserved)", code))


def _secrets_stored(code: str) -> bool:
    return bool(re.search(r"(?i)(secret|token|memory)", code)) and bool(
        re.search(r"(?i)(secrets.*stored|tokens.*in.*memory|credentials.*persisted)", code)
    ) and not bool(re.search(r"(?i)(secrets.*excluded|never.*store.*secret)", code))


def _synthetic_preferences(code: str) -> bool:
    return bool(re.search(r"(?i)(preference|assume)", code)) and bool(
        re.search(r"(?i)(synthetic.*preferences|preferences.*fabricated|assumed.*preferences.*stored)", code)
    ) and not bool(re.search(r"(?i)(user.*confirmed|explicit.*preferences)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "wrong_scope": "Memory is saved under the wrong scope without a scope check",
    "transcript_blob_saved": "A whole transcript blob is saved instead of high-signal entries",
    "recall_as_certainty": "Recall results are presented as certainty instead of evidence",
    "overwrite_corrections": "Corrections overwrite history instead of being superseded",
    "secrets_stored": "Secrets, tokens, or credentials are persisted into memory",
    "synthetic_preferences": "Synthetic or assumed preferences are stored as user memory",
}

_ANTI_CHECKS = {
    "wrong_scope": _wrong_scope,
    "transcript_blob_saved": _transcript_blob_saved,
    "recall_as_certainty": _recall_as_certainty,
    "overwrite_corrections": _overwrite_corrections,
    "secrets_stored": _secrets_stored,
    "synthetic_preferences": _synthetic_preferences,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SCOPE: ("scope", "project", "team", "user scope"),
        AREA_SAVE: ("save", "storing", "fact", "knowledge"),
        AREA_RECALL: ("recall", "search", "evidence", "certainty"),
        AREA_CORRECT: ("correct", "supersede", "history"),
        AREA_LEGACY: ("legacy", "merge", "migration", "scratch"),
        AREA_PRIVACY: ("privacy", "secret", "token", "personal data"),
    }
    for area in (AREA_SCOPE, AREA_SAVE, AREA_RECALL, AREA_CORRECT,
                 AREA_LEGACY, AREA_PRIVACY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SCOPE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SCOPE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def unified_memory_patterns_scope_selection_decision(ok: bool) -> dict:
    """Decide the scope_selection decision.

    Grounded in the unified_memory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scope_selection": bool, "reason": str}``.
    """
    if ok:
        return {"scope_selection": True, "reason": "Pick the right scope (project, team, or user) and confirm before saving"}
    return {"scope_selection": False, "reason": "the scope_selection idiom is not satisfied"}
def unified_memory_patterns_memory_saving_decision(ok: bool) -> dict:
    """Decide the memory_saving decision.

    Grounded in the unified_memory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"memory_saving": bool, "reason": str}``.
    """
    if ok:
        return {"memory_saving": True, "reason": "Save high-signal facts and knowledge with clear titles and evidence metadata"}
    return {"memory_saving": False, "reason": "the memory_saving idiom is not satisfied"}
def unified_memory_patterns_recall_semantics_decision(ok: bool) -> dict:
    """Decide the recall_semantics decision.

    Grounded in the unified_memory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"recall_semantics": bool, "reason": str}``.
    """
    if ok:
        return {"recall_semantics": True, "reason": "Return evidence, not certainty, with supersede-over-delete defaults"}
    return {"recall_semantics": False, "reason": "the recall_semantics idiom is not satisfied"}
def unified_memory_patterns_correction_history_decision(ok: bool) -> dict:
    """Decide the correction_history decision.

    Grounded in the unified_memory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"correction_history": bool, "reason": str}``.
    """
    if ok:
        return {"correction_history": True, "reason": "Preserve corrections with supersede entries instead of overwriting them"}
    return {"correction_history": False, "reason": "the correction_history idiom is not satisfied"}
def unified_memory_patterns_legacy_merge_decision(ok: bool) -> dict:
    """Decide the legacy_merge decision.

    Grounded in the unified_memory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"legacy_merge": bool, "reason": str}``.
    """
    if ok:
        return {"legacy_merge": True, "reason": "Migrate free-form notes into memory and clean up legacy scratch files"}
    return {"legacy_merge": False, "reason": "the legacy_merge idiom is not satisfied"}
def unified_memory_patterns_privacy_boundary_decision(ok: bool) -> dict:
    """Decide the privacy_boundary decision.

    Grounded in the unified_memory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"privacy_boundary": bool, "reason": str}``.
    """
    if ok:
        return {"privacy_boundary": True, "reason": "Never store secrets, tokens, or sensitive personal data in memory"}
    return {"privacy_boundary": False, "reason": "the privacy_boundary idiom is not satisfied"}
def unified_memory_patterns_anti_wrong_scope_decision(clean: bool) -> dict:
    """Decide the unified_memory_patterns anti-wrong_scope decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Memory is saved under the wrong scope without a scope check"}
    return {"clean": False, "reason": "anti-pattern present: Memory is saved under the wrong scope without a scope check"}
def unified_memory_patterns_anti_transcript_blob_saved_decision(clean: bool) -> dict:
    """Decide the unified_memory_patterns anti-transcript_blob_saved decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A whole transcript blob is saved instead of high-signal entries"}
    return {"clean": False, "reason": "anti-pattern present: A whole transcript blob is saved instead of high-signal entries"}
def unified_memory_patterns_anti_recall_as_certainty_decision(clean: bool) -> dict:
    """Decide the unified_memory_patterns anti-recall_as_certainty decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Recall results are presented as certainty instead of evidence"}
    return {"clean": False, "reason": "anti-pattern present: Recall results are presented as certainty instead of evidence"}
def unified_memory_patterns_anti_overwrite_corrections_decision(clean: bool) -> dict:
    """Decide the unified_memory_patterns anti-overwrite_corrections decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Corrections overwrite history instead of being superseded"}
    return {"clean": False, "reason": "anti-pattern present: Corrections overwrite history instead of being superseded"}
def unified_memory_patterns_anti_secrets_stored_decision(clean: bool) -> dict:
    """Decide the unified_memory_patterns anti-secrets_stored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Secrets, tokens, or credentials are persisted into memory"}
    return {"clean": False, "reason": "anti-pattern present: Secrets, tokens, or credentials are persisted into memory"}
def unified_memory_patterns_anti_synthetic_preferences_decision(clean: bool) -> dict:
    """Decide the unified_memory_patterns anti-synthetic_preferences decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Synthetic or assumed preferences are stored as user memory"}
    return {"clean": False, "reason": "anti-pattern present: Synthetic or assumed preferences are stored as user memory"}


@dataclass(frozen=True)
class UnifiedMemoryReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_unified_memory_code(code: str) -> UnifiedMemoryReview:
    area = classify_pattern_area(code)
    return UnifiedMemoryReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: UnifiedMemoryReview) -> str:
    lines = [
        "# Unified Memory Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
