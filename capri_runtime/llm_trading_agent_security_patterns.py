"""Deterministic pattern rules for the llm-trading-agent-security skill (S616).

Adopts the llm-trading-agent-security ECC skill: layered defenses for
autonomous trading agents with wallet or transaction authority — prompt
injection hygiene, spend limits, pre-send simulation, circuit breakers,
MEV protection, and key handling.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_INJECTION", "AREA_SPEND", "AREA_SIMULATION", "AREA_BREAKER",
    "AREA_MEV", "AREA_KEYS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LlmTradingAgentSecurityReview", "review_llm_trading_agent_security_code",
    "format_review",
]

AREA_INJECTION = "injection_hygiene"
AREA_SPEND = "spend_limits"
AREA_SIMULATION = "pre_send_simulation"
AREA_BREAKER = "circuit_breakers"
AREA_MEV = "mev_protection"
AREA_KEYS = "key_handling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INJECTION: "Injection hygiene: sanitize external data before it enters an execution-capable prompt",
    AREA_SPEND: "Spend limits: enforce hard per-transaction and per-day limits independently of model output",
    AREA_SIMULATION: "Pre-send simulation: simulate the transaction and require min_amount_out before sending",
    AREA_BREAKER: "Circuit breakers: halt on consecutive losses or hourly drawdown thresholds",
    AREA_MEV: "MEV protection: private mempool, slippage bands, and deadlines per strategy",
    AREA_KEYS: "Key handling: keys from env or a secret manager, never code or logs",
}

IDIOMS: Dict[str, str] = {
    AREA_INJECTION: "Treat prompt injection as a financial attack and sanitize onchain data before use",
    AREA_SPEND: "Enforce single-transaction and daily spend limits independently of model output",
    AREA_SIMULATION: "Simulate every transaction and require min_amount_out before signing",
    AREA_BREAKER: "Halt the agent on consecutive losses or drawdown thresholds",
    AREA_MEV: "Route through private mempool with strategy-specific slippage and deadlines",
    AREA_KEYS: "Load keys from environment or a secret manager, never from code or logs",
}


def _injection_unsanitized(code: str) -> bool:
    return bool(re.search(r"(?i)(injection|prompt|sanitize)", code)) and bool(
        re.search(r"(?i)(injection.*not.*sanitized|unsanitized.*onchain.*data|prompt.*injection.*ignored)", code)
    ) and not bool(re.search(r"(?i)(data.*sanitized|injection.*checked)", code))


def _no_spend_limit(code: str) -> bool:
    return bool(re.search(r"(?i)(spend|limit|tx)", code)) and bool(
        re.search(r"(?i)(no.*spend.*limit|spend.*limit.*missing|unlimited.*spend)", code)
    ) and not bool(re.search(r"(?i)(spend.*limit.*enforced|limit.*set)", code))


def _send_without_simulation(code: str) -> bool:
    return bool(re.search(r"(?i)(send|simulat|transaction)", code)) and bool(
        re.search(r"(?i)(send.*without.*simulation|no.*pre.*send.*simulation|min.*amount.*out.*missing)", code)
    ) and not bool(re.search(r"(?i)(simulated.*before.*send|min_amount_out.*required)", code))


def _no_circuit_breaker(code: str) -> bool:
    return bool(re.search(r"(?i)(circuit|breaker|halt)", code)) and bool(
        re.search(r"(?i)(no.*circuit.*breaker|breaker.*missing|halt.*not.*configured)", code)
    ) and not bool(re.search(r"(?i)(circuit.*breaker.*configured|halt.*on.*drawdown)", code))


def _mev_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(mev|mempool|slippage)", code)) and bool(
        re.search(r"(?i)(mev.*ignored|public.*mempool.*used|slippage.*unbounded)", code)
    ) and not bool(re.search(r"(?i)(private.*mempool|slippage.*bounded)", code))


def _key_in_code(code: str) -> bool:
    return bool(re.search(r"(?i)(key|secret|wallet)", code)) and bool(
        re.search(r"(?i)(key.*in.*code|key.*in.*log|private.*key.*hardcoded|wallet.*key.*committed)", code)
    ) and not bool(re.search(r"(?i)(key.*from.*env|secret.*manager)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "injection_unsanitized": "External data enters the execution-capable prompt unsanitized",
    "no_spend_limit": "No hard spend limit is enforced for transactions or daily totals",
    "send_without_simulation": "Transactions are sent without simulation and min_amount_out",
    "no_circuit_breaker": "No circuit breaker halts on drawdown or invalid state",
    "mev_ignored": "MEV protection is absent: public mempool or unbounded slippage",
    "key_in_code": "Private keys or wallet credentials live in code or logs",
}

_ANTI_CHECKS = {
    "injection_unsanitized": _injection_unsanitized,
    "no_spend_limit": _no_spend_limit,
    "send_without_simulation": _send_without_simulation,
    "no_circuit_breaker": _no_circuit_breaker,
    "mev_ignored": _mev_ignored,
    "key_in_code": _key_in_code,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_INJECTION: ("injection", "prompt", "sanitize"),
        AREA_SPEND: ("spend", "limit", "budget"),
        AREA_SIMULATION: ("simulation", "simulate", "min_amount_out"),
        AREA_BREAKER: ("circuit", "breaker", "halt", "drawdown"),
        AREA_MEV: ("mev", "mempool", "slippage", "deadline"),
        AREA_KEYS: ("key", "wallet", "credential", "secret manager"),
    }
    for area in (AREA_INJECTION, AREA_SPEND, AREA_SIMULATION,
                 AREA_BREAKER, AREA_MEV, AREA_KEYS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_INJECTION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INJECTION])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class LlmTradingAgentSecurityReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_llm_trading_agent_security_code(code: str) -> LlmTradingAgentSecurityReview:
    area = classify_pattern_area(code)
    return LlmTradingAgentSecurityReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: LlmTradingAgentSecurityReview) -> str:
    lines = [
        "# LLM Trading Agent Security Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
