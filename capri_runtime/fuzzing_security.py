"""Fuzzing & security testing (S90): mutation strategies, coverage,
harness validation, crash triage.

A dependency-free reference model of the fuzzing/security-testing
layer, encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Mutation operators: bit flips, byte inserts/deletes, dictionary
  insertion, boundary values
- Mutation engine: applying operators to seed inputs
- Coverage tracking: hit counts per input location
- Harness validation: inputs that crash or hang are triaged
- Corpus management: seed corpus growth from interesting inputs
- Fuzzing campaign reporting
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

__all__ = [
    "FuzzingError",
    "MutationEngine",
    "CoverageTracker",
    "FuzzResult",
    "CrashVerdict",
    "CorpusEntry",
    "FuzzingCampaign",
    "mutate",
]


class FuzzingError(Exception):
    """Raised on invalid fuzzing inputs."""


def _mutate_bytes(data: bytes, rng: random.Random) -> bytes:
    """Apply a random mutation to a byte string."""
    if not data:
        return bytes([rng.randint(0, 255)])
    op = rng.randint(0, 4)
    if op == 0:  # bit flip
        index = rng.randrange(len(data))
        bit = rng.randrange(8)
        value = data[index] ^ (1 << bit)
        return data[:index] + bytes([value]) + data[index + 1:]
    if op == 1:  # byte flip
        index = rng.randrange(len(data))
        value = rng.randint(0, 255)
        return data[:index] + bytes([value]) + data[index + 1:]
    if op == 2:  # byte insert
        index = rng.randrange(len(data) + 1)
        value = rng.randint(0, 255)
        return data[:index] + bytes([value]) + data[index:]
    if op == 3:  # byte delete
        index = rng.randrange(len(data))
        return data[:index] + data[index + 1:]
    # boundary value: replace a byte with a boundary value
    boundaries = [0, 0x7F, 0x80, 0xFF, 0x00]
    index = rng.randrange(len(data))
    value = rng.choice(boundaries)
    return data[:index] + bytes([value]) + data[index + 1:]


def mutate(data: bytes, rng: random.Random | None = None) -> bytes:
    """Mutate a byte string with a random operator."""
    rng = rng or random.Random()
    return _mutate_bytes(data, rng)


@dataclass
class CoverageTracker:
    """Tracks coverage hits per input location."""

    hits: dict[str, int] = field(default_factory=dict)

    def hit(self, location: str) -> None:
        self.hits[location] = self.hits.get(location, 0) + 1

    def coverage_ratio(self, total_locations: int) -> float:
        if total_locations <= 0:
            return 0.0
        covered = sum(1 for count in self.hits.values() if count > 0)
        return covered / total_locations

    def interesting(self, min_hits: int = 1) -> list[str]:
        return [loc for loc, count in self.hits.items()
                if count >= min_hits]


@dataclass
class FuzzResult:
    """The outcome of running one fuzz input."""

    input_bytes: bytes
    crash: bool = False
    hang: bool = False
    coverage: CoverageTracker = field(default_factory=CoverageTracker)


@dataclass
class CrashVerdict:
    """Triage verdict for a crash."""

    reproducible: bool
    crash_type: str  # crash, hang, timeout
    detail: str = ""


class FuzzingCampaign:
    """A fuzzing campaign over a seed corpus.

    Generates mutated inputs, runs them through a (simulated) target,
    tracks coverage, and triages crashes.
    """

    def __init__(self, seeds: list[bytes],
                 total_locations: int = 10) -> None:
        if not seeds:
            raise FuzzingError("campaign needs at least one seed")
        self.seeds = list(seeds)
        self.corpus: list[CorpusEntry] = [
            CorpusEntry(f"seed-{i}", seed) for i, seed in enumerate(self.seeds)
        ]
        self.coverage = CoverageTracker()
        self.crashes: list[FuzzResult] = []
        self.runs = 0

    def _run_target(self, data: bytes) -> FuzzResult:
        """Simulated target execution.

        Deterministic crash model: inputs containing the byte 0xDE
        crash; inputs longer than 1024 bytes hang. Coverage is
        derived from input length buckets.
        """
        result = FuzzResult(data)
        if 0xDE in data:
            result.crash = True
        if len(data) > 1024:
            result.hang = True
        bucket = min(len(data) // 100, total_buckets(self))
        for loc in range(bucket + 1):
            result.coverage.hit(f"loc-{loc}")
            self.coverage.hit(f"loc-{loc}")
        return result

    def run(self, iterations: int = 100,
            rng: random.Random | None = None) -> list[FuzzResult]:
        """Run a fuzzing campaign; returns all results."""
        rng = rng or random.Random()
        results: list[FuzzResult] = []
        for _ in range(iterations):
            seed = rng.choice(self.seeds)
            mutated = mutate(seed, rng)
            result = self._run_target(mutated)
            results.append(result)
            self.runs += 1
            if result.crash:
                self.crashes.append(result)
                # Grow the corpus with the crashing input.
                self.corpus.append(
                    CorpusEntry(f"crash-{len(self.corpus)}", mutated))
        return results

    def triage_crash(self, result: FuzzResult,
                     reproducible: bool = True) -> CrashVerdict:
        """Triage a crash result."""
        if result.hang:
            return CrashVerdict(reproducible, "hang",
                                f"len={len(result.input_bytes)}")
        return CrashVerdict(reproducible, "crash",
                            f"len={len(result.input_bytes)}")

    def campaign_report(self) -> dict[str, object]:
        """Summarize the campaign."""
        return {
            "runs": self.runs,
            "crashes": len(self.crashes),
            "corpus_size": len(self.corpus),
            "coverage_ratio": round(
                self.coverage.coverage_ratio(total_buckets(self)), 4),
        }


def total_buckets(campaign: "FuzzingCampaign") -> int:
    return max(10, campaign.coverage.hits and
               max(int(k.split("-")[1]) for k in campaign.coverage.hits) + 1
               if campaign.coverage.hits else 10)


@dataclass
class CorpusEntry:
    """An entry in the fuzzing corpus."""

    name: str
    data: bytes


@dataclass
class MutationEngine:
    """A configurable mutation engine."""

    operators: tuple[str, ...] = ("bit-flip", "byte-flip", "insert",
                                  "delete", "boundary")

    def mutate(self, data: bytes, rng: random.Random | None = None
               ) -> bytes:
        rng = rng or random.Random()
        return _mutate_bytes(data, rng)
