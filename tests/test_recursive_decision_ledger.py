"""Tests for capri_runtime.recursive_decision_ledger (S320)."""
import pytest

from capri_runtime.recursive_decision_ledger import (
    Candidate, DecisionLedger, DecisionLedgerError, DecisionMark, Rollout,
)


def cand(cid, score):
    return Candidate(cid, score)


def rollout(rid, candidates, prior, ens=True, rec=True, lat=True, live=False):
    return Rollout(rid, tuple(candidates), prior, ens, rec, lat, live)


# --- promotion gate ------------------------------------------------------

def test_promoted_when_all_gates_pass():
    led = DecisionLedger()
    v = led.record(rollout("r1", [cand("A", 0.8)], prior=0.5, live=True))
    assert v.promoted is True
    assert v.winner_id == "A"
    assert "coherence" in v.reason
    assert led.accepted_winner.id == "A"


def test_no_live_approval_blocks_promotion():
    led = DecisionLedger()
    led.record(rollout("r0", [cand("A", 0.5)], prior=0.0, live=True))
    v = led.record(rollout("r1", [cand("B", 0.9)], prior=0.5, live=False))
    assert v.promoted is False
    assert "live" in v.reason
    assert led.accepted_winner.id == "A"


def test_coherence_failure_blocks_promotion():
    led = DecisionLedger()
    led.record(rollout("r0", [cand("A", 0.5)], prior=0.0, live=True))
    v = led.record(rollout("r1", [cand("B", 0.9)], prior=0.5, live=True, rec=False))
    assert v.promoted is False
    assert "coherence" in v.reason
    assert led.accepted_winner.id == "A"


def test_does_not_beat_prior_blocks_promotion():
    led = DecisionLedger()
    led.record(rollout("r0", [cand("A", 0.5)], prior=0.0, live=True))
    v = led.record(rollout("r1", [cand("B", 0.4)], prior=0.5, live=True))
    assert v.promoted is False
    assert "beat" in v.reason
    assert led.accepted_winner.id == "A"


def test_winner_advances_only_on_valid_promotion():
    led = DecisionLedger()
    led.record(rollout("r0", [cand("A", 0.5)], prior=0.0, live=True))
    led.record(rollout("r1", [cand("B", 0.4)], prior=0.5, live=True))
    led.record(rollout("r2", [cand("C", 0.7)], prior=0.5, live=True))
    assert led.accepted_winner.id == "C"


def test_winner_unchanged_when_no_beat():
    led = DecisionLedger()
    led.record(rollout("r0", [cand("A", 0.5)], prior=0.0, live=True))
    led.record(rollout("r1", [cand("B", 0.5)], prior=0.5, live=True))
    assert led.accepted_winner.id == "A"


# --- top candidate / marks ---------------------------------------------

def test_top_candidate_highest_score():
    r = rollout("r1", [cand("A", 0.4), cand("B", 0.9), cand("C", 0.6)],
                prior=0.0, live=True)
    assert r.top_candidate.id == "B"
    assert r.top_score == 0.9


def test_top_candidate_tie_broken_by_id():
    r = rollout("r1", [cand("B", 0.8), cand("A", 0.8)], prior=0.0, live=True)
    assert r.top_candidate.id == "B"


def test_beats_prior_and_coherence_properties():
    r = rollout("r1", [cand("A", 0.9)], prior=0.5, live=True, ens=False)
    assert r.beats_prior is True
    assert r.coherence_holds is False


def test_no_beat_when_equal():
    r = rollout("r1", [cand("A", 0.5)], prior=0.5, live=True)
    assert r.beats_prior is False


# --- ledger bookkeeping ------------------------------------------------

def test_bounded_fifo_eviction():
    led = DecisionLedger(max_rollouts=2)
    for i in range(4):
        led.record(rollout(f"r{i}", [cand("A", 0.1 + i)], prior=0.0, live=True))
    assert len(led.rollouts) == 2
    assert [r.rollout_id for r in led.rollouts] == ["r2", "r3"]


def test_rollouts_immutable_view():
    led = DecisionLedger()
    led.record(rollout("r1", [cand("A", 0.8)], prior=0.0, live=True))
    view = led.rollouts
    assert view[0].rollout_id == "r1"


def test_no_winner_initially():
    led = DecisionLedger()
    assert led.accepted_winner is None
    v = led.record(rollout("r1", [cand("A", 0.8)], prior=0.0, live=False))
    assert v.promoted is False
    # winner_id falls back to top candidate when none accepted yet
    assert v.winner_id == "A"


def test_decision_marks_constants():
    assert DecisionMark.ACCEPT in DecisionMark.ALL
    assert DecisionMark.NEEDS_REPLAY in DecisionMark.ALL


# --- errors ------------------------------------------------------------

def test_bad_candidate_id():
    with pytest.raises(DecisionLedgerError):
        cand("", 0.5)
    with pytest.raises(DecisionLedgerError):
        cand("   ", 0.5)


def test_bad_score():
    with pytest.raises(DecisionLedgerError):
        cand("x", "high")
    with pytest.raises(DecisionLedgerError):
        cand("x", True)


def test_bad_rollout():
    with pytest.raises(DecisionLedgerError):
        Rollout("r", (), 0.0, True, True, True, True)
    with pytest.raises(DecisionLedgerError):
        Rollout("r", (cand("A", 0.5),), 0.0, "yes", True, True, True)


def test_bad_max_rollouts():
    with pytest.raises(DecisionLedgerError):
        DecisionLedger(max_rollouts=0)
    with pytest.raises(DecisionLedgerError):
        DecisionLedger(max_rollouts=300)


def test_record_wrong_type():
    led = DecisionLedger()
    with pytest.raises(DecisionLedgerError):
        led.record("not-a-rollout")
