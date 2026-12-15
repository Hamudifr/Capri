"""Tests for the Cisco IOS / IOS-XE review patterns core (S386)."""

import dataclasses

import pytest

from capri_runtime.cisco_ios_patterns import (
    AREA_ACL,
    AREA_CHANGE_WINDOW,
    AREA_INTERFACE,
    AREA_MODES,
    AREA_READONLY,
    AREA_WILDCARDS,
    ANTI_PATTERNS,
    IDIOMS,
    PATTERN_AREAS,
    IOSReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_ios_code,
    select_idiom,
)


class TestClassifyPatternArea:
    def test_modes(self):
        assert classify_pattern_area("running-config startup-config configure terminal mode") == AREA_MODES

    def test_readonly(self):
        assert classify_pattern_area("show commands read-only evidence") == AREA_READONLY

    def test_wildcards(self):
        assert classify_pattern_area("wildcard mask subnet mask") == AREA_WILDCARDS

    def test_acl(self):
        assert classify_pattern_area("acl access-list permit deny direction") == AREA_ACL

    def test_interface(self):
        assert classify_pattern_area("interface switchport native vlan trunk") == AREA_INTERFACE

    def test_change_window(self):
        assert classify_pattern_area("change window before/after baseline save") == AREA_CHANGE_WINDOW

    def test_default_is_modes(self):
        assert classify_pattern_area("unrelated topic") == AREA_MODES

    def test_case_insensitive_and_trims(self):
        assert classify_pattern_area("  WILDCARD mask  ") == AREA_WILDCARDS


class TestIdioms:
    def test_every_area_has_idiom(self):
        assert set(IDIOMS) == set(PATTERN_AREAS)
        for area, idiom in IDIOMS.items():
            assert idiom

    def test_modes_idiom(self):
        assert "startup-config" in select_idiom(AREA_MODES)

    def test_wildcards_idiom(self):
        assert "wildcard" in select_idiom(AREA_WILDCARDS)

    def test_acl_idiom(self):
        assert "direction" in select_idiom(AREA_ACL)

    def test_unknown_area_falls_back(self):
        assert select_idiom("bogus") == IDIOMS[AREA_MODES]


class TestAntiPatterns:
    def test_registry_nonempty(self):
        assert len(ANTI_PATTERNS) >= 5

    def test_save_before_validation(self):
        code = "configure terminal\ninterface Gi0/1\ncopy running-config startup-config"
        assert "save_before_validation" in detect_anti_pattern(code)

    def test_save_with_show_not_flagged(self):
        code = "show running-config\ncopy running-config startup-config"
        assert "save_before_validation" not in detect_anti_pattern(code)

    def test_subnet_mask_as_wildcard(self):
        code = "ip access-list extended WEB\n 10 permit tcp 192.0.2.0 255.255.255.0 any eq 443"
        assert "subnet_mask_as_wildcard" in detect_anti_pattern(code)

    def test_true_wildcard_not_flagged(self):
        code = "ip access-list extended WEB\n 10 permit tcp 192.0.2.0 0.0.0.255 any eq 443"
        assert "subnet_mask_as_wildcard" not in detect_anti_pattern(code)

    def test_wrong_acl_direction(self):
        code = "interface Gi0/1\n ip access-group WEB out\n! management jump host"
        assert "wrong_acl_direction" in detect_anti_pattern(code)

    def test_disable_acl_troubleshoot(self):
        code = "interface Gi0/1\n no ip access-group WEB in"
        assert "disable_acl_troubleshoot" in detect_anti_pattern(code)

    def test_paste_full_config(self):
        code = "paste the full running-config into the ticket"
        assert "paste_full_config" in detect_anti_pattern(code)

    def test_clean_config_has_none(self):
        code = "interface GigabitEthernet0/1\n description UPLINK-TO-CORE\n no shutdown"
        assert detect_anti_pattern(code) == []

    def test_multiple_detected(self):
        code = "interface Gi0/1\n no ip access-group WEB in\n no route-map RM"
        found = detect_anti_pattern(code)
        assert "disable_acl_troubleshoot" in found


class TestReview:
    def test_review_classifies_and_detects(self):
        code = "ip access-list extended WEB\n 10 permit tcp 192.0.2.0 255.255.255.0 any eq 443"
        review = review_ios_code(code)
        assert review.area == AREA_ACL
        assert "subnet_mask_as_wildcard" in review.anti_patterns

    def test_review_readonly_area(self):
        review = review_ios_code("show version\nshow interfaces status\nshow spanning-tree")
        assert review.area == AREA_READONLY

    def test_review_clean_no_anti_patterns(self):
        review = review_ios_code("interface GigabitEthernet0/1\n description UPLINK-TO-CORE\n no shutdown")
        assert review.anti_patterns == ()

    def test_review_frozen(self):
        review = review_ios_code("show version")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_idiom_present(self):
        review = review_ios_code("wildcard mask subnet mask")
        assert review.idiom == select_idiom(review.area)


class TestFormatReview:
    def test_contains_sections(self):
        review = review_ios_code("show version")
        text = format_review(review)
        assert "Cisco IOS Pattern Review" in text
        assert "area:" in text
        assert "idiom:" in text

    def test_anti_patterns_none(self):
        text = format_review(review_ios_code("show version"))
        assert "anti-patterns: none" in text

    def test_anti_patterns_listed(self):
        code = "ip access-list extended WEB\n 10 permit tcp 192.0.2.0 255.255.255.0 any eq 443"
        text = format_review(review_ios_code(code))
        assert "subnet_mask_as_wildcard" in text


def test_cisco_ios_patterns_mode_reference_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_mode_reference_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_mode_reference_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_read_only_collection_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_read_only_collection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_read_only_collection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_wildcard_masks_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_wildcard_masks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_wildcard_masks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_acl_placement_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_acl_placement_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_acl_placement_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_interface_hygiene_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_interface_hygiene_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_interface_hygiene_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_change_window_verification_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_change_window_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_change_window_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_anti_save_before_validation_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_anti_save_before_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_anti_save_before_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_anti_subnet_mask_as_wildcard_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_anti_subnet_mask_as_wildcard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_anti_subnet_mask_as_wildcard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_anti_wrong_acl_direction_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_anti_wrong_acl_direction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_anti_wrong_acl_direction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_anti_disable_acl_troubleshoot_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_anti_disable_acl_troubleshoot_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_anti_disable_acl_troubleshoot_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_anti_paste_full_config_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_anti_paste_full_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_anti_paste_full_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cisco_ios_patterns_area_classify_decision():
    import capri_runtime.cisco_ios_patterns as m
    r1 = m.cisco_ios_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cisco_ios_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2
