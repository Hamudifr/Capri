"""Tests for network_config_validation_patterns."""

import pytest

from capri_runtime import network_config_validation_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_DANGEROUS, m.AREA_ADDRESSES, m.AREA_SUBNETS,
        m.AREA_STALE, m.AREA_MGMT, m.AREA_DRYRUN,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_DANGEROUS", "AREA_ADDRESSES", "AREA_SUBNETS",
        "AREA_STALE", "AREA_MGMT", "AREA_DRYRUN",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Dangerous commands identify dangerous commands in configuration.') == m.AREA_DANGEROUS
    assert m.classify_pattern_area('Duplicate addresses detect duplicate IP addresses and conflicts.') == m.AREA_ADDRESSES
    assert m.classify_pattern_area('Subnet overlaps detect overlapping subnets and routing conflicts.') == m.AREA_SUBNETS
    assert m.classify_pattern_area('Stale references detect stale references and dangling config.') == m.AREA_STALE
    assert m.classify_pattern_area('Management plane assesses management-plane risk and security hygiene.') == m.AREA_MGMT
    assert m.classify_pattern_area('Dry-run diff validates generated config with dry-run diffs.') == m.AREA_DRYRUN


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_DANGEROUS) == m.IDIOMS[m.AREA_DANGEROUS]
    assert m.select_idiom(m.AREA_ADDRESSES) == m.IDIOMS[m.AREA_ADDRESSES]
    assert m.select_idiom(m.AREA_SUBNETS) == m.IDIOMS[m.AREA_SUBNETS]
    assert m.select_idiom(m.AREA_STALE) == m.IDIOMS[m.AREA_STALE]
    assert m.select_idiom(m.AREA_MGMT) == m.IDIOMS[m.AREA_MGMT]
    assert m.select_idiom(m.AREA_DRYRUN) == m.IDIOMS[m.AREA_DRYRUN]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('regex validation treated as a device parser for configuration', ['regex_as_parser'])),
        (('generated config applied without a dry-run diff', ['no_dryrun'])),
        (('snmpv2 community strings recommended as monitoring requirement', ['snmpv2_recommended'])),
        (('regex checking vty blocks that spans unrelated config sections', ['spanning_regex'])),
        (('firewall behavior tested by disabling acls instead of reading counters', ['acl_disable'])),
        (('stale references and dangling config not detected', ['missing_stale_check'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Network config validation identifies dangerous commands, detects duplicate addresses and subnet overlaps, finds stale references, assesses management-plane risk, and validates with dry-run diffs.') == []


def test_review_is_frozen_dataclass():
    review = m.review_network_config_validation_code('Network config validation identifies dangerous commands, detects duplicate addresses and subnet overlaps, finds stale references, assesses management-plane risk, and validates with dry-run diffs.')
    assert review.area == m.classify_pattern_area('Network config validation identifies dangerous commands, detects duplicate addresses and subnet overlaps, finds stale references, assesses management-plane risk, and validates with dry-run diffs.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_network_config_validation_code('Network config validation identifies dangerous commands, detects duplicate addresses and subnet overlaps, finds stale references, assesses management-plane risk, and validates with dry-run diffs.')
    out = m.format_review(review)
    assert "# Network Config Validation Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['regex validation treated as a device parser for configuration', 'generated config applied without a dry-run diff', 'snmpv2 community strings recommended as monitoring requirement', 'regex checking vty blocks that spans unrelated config sections', 'firewall behavior tested by disabling acls instead of reading counters', 'stale references and dangling config not detected'])
    review = m.review_network_config_validation_code(code)
    assert set(review.anti_patterns) == {'no_dryrun', 'regex_as_parser', 'acl_disable', 'snmpv2_recommended', 'missing_stale_check', 'spanning_regex'}
