"""Tests for capri_runtime.homelab_wireguard_vpn_patterns (S544)."""

import dataclasses

import pytest

from capri_runtime.homelab_wireguard_vpn_patterns import (
    AREA_CLIENT, AREA_DDNS, AREA_KEYS, AREA_SERVER, AREA_TROUBLESHOOT, AREA_TUNNEL,
    ANTI_PATTERNS, PATTERN_AREAS, HomelabWireguardVpnReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_homelab_wireguard_vpn_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("server setup endpoint", AREA_SERVER),
    ("client config device", AREA_CLIENT),
    ("tunnel routing split", AREA_TUNNEL),
    ("keypair generation keys", AREA_KEYS),
    ("ddns dns name", AREA_DDNS),
    ("troubleshoot diagnostics", AREA_TROUBLESHOOT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_server():
    assert classify_pattern_area("unrelated") == AREA_SERVER


@pytest.mark.parametrize("area", [AREA_CLIENT, AREA_DDNS, AREA_KEYS, AREA_SERVER, AREA_TROUBLESHOOT, AREA_TUNNEL])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SERVER)


@pytest.mark.parametrize("anti,code", [
    ("keys_in_vcs", "store the wireguard keys in version control"),
    ("full_tunnel_mobile", "run full tunnel on mobile with no thought"),
    ("no_keepalive", "ship with no persistent keepalive"),
    ("port_no_forwarding", "open port 51820 without forward"),
    ("shared_keypair", "use a shared keypair"),
    ("broad_forward_accept", "use a broad forward accept rule"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "keys_in_vcs": "keep wireguard keys out of version control",
        "full_tunnel_mobile": "use a split tunnel for mobile clients",
        "no_keepalive": "set the persistent keepalive on the client",
        "port_no_forwarding": "forward the wireguard port explicitly",
        "shared_keypair": "generate a unique keypair per peer",
        "broad_forward_accept": "restrict forwarded traffic to allowed sources",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_homelab_wireguard_vpn_code("server setup endpoint")
    assert isinstance(review, HomelabWireguardVpnReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_TROUBLESHOOT


def test_review_clean_code_no_anti_patterns():
    review = review_homelab_wireguard_vpn_code("keep wireguard keys out of version control")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_homelab_wireguard_vpn_code("use a shared keypair")
    text = format_review(review)
    assert "Homelab WireGuard VPN Review" in text
    assert review.area in text
    assert "shared_keypair" in text


def test_homelab_wireguard_vpn_patterns_server_setup_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_server_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_server_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_wireguard_vpn_patterns_client_config_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_client_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_client_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_wireguard_vpn_patterns_tunnel_routing_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_tunnel_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_tunnel_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_wireguard_vpn_patterns_key_peer_management_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_key_peer_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_key_peer_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_wireguard_vpn_patterns_ddns_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_ddns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_ddns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_wireguard_vpn_patterns_troubleshooting_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_troubleshooting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_troubleshooting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_wireguard_vpn_patterns_anti_keys_in_vcs_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_anti_keys_in_vcs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_anti_keys_in_vcs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_wireguard_vpn_patterns_anti_full_tunnel_mobile_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_anti_full_tunnel_mobile_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_anti_full_tunnel_mobile_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_wireguard_vpn_patterns_anti_no_keepalive_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_anti_no_keepalive_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_anti_no_keepalive_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_wireguard_vpn_patterns_anti_port_no_forwarding_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_anti_port_no_forwarding_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_anti_port_no_forwarding_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_wireguard_vpn_patterns_anti_shared_keypair_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_anti_shared_keypair_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_anti_shared_keypair_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_homelab_wireguard_vpn_patterns_anti_broad_forward_accept_decision():
    import capri_runtime.homelab_wireguard_vpn_patterns as m
    r1 = m.homelab_wireguard_vpn_patterns_anti_broad_forward_accept_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.homelab_wireguard_vpn_patterns_anti_broad_forward_accept_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
