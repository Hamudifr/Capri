"""Docling patterns core (S784).

Deterministic, stdlib-only model of docling-project/docling — the
document-processing toolkit that parses diverse formats (including
advanced PDF understanding) and provides a unified DoclingDocument
representation with export formats. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, review,
and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (format_unhandled, pdf_layout_ignored, reading_order_lost,
  document_unrepresented, export_unmapped, sensitive_data_leaked);
* ``doc_format_decision(format)`` -> the document format decision;
* ``pdf_structure_decision(needs_layout)`` -> the PDF structure decision;
* ``reading_order_decision(ordered)`` -> the reading-order decision;
* ``export_format_decision(export)`` -> the export decision;
* ``local_execution_decision(local)`` -> the local-execution decision;
* ``ocr_decision(needs_ocr)`` -> the OCR decision;
* ``DoclingReview`` / ``review_docling_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/docling/``): README,
document_converter, datamodel. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_FORMATS", "AREA_PDF", "AREA_ORDER", "AREA_REPRESENTATION",
    "AREA_EXPORTS", "AREA_SECURITY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "DOC_FORMATS", "EXPORT_FORMATS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "doc_format_decision", "pdf_structure_decision", "reading_order_decision",
    "export_format_decision", "local_execution_decision", "ocr_decision",
    "table_structure_decision", "formula_decision", "doclang_decision",
    "image_decision", "code_decision", "pipeline_decision",
    "section_decision", "page_decision", "archive_decision",
    "backend_kind_decision", "doc_item_label_decision", "picture_decision",
    "DoclingReview", "review_docling_code", "format_review",
    "format_option_decision",
    "embedded_picture_decision",
    "native_pdf_decision",
    "input_rejection_decision",
    "conversion_result_decision",
    "docling_version_decision",
]

AREA_FORMATS = "formats"
AREA_PDF = "pdf"
AREA_ORDER = "order"
AREA_REPRESENTATION = "representation"
AREA_EXPORTS = "exports"
AREA_SECURITY = "security"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FORMATS: "Formats: parsing diverse document formats (PDF, DOCX, PPTX, XLSX, HTML, EPUB, images, audio, ...)",
    AREA_PDF: "PDF: advanced PDF understanding — page layout, tables, code, formulas, image classification",
    AREA_ORDER: "Order: preserving the correct reading order across the parsed document",
    AREA_REPRESENTATION: "Representation: the unified DoclingDocument representation format",
    AREA_EXPORTS: "Exports: export formats and options (Markdown, HTML, JSON, DocTags)",
    AREA_SECURITY: "Security: local execution for sensitive data and air-gapped environments",
}

IDIOMS: Dict[str, str] = {
    AREA_FORMATS: "Parse the document in its native format with a format-appropriate parser.",
    AREA_PDF: "Apply advanced PDF understanding — layout, tables, code, formulas — not just text extraction.",
    AREA_ORDER: "Preserve the correct reading order so the parsed document flows correctly.",
    AREA_REPRESENTATION: "Normalize the parsed content into the unified DoclingDocument representation.",
    AREA_EXPORTS: "Export to the target format (Markdown, HTML, JSON, DocTags) with the right options.",
    AREA_SECURITY: "Run parsing locally for sensitive data and air-gapped environments.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "format_unhandled": {
        "description": "A document format with no parser, so it cannot be processed",
        "affirm": r"document format with no parser|format not handled|unparseable format",
        "guard": r"format parsed|format handler|parser for the format",
    },
    "pdf_layout_ignored": {
        "description": "A PDF parsed without layout understanding, so structure is lost",
        "affirm": r"pdf parsed without layout|layout ignored|pdf without layout understanding",
        "guard": r"pdf with layout understanding|layout-aware pdf parsing|pdf layout analyzed",
    },
    "reading_order_lost": {
        "description": "A parsed document with lost reading order, so it does not flow correctly",
        "affirm": r"document with lost reading order|reading order lost|reading order not preserved",
        "guard": r"reading order preserved|correct reading order",
    },
    "document_unrepresented": {
        "description": "Parsed content that is not normalized into the DoclingDocument representation",
        "affirm": r"content not in the doclingdocument|document not represented|unnormalized content",
        "guard": r"normalized into doclingdocument|doclingdocument representation|unified representation",
    },
    "export_unmapped": {
        "description": "A target export format with no export mapping, so the output cannot be produced",
        "affirm": r"export format with no mapping|export not mapped|no export for the format",
        "guard": r"export mapped|export format supported|export mapping configured",
    },
    "sensitive_data_leaked": {
        "description": "Sensitive document parsing that runs non-locally, leaking data",
        "affirm": r"sensitive parsing that runs non-locally|sensitive data sent for parsing|parsing not local for sensitive data",
        "guard": r"parsing local for sensitive data|local execution for sensitive data|air-gapped parsing",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

DOC_FORMATS = ("pdf", "docx", "pptx", "xlsx", "html", "epub", "image", "audio", "text")
EXPORT_FORMATS = ("markdown", "html", "json", "doctags", "vtt")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_SECURITY, ("sensitive data", "air-gapped", "local execution", "local parsing", "air gap")),
    (AREA_EXPORTS, ("export", "exports", "markdown", "doctags", "html output", "json output")),
    (AREA_REPRESENTATION, ("doclingdocument", "unified representation", "normalize", "normalization")),
    (AREA_ORDER, ("reading order", "order preserved", "flow correctly")),
    (AREA_PDF, ("pdf", "layout", "table structure", "formula", "ocr", "page layout")),
    (AREA_FORMATS, ("format", "formats", "parse", "parsing", "document format", "docx", "pptx")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Docling pattern area, most-specific first.

    Defaults to ``formats`` — the foundational parsing activity — when no
    keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_FORMATS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_FORMATS])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def doc_format_decision(format_name: str) -> Dict[str, object]:
    """Decide the Docling document-format decision.

    Mirrors Docling's format parsing: a format must have a parser.

    Args:
        format_name: the document format.

    Returns:
        A dict: ``{"format", "supported", "reason"}``.
    """
    f = str(format_name or "").strip().lower()
    if f in DOC_FORMATS:
        return {"format": f, "supported": True,
                "reason": f"format {f!r} has a parser; it can be processed"}
    return {"format": f, "supported": False,
            "reason": f"format {f!r} has no parser; it cannot be processed"}


def pdf_structure_decision(needs_layout: bool) -> Dict[str, object]:
    """Decide the Docling PDF-structure decision.

    Mirrors Docling's advanced PDF understanding: layout, tables, code,
    formulas.

    Args:
        needs_layout: whether layout understanding is needed.

    Returns:
        A dict: ``{"layout_aware", "reason"}``.
    """
    if needs_layout:
        return {"layout_aware": True,
                "reason": "PDF parsed with layout, tables, code and formula understanding"}
    return {"layout_aware": False,
            "reason": "PDF parsed without layout understanding; structure may be lost"}


def reading_order_decision(ordered: bool) -> Dict[str, object]:
    """Decide the Docling reading-order decision.

    Mirrors Docling's reading-order preservation.

    Args:
        ordered: whether the reading order is preserved.

    Returns:
        A dict: ``{"ordered", "reason"}``.
    """
    if ordered:
        return {"ordered": True, "reason": "reading order preserved; the document flows correctly"}
    return {"ordered": False, "reason": "reading order lost; the document does not flow correctly"}


def export_format_decision(export: str) -> Dict[str, object]:
    """Decide the Docling export-format decision.

    Mirrors Docling's export formats: markdown, html, json, doctags,
    vtt.

    Args:
        export: the export format.

    Returns:
        A dict: ``{"export", "supported", "reason"}``.
    """
    e = str(export or "").strip().lower()
    if e in EXPORT_FORMATS:
        return {"export": e, "supported": True,
                "reason": f"export to {e!r} is supported"}
    return {"export": e, "supported": False,
            "reason": f"export to {e!r} has no mapping; it cannot be produced"}


def local_execution_decision(local: bool) -> Dict[str, object]:
    """Decide the Docling local-execution decision.

    Mirrors Docling's local execution for sensitive data and air-gapped
    environments.

    Args:
        local: whether parsing runs locally.

    Returns:
        A dict: ``{"local", "reason"}``.
    """
    if local:
        return {"local": True,
                "reason": "parsing runs locally; sensitive data stays in-environment"}
    return {"local": False,
            "reason": "parsing is not local; sensitive data may be leaked"}


def ocr_decision(needs_ocr: bool) -> Dict[str, object]:
    """Decide the Docling OCR decision.

    Mirrors Docling's OCR support for scanned PDFs and images.

    Args:
        needs_ocr: whether OCR is needed.

    Returns:
        A dict: ``{"ocr", "reason"}``.
    """
    if needs_ocr:
        return {"ocr": True,
                "reason": "OCR applied for the scanned PDF or image"}
    return {"ocr": False,
            "reason": "no OCR needed; the document has a text layer"}


def table_structure_decision(has_tables: bool) -> Dict[str, object]:
    """Decide the Docling table-structure decision.

    Mirrors Docling's PDF understanding: tables are detected and their
    structure (rows/columns) is preserved in the document representation.

    Args:
        has_tables: whether the document contains tables.

    Returns:
        A dict: ``{"tables", "reason"}``.
    """
    if has_tables:
        return {"tables": True,
                "reason": "table structure detected and preserved in the representation"}
    return {"tables": False,
            "reason": "no tables detected; the document has no table structure"}


def formula_decision(has_formulas: bool) -> Dict[str, object]:
    """Decide the Docling formula-extraction decision.

    Mirrors Docling's PDF understanding: formulas are detected and
    extracted from the document.

    Args:
        has_formulas: whether the document contains formulas.

    Returns:
        A dict: ``{"formulas", "reason"}``.
    """
    if has_formulas:
        return {"formulas": True,
                "reason": "formulas detected and extracted from the document"}
    return {"formulas": False,
            "reason": "no formulas detected; the document has no formulas"}


def doclang_decision(needs_doclang: bool) -> Dict[str, object]:
    """Decide the Docling unified-representation decision.

    Mirrors Docling's DoclingDocument: a unified, expressive
    representation format that the various export formats are produced
    from.

    Args:
        needs_doclang: whether the unified representation is needed.

    Returns:
        A dict: ``{"unified", "reason"}``.
    """
    if needs_doclang:
        return {"unified": True,
                "reason": "parsed into the unified DoclingDocument representation"}
    return {"unified": False,
            "reason": "not parsed into the unified representation; exports lack a single source"}


def image_decision(has_images: bool) -> Dict[str, object]:
    """Decide the Docling image decision.

    Mirrors Docling's PDF understanding: images are detected and
    classified in the document and carried into the representation.

    Args:
        has_images: whether the document contains images.

    Returns:
        A dict: ``{"images", "reason"}``.
    """
    if has_images:
        return {"images": True,
                "reason": "images detected and classified; they are carried into the representation"}
    return {"images": False,
            "reason": "no images detected; the document has no image content"}


def code_decision(has_code: bool) -> Dict[str, object]:
    """Decide the Docling code decision.

    Mirrors Docling's PDF understanding: code is detected and extracted
    from the document and preserved in the representation.

    Args:
        has_code: whether the document contains code.

    Returns:
        A dict: ``{"code", "reason"}``.
    """
    if has_code:
        return {"code": True,
                "reason": "code detected and extracted; it is preserved in the representation"}
    return {"code": False,
            "reason": "no code detected; the document has no code content"}


def pipeline_decision(configured: bool) -> Dict[str, object]:
    """Decide the Docling pipeline decision.

    Mirrors Docling's conversion pipeline: the ConvertPipelineOptions
    configure how the document is parsed and converted.

    Args:
        configured: whether the conversion pipeline is configured.

    Returns:
        A dict: ``{"configured", "reason"}``.
    """
    if configured:
        return {"configured": True,
                "reason": "conversion pipeline configured; parsing and conversion are tuned"}
    return {"configured": False,
            "reason": "conversion pipeline not configured; parsing and conversion use defaults"}


def section_decision(has_sections: bool) -> Dict[str, object]:
    """Decide the Docling section decision.

    Mirrors Docling's PDF understanding: section headers are detected
    and structured in the document representation.

    Args:
        has_sections: whether the document has section headers.

    Returns:
        A dict: ``{"sections", "reason"}``.
    """
    if has_sections:
        return {"sections": True,
                "reason": "section headers detected and structured in the representation"}
    return {"sections": False,
            "reason": "no section headers detected; the document has no section structure"}


def page_decision(paginated: bool) -> Dict[str, object]:
    """Decide the Docling page decision.

    Mirrors Docling's backends: a paginated backend preserves page
    structure so the document can be navigated page by page.

    Args:
        paginated: whether the backend is paginated.

    Returns:
        A dict: ``{"paginated", "reason"}``.
    """
    if paginated:
        return {"paginated": True,
                "reason": "paginated backend; page structure is preserved for navigation"}
    return {"paginated": False,
            "reason": "non-paginated backend; page structure is not preserved"}


def archive_decision(archived: bool) -> Dict[str, object]:
    """Decide the Docling archive decision.

    Mirrors Docling's backends: archive inputs (tar.gz) are read with
    archive limits so untrusted archives are bounded.

    Args:
        archived: whether the input is an archive.

    Returns:
        A dict: ``{"archived", "reason"}``.
    """
    if archived:
        return {"archived": True,
                "reason": "archive input read with limits; the untrusted archive is bounded"}
    return {"archived": False,
            "reason": "non-archive input; no archive limits are applied"}


def backend_kind_decision(backend: str) -> str:
    """Decide the Docling backend kind.

    Mirrors Docling's backends: a document is parsed via a backend
    (AFP, AsciiDoc, BoxNote, Calendar, CSV, DoclingParse, and more).

    Args:
        backend: the backend description.

    Returns:
        The lowercased backend name, or ``default`` if unspecified.
    """
    b = str(backend or "").strip().lower()
    return {"backend_kind": b if b else "default", "reason": "Decide the Docling backend kind."}


def doc_item_label_decision(label: str) -> str:
    """Decide the Docling doc-item-label decision.

    Mirrors Docling's document: each DocItem carries a DocItemLabel
    (text, section-header, table, picture, and more) classifying it.

    Args:
        label: the doc-item label description.

    Returns:
        The lowercased label, or ``text`` if unspecified.
    """
    l = str(label or "").strip().lower()
    return {"doc_item_label": l if l else "text", "reason": "Decide the Docling doc-item-label decision."}


def picture_decision(picture: bool) -> Dict[str, object]:
    """Decide the Docling picture decision.

    Mirrors Docling's document: a PictureItem is a document item that
    holds an image and its associated metadata.

    Args:
        picture: whether the item is a picture.

    Returns:
        A dict: ``{"picture", "reason"}``.
    """
    if picture:
        return {"picture": True,
                "reason": "picture item; it holds an image and its metadata"}
    return {"picture": False,
            "reason": "not a picture item; it is text, table, or another item"}


def format_option_decision(fmt: str) -> Dict[str, object]:
    """Decide the format_option_decision decision.

Mirrors Docling's document converter: each input format maps to a
``FormatOption`` subclass.

    Args:
        fmt: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "pdf": "PdfFormatOption configures the PDF backend",
        "word": "WordFormatOption configures DOCX",
        "pptx": "PowerpointFormatOption configures PPTX",
        "html": "HTMLFormatOption configures HTML",
        "markdown": "MarkdownFormatOption configures Markdown",
        "image": "ImageFormatOption configures images",
    }
    key = fmt.strip().lower()
    return {"format": key,
            "reason": choices.get(key, "unrecognised format; default FormatOption used")}



def embedded_picture_decision(embedded: bool) -> Dict[str, object]:
    """Decide the embedded_picture_decision decision.

Mirrors Docling's PdfFormatOption: it configures embedded picture
images.

    Args:
        embedded: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if embedded:
        return {"embedded": True,
                "reason": "PdfFormatOption configures embedded picture images"}
    return {"embedded": False,
            "reason": "embedded pictures not configured for the PDF"}



def native_pdf_decision(native: bool) -> Dict[str, object]:
    """Decide the native_pdf_decision decision.

Mirrors Docling's NativePdfFormatOption: it uses the platform PDF
backend.

    Args:
        native: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if native:
        return {"native": True,
                "reason": "NativePdfFormatOption uses the platform PDF backend"}
    return {"native": False,
            "reason": "the standard PDF backend is used, not the native one"}


def input_rejection_decision(rejected: bool) -> Dict[str, object]:
    """Decide the input_rejection_decision decision.

Mirrors Docling's document model: an InputDocument can be rejected
with a cause.

    Args:
        rejected: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if rejected:
        return {"rejected": True,
                "reason": "get_input_rejection_cause rejects the input document"}
    return {"rejected": False,
            "reason": "input document accepted; not rejected"}



def conversion_result_decision(completed: bool) -> Dict[str, object]:
    """Decide the conversion_result_decision decision.

Mirrors Docling's document model: a ConversionResult carries the
converted output and assets.

    Args:
        completed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if completed:
        return {"completed": True,
                "reason": "ConversionResult carries the converted output and assets"}
    return {"completed": False,
            "reason": "conversion not completed; no ConversionResult"}



def docling_version_decision(versioned: bool) -> Dict[str, object]:
    """Decide the docling_version_decision decision.

Mirrors Docling's document model: the DoclingVersion records the
version.

    Args:
        versioned: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if versioned:
        return {"versioned": True,
                "reason": "DoclingVersion records the docling version"}
    return {"versioned": False,
            "reason": "no DoclingVersion recorded"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class DoclingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_docling_code(text: str) -> DoclingReview:
    """Review a Docling concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return DoclingReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: DoclingReview) -> str:
    """Render a DoclingReview as a short deterministic report."""
    lines = [f"Docling review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
