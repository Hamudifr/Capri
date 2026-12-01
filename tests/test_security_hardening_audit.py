"""Tests for capri_runtime.security_hardening_audit (S338)."""
import pytest

from capri_runtime.security_hardening_audit import (
    Control, SecurityAuditError, evaluate_control, hardening_audit,
)

DEBUG_OFF = Control("debug_off", "critical", "DEBUG is False", True)
SSL = Control("secure_ssl_redirect", "critical", "SSL redirect", True)
COOKIE = Control("secure_cookies", "high", "secure cookies", True)
HSTS = Control("hsts", "medium", "HSTS enabled", True)
XFRAME = Control("x_frame_options", "medium", "X-Frame-Options", True)
PWVAL = Control("password_validators", "high", "password validators", True)
OPT_REFERRER = Control("referrer_policy", "low", "referrer policy", False)
CONTROLS = (DEBUG_OFF, SSL, COOKIE, HSTS, XFRAME, PWVAL, OPT_REFERRER)


# --- control construction --------------------------------------------

def test_control_fields():
    assert DEBUG_OFF.severity == "critical"
    assert DEBUG_OFF.required is True
    assert OPT_REFERRER.required is False


def test_control_empty_name():
    with pytest.raises(SecurityAuditError):
        Control("", "high", "d")


def test_control_bad_severity():
    with pytest.raises(SecurityAuditError):
        Control("x", "bogus", "d")


def test_control_bad_required():
    with pytest.raises(SecurityAuditError):
        Control("x", "high", "d", required="yes")


def test_control_bad_description():
    with pytest.raises(SecurityAuditError):
        Control("x", "high", 5)


# --- evaluate_control ------------------------------------------------

def test_evaluate_pass():
    assert evaluate_control(DEBUG_OFF, True).status == "pass"


def test_evaluate_required_fail():
    s = evaluate_control(DEBUG_OFF, False)
    assert s.status == "fail"
    assert s.control.name == "debug_off"


def test_evaluate_optional_warn():
    assert evaluate_control(OPT_REFERRER, False).status == "warn"


def test_evaluate_bad_control():
    with pytest.raises(SecurityAuditError):
        evaluate_control("not-a-control", True)


def test_evaluate_bad_configured():
    with pytest.raises(SecurityAuditError):
        evaluate_control(DEBUG_OFF, "yes")


# --- hardening audit --------------------------------------------------

def test_secure_audit():
    settings = {c.name: True for c in CONTROLS}
    rep = hardening_audit(CONTROLS, settings)
    assert rep.verdict == "secure"
    assert rep.pass_count == 7 and rep.total == 7
    assert rep.score == 100.0
    assert rep.failed == () and rep.warned == ()


def test_hardening_needed_audit():
    settings = {c.name: True for c in CONTROLS}
    settings["hsts"] = False
    rep = hardening_audit(CONTROLS, settings)
    assert rep.verdict == "hardening-needed"
    assert [s.control.name for s in rep.failed] == ["hsts"]


def test_partial_audit():
    settings = {c.name: True for c in CONTROLS if c.required}
    rep = hardening_audit(CONTROLS, settings)
    assert rep.verdict == "partial"
    assert [s.control.name for s in rep.warned] == ["referrer_policy"]


def test_missing_setting_treated_as_unconfigured():
    rep = hardening_audit((DEBUG_OFF,), {})
    assert rep.verdict == "hardening-needed"


def test_score_percentage():
    settings = {c.name: True for c in CONTROLS}
    settings["hsts"] = False
    rep = hardening_audit(CONTROLS, settings)
    assert rep.score == round(6 / 7 * 100, 1)


def test_empty_controls():
    with pytest.raises(SecurityAuditError):
        hardening_audit([], {})


def test_duplicate_control():
    with pytest.raises(SecurityAuditError):
        hardening_audit([DEBUG_OFF, DEBUG_OFF], {"debug_off": True})


def test_bad_controls_type():
    with pytest.raises(SecurityAuditError):
        hardening_audit("not-controls", {})


def test_bad_settings_type():
    with pytest.raises(SecurityAuditError):
        hardening_audit([DEBUG_OFF], "not-settings")


def test_bad_setting_value():
    with pytest.raises(SecurityAuditError):
        hardening_audit([DEBUG_OFF], {"debug_off": "yes"})


def test_bad_control_element():
    with pytest.raises(SecurityAuditError):
        hardening_audit([DEBUG_OFF, "x"], {"debug_off": True})
