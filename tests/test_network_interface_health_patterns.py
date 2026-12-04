"""Tests for network_interface_health_patterns."""

import pytest

from capri_runtime import network_interface_health_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_ERRORS, m.AREA_DROPS, m.AREA_DUPLEX,
        m.AREA_FLAPPING, m.AREA_COUNTERS, m.AREA_BASELINE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_ERRORS", "AREA_DROPS", "AREA_DUPLEX",
        "AREA_FLAPPING", "AREA_COUNTERS", "AREA_BASELINE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Interface errors diagnose interface errors and CRC error counters.') == m.AREA_ERRORS
    assert m.classify_pattern_area('Interface drops analyze output and input drops for congestion.') == m.AREA_DROPS
    assert m.classify_pattern_area('Duplex negotiation checks duplex negotiation and speed matching.') == m.AREA_DUPLEX
    assert m.classify_pattern_area('Flapping detection detects and diagnoses interface flapping.') == m.AREA_FLAPPING
    assert m.classify_pattern_area('Counter trends analyze counter trends with time windows.') == m.AREA_COUNTERS
    assert m.classify_pattern_area('Baseline capture captures baseline counters before analysis.') == m.AREA_BASELINE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_ERRORS) == m.IDIOMS[m.AREA_ERRORS]
    assert m.select_idiom(m.AREA_DROPS) == m.IDIOMS[m.AREA_DROPS]
    assert m.select_idiom(m.AREA_DUPLEX) == m.IDIOMS[m.AREA_DUPLEX]
    assert m.select_idiom(m.AREA_FLAPPING) == m.IDIOMS[m.AREA_FLAPPING]
    assert m.select_idiom(m.AREA_COUNTERS) == m.IDIOMS[m.AREA_COUNTERS]
    assert m.select_idiom(m.AREA_BASELINE) == m.IDIOMS[m.AREA_BASELINE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('counters cleared before saving a baseline', ['clear_counters'])),
        (('link analyzed looking at only one side', ['one_side_only'])),
        (('all historical crcs assumed to be active problems without time window', ['all_crcs_active'])),
        (('auto-negotiation mixed with fixed speed or duplex on one side', ['duplex_mismatch'])),
        (('output drops treated as a cable problem before checking congestion', ['drops_as_cable'])),
        (('counter trends analyzed without baseline counters', ['no_baseline'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Interface health diagnoses error and CRC counters, analyzes drops for congestion, checks duplex negotiation, detects flapping, analyzes counter trends with time windows, and captures baselines.') == []


def test_review_is_frozen_dataclass():
    review = m.review_network_interface_health_code('Interface health diagnoses error and CRC counters, analyzes drops for congestion, checks duplex negotiation, detects flapping, analyzes counter trends with time windows, and captures baselines.')
    assert review.area == m.classify_pattern_area('Interface health diagnoses error and CRC counters, analyzes drops for congestion, checks duplex negotiation, detects flapping, analyzes counter trends with time windows, and captures baselines.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_network_interface_health_code('Interface health diagnoses error and CRC counters, analyzes drops for congestion, checks duplex negotiation, detects flapping, analyzes counter trends with time windows, and captures baselines.')
    out = m.format_review(review)
    assert "# Network Interface Health Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['counters cleared before saving a baseline', 'link analyzed looking at only one side', 'all historical crcs assumed to be active problems without time window', 'auto-negotiation mixed with fixed speed or duplex on one side', 'output drops treated as a cable problem before checking congestion', 'counter trends analyzed without baseline counters'])
    review = m.review_network_interface_health_code(code)
    assert set(review.anti_patterns) == {'duplex_mismatch', 'drops_as_cable', 'clear_counters', 'all_crcs_active', 'one_side_only', 'no_baseline'}


def test_network_interface_health_patterns_interface_errors_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_interface_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_interface_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_network_interface_health_patterns_interface_drops_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_interface_drops_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_interface_drops_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_network_interface_health_patterns_duplex_negotiation_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_duplex_negotiation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_duplex_negotiation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_network_interface_health_patterns_flapping_detection_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_flapping_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_flapping_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_network_interface_health_patterns_counter_trends_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_counter_trends_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_counter_trends_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_network_interface_health_patterns_baseline_capture_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_baseline_capture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_baseline_capture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_network_interface_health_patterns_anti_clear_counters_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_anti_clear_counters_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_anti_clear_counters_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_network_interface_health_patterns_anti_one_side_only_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_anti_one_side_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_anti_one_side_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_network_interface_health_patterns_anti_all_crcs_active_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_anti_all_crcs_active_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_anti_all_crcs_active_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_network_interface_health_patterns_anti_duplex_mismatch_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_anti_duplex_mismatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_anti_duplex_mismatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_network_interface_health_patterns_anti_drops_as_cable_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_anti_drops_as_cable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_anti_drops_as_cable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_network_interface_health_patterns_anti_no_baseline_decision():
    import capri_runtime.network_interface_health_patterns as m
    r1 = m.network_interface_health_patterns_anti_no_baseline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.network_interface_health_patterns_anti_no_baseline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
