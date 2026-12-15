"""x402 payment spending gate - policy-gated payment authorization, deterministic.

ECC's ``agent-payment-x402`` skill gives AI agents the ability to make
policy-gated payments with built-in **spending controls**: a `SpendingPolicy`
with a per-task budget, a per-session budget, allowlisted recipients, and rate
limits (max transactions per minute/hour). Every payment tool call enforces that
policy before any transaction is signed or submitted.

This module turns that into a deterministic, offline model. `SpendingPolicy`
captures the spending controls and validates them. `PaymentAttempt` captures one
proposed payment: a recipient, an amount, and a minute/hour stamp for rate
limiting. `PaymentGate` is a frozen, immutable gate holding the policy, the
cumulative spend against each budget, and the record of prior payments.
`authorize` checks an attempt against the policy and returns a `PaymentOutcome`:
a `PaymentDecision` (allowed + reason + remaining budgets) and a new `PaymentGate`
that reflects the spend when the payment is allowed (or is unchanged when
denied). The checks are: the recipient is allowlisted (when an allowlist is set),
the spend fits the per-task budget, the spend fits the per-session budget, and the
attempt does not exceed the per-minute or per-hour rate limit.

The point is that "is this payment permitted under the spending policy?" becomes
a computed, evidence-backed decision rather than a policy the agent can escalate
itself - matching the skill's rule that spending policy is enforced by the
orchestrator, not the agent. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class PaymentPolicyError(ValueError):
    """x402 payment spending input violates the contract."""


def _num(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PaymentPolicyError(f"{label} must be a number")
    if value < 0:
        raise PaymentPolicyError(f"{label} must not be negative")


@dataclass(frozen=True, slots=True)
class SpendingPolicy:
    """The spending controls enforced on every payment."""

    per_task_budget: float
    per_session_budget: float
    allowlist: tuple = ()
    max_per_minute: int = 0
    max_per_hour: int = 0

    def __post_init__(self) -> None:
        _num(self.per_task_budget, "per_task_budget")
        _num(self.per_session_budget, "per_session_budget")
        if type(self.allowlist) is not tuple or any(
                type(x) is not str for x in self.allowlist):
            raise PaymentPolicyError("allowlist must be a tuple of str")
        if any(contains_surrogate(x) for x in self.allowlist):
            raise PaymentPolicyError("allowlist contains invalid Unicode")
        if isinstance(self.max_per_minute, bool) or not isinstance(
                self.max_per_minute, int):
            raise PaymentPolicyError("max_per_minute must be an int")
        if isinstance(self.max_per_hour, bool) or not isinstance(
                self.max_per_hour, int):
            raise PaymentPolicyError("max_per_hour must be an int")
        if self.max_per_minute < 0 or self.max_per_hour < 0:
            raise PaymentPolicyError("rate limits must not be negative")


@dataclass(frozen=True, slots=True)
class PaymentAttempt:
    """One proposed payment, with a minute/hour stamp for rate limiting."""

    recipient: str
    amount: float
    minute: int = 0
    hour: int = 0

    def __post_init__(self) -> None:
        if type(self.recipient) is not str or not self.recipient.strip():
            raise PaymentPolicyError("recipient must be a non-empty string")
        if contains_surrogate(self.recipient):
            raise PaymentPolicyError("recipient contains invalid Unicode")
        _num(self.amount, "amount")
        if isinstance(self.minute, bool) or not isinstance(self.minute, int):
            raise PaymentPolicyError("minute must be an int")
        if isinstance(self.hour, bool) or not isinstance(self.hour, int):
            raise PaymentPolicyError("hour must be an int")


@dataclass(frozen=True, slots=True)
class PaymentDecision:
    """The authorization decision for one attempt."""

    allowed: bool
    reason: str
    remaining_task: float
    remaining_session: float


@dataclass(frozen=True, slots=True)
class PaymentOutcome:
    """The decision plus the (possibly updated) gate after the decision."""

    decision: PaymentDecision
    gate: "PaymentGate"


@dataclass(frozen=True, slots=True)
class PaymentGate:
    """An immutable gate holding the policy, spend, and payment records."""

    policy: SpendingPolicy
    spent_task: float
    spent_session: float
    payments: tuple

    def __post_init__(self) -> None:
        if type(self.policy) is not SpendingPolicy:
            raise PaymentPolicyError("policy must be a SpendingPolicy")
        _num(self.spent_task, "spent_task")
        _num(self.spent_session, "spent_session")
        if type(self.payments) is not tuple or any(
                type(p) is not PaymentAttempt for p in self.payments):
            raise PaymentPolicyError(
                "payments must be a tuple of PaymentAttempt")


def _start_gate(policy: SpendingPolicy) -> PaymentGate:
    return PaymentGate(policy, 0.0, 0.0, ())


def authorize(gate: PaymentGate, attempt: PaymentAttempt) -> PaymentOutcome:
    """Check an attempt against the gate's policy; return the decision.

    The returned gate is a new gate reflecting the spend when the payment is
    allowed; when denied it is the unchanged gate, and the decision explains why.
    """
    if type(gate) is not PaymentGate:
        raise PaymentPolicyError("gate must be a PaymentGate")
    if type(attempt) is not PaymentAttempt:
        raise PaymentPolicyError("attempt must be a PaymentAttempt")

    policy = gate.policy

    def deny(reason):
        return PaymentOutcome(
            PaymentDecision(False, reason, gate.spent_task, gate.spent_session),
            gate)

    if policy.allowlist and attempt.recipient not in policy.allowlist:
        return deny("recipient is not allowlisted")

    if gate.spent_task + attempt.amount > policy.per_task_budget + 1e-9:
        return deny("exceeds per-task budget")

    if gate.spent_session + attempt.amount > policy.per_session_budget + 1e-9:
        return deny("exceeds per-session budget")

    if policy.max_per_minute:
        minute_count = sum(1 for p in gate.payments if p.minute == attempt.minute)
        if minute_count >= policy.max_per_minute:
            return deny("exceeds per-minute rate limit")

    if policy.max_per_hour:
        hour_count = sum(1 for p in gate.payments if p.hour == attempt.hour)
        if hour_count >= policy.max_per_hour:
            return deny("exceeds per-hour rate limit")

    new_gate = PaymentGate(
        policy,
        gate.spent_task + attempt.amount,
        gate.spent_session + attempt.amount,
        gate.payments + (attempt,),
    )
    return PaymentOutcome(
        PaymentDecision(
            True, "allowed",
            policy.per_task_budget - new_gate.spent_task,
            policy.per_session_budget - new_gate.spent_session,
        ),
        new_gate)


def new_gate(policy: SpendingPolicy) -> PaymentGate:
    """Create a fresh gate for a policy."""
    if type(policy) is not SpendingPolicy:
        raise PaymentPolicyError("policy must be a SpendingPolicy")
    return _start_gate(policy)
