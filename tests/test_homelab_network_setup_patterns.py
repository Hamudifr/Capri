"""Tests for capri_runtime.homelab_network_setup_patterns (S541)."""

import dataclasses

import pytest

from capri_runtime.homelab_network_setup_patterns import (
    AREA_DHCP, AREA_GROWTH, AREA_IPPLAN, AREA_ROLES, AREA_TROUBLESHOOT, AREA_WIRING,
    ANTI_PATTERNS, PATTERN_AREAS, HomelabNetworkSetupReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_homelab_network_setup_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("device roles gateway switch", AREA_ROLES),
    ("ip plan addressing", AREA_IPPLAN),
    ("wiring cabling connections", AREA_WIRING),
    ("dhcp dns reservations", AREA_DHCP),
    ("future vlan segmentation", AREA_GROWTH),
    ("troubleshoot diagnostics", AREA_TROUBLESHOOT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_roles():
    assert classify_pattern_area("unrelated") == AREA_ROLES


@pytest.mark.parametrize("area", [AREA_DHCP, AREA_GROWTH, AREA_IPPLAN, AREA_ROLES, AREA_TROUBLESHOOT, AREA_WIRING])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_ROLES)


@pytest.mark.parametrize("anti,code", [
    ("double_nat", "use double nat without a reason"),
    ("default_subnet_vpn", "use 192.168.1.0/24 when vpn is planned"),
    ("dynamic_service_hosts", "use a dynamic address for the nas"),
    ("consumer_router_ap", "use the consumer router as ap with dhcp on"),
    ("flat_network", "run a flat network with the camera"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "double_nat": "avoid double nat by using the gateway nat only",
        "default_subnet_vpn": "choose an ip plan that avoids the vpn subnet",
        "dynamic_service_hosts": "use dhcp reservations for service hosts",
        "consumer_router_ap": "use a dedicated access point",
        "flat_network": "segment the network instead of one flat network",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_homelab_network_setup_code("device roles gateway switch")
    assert isinstance(review, HomelabNetworkSetupReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_TROUBLESHOOT


def test_review_clean_code_no_anti_patterns():
    review = review_homelab_network_setup_code("avoid double nat by using the gateway nat only")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_homelab_network_setup_code("run a flat network with the camera")
    text = format_review(review)
    assert "Homelab Network Setup Review" in text
    assert review.area in text
    assert "flat_network" in text


def test_homelab_network_setup_patterns_device_roles_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_device_roles_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_device_roles_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_network_setup_patterns_ip_plan_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_ip_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_ip_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_network_setup_patterns_dhcp_dns_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_dhcp_dns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_dhcp_dns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_network_setup_patterns_cabling_wifi_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_cabling_wifi_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_cabling_wifi_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_network_setup_patterns_vlan_ready_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_vlan_ready_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_vlan_ready_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_network_setup_patterns_troubleshooting_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_troubleshooting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_troubleshooting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_network_setup_patterns_anti_double_nat_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_anti_double_nat_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_anti_double_nat_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_network_setup_patterns_anti_default_subnet_vpn_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_anti_default_subnet_vpn_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_anti_default_subnet_vpn_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_network_setup_patterns_anti_dynamic_service_hosts_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_anti_dynamic_service_hosts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_anti_dynamic_service_hosts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_network_setup_patterns_anti_consumer_router_ap_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_anti_consumer_router_ap_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_anti_consumer_router_ap_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_network_setup_patterns_anti_flat_network_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_anti_flat_network_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_anti_flat_network_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_network_setup_patterns_area_classify_decision():
    import capri_runtime.homelab_network_setup_patterns as m
    r1 = m.homelab_network_setup_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_network_setup_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2
