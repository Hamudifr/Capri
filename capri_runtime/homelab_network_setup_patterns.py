"""Homelab Network Setup patterns core (S541).

Deterministic, stdlib-only model of ECC's `homelab-network-setup`
skill: practical home and homelab network planning for gateways,
switches, access points, IP ranges, DHCP reservations, DNS, cabling,
and common beginner mistakes. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> setup area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (double NAT, 192.168.1.0/24 with VPN, dynamic
  addresses for services, consumer routers as APs, flat networks);
* ``HomelabNetworkSetupReview`` / ``review_homelab_network_setup_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ROLES", "AREA_IPPLAN", "AREA_DHCP", "AREA_WIRING", "AREA_GROWTH", "AREA_TROUBLESHOOT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HomelabNetworkSetupReview", "review_homelab_network_setup_code", "format_review",
]

AREA_ROLES = "device_roles"
AREA_IPPLAN = "ip_plan"
AREA_DHCP = "dhcp_dns"
AREA_WIRING = "cabling_wifi"
AREA_GROWTH = "vlan_ready"
AREA_TROUBLESHOOT = "troubleshooting"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ROLES: "Device roles: modem, gateway, switch, AP, servers, clients — separated by role",
    AREA_IPPLAN: "IP plan: non-overlapping subnets, gateway .1, reservations .2-.49, avoid 192.168.1.0/24 with VPN",
    AREA_DHCP: "DHCP and DNS: reservations for services, gateway as DNS until a resolver is deployed, home.arpa names",
    AREA_WIRING: "Cabling and Wi-Fi: wired AP backhaul, PoE, label cables, UPS for infra",
    AREA_GROWTH: "VLAN-ready plan: prepare segmentation without enabling it immediately",
    AREA_TROUBLESHOOT: "Troubleshooting: double NAT, unstable Wi-Fi, changing server addresses",
}

IDIOMS: Dict[str, str] = {
    AREA_ROLES: "Separate device roles before choosing gateway and switch",
    AREA_IPPLAN: "Design non-overlapping IP ranges that avoid VPN conflicts",
    AREA_DHCP: "Reserve addresses for services and use home.arpa for local names",
    AREA_WIRING: "Prefer wired AP backhaul and label every cable end",
    AREA_GROWTH: "Prepare for future VLANs without enabling segmentation immediately",
    AREA_TROUBLESHOOT: "Diagnose double NAT, Wi-Fi, and address changes systematically",
}


def _double_nat(code: str) -> bool:
    return bool(re.search(r"(?i)(nat)", code)) and bool(
        re.search(r"(?i)(double.*nat.*without.*reason|double.*nat.*undocumented|double.*nat.*no.*reason)", code)
    ) and not bool(re.search(r"(?i)(document.*double.*nat|double.*nat.*justified)", code))


def _default_subnet_vpn(code: str) -> bool:
    return bool(re.search(r"(?i)(192\.168\.1|subnet|vpn)", code)) and bool(
        re.search(r"(?i)(192\.168\.1.*vpn|use.*192\.168\.1.*when.*vpn|default.*subnet.*vpn)", code)
    ) and not bool(re.search(r"(?i)(avoid.*192\.168\.1.*vpn|non.?overlapping.*vpn)", code))


def _dynamic_service_hosts(code: str) -> bool:
    return bool(re.search(r"(?i)(dynamic|address|nas|service)", code)) and bool(
        re.search(r"(?i)(dynamic.*address.*nas|dynamic.*for.*service|dynamic.*service.*host)", code)
    ) and not bool(re.search(r"(?i)(reserve.*service.*host|static.*service.*address)", code))


def _consumer_router_ap(code: str) -> bool:
    return bool(re.search(r"(?i)(consumer.*router|ap|dhcp)", code)) and bool(
        re.search(r"(?i)(consumer.*router.*ap.*dhcp.*on|router.*as.*ap.*dhcp.*enabled|consumer.*router.*repurposed)", code)
    ) and not bool(re.search(r"(?i)(disable.*dhcp.*on.*ap|dhcp.*off.*ap)", code))


def _flat_network(code: str) -> bool:
    return bool(re.search(r"(?i)(flat|network|trust)", code)) and bool(
        re.search(r"(?i)(flat.*network.*camera|flat.*network.*all.*trust|flat.*trust.*boundary)", code)
    ) and not bool(re.search(r"(?i)(segment.*network|separate.*trust.*zone)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "double_nat": "Double NAT without a reason or documentation",
    "default_subnet_vpn": "Using 192.168.1.0/24 when VPN access is planned",
    "dynamic_service_hosts": "Dynamic addresses for NAS, Pi-hole, or other service hosts",
    "consumer_router_ap": "Consumer routers repurposed as APs while their DHCP servers are still enabled",
    "flat_network": "Flat networks with cameras, smart plugs, laptops, and servers sharing one trust boundary",
}
_ANTI_CHECKS = {
    "double_nat": _double_nat,
    "default_subnet_vpn": _default_subnet_vpn,
    "dynamic_service_hosts": _dynamic_service_hosts,
    "consumer_router_ap": _consumer_router_ap,
    "flat_network": _flat_network,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ROLES: ("device roles", "gateway", "switch", "access point", "modem"),
        AREA_IPPLAN: ("ip plan", "ip range", "subnet", "address plan"),
        AREA_DHCP: ("dhcp", "dns", "reservation", "home.arpa"),
        AREA_WIRING: ("cabling", "wi-fi", "wired", "backhaul", "ups"),
        AREA_GROWTH: ("vlan ready", "vlan-ready", "future vlan", "segmentation"),
        AREA_TROUBLESHOOT: ("troubleshoot", "double nat", "unstable wi-fi", "address changes"),
    }
    for area in (AREA_ROLES, AREA_IPPLAN, AREA_DHCP, AREA_WIRING, AREA_GROWTH, AREA_TROUBLESHOOT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ROLES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ROLES])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class HomelabNetworkSetupReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_homelab_network_setup_code(code: str) -> HomelabNetworkSetupReview:
    area = classify_pattern_area(code)
    return HomelabNetworkSetupReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: HomelabNetworkSetupReview) -> str:
    lines = ["# Homelab Network Setup Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
