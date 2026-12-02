"""EVM token decimals core (S373).

Deterministic, stdlib-only model of ECC's evm-token-decimals skill: prevent
silent decimal-mismatch bugs across EVM chains. The skill ships runtime
decimal-lookup, chain-aware caching, bridged-token precision drift, and safe
normalization guidance; the adoptable deterministic core is the **decimal-safe
math and normalization machinery**:

* ``WAD_DECIMALS`` / ``DEFAULT_DECIMALS`` -> the 18-decimal WAD convention and
  the defensive fallback when ``decimals()`` reverts;
* ``normalize_to_wad(amount, decimals)`` -> scale any token amount to 18-decimal
  WAD (exact integer math via ``int``), the core Solidity normalization rule;
* ``scale_amount(amount, from_decimals, to_decimals)`` -> convert an amount
  between two decimal precisions;
* ``human_amount(raw, decimals)`` -> exact ``Decimal`` human-readable value
  (never float);
* ``wad_to_amount(wad, decimals)`` -> inverse of ``normalize_to_wad``;
* ``TokenDecimalsPlan`` / ``plan_decimals(decimals, fallback)`` -> the
  deterministic lookup decision (use runtime decimals vs fallback);
* ``format_amount`` -> render an amount for dashboards/bots.

Exact integer/Decimal math (no float), matching the skill's rules.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

__all__ = [
    "WAD_DECIMALS",
    "DEFAULT_DECIMALS",
    "normalize_to_wad",
    "wad_to_amount",
    "scale_amount",
    "human_amount",
    "TokenDecimalsPlan",
    "plan_decimals",
    "format_amount",
]

WAD_DECIMALS = 18
DEFAULT_DECIMALS = 18


def _factor(decimals: int) -> int:
    """Return 10 ** decimals as an exact int (decimals must be >= 0)."""
    if decimals < 0:
        raise ValueError(f"decimals must be >= 0, got {decimals}")
    return 10 ** decimals


def normalize_to_wad(amount: int, decimals: int) -> int:
    """Scale an integer ``amount`` with ``decimals`` precision up to WAD (18).

    Exact integer math: ``amount * 10**(18 - d)`` when d < 18, ``amount``
    when d == 18, ``amount // 10**(d - 18)`` when d > 18.
    """
    d = decimals
    if d == WAD_DECIMALS:
        return amount
    if d < WAD_DECIMALS:
        return amount * _factor(WAD_DECIMALS - d)
    return amount // _factor(d - WAD_DECIMALS)


def wad_to_amount(wad: int, decimals: int) -> int:
    """Inverse of ``normalize_to_wad``: scale a WAD amount down to ``decimals``."""
    d = decimals
    if d == WAD_DECIMALS:
        return wad
    if d < WAD_DECIMALS:
        return wad // _factor(WAD_DECIMALS - d)
    return wad * _factor(d - WAD_DECIMALS)


def scale_amount(amount: int, from_decimals: int, to_decimals: int) -> int:
    """Convert ``amount`` from one decimal precision to another (exact)."""
    if from_decimals == to_decimals:
        return amount
    if from_decimals < to_decimals:
        return amount * _factor(to_decimals - from_decimals)
    return amount // _factor(from_decimals - to_decimals)


def human_amount(raw: int, decimals: int) -> Decimal:
    """Exact ``Decimal`` human-readable value of a raw integer amount."""
    return Decimal(raw) / Decimal(_factor(decimals))


@dataclass(frozen=True, slots=True)
class TokenDecimalsPlan:
    """The deterministic decimals-lookup decision."""

    decimals: int
    used_fallback: bool
    reason: str


def plan_decimals(
    decimals: Optional[int], fallback: int = DEFAULT_DECIMALS
) -> TokenDecimalsPlan:
    """Decide the effective decimals: use the runtime value when present,
    otherwise the defensive fallback (with a visible reason)."""
    if decimals is None:
        return TokenDecimalsPlan(
            decimals=fallback,
            used_fallback=True,
            reason="decimals() reverted or unavailable; defaulted to fallback",
        )
    return TokenDecimalsPlan(
        decimals=decimals, used_fallback=False, reason="runtime decimals()"
    )


def format_amount(raw: int, decimals: int, places: Optional[int] = None) -> str:
    """Render an exact human-readable amount string (no float)."""
    value = human_amount(raw, decimals)
    if places is None:
        # Strip trailing zeros for a clean display, keep at least 1 decimal.
        text = format(value.normalize(), "f")
        return text
    return format(value.quantize(Decimal(1).scaleb(-places)), "f")
