"""Web Perimeter OWASP 2025 Audit patterns core (S551).

Deterministic, stdlib-only model of ECC's
`web-perimeter-owasp-2025-audit` skill: web application OWASP-focused
perimeter assessment for unauthenticated and authenticated surfaces —
enumerated endpoints, anonymous-access findings, configuration
verification, and audit output. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> audit area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no-auth claim without verification, config check without
  method, cache probing without boundary, unbounded crawl, destructive
  probes, exploitation without authorization);
* ``WebPerimeterOwasp2025AuditReview`` /
  ``review_web_perimeter_owasp_2025_audit_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONFIG", "AREA_ENUM", "AREA_ANON", "AREA_RESPONSE", "AREA_OUTPUT", "AREA_PROBES",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "WebPerimeterOwasp2025AuditReview", "review_web_perimeter_owasp_2025_audit_code", "format_review",
]

AREA_CONFIG = "configuration_verification"
AREA_ENUM = "endpoint_enumeration"
AREA_ANON = "anonymous_access_findings"
AREA_RESPONSE = "response_analysis"
AREA_OUTPUT = "audit_output"
AREA_PROBES = "probe_safety"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONFIG: "Configuration verification: claims about CORS, CSRF, headers checked with a real method",
    AREA_ENUM: "Endpoint enumeration: discovered endpoints from git leaks, robots, sitemaps, scripts, logs",
    AREA_ANON: "Anonymous access findings: data or admin surfaces reachable without authentication",
    AREA_RESPONSE: "Response analysis: status, redirects, body, headers, timing bounded to limits",
    AREA_OUTPUT: "Audit output: findings with reproduction, impact, and mitigation",
    AREA_PROBES: "Probe safety: bounded cache probes, no destructive actions, explicit scope",
}

IDIOMS: Dict[str, str] = {
    AREA_CONFIG: "Verify each configuration claim with a concrete request",
    AREA_ENUM: "Enumerate endpoints from multiple discovery sources",
    AREA_ANON: "Test data and admin surfaces without authentication",
    AREA_RESPONSE: "Analyze status, redirects, and headers within bounds",
    AREA_OUTPUT: "Report findings with reproduction, impact, and mitigation",
    AREA_PROBES: "Keep probes bounded and avoid destructive actions",
}


def _no_auth_claim_no_verify(code: str) -> bool:
    return bool(re.search(r"(?i)(no.?auth|authentication|claim)", code)) and bool(
        re.search(r"(?i)(no.?auth.*claim.*without.*verification|claim.*no.?auth.*without.*verify|no.?auth.*finding.*no.*request)", code)
    ) and not bool(re.search(r"(?i)(verify.*no.?auth|test.*without.*auth|unauthenticated.*request)", code))


def _config_check_no_method(code: str) -> bool:
    return bool(re.search(r"(?i)(config|cors|csrf|header)", code)) and bool(
        re.search(r"(?i)(config.*check.*without.*method|config.*check.*no.*request.*method|cors.*check.*without.*request)", code)
    ) and not bool(re.search(r"(?i)(with.*method|send.*request|http.*method|get.*request)", code))


def _cache_probe_no_boundary(code: str) -> bool:
    return bool(re.search(r"(?i)(cache.*poison|cache.*probe)", code)) and bool(
        re.search(r"(?i)(cache.*probe.*without.*bound|cache.*probe.*unbounded|cache.*probe.*no.*limit)", code)
    ) and not bool(re.search(r"(?i)(bounded.*cache.*probe|limit.*cache.*probe|bound.*cache.*probe)", code))


def _unbounded_crawl(code: str) -> bool:
    return bool(re.search(r"(?i)(crawl|discover|enumerate)", code)) and bool(
        re.search(r"(?i)(unbounded.*crawl|crawl.*without.*limit|discover.*no.*depth.*limit)", code)
    ) and not bool(re.search(r"(?i)(bounded.*crawl|crawl.*depth.*limit|limit.*crawl)", code))


def _destructive_probes(code: str) -> bool:
    return bool(re.search(r"(?i)(delete|destructive|modify|delete.*request)", code)) and bool(
        re.search(r"(?i)(destructive.*probe|delete.*endpoint.*without.*scope|modify.*probe.*no.*scope)", code)
    ) and not bool(re.search(r"(?i)(no.*destructive|avoid.*destructive|read.*only.*scope)", code))


def _exploit_no_authz(code: str) -> bool:
    return bool(re.search(r"(?i)(exploit|payload|request)", code)) and bool(
        re.search(r"(?i)(exploit.*without.*authorization|exploit.*outside.*scope|run.*exploit.*no.*scope)", code)
    ) and not bool(re.search(r"(?i)(authorized.*scope|with.*authorization|in.*scope)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_auth_claim_no_verify": "Claiming a no-auth finding without an actual request",
    "config_check_no_method": "Checking configuration without sending the right method",
    "cache_probe_no_boundary": "Running cache probes without a bounded limit",
    "unbounded_crawl": "Crawling or discovery without a depth or time limit",
    "destructive_probes": "Using destructive probes outside an authorized scope",
    "exploit_no_authz": "Running exploits without explicit authorization",
}
_ANTI_CHECKS = {
    "no_auth_claim_no_verify": _no_auth_claim_no_verify,
    "config_check_no_method": _config_check_no_method,
    "cache_probe_no_boundary": _cache_probe_no_boundary,
    "unbounded_crawl": _unbounded_crawl,
    "destructive_probes": _destructive_probes,
    "exploit_no_authz": _exploit_no_authz,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CONFIG: ("configuration verification", "config", "cors", "csrf", "headers"),
        AREA_ENUM: ("endpoint enumeration", "enumerate", "discover", "robots", "sitemap"),
        AREA_ANON: ("anonymous access", "no auth", "unauthenticated", "admin surface"),
        AREA_RESPONSE: ("response analysis", "status", "redirect", "body", "timing"),
        AREA_OUTPUT: ("audit output", "findings", "reproduction", "impact", "mitigation"),
        AREA_PROBES: ("probe safety", "probe", "bounded", "scope", "cache"),
    }
    for area in (AREA_CONFIG, AREA_ENUM, AREA_ANON, AREA_RESPONSE, AREA_OUTPUT, AREA_PROBES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONFIG


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CONFIG])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class WebPerimeterOwasp2025AuditReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_web_perimeter_owasp_2025_audit_code(code: str) -> WebPerimeterOwasp2025AuditReview:
    area = classify_pattern_area(code)
    return WebPerimeterOwasp2025AuditReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: WebPerimeterOwasp2025AuditReview) -> str:
    lines = ["# Web Perimeter OWASP 2025 Audit Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
