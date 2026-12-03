"""Homelab Network Readiness patterns core (S540).

Deterministic, stdlib-only model of ECC's `homelab-network-readiness`
skill: a readiness checklist for homelab VLAN segmentation, local DNS
filtering (Pi-hole, AdGuard Home), and WireGuard-style remote access —
planning and review before changing router, firewall, DHCP, or VPN
configuration. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> readiness area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (segment before mapping, admin off mgmt net, DHCP at
  Pi-hole before fallback, mgmt to internet, VPN = full LAN,
  allow-all firewall, copy vendor commands);
* ``HomelabNetworkReadinessReview`` / ``review_homelab_network_readiness_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_INVENTORY", "AREA_VLAN", "AREA_DNS", "AREA_VPN", "AREA_SEQUENCE", "AREA_CHECKLIST",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HomelabNetworkReadinessReview", "review_homelab_network_readiness_code", "format_review",
]

AREA_INVENTORY = "inventory"
AREA_VLAN = "vlan_trust_zones"
AREA_DNS = "dns_filtering"
AREA_VPN = "remote_access"
AREA_SEQUENCE = "change_sequence"
AREA_CHECKLIST = "review_checklist"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INVENTORY: "Inventory: collect internet edge, gateway, switching, Wi-Fi, addressing, DNS/DHCP, management, recovery before acting",
    AREA_VLAN: "VLAN and trust zones: trusted, servers, IoT, guest, management, VPN with default-deny between zones",
    AREA_DNS: "DNS filtering readiness: resolver as dependency, reserved address, fallback, test one scope before rollout",
    AREA_VPN: "Remote access readiness: decide what the VPN may reach before generating keys or opening ports",
    AREA_SEQUENCE: "Change sequence: small reversible steps, snapshot, test one client, narrow exceptions, document",
    AREA_CHECKLIST: "Review checklist: trust boundaries, mgmt isolation, DNS recovery, DHCP tested, VPN routes, rollback",
}

IDIOMS: Dict[str, str] = {
    AREA_INVENTORY: "Collect the full inventory before giving implementation steps",
    AREA_VLAN: "Plan VLANs and trust zones by intent before vendor syntax",
    AREA_DNS: "Introduce the resolver as a dependency, not a single point of failure",
    AREA_VPN: "Decide VPN reach before generating keys or opening ports",
    AREA_SEQUENCE: "Prefer small, reversible changes with a documented rollback",
    AREA_CHECKLIST: "Verify trust boundaries, mgmt isolation, and rollback before declaring done",
}


def _segment_before_mapping(code: str) -> bool:
    return bool(re.search(r"(?i)(vlan|segment)", code)) and bool(
        re.search(r"(?i)(segment.*before.*(port|ssid)|segment.*without.*knowing.*(port|ssid))", code)
    ) and not bool(re.search(r"(?i)(map.*port.*first|know.*which.*port|identify.*ssid.*first)", code))


def _admin_off_mgmt(code: str) -> bool:
    return bool(re.search(r"(?i)(admin|management)", code)) and bool(
        re.search(r"(?i)(move.*admin.*off.*mgmt|admin.*off.*management.*net|leave.*mgmt.*network)", code)
    ) and not bool(re.search(r"(?i)(keep.*admin.*on.*mgmt|admin.*reachable.*mgmt)", code))


def _dhcp_pihole_before_fallback(code: str) -> bool:
    return bool(re.search(r"(?i)(dhcp|pi.?hole)", code)) and bool(
        re.search(r"(?i)(dhcp.*pi.?hole.*before.*fallback|point.*all.*dhcp.*pi.?hole.*before.*test)", code)
    ) and not bool(re.search(r"(?i)(test.*fallback.*first|fallback.*before.*rollout)", code))


def _mgmt_to_internet(code: str) -> bool:
    return bool(re.search(r"(?i)(management|admin|nas|dns)", code)) and bool(
        re.search(r"(?i)(publish.*mgmt.*internet|expose.*admin.*public.*internet|mgmt.*to.*public)", code)
    ) and not bool(re.search(r"(?i)(mgmt.*not.*reachable.*internet|keep.*mgmt.*internal)", code))


def _vpn_full_lan(code: str) -> bool:
    return bool(re.search(r"(?i)(vpn)", code)) and bool(
        re.search(r"(?i)(vpn.*equivalent.*full.*lan|vpn.*=.*full.*trusted|treat.*vpn.*as.*full.*lan)", code)
    ) and not bool(re.search(r"(?i)(vpn.*narrower.*than.*trusted|vpn.*scoped.*access)", code))


def _allow_all_firewall(code: str) -> bool:
    return bool(re.search(r"(?i)(firewall|allow)", code)) and bool(
        re.search(r"(?i)(allow.*all.*firewall.*temporary|allow.*all.*and.*forget|allow.*all.*rule.*left)", code)
    ) and not bool(re.search(r"(?i)(default.?deny|named.*exception|remove.*allow.*all)", code))


def _copy_vendor_commands(code: str) -> bool:
    return bool(re.search(r"(?i)(command|config|vendor)", code)) and bool(
        re.search(r"(?i)(copy.*vendor.*command|copy.*command.*without.*checking|copy.*from.*other.*vendor)", code)
    ) and not bool(re.search(r"(?i)(check.*platform.*syntax|verify.*vendor.*syntax)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "segment_before_mapping": "Segmenting networks before knowing which ports and SSIDs carry which VLANs",
    "admin_off_mgmt": "Moving the admin workstation off the only reachable management network",
    "dhcp_pihole_before_fallback": "Pointing all DHCP scopes at Pi-hole before testing fallback DNS",
    "mgmt_to_internet": "Publishing NAS, DNS, router, or hypervisor management directly to the internet",
    "vpn_full_lan": "Treating VPN access as equivalent to full trusted-LAN access",
    "allow_all_firewall": "Adding allow-all firewall rules temporarily and forgetting to remove them",
    "copy_vendor_commands": "Copying commands from another vendor or firmware version without checking syntax",
}
_ANTI_CHECKS = {
    "segment_before_mapping": _segment_before_mapping,
    "admin_off_mgmt": _admin_off_mgmt,
    "dhcp_pihole_before_fallback": _dhcp_pihole_before_fallback,
    "mgmt_to_internet": _mgmt_to_internet,
    "vpn_full_lan": _vpn_full_lan,
    "allow_all_firewall": _allow_all_firewall,
    "copy_vendor_commands": _copy_vendor_commands,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_INVENTORY: ("inventory", "collect", "inventory before"),
        AREA_VLAN: ("vlan", "trust zone", "trust zones", "segmentation"),
        AREA_DNS: ("dns filtering", "dns", "pi hole", "resolver"),
        AREA_VPN: ("remote access", "vpn", "wireguard", "remote access readiness"),
        AREA_SEQUENCE: ("change sequence", "change sequence", "reversible", "rollback"),
        AREA_CHECKLIST: ("review checklist", "checklist", "review"),
    }
    for area in (AREA_INVENTORY, AREA_VLAN, AREA_DNS, AREA_VPN, AREA_SEQUENCE, AREA_CHECKLIST):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_INVENTORY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INVENTORY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class HomelabNetworkReadinessReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_homelab_network_readiness_code(code: str) -> HomelabNetworkReadinessReview:
    area = classify_pattern_area(code)
    return HomelabNetworkReadinessReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: HomelabNetworkReadinessReview) -> str:
    lines = ["# Homelab Network Readiness Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
