"""Tests for capri_runtime.gateguard (S327)."""
import pytest

from capri_runtime.gateguard import (
    GateAction, GateGuard, GateGuardError, TargetClass, classify_target,
)


# --- three-stage gate --------------------------------------------------

def test_first_edit_denied():
    g = GateGuard()
    v = g.evaluate("Edit", "src/app.py")
    assert v.action == GateAction.DENY
    assert v.questions == ("importers", "public-api", "data-schema",
                           "quote-instruction")


def test_facts_presented_allows_and_clears():
    g = GateGuard()
    v = g.evaluate("Edit", "src/app.py", facts_presented=True)
    assert v.action == GateAction.ALLOW
    assert "src/app.py" in g.cleared


def test_second_edit_after_clear_allowed():
    g = GateGuard()
    g.evaluate("Edit", "src/app.py", facts_presented=True)
    v = g.evaluate("Edit", "src/app.py")
    assert v.action == GateAction.ALLOW


def test_non_gated_tool_always_allowed():
    g = GateGuard()
    assert g.evaluate("Read", "src/app.py").action == GateAction.ALLOW
    assert g.evaluate("Grep", "src/app.py").action == GateAction.ALLOW


def test_write_and_bash_are_gated():
    g = GateGuard()
    assert g.evaluate("Write", "new.py").action == GateAction.DENY
    assert g.evaluate("Bash", "ls").action == GateAction.DENY


def test_clear_then_evaluate():
    g = GateGuard()
    g.clear("src/app.py")
    assert g.evaluate("Edit", "src/app.py").action == GateAction.ALLOW


# --- classification ----------------------------------------------------

def test_classify_instruction():
    assert classify_target("CLAUDE.md") == TargetClass.INSTRUCTION
    assert classify_target("skills/foo/SKILL.md") == TargetClass.INSTRUCTION
    assert classify_target("docs/x.mdc") == TargetClass.INSTRUCTION


def test_classify_test():
    assert classify_target("a/b/x.test.ts") == TargetClass.TEST
    assert classify_target("tests/test_foo.py") == TargetClass.TEST
    assert classify_target("foo_test.py") == TargetClass.TEST


def test_classify_data():
    assert classify_target("data/config.json") == TargetClass.DATA
    assert classify_target("data/config.yaml") == TargetClass.DATA


def test_classify_code():
    assert classify_target("src/app.py") == TargetClass.CODE
    assert classify_target("src/app.go") == TargetClass.CODE


def test_classify_other():
    assert classify_target("README.md") == TargetClass.OTHER
    assert classify_target("notes.txt") == TargetClass.OTHER


def test_required_questions_by_class():
    g = GateGuard()
    assert g.required_questions("data/x.json") == ("data-schema",
                                                   "quote-instruction")
    assert g.required_questions("a.test.ts") == ("quote-instruction",)
    assert g.required_questions("CLAUDE.md") == ("quote-instruction",)


# --- bounding / errors -------------------------------------------------

def test_cleared_bounded():
    g = GateGuard(max_cleared=2)
    for t in ("a.py", "b.py", "c.py"):
        g.clear(t)
    assert len(g.cleared) == 2
    assert "c.py" in g.cleared


def test_verdict_allowed_property():
    g = GateGuard()
    assert g.evaluate("Read", "x").allowed
    assert not g.evaluate("Edit", "x.py").allowed


def test_bad_classify():
    with pytest.raises(GateGuardError):
        classify_target("")


def test_bad_max_cleared():
    with pytest.raises(GateGuardError):
        GateGuard(max_cleared=0)
    with pytest.raises(GateGuardError):
        GateGuard(max_cleared=2000)


def test_bad_evaluate():
    g = GateGuard()
    with pytest.raises(GateGuardError):
        g.evaluate("", "x.py")
    with pytest.raises(GateGuardError):
        g.evaluate("Edit", "")


def test_bad_clear():
    g = GateGuard()
    with pytest.raises(GateGuardError):
        g.clear("")
