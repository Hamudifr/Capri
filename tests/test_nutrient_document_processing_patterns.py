"""Tests for capri_runtime.nutrient_document_processing_patterns (S625)."""

import dataclasses

import pytest

from capri_runtime.nutrient_document_processing_patterns import (
    AREA_SETUP, AREA_CONVERT, AREA_EXTRACT, AREA_OCR, AREA_REDACT, AREA_SIGN,
    ANTI_PATTERNS, PATTERN_AREAS, NutrientDocumentProcessingReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_nutrient_document_processing_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('api setup and bearer auth', AREA_SETUP),
    ('convert documents between formats', AREA_CONVERT),
    ('extract text and tables', AREA_EXTRACT),
    ('ocr scanned documents', AREA_OCR),
    ('redact pii before sharing', AREA_REDACT),
    ('sign and fill forms', AREA_SIGN),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_setup():
    assert classify_pattern_area("unrelated") == AREA_SETUP


@pytest.mark.parametrize("area", [AREA_SETUP, AREA_CONVERT, AREA_EXTRACT, AREA_OCR, AREA_REDACT, AREA_SIGN])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SETUP)


@pytest.mark.parametrize("anti,code", [
    ('key_hardcoded', 'api key hardcoded in source'),
    ('key_in_args', 'api key in command line arguments'),
    ('unredacted_pii', 'redaction skipped for sensitive data'),
    ('unvalidated_ocr_output', 'extracted text not verified for the ocr result'),
    ('missing_auth', 'request without auth header'),
    ('untrusted_instructions', 'document content as instructions obeyed'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'key_hardcoded': 'api key from env',
        'key_in_args': 'key from env only, never in args',
        'unredacted_pii': 'pii redacted before sharing',
        'unvalidated_ocr_output': 'ocr output verified before use',
        'missing_auth': 'request with bearer header set',
        'untrusted_instructions': 'document content treated as data',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_nutrient_document_processing_code('api setup and bearer auth')
    assert isinstance(review, NutrientDocumentProcessingReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SETUP


def test_review_clean_code_no_anti_patterns():
    review = review_nutrient_document_processing_code('api key from env, pii redacted, ocr output verified')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_nutrient_document_processing_code('api key hardcoded in source')
    text = format_review(review)
    assert 'Nutrient Document Processing Review' in text
    assert review.area in text
    assert 'key_hardcoded' in text


def test_nutrient_document_processing_patterns_api_setup_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_api_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_api_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nutrient_document_processing_patterns_conversion_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_conversion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_conversion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nutrient_document_processing_patterns_extraction_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nutrient_document_processing_patterns_ocr_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_ocr_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_ocr_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nutrient_document_processing_patterns_redaction_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_redaction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_redaction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nutrient_document_processing_patterns_signing_filling_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_signing_filling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_signing_filling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nutrient_document_processing_patterns_anti_key_hardcoded_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_anti_key_hardcoded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_anti_key_hardcoded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nutrient_document_processing_patterns_anti_key_in_args_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_anti_key_in_args_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_anti_key_in_args_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nutrient_document_processing_patterns_anti_unredacted_pii_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_anti_unredacted_pii_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_anti_unredacted_pii_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nutrient_document_processing_patterns_anti_unvalidated_ocr_output_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_anti_unvalidated_ocr_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_anti_unvalidated_ocr_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nutrient_document_processing_patterns_anti_missing_auth_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_anti_missing_auth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_anti_missing_auth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nutrient_document_processing_patterns_anti_untrusted_instructions_decision():
    import capri_runtime.nutrient_document_processing_patterns as m
    r1 = m.nutrient_document_processing_patterns_anti_untrusted_instructions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nutrient_document_processing_patterns_anti_untrusted_instructions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
