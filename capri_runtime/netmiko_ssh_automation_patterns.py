"""Netmiko SSH Automation patterns core (S558).

Deterministic, stdlib-only model of ECC's `netmiko-ssh-automation`
skill: Python network-device SSH automation workflow with Netmiko —
device-agnostic configuration patterns, read-only defaults, connection
security, TextFSM parsing, safe change execution, and verification.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> netmiko area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (default credentials, no read-only default, change
  without flag, no verification, secret in repo, single-device
  assumption, no TextFSM fallback);
* ``NetmikoSshAutomationReview`` / ``review_netmiko_ssh_automation_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONNECT", "AREA_SECURITY", "AREA_PARSE", "AREA_CHANGE", "AREA_VERIFY", "AREA_MULTI",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NetmikoSshAutomationReview", "review_netmiko_ssh_automation_code", "format_review",
]

AREA_CONNECT = "connection_pattern"
AREA_SECURITY = "connection_security"
AREA_PARSE = "command_parsing"
AREA_CHANGE = "change_execution"
AREA_VERIFY = "verification"
AREA_MULTI = "multi_device_patterns"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONNECT: "Connection pattern: ConnectHandler kwargs per device type, device_type, host, username, password, secret",
    AREA_SECURITY: "Connection security: no hardcoded credentials, session logging, secure key handling",
    AREA_PARSE: "Command parsing: TextFSM templates with YML data files, strip unsupported commands",
    AREA_CHANGE: "Change execution: read-only defaults, APPLY_NETWORK_CHANGES flag, config-mode handling",
    AREA_VERIFY: "Verification: post-change show commands with output checks before moving on",
    AREA_MULTI: "Multi-device patterns: ThreadPoolExecutor batching, device-specific parameters, error isolation",
}

IDIOMS: Dict[str, str] = {
    AREA_CONNECT: "Build ConnectHandler kwargs per device type with secret handling",
    AREA_SECURITY: "Avoid hardcoded credentials and log sessions safely",
    AREA_PARSE: "Parse output with TextFSM templates and YML data files",
    AREA_CHANGE: "Default to read-only commands behind an explicit change flag",
    AREA_VERIFY: "Verify with show commands after changes",
    AREA_MULTI: "Batch multi-device work with ThreadPoolExecutor and device-specific params",
}


def _default_credentials(code: str) -> bool:
    return bool(re.search(r"(?i)(credential|password|username)", code)) and bool(
        re.search(r"(?i)(default.*credential|use.*default.*password|hardcoded.*credential|credential.*in.*repo)", code)
    ) and not bool(re.search(r"(?i)(no.*hardcoded|credential.*from.*env|secret.*manager)", code))


def _no_read_only_default(code: str) -> bool:
    return bool(re.search(r"(?i)(change|config|command)", code)) and bool(
        re.search(r"(?i)(no.*read.?only.*default|read.?only.*default.*omitted|default.*to.*config)", code)
    ) and not bool(re.search(r"(?i)(read.?only.*default|default.*read.?only)", code))


def _change_no_flag(code: str) -> bool:
    return bool(re.search(r"(?i)(change|config.mode|apply)", code)) and bool(
        re.search(r"(?i)(change.*without.*flag|no.*apply.*flag|apply.*change.*no.*flag|config.*without.*flag)", code)
    ) and not bool(re.search(r"(?i)(apply.*flag.*checked|flag.*checked|explicit.*flag)", code))


def _no_verification(code: str) -> bool:
    return bool(re.search(r"(?i)(verif|show.*command|check)", code)) and bool(
        re.search(r"(?i)(no.*verification|skip.*verification|verification.*omitted|no.*show.*check)", code)
    ) and not bool(re.search(r"(?i)(verify.*after|verification.*done|show.*check)", code))


def _secret_in_repo(code: str) -> bool:
    return bool(re.search(r"(?i)(secret|key|password)", code)) and bool(
        re.search(r"(?i)(secret.*in.*repo|key.*committed|password.*committed|secret.*in.*file)", code)
    ) and not bool(re.search(r"(?i)(secret.*from.*env|key.*from.*vault|secret.*manager)", code))


def _single_device_assumption(code: str) -> bool:
    return bool(re.search(r"(?i)(multi.?device|batch|device.*type)", code)) and bool(
        re.search(r"(?i)(single.*device.*assumption|no.*multi.*device|assume.*single.*device)", code)
    ) and not bool(re.search(r"(?i)(multi.*device.*handled|device.*type.*map|batch.*devices)", code))


def _no_textfsm_fallback(code: str) -> bool:
    return bool(re.search(r"(?i)(textfsm|parse|regex)", code)) and bool(
        re.search(r"(?i)(no.*textfsm.*fallback|textfsm.*omitted|no.*template.*fallback)", code)
    ) and not bool(re.search(r"(?i)(textfsm.*template|textfsm.*used|template.*fallback)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "default_credentials": "Using default or hardcoded device credentials",
    "no_read_only_default": "Defaulting to configuration changes instead of read-only",
    "change_no_flag": "Executing changes without an explicit apply flag",
    "no_verification": "Skipping post-change verification",
    "secret_in_repo": "Storing secrets or keys in the repository",
    "single_device_assumption": "Assuming a single device type without parameters",
    "no_textfsm_fallback": "Skipping TextFSM or template fallback for parsing",
}
_ANTI_CHECKS = {
    "default_credentials": _default_credentials,
    "no_read_only_default": _no_read_only_default,
    "change_no_flag": _change_no_flag,
    "no_verification": _no_verification,
    "secret_in_repo": _secret_in_repo,
    "single_device_assumption": _single_device_assumption,
    "no_textfsm_fallback": _no_textfsm_fallback,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CONNECT: ("connection pattern", "connecthandler", "device_type", "connection"),
        AREA_SECURITY: ("connection security", "credential", "secret", "logging"),
        AREA_PARSE: ("command parsing", "textfsm", "parse", "template"),
        AREA_CHANGE: ("change execution", "change", "config mode", "apply flag"),
        AREA_VERIFY: ("verification", "verify", "show command"),
        AREA_MULTI: ("multi-device", "batch", "threadpool", "device-specific"),
    }
    for area in (AREA_CONNECT, AREA_SECURITY, AREA_PARSE, AREA_CHANGE, AREA_VERIFY, AREA_MULTI):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONNECT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CONNECT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class NetmikoSshAutomationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_netmiko_ssh_automation_code(code: str) -> NetmikoSshAutomationReview:
    area = classify_pattern_area(code)
    return NetmikoSshAutomationReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: NetmikoSshAutomationReview) -> str:
    lines = ["# Netmiko SSH Automation Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
