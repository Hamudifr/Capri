"""Tests for security_scan_patterns."""

import pytest

from capri_runtime import security_scan_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SCOPE, m.AREA_SECRETS, m.AREA_PERMISSIONS,
        m.AREA_HOOKS, m.AREA_AGENTS, m.AREA_REPORT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SCOPE", "AREA_SECRETS", "AREA_PERMISSIONS",
        "AREA_HOOKS", "AREA_AGENTS", "AREA_REPORT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Scan scope audits the config surface including CLAUDE.md, settings, MCP, hooks, and agents.') == m.AREA_SCOPE
    assert m.classify_pattern_area('Secret exposure finds hardcoded secrets and leaked credentials in config files.') == m.AREA_SECRETS
    assert m.classify_pattern_area('Permission risks flag overly permissive allow lists and missing deny lists.') == m.AREA_PERMISSIONS
    assert m.classify_pattern_area('Hook injection detects command injection and silent error suppression in hooks.') == m.AREA_HOOKS
    assert m.classify_pattern_area('Agent surface checks unrestricted tool access and prompt injection exposure.') == m.AREA_AGENTS
    assert m.classify_pattern_area('Report formats emit the scan in terminal, JSON, Markdown, or HTML with auto-fix.') == m.AREA_REPORT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SCOPE) == m.IDIOMS[m.AREA_SCOPE]
    assert m.select_idiom(m.AREA_SECRETS) == m.IDIOMS[m.AREA_SECRETS]
    assert m.select_idiom(m.AREA_PERMISSIONS) == m.IDIOMS[m.AREA_PERMISSIONS]
    assert m.select_idiom(m.AREA_HOOKS) == m.IDIOMS[m.AREA_HOOKS]
    assert m.select_idiom(m.AREA_AGENTS) == m.IDIOMS[m.AREA_AGENTS]
    assert m.select_idiom(m.AREA_REPORT) == m.IDIOMS[m.AREA_REPORT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('hardcoded secret written directly in a config file', ['secret_hardcoded'])),
        (('overly permissive wildcard allow list without deny rules', ['wildcard_allow'])),
        (('hook command built by interpolating untrusted input', ['hook_injection'])),
        (('agent definition granting unrestricted tool access', ['agent_overreach'])),
        (('hook silently suppressing errors without logging', ['silent_suppression'])),
        (('scan produces a report with no auto-fixable findings flagged', ['no_autofix_audit'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Audit every config surface: CLAUDE.md, settings, MCP, hooks, and agent definitions; Replace hardcoded secrets with environment variable references before anything else; Tighten wildcard permissions to scoped allow lists and deny lists; Check hooks for command injection, exfiltration, and silent error suppression; Restrict agent tool access and close prompt injection surface with explicit model specs; Emit the scan report in terminal, JSON, Markdown, or HTML depending on the consumer') == []


def test_review_is_frozen_dataclass():
    review = m.review_security_scan_code('Audit every config surface: CLAUDE.md, settings, MCP, hooks, and agent definitions; Replace hardcoded secrets with environment variable references before anything else; Tighten wildcard permissions to scoped allow lists and deny lists; Check hooks for command injection, exfiltration, and silent error suppression; Restrict agent tool access and close prompt injection surface with explicit model specs; Emit the scan report in terminal, JSON, Markdown, or HTML depending on the consumer')
    assert review.area == m.classify_pattern_area('Audit every config surface: CLAUDE.md, settings, MCP, hooks, and agent definitions; Replace hardcoded secrets with environment variable references before anything else; Tighten wildcard permissions to scoped allow lists and deny lists; Check hooks for command injection, exfiltration, and silent error suppression; Restrict agent tool access and close prompt injection surface with explicit model specs; Emit the scan report in terminal, JSON, Markdown, or HTML depending on the consumer')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_security_scan_code('Audit every config surface: CLAUDE.md, settings, MCP, hooks, and agent definitions; Replace hardcoded secrets with environment variable references before anything else; Tighten wildcard permissions to scoped allow lists and deny lists; Check hooks for command injection, exfiltration, and silent error suppression; Restrict agent tool access and close prompt injection surface with explicit model specs; Emit the scan report in terminal, JSON, Markdown, or HTML depending on the consumer')
    out = m.format_review(review)
    assert "# Security Scan Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['hardcoded secret written directly in a config file', 'overly permissive wildcard allow list without deny rules', 'hook command built by interpolating untrusted input', 'agent definition granting unrestricted tool access', 'hook silently suppressing errors without logging', 'scan produces a report with no auto-fixable findings flagged'])
    review = m.review_security_scan_code(code)
    assert set(review.anti_patterns) == {'wildcard_allow', 'agent_overreach', 'secret_hardcoded', 'hook_injection', 'no_autofix_audit', 'silent_suppression'}


def test_security_scan_patterns_scan_scope_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_scan_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_scan_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scan_patterns_secret_exposure_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_secret_exposure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_secret_exposure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scan_patterns_permission_risks_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_permission_risks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_permission_risks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scan_patterns_hook_injection_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_hook_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_hook_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scan_patterns_agent_surface_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_agent_surface_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_agent_surface_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scan_patterns_report_formats_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_report_formats_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_report_formats_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scan_patterns_anti_secret_hardcoded_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_anti_secret_hardcoded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_anti_secret_hardcoded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scan_patterns_anti_wildcard_allow_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_anti_wildcard_allow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_anti_wildcard_allow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scan_patterns_anti_hook_injection_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_anti_hook_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_anti_hook_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scan_patterns_anti_agent_overreach_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_anti_agent_overreach_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_anti_agent_overreach_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scan_patterns_anti_silent_suppression_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_anti_silent_suppression_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_anti_silent_suppression_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scan_patterns_anti_no_autofix_audit_decision():
    import capri_runtime.security_scan_patterns as m
    r1 = m.security_scan_patterns_anti_no_autofix_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scan_patterns_anti_no_autofix_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
