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
"llm_trading_agent_security_patterns_injection_hygiene_decision", "llm_trading_agent_security_patterns_spend_limits_decision", "llm_trading_agent_security_patterns_pre_send_simulation_decision", "llm_trading_agent_security_patterns_circuit_breakers_decision", "llm_trading_agent_security_patterns_mev_protection_decision", "llm_trading_agent_security_patterns_key_handling_decision", "llm_trading_agent_security_patterns_anti_injection_unsanitized_decision", "llm_trading_agent_security_patterns_anti_no_spend_limit_decision", "llm_trading_agent_security_patterns_anti_send_without_simulation_decision", "llm_trading_agent_security_patterns_anti_no_circuit_breaker_decision", "llm_trading_agent_security_patterns_anti_mev_ignored_decision", "llm_trading_agent_security_patterns_anti_key_in_code_decision", ]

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


def llm_trading_agent_security_patterns_injection_hygiene_decision(ok: bool) -> dict:
    """Decide the injection_hygiene decision.

    Grounded in the llm_trading_agent_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"injection_hygiene": bool, "reason": str}``.
    """
    if ok:
        return {"injection_hygiene": True, "reason": "Treat prompt injection as a financial attack and sanitize onchain data before use"}
    return {"injection_hygiene": False, "reason": "the injection_hygiene idiom is not satisfied"}
def llm_trading_agent_security_patterns_spend_limits_decision(ok: bool) -> dict:
    """Decide the spend_limits decision.

    Grounded in the llm_trading_agent_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"spend_limits": bool, "reason": str}``.
    """
    if ok:
        return {"spend_limits": True, "reason": "Enforce single-transaction and daily spend limits independently of model output"}
    return {"spend_limits": False, "reason": "the spend_limits idiom is not satisfied"}
def llm_trading_agent_security_patterns_pre_send_simulation_decision(ok: bool) -> dict:
    """Decide the pre_send_simulation decision.

    Grounded in the llm_trading_agent_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pre_send_simulation": bool, "reason": str}``.
    """
    if ok:
        return {"pre_send_simulation": True, "reason": "Simulate every transaction and require min_amount_out before signing"}
    return {"pre_send_simulation": False, "reason": "the pre_send_simulation idiom is not satisfied"}
def llm_trading_agent_security_patterns_circuit_breakers_decision(ok: bool) -> dict:
    """Decide the circuit_breakers decision.

    Grounded in the llm_trading_agent_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"circuit_breakers": bool, "reason": str}``.
    """
    if ok:
        return {"circuit_breakers": True, "reason": "Halt the agent on consecutive losses or drawdown thresholds"}
    return {"circuit_breakers": False, "reason": "the circuit_breakers idiom is not satisfied"}
def llm_trading_agent_security_patterns_mev_protection_decision(ok: bool) -> dict:
    """Decide the mev_protection decision.

    Grounded in the llm_trading_agent_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mev_protection": bool, "reason": str}``.
    """
    if ok:
        return {"mev_protection": True, "reason": "Route through private mempool with strategy-specific slippage and deadlines"}
    return {"mev_protection": False, "reason": "the mev_protection idiom is not satisfied"}
def llm_trading_agent_security_patterns_key_handling_decision(ok: bool) -> dict:
    """Decide the key_handling decision.

    Grounded in the llm_trading_agent_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"key_handling": bool, "reason": str}``.
    """
    if ok:
        return {"key_handling": True, "reason": "Load keys from environment or a secret manager, never from code or logs"}
    return {"key_handling": False, "reason": "the key_handling idiom is not satisfied"}
def llm_trading_agent_security_patterns_anti_injection_unsanitized_decision(clean: bool) -> dict:
    """Decide the llm_trading_agent_security_patterns anti-injection_unsanitized decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: External data enters the execution-capable prompt unsanitized"}
    return {"clean": False, "reason": "anti-pattern present: External data enters the execution-capable prompt unsanitized"}
def llm_trading_agent_security_patterns_anti_no_spend_limit_decision(clean: bool) -> dict:
    """Decide the llm_trading_agent_security_patterns anti-no_spend_limit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No hard spend limit is enforced for transactions or daily totals"}
    return {"clean": False, "reason": "anti-pattern present: No hard spend limit is enforced for transactions or daily totals"}
def llm_trading_agent_security_patterns_anti_send_without_simulation_decision(clean: bool) -> dict:
    """Decide the llm_trading_agent_security_patterns anti-send_without_simulation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Transactions are sent without simulation and min_amount_out"}
    return {"clean": False, "reason": "anti-pattern present: Transactions are sent without simulation and min_amount_out"}
def llm_trading_agent_security_patterns_anti_no_circuit_breaker_decision(clean: bool) -> dict:
    """Decide the llm_trading_agent_security_patterns anti-no_circuit_breaker decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No circuit breaker halts on drawdown or invalid state"}
    return {"clean": False, "reason": "anti-pattern present: No circuit breaker halts on drawdown or invalid state"}
def llm_trading_agent_security_patterns_anti_mev_ignored_decision(clean: bool) -> dict:
    """Decide the llm_trading_agent_security_patterns anti-mev_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: MEV protection is absent: public mempool or unbounded slippage"}
    return {"clean": False, "reason": "anti-pattern present: MEV protection is absent: public mempool or unbounded slippage"}
def llm_trading_agent_security_patterns_anti_key_in_code_decision(clean: bool) -> dict:
    """Decide the llm_trading_agent_security_patterns anti-key_in_code decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Private keys or wallet credentials live in code or logs"}
    return {"clean": False, "reason": "anti-pattern present: Private keys or wallet credentials live in code or logs"}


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
