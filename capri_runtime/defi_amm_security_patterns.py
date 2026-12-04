"""DeFi AMM security patterns core (S583).

Deterministic, stdlib-only model of ECC's `defi-amm-security` skill:
a security checklist for Solidity AMM contracts, liquidity pools, and
swap flows — reentrancy, CEI ordering, donation or inflation attacks,
oracle manipulation, slippage, admin controls, and integer math. The
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> security area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (CEI violation, raw balanceOf math, spot oracle, no
  slippage guard, naive reserve math, uncontrolled admin);
* ``DefiAmmSecurityReview`` / ``review_defi_amm_security_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_REENTRANCY", "AREA_DONATION", "AREA_ORACLE", "AREA_SLIPPAGE",
    "AREA_RESERVE_MATH", "AREA_ADMIN",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DefiAmmSecurityReview", "review_defi_amm_security_code", "format_review",
"defi_amm_security_patterns_reentrancy_decision", "defi_amm_security_patterns_donation_inflation_decision", "defi_amm_security_patterns_oracle_manipulation_decision", "defi_amm_security_patterns_slippage_protection_decision", "defi_amm_security_patterns_reserve_math_decision", "defi_amm_security_patterns_admin_controls_decision", "defi_amm_security_patterns_anti_cei_violation_decision", "defi_amm_security_patterns_anti_raw_balanceof_math_decision", "defi_amm_security_patterns_anti_spot_oracle_decision", "defi_amm_security_patterns_anti_no_slippage_guard_decision", "defi_amm_security_patterns_anti_naive_reserve_math_decision", "defi_amm_security_patterns_anti_uncontrolled_admin_decision", ]

AREA_REENTRANCY = "reentrancy"
AREA_DONATION = "donation_inflation"
AREA_ORACLE = "oracle_manipulation"
AREA_SLIPPAGE = "slippage_protection"
AREA_RESERVE_MATH = "reserve_math"
AREA_ADMIN = "admin_controls"

PATTERN_AREAS: Dict[str, str] = {
    AREA_REENTRANCY: "Reentrancy: CEI ordering, nonReentrant guards, and state updates before external calls",
    AREA_DONATION: "Donation and inflation: internal asset accounting instead of raw balanceOf share math",
    AREA_ORACLE: "Oracle manipulation: TWAP or manipulation-resistant price sources instead of spot reads",
    AREA_SLIPPAGE: "Slippage protection: caller-provided amountOutMin and deadline on every swap",
    AREA_RESERVE_MATH: "Reserve math: overflow-safe primitives like mulDiv for large reserve calculations",
    AREA_ADMIN: "Admin controls: access-controlled setters, Ownable2Step, and tested emergency pause",
}

IDIOMS: Dict[str, str] = {
    AREA_REENTRANCY: "Update state before the external call and guard entrypoints with nonReentrant",
    AREA_DONATION: "Track internal total assets and measure actual tokens received",
    AREA_ORACLE: "Read prices from a TWAP or manipulation-resistant source",
    AREA_SLIPPAGE: "Require amountOutMin and a deadline on every swap path",
    AREA_RESERVE_MATH: "Use mulDiv or another safe primitive for overflow-sensitive reserve math",
    AREA_ADMIN: "Gate every privileged path and use tested two-step ownership transfer",
}


def _cei_violation(code: str) -> bool:
    return bool(re.search(r"(?i)(transfer|withdraw|deposit|reentr)", code)) and bool(
        re.search(r"(?i)(transfer.*before.*state.*update|cei.*violated|state.*updated.*after.*transfer)", code)
    ) and not bool(re.search(r"(?i)(cei.*respected|state.*updated.*before.*transfer|nonreentrant.*applied)", code))


def _raw_balanceof_math(code: str) -> bool:
    return bool(re.search(r"(?i)(balanceof|shares|deposit|total)", code)) and bool(
        re.search(r"(?i)(share.*math.*from.*raw.*balanceof|balanceof.*used.*directly.*for.*shares)", code)
    ) and not bool(re.search(r"(?i)(internal.*total.*assets|actual.*tokens.*received.*measured)", code))


def _spot_oracle(code: str) -> bool:
    return bool(re.search(r"(?i)(oracle|price|spot|twap)", code)) and bool(
        re.search(r"(?i)(spot.*price.*used|oracle.*spot.*read|no.*twap.*used)", code)
    ) and not bool(re.search(r"(?i)(twap.*used|manipulation.*resistant.*source)", code))


def _no_slippage_guard(code: str) -> bool:
    return bool(re.search(r"(?i)(swap|slippage|deadline|min)", code)) and bool(
        re.search(r"(?i)(swap.*without.*amountoutmin|no.*slippage.*guard|swap.*no.*deadline)", code)
    ) and not bool(re.search(r"(?i)(amountoutmin.*required|deadline.*enforced)", code))


def _naive_reserve_math(code: str) -> bool:
    return bool(re.search(r"(?i)(reserve|math|muldiv|overflow)", code)) and bool(
        re.search(r"(?i)(naive.*a.*b.*over.*c|overflow.*prone.*math|raw.*a.*b.*over.*c)", code)
    ) and not bool(re.search(r"(?i)(muldiv.*used|safe.*math.*primitive)", code))


def _uncontrolled_admin(code: str) -> bool:
    return bool(re.search(r"(?i)(admin|owner|setfee|pause|onlyowner)", code)) and bool(
        re.search(r"(?i)(admin.*function.*uncontrolled|privileged.*path.*ungated|admin.*without.*access.*control)", code)
    ) and not bool(re.search(r"(?i)(onlyowner.*applied|access.*controlled|ownable2step.*used)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "cei_violation": "Transferring tokens before updating state, violating check-effects-interactions ordering",
    "raw_balanceof_math": "Computing share math directly from raw balanceOf, enabling donation and inflation attacks",
    "spot_oracle": "Reading spot prices without TWAP or another manipulation-resistant source",
    "no_slippage_guard": "Executing swaps without caller-provided amountOutMin and a deadline",
    "naive_reserve_math": "Using naive a * b / c reserve math where overflow-safe primitives are required",
    "uncontrolled_admin": "Exposing admin setters or privileged paths without access control",
}

_ANTI_CHECKS = {
    "cei_violation": _cei_violation,
    "raw_balanceof_math": _raw_balanceof_math,
    "spot_oracle": _spot_oracle,
    "no_slippage_guard": _no_slippage_guard,
    "naive_reserve_math": _naive_reserve_math,
    "uncontrolled_admin": _uncontrolled_admin,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_REENTRANCY: ("reentrancy", "cei", "nonreentrant", "guard", "check-effects"),
        AREA_DONATION: ("donation", "inflation", "balanceof", "shares", "total assets"),
        AREA_ORACLE: ("oracle", "price", "twap", "manipulation"),
        AREA_SLIPPAGE: ("slippage", "amountoutmin", "deadline", "swap"),
        AREA_RESERVE_MATH: ("reserve", "math", "muldiv", "overflow"),
        AREA_ADMIN: ("admin", "owner", "onlyowner", "pause", "access control"),
    }
    for area in (AREA_REENTRANCY, AREA_DONATION, AREA_ORACLE,
                 AREA_SLIPPAGE, AREA_RESERVE_MATH, AREA_ADMIN):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_REENTRANCY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_REENTRANCY])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def defi_amm_security_patterns_reentrancy_decision(ok: bool) -> dict:
    """Decide the reentrancy decision.

    Grounded in the defi_amm_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reentrancy": bool, "reason": str}``.
    """
    if ok:
        return {"reentrancy": True, "reason": "Update state before the external call and guard entrypoints with nonReentrant"}
    return {"reentrancy": False, "reason": "the reentrancy idiom is not satisfied"}
def defi_amm_security_patterns_donation_inflation_decision(ok: bool) -> dict:
    """Decide the donation_inflation decision.

    Grounded in the defi_amm_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"donation_inflation": bool, "reason": str}``.
    """
    if ok:
        return {"donation_inflation": True, "reason": "Track internal total assets and measure actual tokens received"}
    return {"donation_inflation": False, "reason": "the donation_inflation idiom is not satisfied"}
def defi_amm_security_patterns_oracle_manipulation_decision(ok: bool) -> dict:
    """Decide the oracle_manipulation decision.

    Grounded in the defi_amm_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"oracle_manipulation": bool, "reason": str}``.
    """
    if ok:
        return {"oracle_manipulation": True, "reason": "Read prices from a TWAP or manipulation-resistant source"}
    return {"oracle_manipulation": False, "reason": "the oracle_manipulation idiom is not satisfied"}
def defi_amm_security_patterns_slippage_protection_decision(ok: bool) -> dict:
    """Decide the slippage_protection decision.

    Grounded in the defi_amm_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"slippage_protection": bool, "reason": str}``.
    """
    if ok:
        return {"slippage_protection": True, "reason": "Require amountOutMin and a deadline on every swap path"}
    return {"slippage_protection": False, "reason": "the slippage_protection idiom is not satisfied"}
def defi_amm_security_patterns_reserve_math_decision(ok: bool) -> dict:
    """Decide the reserve_math decision.

    Grounded in the defi_amm_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reserve_math": bool, "reason": str}``.
    """
    if ok:
        return {"reserve_math": True, "reason": "Use mulDiv or another safe primitive for overflow-sensitive reserve math"}
    return {"reserve_math": False, "reason": "the reserve_math idiom is not satisfied"}
def defi_amm_security_patterns_admin_controls_decision(ok: bool) -> dict:
    """Decide the admin_controls decision.

    Grounded in the defi_amm_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"admin_controls": bool, "reason": str}``.
    """
    if ok:
        return {"admin_controls": True, "reason": "Gate every privileged path and use tested two-step ownership transfer"}
    return {"admin_controls": False, "reason": "the admin_controls idiom is not satisfied"}
def defi_amm_security_patterns_anti_cei_violation_decision(clean: bool) -> dict:
    """Decide the defi_amm_security_patterns anti-cei_violation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Transferring tokens before updating state, violating check-effects-interactions ordering"}
    return {"clean": False, "reason": "anti-pattern present: Transferring tokens before updating state, violating check-effects-interactions ordering"}
def defi_amm_security_patterns_anti_raw_balanceof_math_decision(clean: bool) -> dict:
    """Decide the defi_amm_security_patterns anti-raw_balanceof_math decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Computing share math directly from raw balanceOf, enabling donation and inflation attacks"}
    return {"clean": False, "reason": "anti-pattern present: Computing share math directly from raw balanceOf, enabling donation and inflation attacks"}
def defi_amm_security_patterns_anti_spot_oracle_decision(clean: bool) -> dict:
    """Decide the defi_amm_security_patterns anti-spot_oracle decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Reading spot prices without TWAP or another manipulation-resistant source"}
    return {"clean": False, "reason": "anti-pattern present: Reading spot prices without TWAP or another manipulation-resistant source"}
def defi_amm_security_patterns_anti_no_slippage_guard_decision(clean: bool) -> dict:
    """Decide the defi_amm_security_patterns anti-no_slippage_guard decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Executing swaps without caller-provided amountOutMin and a deadline"}
    return {"clean": False, "reason": "anti-pattern present: Executing swaps without caller-provided amountOutMin and a deadline"}
def defi_amm_security_patterns_anti_naive_reserve_math_decision(clean: bool) -> dict:
    """Decide the defi_amm_security_patterns anti-naive_reserve_math decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using naive a * b / c reserve math where overflow-safe primitives are required"}
    return {"clean": False, "reason": "anti-pattern present: Using naive a * b / c reserve math where overflow-safe primitives are required"}
def defi_amm_security_patterns_anti_uncontrolled_admin_decision(clean: bool) -> dict:
    """Decide the defi_amm_security_patterns anti-uncontrolled_admin decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Exposing admin setters or privileged paths without access control"}
    return {"clean": False, "reason": "anti-pattern present: Exposing admin setters or privileged paths without access control"}


@dataclass(frozen=True)
class DefiAmmSecurityReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_defi_amm_security_code(code: str) -> DefiAmmSecurityReview:
    area = classify_pattern_area(code)
    return DefiAmmSecurityReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: DefiAmmSecurityReview) -> str:
    lines = [
        "# DeFi AMM Security Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
