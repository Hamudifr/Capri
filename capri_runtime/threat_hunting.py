"""Threat hunting (S63): hypothesis-driven search, behavioral analytics,
IOC hunting.

A dependency-free reference model of the threat-hunting layer, encoded
as tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Hunting hypotheses: a hypothesis states a behavior to look for
- Event corpus: the telemetry (process, network, file) a hunter queries
- Behavioral detection: anomaly scoring over event streams (baseline
  deviation)
- IOC hunting: searching the corpus for indicator matches
- Hunt report: findings with evidence and confidence
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from statistics import mean

from .threat_intel import Indicator, matches_indicators


class ThreatHuntingError(ValueError):
    """Raised for invalid hunting inputs."""


# ---------------------------------------------------------------------------
# Telemetry corpus
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TelemetryEvent:
    """One observable event in the telemetry corpus."""

    timestamp: float
    source: str    # e.g., "process", "network", "file", "registry"
    name: str      # event subject (process name, domain, file...)
    detail: str = ""


@dataclass
class TelemetryCorpus:
    """The telemetry a hunter queries."""

    events: list[TelemetryEvent] = field(default_factory=list)

    def add(self, event: TelemetryEvent) -> None:
        self.events.append(event)

    def by_source(self, source: str) -> list[TelemetryEvent]:
        return [e for e in self.events if e.source == source]

    def names(self) -> list[str]:
        return [e.name for e in self.events]


# ---------------------------------------------------------------------------
# Hunting hypotheses
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Hypothesis:
    """A hypothesis: the behavior a hunter expects to find."""

    title: str
    behavior: str  # description of expected behavior
    source: str = ""  # restrict to one telemetry source (empty = all)


@dataclass(frozen=True)
class Finding:
    """A finding: evidence that supports (or refutes) a hypothesis."""

    hypothesis: str
    evidence: list[TelemetryEvent]
    confidence: float  # 0..1


def hunt_hypothesis(corpus: TelemetryCorpus, hypothesis: Hypothesis) -> Finding:
    """Search the corpus for evidence of a hypothesis.

    Evidence is collected from events matching the hypothesis source;
    confidence is the fraction of those events whose detail mentions a
    suspicious keyword of the hypothesis behavior.
    """
    pool = corpus.by_source(hypothesis.source) if hypothesis.source else corpus.events
    keywords = [w for w in re.findall(r"[A-Za-z][A-Za-z-]+", hypothesis.behavior)
                if len(w) >= 4]
    matched = [
        e for e in pool
        if any(k.lower() in e.name.lower() or k.lower() in e.detail.lower()
               for k in keywords)
    ]
    confidence = (len(matched) / len(pool)) if pool else 0.0
    return Finding(hypothesis.title, matched, min(1.0, confidence))


# ---------------------------------------------------------------------------
# Behavioral analytics: baseline deviation
# ---------------------------------------------------------------------------

@dataclass
class BehaviorProfile:
    """A baseline profile of normal behavior for an entity."""

    entity: str
    source: str
    mean_events: float = 0.0
    stdev_events: float = 0.0


def build_profile(events: list[TelemetryEvent], source: str) -> BehaviorProfile:
    """Build a per-source baseline from historical events."""
    per_ts: dict[float, int] = {}
    for event in events:
        if event.source == source:
            per_ts[event.timestamp] = per_ts.get(event.timestamp, 0) + 1
    counts = list(per_ts.values())
    return BehaviorProfile(
        entity="", source=source,
        mean_events=mean(counts) if counts else 0.0,
        stdev_events=_stdev(counts),
    )


def _stdev(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = mean(values)
    return (sum((v - m) ** 2 for v in values) / len(values)) ** 0.5


@dataclass
class AnomalyReport:
    """Result of scoring an event window against a baseline."""

    entity: str
    score: float  # 0..100 deviation score
    is_anomalous: bool
    observed: int


def score_anomaly(profile: BehaviorProfile, observed: int,
                  z_threshold: float = 3.0) -> AnomalyReport:
    """Score a window of observed events against the baseline.

    Deviation is the z-score of the observation; the score is
    min(100, z * 20), anomalous when z reaches the threshold.
    """
    if profile.stdev_events <= 0:
        # Degenerate baseline: any deviation from the mean is a large
        # z-score (infinite in the limit).
        z = 0.0 if observed == profile.mean_events else 5.0
    else:
        z = (observed - profile.mean_events) / profile.stdev_events
    score = min(100.0, abs(z) * 20.0)
    return AnomalyReport(
        entity=profile.entity, score=score,
        is_anomalous=abs(z) >= z_threshold, observed=observed,
    )


# ---------------------------------------------------------------------------
# IOC hunting
# ---------------------------------------------------------------------------

@dataclass
class IOCHunt:
    """Search a corpus for indicator matches."""

    matches: list[tuple[Indicator, TelemetryEvent]] = field(default_factory=list)

    def add(self, indicator: Indicator, event: TelemetryEvent) -> None:
        self.matches.append((indicator, event))

    @property
    def hit(self) -> bool:
        return bool(self.matches)


def hunt_iocs(corpus: TelemetryCorpus,
              indicators: list[Indicator]) -> IOCHunt:
    """Hunt the corpus for any indicator matches (domain/IP/hash/URL)."""
    hunt = IOCHunt()
    for event in corpus.events:
        for indicator in indicators:
            if matches_indicators([indicator], event.name):
                hunt.add(indicator, event)
    return hunt
