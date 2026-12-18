"""Tests for evm_token_decimals_patterns."""

import pytest

from capri_runtime import evm_token_decimals_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_LOOKUP, m.AREA_CACHE, m.AREA_MATH,
        m.AREA_BRIDGED, m.AREA_NORMALIZE, m.AREA_DEFENSIVE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_LOOKUP", "AREA_CACHE", "AREA_MATH",
        "AREA_BRIDGED", "AREA_NORMALIZE", "AREA_DEFENSIVE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Runtime lookup queries decimals at runtime for every token instead of hardcoding.') == m.AREA_LOOKUP
    assert m.classify_pattern_area('Chain-aware caching caches decimals by chain and token address pair.') == m.AREA_CACHE
    assert m.classify_pattern_area('Decimal math uses Decimal for all token value calculations instead of float.') == m.AREA_MATH
    assert m.classify_pattern_area('Bridged tokens handle precision drift across bridges explicitly.') == m.AREA_BRIDGED
    assert m.classify_pattern_area('Normalization safely normalizes amounts to a common decimal before comparison.') == m.AREA_NORMALIZE
    assert m.classify_pattern_area('Defensive handling catches decimals reverts and logs warnings before defaulting.') == m.AREA_DEFENSIVE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_LOOKUP) == m.IDIOMS[m.AREA_LOOKUP]
    assert m.select_idiom(m.AREA_CACHE) == m.IDIOMS[m.AREA_CACHE]
    assert m.select_idiom(m.AREA_MATH) == m.IDIOMS[m.AREA_MATH]
    assert m.select_idiom(m.AREA_BRIDGED) == m.IDIOMS[m.AREA_BRIDGED]
    assert m.select_idiom(m.AREA_NORMALIZE) == m.IDIOMS[m.AREA_NORMALIZE]
    assert m.select_idiom(m.AREA_DEFENSIVE) == m.IDIOMS[m.AREA_DEFENSIVE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('decimals hardcoded instead of queried at runtime', ['hardcoded_decimals'])),
        (('same decimals assumed across all chains for a symbol', ['wrong_decimals'])),
        (('integer or float math used for token value calculations', ['integer_math'])),
        (('repeated decimal lookups without caching', ['uncached_lookup'])),
        (('decimals silently defaulted without logging a warning', ['silent_default'])),
        (('bridged token precision drift ignored during normalization', ['bridge_drift'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Decimals are queried at runtime and cached per chain and token, arithmetic uses Decimal, bridged drift is handled, and failures are logged before defaulting.') == []


def test_review_is_frozen_dataclass():
    review = m.review_evm_token_decimals_code('Decimals are queried at runtime and cached per chain and token, arithmetic uses Decimal, bridged drift is handled, and failures are logged before defaulting.')
    assert review.area == m.classify_pattern_area('Decimals are queried at runtime and cached per chain and token, arithmetic uses Decimal, bridged drift is handled, and failures are logged before defaulting.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_evm_token_decimals_code('Decimals are queried at runtime and cached per chain and token, arithmetic uses Decimal, bridged drift is handled, and failures are logged before defaulting.')
    out = m.format_review(review)
    assert "# EVM Token Decimals Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['decimals hardcoded instead of queried at runtime', 'same decimals assumed across all chains for a symbol', 'integer or float math used for token value calculations', 'repeated decimal lookups without caching', 'decimals silently defaulted without logging a warning', 'bridged token precision drift ignored during normalization'])
    review = m.review_evm_token_decimals_code(code)
    assert set(review.anti_patterns) == {'uncached_lookup', 'integer_math', 'bridge_drift', 'hardcoded_decimals', 'wrong_decimals', 'silent_default'}


def test_evm_token_decimals_patterns_runtime_lookup_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_runtime_lookup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_runtime_lookup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evm_token_decimals_patterns_chain_aware_caching_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_chain_aware_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_chain_aware_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evm_token_decimals_patterns_decimal_math_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_decimal_math_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_decimal_math_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evm_token_decimals_patterns_bridged_tokens_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_bridged_tokens_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_bridged_tokens_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evm_token_decimals_patterns_normalization_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_normalization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_normalization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evm_token_decimals_patterns_defensive_handling_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_defensive_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_defensive_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evm_token_decimals_patterns_anti_hardcoded_decimals_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_anti_hardcoded_decimals_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_anti_hardcoded_decimals_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evm_token_decimals_patterns_anti_wrong_decimals_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_anti_wrong_decimals_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_anti_wrong_decimals_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evm_token_decimals_patterns_anti_integer_math_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_anti_integer_math_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_anti_integer_math_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evm_token_decimals_patterns_anti_uncached_lookup_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_anti_uncached_lookup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_anti_uncached_lookup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evm_token_decimals_patterns_anti_silent_default_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_anti_silent_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_anti_silent_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evm_token_decimals_patterns_anti_bridge_drift_decision():
    import capri_runtime.evm_token_decimals_patterns as m
    r1 = m.evm_token_decimals_patterns_anti_bridge_drift_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evm_token_decimals_patterns_anti_bridge_drift_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
