"""Tests for capri_runtime.homelab_network_readiness_patterns (S540)."""

import dataclasses

import pytest

from capri_runtime.homelab_network_readiness_patterns import (
    AREA_CHECKLIST, AREA_DNS, AREA_INVENTORY, AREA_SEQUENCE, AREA_VLAN, AREA_VPN,
    ANTI_PATTERNS, PATTERN_AREAS, HomelabNetworkReadinessReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_homelab_network_readiness_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("inventory devices assets", AREA_INVENTORY),
    ("change sequence and rollback", AREA_SEQUENCE),
    ("vlan trust zones", AREA_VLAN),
    ("dns filtering queries", AREA_DNS),
    ("vpn remote access", AREA_VPN),
    ("checklist verification", AREA_CHECKLIST),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_inventory():
    assert classify_pattern_area("unrelated") == AREA_INVENTORY


@pytest.mark.parametrize("area", [AREA_CHECKLIST, AREA_DNS, AREA_INVENTORY, AREA_SEQUENCE, AREA_VLAN, AREA_VPN])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_INVENTORY)


@pytest.mark.parametrize("anti,code", [
    ("segment_before_mapping", "segment before mapping ports"),
    ("admin_off_mgmt", "leave admin interfaces off the management network"),
    ("dhcp_pihole_before_fallback", "point all dhcp to pi-hole before test"),
    ("mgmt_to_internet", "publish the mgmt admin network to the internet"),
    ("vpn_full_lan", "treat the vpn as equivalent to full lan"),
    ("allow_all_firewall", "allow all and forget"),
    ("copy_vendor_commands", "copy vendor example commands without review"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "segment_before_mapping": "segment the network before mapping the traffic",
        "admin_off_mgmt": "place admin interfaces on the management network",
        "dhcp_pihole_before_fallback": "keep the router fallback before enabling pihole dhcp",
        "mgmt_to_internet": "keep the management network isolated from the internet",
        "vpn_full_lan": "scope the vpn routing to the needed subnets",
        "allow_all_firewall": "restrict the firewall to allowed traffic",
        "copy_vendor_commands": "review and adapt commands instead of copying vendor examples",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_homelab_network_readiness_code("inventory devices assets")
    assert isinstance(review, HomelabNetworkReadinessReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_CHECKLIST


def test_review_clean_code_no_anti_patterns():
    review = review_homelab_network_readiness_code("segment the network before mapping the traffic")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_homelab_network_readiness_code("allow all and forget")
    text = format_review(review)
    assert "Homelab Network Readiness Review" in text
    assert review.area in text
    assert "allow_all_firewall" in text
