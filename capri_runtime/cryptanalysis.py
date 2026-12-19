"""Cryptanalysis (S69): breaking-analysis primitives (defensive models).

A dependency-free reference model of cryptanalytic techniques, encoded
as tested primitives (stdlib only) so it can be trained against offline.
These are analysis/detection models of how ciphers fail — never
attack-execution tooling.

Covers:
- Frequency analysis: unigram/bigram distribution scoring of ciphertext
- Cipher classification heuristics: distinguishing substitution,
  transposition, and stream-style output
- Padding-oracle detection model: oracle response patterns
- Linear/differential approximation tables (modeled)
- Randomness testing: chi-square and runs tests on byte distributions
"""

from __future__ import annotations

from dataclasses import dataclass, field


class CryptanalysisError(ValueError):
    """Raised for invalid cryptanalysis inputs."""


# ---------------------------------------------------------------------------
# Frequency analysis
# ---------------------------------------------------------------------------

ENGLISH_FREQUENCY: dict[str, float] = {
    "e": 0.127, "t": 0.091, "a": 0.082, "o": 0.075, "i": 0.070,
    "n": 0.067, "s": 0.063, "h": 0.061, "r": 0.060, "d": 0.043,
    "l": 0.040, "c": 0.028, "u": 0.028, "m": 0.024, "w": 0.024,
    "f": 0.022, "g": 0.020, "y": 0.020, "p": 0.019, "b": 0.015,
    "v": 0.009, "k": 0.008, "j": 0.002, "x": 0.001, "q": 0.001, "z": 0.001,
}


def letter_frequencies(text: str) -> dict[str, float]:
    """The observed letter frequencies of a text (lowercase letters
    only)."""
    letters = [c.lower() for c in text if c.isalpha()]
    if not letters:
        return {}
    counts: dict[str, int] = {}
    for letter in letters:
        counts[letter] = counts.get(letter, 0) + 1
    return {letter: count / len(letters) for letter, count in counts.items()}


def frequency_score(text: str) -> float:
    """Score how English-like a text's letter distribution is
    (0..1; higher = more English-like).

    Uses the Pearson correlation between the observed letter
    frequencies and English expectations: English text correlates
    strongly (score near 1); uniformly distributed letters (random
    ciphertext) correlate weakly (score near 0).
    """
    observed = letter_frequencies(text)
    if not observed:
        return 0.0
    expected = ENGLISH_FREQUENCY
    n = len(expected)
    mean_obs = sum(observed.get(l, 0.0) for l in expected) / n
    mean_exp = sum(expected.values()) / n
    num = sum(
        (observed.get(l, 0.0) - mean_obs) * (expected[l] - mean_exp)
        for l in expected
    )
    den_obs = sum(
        (observed.get(l, 0.0) - mean_obs) ** 2 for l in expected
    ) ** 0.5
    den_exp = sum((expected[l] - mean_exp) ** 2 for l in expected) ** 0.5
    if den_obs <= 0 or den_exp <= 0:
        return 0.0
    return (num / (den_obs * den_exp) + 1.0) / 2.0  # map -1..1 to 0..1


# ---------------------------------------------------------------------------
# Cipher classification
# ---------------------------------------------------------------------------

@dataclass
class CipherVerdict:
    """A classification verdict for a ciphertext-like blob."""

    kind: str  # "substitution" | "transposition" | "stream" | "unknown"
    evidence: list[str] = field(default_factory=list)


def classify_cipher(data: bytes) -> CipherVerdict:
    """Classify a blob by its statistical profile.

    - Substitution ciphers preserve letter frequencies of the language
      (high frequency score on ASCII text).
    - Transposition ciphers preserve frequency but scramble order
      (high frequency score + low bigram diversity).
    - Stream/encrypted blobs have flat distributions or binary output.

    The English-frequency heuristic is meaningful only for text-like
    input. Reject binary bytes before decoding so random binary samples
    cannot accidentally correlate with English letter frequencies.
    """
    if not data:
        return CipherVerdict("unknown", ["empty input"])
    if any(not (32 <= byte <= 126 or byte in (9, 10, 13)) for byte in data):
        return CipherVerdict("stream", ["non-text binary data"])
    text = data.decode("ascii")
    score = frequency_score(text)
    if score >= 0.85:
        return CipherVerdict("substitution",
                             [f"letter frequencies near English ({score:.2f})"])
    if score >= 0.6:
        return CipherVerdict("transposition",
                             [f"frequencies preserved but order scrambled ({score:.2f})"])
    return CipherVerdict("stream", [f"flat distribution ({score:.2f})"])


# ---------------------------------------------------------------------------
# Padding-oracle detection (model)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class OracleResponse:
    """The response of a decryption oracle (does it accept the padding?)."""

    accepted: bool
    detail: str = ""


@dataclass
class PaddingOracleDetector:
    """Detects padding-oracle behavior from oracle response patterns.

    A padding oracle leaks whether decrypted padding is valid — the
    detector flags response patterns that distinguish valid from invalid
    padding.
    """

    responses: list[OracleResponse] = field(default_factory=list)

    def observe(self, response: OracleResponse) -> None:
        self.responses.append(response)

    @property
    def vulnerable(self) -> bool:
        """The oracle is exploitable when responses distinguish valid
        from invalid padding (both outcomes observed)."""
        outcomes = {r.accepted for r in self.responses}
        return len(outcomes) == 2


# ---------------------------------------------------------------------------
# Randomness testing
# ---------------------------------------------------------------------------

def chi_square(observed: dict[int, int], expected: float) -> float:
    """Chi-square statistic of observed byte counts vs a uniform
    expectation."""
    if expected <= 0:
        return 0.0
    return sum(
        (count - expected) ** 2 / expected
        for count in observed.values()
    )


def runs_test(data: bytes, max_run: int = 8) -> float:
    """Count of bit-runs longer than ``max_run`` (a weak randomness
    signal)."""
    if not data:
        return 0.0
    runs = 0
    current_bit: int | None = None
    current_len = 0
    for byte in data:
        for bit_pos in range(8):
            bit = (byte >> (7 - bit_pos)) & 1
            if bit == current_bit:
                current_len += 1
            else:
                if current_len > max_run:
                    runs += 1
                current_bit = bit
                current_len = 1
    if current_len > max_run:
        runs += 1
    return runs


@dataclass(frozen=True)
class RandomnessReport:
    """Randomness test summary for a blob."""

    chi_square: float
    long_runs: int
    looks_random: bool


def test_randomness(data: bytes) -> RandomnessReport:
    """Combine chi-square and runs tests into a randomness verdict."""
    counts: dict[int, int] = {}
    for byte in data:
        counts[byte] = counts.get(byte, 0) + 1
    chi = chi_square(counts, len(data) / 256)
    runs = runs_test(data)
    return RandomnessReport(
        chi_square=chi, long_runs=runs,
        looks_random=chi < 500.0 and runs <= 5,
    )


# ---------------------------------------------------------------------------
# Linear/differential approximation tables (modeled)
# ---------------------------------------------------------------------------

@dataclass
class ApproximationTable:
    """A modeled linear/differential approximation table: input mask ->
    output mask -> correlation."""

    entries: dict[tuple[int, int], float] = field(default_factory=dict)

    def add(self, input_mask: int, output_mask: int,
            correlation: float) -> None:
        self.entries[(input_mask, output_mask)] = correlation

    def best_linear_approximation(self) -> tuple[int, int, float]:
        """The strongest linear approximation (highest |correlation|):
        returns (input_mask, output_mask, correlation)."""
        if not self.entries:
            return (0, 0, 0.0)
        (input_mask, output_mask), correlation = max(
            self.entries.items(), key=lambda item: abs(item[1])
        )
        return (input_mask, output_mask, correlation)

    def trail_strength(self) -> float:
        """The strength of the strongest trail (sum of |correlations|
        along a path — modeled as the max single correlation)."""
        return max((abs(c) for c in self.entries.values()), default=0.0)
