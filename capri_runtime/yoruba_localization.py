"""Yoruba localization testing core (S369).

Deterministic, stdlib-only model of ECC's yoruba-localization-testing skill:
testing Yoruba (yo) and English bilingual interfaces for tone marks,
underdots, Unicode normalization, translation fallback, and accessibility. The
adoptable deterministic core is the **text-normalization, classification,
fallback, and validation machinery**:

* ``normalize_text`` / ``same_normalized_text`` - NFC canonical comparison
  (ẹ́ == ẹ + combining acute) without stripping tones/underdots from visible
  text;
* ``YORUBA_CHARS`` / ``has_yoruba_diacritics`` - the distinct Yoruba letters
  ẹ, ọ, ṣ and tone-marked vowels;
* ``classify_text`` - yo / en / mixed classification;
* ``translate`` - locale lookup with explicit English fallback for missing
  keys (never silently fabricating strings);
* ``check_fallback`` / ``validate_placeholders`` - missing-translation detection
  and interpolation-field preservation (identifiers are code contracts);
* ``audit_localization`` / ``format_report`` - run the checks over a set of
  localized strings and render the findings report.

The module models the decision/validation structure; human native-speaker
review remains required for meaning, naturalness, and tone.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

__all__ = [
    "YORUBA_CHARS",
    "LOCALE_YO",
    "LOCALE_EN",
    "normalize_text",
    "same_normalized_text",
    "has_yoruba_diacritics",
    "classify_text",
    "translate",
    "check_fallback",
    "validate_placeholders",
    "LocalizationFinding",
    "audit_localization",
    "format_report",
]

LOCALE_YO = "yo"
LOCALE_EN = "en"

# Distinct Yoruba letters and tone-marked vowels (single code points).
YORUBA_CHARS = "ẹọṣáàéèíìóòúù"

# Combining marks that, appended to ẹ/ọ, form tone-marked variants.
_COMBINING_ACUTE = "́"
_COMBINING_GRAVE = "̀"


def normalize_text(text: str) -> str:
    """Normalize text to NFC for canonical comparison/storage.

    Does NOT strip tones or underdots from the visible text — normalization is
    for comparison only.
    """
    return unicodedata.normalize("NFC", text)


def same_normalized_text(a: str, b: str) -> bool:
    """Check canonical Unicode equivalence after NFC normalization.

    `ẹ́` (precomposed or ẹ + combining acute) equals itself canonically;
    `ẹ` does not equal `e` (distinct Yoruba letters).
    """
    return normalize_text(a) == normalize_text(b)


def has_yoruba_diacritics(text: str) -> bool:
    """Detect the presence of Yoruba diacritics (ẹ, ọ, ṣ, tone marks)."""
    normalized = normalize_text(text)
    return any(ch in YORUBA_CHARS for ch in normalized)


def classify_text(text: str) -> str:
    """Classify text as ``yo``, ``en``, or ``mixed``.

    Yoruba uses the Latin alphabet plus diacritics, so ASCII letters alone do
    not indicate English. Text with Yoruba diacritics is ``yo``; it is
    ``mixed`` only when a substantial ASCII-only word (length >= 3) is present
    alongside Yoruba diacritics, signalling an embedded English word.
    """
    has_yo = has_yoruba_diacritics(text)
    if not has_yo:
        return LOCALE_EN
    # Mixed: Yoruba diacritics plus a standalone ASCII-only word (e.g. "app").
    if re.search(r"\b[A-Za-z]{3,}\b", text):
        return "mixed"
    return LOCALE_YO


def translate(
    locale: str,
    key: str,
    dictionaries: Dict[str, Dict[str, str]],
) -> str:
    """Translate a key for a locale with explicit English fallback.

    Looks up the key in the locale dictionary; if missing (or the locale is
    absent), falls back to the ``en`` dictionary. Never fabricates a string.
    """
    table = dictionaries.get(locale, {})
    if key in table:
        return table[key]
    en_table = dictionaries.get(LOCALE_EN, {})
    return en_table.get(key, key)


def check_fallback(
    key: str,
    dictionaries: Dict[str, Dict[str, str]],
) -> bool:
    """Whether a key falls back to English (i.e. has no yo translation)."""
    yo_table = dictionaries.get(LOCALE_YO, {})
    return key not in yo_table


def validate_placeholders(text: str, expected_fields: Sequence[str]) -> List[str]:
    """Check that interpolation fields are preserved in a localized string.

    Placeholders and message keys are code contracts: identifiers must not be
    translated or removed. Returns a list of missing field names (empty when
    all present).
    """
    missing: List[str] = []
    for field_name in expected_fields:
        if f"{{{field_name}}}" not in text:
            missing.append(field_name)
    return missing


@dataclass(frozen=True)
class LocalizationFinding:
    """One localization audit finding."""

    key: str
    check: str
    detail: str
    severity: str = "MEDIUM"


def audit_localization(
    keys: Sequence[str],
    dictionaries: Dict[str, Dict[str, str]],
    expected_fields: Optional[Dict[str, Sequence[str]]] = None,
) -> List[LocalizationFinding]:
    """Run the deterministic localization checks over a set of keys.

    Checks: missing-translation fallback (per key), placeholder preservation
    (when expected fields are supplied), and visible-text tone preservation
    (a yo translation must not have stripped diacritics compared to its
    source). Returns a list of findings (empty when a check passes).
    """
    findings: List[LocalizationFinding] = []
    expected_fields = expected_fields or {}
    yo_table = dictionaries.get(LOCALE_YO, {})
    en_table = dictionaries.get(LOCALE_EN, {})

    for key in keys:
        if check_fallback(key, dictionaries):
            findings.append(
                LocalizationFinding(
                    key, "missing_translation",
                    f"'{key}' falls back to English (no yo translation)",
                )
            )
        yo_text = yo_table.get(key, "")
        if yo_text and key in en_table and en_table[key]:
            # Tone preservation: a yo translation that dropped diacritics
            # relative to a yo source is flagged.
            if not has_yoruba_diacritics(yo_text) and has_yoruba_diacritics(
                en_table[key]
            ):
                findings.append(
                    LocalizationFinding(
                        key, "tone_stripped",
                        f"'{key}' yo translation lost Yoruba diacritics",
                        "HIGH",
                    )
                )
        for field_name in expected_fields.get(key, ()):
            if f"{{{field_name}}}" not in yo_text:
                findings.append(
                    LocalizationFinding(
                        key, "placeholder_missing",
                        f"'{key}' missing interpolation field {field_name}",
                    )
                )
    return findings


def format_report(findings: Sequence[LocalizationFinding]) -> str:
    """Render the localization audit report."""
    lines = ["# Yoruba Localization Audit", ""]
    if not findings:
        lines.append("No localization findings. All checks passed.")
        return "\n".join(lines) + "\n"
    lines.append(f"## Findings ({len(findings)})")
    lines.append("")
    for f in findings:
        lines.append(f"- [{f.severity}] {f.check} ({f.key}) — {f.detail}")
    lines.append("")
    lines.append("## Note")
    lines.append(
        "Passing these checks does not substitute for fluent Yoruba review of "
        "meaning, naturalness, tone, and dialect-sensitive content."
    )
    return "\n".join(lines) + "\n"
