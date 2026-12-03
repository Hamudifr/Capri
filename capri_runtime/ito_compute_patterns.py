"""Deterministic pattern rules for the ito-compute skill (S609).

Adopts the ito-compute ECC skill: querying GPU inventory, submitting an
authenticated fixed-rate RFQ, and gating accept/node-qualification behind
explicit buyer authority through the canonical CLI.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_INSTALL", "AREA_LOGIN", "AREA_AUTH", "AREA_RFQ", "AREA_STATUS",
    "AREA_NODES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ItoComputeReview", "review_ito_compute_code", "format_review",
]

AREA_INSTALL = "cli_install"
AREA_LOGIN = "device_login"
AREA_AUTH = "auth_validation"
AREA_RFQ = "rfq_authority"
AREA_STATUS = "status_check"
AREA_NODES = "node_qualification"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INSTALL: "CLI install: build the canonical ito-compute-cli from its repository, never npx or unverified packages",
    AREA_LOGIN: "Device login: run ecc ito login first, delegating device authorization to the canonical CLI",
    AREA_AUTH: "Auth validation: run ecc ito auth to validate credentials without starting a login",
    AREA_RFQ: "RFQ authority: require explicit buyer authority and full parameters before ecc ito find",
    AREA_STATUS: "Status check: inspect RFQ and procurement status, especially after ambiguous transport failures",
    AREA_NODES: "Node qualification: gate live evals behind operator authorization, env flag, live flag, and node list",
}

IDIOMS: Dict[str, str] = {
    AREA_INSTALL: "Build the canonical CLI from its repository and set the explicit executable path",
    AREA_LOGIN: "Log in through device authorization before any operation",
    AREA_AUTH: "Validate credentials with auth without starting a login",
    AREA_RFQ: "Require explicit buyer authority and validate count == nodes times gpus-per-node before an RFQ",
    AREA_STATUS: "Check status by ticket before repeating find after a transport failure",
    AREA_NODES: "Gate live node qualification behind authorization, the env flag, the live flag, and an explicit node list",
}


def _unverified_package(code: str) -> bool:
    return bool(re.search(r"(?i)(install|package|cli)", code)) and bool(
        re.search(r"(?i)(npx.*ito|npm.*exec.*unverified|unverified.*package.*installed)", code)
    ) and not bool(re.search(r"(?i)(canonical.*repo|built.*from.*repo)", code))


def _key_in_args(code: str) -> bool:
    return bool(re.search(r"(?i)(key|token|credential)", code)) and bool(
        re.search(r"(?i)(key.*in.*arguments|token.*in.*tracked.*file|key.*in.*mcp.*results|key.*in.*chat)", code)
    ) and not bool(re.search(r"(?i)(key.*never.*in.*args|key.*from.*env|secret.*manager)", code))


def _authority_missing(code: str) -> bool:
    return bool(re.search(r"(?i)(rfq|buyer|authority)", code)) and bool(
        re.search(r"(?i)(rfq.*without.*buyer.*authority|find.*without.*approval|no.*authority.*confirmed)", code)
    ) and not bool(re.search(r"(?i)(buyer.*authority.*obtained|authority.*explicit)", code))


def _topology_derived(code: str) -> bool:
    return bool(re.search(r"(?i)(topology|count|nodes|gpus)", code)) and bool(
        re.search(r"(?i)(topology.*derived|count.*guessed|count.*not.*validated)", code)
    ) and not bool(re.search(r"(?i)(count.*validated|topology.*checked)", code))


def _accept_unauthorized(code: str) -> bool:
    return bool(re.search(r"(?i)(accept|quote|approval)", code)) and bool(
        re.search(r"(?i)(accept.*without.*approval|accept.*rfq.*no.*authority|quote.*accepted.*unchecked)", code)
    ) and not bool(re.search(r"(?i)(buyer.*approved|approval.*confirmed)", code))


def _token_deleted_manually(code: str) -> bool:
    return bool(re.search(r"(?i)(token|logout|revocation)", code)) and bool(
        re.search(r"(?i)(token.*deleted.*manually|delete.*token.*substitute|rm.*token.*file)", code)
    ) and not bool(re.search(r"(?i)(ecc ito logout|revocation.*retried)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "unverified_package": "The CLI is installed via npx or an unverified package instead of the canonical repository",
    "key_in_args": "An API key or token appears in arguments, tracked files, MCP results, or chat",
    "authority_missing": "An RFQ is submitted without explicit buyer authority",
    "topology_derived": "GPU topology or count is derived or guessed instead of validated",
    "accept_unauthorized": "A quote is accepted without explicit buyer approval",
    "token_deleted_manually": "The device token is deleted manually instead of using ecc ito logout",
}

_ANTI_CHECKS = {
    "unverified_package": _unverified_package,
    "key_in_args": _key_in_args,
    "authority_missing": _authority_missing,
    "topology_derived": _topology_derived,
    "accept_unauthorized": _accept_unauthorized,
    "token_deleted_manually": _token_deleted_manually,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_INSTALL: ("install", "package", "cli", "executable"),
        AREA_LOGIN: ("login", "device", "authorization"),
        AREA_AUTH: ("auth", "validate", "credentials"),
        AREA_RFQ: ("rfq", "buyer", "find", "quote"),
        AREA_STATUS: ("status", "procurement", "ticket"),
        AREA_NODES: ("node", "qualification", "evals", "sixtytwo"),
    }
    for area in (AREA_INSTALL, AREA_LOGIN, AREA_AUTH, AREA_RFQ,
                 AREA_STATUS, AREA_NODES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_INSTALL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INSTALL])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class ItoComputeReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ito_compute_code(code: str) -> ItoComputeReview:
    area = classify_pattern_area(code)
    return ItoComputeReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: ItoComputeReview) -> str:
    lines = [
        "# Itô Compute Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
