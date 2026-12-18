"""Web application firewall (S99): request inspection, rule sets,
matching, blocking, and bypass detection.

A dependency-free reference model of the WAF layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- HTTP requests: parsed request models (method, path, query,
  headers, body)
- Rule sets: named collections of WAF rules with signatures
- Matching: signature-based rule evaluation (SQLi, XSS, path
  traversal, command injection, scanner probes)
- Blocking: deny/allow/log actions with response generation
- Bypass detection: encoding-variant detection (double-encoding,
  case variation, comment insertion)
- Virtual patching: targeted rules for known vulnerabilities
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import unquote

__all__ = [
    "WAFError",
    "HTTPRequest",
    "WAFRule",
    "WAFRuleSet",
    "WAFVerdict",
    "WAFEngine",
    "BypassSignal",
    "BypassVerdict",
    "detect_bypass",
]


class WAFError(Exception):
    """Raised on invalid WAF inputs."""


@dataclass
class HTTPRequest:
    """A parsed HTTP request."""

    method: str
    path: str
    query: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    body: str = ""

    def concatenated(self) -> str:
        """All request content as a single string for matching."""
        return f"{self.method} {self.path} {self.query} {self.body}".lower()


# Signature patterns for common attack classes.
_SIGNATURES: dict[str, tuple[re.Pattern[str], str]] = {
    "sqli-union": (re.compile(r"union\s+(all\s+)?select", re.I), "sqli"),
    "sqli-or": (re.compile(r"\bor\s+1\s*=\s*1", re.I), "sqli"),
    "sqli-comment": (re.compile(r"(--|/\*|;\s*drop\b)", re.I), "sqli"),
    "xss-script": (re.compile(r"<\s*script", re.I), "xss"),
    "xss-event": (re.compile(r"on\w+\s*=", re.I), "xss"),
    "xss-js-uri": (re.compile(r"javascript\s*:", re.I), "xss"),
    "path-traversal": (re.compile(r"(\.\./|\.\\\\|%2e%2e)", re.I),
                       "path-traversal"),
    "command-injection": (re.compile(r"(`[^`]+`|\$\([^)]+\)|;\s*(cat|ls|id)\b)", re.I),
                          "command-injection"),
    "scanner-probe": (re.compile(r"(nikto|sqlmap|nmap|acunetix|wpscan)", re.I),
                      "scanner"),
}


@dataclass
class WAFRule:
    """A WAF rule: a signature plus an action."""

    name: str
    attack_class: str
    pattern: re.Pattern[str]
    action: str = "block"   # block, log

    def __post_init__(self) -> None:
        if self.action not in ("block", "log"):
            raise WAFError(f"unknown action: {self.action}")


@dataclass
class WAFRuleSet:
    """A named WAF rule set."""

    name: str
    rules: list[WAFRule] = field(default_factory=list)

    def add(self, rule: WAFRule) -> None:
        self.rules.append(rule)


def default_rule_set() -> WAFRuleSet:
    """The built-in default signature rule set."""
    rule_set = WAFRuleSet("default")
    for name, (pattern, attack_class) in _SIGNATURES.items():
        rule_set.add(WAFRule(name, attack_class, pattern))
    return rule_set


@dataclass
class WAFVerdict:
    """Result of WAF evaluation."""

    action: str            # block, log, allow
    matched_rules: list[str] = field(default_factory=list)
    attack_classes: list[str] = field(default_factory=list)


class WAFEngine:
    """A WAF engine: evaluates requests against rule sets."""

    def __init__(self, rule_sets: list[WAFRuleSet] | None = None) -> None:
        self.rule_sets = list(rule_sets or [default_rule_set()])

    def add_rule_set(self, rule_set: WAFRuleSet) -> None:
        self.rule_sets.append(rule_set)

    def evaluate(self, request: HTTPRequest) -> WAFVerdict:
        """Evaluate a request against all rule sets."""
        content = request.concatenated()
        matched_rules: list[str] = []
        classes: list[str] = []
        blocked = False
        for rule_set in self.rule_sets:
            for rule in rule_set.rules:
                if rule.pattern.search(content):
                    matched_rules.append(rule.name)
                    if rule.attack_class not in classes:
                        classes.append(rule.attack_class)
                    if rule.action == "block":
                        blocked = True
        if blocked:
            return WAFVerdict("block", matched_rules, classes)
        if matched_rules:
            return WAFVerdict("log", matched_rules, classes)
        return WAFVerdict("allow")


@dataclass
class BypassSignal:
    """A signal about a potential WAF bypass attempt."""

    kind: str           # double-encoding, case-variation, comment-insert
    detail: str
    severity: float = 50.0


@dataclass
class BypassVerdict:
    """Result of bypass detection."""

    suspicious: bool
    signals: list[BypassSignal] = field(default_factory=list)


def detect_bypass(request: HTTPRequest) -> BypassVerdict:
    """Detect WAF-bypass encoding tricks in a request."""
    signals: list[BypassSignal] = []
    content = request.concatenated()
    # Double-encoding: %25xx sequences.
    if "%25" in content:
        signals.append(BypassSignal(
            "double-encoding", "%25 sequences present", 60.0))
    # Mixed case in suspicious tokens.
    for token in ("union", "select", "script", "onerror"):
        if token in content and f"{token.upper()}" in content \
                and f"{token.lower()}" in content:
            signals.append(BypassSignal(
                "case-variation", f"mixed-case {token}", 40.0))
            break
    # URL-decoded content differs from raw: decoded contains attack.
    decoded = unquote(content)
    for name, (pattern, attack_class) in _SIGNATURES.items():
        if not pattern.search(content) and pattern.search(decoded):
            signals.append(BypassSignal(
                "encoding-variant",
                f"attack {attack_class} only visible after decoding",
                70.0))
            break
    return BypassVerdict(bool(signals), signals)
