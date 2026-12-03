"""Homelab VLAN Segmentation patterns core (S543).

Deterministic, stdlib-only model of ECC's `homelab-vlan-segmentation`
skill: segmenting home networks into VLANs for IoT, guest, trusted,
and server traffic using UniFi, pfSense/OPNsense, and MikroTik —
switch trunk config, firewall rules, and wireless SSID mapping. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> vlan area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (vlans without firewall rules, Pi-hole in IoT VLAN,
  native VLAN equals management, same Wi-Fi password for IoT and
  trusted);
* ``HomelabVlanSegmentationReview`` / ``review_homelab_vlan_segmentation_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DESIGN", "AREA_UNIFI", "AREA_PFSENSE", "AREA_MIKROTIK", "AREA_TRUNK", "AREA_FIREWALL",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HomelabVlanSegmentationReview", "review_homelab_vlan_segmentation_code", "format_review",
]

AREA_DESIGN = "vlan_design"
AREA_UNIFI = "unifi_config"
AREA_PFSENSE = "pfsense_config"
AREA_MIKROTIK = "mikrotik_config"
AREA_TRUNK = "trunk_access_ports"
AREA_FIREWALL = "firewall_rules"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DESIGN: "VLAN design: trusted, IoT, servers, guest, management with subnets and gateways",
    AREA_UNIFI: "UniFi config: create networks, map SSIDs to VLANs, traffic rules for isolation",
    AREA_PFSENSE: "pfSense/OPNsense config: VLAN interfaces, DHCP per VLAN, top-to-bottom firewall rules",
    AREA_MIKROTIK: "MikroTik config: bridge with VLAN filtering, ports, pools, firewall",
    AREA_TRUNK: "Trunk vs access ports: trunk carries tagged VLANs, access carries one untagged VLAN",
    AREA_FIREWALL: "Firewall rules: block IoT to trusted/servers, allow IoT to internet, block guest to local",
}

IDIOMS: Dict[str, str] = {
    AREA_DESIGN: "Design VLANs by zone with subnets and gateways before vendor syntax",
    AREA_UNIFI: "Configure UniFi networks, SSID mapping, and traffic rules for isolation",
    AREA_PFSENSE: "Configure pfSense VLAN interfaces, DHCP, and ordered firewall rules",
    AREA_MIKROTIK: "Configure MikroTik bridge VLAN filtering, ports, and firewall",
    AREA_TRUNK: "Set trunk ports for tagged VLANs and access ports for untagged devices",
    AREA_FIREWALL: "Apply default-deny firewall rules with named exceptions between zones",
}


def _vlans_no_firewall(code: str) -> bool:
    return bool(re.search(r"(?i)(vlan)", code)) and bool(
        re.search(r"(?i)(vlan.*without.*firewall|create.*vlan.*no.*firewall|vlan.*no.*firewall.*rule)", code)
    ) and not bool(re.search(r"(?i)(firewall.*rule.*with.*vlan|add.*firewall.*rule.*after.*vlan)", code))


def _pihole_in_iot(code: str) -> bool:
    return bool(re.search(r"(?i)(pi.?hole|iot|vlan)", code)) and bool(
        re.search(r"(?i)(pi.?hole.*in.*iot|put.*pi.?hole.*iot.*vlan|pi.?hole.*iot.*vlan)", code)
    ) and not bool(re.search(r"(?i)(pi.?hole.*in.*server.*vlan|pi.?hole.*servers.*vlan)", code))


def _native_vlan_mgmt(code: str) -> bool:
    return bool(re.search(r"(?i)(native.*vlan|management.*vlan)", code)) and bool(
        re.search(r"(?i)(native.*vlan.*equal.*management|native.*vlan.*=.*mgmt|native.*vlan.*management)", code)
    ) and not bool(re.search(r"(?i)(dedicated.*native.*vlan|native.*vlan.*unused|unused.*vlan.*native)", code))


def _same_wifi_password(code: str) -> bool:
    return bool(re.search(r"(?i)(wifi|password|ssid)", code)) and bool(
        re.search(r"(?i)(same.*wifi.*password.*iot.*trusted|same.*password.*iot.*and.*trusted|wifi.*password.*same.*iot.*trusted)", code)
    ) and not bool(re.search(r"(?i)(separate.*password.*iot|different.*password.*iot.*trusted)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "vlans_no_firewall": "Creating VLANs without adding firewall rules",
    "pihole_in_iot": "Putting the Pi-hole in the IoT VLAN",
    "native_vlan_mgmt": "Native VLAN equal to the management VLAN",
    "same_wifi_password": "Same Wi-Fi password for IoT SSID and trusted SSID",
}
_ANTI_CHECKS = {
    "vlans_no_firewall": _vlans_no_firewall,
    "pihole_in_iot": _pihole_in_iot,
    "native_vlan_mgmt": _native_vlan_mgmt,
    "same_wifi_password": _same_wifi_password,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_DESIGN: ("vlan design", "vlan id", "subnet", "gateway", "trusted, iot"),
        AREA_UNIFI: ("unifi", "ssid", "traffic rules", "wifi"),
        AREA_PFSENSE: ("pfsense", "opnsense", "interface", "dhcp server"),
        AREA_MIKROTIK: ("mikrotik", "bridge", "vlan filtering"),
        AREA_TRUNK: ("trunk", "access port", "tagged", "untagged"),
        AREA_FIREWALL: ("firewall", "block", "allow", "isolation"),
    }
    for area in (AREA_DESIGN, AREA_UNIFI, AREA_PFSENSE, AREA_MIKROTIK, AREA_TRUNK, AREA_FIREWALL):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DESIGN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DESIGN])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class HomelabVlanSegmentationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_homelab_vlan_segmentation_code(code: str) -> HomelabVlanSegmentationReview:
    area = classify_pattern_area(code)
    return HomelabVlanSegmentationReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: HomelabVlanSegmentationReview) -> str:
    lines = ["# Homelab VLAN Segmentation Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
