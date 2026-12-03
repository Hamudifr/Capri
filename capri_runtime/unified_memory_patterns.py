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
]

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
