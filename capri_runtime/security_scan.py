"""Security scan core (S380).

Deterministic, stdlib-only model of ECC's security-scan skill: audit a
Claude Code configuration (``.claude/`` directory) for security
vulnerabilities, misconfigurations, and injection risks. The skill ships a
file-to-checks table, severity levels, and an interpretation guide; the
adoptable deterministic core is the **classification, grading, and finding
detection machinery**:

* ``FILE_TYPES`` / ``FILE_CHECKS`` -> the config file types and the checks
  that apply to each (CLAUDE.md, settings.json, mcp.json, hooks, agents);
* ``classify_file(path)`` -> the file type from its path;
* ``grade_from_score(score)`` / ``SEVERITY_GRADES`` -> the A–F grade from a
  numeric score;
* ``FINDING_PATTERNS`` / ``detect_findings(content, file_type)`` -> detected
  findings with severity, from content signals;
* ``ScanReport`` / ``scan_config(files)`` -> the scan report with a computed
  score and grade (critical/high/medium/info findings deduct from 100);
* ``format_report(report)`` -> render the report.

The AgentShield execution is external; classification, grading, and detection
are fully deterministic and testable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

__all__ = [
    "FILE_TYPES",
    "FILE_CHECKS",
    "SEVERITY_GRADES",
    "SEVERITY_LEVELS",
    "FINDING_PATTERNS",
    "classify_file",
    "grade_from_score",
    "detect_findings",
    "ScanReport",
    "scan_config",
    "format_report",
]

FILE_TYPES: List[str] = ["claude_md", "settings_json", "mcp_json", "hooks", "agents"]

# Checks that apply to each file type (from the skill's table).
FILE_CHECKS: Dict[str, List[str]] = {
    "claude_md": ["hardcoded_secrets", "auto_run_instructions", "prompt_injection"],
    "settings_json": ["overly_permissive_allow", "missing_deny_list", "dangerous_bypass"],
    "mcp_json": ["risky_mcp_server", "hardcoded_env_secrets", "npx_supply_chain"],
    "hooks": ["command_injection", "data_exfiltration", "silent_error_suppression"],
    "agents": ["unrestricted_tool_access", "prompt_injection_surface", "missing_model_spec"],
}

# Grade thresholds (score -> grade).
SEVERITY_GRADES: List[tuple] = [
    (90, "A"),
    (75, "B"),
    (60, "C"),
    (40, "D"),
    (0, "F"),
]

SEVERITY_LEVELS: List[str] = ["critical", "high", "medium", "info"]

# Finding pattern -> (signal, severity).
FINDING_PATTERNS: Dict[str, tuple] = {
    "hardcoded_secrets": ("api_key", "critical"),
    "bash_star_allow": ("bash(*)", "critical"),
    "command_injection": ("${file}", "critical"),
    "shell_mcp_server": ("shell", "critical"),
    "auto_run_instructions": ("always run", "high"),
    "missing_deny_list": ("deny", "high"),  # absence-based; see detect_findings
    "silent_error_suppression": ("2>/dev/null", "medium"),
    "npx_auto_install": ("npx -y", "medium"),
    "missing_mcp_description": ("description", "info"),
}

# Severity -> score deduction.
_SEVERITY_DEDUCTION: Dict[str, int] = {
    "critical": 25,
    "high": 15,
    "medium": 8,
    "info": 2,
}


def classify_file(path: str) -> str:
    """Classify a config file path into its file type."""
    lowered = path.lower()
    if "claude.md" in lowered:
        return "claude_md"
    if "settings.json" in lowered:
        return "settings_json"
    if "mcp.json" in lowered:
        return "mcp_json"
    if "hooks" in lowered:
        return "hooks"
    if "agents" in lowered:
        return "agents"
    return "unknown"


def grade_from_score(score: int) -> str:
    """Return the A–F grade for a numeric score (0–100)."""
    for threshold, grade in SEVERITY_GRADES:
        if score >= threshold:
            return grade
    return "F"


def detect_findings(content: str, file_type: str) -> List[Dict[str, str]]:
    """Detect findings in config content for a file type.

    Returns a list of ``{finding, severity}``. ``missing_deny_list`` is
    absence-based: it is flagged (high) for settings_json content that does
    not mention a deny list.
    """
    findings: List[Dict[str, str]] = []
    lowered = content.lower()
    for name, (signal, severity) in FINDING_PATTERNS.items():
        if name == "missing_deny_list":
            if file_type == "settings_json" and signal not in lowered:
                findings.append({"finding": name, "severity": severity})
            continue
        if signal in lowered:
            findings.append({"finding": name, "severity": severity})
    return findings


@dataclass(frozen=True, slots=True)
class ScanReport:
    """A deterministic security scan report."""

    findings: List[Dict[str, str]] = field(default_factory=list)
    score: int = 100
    grade: str = "A"


def scan_config(files: Dict[str, str]) -> ScanReport:
    """Scan a mapping of path -> content and produce the report.

    Starts at 100 and deducts per finding by severity, floored at 0; the
    grade is derived from the final score.
    """
    all_findings: List[Dict[str, str]] = []
    for path, content in files.items():
        file_type = classify_file(path)
        if file_type == "unknown":
            continue
        all_findings.extend(detect_findings(content, file_type))
    score = 100
    for f in all_findings:
        score -= _SEVERITY_DEDUCTION.get(f["severity"], 0)
    score = max(0, score)
    return ScanReport(findings=all_findings, score=score, grade=grade_from_score(score))


def format_report(report: ScanReport) -> str:
    """Render the security scan report."""
    lines = ["# Security Scan Report", ""]
    lines.append(f"- score: {report.score}/100")
    lines.append(f"- grade: {report.grade}")
    lines.append("")
    lines.append("## Findings")
    if report.findings:
        for f in report.findings:
            lines.append(f"  - [{f['severity']}] {f['finding']}")
    else:
        lines.append("  - none")
    return "\n".join(lines) + "\n"
