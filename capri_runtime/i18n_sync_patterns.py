"""i18n Sync patterns core (S691).

Deterministic, stdlib-only model of ECC's `i18n-sync` skill: Translating and synchronizing application JSON locale files using source-key usage, project terminology, and focused validation The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (orphan_keys, missing_translation, inconsistent_terminology, manual_sync, unvalidated_source, stale_keys);
* ``i18nSyncReview`` / ``review_i18n_sync_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SOURCE", "AREA_TERMS", "AREA_SYNC", "AREA_VALIDATION", "AREA_MISSING", "AREA_STALE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "i18nSyncReview", "review_i18n_sync_code", "format_review",
"i18n_sync_patterns_source_key_usage_decision", "i18n_sync_patterns_terminology_management_decision", "i18n_sync_patterns_translation_sync_decision", "i18n_sync_patterns_focused_validation_decision", "i18n_sync_patterns_missing_keys_decision", "i18n_sync_patterns_stale_translations_decision", "i18n_sync_patterns_anti_orphan_keys_decision", "i18n_sync_patterns_anti_missing_translation_decision", "i18n_sync_patterns_anti_inconsistent_terminology_decision", "i18n_sync_patterns_anti_manual_sync_decision", "i18n_sync_patterns_anti_unvalidated_source_decision", "i18n_sync_patterns_anti_stale_keys_decision", ]

AREA_SOURCE = "source_key_usage"
AREA_TERMS = "terminology_management"
AREA_SYNC = "translation_sync"
AREA_VALIDATION = "focused_validation"
AREA_MISSING = "missing_keys"
AREA_STALE = "stale_translations"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SOURCE: 'Source key usage: track source keys, detect usage, and manage key lifecycle',
    AREA_TERMS: 'Terminology management: glossary, consistent terms, and project-specific vocabulary',
    AREA_SYNC: 'Translation sync: synchronize locale files across languages',
    AREA_VALIDATION: 'Focused validation: validate translations without over-checking',
    AREA_MISSING: 'Missing keys: detect and report untranslated keys',
    AREA_STALE: 'Stale translations: prune outdated keys and detect drift',
}

IDIOMS: Dict[str, str] = {
    AREA_SOURCE: 'Track source key usage across locale files',
    AREA_TERMS: 'Maintain a glossary for consistent terminology',
    AREA_SYNC: 'Synchronize locale files across all languages',
    AREA_VALIDATION: 'Validate translations with focused checks',
    AREA_MISSING: 'Detect and report missing translation keys',
    AREA_STALE: 'Prune stale translations and detect drift',
}

ANTI_PATTERNS: Dict[str, str] = {
    'orphan_keys': 'Unused keys in locale files',
    'missing_translation': 'Keys without translations',
    'inconsistent_terminology': 'Inconsistent translations of the same term',
    'manual_sync': 'Manually sync locale files',
    'unvalidated_source': 'Add keys without validating source',
    'stale_keys': 'Leave stale translations',
}

def _check_orphan_keys(code: str) -> bool:
    if not re.search(r"unused\ keys\ left\ in\ locale\ files\ without\ cleanup", code, re.IGNORECASE):
        return False
    return not re.search(r"\bunused\ keys\ pruned\ from\ locale\ files\b", code, re.IGNORECASE)

def _check_missing_translation(code: str) -> bool:
    if not re.search(r"keys\ present\ in\ source\ but\ missing\ translations", code, re.IGNORECASE):
        return False
    return not re.search(r"\ball\ keys\ translated\ across\ every\ locale\b", code, re.IGNORECASE)

def _check_inconsistent_terminology(code: str) -> bool:
    if not re.search(r"same\ term\ translated\ inconsistently\ across\ locales", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconsistent\ terms\ maintained\ through\ a\ glossary\b", code, re.IGNORECASE)

def _check_manual_sync(code: str) -> bool:
    if not re.search(r"locale\ files\ synced\ manually\ instead\ of\ through\ tooling", code, re.IGNORECASE):
        return False
    return not re.search(r"\blocale\ files\ synchronized\ through\ automated\ tooling\b", code, re.IGNORECASE)

def _check_unvalidated_source(code: str) -> bool:
    if not re.search(r"keys\ added\ without\ validating\ the\ source\ string", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsource\ strings\ validated\ before\ adding\ keys\b", code, re.IGNORECASE)

def _check_stale_keys(code: str) -> bool:
    if not re.search(r"stale\ translations\ left\ in\ locale\ files", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstale\ translations\ pruned\ and\ drift\ detected\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'orphan_keys': _check_orphan_keys,
    'missing_translation': _check_missing_translation,
    'inconsistent_terminology': _check_inconsistent_terminology,
    'manual_sync': _check_manual_sync,
    'unvalidated_source': _check_unvalidated_source,
    'stale_keys': _check_stale_keys
}

_CLASSIFY_SIGNALS = {
    AREA_SOURCE: ['source key usage', 'track source keys', 'key usage', 'source keys'],
    AREA_TERMS: ['terminology management', 'glossary', 'consistent terms', 'project vocabulary'],
    AREA_SYNC: ['translation sync', 'synchronize locale', 'locale files', 'sync across languages'],
    AREA_VALIDATION: ['focused validation', 'validate translations', 'validation checks'],
    AREA_MISSING: ['missing keys', 'untranslated keys', 'detect missing', 'report missing'],
    AREA_STALE: ['stale translations', 'prune outdated', 'drift detection', 'stale keys'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SOURCE, AREA_TERMS, AREA_SYNC, AREA_VALIDATION, AREA_MISSING, AREA_STALE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SOURCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SOURCE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def i18n_sync_patterns_source_key_usage_decision(ok: bool) -> dict:
    """Decide the source_key_usage decision.

    Grounded in the i18n_sync_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"source_key_usage": bool, "reason": str}``.
    """
    if ok:
        return {"source_key_usage": True, "reason": "Track source key usage across locale files"}
    return {"source_key_usage": False, "reason": "the source_key_usage idiom is not satisfied"}
def i18n_sync_patterns_terminology_management_decision(ok: bool) -> dict:
    """Decide the terminology_management decision.

    Grounded in the i18n_sync_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"terminology_management": bool, "reason": str}``.
    """
    if ok:
        return {"terminology_management": True, "reason": "Maintain a glossary for consistent terminology"}
    return {"terminology_management": False, "reason": "the terminology_management idiom is not satisfied"}
def i18n_sync_patterns_translation_sync_decision(ok: bool) -> dict:
    """Decide the translation_sync decision.

    Grounded in the i18n_sync_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"translation_sync": bool, "reason": str}``.
    """
    if ok:
        return {"translation_sync": True, "reason": "Synchronize locale files across all languages"}
    return {"translation_sync": False, "reason": "the translation_sync idiom is not satisfied"}
def i18n_sync_patterns_focused_validation_decision(ok: bool) -> dict:
    """Decide the focused_validation decision.

    Grounded in the i18n_sync_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"focused_validation": bool, "reason": str}``.
    """
    if ok:
        return {"focused_validation": True, "reason": "Validate translations with focused checks"}
    return {"focused_validation": False, "reason": "the focused_validation idiom is not satisfied"}
def i18n_sync_patterns_missing_keys_decision(ok: bool) -> dict:
    """Decide the missing_keys decision.

    Grounded in the i18n_sync_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"missing_keys": bool, "reason": str}``.
    """
    if ok:
        return {"missing_keys": True, "reason": "Detect and report missing translation keys"}
    return {"missing_keys": False, "reason": "the missing_keys idiom is not satisfied"}
def i18n_sync_patterns_stale_translations_decision(ok: bool) -> dict:
    """Decide the stale_translations decision.

    Grounded in the i18n_sync_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"stale_translations": bool, "reason": str}``.
    """
    if ok:
        return {"stale_translations": True, "reason": "Prune stale translations and detect drift"}
    return {"stale_translations": False, "reason": "the stale_translations idiom is not satisfied"}
def i18n_sync_patterns_anti_orphan_keys_decision(clean: bool) -> dict:
    """Decide the i18n_sync_patterns anti-orphan_keys decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Unused keys in locale files"}
    return {"clean": False, "reason": "anti-pattern present: Unused keys in locale files"}
def i18n_sync_patterns_anti_missing_translation_decision(clean: bool) -> dict:
    """Decide the i18n_sync_patterns anti-missing_translation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Keys without translations"}
    return {"clean": False, "reason": "anti-pattern present: Keys without translations"}
def i18n_sync_patterns_anti_inconsistent_terminology_decision(clean: bool) -> dict:
    """Decide the i18n_sync_patterns anti-inconsistent_terminology decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Inconsistent translations of the same term"}
    return {"clean": False, "reason": "anti-pattern present: Inconsistent translations of the same term"}
def i18n_sync_patterns_anti_manual_sync_decision(clean: bool) -> dict:
    """Decide the i18n_sync_patterns anti-manual_sync decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Manually sync locale files"}
    return {"clean": False, "reason": "anti-pattern present: Manually sync locale files"}
def i18n_sync_patterns_anti_unvalidated_source_decision(clean: bool) -> dict:
    """Decide the i18n_sync_patterns anti-unvalidated_source decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Add keys without validating source"}
    return {"clean": False, "reason": "anti-pattern present: Add keys without validating source"}
def i18n_sync_patterns_anti_stale_keys_decision(clean: bool) -> dict:
    """Decide the i18n_sync_patterns anti-stale_keys decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Leave stale translations"}
    return {"clean": False, "reason": "anti-pattern present: Leave stale translations"}


@dataclass(frozen=True)
class i18nSyncReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_i18n_sync_code(code: str) -> i18nSyncReview:
    area = classify_pattern_area(code)
    return i18nSyncReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: i18nSyncReview) -> str:
    lines = ["# i18n Sync Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
