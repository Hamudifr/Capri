"""Tests for network_bgp_diagnostics_patterns."""

import pytest

from capri_runtime import network_bgp_diagnostics_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_NEIGHBOR, m.AREA_ROUTES, m.AREA_PREFIX,
        m.AREA_ASPATH, m.AREA_EVIDENCE, m.AREA_RESET,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_NEIGHBOR", "AREA_ROUTES", "AREA_PREFIX",
        "AREA_ASPATH", "AREA_EVIDENCE", "AREA_RESET",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Neighbor state diagnoses BGP neighbor state transitions and sessions.') == m.AREA_NEIGHBOR
    assert m.classify_pattern_area('Route exchange inspects route advertisement, reception, and exchange.') == m.AREA_ROUTES
    assert m.classify_pattern_area('Prefix policy applies prefix policy and filtering.') == m.AREA_PREFIX
    assert m.classify_pattern_area('AS path inspects AS paths with token boundaries and path analysis.') == m.AREA_ASPATH
    assert m.classify_pattern_area('Evidence collection collects evidence safely without disruption.') == m.AREA_EVIDENCE
    assert m.classify_pattern_area('Reset analysis analyzes reset reasons from logs before action.') == m.AREA_RESET


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_NEIGHBOR) == m.IDIOMS[m.AREA_NEIGHBOR]
    assert m.select_idiom(m.AREA_ROUTES) == m.IDIOMS[m.AREA_ROUTES]
    assert m.select_idiom(m.AREA_PREFIX) == m.IDIOMS[m.AREA_PREFIX]
    assert m.select_idiom(m.AREA_ASPATH) == m.IDIOMS[m.AREA_ASPATH]
    assert m.select_idiom(m.AREA_EVIDENCE) == m.IDIOMS[m.AREA_EVIDENCE]
    assert m.select_idiom(m.AREA_RESET) == m.IDIOMS[m.AREA_RESET]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('active neighbor state assumed to mean the remote side is down', ['active_assumed_down'])),
        (('vrf and address family differences ignored in diagnostics', ['ignoring_vrf'])),
        (('broad as-path regex used without token boundaries', ['broad_aspath'])),
        (('peer hard-reset before reading reset reason and logs', ['hard_reset'])),
        (('missing received-routes output treated as proof no routes arrived', ['missing_routes_proof'])),
        (('evidence collected in a way that disrupts the network', ['disruptive_evidence'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('BGP diagnostics inspect neighbor state transitions, route exchange, prefix policy, AS paths with token boundaries, collect evidence safely, and analyze reset reasons from logs before action.') == []


def test_review_is_frozen_dataclass():
    review = m.review_network_bgp_diagnostics_code('BGP diagnostics inspect neighbor state transitions, route exchange, prefix policy, AS paths with token boundaries, collect evidence safely, and analyze reset reasons from logs before action.')
    assert review.area == m.classify_pattern_area('BGP diagnostics inspect neighbor state transitions, route exchange, prefix policy, AS paths with token boundaries, collect evidence safely, and analyze reset reasons from logs before action.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_network_bgp_diagnostics_code('BGP diagnostics inspect neighbor state transitions, route exchange, prefix policy, AS paths with token boundaries, collect evidence safely, and analyze reset reasons from logs before action.')
    out = m.format_review(review)
    assert "# Network BGP Diagnostics Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['active neighbor state assumed to mean the remote side is down', 'vrf and address family differences ignored in diagnostics', 'broad as-path regex used without token boundaries', 'peer hard-reset before reading reset reason and logs', 'missing received-routes output treated as proof no routes arrived', 'evidence collected in a way that disrupts the network'])
    review = m.review_network_bgp_diagnostics_code(code)
    assert set(review.anti_patterns) == {'broad_aspath', 'active_assumed_down', 'missing_routes_proof', 'ignoring_vrf', 'disruptive_evidence', 'hard_reset'}
