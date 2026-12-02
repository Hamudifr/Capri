"""Agent Security Hardening patterns core (S476).

Deterministic, stdlib-only model of ECC's `agent-security-hardening`
skill: security hardening guidance for AI agent frameworks that process
untrusted content, invoke tools, write workspace files, manage runtime
identifiers, or handle credentials. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> hardening area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (untrusted input trusted, default write access, no
  action-boundary validation, unbounded identifiers, path traversal,
  secrets in logs, read-only default not applied);
* ``AgentSecurityHardeningReview`` / ``review_agent_security_hardening_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TRUST", "AREA_VALIDATE", "AREA_PATH", "AREA_CREDS", "AREA_FAIL",
    "AREA_EVIDENCE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AgentSecurityHardeningReview", "review_agent_security_hardening_code",
    "format_review",
]

AREA_TRUST = "trust_boundaries"
AREA_VALIDATE = "identifier_validation"
AREA_PATH = "filesystem_containment"
AREA_CREDS = "credential_protection"
AREA_FAIL = "fail_closed"
AREA_EVIDENCE = "enforcement_evidence"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TRUST: "Map every source->parser->validator->side-effect boundary",
    AREA_VALIDATE: "Validate identifiers, env values, and URLs at the boundary",
    AREA_PATH: "Contain filesystem access; reject traversal and reserved names",
    AREA_CREDS: "Protect temporary data and credentials; zeroize where possible",
    AREA_FAIL: "Fail closed before a side effect when containment is unproven",
    AREA_EVIDENCE: "Produce tests and enforcement evidence for every control",
}

IDIOMS: Dict[str, str] = {
    AREA_TRUST: "Treat model output, tool output, memory, and cross-agent messages as untrusted",
    AREA_VALIDATE: "Allowlist identifiers; reject malformed, traversal-shaped, credential-bearing values",
    AREA_PATH: "Resolve and prove workspace containment; reject absolute and reserved-name paths",
    AREA_CREDS: "Use 0o600/0o700, secret stores, and scoped env injection",
    AREA_FAIL: "Fail closed before delete/publish/rotate when authorization is unproven",
    AREA_EVIDENCE: "Every control backed by tests rejecting bad values before side effects",
}


def _untrusted_input_trusted(code: str) -> bool:
    return bool(re.search(r"(?i)(model|tool.?output|retrieved|memory|message)", code)) and bool(
        re.search(r"(?i)(trust|trusted|assum|valid)", code)
    ) and not bool(re.search(r"(?i)(untrusted|validate|boundary|reject)", code))


def _default_write_access(code: str) -> bool:
    return bool(re.search(r"(?i)(write|mutate|delete|create|permission)", code)) and bool(
        re.search(r"(?i)(default|grant|\ballow\b)", code)
    ) and not bool(re.search(r"(?i)(read.?only|separate.*write|write.?granted.?separately)", code))


def _no_action_boundary_validation(code: str) -> bool:
    return bool(re.search(r"(?i)(action|side.?effect|mutation|write)", code)) and bool(
        re.search(r"(?i)(prompt|schema|upstream)", code)
    ) and not bool(re.search(r"(?i)(action.?boundary|validate.*boundary|boundary.?valid)", code))


def _unbounded_identifier(code: str) -> bool:
    return bool(re.search(r"(?i)(identifier|agent.?id|id|filename|key)", code)) and bool(
        re.search(r"(?i)(no.?limit|unbounded|max.?length.*None|without.*limit)", code)
    ) and not bool(re.search(r"(?i)(hard.?max|max.?length|allowlist|64)", code))


def _path_traversal(code: str) -> bool:
    return bool(re.search(r"(?i)(path|filename|workspace|file)", code)) and bool(
        re.search(r"(?i)(join|open|write|\.\.|absolute)", code)
    ) and not bool(re.search(r"(?i)(containment|resolve|is_relative_to|reject|workspace.?path)", code))


def _secrets_in_logs(code: str) -> bool:
    return bool(re.search(r"(?i)(secret|credential|token|key|password)", code)) and bool(
        re.search(r"(?i)(log|trace|exception|print|console)", code)
    ) and not bool(re.search(r"(?i)(redact|secret.?store|zeroize|scoped.?env)", code))


def _no_fail_closed(code: str) -> bool:
    return bool(re.search(r"(?i)(delete|publish|rotate|irreversible)", code)) and bool(
        re.search(r"(?i)(identity|destination|ownership|containment)", code)
    ) and not bool(re.search(r"(?i)(fail.?closed|block|authorize|proven|confirm)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "untrusted_input_trusted": "Model/tool/memory output treated as trusted input",
    "default_write_access": "External integrations granted write access by default",
    "no_action_boundary_validation": "No validation at the action boundary",
    "unbounded_identifier": "Identifiers accepted without a hard length/allowlist bound",
    "path_traversal": "Filesystem access without containment or traversal rejection",
    "secrets_in_logs": "Secrets logged or traced without redaction",
    "no_fail_closed": "Irreversible actions proceed without proven authorization",
}
_ANTI_CHECKS = {
    "untrusted_input_trusted": _untrusted_input_trusted,
    "default_write_access": _default_write_access,
    "no_action_boundary_validation": _no_action_boundary_validation,
    "unbounded_identifier": _unbounded_identifier,
    "path_traversal": _path_traversal,
    "secrets_in_logs": _secrets_in_logs,
    "no_fail_closed": _no_fail_closed,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TRUST: ("trust boundary", "source -> parser", "untrusted", "trust"),
        AREA_VALIDATE: ("identifier", "env value", "url validation", "allowlist"),
        AREA_PATH: ("filesystem", "path containment", "traversal", "workspace"),
        AREA_CREDS: ("credential", "secret", "temporary data", "zeroize"),
        AREA_FAIL: ("fail closed", "side effect", "irreversible", "authorization"),
        AREA_EVIDENCE: ("enforcement evidence", "test", "control evidence", "hardening test"),
    }
    for area in (AREA_TRUST, AREA_VALIDATE, AREA_PATH, AREA_CREDS, AREA_FAIL, AREA_EVIDENCE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TRUST


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TRUST])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class AgentSecurityHardeningReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agent_security_hardening_code(code: str) -> AgentSecurityHardeningReview:
    area = classify_pattern_area(code)
    return AgentSecurityHardeningReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AgentSecurityHardeningReview) -> str:
    lines = ["# Agent Security Hardening Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
