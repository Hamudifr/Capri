"""Connections optimizer scorer - the signal scoring model, made deterministic.

ECC's ``connections-optimizer`` skill reorganizes a social graph with
review-first pruning: it scores each connection with **positive signals**
(reciprocity, recent activity, priority alignment, bridge value, role
relevance, engagement, responsiveness) and **negative signals** (disappeared
account, stale one-way follow, off-priority topic, low-value noise, repeated
non-response, no follow-back), then classifies each connection into a
**prune**, **review**, or **keep** queue. The classification is **gated by a
mode** - ``light-pass``, ``default``, or ``aggressive`` - which adjusts the
prune/keep thresholds so pruning is more or less aggressive. Its buildable
core is that **scoring model**: a deterministic net score from the signals,
classified against mode-specific thresholds, producing a ranked review pack.

This module turns that model into a deterministic, count-backed scorer.
`ConnectionSignals` captures a connection's signal values. `score_connection`
computes a net score from weighted positive and negative signals (mutuals are
penalized less than one-way follows) and classifies it against the mode's
thresholds. `optimize` scores a batch of connections and returns a
`ReviewPack` with the prune, review, and keep queues, each entry carrying its
net score and the reason.

The point is that "who should I prune, review, or keep?" becomes a computed,
checkable answer against explicit signals and mode thresholds - not a manual
review of the graph. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class ConnectionsOptimizerError(ValueError):
    """Connections-optimizer input violates the bounded contract."""


class OptimizeMode:
    """The mode-gated prune/keep threshold sets."""

    LIGHT_PASS = "light_pass"
    DEFAULT = "default"
    AGGRESSIVE = "aggressive"

    ALL = frozenset((LIGHT_PASS, DEFAULT, AGGRESSIVE))

    #: (prune_threshold, keep_threshold): prune if net < prune_threshold,
    #: keep if net >= keep_threshold, otherwise review.
    THRESHOLDS = {
        LIGHT_PASS: (-2.0, 1.0),
        DEFAULT: (0.0, 1.0),
        AGGRESSIVE: (0.5, 1.5),
    }


class ConnectionClass:
    """The classification a connection lands in."""

    PRUNE = "prune"
    REVIEW = "review"
    KEEP = "keep"

    ALL = frozenset((PRUNE, REVIEW, KEEP))


#: Positive signal weights.
_POSITIVE_WEIGHTS = {
    "reciprocity": 1.0,
    "recent_activity": 0.8,
    "priority_alignment": 1.0,
    "bridge_value": 1.0,
    "engagement": 0.8,
    "responsiveness": 0.8,
}

#: Negative signal weights.
_NEGATIVE_WEIGHTS = {
    "stale_one_way": 1.5,
    "off_priority": 1.0,
    "low_value_noise": 1.2,
    "non_response": 0.8,
    "no_follow_back": 1.0,
    "disappeared": 2.0,
}


@dataclass(frozen=True, slots=True)
class ConnectionSignals:
    """The signal values for one connection.

    Boolean signals are passed as ``True``/``False``; the float signals
    (``bridge_value``, ``engagement``, ``responsiveness``) are in ``[0, 1]``.
    """

    handle: str
    reciprocity: bool = False
    recent_activity: bool = False
    priority_alignment: bool = False
    bridge_value: float = 0.0
    engagement: float = 0.0
    responsiveness: float = 0.0
    stale_one_way: bool = False
    off_priority: bool = False
    low_value_noise: bool = False
    non_response: bool = False
    no_follow_back: bool = False
    disappeared: bool = False

    def __post_init__(self) -> None:
        if type(self.handle) is not str or not self.handle.strip() or len(self.handle) > 128:
            raise ConnectionsOptimizerError("handle is invalid")
        if contains_surrogate(self.handle):
            raise ConnectionsOptimizerError("handle contains invalid Unicode")
        for name in ("bridge_value", "engagement", "responsiveness"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ConnectionsOptimizerError(f"{name} must be a number")
            if not 0.0 <= float(value) <= 1.0:
                raise ConnectionsOptimizerError(f"{name} must be in [0, 1]")


@dataclass(frozen=True, slots=True)
class ScoredConnection:
    """A connection with its net score, classification, and reason."""

    handle: str
    net_score: float
    classification: str
    reason: str

    def __post_init__(self) -> None:
        if self.classification not in ConnectionClass.ALL:
            raise ConnectionsOptimizerError("classification must be prune/review/keep")


@dataclass(frozen=True, slots=True)
class ReviewPack:
    """The review-first output: prune, review, and keep queues."""

    mode: str
    prune: tuple
    review: tuple
    keep: tuple

    def __post_init__(self) -> None:
        if self.mode not in OptimizeMode.ALL:
            raise ConnectionsOptimizerError("mode must be a valid OptimizeMode")
        for name in ("prune", "review", "keep"):
            value = getattr(self, name)
            if type(value) is not tuple or any(
                    type(c) is not ScoredConnection for c in value):
                raise ConnectionsOptimizerError(f"{name} must be a tuple of ScoredConnection")


def score_connection(signals: ConnectionSignals, mode: str = OptimizeMode.DEFAULT) \
        -> ScoredConnection:
    """Compute the net score and classify a connection under ``mode``.

    Positive signals add to the net score; negative signals subtract. A
    reciprocal (mutual) connection is not penalized for a missing follow-back,
    since the follow-back already exists.
    """
    if type(signals) is not ConnectionSignals:
        raise ConnectionsOptimizerError("signals must be a ConnectionSignals")
    if mode not in OptimizeMode.ALL:
        raise ConnectionsOptimizerError("mode must be a valid OptimizeMode")

    positive = 0.0
    if signals.reciprocity:
        positive += _POSITIVE_WEIGHTS["reciprocity"]
    if signals.recent_activity:
        positive += _POSITIVE_WEIGHTS["recent_activity"]
    if signals.priority_alignment:
        positive += _POSITIVE_WEIGHTS["priority_alignment"]
    positive += _POSITIVE_WEIGHTS["bridge_value"] * signals.bridge_value
    positive += _POSITIVE_WEIGHTS["engagement"] * signals.engagement
    positive += _POSITIVE_WEIGHTS["responsiveness"] * signals.responsiveness

    negative = 0.0
    if signals.stale_one_way:
        negative += _NEGATIVE_WEIGHTS["stale_one_way"]
    if signals.off_priority:
        negative += _NEGATIVE_WEIGHTS["off_priority"]
    if signals.low_value_noise:
        negative += _NEGATIVE_WEIGHTS["low_value_noise"]
    if signals.non_response:
        negative += _NEGATIVE_WEIGHTS["non_response"]
    if signals.no_follow_back and not signals.reciprocity:
        negative += _NEGATIVE_WEIGHTS["no_follow_back"]
    if signals.disappeared:
        negative += _NEGATIVE_WEIGHTS["disappeared"]

    net = round(positive - negative, 6)
    prune_threshold, keep_threshold = OptimizeMode.THRESHOLDS[mode]
    if net < prune_threshold:
        classification = ConnectionClass.PRUNE
        reason = "low net signal under this mode"
    elif net >= keep_threshold:
        classification = ConnectionClass.KEEP
        reason = "strong net signal under this mode"
    else:
        classification = ConnectionClass.REVIEW
        reason = "ambiguous net signal under this mode"
    return ScoredConnection(signals.handle, net, classification, reason)


def optimize(signals, mode: str = OptimizeMode.DEFAULT) -> ReviewPack:
    """Score a batch of connections and assemble the review pack."""
    if type(signals) is not tuple or any(
            type(s) is not ConnectionSignals for s in signals):
        raise ConnectionsOptimizerError("signals must be a tuple of ConnectionSignals")
    scored = [score_connection(s, mode) for s in signals]
    prune = tuple(c for c in scored if c.classification == ConnectionClass.PRUNE)
    review = tuple(c for c in scored if c.classification == ConnectionClass.REVIEW)
    keep = tuple(c for c in scored if c.classification == ConnectionClass.KEEP)
    return ReviewPack(mode, prune, review, keep)
