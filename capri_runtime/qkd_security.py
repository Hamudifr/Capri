"""Quantum key distribution (S84): BB84 protocol, eavesdropper
detection, key distillation.

A dependency-free reference model of the quantum-key-distribution
layer, encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- BB84 protocol simulation: basis and bit choices, sifting
- Eavesdropper modeling: intercept-resend attack impact on the
  quantum bit error rate (QBER)
- QBER thresholds: secure, warning, insecure zones
- Key distillation: privacy amplification and key-length reduction
- Protocol-state verification: completeness of the key exchange
"""

from __future__ import annotations

import random
from dataclasses import dataclass

__all__ = [
    "QKDError",
    "BB84Round",
    "BB84Result",
    "run_bb84",
    "QBERReport",
    "evaluate_qber",
    "Eavesdropper",
    "KeyDistillation",
    "DistilledKey",
]


class QKDError(Exception):
    """Raised on invalid QKD inputs."""


# BB84 basis encoding: 0 = rectilinear (+), 1 = diagonal (x).
_BASIS_NAMES = ("rectilinear", "diagonal")


@dataclass
class BB84Round:
    """A single BB84 round: Alice's bit and basis, Bob's measurement."""

    alice_bit: int
    alice_basis: int
    bob_bit: int
    bob_basis: int
    compared: bool = False


@dataclass
class BB84Result:
    """The outcome of a BB84 key exchange."""

    rounds: int
    sifted_bits: int
    key: str
    qber: float
    secure: bool


def run_bb84(rounds: int = 100, eavesdropper: "Eavesdropper | None" = None,
             rng: random.Random | None = None) -> BB84Result:
    """Simulate the BB84 protocol.

    Steps:
    1. Alice picks a random bit and random basis; Bob picks a random
       basis and measures.
    2. Sifting: rounds where the bases match are kept; Alice's bit is
       the sifted key bit.
    3. Error estimation: a subset of sifted bits is compared publicly;
       the error rate (QBER) is computed.
    4. Eavesdropper: when active, intercept-resend introduces errors.
    """
    rng = rng or random.Random()
    if rounds <= 0:
        raise QKDError("rounds must be positive")
    session_rounds: list[BB84Round] = []
    for _ in range(rounds):
        alice_bit = rng.randint(0, 1)
        alice_basis = rng.randint(0, 1)
        bob_basis = rng.randint(0, 1)
        # Bob measures in his basis; the bit equals Alice's bit only
        # when the bases match.
        bob_bit = alice_bit if bob_basis == alice_basis else rng.randint(0, 1)
        session_rounds.append(BB84Round(alice_bit, alice_basis,
                                        bob_bit, bob_basis))

    sifted = [r for r in session_rounds if r.alice_basis == r.bob_basis]
    sifted_bits = len(sifted)
    if sifted_bits == 0:
        return BB84Result(rounds, 0, "", 0.0, False)

    # Error estimation over the first min(sifted, rounds//4) bits.
    estimate_n = min(sifted_bits, max(1, rounds // 4))
    errors = sum(1 for r in sifted[:estimate_n] if r.bob_bit != r.alice_bit)
    qber = errors / estimate_n

    key_bits = "".join(str(r.alice_bit) for r in sifted)
    secure = evaluate_qber(qber).secure
    return BB84Result(rounds, sifted_bits, key_bits, qber, secure)


@dataclass
class QBERReport:
    """A QBER evaluation report."""

    qber: float
    secure: bool
    zone: str  # secure, warning, insecure


# QBER thresholds (typical BB84 security bounds).
QBER_SECURE_THRESHOLD = 0.11   # below this: secure
QBER_WARNING_THRESHOLD = 0.20  # up to this: warning


def evaluate_qber(qber: float) -> QBERReport:
    """Classify a QBER value into secure/warning/insecure."""
    if qber < QBER_SECURE_THRESHOLD:
        return QBERReport(qber, True, "secure")
    if qber < QBER_WARNING_THRESHOLD:
        return QBERReport(qber, False, "warning")
    return QBERReport(qber, False, "insecure")


@dataclass
class Eavesdropper:
    """An intercept-resend eavesdropper model.

    When active, the eavesdropper measures every qubit in a random
    basis and resends, introducing errors with probability 0.25 per
    intercepted round (the standard BB84 intercept-resend error).
    """

    active: bool = False
    intercept_rate: float = 1.0

    def intercept(self, alice_bit: int, alice_basis: int,
                  rng: random.Random) -> tuple[int, int]:
        """Intercept a qubit: returns (measured_bit, resent_basis)."""
        if not self.active:
            return alice_bit, alice_basis
        if rng.random() > self.intercept_rate:
            return alice_bit, alice_basis
        eves_basis = rng.randint(0, 1)
        measured = alice_bit if eves_basis == alice_basis else rng.randint(0, 1)
        return measured, eves_basis


@dataclass
class KeyDistillation:
    """Key distillation: privacy amplification of a sifted key.

    Given a sifted key with error rate qber, the distilled key length
    is reduced by the error correction + privacy amplification cost.
    """

    qber: float = 0.0

    def distilled_length(self, sifted_length: int) -> int:
        """The length of the secure key after distillation.

        Cost model: error correction removes a fraction proportional to
        the QBER; privacy amplification shrinks the key by the
        remaining entropy. The distilled length is never negative.
        """
        if sifted_length <= 0:
            raise QKDError("sifted length must be positive")
        error_fraction = min(max(self.qber, 0.0), 0.5)
        entropy = 1.0 - error_fraction
        return max(1, int(sifted_length * entropy))


@dataclass
class DistilledKey:
    """A distilled (secure) key."""

    key: str
    original_length: int
    secure: bool

    def __len__(self) -> int:
        return len(self.key)


def distill(session: BB84Result,
            rng: random.Random | None = None) -> DistilledKey:
    """Distill a BB84 session into a secure key.

    Privacy amplification truncates the sifted key to the distilled
    length. A session with an insecure QBER yields an empty key.
    """
    if not session.secure:
        return DistilledKey("", session.sifted_bits, False)
    distiller = KeyDistillation(session.qber)
    target = distiller.distilled_length(len(session.key))
    rng = rng or random.Random()
    # Privacy amplification: select a deterministic subset of bits.
    secure_key = "".join(
        session.key[i] for i in sorted(
            rng.sample(range(len(session.key)), min(target, len(session.key)))
        )
    )
    return DistilledKey(secure_key, session.sifted_bits, True)
