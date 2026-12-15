"""Open-source pipeline sanitization core (S350).

Deterministic, offline, stdlib-only model of ECC's opensource-pipeline skill:
the safety gate that makes a private project safe to release publicly. The
skill chains three agents (forker, sanitizer, packager); its buildable core is
the **sanitizer scanner**, which runs seven categories and emits a PASS /
PASS WITH WARNINGS / FAIL verdict.

This module implements that scanner as pure functions over an in-memory
``{path: content}`` file map:

* **scan_secrets** / **scan_pii** / **scan_internal_refs** scan a file's text
  for credentials, personal data, and internal references;
* **check_dangerous_files** flags files that must never be published
  (``.env``, ``*.pem``, ``id_rsa``, ``credentials.json``, ...);
* **check_config** reports configuration-completeness warnings (a missing
  ``.env.example`` to parameterize secrets);
* **sanitize_scan** combines them into findings with a category and severity
  (CRITICAL / WARNING);
* **sanitize_verdict** turns the findings into PASS / PASS WITH WARNINGS / FAIL;
* **redact_secret** parameterizes a matched secret into a placeholder.

It is layered evidence, not a guarantee: the scanner fails closed on any
critical finding, and final release still needs a human review.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional

__all__ = [
    "SECRET_PATTERNS",
    "DANGEROUS_FILE_PATTERNS",
    "scan_secrets",
    "scan_pii",
    "scan_internal_refs",
    "check_dangerous_files",
    "check_config",
    "sanitize_scan",
    "sanitize_verdict",
    "redact_secret",
    "Finding",
]

# (compiled_pattern, label) - a CRITICAL secret/credential match.
SECRET_PATTERNS = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}"), "GitHub token"),
    (re.compile(r"xox[abprs]-[A-Za-z0-9-]{10,}"), "Slack token"),
    (re.compile(r"AIza[0-9A-Za-z_\-]{35}"), "Google API key"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"), "private key block"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"), "JWT"),
    (re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:]+:[^@\s]+@"), "connection string with credentials"),
    (
        re.compile(
            r"\b(?:api[_-]?key|apikey|secret|token|passwd|password|pwd)\b"
            r"\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{12,}",
            re.I,
        ),
        "inline secret assignment",
    ),
]

# PII patterns (CRITICAL).
PII_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "email address"),
    (re.compile(r"\b\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b"), "phone number"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "SSN"),
]

# Internal reference patterns (CRITICAL).
INTERNAL_PATTERNS = [
    (re.compile(r"/home/[A-Za-z0-9._-]+"), "local home path"),
    (re.compile(r"/Users/[A-Za-z0-9._-]+"), "local user path"),
    (re.compile(r"[A-Za-z]:\\(?:Users|home)"), "local Windows path"),
    (re.compile(r"\b[\w-]+(?:\.[\w-]+)*\.(?:internal|corp|local|intra)\b", re.I), "internal domain"),
]

# Files that must never be published.
DANGEROUS_FILE_PATTERNS = [
    re.compile(r"^\.env(\.|$)", re.I),
    re.compile(r"\.(?:pem|key|p12|pfx|ppk|kdbx|jks|der|crt|cer)$", re.I),
    re.compile(r"^id_(?:rsa|dsa|ecdsa|ed25519)$", re.I),
    re.compile(r"(?:^|/)(?:credentials|secret|secrets|\.htpasswd)\.json$", re.I),
    re.compile(r"^.*\.env$", re.I),
]


class Finding:
    """A single sanitization finding."""

    __slots__ = ("category", "severity", "file", "line", "detail")

    def __init__(self, category: str, severity: str, file: str,
                 line: Optional[int], detail: str) -> None:
        self.category = category
        self.severity = severity
        self.file = file
        self.line = line
        self.detail = detail

    def as_dict(self) -> Dict[str, object]:
        return {
            "category": self.category,
            "severity": self.severity,
            "file": self.file,
            "line": self.line,
            "detail": self.detail,
        }

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"Finding({self.category}/{self.severity}: {self.detail} in {self.file})"


def _scan_patterns(text: str, patterns: List[tuple]) -> List[dict]:
    hits: List[dict] = []
    for pattern, label in patterns:
        for match in pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            hits.append({"line": line, "label": label, "match": match.group(0)})
    return hits


def scan_secrets(text: str) -> List[dict]:
    """Return secret matches in a file's text as {line, label, match}."""
    return _scan_patterns(text, SECRET_PATTERNS)


def scan_pii(text: str) -> List[dict]:
    """Return PII matches in a file's text as {line, label, match}."""
    return _scan_patterns(text, PII_PATTERNS)


def scan_internal_refs(text: str) -> List[dict]:
    """Return internal-reference matches in a file's text as {line, label, match}."""
    return _scan_patterns(text, INTERNAL_PATTERNS)


def check_dangerous_files(paths: List[str]) -> List[str]:
    """Return paths that look like files that must never be published.

    ``.env.example`` (the parameterized template) is explicitly allowed.
    """
    flagged: List[str] = []
    for path in paths:
        if path.rstrip("/") == ".env.example":
            continue
        if any(pattern.search(path) for pattern in DANGEROUS_FILE_PATTERNS):
            flagged.append(path)
    return flagged


def check_config(files: Dict[str, str]) -> List[str]:
    """Return configuration-completeness warnings for the file map."""
    warnings: List[str] = []
    if not any(path == ".env.example" for path in files):
        warnings.append("Missing .env.example to parameterize secrets")
    return warnings


def _text_findings(category: str, path: str, text: str) -> List[Finding]:
    findings: List[Finding] = []
    for key, severity in (("secret", "CRITICAL"), ("pii", "CRITICAL"),
                          ("internal", "CRITICAL")):
        scanner = {"secret": scan_secrets, "pii": scan_pii,
                   "internal": scan_internal_refs}[key]
        for hit in scanner(text):
            findings.append(
                Finding(category, severity, path, hit["line"],
                        f"{hit['label']}: {hit['match']}")
            )
    return findings


def sanitize_scan(files: Dict[str, str]) -> List[Finding]:
    """Run all scan categories over ``{path: content}`` and return findings."""
    findings: List[Finding] = []
    for path in sorted(files):
        findings.extend(_text_findings("text", path, files[path]))
    for path in check_dangerous_files(list(files)):
        findings.append(
            Finding("dangerous-file", "CRITICAL", path, None,
                    "dangerous file that must not be published")
        )
    for warning in check_config(files):
        findings.append(Finding("config", "WARNING", "", None, warning))
    return findings


def sanitize_verdict(findings: List[Finding]) -> str:
    """Return PASS, PASS WITH WARNINGS, or FAIL for the findings."""
    critical = any(f.severity == "CRITICAL" for f in findings)
    warning = any(f.severity == "WARNING" for f in findings)
    if critical:
        return "FAIL"
    if warning:
        return "PASS WITH WARNINGS"
    return "PASS"


def redact_secret(match: str) -> str:
    """Parameterize a matched secret to a placeholder for safe release."""
    return "<REDACTED>"
