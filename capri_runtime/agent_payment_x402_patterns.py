"""Agent Payment x402 patterns core (S474).

Deterministic, stdlib-only model of ECC's `agent-payment-x402` skill:
adding x402 payment execution to AI agents with per-task budgets,
spending controls, and non-custodial wallets. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> payment area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (unpinned package, agent-set spending policy, no user
  confirmation, custodial wallet, no audit trail, wrong network);
* ``AgentPaymentX402Review`` / ``review_agent_payment_x402_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PATH", "AREA_POLICY", "AREA_WALLET", "AREA_MCP", "AREA_SETTLE",
    "AREA_AUDIT", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AgentPaymentX402Review", "review_agent_payment_x402_code", "format_review",
"agent_payment_x402_patterns_integration_path_decision", "agent_payment_x402_patterns_spending_controls_decision", "agent_payment_x402_patterns_non_custodial_wallet_decision", "agent_payment_x402_patterns_mcp_tools_decision", "agent_payment_x402_patterns_settlement_flow_decision", "agent_payment_x402_patterns_audit_trail_decision", "agent_payment_x402_patterns_anti_unpinned_package_decision", "agent_payment_x402_patterns_anti_agent_set_spending_policy_decision", "agent_payment_x402_patterns_anti_no_user_confirmation_decision", "agent_payment_x402_patterns_anti_custodial_wallet_decision", "agent_payment_x402_patterns_anti_no_audit_trail_decision", "agent_payment_x402_patterns_anti_wrong_network_default_decision", ]

AREA_PATH = "integration_path"
AREA_POLICY = "spending_controls"
AREA_WALLET = "non_custodial_wallet"
AREA_MCP = "mcp_tools"
AREA_SETTLE = "settlement_flow"
AREA_AUDIT = "audit_trail"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PATH: "Choosing the integration path (agentwallet, OKX, upstream x402)",
    AREA_POLICY: "Per-task/per-session budgets, allowlists, rate limits",
    AREA_WALLET: "Non-custodial ERC-4337 smart-account wallets",
    AREA_MCP: "MCP payment tools (balance, send, check, list)",
    AREA_SETTLE: "402 negotiation, signing, and facilitator settlement",
    AREA_AUDIT: "Transaction audit trail and spending evidence",
}

IDIOMS: Dict[str, str] = {
    AREA_PATH: "Pick the integration path from the decision tree by network and role",
    AREA_POLICY: "Enforce a SpendingPolicy with per-task budget, allowlist, and rate limits",
    AREA_WALLET: "Agents hold their own keys via ERC-4337 smart accounts; no pooled funds",
    AREA_MCP: "Expose get_balance, send_payment, check_spending, list_transactions",
    AREA_SETTLE: "Negotiate price, check budget, sign, and retry inside the policy boundary",
    AREA_AUDIT: "Record every payment in list_transactions for audit",
}


def _unpinned_package(code: str) -> bool:
    return bool(re.search(r"(?i)(npx|npm|pip|install)", code)) and bool(
        re.search(r"(?i)(x402|agentwallet|agentpay)", code)
    ) and not bool(re.search(r"(?i)(@[0-9]+\.[0-9]+\.[0-9]+|pinned|lockfile|version)", code))


def _agent_set_spending_policy(code: str) -> bool:
    return bool(re.search(r"(?i)(spending.?policy|set_policy|budget|allowlist)", code)) and bool(
        re.search(r"(?i)(agent.?callable|agent.?calls|agent.?set|model.?set|self.?set)", code)
    ) and not bool(re.search(r"(?i)(orchestrator|pre.?task|hook)", code))


def _no_user_confirmation(code: str) -> bool:
    return bool(re.search(r"(?i)(send_payment|sign|submit|pay)", code)) and bool(
        re.search(r"(?i)(payment|transaction)", code)
    ) and not bool(re.search(r"(?i)(confirm|user.?confirm|approve|explicit)", code))


def _custodial_wallet(code: str) -> bool:
    return bool(re.search(r"(?i)(wallet|key|funds|account)", code)) and bool(
        re.search(r"(?i)(custodial|pooled|shared.?key|hot.?wallet)", code)
    ) and not bool(re.search(r"(?i)(non.?custodial|smart.?account|erc.?4337|own.?keys)", code))


def _no_audit_trail(code: str) -> bool:
    return bool(re.search(r"(?i)(payment|transaction|send_payment)", code)) and bool(
        re.search(r"(?i)(settle|sign|pay)", code)
    ) and not bool(re.search(r"(?i)(audit|list_transactions|log|record)", code))


def _wrong_network_default(code: str) -> bool:
    return bool(re.search(r"(?i)(facilitator|mainnet|testnet|base sepolia)", code)) and bool(
        re.search(r"(?i)(mainnet|production|default)", code)
    ) and bool(re.search(r"(?i)(x402\.org|default.?facilitator|testnet.?only)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "unpinned_package": "Payment package version not pinned (supply-chain risk)",
    "agent_set_spending_policy": "Agent can set its own spending policy",
    "no_user_confirmation": "Payment/signing without explicit user confirmation",
    "custodial_wallet": "Custodial or pooled wallet instead of non-custodial",
    "no_audit_trail": "Payments not recorded in an audit trail",
    "wrong_network_default": "Production use of a testnet-only facilitator",
}
_ANTI_CHECKS = {
    "unpinned_package": _unpinned_package,
    "agent_set_spending_policy": _agent_set_spending_policy,
    "no_user_confirmation": _no_user_confirmation,
    "custodial_wallet": _custodial_wallet,
    "no_audit_trail": _no_audit_trail,
    "wrong_network_default": _wrong_network_default,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PATH: ("integration path", "decision tree", "agentwallet", "okx", "upstream"),
        AREA_POLICY: ("spending", "budget", "allowlist", "rate limit", "policy"),
        AREA_WALLET: ("wallet", "non-custodial", "smart account", "erc-4337"),
        AREA_MCP: ("mcp", "get_balance", "send_payment", "check_spending"),
        AREA_SETTLE: ("settle", "402", "negotiate", "sign", "facilitator"),
        AREA_AUDIT: ("audit", "transaction", "list_transactions", "evidence"),
    }
    for area in (AREA_PATH, AREA_POLICY, AREA_WALLET, AREA_MCP, AREA_SETTLE, AREA_AUDIT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PATH


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PATH])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def agent_payment_x402_patterns_integration_path_decision(ok: bool) -> dict:
    """Decide the integration_path decision.

    Grounded in the agent_payment_x402_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"integration_path": bool, "reason": str}``.
    """
    if ok:
        return {"integration_path": True, "reason": "Pick the integration path from the decision tree by network and role"}
    return {"integration_path": False, "reason": "the integration_path idiom is not satisfied"}
def agent_payment_x402_patterns_spending_controls_decision(ok: bool) -> dict:
    """Decide the spending_controls decision.

    Grounded in the agent_payment_x402_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"spending_controls": bool, "reason": str}``.
    """
    if ok:
        return {"spending_controls": True, "reason": "Enforce a SpendingPolicy with per-task budget, allowlist, and rate limits"}
    return {"spending_controls": False, "reason": "the spending_controls idiom is not satisfied"}
def agent_payment_x402_patterns_non_custodial_wallet_decision(ok: bool) -> dict:
    """Decide the non_custodial_wallet decision.

    Grounded in the agent_payment_x402_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"non_custodial_wallet": bool, "reason": str}``.
    """
    if ok:
        return {"non_custodial_wallet": True, "reason": "Agents hold their own keys via ERC-4337 smart accounts; no pooled funds"}
    return {"non_custodial_wallet": False, "reason": "the non_custodial_wallet idiom is not satisfied"}
def agent_payment_x402_patterns_mcp_tools_decision(ok: bool) -> dict:
    """Decide the mcp_tools decision.

    Grounded in the agent_payment_x402_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mcp_tools": bool, "reason": str}``.
    """
    if ok:
        return {"mcp_tools": True, "reason": "Expose get_balance, send_payment, check_spending, list_transactions"}
    return {"mcp_tools": False, "reason": "the mcp_tools idiom is not satisfied"}
def agent_payment_x402_patterns_settlement_flow_decision(ok: bool) -> dict:
    """Decide the settlement_flow decision.

    Grounded in the agent_payment_x402_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"settlement_flow": bool, "reason": str}``.
    """
    if ok:
        return {"settlement_flow": True, "reason": "Negotiate price, check budget, sign, and retry inside the policy boundary"}
    return {"settlement_flow": False, "reason": "the settlement_flow idiom is not satisfied"}
def agent_payment_x402_patterns_audit_trail_decision(ok: bool) -> dict:
    """Decide the audit_trail decision.

    Grounded in the agent_payment_x402_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"audit_trail": bool, "reason": str}``.
    """
    if ok:
        return {"audit_trail": True, "reason": "Record every payment in list_transactions for audit"}
    return {"audit_trail": False, "reason": "the audit_trail idiom is not satisfied"}
def agent_payment_x402_patterns_anti_unpinned_package_decision(clean: bool) -> dict:
    """Decide the agent_payment_x402_patterns anti-unpinned_package decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Payment package version not pinned (supply-chain risk)"}
    return {"clean": False, "reason": "anti-pattern present: Payment package version not pinned (supply-chain risk)"}
def agent_payment_x402_patterns_anti_agent_set_spending_policy_decision(clean: bool) -> dict:
    """Decide the agent_payment_x402_patterns anti-agent_set_spending_policy decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Agent can set its own spending policy"}
    return {"clean": False, "reason": "anti-pattern present: Agent can set its own spending policy"}
def agent_payment_x402_patterns_anti_no_user_confirmation_decision(clean: bool) -> dict:
    """Decide the agent_payment_x402_patterns anti-no_user_confirmation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Payment/signing without explicit user confirmation"}
    return {"clean": False, "reason": "anti-pattern present: Payment/signing without explicit user confirmation"}
def agent_payment_x402_patterns_anti_custodial_wallet_decision(clean: bool) -> dict:
    """Decide the agent_payment_x402_patterns anti-custodial_wallet decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Custodial or pooled wallet instead of non-custodial"}
    return {"clean": False, "reason": "anti-pattern present: Custodial or pooled wallet instead of non-custodial"}
def agent_payment_x402_patterns_anti_no_audit_trail_decision(clean: bool) -> dict:
    """Decide the agent_payment_x402_patterns anti-no_audit_trail decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Payments not recorded in an audit trail"}
    return {"clean": False, "reason": "anti-pattern present: Payments not recorded in an audit trail"}
def agent_payment_x402_patterns_anti_wrong_network_default_decision(clean: bool) -> dict:
    """Decide the agent_payment_x402_patterns anti-wrong_network_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Production use of a testnet-only facilitator"}
    return {"clean": False, "reason": "anti-pattern present: Production use of a testnet-only facilitator"}


@dataclass(frozen=True)
class AgentPaymentX402Review:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agent_payment_x402_code(code: str) -> AgentPaymentX402Review:
    area = classify_pattern_area(code)
    return AgentPaymentX402Review(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AgentPaymentX402Review) -> str:
    lines = ["# Agent Payment x402 Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
