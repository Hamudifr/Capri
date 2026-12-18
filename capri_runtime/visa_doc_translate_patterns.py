"""Deterministic pattern rules for the visa-doc-translate skill (S655).

Adopts the visa-doc-translate ECC skill: translating visa certificate
documents for the UK Visitor Visa route — HEIC to PNG conversion,
EXIF orientation handling, OCR, multilingual translation, and
professional bilingual PDF generation with embedded fonts.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_CONVERT", "AREA_OCR", "AREA_TRANSLATE", "AREA_LAYOUT",
    "AREA_FONTS", "AREA_PRESENTATION",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "VisaDocTranslateReview", "review_visa_doc_translate_code", "format_review",
"visa_doc_translate_patterns_heic_png_conversion_decision", "visa_doc_translate_patterns_ocr_extraction_decision", "visa_doc_translate_patterns_bilingual_translation_decision", "visa_doc_translate_patterns_pdf_layout_decision", "visa_doc_translate_patterns_font_embedding_decision", "visa_doc_translate_patterns_professional_presentation_decision", "visa_doc_translate_patterns_anti_ocr_skipped_layout_decision", "visa_doc_translate_patterns_anti_raw_text_placed_decision", "visa_doc_translate_patterns_anti_layout_cramped_decision", "visa_doc_translate_patterns_anti_numerals_translated_decision", "visa_doc_translate_patterns_anti_names_altered_decision", "visa_doc_translate_patterns_anti_font_missing_supported_decision", ]

AREA_CONVERT = "heic_png_conversion"
AREA_OCR = "ocr_extraction"
AREA_TRANSLATE = "bilingual_translation"
AREA_LAYOUT = "pdf_layout"
AREA_FONTS = "font_embedding"
AREA_PRESENTATION = "professional_presentation"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONVERT: "HEIC/PNG conversion: convert HEIC images to PNG with proper EXIF rotation applied",
    AREA_OCR: "OCR extraction: extract text from certificate images using a reliable OCR engine",
    AREA_TRANSLATE: "Bilingual translation: translate while preserving names, pinyin, and numerical data",
    AREA_LAYOUT: "PDF layout: clean two-page PDF layout with original image and translated text",
    AREA_FONTS: "Font embedding: embed professional fonts and ensure fonts support all characters",
    AREA_PRESENTATION: "Professional presentation: proper page margins, balanced spacing, and correct naming",
}

IDIOMS: Dict[str, str] = {
    AREA_CONVERT: "Convert HEIC to PNG and apply EXIF rotation before OCR",
    AREA_OCR: "Extract text with a reliable OCR engine before translating",
    AREA_TRANSLATE: "Translate bilingual text while preserving names, pinyin, and numbers",
    AREA_LAYOUT: "Layout a clean two-page PDF with original image and translated text",
    AREA_FONTS: "Embed professional fonts that support every character used",
    AREA_PRESENTATION: "Keep page margins, spacing, and filenames professional and consistent",
}


def _ocr_skipped_layout(code: str) -> bool:
    return bool(re.search(r"(?i)(ocr|text)", code)) and bool(
        re.search(r"(?i)(ocr.*skipped|text.*extraction.*skipped|ocr.*bypassed.*for.*layout)", code)
    ) and not bool(re.search(r"(?i)(ocr.*run|text.*extracted)", code))


def _raw_text_placed(code: str) -> bool:
    return bool(re.search(r"(?i)(text|pdf|placed)", code)) and bool(
        re.search(r"(?i)(raw.*text.*placed|text.*dumped.*into.*pdf|unformatted.*text.*laid.?out)", code)
    ) and not bool(re.search(r"(?i)(clean.*layout|text.*formatted)", code))


def _layout_cramped(code: str) -> bool:
    return bool(re.search(r"(?i)(layout|margin|spacing)", code)) and bool(
        re.search(r"(?i)(layout.*cramped|margins.*ignored|spacing.*ignored)", code)
    ) and not bool(re.search(r"(?i)(margins.*set|layout.*balanced)", code))


def _numerals_translated(code: str) -> bool:
    return bool(re.search(r"(?i)(number|numeral|pinyin)", code)) and bool(
        re.search(r"(?i)(numerals.*translated|numbers.*translated|pinyin.*translated)", code)
    ) and not bool(re.search(r"(?i)(numbers.*preserved|numerals.*kept)", code))


def _names_altered(code: str) -> bool:
    return bool(re.search(r"(?i)(name|pinyin|identity)", code)) and bool(
        re.search(r"(?i)(names.*altered|name.*details.*changed|pinyin.*modified)", code)
    ) and not bool(re.search(r"(?i)(names.*preserved|names.*kept)", code))


def _font_missing_supported(code: str) -> bool:
    return bool(re.search(r"(?i)(font|character|cjk)", code)) and bool(
        re.search(r"(?i)(font.*missing.*supported|missing.*glyphs|cjk.*font.*not.*embedded)", code)
    ) and not bool(re.search(r"(?i)(font.*embedded|glyphs.*supported)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "ocr_skipped_layout": "OCR text extraction is skipped while laying out the PDF",
    "raw_text_placed": "Raw OCR text is placed directly into the PDF without formatting",
    "layout_cramped": "The PDF layout is cramped with margins or spacing ignored",
    "numerals_translated": "Numerical data or pinyin is translated instead of being preserved",
    "names_altered": "Names or identity details are altered during translation",
    "font_missing_supported": "Fonts with missing glyphs are used instead of embedded supported fonts",
}

_ANTI_CHECKS = {
    "ocr_skipped_layout": _ocr_skipped_layout,
    "raw_text_placed": _raw_text_placed,
    "layout_cramped": _layout_cramped,
    "numerals_translated": _numerals_translated,
    "names_altered": _names_altered,
    "font_missing_supported": _font_missing_supported,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CONVERT: ("heic", "png", "exif", "convert"),
        AREA_OCR: ("ocr", "extract", "text.*extraction"),
        AREA_TRANSLATE: ("translat", "bilingual", "pinyin", "language"),
        AREA_LAYOUT: ("layout", "pdf", "two.?page", "margin"),
        AREA_FONTS: ("font", "glyph", "embedding"),
        AREA_PRESENTATION: ("presentation", "naming", "file.?name", "professional"),
    }
    for area in (AREA_CONVERT, AREA_OCR, AREA_TRANSLATE, AREA_LAYOUT,
                 AREA_FONTS, AREA_PRESENTATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONVERT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CONVERT])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def visa_doc_translate_patterns_heic_png_conversion_decision(ok: bool) -> dict:
    """Decide the heic_png_conversion decision.

    Grounded in the visa_doc_translate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"heic_png_conversion": bool, "reason": str}``.
    """
    if ok:
        return {"heic_png_conversion": True, "reason": "Convert HEIC to PNG and apply EXIF rotation before OCR"}
    return {"heic_png_conversion": False, "reason": "the heic_png_conversion idiom is not satisfied"}
def visa_doc_translate_patterns_ocr_extraction_decision(ok: bool) -> dict:
    """Decide the ocr_extraction decision.

    Grounded in the visa_doc_translate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ocr_extraction": bool, "reason": str}``.
    """
    if ok:
        return {"ocr_extraction": True, "reason": "Extract text with a reliable OCR engine before translating"}
    return {"ocr_extraction": False, "reason": "the ocr_extraction idiom is not satisfied"}
def visa_doc_translate_patterns_bilingual_translation_decision(ok: bool) -> dict:
    """Decide the bilingual_translation decision.

    Grounded in the visa_doc_translate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"bilingual_translation": bool, "reason": str}``.
    """
    if ok:
        return {"bilingual_translation": True, "reason": "Translate bilingual text while preserving names, pinyin, and numbers"}
    return {"bilingual_translation": False, "reason": "the bilingual_translation idiom is not satisfied"}
def visa_doc_translate_patterns_pdf_layout_decision(ok: bool) -> dict:
    """Decide the pdf_layout decision.

    Grounded in the visa_doc_translate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pdf_layout": bool, "reason": str}``.
    """
    if ok:
        return {"pdf_layout": True, "reason": "Layout a clean two-page PDF with original image and translated text"}
    return {"pdf_layout": False, "reason": "the pdf_layout idiom is not satisfied"}
def visa_doc_translate_patterns_font_embedding_decision(ok: bool) -> dict:
    """Decide the font_embedding decision.

    Grounded in the visa_doc_translate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"font_embedding": bool, "reason": str}``.
    """
    if ok:
        return {"font_embedding": True, "reason": "Embed professional fonts that support every character used"}
    return {"font_embedding": False, "reason": "the font_embedding idiom is not satisfied"}
def visa_doc_translate_patterns_professional_presentation_decision(ok: bool) -> dict:
    """Decide the professional_presentation decision.

    Grounded in the visa_doc_translate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"professional_presentation": bool, "reason": str}``.
    """
    if ok:
        return {"professional_presentation": True, "reason": "Keep page margins, spacing, and filenames professional and consistent"}
    return {"professional_presentation": False, "reason": "the professional_presentation idiom is not satisfied"}
def visa_doc_translate_patterns_anti_ocr_skipped_layout_decision(clean: bool) -> dict:
    """Decide the visa_doc_translate_patterns anti-ocr_skipped_layout decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: OCR text extraction is skipped while laying out the PDF"}
    return {"clean": False, "reason": "anti-pattern present: OCR text extraction is skipped while laying out the PDF"}
def visa_doc_translate_patterns_anti_raw_text_placed_decision(clean: bool) -> dict:
    """Decide the visa_doc_translate_patterns anti-raw_text_placed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Raw OCR text is placed directly into the PDF without formatting"}
    return {"clean": False, "reason": "anti-pattern present: Raw OCR text is placed directly into the PDF without formatting"}
def visa_doc_translate_patterns_anti_layout_cramped_decision(clean: bool) -> dict:
    """Decide the visa_doc_translate_patterns anti-layout_cramped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The PDF layout is cramped with margins or spacing ignored"}
    return {"clean": False, "reason": "anti-pattern present: The PDF layout is cramped with margins or spacing ignored"}
def visa_doc_translate_patterns_anti_numerals_translated_decision(clean: bool) -> dict:
    """Decide the visa_doc_translate_patterns anti-numerals_translated decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Numerical data or pinyin is translated instead of being preserved"}
    return {"clean": False, "reason": "anti-pattern present: Numerical data or pinyin is translated instead of being preserved"}
def visa_doc_translate_patterns_anti_names_altered_decision(clean: bool) -> dict:
    """Decide the visa_doc_translate_patterns anti-names_altered decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Names or identity details are altered during translation"}
    return {"clean": False, "reason": "anti-pattern present: Names or identity details are altered during translation"}
def visa_doc_translate_patterns_anti_font_missing_supported_decision(clean: bool) -> dict:
    """Decide the visa_doc_translate_patterns anti-font_missing_supported decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Fonts with missing glyphs are used instead of embedded supported fonts"}
    return {"clean": False, "reason": "anti-pattern present: Fonts with missing glyphs are used instead of embedded supported fonts"}


@dataclass(frozen=True)
class VisaDocTranslateReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_visa_doc_translate_code(code: str) -> VisaDocTranslateReview:
    area = classify_pattern_area(code)
    return VisaDocTranslateReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: VisaDocTranslateReview) -> str:
    lines = [
        "# Visa Doc Translate Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
