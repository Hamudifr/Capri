"""Tests for capri_runtime.homelab_vlan_segmentation_patterns (S543)."""

import dataclasses

import pytest

from capri_runtime.homelab_vlan_segmentation_patterns import (
    AREA_DESIGN, AREA_FIREWALL, AREA_MIKROTIK, AREA_PFSENSE, AREA_TRUNK, AREA_UNIFI,
    ANTI_PATTERNS, PATTERN_AREAS, HomelabVlanSegmentationReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_homelab_vlan_segmentation_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("vlan design template", AREA_DESIGN),
    ("unifi configuration", AREA_UNIFI),
    ("pfsense configuration", AREA_PFSENSE),
    ("mikrotik configuration", AREA_MIKROTIK),
    ("trunk access ports", AREA_TRUNK),
    ("firewall policy rules", AREA_FIREWALL),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_design():
    assert classify_pattern_area("unrelated") == AREA_DESIGN


@pytest.mark.parametrize("area", [AREA_DESIGN, AREA_FIREWALL, AREA_MIKROTIK, AREA_PFSENSE, AREA_TRUNK, AREA_UNIFI])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_DESIGN)


@pytest.mark.parametrize("anti,code", [
    ("vlans_no_firewall", "create vlans without firewall rules"),
    ("pihole_in_iot", "place the pihole inside the iot vlan"),
    ("native_vlan_mgmt", "use the native vlan for management"),
    ("same_wifi_password", "use the same wifi password for iot and trusted"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "vlans_no_firewall": "create vlans with explicit firewall rules",
        "pihole_in_iot": "place the pihole on the trusted vlan",
        "native_vlan_mgmt": "use a dedicated vlan for management",
        "same_wifi_password": "use separate wifi credentials per vlan",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_homelab_vlan_segmentation_code("vlan design template")
    assert isinstance(review, HomelabVlanSegmentationReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_FIREWALL


def test_review_clean_code_no_anti_patterns():
    review = review_homelab_vlan_segmentation_code("create vlans with explicit firewall rules")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_homelab_vlan_segmentation_code("create vlans without firewall rules")
    text = format_review(review)
    assert "Homelab VLAN Segmentation Review" in text
    assert review.area in text
    assert "vlans_no_firewall" in text
