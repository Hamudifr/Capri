"""Homelab Pi-hole DNS patterns core (S542).

Deterministic, stdlib-only model of ECC's `homelab-pihole-dns` skill:
Pi-hole installation, blocklist management, DNS-over-HTTPS setup,
DHCP integration, local DNS records, and troubleshooting broken DNS
resolution on a home network. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> pi-hole area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (single Pi-hole without recovery, install without
  static IP, Pi-hole DHCP without disabling router DHCP, never
  updating gravity);
* ``HomelabPiholeDnsReview`` / ``review_homelab_pihole_dns_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_INSTALL", "AREA_INTEGRATE", "AREA_BLOCKLISTS", "AREA_DOH", "AREA_LOCALDNS", "AREA_TROUBLESHOOT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HomelabPiholeDnsReview", "review_homelab_pihole_dns_code", "format_review",
]

AREA_INSTALL = "installation"
AREA_INTEGRATE = "dhcp_integration"
AREA_BLOCKLISTS = "blocklist_management"
AREA_DOH = "doh_upstream"
AREA_LOCALDNS = "local_dns_records"
AREA_TROUBLESHOOT = "troubleshooting"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INSTALL: "Installation: Docker or bare-metal, static IP first, pinned release tag, secret out of git",
    AREA_INTEGRATE: "DHCP integration: point router DHCP at Pi-hole, or enable Pi-hole DHCP after disabling the router's",
    AREA_BLOCKLISTS: "Blocklist management: add lists, update gravity, whitelist false positives, review query log",
    AREA_DOH: "DoH upstream: encrypted upstream via cloudflared, pin and verify the binary",
    AREA_LOCALDNS: "Local DNS records: home.arpa names for services, CNAMEs for subdomains",
    AREA_TROUBLESHOOT: "Troubleshooting: check blocking, DNS resolution, restart DNS, query logs",
}

IDIOMS: Dict[str, str] = {
    AREA_INSTALL: "Install Pi-hole with a static IP and a pinned release tag",
    AREA_INTEGRATE: "Integrate Pi-hole via router DHCP or disable the router DHCP before enabling Pi-hole DHCP",
    AREA_BLOCKLISTS: "Manage blocklists with gravity updates and whitelist false positives",
    AREA_DOH: "Set up DNS-over-HTTPS with a verified cloudflared proxy",
    AREA_LOCALDNS: "Create home.arpa DNS records for local services",
    AREA_TROUBLESHOOT: "Troubleshoot blocking and resolution with pihole commands",
}


def _single_pihole_no_recovery(code: str) -> bool:
    return bool(re.search(r"(?i)(pi.?hole|dns)", code)) and bool(
        re.search(r"(?i)(single.*pi.?hole.*no.*recovery|one.*pi.?hole.*without.*fallback|pi.?hole.*no.*recovery.*path)", code)
    ) and not bool(re.search(r"(?i)(fallback.*dns|second.*pi.?hole|redundancy)", code))


def _install_no_static(code: str) -> bool:
    return bool(re.search(r"(?i)(install|pi.?hole|static)", code)) and bool(
        re.search(r"(?i)(install.*pi.?hole.*without.*static|pi.?hole.*install.*no.*static.*ip|install.*without.*static.*ip)", code)
    ) and not bool(re.search(r"(?i)(static.*ip.*first|set.*static.*before.*install)", code))


def _dhcp_without_disable(code: str) -> bool:
    return bool(re.search(r"(?i)(pi.?hole.*dhcp|dhcp)", code)) and bool(
        re.search(r"(?i)(pi.?hole.*dhcp.*without.*disabling|enable.*pi.?hole.*dhcp.*without.*disable|dhcp.*without.*disable.*router)", code)
    ) and not bool(re.search(r"(?i)(disable.*router.*dhcp.*first|disable.*dhcp.*before.*enable)", code))


def _never_update_gravity(code: str) -> bool:
    return bool(re.search(r"(?i)(gravity|blocklist)", code)) and bool(
        re.search(r"(?i)(never.*update.*gravity|no.*gravity.*update|gravity.*never.*updated)", code)
    ) and not bool(re.search(r"(?i)(update.*gravity.*weekly|schedule.*gravity)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "single_pihole_no_recovery": "Depending on one Pi-hole without a recovery path",
    "install_no_static": "Installing Pi-hole without a static IP",
    "dhcp_without_disable": "Enabling Pi-hole DHCP without disabling the router's DHCP first",
    "never_update_gravity": "Never updating gravity (blocklists)",
}
_ANTI_CHECKS = {
    "single_pihole_no_recovery": _single_pihole_no_recovery,
    "install_no_static": _install_no_static,
    "dhcp_without_disable": _dhcp_without_disable,
    "never_update_gravity": _never_update_gravity,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_INSTALL: ("installation", "install", "docker", "bare-metal", "static ip"),
        AREA_INTEGRATE: ("dhcp integration", "dhcp", "point.*network", "router dhcp"),
        AREA_BLOCKLISTS: ("blocklist", "gravity", "adlist", "whitelist"),
        AREA_DOH: ("doh", "dns-over-https", "upstream", "cloudflared"),
        AREA_LOCALDNS: ("local dns", "dns records", "home.arpa", "cname"),
        AREA_TROUBLESHOOT: ("troubleshoot", "resolution", "query log", "restartdns"),
    }
    for area in (AREA_INSTALL, AREA_INTEGRATE, AREA_BLOCKLISTS, AREA_DOH, AREA_LOCALDNS, AREA_TROUBLESHOOT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_INSTALL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INSTALL])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class HomelabPiholeDnsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_homelab_pihole_dns_code(code: str) -> HomelabPiholeDnsReview:
    area = classify_pattern_area(code)
    return HomelabPiholeDnsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: HomelabPiholeDnsReview) -> str:
    lines = ["# Homelab Pi-hole DNS Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
