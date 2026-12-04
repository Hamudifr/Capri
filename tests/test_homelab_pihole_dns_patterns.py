"""Tests for capri_runtime.homelab_pihole_dns_patterns (S542)."""

import dataclasses

import pytest

from capri_runtime.homelab_pihole_dns_patterns import (
    AREA_BLOCKLISTS, AREA_DOH, AREA_INSTALL, AREA_INTEGRATE, AREA_LOCALDNS, AREA_TROUBLESHOOT,
    ANTI_PATTERNS, PATTERN_AREAS, HomelabPiholeDnsReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_homelab_pihole_dns_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("installation docker", AREA_INSTALL),
    ("dhcp integration router", AREA_INTEGRATE),
    ("blocklist management gravity", AREA_BLOCKLISTS),
    ("doh dnssec encryption", AREA_DOH),
    ("local dns resolution records", AREA_LOCALDNS),
    ("troubleshoot diagnostics", AREA_TROUBLESHOOT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_install():
    assert classify_pattern_area("unrelated") == AREA_INSTALL


@pytest.mark.parametrize("area", [AREA_BLOCKLISTS, AREA_DOH, AREA_INSTALL, AREA_INTEGRATE, AREA_LOCALDNS, AREA_TROUBLESHOOT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_INSTALL)


@pytest.mark.parametrize("anti,code", [
    ("single_pihole_no_recovery", "run a single pihole with no recovery plan"),
    ("install_no_static", "install pi-hole without a static address"),
    ("dhcp_without_disable", "enable pihole dhcp without disabling the router dhcp"),
    ("never_update_gravity", "never update the gravity list"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "single_pihole_no_recovery": "run two piholes with a recovery plan",
        "install_no_static": "install pihole with a static address",
        "dhcp_without_disable": "disable the router dhcp before enabling pihole dhcp",
        "never_update_gravity": "update the gravity list regularly",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_homelab_pihole_dns_code("installation docker")
    assert isinstance(review, HomelabPiholeDnsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_TROUBLESHOOT


def test_review_clean_code_no_anti_patterns():
    review = review_homelab_pihole_dns_code("install pihole with a static address")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_homelab_pihole_dns_code("enable pihole dhcp without disabling the router dhcp")
    text = format_review(review)
    assert "Homelab Pi-hole DNS Review" in text
    assert review.area in text
    assert "dhcp_without_disable" in text


def test_homelab_pihole_dns_patterns_installation_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_installation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_installation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_pihole_dns_patterns_dhcp_integration_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_dhcp_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_dhcp_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_pihole_dns_patterns_blocklist_management_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_blocklist_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_blocklist_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_pihole_dns_patterns_doh_upstream_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_doh_upstream_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_doh_upstream_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_pihole_dns_patterns_local_dns_records_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_local_dns_records_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_local_dns_records_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_pihole_dns_patterns_troubleshooting_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_troubleshooting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_troubleshooting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_pihole_dns_patterns_anti_single_pihole_no_recovery_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_anti_single_pihole_no_recovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_anti_single_pihole_no_recovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_pihole_dns_patterns_anti_install_no_static_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_anti_install_no_static_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_anti_install_no_static_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_pihole_dns_patterns_anti_dhcp_without_disable_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_anti_dhcp_without_disable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_anti_dhcp_without_disable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_pihole_dns_patterns_anti_never_update_gravity_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_anti_never_update_gravity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_anti_never_update_gravity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_pihole_dns_patterns_area_classify_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_pihole_dns_patterns_idiom_select_decision():
    import capri_runtime.homelab_pihole_dns_patterns as m
    r1 = m.homelab_pihole_dns_patterns_idiom_select_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_pihole_dns_patterns_idiom_select_decision("")
    assert isinstance(r2, dict) and "reason" in r2
