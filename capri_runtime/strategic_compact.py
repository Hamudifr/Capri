"""Strategic context-compaction decision core (S358).

Deterministic, stdlib-only model of ECC's strategic-compact skill: suggests
manual context compaction at logical task boundaries rather than relying on
arbitrary auto-compaction. The skill's hook combines two signals - context size
(primary) and tool-call count (secondary) - and a phase-transition decision
table. The adoptable deterministic core is the **decision engine**:

* ``resolve_window`` resolves the effective context window from an explicit
  override, a `[1m]` model marker, a known large-window family, observed tokens,
  or the inferred 200k default (the skill's documented precedence);
* ``context_threshold`` computes the window-scaled compaction threshold (160k
  on 200k, 250k on 1M) with the 80%-of-budget cap;
* ``context_signal`` fires when the true context size reaches the threshold and
  re-fires every ``COMPACT_CONTEXT_INTERVAL`` tokens of growth;
* ``tool_count_signal`` fires at the first tool-call threshold and every
  interval after;
* ``phase_decision`` applies the phase-transition decision table (compact /
  maybe / no);
* ``suggest_compact`` combines the signals and the phase decision into the
  final recommendation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

__all__ = [
    "resolve_window",
    "context_threshold",
    "ContextSignal",
    "context_signal",
    "tool_count_signal",
    "PHASE_DECISIONS",
    "phase_decision",
    "CompactDecision",
    "suggest_compact",
]

DEFAULT_WINDOW = 200_000
LARGE_WINDOW = 1_000_000
DEFAULT_TOOL_THRESHOLD = 50
DEFAULT_TOOL_INTERVAL = 25
DEFAULT_CONTEXT_INTERVAL = 60_000
# Window-scaled thresholds: fraction of the window at which to first suggest.
_THRESHOLD_FRACTION_200K = 0.80  # 160k / 200k
_THRESHOLD_FRACTION_1M = 0.25  # 250k / 1M


# Phase-transition decision table from the skill.
PHASE_DECISIONS = {
    "research_to_planning": "compact",
    "planning_to_implementation": "compact",
    "implementation_to_testing": "maybe",
    "debugging_to_next_feature": "compact",
    "mid_implementation": "no",
    "after_failed_approach": "compact",
}


def resolve_window(
    explicit_window: Optional[int] = None,
    model_id: str = "",
    observed_tokens: int = 0,
    native_budget: Optional[int] = None,
) -> int:
    """Resolve the effective context window (tokens).

    Precedence (from the skill): explicit `ECC_CONTEXT_WINDOW_TOKENS` override,
    then a `[1m]` model marker, then a known large-window family, then observed
    tokens above 200k, then the native auto-compact fallback, then the 200k
    default.
    """
    if explicit_window and explicit_window > 0:
        return explicit_window

    if "[1m]" in model_id or "1m" in model_id.lower():
        return LARGE_WINDOW

    # Known large-window model family heuristic (e.g. "400k Opus", "1M").
    m = re.search(r"(\d+(?:\.\d+)?)\s*([km])", model_id.lower())
    if m:
        num = float(m.group(1))
        unit = m.group(2)
        value = num * 1000 if unit == "k" else num * 1_000_000
        if value >= 200_000:
            return int(value)

    if observed_tokens > DEFAULT_WINDOW:
        return observed_tokens

    if native_budget and native_budget > 0:
        return native_budget

    return DEFAULT_WINDOW


def context_threshold(
    window: int,
    native_budget: Optional[int] = None,
    explicit_threshold: Optional[int] = None,
) -> int:
    """Compute the context-size compaction threshold.

    Window-scaled default (160k on 200k, 250k on 1M), capped at 80% of a valid
    native compaction budget when earlier. An explicit positive threshold
    overrides the cap; ``0`` disables the context signal (returned as 0).
    """
    if explicit_threshold is not None:
        return explicit_threshold

    if window >= LARGE_WINDOW:
        default = int(LARGE_WINDOW * _THRESHOLD_FRACTION_1M)  # 250k
    else:
        default = int(DEFAULT_WINDOW * _THRESHOLD_FRACTION_200K)  # 160k

    if native_budget and native_budget > 0:
        cap = int(native_budget * 0.80)
        if cap < default:
            default = cap

    return default


@dataclass(frozen=True)
class ContextSignal:
    """Whether the context-size signal fires for a turn."""

    fires: bool
    context_tokens: int
    threshold: int
    reminder: bool = False  # a re-reminder after further growth


def context_signal(
    context_tokens: int,
    window: int,
    threshold: int,
    interval: int = DEFAULT_CONTEXT_INTERVAL,
    last_suggested: int = 0,
) -> ContextSignal:
    """Fire the context-size signal at the threshold and re-fire every interval.

    Fires once when ``context_tokens`` reaches the threshold, then again every
    ``interval`` tokens of growth beyond the last suggestion. A threshold of 0
    disables the signal.
    """
    if threshold <= 0:
        return ContextSignal(fires=False, context_tokens=context_tokens, threshold=threshold)

    if last_suggested <= 0:
        fires = context_tokens >= threshold
        return ContextSignal(
            fires=fires,
            context_tokens=context_tokens,
            threshold=threshold,
            reminder=fires and context_tokens > threshold,
        )

    next_reminder = last_suggested + interval
    fires = context_tokens >= next_reminder
    return ContextSignal(
        fires=fires,
        context_tokens=context_tokens,
        threshold=threshold,
        reminder=fires,
    )


def tool_count_signal(
    tool_calls: int,
    threshold: int = DEFAULT_TOOL_THRESHOLD,
    interval: int = DEFAULT_TOOL_INTERVAL,
    last_suggested: int = 0,
) -> bool:
    """Fire the tool-count signal at the threshold and every interval after."""
    if last_suggested <= 0:
        return tool_calls >= threshold
    return tool_calls >= last_suggested + interval


def phase_decision(phase_transition: str) -> str:
    """Apply the phase-transition decision table (compact / maybe / no)."""
    return PHASE_DECISIONS.get(phase_transition, "no")


@dataclass(frozen=True)
class CompactDecision:
    """The combined compaction recommendation."""

    suggest: bool
    reason: str
    context_fires: bool
    tool_fires: bool
    phase: str


def suggest_compact(
    context_tokens: int = 0,
    tool_calls: int = 0,
    phase_transition: str = "",
    window: Optional[int] = None,
    native_budget: Optional[int] = None,
    explicit_threshold: Optional[int] = None,
    model_id: str = "",
    tool_threshold: int = DEFAULT_TOOL_THRESHOLD,
    tool_interval: int = DEFAULT_TOOL_INTERVAL,
    context_interval: int = DEFAULT_CONTEXT_INTERVAL,
    last_suggested_context: int = 0,
    last_suggested_tools: int = 0,
) -> CompactDecision:
    """Combine the two signals and the phase decision into a recommendation.

    Suggests compaction when the context-size signal fires, OR the tool-count
    signal fires, OR the phase decision is 'compact'. The reason records which
    signal(s) drove the decision. A 'maybe' phase alone does not trigger.
    """
    resolved_window = resolve_window(
        explicit_window=window, model_id=model_id,
        observed_tokens=context_tokens, native_budget=native_budget,
    )
    threshold = context_threshold(resolved_window, native_budget, explicit_threshold)

    ctx = context_signal(
        context_tokens, resolved_window, threshold,
        interval=context_interval, last_suggested=last_suggested_context,
    )
    tools = tool_count_signal(
        tool_calls, threshold=tool_threshold, interval=tool_interval,
        last_suggested=last_suggested_tools,
    )
    phase = phase_decision(phase_transition)

    reasons = []
    if ctx.fires:
        reasons.append("context_size")
    if tools:
        reasons.append("tool_count")
    if phase == "compact":
        reasons.append("phase_transition")

    suggest = bool(reasons)
    reason = "+".join(reasons) if reasons else "none"
    return CompactDecision(
        suggest=suggest,
        reason=reason,
        context_fires=ctx.fires,
        tool_fires=tools,
        phase=phase,
    )
