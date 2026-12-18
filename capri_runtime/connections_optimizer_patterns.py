"""Connections Optimizer patterns core (S668).

Deterministic, stdlib-only model of ECC's `connections-optimizer` skill: reorganizing a social network with review-first pruning, add/follow recommendations, and channel-appropriate warm outreach The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (blind_auto_prune, followers_pruned, auto_send_outreach, follower_count_over_signal, one_way_penalty_ignored, channel_forced);
* ``ConnectionsOptimizerReview`` / ``review_connections_optimizer_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_INPUT", "AREA_INVENTORY", "AREA_PRUNE", "AREA_KEEP", "AREA_EXPAND", "AREA_CHANNEL",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ConnectionsOptimizerReview", "review_connections_optimizer_code", "format_review",
"connections_optimizer_patterns_capture_constraints_decision", "connections_optimizer_patterns_pull_inventory_decision", "connections_optimizer_patterns_score_prune_decision", "connections_optimizer_patterns_score_keep_decision", "connections_optimizer_patterns_rank_expand_decision", "connections_optimizer_patterns_match_channel_decision", "connections_optimizer_patterns_anti_blind_auto_prune_decision", "connections_optimizer_patterns_anti_followers_pruned_decision", "connections_optimizer_patterns_anti_auto_send_outreach_decision", "connections_optimizer_patterns_anti_follower_count_over_signal_decision", "connections_optimizer_patterns_anti_one_way_penalty_ignored_decision", "connections_optimizer_patterns_anti_channel_forced_decision", ]

AREA_INPUT = "capture_constraints"
AREA_INVENTORY = "pull_inventory"
AREA_PRUNE = "score_prune"
AREA_KEEP = "score_keep"
AREA_EXPAND = "rank_expand"
AREA_CHANNEL = "match_channel"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INPUT: 'Capture constraints: capture priorities and do-not-touch constraints',
    AREA_INVENTORY: 'Pull inventory: pull the current following and connection inventory',
    AREA_PRUNE: 'Score prune: score prune candidates with explicit reasons',
    AREA_KEEP: 'Score keep: score keep candidates with explicit reasons',
    AREA_EXPAND: 'Rank expand: rank expansion candidates with warm paths',
    AREA_CHANNEL: 'Match channel: match the right channel for each outreach draft',
}

IDIOMS: Dict[str, str] = {
    AREA_INPUT: 'Capture priorities and do-not-touch constraints first',
    AREA_INVENTORY: 'Pull the full following and connection inventory',
    AREA_PRUNE: 'Score prune candidates with explicit reasons',
    AREA_KEEP: 'Score keep candidates with explicit reasons',
    AREA_EXPAND: 'Rank expansion candidates by warm paths',
    AREA_CHANNEL: 'Match the channel to the warmth and context',
}

ANTI_PATTERNS: Dict[str, str] = {
    'blind_auto_prune': 'Prune connections automatically without review',
    'followers_pruned': 'Prune followers instead of only accounts the user follows',
    'auto_send_outreach': 'Auto-send drafts without explicit user action',
    'follower_count_over_signal': 'Drive decisions by raw follower count over signal quality',
    'one_way_penalty_ignored': 'Penalize one-way follows equally with mutuals',
    'channel_forced': 'Force a DM when email or no outreach is the right move',
}

def _check_blind_auto_prune(code: str) -> bool:
    if not re.search(r"connections\ pruned\ automatically\ without\ review", code, re.IGNORECASE):
        return False
    return not re.search(r"\bpruning\ gated\ on\ review\ before\ any\ apply\ step\b", code, re.IGNORECASE)

def _check_followers_pruned(code: str) -> bool:
    if not re.search(r"followers\ pruned\ instead\ of\ only\ accounts\ the\ user\ follows", code, re.IGNORECASE):
        return False
    return not re.search(r"\bonly\ followed\ accounts\ considered\ for\ pruning\b", code, re.IGNORECASE)

def _check_auto_send_outreach(code: str) -> bool:
    if not re.search(r"drafts\ auto\-sent\ without\ explicit\ user\ action", code, re.IGNORECASE):
        return False
    return not re.search(r"\boutreach\ drafted\ and\ never\ auto\-sent\b", code, re.IGNORECASE)

def _check_follower_count_over_signal(code: str) -> bool:
    if not re.search(r"decisions\ driven\ by\ raw\ follower\ count\ over\ signal\ quality", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdecisions\ driven\ by\ engagement\ and\ bridge\ value\ signals\b", code, re.IGNORECASE)

def _check_one_way_penalty_ignored(code: str) -> bool:
    if not re.search(r"one\-way\ follows\ penalized\ equally\ with\ mutuals", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmutuals\ and\ warm\ bridges\ penalized\ less\ than\ one\-way\ follows\b", code, re.IGNORECASE)

def _check_channel_forced(code: str) -> bool:
    if not re.search(r"a\ dm\ forced\ when\ email\ or\ no\ outreach\ is\ the\ right\ move", code, re.IGNORECASE):
        return False
    return not re.search(r"\bchannel\ chosen\ by\ warmth\ and\ context\ depth\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'blind_auto_prune': _check_blind_auto_prune,
    'followers_pruned': _check_followers_pruned,
    'auto_send_outreach': _check_auto_send_outreach,
    'follower_count_over_signal': _check_follower_count_over_signal,
    'one_way_penalty_ignored': _check_one_way_penalty_ignored,
    'channel_forced': _check_channel_forced
}

_CLASSIFY_SIGNALS = {
    AREA_INPUT: ['priorities and', 'do-not-touch'],
    AREA_INVENTORY: ['following and connection', 'full following'],
    AREA_PRUNE: ['prune candidates', 'score prune'],
    AREA_KEEP: ['keep candidates', 'score keep'],
    AREA_EXPAND: ['warm paths', 'expansion candidates'],
    AREA_CHANNEL: ['channel to the warmth', 'warmth and context'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_INPUT, AREA_INVENTORY, AREA_PRUNE, AREA_KEEP, AREA_EXPAND, AREA_CHANNEL):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_INPUT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INPUT])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def connections_optimizer_patterns_capture_constraints_decision(ok: bool) -> dict:
    """Decide the capture_constraints decision.

    Grounded in the connections_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"capture_constraints": bool, "reason": str}``.
    """
    if ok:
        return {"capture_constraints": True, "reason": "Capture priorities and do-not-touch constraints first"}
    return {"capture_constraints": False, "reason": "the capture_constraints idiom is not satisfied"}
def connections_optimizer_patterns_pull_inventory_decision(ok: bool) -> dict:
    """Decide the pull_inventory decision.

    Grounded in the connections_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pull_inventory": bool, "reason": str}``.
    """
    if ok:
        return {"pull_inventory": True, "reason": "Pull the full following and connection inventory"}
    return {"pull_inventory": False, "reason": "the pull_inventory idiom is not satisfied"}
def connections_optimizer_patterns_score_prune_decision(ok: bool) -> dict:
    """Decide the score_prune decision.

    Grounded in the connections_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"score_prune": bool, "reason": str}``.
    """
    if ok:
        return {"score_prune": True, "reason": "Score prune candidates with explicit reasons"}
    return {"score_prune": False, "reason": "the score_prune idiom is not satisfied"}
def connections_optimizer_patterns_score_keep_decision(ok: bool) -> dict:
    """Decide the score_keep decision.

    Grounded in the connections_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"score_keep": bool, "reason": str}``.
    """
    if ok:
        return {"score_keep": True, "reason": "Score keep candidates with explicit reasons"}
    return {"score_keep": False, "reason": "the score_keep idiom is not satisfied"}
def connections_optimizer_patterns_rank_expand_decision(ok: bool) -> dict:
    """Decide the rank_expand decision.

    Grounded in the connections_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rank_expand": bool, "reason": str}``.
    """
    if ok:
        return {"rank_expand": True, "reason": "Rank expansion candidates by warm paths"}
    return {"rank_expand": False, "reason": "the rank_expand idiom is not satisfied"}
def connections_optimizer_patterns_match_channel_decision(ok: bool) -> dict:
    """Decide the match_channel decision.

    Grounded in the connections_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"match_channel": bool, "reason": str}``.
    """
    if ok:
        return {"match_channel": True, "reason": "Match the channel to the warmth and context"}
    return {"match_channel": False, "reason": "the match_channel idiom is not satisfied"}
def connections_optimizer_patterns_anti_blind_auto_prune_decision(clean: bool) -> dict:
    """Decide the connections_optimizer_patterns anti-blind_auto_prune decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Prune connections automatically without review"}
    return {"clean": False, "reason": "anti-pattern present: Prune connections automatically without review"}
def connections_optimizer_patterns_anti_followers_pruned_decision(clean: bool) -> dict:
    """Decide the connections_optimizer_patterns anti-followers_pruned decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Prune followers instead of only accounts the user follows"}
    return {"clean": False, "reason": "anti-pattern present: Prune followers instead of only accounts the user follows"}
def connections_optimizer_patterns_anti_auto_send_outreach_decision(clean: bool) -> dict:
    """Decide the connections_optimizer_patterns anti-auto_send_outreach decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Auto-send drafts without explicit user action"}
    return {"clean": False, "reason": "anti-pattern present: Auto-send drafts without explicit user action"}
def connections_optimizer_patterns_anti_follower_count_over_signal_decision(clean: bool) -> dict:
    """Decide the connections_optimizer_patterns anti-follower_count_over_signal decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Drive decisions by raw follower count over signal quality"}
    return {"clean": False, "reason": "anti-pattern present: Drive decisions by raw follower count over signal quality"}
def connections_optimizer_patterns_anti_one_way_penalty_ignored_decision(clean: bool) -> dict:
    """Decide the connections_optimizer_patterns anti-one_way_penalty_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Penalize one-way follows equally with mutuals"}
    return {"clean": False, "reason": "anti-pattern present: Penalize one-way follows equally with mutuals"}
def connections_optimizer_patterns_anti_channel_forced_decision(clean: bool) -> dict:
    """Decide the connections_optimizer_patterns anti-channel_forced decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Force a DM when email or no outreach is the right move"}
    return {"clean": False, "reason": "anti-pattern present: Force a DM when email or no outreach is the right move"}


@dataclass(frozen=True)
class ConnectionsOptimizerReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_connections_optimizer_code(code: str) -> ConnectionsOptimizerReview:
    area = classify_pattern_area(code)
    return ConnectionsOptimizerReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ConnectionsOptimizerReview) -> str:
    lines = ["# Connections Optimizer Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
