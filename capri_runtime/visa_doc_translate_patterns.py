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
]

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
