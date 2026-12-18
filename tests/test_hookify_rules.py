"""Tests for capri_runtime.hookify_rules (S343)."""
import pytest

from capri_runtime.hookify_rules import (
    HookifyError,
    Condition,
    is_catastrophic,
    matches_condition,
    evaluate_rule,
    parse_markdown_rule,
    parse_rule,
    primary_field,
    validate_pattern,
)


# --- primary_field / pattern validation ------------------------------

def test_primary_fields():
    assert primary_field("bash") == "command"
    assert primary_field("file") == "new_text"
    assert primary_field("prompt") == "user_prompt"
    assert primary_field("stop") is None
    assert primary_field("all") is None


def test_primary_field_bad_event():
    with pytest.raises(HookifyError):
        primary_field("nope")


def test_is_catastrophic():
    assert is_catastrophic(r"(a+)+")
    assert is_catastrophic(r"(a*)*")
    assert not is_catastrophic(r"rm\s+-rf")


def test_validate_pattern_ok():
    validate_pattern(r"rm\s+-rf")  # no exception


def test_validate_pattern_catastrophic():
    with pytest.raises(HookifyError):
        validate_pattern(r"(a+)+")


def test_validate_pattern_bad_regex():
    with pytest.raises(HookifyError):
        validate_pattern("(")


def test_validate_pattern_non_string():
    with pytest.raises(HookifyError):
        validate_pattern(123)


# --- parse_rule / HookRule -------------------------------------------

def test_pattern_rule_match():
    rule = parse_rule("block-rm", True, "bash", "block", "Dangerous",
                      pattern=r"rm\s+-rf")
    res = evaluate_rule(rule, {"command": "rm -rf /tmp/x"})
    assert res.triggered and res.action == "block" and res.message == "Dangerous"


def test_pattern_rule_no_match():
    rule = parse_rule("block-rm", True, "bash", "block", "Dangerous",
                      pattern=r"rm\s+-rf")
    assert not evaluate_rule(rule, {"command": "ls -la"}).triggered


def test_warn_default_action():
    rule = parse_rule("warn-sudo", True, "bash", "warn", "sudo",
                      pattern=r"sudo\s+")
    assert evaluate_rule(rule, {"command": "sudo rm x"}).action == "warn"


def test_disabled_rule_never_triggers():
    rule = parse_rule("off", False, "bash", "block", "no", pattern=r".*")
    assert not evaluate_rule(rule, {"command": "anything"}).triggered


def test_file_event_matches_new_text():
    rule = parse_rule("block-eval", True, "file", "block", "no eval",
                      pattern=r"eval\(")
    assert evaluate_rule(
        rule, {"file_path": "a.py", "new_text": "eval('x')"}).triggered
    assert not evaluate_rule(
        rule, {"file_path": "a.py", "new_text": "safe"}).triggered


def test_prompt_event():
    rule = parse_rule("p", True, "prompt", "warn", "m", pattern=r"deploy")
    assert evaluate_rule(rule, {"user_prompt": "deploy now"}).triggered


def test_stop_event_empty_target():
    rule = parse_rule("s", True, "stop", "warn", "done", pattern=r".*")
    assert evaluate_rule(rule, {}).triggered


def test_all_event_concatenates_context():
    rule = parse_rule("a", True, "all", "warn", "m", pattern=r"secret")
    assert evaluate_rule(
        rule, {"command": "x", "user_prompt": "the secret is"}).triggered


def test_bad_name():
    with pytest.raises(HookifyError):
        parse_rule("bad name!", True, "bash", "block", "m", pattern=r"x")


def test_bad_event():
    with pytest.raises(HookifyError):
        parse_rule("x", True, "nosuch", "block", "m", pattern=r"x")


def test_bad_action():
    with pytest.raises(HookifyError):
        parse_rule("x", True, "bash", "explode", "m", pattern=r"x")


def test_empty_message():
    with pytest.raises(HookifyError):
        parse_rule("x", True, "bash", "block", "")


def test_needs_pattern_or_conditions():
    with pytest.raises(HookifyError):
        parse_rule("x", True, "bash", "block", "m")


def test_empty_name():
    with pytest.raises(HookifyError):
        parse_rule("", True, "bash", "block", "m", pattern=r"x")


# --- conditions / operators ------------------------------------------

def test_conditions_all_must_match():
    rule = parse_rule(
        "warn-env", True, "file", "warn", "check",
        conditions=(Condition("file_path", "regex_match", r"\.env$"),
                    Condition("new_text", "contains", "API_KEY")),
    )
    assert evaluate_rule(
        rule, {"file_path": ".env", "new_text": "API_KEY=1"}).triggered
    assert not evaluate_rule(
        rule, {"file_path": ".env", "new_text": "safe"}).triggered
    assert not evaluate_rule(
        rule, {"file_path": "app.py", "new_text": "API_KEY=1"}).triggered


def test_operators():
    def triggers(op, val, pat):
        return evaluate_rule(
            parse_rule("o", True, "bash", "warn", "m",
                       conditions=(Condition("command", op, pat),)),
            {"command": val}).triggered
    assert triggers("contains", "hello world", "world")
    assert not triggers("contains", "hello", "world")
    assert triggers("equals", "abc", "abc")
    assert not triggers("equals", "abcd", "abc")
    assert triggers("not_contains", "hello", "world")
    assert not triggers("not_contains", "hello world", "world")
    assert triggers("starts_with", "abcdef", "abc")
    assert not triggers("starts_with", "xabc", "abc")
    assert triggers("ends_with", "abcdef", "def")
    assert not triggers("ends_with", "defabc", "def")
    assert triggers("regex_match", "rm -rf x", r"rm\s+-rf")


def test_missing_field_never_matches():
    rule = parse_rule("m", True, "file", "warn", "m",
                      conditions=(Condition("file_path", "contains", "x"),))
    assert not evaluate_rule(rule, {}).triggered


def test_matches_condition_missing():
    cond = Condition("f", "contains", "x")
    assert not matches_condition(None, cond)
    assert matches_condition("abcx", cond)


def test_bad_operator():
    with pytest.raises(HookifyError):
        Condition("f", "nope", "p")


def test_empty_condition_field():
    with pytest.raises(HookifyError):
        Condition("", "contains", "x")


# --- markdown parsing ------------------------------------------------

MD_CONDITIONS = """---
name: warn-env-api-keys
enabled: true
event: file
action: warn
conditions:
  - field: file_path
    operator: regex_match
    pattern: \\.env$
  - field: new_text
    operator: contains
    pattern: API_KEY
---

You're adding an API key to a .env file.
"""


def test_parse_markdown_conditions():
    r = parse_markdown_rule(MD_CONDITIONS)
    assert r.name == "warn-env-api-keys"
    assert r.enabled is True
    assert r.event == "file"
    assert r.action == "warn"
    assert len(r.conditions) == 2
    assert evaluate_rule(r, {"file_path": ".env", "new_text": "API_KEY=1"}).triggered
    assert r.message.startswith("You're adding an API key")


def test_parse_markdown_scalar():
    md = "---\nname: block-rm\nenabled: true\nevent: bash\npattern: rm\\s+-rf\n---\nDanger\n"
    r = parse_markdown_rule(md)
    assert r.pattern == r"rm\s+-rf"
    assert evaluate_rule(r, {"command": "rm -rf /"}).triggered


def test_parse_markdown_defaults_action_warn():
    md = "---\nname: x\nenabled: true\nevent: bash\npattern: foo\n---\nmsg\n"
    assert parse_markdown_rule(md).action == "warn"


def test_parse_markdown_no_frontmatter():
    with pytest.raises(HookifyError):
        parse_markdown_rule("no frontmatter")


def test_parse_markdown_unclosed():
    with pytest.raises(HookifyError):
        parse_markdown_rule("---\nname: x\n")


def test_parse_markdown_missing_name():
    with pytest.raises(HookifyError):
        parse_markdown_rule("---\nenabled: true\nevent: bash\n---\n")


def test_parse_markdown_missing_enabled():
    with pytest.raises(HookifyError):
        parse_markdown_rule("---\nname: x\nevent: bash\n---\n")


def test_parse_markdown_missing_event():
    with pytest.raises(HookifyError):
        parse_markdown_rule("---\nname: x\nenabled: true\n---\nm")


def test_parse_markdown_bad_enabled():
    with pytest.raises(HookifyError):
        parse_markdown_rule("---\nname: x\nenabled: yes\nevent: bash\n---\nm")


def test_parse_markdown_no_pattern_or_conditions():
    with pytest.raises(HookifyError):
        parse_markdown_rule("---\nname: x\nenabled: true\nevent: bash\n---\nm")
