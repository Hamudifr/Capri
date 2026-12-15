"""Tests for the Docling patterns core (S784)."""
import capri_runtime.docling_patterns as m


def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_FORMATS, m.AREA_PDF, m.AREA_ORDER, m.AREA_REPRESENTATION,
        m.AREA_EXPORTS, m.AREA_SECURITY,
    }


def test_classify_pattern_area_security():
    assert m.classify_pattern_area("run parsing locally for sensitive data") == m.AREA_SECURITY


def test_classify_pattern_area_pdf():
    assert m.classify_pattern_area("pdf layout and table structure") == m.AREA_PDF


def test_classify_pattern_area_formats_default():
    assert m.classify_pattern_area("parse the document format") == m.AREA_FORMATS


def test_select_idiom():
    assert m.select_idiom(m.AREA_EXPORTS) == m.IDIOMS[m.AREA_EXPORTS]


def test_detect_anti_pattern_reading_order_lost():
    hits = m.detect_anti_pattern("a document with lost reading order")
    assert "reading_order_lost" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("reading order preserved")
    assert "reading_order_lost" not in hits


def test_detect_anti_pattern_pdf_layout_ignored():
    hits = m.detect_anti_pattern("pdf parsed without layout")
    assert "pdf_layout_ignored" in hits


def test_detect_anti_pattern_sensitive_data_leaked():
    hits = m.detect_anti_pattern("sensitive parsing that runs non-locally")
    assert "sensitive_data_leaked" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "a normalized doclingdocument with preserved reading order and a markdown export")
    assert hits == []


def test_doc_format_supported():
    result = m.doc_format_decision("pdf")
    assert result["supported"] is True


def test_doc_format_unsupported():
    result = m.doc_format_decision("xyz")
    assert result["supported"] is False


def test_pdf_structure_decision():
    assert m.pdf_structure_decision(True)["layout_aware"] is True


def test_reading_order_decision():
    assert m.reading_order_decision(False)["ordered"] is False


def test_export_format_supported():
    assert m.export_format_decision("markdown")["supported"] is True


def test_export_format_unsupported():
    assert m.export_format_decision("pdf")["supported"] is False


def test_local_execution_decision():
    assert m.local_execution_decision(True)["local"] is True


def test_ocr_decision():
    assert m.ocr_decision(True)["ocr"] is True


def test_review_and_format():
    review = m.review_docling_code("run parsing locally for sensitive data")
    assert review.area == m.AREA_SECURITY
    text = m.format_review(review)
    assert "security" in text
    assert "idiom" in text


# --- deepened distillations (S796) ------------------------------------

def test_table_structure_on():
    assert m.table_structure_decision(True)["tables"] is True


def test_table_structure_off():
    assert m.table_structure_decision(False)["tables"] is False


def test_formula_on():
    assert m.formula_decision(True)["formulas"] is True


def test_formula_off():
    assert m.formula_decision(False)["formulas"] is False


def test_doclang_on():
    assert m.doclang_decision(True)["unified"] is True


def test_doclang_off():
    assert m.doclang_decision(False)["unified"] is False


# --- deepened-further distillations (S798) --------------------------

def test_image_on():
    assert m.image_decision(True)["images"] is True


def test_image_off():
    assert m.image_decision(False)["images"] is False


def test_code_on():
    assert m.code_decision(True)["code"] is True


def test_code_off():
    assert m.code_decision(False)["code"] is False


def test_pipeline_configured():
    assert m.pipeline_decision(True)["configured"] is True


def test_pipeline_unconfigured():
    assert m.pipeline_decision(False)["configured"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_section_on():
    assert m.section_decision(True)["sections"] is True


def test_section_off():
    assert m.section_decision(False)["sections"] is False


def test_page_paginated():
    assert m.page_decision(True)["paginated"] is True


def test_page_unpaginated():
    assert m.page_decision(False)["paginated"] is False


def test_archive_on():
    assert m.archive_decision(True)["archived"] is True


def test_archive_off():
    assert m.archive_decision(False)["archived"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_backend_kind():
    assert m.backend_kind_decision("csv")["backend_kind"] == "csv"


def test_backend_kind_default():
    assert m.backend_kind_decision("")["backend_kind"] == "default"


def test_doc_item_label():
    assert m.doc_item_label_decision("table")["doc_item_label"] == "table"


def test_picture():
    assert m.picture_decision(True)["picture"] is True


def test_picture_off():
    assert m.picture_decision(False)["picture"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_format_option_decision():
    result = m.format_option_decision("sample")
    assert result["format"] == "sample"
    assert "reason" in result

def test_format_option_decision_default():
    result = m.format_option_decision("unknown_xyz")
    assert result["format"] == "unknown_xyz"
    assert "reason" in result

def test_embedded_picture_decision():
    assert m.embedded_picture_decision(True)["embedded"] is True

def test_embedded_picture_decision_off():
    assert m.embedded_picture_decision(False)["embedded"] is False

def test_native_pdf_decision():
    assert m.native_pdf_decision(True)["native"] is True

def test_native_pdf_decision_off():
    assert m.native_pdf_decision(False)["native"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_input_rejection_decision():
    assert m.input_rejection_decision(True)["rejected"] is True

def test_input_rejection_decision_off():
    assert m.input_rejection_decision(False)["rejected"] is False

def test_conversion_result_decision():
    assert m.conversion_result_decision(True)["completed"] is True

def test_conversion_result_decision_off():
    assert m.conversion_result_decision(False)["completed"] is False

def test_docling_version_decision():
    assert m.docling_version_decision(True)["versioned"] is True

def test_docling_version_decision_off():
    assert m.docling_version_decision(False)["versioned"] is False


def test_doc_format_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.doc_format_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.doc_format_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_export_format_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.export_format_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.export_format_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_table_structure_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.table_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.table_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_formula_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.formula_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.formula_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_doclang_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.doclang_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.doclang_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_image_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.image_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.image_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.code_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pipeline_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.pipeline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pipeline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_section_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.section_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.section_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_page_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.page_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.page_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_archive_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.archive_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.archive_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_kind_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.backend_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_doc_item_label_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.doc_item_label_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.doc_item_label_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_picture_decision():
    import capri_runtime.docling_patterns as m
    r1 = m.picture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.picture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
