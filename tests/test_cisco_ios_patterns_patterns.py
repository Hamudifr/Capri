"""Tests for cisco_ios_patterns_patterns."""

import pytest

from capri_runtime import cisco_ios_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SHOW, m.AREA_DIFF, m.AREA_MASKS,
        m.AREA_ACL, m.AREA_HYGIENE, m.AREA_WINDOW,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SHOW", "AREA_DIFF", "AREA_MASKS",
        "AREA_ACL", "AREA_HYGIENE", "AREA_WINDOW",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('capture current state with read-only show commands') == m.AREA_SHOW
    assert m.classify_pattern_area('review the exact candidate config before applying') == m.AREA_DIFF
    assert m.classify_pattern_area('verify wildcard masks in acl and routing statements') == m.AREA_MASKS
    assert m.classify_pattern_area('confirm acl direction before applying') == m.AREA_ACL
    assert m.classify_pattern_area('document interfaces with clear descriptions and modes') == m.AREA_HYGIENE
    assert m.classify_pattern_area('run before and after checks in the change window') == m.AREA_WINDOW


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SHOW) == m.IDIOMS[m.AREA_SHOW]
    assert m.select_idiom(m.AREA_DIFF) == m.IDIOMS[m.AREA_DIFF]
    assert m.select_idiom(m.AREA_MASKS) == m.IDIOMS[m.AREA_MASKS]
    assert m.select_idiom(m.AREA_ACL) == m.IDIOMS[m.AREA_ACL]
    assert m.select_idiom(m.AREA_HYGIENE) == m.IDIOMS[m.AREA_HYGIENE]
    assert m.select_idiom(m.AREA_WINDOW) == m.IDIOMS[m.AREA_WINDOW]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('configuration saved before post-change checks pass', ['unsaved_before_check'])),
        (('a subnet mask used where ios expects a wildcard mask', ['subnet_as_wildcard'])),
        (('an acl applied to the wrong interface direction', ['wrong_acl_direction'])),
        (('troubleshooting done by disabling acls or authentication', ['troubleshoot_by_disabling'])),
        (('full configs pasted into public tools without sanitizing', ['full_config_leak'])),
        (('a generated config applied without a device-specific diff', ['generated_config_blind'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The change window captures state with read-only show commands, validates the config, and saves only after the checks pass.') == []


def test_review_is_frozen_dataclass():
    review = m.review_cisco_ios_code('The change window captures state with read-only show commands, validates the config, and saves only after the checks pass.')
    assert review.area == m.classify_pattern_area('The change window captures state with read-only show commands, validates the config, and saves only after the checks pass.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_cisco_ios_code('The change window captures state with read-only show commands, validates the config, and saves only after the checks pass.')
    out = m.format_review(review)
    assert "# Cisco IOS Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['configuration saved before post-change checks pass', 'a subnet mask used where ios expects a wildcard mask', 'an acl applied to the wrong interface direction', 'troubleshooting done by disabling acls or authentication', 'full configs pasted into public tools without sanitizing', 'a generated config applied without a device-specific diff'])
    review = m.review_cisco_ios_code(code)
    assert set(review.anti_patterns) == {'generated_config_blind', 'full_config_leak', 'unsaved_before_check', 'subnet_as_wildcard', 'troubleshoot_by_disabling', 'wrong_acl_direction'}


def test_cisco_ios_patterns_patterns_read_only_show_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_read_only_show_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_read_only_show_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_patterns_candidate_diff_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_candidate_diff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_candidate_diff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_patterns_wildcard_masks_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_wildcard_masks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_wildcard_masks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_patterns_acl_placement_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_acl_placement_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_acl_placement_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_patterns_interface_hygiene_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_interface_hygiene_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_interface_hygiene_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_patterns_change_window_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_change_window_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_change_window_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_patterns_anti_unsaved_before_check_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_anti_unsaved_before_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_anti_unsaved_before_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_patterns_anti_subnet_as_wildcard_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_anti_subnet_as_wildcard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_anti_subnet_as_wildcard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_patterns_anti_wrong_acl_direction_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_anti_wrong_acl_direction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_anti_wrong_acl_direction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_patterns_anti_troubleshoot_by_disabling_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_anti_troubleshoot_by_disabling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_anti_troubleshoot_by_disabling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_patterns_anti_full_config_leak_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_anti_full_config_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_anti_full_config_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_patterns_anti_generated_config_blind_decision():
    import capri_runtime.cisco_ios_patterns_patterns as m
    r1 = m.cisco_ios_patterns_patterns_anti_generated_config_blind_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_patterns_anti_generated_config_blind_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
