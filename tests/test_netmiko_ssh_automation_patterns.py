"""Tests for capri_runtime.netmiko_ssh_automation_patterns (S558)."""

import dataclasses

import pytest

from capri_runtime.netmiko_ssh_automation_patterns import (
    AREA_CONNECT, AREA_SECURITY, AREA_PARSE, AREA_CHANGE, AREA_VERIFY, AREA_MULTI,
    ANTI_PATTERNS, PATTERN_AREAS, NetmikoSshAutomationReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_netmiko_ssh_automation_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("connection pattern connecthandler", AREA_CONNECT),
    ("credential and secret management", AREA_SECURITY),
    ("command parsing textfsm", AREA_PARSE),
    ("change execution config mode", AREA_CHANGE),
    ("verification show command", AREA_VERIFY),
    ("multi-device threadpool", AREA_MULTI),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_connect():
    assert classify_pattern_area("unrelated") == AREA_CONNECT


@pytest.mark.parametrize("area", [AREA_CONNECT, AREA_SECURITY, AREA_PARSE, AREA_CHANGE, AREA_VERIFY, AREA_MULTI])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_CONNECT)


@pytest.mark.parametrize("anti,code", [
    ("default_credentials", "use default device credentials for the connection"),
    ("no_read_only_default", "default to config"),
    ("change_no_flag", "change without flag"),
    ("no_verification", "skip post-change verification"),
    ("secret_in_repo", "store secrets or keys in the repository"),
    ("single_device_assumption", "assume a single device type without parameters"),
    ("no_textfsm_fallback", "no textfsm fallback"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "default_credentials": "read credentials from the environment, not hardcoded",
        "no_read_only_default": "default to read-only commands",
        "change_no_flag": "gate changes behind an explicit apply flag",
        "no_verification": "verify with show commands after changes",
        "secret_in_repo": "read secrets from a vault, not the repository",
        "single_device_assumption": "pass device-specific parameters for each device type",
        "no_textfsm_fallback": "use textfsm templates for parsing",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_netmiko_ssh_automation_code("connection pattern connecthandler")
    assert isinstance(review, NetmikoSshAutomationReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_MULTI


def test_review_clean_code_no_anti_patterns():
    review = review_netmiko_ssh_automation_code("build connecthandler kwargs per device type")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_netmiko_ssh_automation_code("skip post-change verification")
    text = format_review(review)
    assert "Netmiko SSH Automation Review" in text
    assert review.area in text
    assert "no_verification" in text


def test_netmiko_ssh_automation_patterns_connection_pattern_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_connection_pattern_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_connection_pattern_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_connection_security_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_connection_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_connection_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_command_parsing_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_command_parsing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_command_parsing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_change_execution_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_change_execution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_change_execution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_verification_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_multi_device_patterns_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_multi_device_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_multi_device_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_anti_default_credentials_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_anti_default_credentials_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_anti_default_credentials_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_anti_no_read_only_default_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_anti_no_read_only_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_anti_no_read_only_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_anti_change_no_flag_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_anti_change_no_flag_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_anti_change_no_flag_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_anti_no_verification_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_anti_no_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_anti_no_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_anti_secret_in_repo_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_anti_secret_in_repo_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_anti_secret_in_repo_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_anti_single_device_assumption_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_anti_single_device_assumption_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_anti_single_device_assumption_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_netmiko_ssh_automation_patterns_anti_no_textfsm_fallback_decision():
    import capri_runtime.netmiko_ssh_automation_patterns as m
    r1 = m.netmiko_ssh_automation_patterns_anti_no_textfsm_fallback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.netmiko_ssh_automation_patterns_anti_no_textfsm_fallback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
