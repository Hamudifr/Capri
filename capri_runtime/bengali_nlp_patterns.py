"""Bengali NLP patterns core (S563).

Deterministic, stdlib-only model of ECC's `bengali-nlp` skill:
Bengali language processing — Unicode normalization (NFC), grapheme
cluster counting, Unicode digit handling, collation, zero-width
character hygiene, and storage encoding (utf8mb4). The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> bengali NLP area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (ascii transliteration, code-point counting, isdigit
  used as ASCII, ZWNJ/ZWJ stripped, no NFC normalization, latin1
  storage);
* ``BengaliNlpReview`` / ``review_bengali_nlp_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_NORMALIZE", "AREA_COUNTING", "AREA_DIGITS", "AREA_COLLATION",
    "AREA_ZERO_WIDTH", "AREA_STORAGE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BengaliNlpReview", "review_bengali_nlp_code", "format_review",
"bengali_nlp_patterns_unicode_normalization_decision", "bengali_nlp_patterns_grapheme_counting_decision", "bengali_nlp_patterns_digit_handling_decision", "bengali_nlp_patterns_collation_sorting_decision", "bengali_nlp_patterns_zero_width_hygiene_decision", "bengali_nlp_patterns_storage_encoding_decision", "bengali_nlp_patterns_anti_ascii_transliteration_decision", "bengali_nlp_patterns_anti_code_point_counting_decision", "bengali_nlp_patterns_anti_isdigit_ascii_decision", "bengali_nlp_patterns_anti_zwnj_stripped_decision", "bengali_nlp_patterns_anti_no_nfc_decision", "bengali_nlp_patterns_anti_latin_storage_decision", ]

AREA_NORMALIZE = "unicode_normalization"
AREA_COUNTING = "grapheme_counting"
AREA_DIGITS = "digit_handling"
AREA_COLLATION = "collation_sorting"
AREA_ZERO_WIDTH = "zero_width_hygiene"
AREA_STORAGE = "storage_encoding"

PATTERN_AREAS: Dict[str, str] = {
    AREA_NORMALIZE: "Unicode normalization: normalize to NFC at every input, storage, and query boundary",
    AREA_COUNTING: "Grapheme counting: count grapheme clusters, not code points, for display or truncation",
    AREA_DIGITS: "Digit handling: treat isdigit as Unicode digit; use explicit allowlists for ASCII/Bengali digits",
    AREA_COLLATION: "Collation sorting: sort with an ICU Bengali collator and verify provider and locale",
    AREA_ZERO_WIDTH: "Zero-width hygiene: preserve ZWNJ and ZWJ, strip only ZWSP and BOM",
    AREA_STORAGE: "Storage encoding: utf8mb4 on MySQL, UTF-8 on PostgreSQL — never utf8 or latin1",
}

IDIOMS: Dict[str, str] = {
    AREA_NORMALIZE: "Normalize to NFC at every boundary so equal strings compare equal",
    AREA_COUNTING: "Count grapheme clusters whenever a length is shown or used to truncate",
    AREA_DIGITS: "Use explicit digit allowlists instead of relying on isdigit",
    AREA_COLLATION: "Sort with an ICU Bengali collator and verify the provider and locale first",
    AREA_ZERO_WIDTH: "Preserve ZWNJ and ZWJ; strip only ZWSP and BOM",
    AREA_STORAGE: "Store text as utf8mb4 / UTF-8, never utf8 or latin1",
}


def _ascii_transliteration(code: str) -> bool:
    return bool(re.search(r"(?i)(bengali|bangla|unicode|translit)", code)) and bool(
        re.search(r"(?i)(ascii.*transliteration|translit.*ascii.*when.*unicode|lossy.*translit)", code)
    ) and not bool(re.search(r"(?i)(unicode.*used|proper.*unicode|unicode.*instead)", code))


def _code_point_counting(code: str) -> bool:
    return bool(re.search(r"(?i)(len\(|count|truncate|length)", code)) and bool(
        re.search(r"(?i)(code.?point.*count|count.*code.?points|len.*code.?point|code.?point.*truncate)", code)
    ) and not bool(re.search(r"(?i)(grapheme.*count|cluster.*count|grapheme.*cluster)", code))


def _isdigit_ascii(code: str) -> bool:
    return bool(re.search(r"(?i)(isdigit|digit)", code)) and bool(
        re.search(r"(?i)(isdigit.*used.*ascii|isdigit.*without.*allowlist|isdigit.*as.*ascii.*only)", code)
    ) and not bool(re.search(r"(?i)(allowlist.*used|isdecimal.*or.*allowlist)", code))


def _zwnj_stripped(code: str) -> bool:
    return bool(re.search(r"(?i)(zwnj|zwj|zero.?width)", code)) and bool(
        re.search(r"(?i)(strip.*zwnj|remove.*zwj|zwnj.*stripped|zwj.*removed)", code)
    ) and not bool(re.search(r"(?i)(zwnj.*preserve|zwj.*preserve|zwsp.*only)", code))


def _no_nfc(code: str) -> bool:
    return bool(re.search(r"(?i)(normalize|nfc|unicode)", code)) and bool(
        re.search(r"(?i)(no.*nfc.*normalization|nfc.*skipped|normalize.*not.*done|no.*normalization)", code)
    ) and not bool(re.search(r"(?i)(nfc.*normalized|normalize.*nfc)", code))


def _latin_storage(code: str) -> bool:
    return bool(re.search(r"(?i)(utf8|latin1|charset|collation)", code)) and bool(
        re.search(r"(?i)(latin1.*storage|utf8.*mysql|utf8.*not.*utf8mb4|latin1.*charset)", code)
    ) and not bool(re.search(r"(?i)(utf8mb4|utf-8.*postgres)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "ascii_transliteration": "Using ASCII transliteration when proper Unicode is available",
    "code_point_counting": "Counting code points instead of grapheme clusters for display or truncation",
    "isdigit_ascii": "Using isdigit as if it meant ASCII digit without an explicit allowlist",
    "zwnj_stripped": "Stripping ZWNJ or ZWJ which change conjunct rendering",
    "no_nfc": "Skipping NFC normalization at input, storage, or query boundaries",
    "latin_storage": "Storing Bengali text in utf8/latin1 instead of utf8mb4 or UTF-8",
}
_ANTI_CHECKS = {
    "ascii_transliteration": _ascii_transliteration,
    "code_point_counting": _code_point_counting,
    "isdigit_ascii": _isdigit_ascii,
    "zwnj_stripped": _zwnj_stripped,
    "no_nfc": _no_nfc,
    "latin_storage": _latin_storage,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_NORMALIZE: ("normaliz", "nfc", "unicode"),
        AREA_COUNTING: ("grapheme", "count", "truncate", "length"),
        AREA_DIGITS: ("digit", "isdigit", "isdecimal", "numeric"),
        AREA_COLLATION: ("collation", "sort", "collator", "ordering"),
        AREA_ZERO_WIDTH: ("zero width", "zwnj", "zwj", "zwsp", "bom"),
        AREA_STORAGE: ("storage", "utf8mb4", "utf8", "latin1", "charset", "database"),
    }
    for area in (AREA_NORMALIZE, AREA_COUNTING, AREA_DIGITS, AREA_COLLATION, AREA_ZERO_WIDTH, AREA_STORAGE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_NORMALIZE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_NORMALIZE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def bengali_nlp_patterns_unicode_normalization_decision(ok: bool) -> dict:
    """Decide the unicode_normalization decision.

    Grounded in the bengali_nlp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"unicode_normalization": bool, "reason": str}``.
    """
    if ok:
        return {"unicode_normalization": True, "reason": "Normalize to NFC at every boundary so equal strings compare equal"}
    return {"unicode_normalization": False, "reason": "the unicode_normalization idiom is not satisfied"}
def bengali_nlp_patterns_grapheme_counting_decision(ok: bool) -> dict:
    """Decide the grapheme_counting decision.

    Grounded in the bengali_nlp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"grapheme_counting": bool, "reason": str}``.
    """
    if ok:
        return {"grapheme_counting": True, "reason": "Count grapheme clusters whenever a length is shown or used to truncate"}
    return {"grapheme_counting": False, "reason": "the grapheme_counting idiom is not satisfied"}
def bengali_nlp_patterns_digit_handling_decision(ok: bool) -> dict:
    """Decide the digit_handling decision.

    Grounded in the bengali_nlp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"digit_handling": bool, "reason": str}``.
    """
    if ok:
        return {"digit_handling": True, "reason": "Use explicit digit allowlists instead of relying on isdigit"}
    return {"digit_handling": False, "reason": "the digit_handling idiom is not satisfied"}
def bengali_nlp_patterns_collation_sorting_decision(ok: bool) -> dict:
    """Decide the collation_sorting decision.

    Grounded in the bengali_nlp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"collation_sorting": bool, "reason": str}``.
    """
    if ok:
        return {"collation_sorting": True, "reason": "Sort with an ICU Bengali collator and verify the provider and locale first"}
    return {"collation_sorting": False, "reason": "the collation_sorting idiom is not satisfied"}
def bengali_nlp_patterns_zero_width_hygiene_decision(ok: bool) -> dict:
    """Decide the zero_width_hygiene decision.

    Grounded in the bengali_nlp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"zero_width_hygiene": bool, "reason": str}``.
    """
    if ok:
        return {"zero_width_hygiene": True, "reason": "Preserve ZWNJ and ZWJ; strip only ZWSP and BOM"}
    return {"zero_width_hygiene": False, "reason": "the zero_width_hygiene idiom is not satisfied"}
def bengali_nlp_patterns_storage_encoding_decision(ok: bool) -> dict:
    """Decide the storage_encoding decision.

    Grounded in the bengali_nlp_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"storage_encoding": bool, "reason": str}``.
    """
    if ok:
        return {"storage_encoding": True, "reason": "Store text as utf8mb4 / UTF-8, never utf8 or latin1"}
    return {"storage_encoding": False, "reason": "the storage_encoding idiom is not satisfied"}
def bengali_nlp_patterns_anti_ascii_transliteration_decision(clean: bool) -> dict:
    """Decide the bengali_nlp_patterns anti-ascii_transliteration decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using ASCII transliteration when proper Unicode is available"}
    return {"clean": False, "reason": "anti-pattern present: Using ASCII transliteration when proper Unicode is available"}
def bengali_nlp_patterns_anti_code_point_counting_decision(clean: bool) -> dict:
    """Decide the bengali_nlp_patterns anti-code_point_counting decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Counting code points instead of grapheme clusters for display or truncation"}
    return {"clean": False, "reason": "anti-pattern present: Counting code points instead of grapheme clusters for display or truncation"}
def bengali_nlp_patterns_anti_isdigit_ascii_decision(clean: bool) -> dict:
    """Decide the bengali_nlp_patterns anti-isdigit_ascii decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using isdigit as if it meant ASCII digit without an explicit allowlist"}
    return {"clean": False, "reason": "anti-pattern present: Using isdigit as if it meant ASCII digit without an explicit allowlist"}
def bengali_nlp_patterns_anti_zwnj_stripped_decision(clean: bool) -> dict:
    """Decide the bengali_nlp_patterns anti-zwnj_stripped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Stripping ZWNJ or ZWJ which change conjunct rendering"}
    return {"clean": False, "reason": "anti-pattern present: Stripping ZWNJ or ZWJ which change conjunct rendering"}
def bengali_nlp_patterns_anti_no_nfc_decision(clean: bool) -> dict:
    """Decide the bengali_nlp_patterns anti-no_nfc decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping NFC normalization at input, storage, or query boundaries"}
    return {"clean": False, "reason": "anti-pattern present: Skipping NFC normalization at input, storage, or query boundaries"}
def bengali_nlp_patterns_anti_latin_storage_decision(clean: bool) -> dict:
    """Decide the bengali_nlp_patterns anti-latin_storage decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Storing Bengali text in utf8/latin1 instead of utf8mb4 or UTF-8"}
    return {"clean": False, "reason": "anti-pattern present: Storing Bengali text in utf8/latin1 instead of utf8mb4 or UTF-8"}


@dataclass(frozen=True)
class BengaliNlpReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_bengali_nlp_code(code: str) -> BengaliNlpReview:
    area = classify_pattern_area(code)
    return BengaliNlpReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: BengaliNlpReview) -> str:
    lines = ["# Bengali NLP Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
