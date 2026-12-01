"""Tests for capri_runtime.click_path_audit (S322)."""
import pytest

from capri_runtime.click_path_audit import (
    Action, ClickPathAuditError, audit_handler,
)


def act(name, sets=None, resets=None):
    return Action(name, sets or {}, resets or {})


# --- sequential undo ---------------------------------------------------

def test_new_email_sequential_undo():
    t = audit_handler(
        "New Email button",
        (
            act("setComposeMode", sets={"composeMode": True}),
            act("selectThread", sets={"selectedThread": None},
                resets={"composeMode": False, "composeData": None}),
        ),
    )
    assert t.has_conflicts
    assert t.verdict == "BUG (sequential undo)"
    c = t.conflicts[0]
    assert c.pattern == "Sequential Undo"
    assert c.field == "composeMode"
    assert c.set_index == 0 and c.reset_index == 1
    assert t.final_state["composeMode"] is False


def test_clean_handler_is_ok():
    t = audit_handler(
        "Save button",
        (act("validate", sets={"valid": True}),
         act("persist", sets={"saved": True})),
    )
    assert not t.has_conflicts
    assert t.verdict == "OK"
    assert t.final_state == {"valid": True, "saved": True}


def test_reset_to_same_value_is_not_undo():
    t = audit_handler(
        "Toggle",
        (act("setFlag", sets={"on": True}), act("confirm", resets={"on": True})),
    )
    assert not t.has_conflicts


def test_multi_set_then_reset_uses_most_recent():
    t = audit_handler(
        "Flow",
        (act("a", sets={"x": 1}), act("b", sets={"x": 2}),
         act("c", resets={"x": None})),
    )
    assert t.has_conflicts
    assert t.conflicts[0].set_value == 2
    assert t.conflicts[0].reset_value is None
    assert t.final_state["x"] is None


def test_multiple_conflicts():
    t = audit_handler(
        "Multi",
        (act("a", sets={"x": 1, "y": 1}),
         act("b", resets={"x": None}), act("c", resets={"y": None})),
    )
    assert len(t.conflicts) == 2


# --- final-state simulation --------------------------------------------

def test_final_state_applies_sets_and_resets_in_order():
    t = audit_handler(
        "t",
        (act("a", sets={"a": 1}), act("b", sets={"b": 2}, resets={"a": None}),
         act("c", sets={"a": 9})),
    )
    assert t.final_state == {"a": 9, "b": 2}
    assert t.conflicts[0].set_index == 0 and t.conflicts[0].reset_index == 1


def test_reset_without_prior_set_is_not_undo():
    t = audit_handler(
        "t",
        (act("a", resets={"orphan": None}),),
    )
    assert not t.has_conflicts
    assert t.final_state == {"orphan": None}


# --- expected final / mismatch ----------------------------------------

def test_expected_final_mismatch():
    t = audit_handler(
        "New Email button",
        (act("setComposeMode", sets={"composeMode": True}),
         act("selectThread", resets={"composeMode": False})),
        expected_final={"composeMode": True},
    )
    patterns = {(c.pattern, c.field) for c in t.conflicts}
    assert ("Final-state mismatch", "composeMode") in patterns
    assert ("Sequential Undo", "composeMode") in patterns


def test_expected_final_match():
    t = audit_handler(
        "Save",
        (act("persist", sets={"saved": True}),),
        expected_final={"saved": True},
    )
    assert not t.has_conflicts


def test_expected_final_missing_field():
    t = audit_handler(
        "Save",
        (act("persist", sets={"saved": True}),),
        expected_final={"saved": True, "extra": 5},
    )
    assert any(c.pattern == "Final-state mismatch" and c.field == "extra"
               for c in t.conflicts)


# --- trace / errors ----------------------------------------------------

def test_steps_recorded_in_order():
    t = audit_handler(
        "t", (act("a"), act("b"), act("c")))
    assert [s.name for s in t.steps] == ["a", "b", "c"]
    assert [s.index for s in t.steps] == [0, 1, 2]


def test_conflict_str_sequential_undo():
    c = audit_handler(
        "t", (act("a", sets={"x": 1}), act("b", resets={"x": None}))
    ).conflicts[0]
    assert c.pattern == "Sequential Undo"
    assert "x" in str(c)


def test_bad_touchpoint():
    with pytest.raises(ClickPathAuditError):
        audit_handler("", (act("a"),))
    with pytest.raises(ClickPathAuditError):
        audit_handler("   ", (act("a"),))


def test_bad_calls():
    with pytest.raises(ClickPathAuditError):
        audit_handler("t", ())
    with pytest.raises(ClickPathAuditError):
        audit_handler("t", "nope")
    with pytest.raises(ClickPathAuditError):
        audit_handler("t", ("not-an-action",))


def test_bad_action_name():
    with pytest.raises(ClickPathAuditError):
        act("")


def test_bad_effect_maps():
    with pytest.raises(ClickPathAuditError):
        act("a", sets={"": 1})
    with pytest.raises(ClickPathAuditError):
        act("a", sets=["not-a-dict"])
    with pytest.raises(ClickPathAuditError):
        act("a", resets={"ok": 1, "": 2})


def test_bad_expected_final():
    with pytest.raises(ClickPathAuditError):
        audit_handler("t", (act("a"),), expected_final=["no"])
    with pytest.raises(ClickPathAuditError):
        audit_handler("t", (act("a"),), expected_final={"": 1})
