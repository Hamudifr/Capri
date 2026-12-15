"""Tests for capri_runtime.bengali_nlp_patterns (S563)."""

import dataclasses

import pytest

from capri_runtime.bengali_nlp_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_COLLATION, AREA_COUNTING, AREA_DIGITS,
    AREA_NORMALIZE, AREA_STORAGE, AREA_ZERO_WIDTH,
    BengaliNlpReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_bengali_nlp_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("unicode nfc normalization", AREA_NORMALIZE),
    ("grapheme cluster count", AREA_COUNTING),
    ("isdigit digit handling", AREA_DIGITS),
    ("bengali collator sort", AREA_COLLATION),
    ("zwnj and zwsp handling", AREA_ZERO_WIDTH),
    ("utf8mb4 storage", AREA_STORAGE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_normalization():
    assert classify_pattern_area("unrelated") == AREA_NORMALIZE


@pytest.mark.parametrize("area", [AREA_COLLATION, AREA_COUNTING, AREA_DIGITS, AREA_NORMALIZE, AREA_STORAGE, AREA_ZERO_WIDTH])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_NORMALIZE)


@pytest.mark.parametrize("anti,code", [
    ("ascii_transliteration", "bengali ascii transliteration instead"),
    ("code_point_counting", "count code points for truncate"),
    ("isdigit_ascii", "isdigit used as ascii only"),
    ("zwnj_stripped", "strip zwnj from text"),
    ("no_nfc", "no nfc normalization at boundary"),
    ("latin_storage", "utf8 mysql storage used"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "ascii_transliteration": "proper unicode used for bengali",
        "code_point_counting": "grapheme cluster count used",
        "isdigit_ascii": "allowlist used with isdigit",
        "zwnj_stripped": "zwnj preserved in text",
        "no_nfc": "nfc normalized at boundary",
        "latin_storage": "utf8mb4 storage used",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_bengali_nlp_code("unicode nfc normalization")
    assert isinstance(review, BengaliNlpReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_COLLATION


def test_review_clean_code_no_anti_patterns():
    review = review_bengali_nlp_code("proper unicode used for bengali")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_bengali_nlp_code("no nfc normalization at boundary")
    text = format_review(review)
    assert "Bengali NLP Review" in text
    assert review.area in text
    assert "no_nfc" in text


def test_bengali_nlp_patterns_unicode_normalization_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_unicode_normalization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_unicode_normalization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bengali_nlp_patterns_grapheme_counting_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_grapheme_counting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_grapheme_counting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bengali_nlp_patterns_digit_handling_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_digit_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_digit_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bengali_nlp_patterns_collation_sorting_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_collation_sorting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_collation_sorting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bengali_nlp_patterns_zero_width_hygiene_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_zero_width_hygiene_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_zero_width_hygiene_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bengali_nlp_patterns_storage_encoding_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_storage_encoding_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_storage_encoding_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bengali_nlp_patterns_anti_ascii_transliteration_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_anti_ascii_transliteration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_anti_ascii_transliteration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bengali_nlp_patterns_anti_code_point_counting_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_anti_code_point_counting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_anti_code_point_counting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bengali_nlp_patterns_anti_isdigit_ascii_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_anti_isdigit_ascii_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_anti_isdigit_ascii_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bengali_nlp_patterns_anti_zwnj_stripped_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_anti_zwnj_stripped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_anti_zwnj_stripped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bengali_nlp_patterns_anti_no_nfc_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_anti_no_nfc_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_anti_no_nfc_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bengali_nlp_patterns_anti_latin_storage_decision():
    import capri_runtime.bengali_nlp_patterns as m
    r1 = m.bengali_nlp_patterns_anti_latin_storage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bengali_nlp_patterns_anti_latin_storage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
