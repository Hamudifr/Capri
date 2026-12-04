"""Homelab WireGuard VPN patterns core (S544).

Deterministic, stdlib-only model of ECC's `homelab-wireguard-vpn`
skill: WireGuard VPN server setup, peer configuration, key generation,
split tunneling vs full tunnel routing, and remote access to a home
network from mobile and laptop clients. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> vpn area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (keys in VCS, full tunnel on mobile, no
  PersistentKeepalive, port without IP forwarding, shared keypair,
  broad FORWARD ACCEPT);
* ``HomelabWireguardVpnReview`` / ``review_homelab_wireguard_vpn_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SERVER", "AREA_CLIENT", "AREA_TUNNEL", "AREA_KEYS", "AREA_DDNS", "AREA_TROUBLESHOOT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HomelabWireguardVpnReview", "review_homelab_wireguard_vpn_code", "format_review",
"homelab_wireguard_vpn_patterns_server_setup_decision", "homelab_wireguard_vpn_patterns_client_config_decision", "homelab_wireguard_vpn_patterns_tunnel_routing_decision", "homelab_wireguard_vpn_patterns_key_peer_management_decision", "homelab_wireguard_vpn_patterns_ddns_decision", "homelab_wireguard_vpn_patterns_troubleshooting_decision", "homelab_wireguard_vpn_patterns_anti_keys_in_vcs_decision", "homelab_wireguard_vpn_patterns_anti_full_tunnel_mobile_decision", "homelab_wireguard_vpn_patterns_anti_no_keepalive_decision", "homelab_wireguard_vpn_patterns_anti_port_no_forwarding_decision", "homelab_wireguard_vpn_patterns_anti_shared_keypair_decision", "homelab_wireguard_vpn_patterns_anti_broad_forward_accept_decision", ]

AREA_SERVER = "server_setup"
AREA_CLIENT = "client_config"
AREA_TUNNEL = "tunnel_routing"
AREA_KEYS = "key_peer_management"
AREA_DDNS = "ddns"
AREA_TROUBLESHOOT = "troubleshooting"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SERVER: "Server setup: install, keypair, config with scoped iptables forwarding, IP forwarding, boot enable",
    AREA_CLIENT: "Client config: unique keypair, endpoint, AllowedIPs, PersistentKeepalive for mobile",
    AREA_TUNNEL: "Tunnel routing: split tunnel (home subnets only) vs full tunnel (all traffic)",
    AREA_KEYS: "Key and peer management: unique keypair per device, scoped forwarding, rotate server keys",
    AREA_DDNS: "DDNS: dynamic DNS for dynamic IP, credentials in env files not inline",
    AREA_TROUBLESHOOT: "Troubleshooting: handshake, port open, public key match, IP forwarding, AllowedIPs coverage",
}

IDIOMS: Dict[str, str] = {
    AREA_SERVER: "Set up the server with scoped forwarding rules and IP forwarding enabled",
    AREA_CLIENT: "Configure each client with a unique keypair and mobile keepalive",
    AREA_TUNNEL: "Choose split tunneling for mobile and full tunnel only when needed",
    AREA_KEYS: "Generate a unique keypair per device and rotate server keys periodically",
    AREA_DDNS: "Use DDNS with credentials in env files, not inline",
    AREA_TROUBLESHOOT: "Troubleshoot handshake, port, key, forwarding, and route coverage",
}


def _keys_in_vcs(code: str) -> bool:
    return bool(re.search(r"(?i)(key|private)", code)) and bool(
        re.search(r"(?i)(key.*in.*version.*control|private.*key.*in.*git|commit.*private.*key|key.*to.*vcs)", code)
    ) and not bool(re.search(r"(?i)(key.*out.*of.*git|private.*key.*mode.*600|keep.*key.*out.*vcs)", code))


def _full_tunnel_mobile(code: str) -> bool:
    return bool(re.search(r"(?i)(full.?tunnel|mobile)", code)) and bool(
        re.search(r"(?i)(full.?tunnel.*mobile.*without.*consider|0\.0\.0\.0.*mobile.*without|full.?tunnel.*on.*mobile.*no.*thought)", code)
    ) and not bool(re.search(r"(?i)(split.*tunnel.*mobile|mobile.*split.*tunnel)", code))


def _no_keepalive(code: str) -> bool:
    return bool(re.search(r"(?i)(keepalive|mobile)", code)) and bool(
        re.search(r"(?i)(no.*persistent.*keepalive|without.*persistent.*keepalive|keepalive.*not.*set)", code)
    ) and not bool(re.search(r"(?i)(persistent.*keepalive.*=.*25|set.*keepalive.*mobile)", code))


def _port_no_forwarding(code: str) -> bool:
    return bool(re.search(r"(?i)(port|forwarding|ip.?forward)", code)) and bool(
        re.search(r"(?i)(open.*port.*without.*ip.*forward|port.*open.*no.*forwarding|port.*51820.*without.*forward)", code)
    ) and not bool(re.search(r"(?i)(enable.*ip.*forward|ip.*forward.*on|forwarding.*enabled)", code))


def _shared_keypair(code: str) -> bool:
    return bool(re.search(r"(?i)(keypair|key)", code)) and bool(
        re.search(r"(?i)(shared.*keypair|share.*keypair.*devices|reuse.*keypair|same.*keypair.*multiple)", code)
    ) and not bool(re.search(r"(?i)(unique.*keypair.*per.*device|one.*keypair.*per.*device)", code))


def _broad_forward_accept(code: str) -> bool:
    return bool(re.search(r"(?i)(forward.*accept|iptables)", code)) and bool(
        re.search(r"(?i)(broad.*forward.*accept|blanket.*forward.*accept|forward.*accept.*all)", code)
    ) and not bool(re.search(r"(?i)(scoped.*forward|forward.*wg0.*only|forward.*scoped)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "keys_in_vcs": "Storing private keys in version control or sharing them",
    "full_tunnel_mobile": "Using a full tunnel on mobile without considering the impact",
    "no_keepalive": "Not setting PersistentKeepalive on mobile clients",
    "port_no_forwarding": "Opening the port but forgetting IP forwarding on the server",
    "shared_keypair": "Sharing a keypair across multiple client devices",
    "broad_forward_accept": "Using a broad FORWARD ACCEPT iptables rule",
}
_ANTI_CHECKS = {
    "keys_in_vcs": _keys_in_vcs,
    "full_tunnel_mobile": _full_tunnel_mobile,
    "no_keepalive": _no_keepalive,
    "port_no_forwarding": _port_no_forwarding,
    "shared_keypair": _shared_keypair,
    "broad_forward_accept": _broad_forward_accept,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SERVER: ("server setup", "server", "install", "wg0", "iptables"),
        AREA_CLIENT: ("client config", "client", "endpoint", "allowedips", "keepalive"),
        AREA_TUNNEL: ("tunnel routing", "split tunnel", "full tunnel", "allowedips"),
        AREA_KEYS: ("key", "peer", "keypair", "rotate"),
        AREA_DDNS: ("ddns", "dynamic dns", "duckdns", "cloudflare ddns"),
        AREA_TROUBLESHOOT: ("troubleshoot", "handshake", "port", "forwarding"),
    }
    for area in (AREA_SERVER, AREA_CLIENT, AREA_TUNNEL, AREA_KEYS, AREA_DDNS, AREA_TROUBLESHOOT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SERVER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SERVER])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def homelab_wireguard_vpn_patterns_server_setup_decision(ok: bool) -> dict:
    """Decide the server_setup decision.

    Grounded in the homelab_wireguard_vpn_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"server_setup": bool, "reason": str}``.
    """
    if ok:
        return {"server_setup": True, "reason": "Set up the server with scoped forwarding rules and IP forwarding enabled"}
    return {"server_setup": False, "reason": "the server_setup idiom is not satisfied"}
def homelab_wireguard_vpn_patterns_client_config_decision(ok: bool) -> dict:
    """Decide the client_config decision.

    Grounded in the homelab_wireguard_vpn_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"client_config": bool, "reason": str}``.
    """
    if ok:
        return {"client_config": True, "reason": "Configure each client with a unique keypair and mobile keepalive"}
    return {"client_config": False, "reason": "the client_config idiom is not satisfied"}
def homelab_wireguard_vpn_patterns_tunnel_routing_decision(ok: bool) -> dict:
    """Decide the tunnel_routing decision.

    Grounded in the homelab_wireguard_vpn_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tunnel_routing": bool, "reason": str}``.
    """
    if ok:
        return {"tunnel_routing": True, "reason": "Choose split tunneling for mobile and full tunnel only when needed"}
    return {"tunnel_routing": False, "reason": "the tunnel_routing idiom is not satisfied"}
def homelab_wireguard_vpn_patterns_key_peer_management_decision(ok: bool) -> dict:
    """Decide the key_peer_management decision.

    Grounded in the homelab_wireguard_vpn_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"key_peer_management": bool, "reason": str}``.
    """
    if ok:
        return {"key_peer_management": True, "reason": "Generate a unique keypair per device and rotate server keys periodically"}
    return {"key_peer_management": False, "reason": "the key_peer_management idiom is not satisfied"}
def homelab_wireguard_vpn_patterns_ddns_decision(ok: bool) -> dict:
    """Decide the ddns decision.

    Grounded in the homelab_wireguard_vpn_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ddns": bool, "reason": str}``.
    """
    if ok:
        return {"ddns": True, "reason": "Use DDNS with credentials in env files, not inline"}
    return {"ddns": False, "reason": "the ddns idiom is not satisfied"}
def homelab_wireguard_vpn_patterns_troubleshooting_decision(ok: bool) -> dict:
    """Decide the troubleshooting decision.

    Grounded in the homelab_wireguard_vpn_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"troubleshooting": bool, "reason": str}``.
    """
    if ok:
        return {"troubleshooting": True, "reason": "Troubleshoot handshake, port, key, forwarding, and route coverage"}
    return {"troubleshooting": False, "reason": "the troubleshooting idiom is not satisfied"}
def homelab_wireguard_vpn_patterns_anti_keys_in_vcs_decision(clean: bool) -> dict:
    """Decide the homelab_wireguard_vpn_patterns anti-keys_in_vcs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Storing private keys in version control or sharing them"}
    return {"clean": False, "reason": "anti-pattern present: Storing private keys in version control or sharing them"}
def homelab_wireguard_vpn_patterns_anti_full_tunnel_mobile_decision(clean: bool) -> dict:
    """Decide the homelab_wireguard_vpn_patterns anti-full_tunnel_mobile decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using a full tunnel on mobile without considering the impact"}
    return {"clean": False, "reason": "anti-pattern present: Using a full tunnel on mobile without considering the impact"}
def homelab_wireguard_vpn_patterns_anti_no_keepalive_decision(clean: bool) -> dict:
    """Decide the homelab_wireguard_vpn_patterns anti-no_keepalive decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Not setting PersistentKeepalive on mobile clients"}
    return {"clean": False, "reason": "anti-pattern present: Not setting PersistentKeepalive on mobile clients"}
def homelab_wireguard_vpn_patterns_anti_port_no_forwarding_decision(clean: bool) -> dict:
    """Decide the homelab_wireguard_vpn_patterns anti-port_no_forwarding decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Opening the port but forgetting IP forwarding on the server"}
    return {"clean": False, "reason": "anti-pattern present: Opening the port but forgetting IP forwarding on the server"}
def homelab_wireguard_vpn_patterns_anti_shared_keypair_decision(clean: bool) -> dict:
    """Decide the homelab_wireguard_vpn_patterns anti-shared_keypair decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Sharing a keypair across multiple client devices"}
    return {"clean": False, "reason": "anti-pattern present: Sharing a keypair across multiple client devices"}
def homelab_wireguard_vpn_patterns_anti_broad_forward_accept_decision(clean: bool) -> dict:
    """Decide the homelab_wireguard_vpn_patterns anti-broad_forward_accept decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using a broad FORWARD ACCEPT iptables rule"}
    return {"clean": False, "reason": "anti-pattern present: Using a broad FORWARD ACCEPT iptables rule"}


@dataclass(frozen=True)
class HomelabWireguardVpnReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_homelab_wireguard_vpn_code(code: str) -> HomelabWireguardVpnReview:
    area = classify_pattern_area(code)
    return HomelabWireguardVpnReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: HomelabWireguardVpnReview) -> str:
    lines = ["# Homelab WireGuard VPN Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
