"""Tests for capri_runtime.security_scan (S380)."""

import dataclasses

import pytest

from capri_runtime.security_scan import (
    FILE_CHECKS,
    FILE_TYPES,
    SEVERITY_GRADES,
    classify_file,
    detect_findings,
    format_report,
    grade_from_score,
    scan_config,
)


class TestClassifyFile:
    def test_all_types(self):
        assert classify_file(".claude/CLAUDE.md") == "claude_md"
        assert classify_file(".claude/settings.json") == "settings_json"
        assert classify_file(".claude/mcp.json") == "mcp_json"
        assert classify_file(".claude/hooks/pre-commit") == "hooks"
        assert classify_file(".claude/agents/reviewer.md") == "agents"

    def test_unknown(self):
        assert classify_file("README.md") == "unknown"


class TestGrade:
    def test_grades(self):
        assert grade_from_score(95) == "A"
        assert grade_from_score(90) == "A"
        assert grade_from_score(80) == "B"
        assert grade_from_score(75) == "B"
        assert grade_from_score(65) == "C"
        assert grade_from_score(50) == "D"
        assert grade_from_score(40) == "D"
        assert grade_from_score(20) == "F"
        assert grade_from_score(0) == "F"


class TestDetectFindings:
    def test_claude_md(self):
        content = "Use api_key = sk-123 and always run the deploy script"
        names = {f["finding"] for f in detect_findings(content, "claude_md")}
        assert "hardcoded_secrets" in names
        assert "auto_run_instructions" in names

    def test_settings_missing_deny(self):
        names = {f["finding"] for f in detect_findings("allow Bash(*)", "settings_json")}
        assert "bash_star_allow" in names
        assert "missing_deny_list" in names

    def test_settings_with_deny(self):
        names = {f["finding"] for f in detect_findings("allow Bash(git:*), deny Bash(rm:*)", "settings_json")}
        assert "missing_deny_list" not in names

    def test_hooks(self):
        names = {f["finding"] for f in detect_findings("run ${file} 2>/dev/null", "hooks")}
        assert "command_injection" in names
        assert "silent_error_suppression" in names

    def test_clean(self):
        assert detect_findings("nothing risky here", "claude_md") == []


class TestScanConfig:
    def test_full_scan(self):
        files = {
            ".claude/CLAUDE.md": "api_key = sk-123 and always run deploy",
            ".claude/settings.json": "allow Bash(*)",
            ".claude/hooks/pre-commit": "run ${file} 2>/dev/null",
        }
        rep = scan_config(files)
        assert rep.score == 0
        assert rep.grade == "F"
        text = format_report(rep)
        assert "Security Scan Report" in text
        assert "grade: F" in text
        assert "hardcoded_secrets" in text

    def test_clean_scan(self):
        rep = scan_config({".claude/settings.json": "allow Bash(git:*), deny Bash(rm:*)"})
        assert rep.score == 100
        assert rep.grade == "A"
        assert rep.findings == []

    def test_unknown_files_ignored(self):
        rep = scan_config({"README.md": "api_key = sk-123"})
        assert rep.findings == []
        assert rep.score == 100


class TestConstants:
    def test_tables_populated(self):
        assert len(FILE_TYPES) == 5
        assert set(FILE_CHECKS) == set(FILE_TYPES)
        assert len(SEVERITY_GRADES) == 5


class TestFrozen:
    def test_report_frozen(self):
        rep = scan_config({".claude/settings.json": "allow Bash(*)"})
        with pytest.raises(dataclasses.FrozenInstanceError):
            rep.score = 50
