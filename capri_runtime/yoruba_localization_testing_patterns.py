"""Deterministic pattern rules for the yoruba-localization-testing skill (S656).

Adopts the yoruba-localization-testing ECC skill: QA testing Yoruba
(`yo`) localizations — proper orthography with diacritics, rendering
verification, semantic accuracy review, and the process for fixing and
verifying corrected localizations.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_ORTHOGRAPHY", "AREA_RENDERING", "AREA_SEMANTICS",
    "AREA_FALLBACK", "AREA_REVIEW", "AREA_REMEDIATION",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "YorubaLocalizationTestingReview", "review_yoruba_localization_testing_code",
    "format_review",
"yoruba_localization_testing_patterns_yoruba_orthography_decision", "yoruba_localization_testing_patterns_rendering_verification_decision", "yoruba_localization_testing_patterns_semantic_accuracy_decision", "yoruba_localization_testing_patterns_english_fallback_decision", "yoruba_localization_testing_patterns_fluent_speaker_review_decision", "yoruba_localization_testing_patterns_remediation_process_decision", "yoruba_localization_testing_patterns_anti_diacritics_stripped_decision", "yoruba_localization_testing_patterns_anti_placeholder_untranslated_decision", "yoruba_localization_testing_patterns_anti_auto_translation_shipped_decision", "yoruba_localization_testing_patterns_anti_rtl_layout_assumption_decision", "yoruba_localization_testing_patterns_anti_literal_translation_decision", "yoruba_localization_testing_patterns_anti_font_not_tested_decision", ]

AREA_ORTHOGRAPHY = "yoruba_orthography"
AREA_RENDERING = "rendering_verification"
AREA_SEMANTICS = "semantic_accuracy"
AREA_FALLBACK = "english_fallback"
AREA_REVIEW = "fluent_speaker_review"
AREA_REMEDIATION = "remediation_process"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ORTHOGRAPHY: "Yoruba orthography: verify diacritics (ẹ, ọ, ṣ) and do not strip tone marks for display",
    AREA_RENDERING: "Rendering verification: check pages, fonts, overflow, ligatures, and contrast for every language",
    AREA_SEMANTICS: "Semantic accuracy: review meaning for plural markers, idioms, and tone-sensitive forms",
    AREA_FALLBACK: "English fallback: use English for source strings with no reliable translation and handle empty strings",
    AREA_REVIEW: "Fluent speaker review: all Yoruba translations are reviewed by a fluent speaker before release",
    AREA_REMEDIATION: "Remediation process: use corrected strings, report and fix gaps, rerun visual checks",
}

IDIOMS: Dict[str, str] = {
    AREA_ORTHOGRAPHY: "Verify diacritics and never strip tone marks for display",
    AREA_RENDERING: "Check rendering, fonts, overflow, and contrast for every language",
    AREA_SEMANTICS: "Review meaning for plural markers, idioms, and tone-sensitive forms",
    AREA_FALLBACK: "Use English for strings with no reliable translation and handle empty strings",
    AREA_REVIEW: "Have a fluent speaker review all Yoruba before release",
    AREA_REMEDIATION: "Apply corrected strings, report and fix gaps, and rerun visual checks",
}


def _diacritics_stripped(code: str) -> bool:
    return bool(re.search(r"(?i)(diacritic|yo|orthograph)", code)) and bool(
        re.search(r"(?i)(diacritics.*stripped|tone.?marks.*stripped|diacritics.*removed.*for.*display)", code)
    ) and not bool(re.search(r"(?i)(diacritics.*kept|tone.?marks.*preserved)", code))


def _placeholder_untranslated(code: str) -> bool:
    return bool(re.search(r"(?i)(placeholder|untranslated|translation)", code)) and bool(
        re.search(r"(?i)(placeholder.*untranslated|untranslated.*placeholder.*shipped|placeholder.*left.*in.*yo)", code)
    ) and not bool(re.search(r"(?i)(placeholder.*resolved|translation.*provided)", code))


def _auto_translation_shipped(code: str) -> bool:
    return bool(re.search(r"(?i)(auto.?translation|machine|review)", code)) and bool(
        re.search(r"(?i)(auto.?translation.*shipped|unreviewed.*auto.?translation|shipped.*without.*review)", code)
    ) and not bool(re.search(r"(?i)(reviewed.*before.*release|fluent.*speaker)", code))


def _rtl_layout_assumption(code: str) -> bool:
    return bool(re.search(r"(?i)(layout|rtl|direction)", code)) and bool(
        re.search(r"(?i)(rtl.*layout.*assumed|layout.*assumed.*rtl|direction.*assumed.*for.*yo)", code)
    ) and not bool(re.search(r"(?i)(ltr.*for.*yo|direction.*correct)", code))


def _literal_translation(code: str) -> bool:
    return bool(re.search(r"(?i)(literal|idiom|translat)", code)) and bool(
        re.search(r"(?i)(literal.*translation.*used|translation.*word.?for.?word|idiom.*translated.*literally)", code)
    ) and not bool(re.search(r"(?i)(idiomatic.*translation|idioms.*localized)", code))


def _font_not_tested(code: str) -> bool:
    return bool(re.search(r"(?i)(font|render|glyph)", code)) and bool(
        re.search(r"(?i)(font.*not.*tested|rendering.*untested|glyphs.*not.*verified)", code)
    ) and not bool(re.search(r"(?i)(rendering.*checked|glyphs.*verified)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "diacritics_stripped": "Diacritics or tone marks are stripped for display",
    "placeholder_untranslated": "An untranslated placeholder is shipped in Yoruba",
    "auto_translation_shipped": "Unreviewed auto-translation is shipped",
    "rtl_layout_assumption": "An RTL layout or direction assumption is made for Yoruba",
    "literal_translation": "A literal word-for-word translation is used instead of an idiomatic one",
    "font_not_tested": "Fonts or rendering are not tested for Yoruba characters",
}

_ANTI_CHECKS = {
    "diacritics_stripped": _diacritics_stripped,
    "placeholder_untranslated": _placeholder_untranslated,
    "auto_translation_shipped": _auto_translation_shipped,
    "rtl_layout_assumption": _rtl_layout_assumption,
    "literal_translation": _literal_translation,
    "font_not_tested": _font_not_tested,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ORTHOGRAPHY: ("diacritic", "orthograph", "tone"),
        AREA_RENDERING: ("render", "font", "glyph", "overflow"),
        AREA_SEMANTICS: ("semantic", "meaning", "idiom", "plural"),
        AREA_FALLBACK: ("fallback", "english", "empty"),
        AREA_REVIEW: ("review", "speaker", "fluent"),
        AREA_REMEDIATION: ("remediation", "fix", "correct", "rerun"),
    }
    for area in (AREA_ORTHOGRAPHY, AREA_RENDERING, AREA_SEMANTICS,
                 AREA_FALLBACK, AREA_REVIEW, AREA_REMEDIATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ORTHOGRAPHY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ORTHOGRAPHY])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def yoruba_localization_testing_patterns_yoruba_orthography_decision(ok: bool) -> dict:
    """Decide the yoruba_orthography decision.

    Grounded in the yoruba_localization_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"yoruba_orthography": bool, "reason": str}``.
    """
    if ok:
        return {"yoruba_orthography": True, "reason": "Verify diacritics and never strip tone marks for display"}
    return {"yoruba_orthography": False, "reason": "the yoruba_orthography idiom is not satisfied"}
def yoruba_localization_testing_patterns_rendering_verification_decision(ok: bool) -> dict:
    """Decide the rendering_verification decision.

    Grounded in the yoruba_localization_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rendering_verification": bool, "reason": str}``.
    """
    if ok:
        return {"rendering_verification": True, "reason": "Check rendering, fonts, overflow, and contrast for every language"}
    return {"rendering_verification": False, "reason": "the rendering_verification idiom is not satisfied"}
def yoruba_localization_testing_patterns_semantic_accuracy_decision(ok: bool) -> dict:
    """Decide the semantic_accuracy decision.

    Grounded in the yoruba_localization_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"semantic_accuracy": bool, "reason": str}``.
    """
    if ok:
        return {"semantic_accuracy": True, "reason": "Review meaning for plural markers, idioms, and tone-sensitive forms"}
    return {"semantic_accuracy": False, "reason": "the semantic_accuracy idiom is not satisfied"}
def yoruba_localization_testing_patterns_english_fallback_decision(ok: bool) -> dict:
    """Decide the english_fallback decision.

    Grounded in the yoruba_localization_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"english_fallback": bool, "reason": str}``.
    """
    if ok:
        return {"english_fallback": True, "reason": "Use English for strings with no reliable translation and handle empty strings"}
    return {"english_fallback": False, "reason": "the english_fallback idiom is not satisfied"}
def yoruba_localization_testing_patterns_fluent_speaker_review_decision(ok: bool) -> dict:
    """Decide the fluent_speaker_review decision.

    Grounded in the yoruba_localization_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fluent_speaker_review": bool, "reason": str}``.
    """
    if ok:
        return {"fluent_speaker_review": True, "reason": "Have a fluent speaker review all Yoruba before release"}
    return {"fluent_speaker_review": False, "reason": "the fluent_speaker_review idiom is not satisfied"}
def yoruba_localization_testing_patterns_remediation_process_decision(ok: bool) -> dict:
    """Decide the remediation_process decision.

    Grounded in the yoruba_localization_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"remediation_process": bool, "reason": str}``.
    """
    if ok:
        return {"remediation_process": True, "reason": "Apply corrected strings, report and fix gaps, and rerun visual checks"}
    return {"remediation_process": False, "reason": "the remediation_process idiom is not satisfied"}
def yoruba_localization_testing_patterns_anti_diacritics_stripped_decision(clean: bool) -> dict:
    """Decide the yoruba_localization_testing_patterns anti-diacritics_stripped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Diacritics or tone marks are stripped for display"}
    return {"clean": False, "reason": "anti-pattern present: Diacritics or tone marks are stripped for display"}
def yoruba_localization_testing_patterns_anti_placeholder_untranslated_decision(clean: bool) -> dict:
    """Decide the yoruba_localization_testing_patterns anti-placeholder_untranslated decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: An untranslated placeholder is shipped in Yoruba"}
    return {"clean": False, "reason": "anti-pattern present: An untranslated placeholder is shipped in Yoruba"}
def yoruba_localization_testing_patterns_anti_auto_translation_shipped_decision(clean: bool) -> dict:
    """Decide the yoruba_localization_testing_patterns anti-auto_translation_shipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Unreviewed auto-translation is shipped"}
    return {"clean": False, "reason": "anti-pattern present: Unreviewed auto-translation is shipped"}
def yoruba_localization_testing_patterns_anti_rtl_layout_assumption_decision(clean: bool) -> dict:
    """Decide the yoruba_localization_testing_patterns anti-rtl_layout_assumption decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: An RTL layout or direction assumption is made for Yoruba"}
    return {"clean": False, "reason": "anti-pattern present: An RTL layout or direction assumption is made for Yoruba"}
def yoruba_localization_testing_patterns_anti_literal_translation_decision(clean: bool) -> dict:
    """Decide the yoruba_localization_testing_patterns anti-literal_translation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A literal word-for-word translation is used instead of an idiomatic one"}
    return {"clean": False, "reason": "anti-pattern present: A literal word-for-word translation is used instead of an idiomatic one"}
def yoruba_localization_testing_patterns_anti_font_not_tested_decision(clean: bool) -> dict:
    """Decide the yoruba_localization_testing_patterns anti-font_not_tested decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Fonts or rendering are not tested for Yoruba characters"}
    return {"clean": False, "reason": "anti-pattern present: Fonts or rendering are not tested for Yoruba characters"}


@dataclass(frozen=True)
class YorubaLocalizationTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_yoruba_localization_testing_code(code: str) -> YorubaLocalizationTestingReview:
    area = classify_pattern_area(code)
    return YorubaLocalizationTestingReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: YorubaLocalizationTestingReview) -> str:
    lines = [
        "# Yoruba Localization Testing Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
