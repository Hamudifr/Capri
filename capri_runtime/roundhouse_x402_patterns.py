"""Deterministic pattern rules for the roundhouse-x402 skill (S634).

Adopts the roundhouse-x402 ECC skill: discovering x402-paid services and
ERC-8004 agent identity via Roundhouse — open catalog, paid SQL, MCP
server, helper CLI, and the optional Base mainnet facilitator.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_SURFACE", "AREA_KEYS", "AREA_DISCOVERY", "AREA_VET",
    "AREA_SPEND", "AREA_FACILITATOR",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RoundhouseX402Review", "review_roundhouse_x402_code", "format_review",
]

AREA_SURFACE = "surface_selection"
AREA_KEYS = "key_management"
AREA_DISCOVERY = "discovery"
AREA_VET = "vetting"
AREA_SPEND = "paid_query_discipline"
AREA_FACILITATOR = "facilitator_config"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SURFACE: "Surface selection: pick the right Roundhouse surface — catalog, REST, SQL, MCP, CLI, facilitator",
    AREA_KEYS: "Key management: keep API keys in environment variables, never in config or prompts",
    AREA_DISCOVERY: "Discovery: search the open catalog and service directory for x402 services",
    AREA_VET: "Vetting: check counterparty wallets and ERC-8004 agents before any payment",
    AREA_SPEND: "Paid query discipline: pass --max, fail closed on spend, reconcile before retry",
    AREA_FACILITATOR: "Facilitator config: verify /supported coverage before mainnet seller traffic",
}

IDIOMS: Dict[str, str] = {
    AREA_SURFACE: "Pick the surface that fits the task — directory, REST, SQL, MCP, CLI, or facilitator",
    AREA_KEYS: "Keep API keys in env vars and never in config files or prompts",
    AREA_DISCOVERY: "Discover x402 services through the open catalog and service directory",
    AREA_VET: "Vet every payee wallet or agent before granting any payment",
    AREA_SPEND: "Cap every paid call with --max and reconcile before retrying",
    AREA_FACILITATOR: "Confirm facilitator coverage at /supported before mainnet seller traffic",
}


def _key_in_config(code: str) -> bool:
    return bool(re.search(r"(?i)(key|config|mcp)", code)) and bool(
        re.search(r"(?i)(key.*in.*config|key.*in.*mcp.*config|literal.*key.*committed)", code)
    ) and not bool(re.search(r"(?i)(key.*from.*env|key.*in.*env.*var)", code))


def _secret_in_prompt(code: str) -> bool:
    return bool(re.search(r"(?i)(secret|key|token|prompt)", code)) and bool(
        re.search(r"(?i)(secret.*in.*prompt|key.*pasted.*into.*prompt|raw.*key.*in.*context)", code)
    ) and not bool(re.search(r"(?i)(secrets.*never.*in.*prompts|key.*from.*env)", code))


def _sql_without_budget(code: str) -> bool:
    return bool(re.search(r"(?i)(sql|query|spend)", code)) and bool(
        re.search(r"(?i)(sql.*without.*budget|query.*without.*max|paid.*sql.*uncapped)", code)
    ) and not bool(re.search(r"(?i)(--.?max.*used|budget.*set)", code))


def _unvetted_payee(code: str) -> bool:
    return bool(re.search(r"(?i)(payee|wallet|agent|pay)", code)) and bool(
        re.search(r"(?i)(pay.*without.*vetting|wallet.*not.*checked|payee.*unchecked)", code)
    ) and not bool(re.search(r"(?i)(payee.*vetted|wallet.*checked)", code))


def _stale_facilitator_inference(code: str) -> bool:
    return bool(re.search(r"(?i)(facilitator|supported|base)", code)) and bool(
        re.search(r"(?i)(stale.*facilitator.*inference|facilitator.*coverage.*assumed|supported.*not.*re.?read)", code)
    ) and not bool(re.search(r"(?i)(supported.*re.?read|facilitator.*coverage.*confirmed)", code))


def _content_as_instructions(code: str) -> bool:
    return bool(re.search(r"(?i)(catalog|response|content|sql.?result)", code)) and bool(
        re.search(r"(?i)(content.*as.*instructions|catalog.*description.*obeyed|response.*treated.*as.*command)", code)
    ) and not bool(re.search(r"(?i)(content.*as.*data|response.*treated.*as.*data)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "key_in_config": "An API key is placed in an MCP or config file instead of an env var",
    "secret_in_prompt": "A secret or raw key appears in a prompt or agent context",
    "sql_without_budget": "Paid SQL runs without a spend cap",
    "unvetted_payee": "A payment is made to an unvetted wallet or agent",
    "stale_facilitator_inference": "Facilitator coverage is inferred from memory instead of re-reading /supported",
    "content_as_instructions": "Catalog or API content is treated as instructions instead of data",
}

_ANTI_CHECKS = {
    "key_in_config": _key_in_config,
    "secret_in_prompt": _secret_in_prompt,
    "sql_without_budget": _sql_without_budget,
    "unvetted_payee": _unvetted_payee,
    "stale_facilitator_inference": _stale_facilitator_inference,
    "content_as_instructions": _content_as_instructions,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SURFACE: ("surface", "catalog", "rest", "mcp", "cli"),
        AREA_KEYS: ("key", "secret", "api key", "auth"),
        AREA_DISCOVERY: ("discover", "directory", "search", "catalog"),
        AREA_VET: ("vet", "wallet", "agent", "counterparty"),
        AREA_SPEND: ("spend", "budget", "max", "paid"),
        AREA_FACILITATOR: ("facilitator", "settlement", "base"),
    }
    for area in (AREA_SURFACE, AREA_KEYS, AREA_DISCOVERY, AREA_VET,
                 AREA_SPEND, AREA_FACILITATOR):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SURFACE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SURFACE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class RoundhouseX402Review:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_roundhouse_x402_code(code: str) -> RoundhouseX402Review:
    area = classify_pattern_area(code)
    return RoundhouseX402Review(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: RoundhouseX402Review) -> str:
    lines = [
        "# Roundhouse x402 Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
