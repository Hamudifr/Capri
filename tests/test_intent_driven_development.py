"""Tests for capri_runtime.intent_driven_development (S331)."""
import pytest

from capri_runtime.intent_driven_development import (
    AcceptanceCriterion, IntentSpec, IntentSpecError, Priority, verify_spec,
)


def ac(cid, expected, priority=Priority.REQUIRED, verification="test"):
    return AcceptanceCriterion(
        id=cid, scenario="user logged in", action="click Export",
        expected=expected, verification=verification, priority=priority)


SPEC = IntentSpec(
    goal="Export dashboard data as CSV",
    criteria=(
        ac("AC-001", "browser downloads a file with columns [id, name, created_at]"),
        ac("AC-002", "the file name includes the current date"),
        ac("AC-003", "no rows belonging to other users appear",
           priority=Priority.OPTIONAL),
    ),
    in_scope=("filtered rows",),
    out_of_scope=("scheduled exports",),
    assumptions=("no PII in exported fields",),
)


# --- construction ------------------------------------------------------

def test_goal_and_boundaries():
    assert SPEC.goal == "Export dashboard data as CSV"
    assert SPEC.in_scope == ("filtered rows",)
    assert SPEC.out_of_scope == ("scheduled exports",)


def test_criterion_id_must_be_AC_NNN():
    with pytest.raises(IntentSpecError):
        AcceptanceCriterion("bad", "s", "a", "e")


def test_duplicate_ids_rejected():
    with pytest.raises(IntentSpecError):
        IntentSpec("g", (ac("AC-001", "e"), ac("AC-001", "e")))


def test_empty_criteria_rejected():
    with pytest.raises(IntentSpecError):
        IntentSpec("g", ())


def test_empty_goal_rejected():
    with pytest.raises(IntentSpecError):
        IntentSpec("", (ac("AC-001", "e"),))


def test_vague_expected_rejected():
    with pytest.raises(IntentSpecError):
        ac("AC-001", "the system works correctly")


def test_vague_verification_rejected():
    with pytest.raises(IntentSpecError):
        ac("AC-001", "a specific outcome", verification="check it securely")


def test_valid_word_not_flagged():
    # 'correct' is vague but 'corrected' is not a standalone token
    c = ac("AC-001", "the corrected file is downloaded")
    assert c.id == "AC-001"


def test_bad_priority_rejected():
    with pytest.raises(IntentSpecError):
        AcceptanceCriterion("AC-001", "s", "a", "e", priority="bogus")


def test_bad_scope_rejected():
    with pytest.raises(IntentSpecError):
        IntentSpec("g", (ac("AC-001", "e"),), in_scope=("a", 1))


# --- verification ------------------------------------------------------

def test_all_pass():
    rep = verify_spec(SPEC, {"AC-001": True, "AC-002": True, "AC-003": True})
    assert rep.verdict == "PASS"
    assert rep.is_pass
    assert rep.passed == ("AC-001", "AC-002", "AC-003")


def test_required_fail_is_fail():
    rep = verify_spec(SPEC, {"AC-001": False, "AC-002": True, "AC-003": True})
    assert rep.verdict == "FAIL"
    assert rep.failed == ("AC-001",)


def test_pending_is_partial():
    rep = verify_spec(SPEC, {"AC-001": True, "AC-002": "pending"})
    assert rep.verdict == "PARTIAL"
    assert rep.pending == ("AC-002", "AC-003")


def test_optional_fail_is_partial():
    rep = verify_spec(SPEC, {"AC-001": True, "AC-002": True, "AC-003": False})
    assert rep.verdict == "PARTIAL"
    assert rep.failed == ("AC-003",)


def test_missing_result_is_pending():
    rep = verify_spec(SPEC, {"AC-001": True})
    assert rep.pending == ("AC-002", "AC-003")
    assert rep.verdict == "PARTIAL"


def test_bad_result_value():
    with pytest.raises(IntentSpecError):
        verify_spec(SPEC, {"AC-001": "maybe"})


def test_bad_results_type():
    with pytest.raises(IntentSpecError):
        verify_spec(SPEC, "not-a-dict")


def test_bad_spec_type():
    with pytest.raises(IntentSpecError):
        verify_spec("not-a-spec", {})
