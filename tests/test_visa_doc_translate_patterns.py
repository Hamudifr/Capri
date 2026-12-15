"""Tests for visa_doc_translate_patterns."""

import pytest

from capri_runtime import visa_doc_translate_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_CONVERT, m.AREA_OCR, m.AREA_TRANSLATE,
        m.AREA_LAYOUT, m.AREA_FONTS, m.AREA_PRESENTATION,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_CONVERT", "AREA_OCR", "AREA_TRANSLATE",
        "AREA_LAYOUT", "AREA_FONTS", "AREA_PRESENTATION",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('convert heic images to png with exif rotation') == m.AREA_CONVERT
    assert m.classify_pattern_area('extract text with ocr from the certificate images') == m.AREA_OCR
    assert m.classify_pattern_area('translate the text into a bilingual form') == m.AREA_TRANSLATE
    assert m.classify_pattern_area('layout the pdf with the original image and the new text') == m.AREA_LAYOUT
    assert m.classify_pattern_area('embed fonts that support every character') == m.AREA_FONTS
    assert m.classify_pattern_area('keep the file naming professional') == m.AREA_PRESENTATION


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_CONVERT) == m.IDIOMS[m.AREA_CONVERT]
    assert m.select_idiom(m.AREA_OCR) == m.IDIOMS[m.AREA_OCR]
    assert m.select_idiom(m.AREA_TRANSLATE) == m.IDIOMS[m.AREA_TRANSLATE]
    assert m.select_idiom(m.AREA_LAYOUT) == m.IDIOMS[m.AREA_LAYOUT]
    assert m.select_idiom(m.AREA_FONTS) == m.IDIOMS[m.AREA_FONTS]
    assert m.select_idiom(m.AREA_PRESENTATION) == m.IDIOMS[m.AREA_PRESENTATION]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('ocr text extraction skipped while laying out the pdf', ['ocr_skipped_layout'])),
        (('raw ocr text placed directly into the pdf', ['raw_text_placed'])),
        (('the pdf layout cramped with margins ignored', ['layout_cramped'])),
        (('the numerals on the certificate are translated', ['numerals_translated'])),
        (('names and identity details altered during translation', ['names_altered'])),
        (('the font is missing glyphs for the characters', ['font_missing_supported'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The heic images are converted with exif rotation, text is extracted and translated, and the pdf embeds supported fonts.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_visa_doc_translate_code('The heic images are converted with exif rotation, text is extracted and translated, and the pdf embeds supported fonts.')
    assert review.area == m.classify_pattern_area('The heic images are converted with exif rotation, text is extracted and translated, and the pdf embeds supported fonts.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_visa_doc_translate_code('The heic images are converted with exif rotation, text is extracted and translated, and the pdf embeds supported fonts.')
    out = m.format_review(review)
    assert "# Visa Doc Translate Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['ocr text extraction skipped while laying out the pdf', 'raw ocr text placed directly into the pdf', 'the pdf layout cramped with margins ignored', 'the numerals on the certificate are translated', 'names and identity details altered during translation', 'the font is missing glyphs for the characters'])
    review = m.review_visa_doc_translate_code(code)
    assert set(review.anti_patterns) == {'font_missing_supported', 'ocr_skipped_layout', 'numerals_translated', 'layout_cramped', 'names_altered', 'raw_text_placed'}


def test_visa_doc_translate_patterns_heic_png_conversion_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_heic_png_conversion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_heic_png_conversion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_visa_doc_translate_patterns_ocr_extraction_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_ocr_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_ocr_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_visa_doc_translate_patterns_bilingual_translation_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_bilingual_translation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_bilingual_translation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_visa_doc_translate_patterns_pdf_layout_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_pdf_layout_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_pdf_layout_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_visa_doc_translate_patterns_font_embedding_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_font_embedding_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_font_embedding_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_visa_doc_translate_patterns_professional_presentation_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_professional_presentation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_professional_presentation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_visa_doc_translate_patterns_anti_ocr_skipped_layout_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_anti_ocr_skipped_layout_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_anti_ocr_skipped_layout_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_visa_doc_translate_patterns_anti_raw_text_placed_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_anti_raw_text_placed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_anti_raw_text_placed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_visa_doc_translate_patterns_anti_layout_cramped_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_anti_layout_cramped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_anti_layout_cramped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_visa_doc_translate_patterns_anti_numerals_translated_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_anti_numerals_translated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_anti_numerals_translated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_visa_doc_translate_patterns_anti_names_altered_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_anti_names_altered_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_anti_names_altered_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_visa_doc_translate_patterns_anti_font_missing_supported_decision():
    import capri_runtime.visa_doc_translate_patterns as m
    r1 = m.visa_doc_translate_patterns_anti_font_missing_supported_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.visa_doc_translate_patterns_anti_font_missing_supported_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
