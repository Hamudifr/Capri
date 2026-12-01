"""Tests for capri_runtime.payment_spending_gate (S334)."""
import pytest

from capri_runtime.payment_spending_gate import (
    PaymentAttempt, PaymentGate, PaymentPolicyError, SpendingPolicy,
    authorize, new_gate,
)

POL = SpendingPolicy(
    per_task_budget=100.0, per_session_budget=1000.0,
    allowlist=("api-a", "api-b"), max_per_minute=2, max_per_hour=5)


# --- policy construction ---------------------------------------------

def test_policy_fields():
    assert POL.per_task_budget == 100.0
    assert POL.allowlist == ("api-a", "api-b")
    assert POL.max_per_minute == 2


def test_policy_negative_budget():
    with pytest.raises(PaymentPolicyError):
        SpendingPolicy(-1, 100)


def test_policy_bad_allowlist():
    with pytest.raises(PaymentPolicyError):
        SpendingPolicy(100, 100, allowlist=("a", 1))


def test_policy_bad_rate_limit():
    with pytest.raises(PaymentPolicyError):
        SpendingPolicy(100, 100, max_per_minute=-1)
    with pytest.raises(PaymentPolicyError):
        SpendingPolicy(100, 100, max_per_hour="x")


# --- attempt construction --------------------------------------------

def test_attempt_fields():
    a = PaymentAttempt("api-a", 30.0, minute=1, hour=1)
    assert a.recipient == "api-a"
    assert a.amount == 30.0


def test_attempt_empty_recipient():
    with pytest.raises(PaymentPolicyError):
        PaymentAttempt("", 10)


def test_attempt_negative_amount():
    with pytest.raises(PaymentPolicyError):
        PaymentAttempt("api-a", -5)


def test_attempt_bad_stamps():
    with pytest.raises(PaymentPolicyError):
        PaymentAttempt("api-a", 10, minute="x")


# --- authorization ----------------------------------------------------

def test_allowed_advances_gate():
    g = new_gate(POL)
    out = authorize(g, PaymentAttempt("api-a", 30.0, minute=1, hour=1))
    assert out.decision.allowed
    assert abs(out.gate.spent_task - 30.0) < 1e-9
    assert abs(out.gate.spent_session - 30.0) < 1e-9
    assert abs(out.decision.remaining_task - 70.0) < 1e-9


def test_non_allowlisted_denied():
    g = new_gate(POL)
    out = authorize(g, PaymentAttempt("evil", 10.0))
    assert not out.decision.allowed
    assert "allowlist" in out.decision.reason
    assert abs(out.gate.spent_task) < 1e-9  # unchanged


def test_empty_allowlist_allows_any():
    pol = SpendingPolicy(100, 100)
    g = new_gate(pol)
    out = authorize(g, PaymentAttempt("anyone", 10.0))
    assert out.decision.allowed


def test_per_task_budget_denied():
    g = new_gate(POL)
    out = authorize(g, PaymentAttempt("api-a", 200.0))
    assert not out.decision.allowed
    assert "per-task" in out.decision.reason


def test_per_session_budget_denied():
    pol = SpendingPolicy(1000, 50)
    g = new_gate(pol)
    g = authorize(g, PaymentAttempt("api-a", 40.0)).gate
    out = authorize(g, PaymentAttempt("api-a", 40.0))
    assert not out.decision.allowed
    assert "per-session" in out.decision.reason


def test_per_minute_rate_limit():
    pol = SpendingPolicy(1000, 1000, max_per_minute=2)
    g = new_gate(pol)
    r1 = authorize(g, PaymentAttempt("api-a", 1.0, minute=7))
    r2 = authorize(r1.gate, PaymentAttempt("api-a", 1.0, minute=7))
    r3 = authorize(r2.gate, PaymentAttempt("api-a", 1.0, minute=7))
    assert r1.decision.allowed and r2.decision.allowed
    assert not r3.decision.allowed
    assert "minute" in r3.decision.reason


def test_new_minute_resets_rate_limit():
    pol = SpendingPolicy(1000, 1000, max_per_minute=1)
    g = new_gate(pol)
    r1 = authorize(g, PaymentAttempt("api-a", 1.0, minute=7))
    r2 = authorize(r1.gate, PaymentAttempt("api-a", 1.0, minute=8))
    assert r1.decision.allowed and r2.decision.allowed


def test_per_hour_rate_limit():
    pol = SpendingPolicy(1000, 1000, max_per_hour=2)
    g = new_gate(pol)
    r1 = authorize(g, PaymentAttempt("api-a", 1.0, hour=3))
    r2 = authorize(r1.gate, PaymentAttempt("api-a", 1.0, hour=3))
    r3 = authorize(r2.gate, PaymentAttempt("api-a", 1.0, hour=3))
    assert r1.decision.allowed and r2.decision.allowed
    assert not r3.decision.allowed
    assert "hour" in r3.decision.reason


def test_gate_immutability():
    g = new_gate(POL)
    out = authorize(g, PaymentAttempt("api-a", 30.0))
    # original gate unchanged
    assert abs(g.spent_task) < 1e-9
    assert out.gate is not g


def test_records_payments():
    g = new_gate(POL)
    g = authorize(g, PaymentAttempt("api-a", 30.0)).gate
    assert len(g.payments) == 1


def test_new_gate_bad_policy():
    with pytest.raises(PaymentPolicyError):
        new_gate("not-a-policy")


def test_authorize_bad_gate():
    with pytest.raises(PaymentPolicyError):
        authorize("not-a-gate", PaymentAttempt("api-a", 1))


def test_authorize_bad_attempt():
    g = new_gate(POL)
    with pytest.raises(PaymentPolicyError):
        authorize(g, "not-an-attempt")
