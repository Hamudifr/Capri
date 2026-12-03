"""Tests for contract_first_patterns."""

import pytest

from capri_runtime import contract_first_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_CANONICAL, m.AREA_CONSUMER, m.AREA_DEFINE,
        m.AREA_GENERATE, m.AREA_VERIFY, m.AREA_INTEGRATE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_CANONICAL", "AREA_CONSUMER", "AREA_DEFINE",
        "AREA_GENERATE", "AREA_VERIFY", "AREA_INTEGRATE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('choose one canonical contract artifact per boundary') == m.AREA_CANONICAL
    assert m.classify_pattern_area('describe consumer jobs before defining the contract') == m.AREA_CONSUMER
    assert m.classify_pattern_area('define the smallest useful contract with constraints') == m.AREA_DEFINE
    assert m.classify_pattern_area('generate consumer types from the contract') == m.AREA_GENERATE
    assert m.classify_pattern_area('verify provider responses against the contract') == m.AREA_VERIFY
    assert m.classify_pattern_area('integrate by comparing both sides to the artifact') == m.AREA_INTEGRATE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_CANONICAL) == m.IDIOMS[m.AREA_CANONICAL]
    assert m.select_idiom(m.AREA_CONSUMER) == m.IDIOMS[m.AREA_CONSUMER]
    assert m.select_idiom(m.AREA_DEFINE) == m.IDIOMS[m.AREA_DEFINE]
    assert m.select_idiom(m.AREA_GENERATE) == m.IDIOMS[m.AREA_GENERATE]
    assert m.select_idiom(m.AREA_VERIFY) == m.IDIOMS[m.AREA_VERIFY]
    assert m.select_idiom(m.AREA_INTEGRATE) == m.IDIOMS[m.AREA_INTEGRATE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('the database shape leaked directly to consumers', ['provider_guesswork'])),
        (('the payload shape maintained in multiple independent copies', ['duplicate_truth'])),
        (('compile-time types used as the only proof of compatibility', ['types_as_only_proof'])),
        (('a private field renamed without changing the contract', ['private_field_change'])),
        (('the contract generated only after both sides finish', ['contract_after_impl'])),
        (('contract refs resolved from untrusted origins', ['unsafe_ref_resolution'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('One canonical artifact governs the boundary, consumer types are generated from it, and provider responses are verified against it.') == []


def test_review_is_frozen_dataclass():
    review = m.review_contract_first_code('One canonical artifact governs the boundary, consumer types are generated from it, and provider responses are verified against it.')
    assert review.area == m.classify_pattern_area('One canonical artifact governs the boundary, consumer types are generated from it, and provider responses are verified against it.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_contract_first_code('One canonical artifact governs the boundary, consumer types are generated from it, and provider responses are verified against it.')
    out = m.format_review(review)
    assert "# Contract First Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['the database shape leaked directly to consumers', 'the payload shape maintained in multiple independent copies', 'compile-time types used as the only proof of compatibility', 'a private field renamed without changing the contract', 'the contract generated only after both sides finish', 'contract refs resolved from untrusted origins'])
    review = m.review_contract_first_code(code)
    assert set(review.anti_patterns) == {'unsafe_ref_resolution', 'private_field_change', 'types_as_only_proof', 'duplicate_truth', 'provider_guesswork', 'contract_after_impl'}
