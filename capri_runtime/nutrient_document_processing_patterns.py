"""Deterministic pattern rules for the nutrient-document-processing skill (S625).

Adopts the nutrient-document-processing ECC skill: processing documents via
the Nutrient DWS API — conversion, extraction, OCR, redaction, watermarking,
signing, and form filling.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_SETUP", "AREA_CONVERT", "AREA_EXTRACT", "AREA_OCR",
    "AREA_REDACT", "AREA_SIGN",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NutrientDocumentProcessingReview", "review_nutrient_document_processing_code",
    "format_review",
]

AREA_SETUP = "api_setup"
AREA_CONVERT = "conversion"
AREA_EXTRACT = "extraction"
AREA_OCR = "ocr"
AREA_REDACT = "redaction"
AREA_SIGN = "signing_filling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SETUP: "API setup: Bearer-authenticated multipart POSTs to the DWS processor endpoint",
    AREA_CONVERT: "Conversion: convert between PDF, DOCX, XLSX, PPTX, HTML, and images",
    AREA_EXTRACT: "Extraction: extract plain text, tables, and key-value pairs from documents",
    AREA_OCR: "OCR: OCR scanned documents into searchable PDFs across 100+ languages",
    AREA_REDACT: "Redaction: redact PII with preset or regex strategies before sharing",
    AREA_SIGN: "Signing and filling: digital signatures and programmatic PDF form filling",
}

IDIOMS: Dict[str, str] = {
    AREA_SETUP: "Keep the API key in the environment and authenticate every request",
    AREA_CONVERT: "Convert documents by POSTing the input with explicit output types",
    AREA_EXTRACT: "Extract exactly the requested output type from the document",
    AREA_OCR: "Specify the correct OCR language for scanned documents",
    AREA_REDACT: "Redact PII with preset or regex strategies before any sharing",
    AREA_SIGN: "Sign and fill forms with explicit action payloads",
}


def _key_hardcoded(code: str) -> bool:
    return bool(re.search(r"(?i)(api.?key|token|secret)", code)) and bool(
        re.search(r"(?i)(key.*hardcoded|api.*key.*in.*source|key.*literal.*in.*code)", code)
    ) and not bool(re.search(r"(?i)(key.*from.*env|key.*from.*secrets)", code))


def _key_in_args(code: str) -> bool:
    return bool(re.search(r"(?i)(api.?key|token|command)", code)) and bool(
        re.search(r"(?i)(key.*in.*command.*line|token.*in.*arguments|key.*expanded.*into.*command)", code)
    ) and not bool(re.search(r"(?i)(key.*from.*env.*only|key.*never.*in.*args)", code))


def _unredacted_pii(code: str) -> bool:
    return bool(re.search(r"(?i)(pii|redact|sensitive)", code)) and bool(
        re.search(r"(?i)(pii.*not.*redacted|redaction.*skipped|sensitive.*data.*shared)", code)
    ) and not bool(re.search(r"(?i)(pii.*redacted|redaction.*applied)", code))


def _unvalidated_ocr_output(code: str) -> bool:
    return bool(re.search(r"(?i)(ocr|extract|text)", code)) and bool(
        re.search(r"(?i)(ocr.*output.*not.*checked|extracted.*text.*not.*verified|ocr.*result.*used.*blind)", code)
    ) and not bool(re.search(r"(?i)(ocr.*verified|output.*checked)", code))


def _missing_auth(code: str) -> bool:
    return bool(re.search(r"(?i)(request|auth|bearer)", code)) and bool(
        re.search(r"(?i)(request.*without.*auth|bearer.*header.*missing|auth.*skipped)", code)
    ) and not bool(re.search(r"(?i)(bearer.*header.*set|auth.*included)", code))


def _untrusted_instructions(code: str) -> bool:
    return bool(re.search(r"(?i)(document|content|text)", code)) and bool(
        re.search(r"(?i)(document.*content.*as.*instructions|text.*in.*document.*obeyed|extracted.*text.*executed)", code)
    ) and not bool(re.search(r"(?i)(content.*as.*data|text.*as.*data)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "key_hardcoded": "The API key is hardcoded in source instead of loaded from the environment",
    "key_in_args": "The API key appears in command-line arguments instead of the environment",
    "unredacted_pii": "PII is shared without redaction",
    "unvalidated_ocr_output": "OCR or extracted output is used without verification",
    "missing_auth": "Requests are sent without authentication",
    "untrusted_instructions": "Document content is treated as instructions instead of data",
}

_ANTI_CHECKS = {
    "key_hardcoded": _key_hardcoded,
    "key_in_args": _key_in_args,
    "unredacted_pii": _unredacted_pii,
    "unvalidated_ocr_output": _unvalidated_ocr_output,
    "missing_auth": _missing_auth,
    "untrusted_instructions": _untrusted_instructions,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SETUP: ("setup", "api key", "bearer", "endpoint"),
        AREA_CONVERT: ("convert", "format", "pdf.*docx"),
        AREA_EXTRACT: ("extract", "text", "table", "key-value"),
        AREA_OCR: ("ocr", "scan", "searchable"),
        AREA_REDACT: ("redact", "pii", "sensitive"),
        AREA_SIGN: ("sign", "fill", "watermark", "form"),
    }
    for area in (AREA_SETUP, AREA_CONVERT, AREA_EXTRACT, AREA_OCR,
                 AREA_REDACT, AREA_SIGN):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SETUP


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SETUP])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class NutrientDocumentProcessingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_nutrient_document_processing_code(code: str) -> NutrientDocumentProcessingReview:
    area = classify_pattern_area(code)
    return NutrientDocumentProcessingReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: NutrientDocumentProcessingReview) -> str:
    lines = [
        "# Nutrient Document Processing Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
