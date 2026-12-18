"""Network config validation core (S349).

Deterministic, offline, stdlib-only model of ECC's network-config-validation
skill: pre-deployment checks for router and switch configuration - dangerous
commands, duplicate addresses, subnet overlaps, stale references,
management-plane risk, and IOS-style security hygiene.

This is layered evidence, not a complete parser: regex checks produce pre-flight
warnings, and final approval still needs a network engineer. The buildable core:

* **find_dangerous_commands** flags destructive commands (reload, erase, format,
  removing routing processes/interfaces, aaa new-model, crypto key changes);
* **extract_interfaces** parses ``ip address`` lines into interface/IP/network
  records; **find_duplicate_ips** and **find_subnet_overlaps** build on it;
* **check_vty_blocks** checks line-vty management-plane exposure (Telnet,
  missing access-class, missing exec-timeout);
* **check_security** and **check_missing_hygiene** apply the security and
  best-practice pattern sets;
* **find_stale_references** finds ACLs, route-maps, and prefix-lists that are
  referenced but never defined.
"""

from __future__ import annotations

import ipaddress
import re
from collections import Counter
from typing import Dict, List, Tuple

__all__ = [
    "DANGEROUS_PATTERNS",
    "SECURITY_PATTERNS",
    "BEST_PRACTICE_PATTERNS",
    "find_dangerous_commands",
    "extract_interfaces",
    "find_duplicate_ips",
    "find_subnet_overlaps",
    "iter_blocks",
    "check_vty_blocks",
    "check_security",
    "check_missing_hygiene",
    "find_stale_references",
    "validate_config",
]

DANGEROUS_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"\breload\b", re.I), "reload causes downtime"),
    (re.compile(r"\berase\s+(startup|nvram|flash)", re.I), "erases persistent storage"),
    (re.compile(r"\bformat\b", re.I), "formats a device filesystem"),
    (re.compile(r"\bno\s+router\s+(bgp|ospf|eigrp)\b", re.I), "removes a routing process"),
    (re.compile(r"\bno\s+interface\s+\S+", re.I), "removes interface configuration"),
    (re.compile(r"\baaa\s+new-model\b", re.I), "changes authentication behavior"),
    (re.compile(r"\bcrypto\s+key\s+(zeroize|generate)\b", re.I), "changes device SSH keys"),
]

SECURITY_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"\bsnmp-server community\s+(public|private)\b", re.I),
     "default SNMP community configured"),
    (re.compile(r"\bsnmp-server community\s+\S+", re.I),
     "SNMPv2 community string configured; prefer SNMPv3 authPriv"),
    (re.compile(r"\bip ssh version 1\b", re.I), "SSH version 1 enabled"),
    (re.compile(r"\benable password\b", re.I), "enable password is present; use enable secret"),
    (re.compile(r"\busername\s+\S+\s+password\b", re.I),
     "local username uses password instead of secret"),
]

BEST_PRACTICE_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"\bntp server\b", re.I), "NTP server"),
    (re.compile(r"\bservice timestamps\b", re.I), "log timestamps"),
    (re.compile(r"\blogging\s+\S+", re.I), "logging destination or buffer"),
    (re.compile(r"\bsnmp-server group\s+\S+\s+v3\s+priv\b", re.I), "SNMPv3 authPriv group"),
    (re.compile(r"\bbanner\s+(login|motd)\b", re.I), "login banner"),
]

IP_ADDRESS_RE = re.compile(
    r"^\s*ip address\s+"
    r"(?P<ip>\d{1,3}(?:\.\d{1,3}){3})\s+"
    r"(?P<mask>\d{1,3}(?:\.\d{1,3}){3})\b",
    re.I | re.M,
)


def find_dangerous_commands(lines: List[str]) -> List[Dict[str, object]]:
    """Return dangerous-command findings as {line, command, reason} dicts."""
    findings: List[Dict[str, object]] = []
    for line_number, line in enumerate(lines, start=1):
        stripped = line.strip()
        for pattern, reason in DANGEROUS_PATTERNS:
            if pattern.search(stripped):
                findings.append(
                    {"line": line_number, "command": stripped, "reason": reason}
                )
    return findings


def extract_interfaces(config: str) -> List[Dict[str, str]]:
    """Parse ``interface`` blocks and their ``ip address`` lines.

    Returns a list of {interface, ip, network} dicts.
    """
    results: List[Dict[str, str]] = []
    current: str = ""
    for line in config.splitlines():
        if line.startswith("interface "):
            current = line.split(maxsplit=1)[1]
            continue
        match = IP_ADDRESS_RE.match(line)
        if current and match:
            ip = match.group("ip")
            mask = match.group("mask")
            network = str(ipaddress.ip_interface(f"{ip}/{mask}").network)
            results.append({"interface": current, "ip": ip, "network": network})
    return results


def find_duplicate_ips(config: str) -> List[str]:
    """Return sorted IPs assigned to more than one interface."""
    ips = [entry["ip"] for entry in extract_interfaces(config)]
    counts = Counter(ips)
    return sorted(ip for ip, count in counts.items() if count > 1)


def find_subnet_overlaps(config: str) -> List[Tuple[str, str]]:
    """Return pairs of overlapping subnets as (network1, network2) tuples."""
    networks = [ipaddress.ip_network(entry["network"]) for entry in extract_interfaces(config)]
    overlaps: List[Tuple[str, str]] = []
    for index, left in enumerate(networks):
        for right in networks[index + 1:]:
            if left.overlaps(right):
                overlaps.append((str(left), str(right)))
    return overlaps


def iter_blocks(config: str, starts_with: str) -> List[str]:
    """Split config into blocks that start with ``starts_with``.

    A block continues over indented (or empty) lines until a non-indented,
    non-empty line begins a new section.
    """
    blocks: List[str] = []
    current: List[str] = []
    for line in config.splitlines():
        if line.startswith(starts_with):
            if current:
                blocks.append("\n".join(current))
            current = [line]
            continue
        if current:
            if line and not line.startswith(" "):
                blocks.append("\n".join(current))
                current = []
            else:
                current.append(line)
    if current:
        blocks.append("\n".join(current))
    return blocks


def check_vty_blocks(config: str) -> List[str]:
    """Check line-vty blocks for management-plane exposure issues."""
    issues: List[str] = []
    for block in iter_blocks(config, "line vty"):
        if re.search(r"transport\s+input\s+.*telnet", block, re.I):
            issues.append("VTY allows Telnet; require SSH only.")
        if not re.search(r"\baccess-class\s+\S+\s+in\b", block, re.I):
            issues.append("VTY block has no inbound access-class source restriction.")
        if not re.search(r"\bexec-timeout\s+\d+\s+\d+\b", block, re.I):
            issues.append("VTY block has no explicit exec-timeout.")
    return issues


def check_security(config: str) -> List[str]:
    """Return security-hygiene warnings that fire on the config."""
    return [message for pattern, message in SECURITY_PATTERNS if pattern.search(config)]


def check_missing_hygiene(config: str) -> List[str]:
    """Return best-practice gaps (patterns that do NOT appear in the config)."""
    return [
        f"Missing {description}"
        for pattern, description in BEST_PRACTICE_PATTERNS
        if not pattern.search(config)
    ]


def find_stale_references(config: str) -> List[str]:
    """Find ACLs, route-maps, and prefix-lists referenced but not defined.

    Definitions: ``access-list NAME``, ``route-map NAME permit|deny``,
    ``ip prefix-list NAME``. References: ``ip access-group NAME`` /
    ``access-class NAME`` (ACLs), ``route-map NAME`` (route-maps), and
    ``prefix-list NAME`` (prefix-lists). A reference whose name is never
    defined is reported as stale.
    """
    defined_acl = set(re.findall(r"\baccess-list\s+(\S+)", config, re.I))
    defined_acl |= set(re.findall(r"\bip access-list\s+(?:standard|extended)\s+(\S+)", config, re.I))
    defined_route_map = set(re.findall(r"\broute-map\s+(\S+)\s+(?:permit|deny)", config, re.I))
    defined_prefix = set(re.findall(r"\bip prefix-list\s+(\S+)", config, re.I))

    referenced_acl = set(re.findall(r"\bip access-group\s+(\S+)", config, re.I))
    referenced_acl |= set(re.findall(r"\baccess-class\s+(\S+)", config, re.I))
    referenced_route_map = set(re.findall(r"\broute-map\s+(\S+)", config, re.I))
    referenced_prefix = set(re.findall(r"\bprefix-list\s+(\S+)", config, re.I))

    stale: List[str] = []
    for name in sorted(referenced_acl - defined_acl):
        stale.append(f"stale access-list: {name}")
    for name in sorted(referenced_route_map - defined_route_map):
        stale.append(f"stale route-map: {name}")
    for name in sorted(referenced_prefix - defined_prefix):
        stale.append(f"stale prefix-list: {name}")
    return stale


def validate_config(config: str) -> Dict[str, object]:
    """Run the full layered validation and return a summary dict."""
    return {
        "dangerous_commands": find_dangerous_commands(config.splitlines()),
        "duplicate_ips": find_duplicate_ips(config),
        "subnet_overlaps": find_subnet_overlaps(config),
        "vty_issues": check_vty_blocks(config),
        "security_issues": check_security(config),
        "missing_hygiene": check_missing_hygiene(config),
        "stale_references": find_stale_references(config),
    }
