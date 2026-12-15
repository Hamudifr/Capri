"""Tests for the click patterns core (S817)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.click_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.click_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.click_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.click_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.click_patterns import detect_anti_pattern
    cases = {
        "command_without_help": ("the cli defines a command without a help docstring", "the cli defines a command with a docstring present"),
        "group_without_subcommand": ("the cli defines a group has no subcommands at all", "the cli defines a group with subcommands registered"),
        "option_without_default": ("the cli adds an option without a default value", "the cli ensures a default set on option for each flag"),
        "unvalidated_input": ("the command uses input used without validation", "the command ensures input validated before use"),
        "inconsistent_option_names": ("the cli has option names inconsistent across subcommands", "the cli keeps option names consistent across subcommands"),
        "unhandled_abort": ("the command lets an abort raised without handling crash", "the command ensures the abort handled gracefully"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_click_commands_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_commands_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_commands_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_groups_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_groups_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_groups_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_options_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_options_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_options_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_arguments_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_arguments_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_arguments_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_prompts_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_prompts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_prompts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_help_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_help_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_help_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_context_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_anti_command_without_help_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_anti_command_without_help_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_anti_command_without_help_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_anti_group_without_subcommand_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_anti_group_without_subcommand_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_anti_group_without_subcommand_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_anti_option_without_default_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_anti_option_without_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_anti_option_without_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_anti_unvalidated_input_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_anti_unvalidated_input_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_anti_unvalidated_input_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_anti_inconsistent_option_names_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_anti_inconsistent_option_names_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_anti_inconsistent_option_names_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_anti_unhandled_abort_decision():
    import capri_runtime.click_patterns as m
    r1 = m.click_anti_unhandled_abort_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_anti_unhandled_abort_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.click_patterns import plan_cli, format_plan, PATTERN_AREAS
    plan = plan_cli("a cli tool", command="run", group="domain", option="flag", argument="required", prompt="confirm", help_kind="long", context="shared")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "Click CLI Plan" in format_plan(plan)
