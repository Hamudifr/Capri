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
"homelab_vlan_segmentation_patterns_vlan_design_decision", "homelab_vlan_segmentation_patterns_unifi_config_decision", "homelab_vlan_segmentation_patterns_pfsense_config_decision", "homelab_vlan_segmentation_patterns_mikrotik_config_decision", "homelab_vlan_segmentation_patterns_trunk_access_ports_decision", "homelab_vlan_segmentation_patterns_firewall_rules_decision", "homelab_vlan_segmentation_patterns_anti_vlans_no_firewall_decision", "homelab_vlan_segmentation_patterns_anti_pihole_in_iot_decision", "homelab_vlan_segmentation_patterns_anti_native_vlan_mgmt_decision", "homelab_vlan_segmentation_patterns_anti_same_wifi_password_decision", "homelab_vlan_segmentation_patterns_area_classify_decision", "homelab_vlan_segmentation_patterns_idiom_select_decision", ]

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


def homelab_vlan_segmentation_patterns_vlan_design_decision(ok: bool) -> dict:
    """Decide the vlan_design decision.

    Grounded in the homelab_vlan_segmentation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"vlan_design": bool, "reason": str}``.
    """
    if ok:
        return {"vlan_design": True, "reason": "Design VLANs by zone with subnets and gateways before vendor syntax"}
    return {"vlan_design": False, "reason": "the vlan_design idiom is not satisfied"}
def homelab_vlan_segmentation_patterns_unifi_config_decision(ok: bool) -> dict:
    """Decide the unifi_config decision.

    Grounded in the homelab_vlan_segmentation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"unifi_config": bool, "reason": str}``.
    """
    if ok:
        return {"unifi_config": True, "reason": "Configure UniFi networks, SSID mapping, and traffic rules for isolation"}
    return {"unifi_config": False, "reason": "the unifi_config idiom is not satisfied"}
def homelab_vlan_segmentation_patterns_pfsense_config_decision(ok: bool) -> dict:
    """Decide the pfsense_config decision.

    Grounded in the homelab_vlan_segmentation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pfsense_config": bool, "reason": str}``.
    """
    if ok:
        return {"pfsense_config": True, "reason": "Configure pfSense VLAN interfaces, DHCP, and ordered firewall rules"}
    return {"pfsense_config": False, "reason": "the pfsense_config idiom is not satisfied"}
def homelab_vlan_segmentation_patterns_mikrotik_config_decision(ok: bool) -> dict:
    """Decide the mikrotik_config decision.

    Grounded in the homelab_vlan_segmentation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mikrotik_config": bool, "reason": str}``.
    """
    if ok:
        return {"mikrotik_config": True, "reason": "Configure MikroTik bridge VLAN filtering, ports, and firewall"}
    return {"mikrotik_config": False, "reason": "the mikrotik_config idiom is not satisfied"}
def homelab_vlan_segmentation_patterns_trunk_access_ports_decision(ok: bool) -> dict:
    """Decide the trunk_access_ports decision.

    Grounded in the homelab_vlan_segmentation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"trunk_access_ports": bool, "reason": str}``.
    """
    if ok:
        return {"trunk_access_ports": True, "reason": "Set trunk ports for tagged VLANs and access ports for untagged devices"}
    return {"trunk_access_ports": False, "reason": "the trunk_access_ports idiom is not satisfied"}
def homelab_vlan_segmentation_patterns_firewall_rules_decision(ok: bool) -> dict:
    """Decide the firewall_rules decision.

    Grounded in the homelab_vlan_segmentation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"firewall_rules": bool, "reason": str}``.
    """
    if ok:
        return {"firewall_rules": True, "reason": "Apply default-deny firewall rules with named exceptions between zones"}
    return {"firewall_rules": False, "reason": "the firewall_rules idiom is not satisfied"}
def homelab_vlan_segmentation_patterns_anti_vlans_no_firewall_decision(clean: bool) -> dict:
    """Decide the homelab_vlan_segmentation_patterns anti-vlans_no_firewall decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Creating VLANs without adding firewall rules"}
    return {"clean": False, "reason": "anti-pattern present: Creating VLANs without adding firewall rules"}
def homelab_vlan_segmentation_patterns_anti_pihole_in_iot_decision(clean: bool) -> dict:
    """Decide the homelab_vlan_segmentation_patterns anti-pihole_in_iot decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Putting the Pi-hole in the IoT VLAN"}
    return {"clean": False, "reason": "anti-pattern present: Putting the Pi-hole in the IoT VLAN"}
def homelab_vlan_segmentation_patterns_anti_native_vlan_mgmt_decision(clean: bool) -> dict:
    """Decide the homelab_vlan_segmentation_patterns anti-native_vlan_mgmt decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Native VLAN equal to the management VLAN"}
    return {"clean": False, "reason": "anti-pattern present: Native VLAN equal to the management VLAN"}
def homelab_vlan_segmentation_patterns_anti_same_wifi_password_decision(clean: bool) -> dict:
    """Decide the homelab_vlan_segmentation_patterns anti-same_wifi_password decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Same Wi-Fi password for IoT SSID and trusted SSID"}
    return {"clean": False, "reason": "anti-pattern present: Same Wi-Fi password for IoT SSID and trusted SSID"}
def homelab_vlan_segmentation_patterns_area_classify_decision(concern: str) -> dict:
    """Decide the homelab_vlan_segmentation_patterns area_classify decision.

    Args:
        concern: input to the area_classify machinery.

    Returns:
        ``{"result": ..., "reason": str}``.
    """
    area = classify_pattern_area(concern)
    return {"area": area, "reason": f"classified into {area}"}
def homelab_vlan_segmentation_patterns_idiom_select_decision(area: str) -> dict:
    """Decide the homelab_vlan_segmentation_patterns idiom_select decision.

    Args:
        area: input to the idiom_select machinery.

    Returns:
        ``{"result": ..., "reason": str}``.
    """
    idiom = select_idiom(area)
    return {"idiom": idiom, "reason": f"selected idiom for {area}"}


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
