"""Config health rule-staleness analyzer - the guard staleness check, made deterministic.

ECC's ``config-health`` skill is a runtime configuration-integrity monitor.
One of its three checks is **guard staleness**: rules whose fire counter has
been zero across the last five sessions recorded in ``rule-health.jsonl``. The
verdict needs at least five records in total (the last five records are
considered, then filtered to the rules complex enough to judge). Its buildable
core is that **staleness analysis**: read per-rule fire-count records, keep the
most recent window, and flag rules whose counter is zero across it - so a rule
that never fires is surfaced as stale rather than silently accumulating.

This module turns that analysis into a deterministic, count-backed check.
`RuleRecord` captures one health-log record (a rule name and its fire count).
`RuleHealthLog` reads a bounded FIFO of the most recent records from a JSONL
source, and `analyze_staleness` computes, over the configured window, the
per-rule fire totals, the rules flagged stale (zero fires across the window),
the active rules, and whether a verdict is possible (enough records in the
window). A rule that never fires is a stale guard; a rule that fires is active.

The point is that "which rules are stale?" becomes a checkable, deterministic
answer against the recent health log - not a manual review of accumulated
rules. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class ConfigHealthError(ValueError):
    """Config-health input violates the bounded contract."""


@dataclass(frozen=True, slots=True)
class RuleRecord:
    """One rule-health record: a rule name and its fire count."""

    rule: str
    fires: int

    def __post_init__(self) -> None:
        if type(self.rule) is not str or not self.rule.strip() or len(self.rule) > 256:
            raise ConfigHealthError("rule is invalid")
        if contains_surrogate(self.rule):
            raise ConfigHealthError("rule contains invalid Unicode")
        if isinstance(self.fires, bool) or not isinstance(self.fires, int):
            raise ConfigHealthError("fires must be an integer")
        if self.fires < 0:
            raise ConfigHealthError("fires must be non-negative")


@dataclass(frozen=True, slots=True)
class StalenessReport:
    """The staleness verdict over the recent health-log window."""

    window: int
    total_records: int
    verdict_possible: bool
    fire_totals: dict
    stale_rules: tuple
    active_rules: tuple

    def __post_init__(self) -> None:
        if isinstance(self.window, bool) or not isinstance(self.window, int):
            raise ConfigHealthError("window must be an integer")
        if self.window < 1:
            raise ConfigHealthError("window must be at least 1")
        if isinstance(self.total_records, bool) or not isinstance(self.total_records, int):
            raise ConfigHealthError("total_records must be an integer")
        if type(self.stale_rules) is not tuple or any(
                type(r) is not str for r in self.stale_rules):
            raise ConfigHealthError("stale_rules must be a tuple of str")
        if type(self.active_rules) is not tuple or any(
                type(r) is not str for r in self.active_rules):
            raise ConfigHealthError("active_rules must be a tuple of str")


def _coerce_record(raw) -> RuleRecord:
    """Coerce a parsed JSONL value into a :class:`RuleRecord`."""
    if not isinstance(raw, dict):
        raise ConfigHealthError("record must be a JSON object")
    rule = raw.get("rule")
    fires = raw.get("fires", 0)
    return RuleRecord(rule, fires)


@dataclass(slots=True)
class RuleHealthLog:
    """A bounded FIFO of the most recent rule-health records."""

    window: int = 5
    _records: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.window, bool) or not isinstance(self.window, int):
            raise ConfigHealthError("window must be an integer")
        if not 1 <= self.window <= 64:
            raise ConfigHealthError("window must be from 1 through 64")

    def add(self, record: RuleRecord) -> None:
        """Record a rule-health record, FIFO-evicting past the window."""
        if type(record) is not RuleRecord:
            raise ConfigHealthError("record must be a RuleRecord")
        self._records.append(record)
        if len(self._records) > self.window:
            del self._records[: len(self._records) - self.window]

    def add_many(self, records) -> int:
        """Record a batch, returning the number recorded."""
        if type(records) is not tuple or any(type(r) is not RuleRecord for r in records):
            raise ConfigHealthError("records must be a tuple of RuleRecord")
        for record in records:
            self.add(record)
        return len(records)

    @classmethod
    def from_jsonl(cls, text: str, window: int = 5) -> "RuleHealthLog":
        """Build a log from JSONL text, skipping malformed lines gracefully."""
        log = cls(window=window)
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                log.add(_coerce_record(json.loads(line)))
            except (json.JSONDecodeError, ConfigHealthError, ValueError, TypeError):
                continue
        return log

    @property
    def records(self) -> tuple:
        return tuple(self._records)

    @property
    def size(self) -> int:
        return len(self._records)

    def analyze(self) -> StalenessReport:
        """Compute the staleness verdict over the current window."""
        fire_totals: dict = {}
        for record in self._records:
            fire_totals[record.rule] = (
                fire_totals.get(record.rule, 0) + record.fires)
        stale = tuple(sorted(rule for rule, total in fire_totals.items()
                             if total == 0))
        active = tuple(sorted(rule for rule, total in fire_totals.items()
                              if total > 0))
        verdict_possible = len(self._records) >= self.window
        return StalenessReport(self.window, len(self._records), verdict_possible,
                               fire_totals, stale, active)
