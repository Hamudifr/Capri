"""Security Bounty Hunter patterns core (S552).

Deterministic, stdlib-only model of ECC's `security-bounty-hunter`
skill: security vulnerability triage workflow for bug bounty hunting,
responsible disclosure programs, and vulnerability discovery across
web, API, mobile, and infrastructure targets — the no-auth
surface-discovery playbook, attack classes, triage, and safe
disclosure. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> bounty area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (skip list ignored, no program scope, semgrep skipped,
  direct exfiltration in report, no severity, no reproduction);
* ``SecurityBountyHunterReview`` / ``review_security_bounty_hunter_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PROGRAM", "AREA_SURFACE", "AREA_CLASS", "AREA_TRIAGE", "AREA_REPORT", "AREA_DISCLOSURE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SecurityBountyHunterReview", "review_security_bounty_hunter_code", "format_review",
"security_bounty_hunter_patterns_program_scope_decision", "security_bounty_hunter_patterns_surface_discovery_decision", "security_bounty_hunter_patterns_attack_classes_decision", "security_bounty_hunter_patterns_triage_decision", "security_bounty_hunter_patterns_report_writing_decision", "security_bounty_hunter_patterns_responsible_disclosure_decision", "security_bounty_hunter_patterns_anti_skip_list_ignored_decision", "security_bounty_hunter_patterns_anti_no_program_scope_decision", "security_bounty_hunter_patterns_anti_semgrep_skipped_decision", "security_bounty_hunter_patterns_anti_direct_exfiltration_report_decision", "security_bounty_hunter_patterns_anti_no_severity_decision", "security_bounty_hunter_patterns_anti_no_reproduction_decision", ]

AREA_PROGRAM = "program_scope"
AREA_SURFACE = "surface_discovery"
AREA_CLASS = "attack_classes"
AREA_TRIAGE = "triage"
AREA_REPORT = "report_writing"
AREA_DISCLOSURE = "responsible_disclosure"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PROGRAM: "Program scope: confirm the program, in-scope targets, out-of-scope list, and rules",
    AREA_SURFACE: "Surface discovery: enumerate web, API, mobile, infrastructure surfaces for unauthenticated issues",
    AREA_CLASS: "Attack classes: SSRF, path traversal, prototype pollution, unauth access, auth bypass, IDOR",
    AREA_TRIAGE: "Triage: confirm impact with a safe proof, prioritize by exploitability",
    AREA_REPORT: "Report writing: description, impact, evidence, remediation, severity",
    AREA_DISCLOSURE: "Responsible disclosure: report to the program, no public disclosure without notice",
}

IDIOMS: Dict[str, str] = {
    AREA_PROGRAM: "Confirm the program scope and skip list before testing",
    AREA_SURFACE: "Discover unauthenticated surfaces across web, API, mobile, and infra",
    AREA_CLASS: "Test attack classes that match the discovered surface",
    AREA_TRIAGE: "Confirm impact safely and prioritize by exploitability",
    AREA_REPORT: "Write reports with description, impact, evidence, and remediation",
    AREA_DISCLOSURE: "Disclose through the program before public disclosure",
}


def _skip_list_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(skip.?list|out.?of.?scope)", code)) and bool(
        re.search(r"(?i)(ignore.*skip.*list|skip.*list.*ignored|skip.*list.*not.*read|ignore.*out.*of.*scope)", code)
    ) and not bool(re.search(r"(?i)(check.*skip.*list|honor.*skip|respect.*out.*of.*scope)", code))


def _no_program_scope(code: str) -> bool:
    return bool(re.search(r"(?i)(program|scope|target)", code)) and bool(
        re.search(r"(?i)(test.*without.*program.*scope|no.*scope.*check|ignore.*program.*scope)", code)
    ) and not bool(re.search(r"(?i)(confirm.*scope|program.*scope.*checked|in.*scope)", code))


def _semgrep_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(semgrep|triage)", code)) and bool(
        re.search(r"(?i)(skip.*semgrep|semgrep.*skipped|semgrep.*omitted|triage.*without.*semgrep)", code)
    ) and not bool(re.search(r"(?i)(run.*semgrep|semgrep.*scan|semgrep.*config)", code))


def _direct_exfiltration_report(code: str) -> bool:
    return bool(re.search(r"(?i)(exfiltrate|evidence|proof)", code)) and bool(
        re.search(r"(?i)(exfiltrate.*data.*in.*report|exfiltrate.*proof|direct.*exfiltration.*report)", code)
    ) and not bool(re.search(r"(?i)(mask.*data|sanitize.*proof|redact.*evidence|minimal.*proof)", code))


def _no_severity(code: str) -> bool:
    return bool(re.search(r"(?i)(report|severity)", code)) and bool(
        re.search(r"(?i)(report.*without.*severity|no.*severity.*rating|severity.*omitted)", code)
    ) and not bool(re.search(r"(?i)(with.*severity|severity.*rating.*included|priority.*rating)", code))


def _no_reproduction(code: str) -> bool:
    return bool(re.search(r"(?i)(report|repro|evidence)", code)) and bool(
        re.search(r"(?i)(report.*without.*reproduction|no.*repro.*steps|repro.*omitted|evidence.*omitted)", code)
    ) and not bool(re.search(r"(?i)(with.*repro|repro.*steps|repro.*steps.*included)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "skip_list_ignored": "Ignoring the program skip list",
    "no_program_scope": "Testing without confirming program scope",
    "semgrep_skipped": "Skipping semgrep triage where it applies",
    "direct_exfiltration_report": "Including real exfiltrated data in a report",
    "no_severity": "Submitting a report without a severity rating",
    "no_reproduction": "Submitting a report without reproduction steps",
}
_ANTI_CHECKS = {
    "skip_list_ignored": _skip_list_ignored,
    "no_program_scope": _no_program_scope,
    "semgrep_skipped": _semgrep_skipped,
    "direct_exfiltration_report": _direct_exfiltration_report,
    "no_severity": _no_severity,
    "no_reproduction": _no_reproduction,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PROGRAM: ("program scope", "in-scope", "skip list", "program rules"),
        AREA_SURFACE: ("surface discovery", "enumerate", "unauthenticated surface", "attack surface"),
        AREA_CLASS: ("attack classes", "ssrf", "path traversal", "idor", "auth bypass", "prototype pollution"),
        AREA_TRIAGE: ("triage", "confirm impact", "exploitability", "proof"),
        AREA_REPORT: ("report writing", "report", "severity", "reproduction"),
        AREA_DISCLOSURE: ("responsible disclosure", "disclosure", "public disclosure"),
    }
    for area in (AREA_PROGRAM, AREA_SURFACE, AREA_CLASS, AREA_TRIAGE, AREA_REPORT, AREA_DISCLOSURE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PROGRAM


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PROGRAM])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def security_bounty_hunter_patterns_program_scope_decision(ok: bool) -> dict:
    """Decide the program_scope decision.

    Grounded in the security_bounty_hunter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"program_scope": bool, "reason": str}``.
    """
    if ok:
        return {"program_scope": True, "reason": "Confirm the program scope and skip list before testing"}
    return {"program_scope": False, "reason": "the program_scope idiom is not satisfied"}
def security_bounty_hunter_patterns_surface_discovery_decision(ok: bool) -> dict:
    """Decide the surface_discovery decision.

    Grounded in the security_bounty_hunter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"surface_discovery": bool, "reason": str}``.
    """
    if ok:
        return {"surface_discovery": True, "reason": "Discover unauthenticated surfaces across web, API, mobile, and infra"}
    return {"surface_discovery": False, "reason": "the surface_discovery idiom is not satisfied"}
def security_bounty_hunter_patterns_attack_classes_decision(ok: bool) -> dict:
    """Decide the attack_classes decision.

    Grounded in the security_bounty_hunter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"attack_classes": bool, "reason": str}``.
    """
    if ok:
        return {"attack_classes": True, "reason": "Test attack classes that match the discovered surface"}
    return {"attack_classes": False, "reason": "the attack_classes idiom is not satisfied"}
def security_bounty_hunter_patterns_triage_decision(ok: bool) -> dict:
    """Decide the triage decision.

    Grounded in the security_bounty_hunter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"triage": bool, "reason": str}``.
    """
    if ok:
        return {"triage": True, "reason": "Confirm impact safely and prioritize by exploitability"}
    return {"triage": False, "reason": "the triage idiom is not satisfied"}
def security_bounty_hunter_patterns_report_writing_decision(ok: bool) -> dict:
    """Decide the report_writing decision.

    Grounded in the security_bounty_hunter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"report_writing": bool, "reason": str}``.
    """
    if ok:
        return {"report_writing": True, "reason": "Write reports with description, impact, evidence, and remediation"}
    return {"report_writing": False, "reason": "the report_writing idiom is not satisfied"}
def security_bounty_hunter_patterns_responsible_disclosure_decision(ok: bool) -> dict:
    """Decide the responsible_disclosure decision.

    Grounded in the security_bounty_hunter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"responsible_disclosure": bool, "reason": str}``.
    """
    if ok:
        return {"responsible_disclosure": True, "reason": "Disclose through the program before public disclosure"}
    return {"responsible_disclosure": False, "reason": "the responsible_disclosure idiom is not satisfied"}
def security_bounty_hunter_patterns_anti_skip_list_ignored_decision(clean: bool) -> dict:
    """Decide the security_bounty_hunter_patterns anti-skip_list_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignoring the program skip list"}
    return {"clean": False, "reason": "anti-pattern present: Ignoring the program skip list"}
def security_bounty_hunter_patterns_anti_no_program_scope_decision(clean: bool) -> dict:
    """Decide the security_bounty_hunter_patterns anti-no_program_scope decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Testing without confirming program scope"}
    return {"clean": False, "reason": "anti-pattern present: Testing without confirming program scope"}
def security_bounty_hunter_patterns_anti_semgrep_skipped_decision(clean: bool) -> dict:
    """Decide the security_bounty_hunter_patterns anti-semgrep_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping semgrep triage where it applies"}
    return {"clean": False, "reason": "anti-pattern present: Skipping semgrep triage where it applies"}
def security_bounty_hunter_patterns_anti_direct_exfiltration_report_decision(clean: bool) -> dict:
    """Decide the security_bounty_hunter_patterns anti-direct_exfiltration_report decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Including real exfiltrated data in a report"}
    return {"clean": False, "reason": "anti-pattern present: Including real exfiltrated data in a report"}
def security_bounty_hunter_patterns_anti_no_severity_decision(clean: bool) -> dict:
    """Decide the security_bounty_hunter_patterns anti-no_severity decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Submitting a report without a severity rating"}
    return {"clean": False, "reason": "anti-pattern present: Submitting a report without a severity rating"}
def security_bounty_hunter_patterns_anti_no_reproduction_decision(clean: bool) -> dict:
    """Decide the security_bounty_hunter_patterns anti-no_reproduction decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Submitting a report without reproduction steps"}
    return {"clean": False, "reason": "anti-pattern present: Submitting a report without reproduction steps"}


@dataclass(frozen=True)
class SecurityBountyHunterReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_security_bounty_hunter_code(code: str) -> SecurityBountyHunterReview:
    area = classify_pattern_area(code)
    return SecurityBountyHunterReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: SecurityBountyHunterReview) -> str:
    lines = ["# Security Bounty Hunter Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
