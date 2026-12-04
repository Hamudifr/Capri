"""Open Source Pipeline patterns core (S714).

Deterministic, stdlib-only model of ECC's `opensource-pipeline` skill: Open-source pipeline that forks, sanitizes, and packages private projects for safe public release through forker, sanitizer, and packager agents The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (push_without_approval, skip_sanitizer, proceed_after_fail, multi_commit_push, leftover_secrets, delete_secrets);
* ``OpenSourcePipelineReview`` / ``review_opensource_pipeline_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_FORK", "AREA_SANITIZE", "AREA_PACKAGE", "AREA_APPROVAL", "AREA_SECRETS", "AREA_STAGING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OpenSourcePipelineReview", "review_opensource_pipeline_code", "format_review",
"opensource_pipeline_patterns_forking_decision", "opensource_pipeline_patterns_sanitization_decision", "opensource_pipeline_patterns_packaging_decision", "opensource_pipeline_patterns_user_approval_decision", "opensource_pipeline_patterns_secret_handling_decision", "opensource_pipeline_patterns_staging_review_decision", "opensource_pipeline_patterns_anti_push_without_approval_decision", "opensource_pipeline_patterns_anti_skip_sanitizer_decision", "opensource_pipeline_patterns_anti_proceed_after_fail_decision", "opensource_pipeline_patterns_anti_multi_commit_push_decision", "opensource_pipeline_patterns_anti_leftover_secrets_decision", "opensource_pipeline_patterns_anti_delete_secrets_decision", ]

AREA_FORK = "forking"
AREA_SANITIZE = "sanitization"
AREA_PACKAGE = "packaging"
AREA_APPROVAL = "user_approval"
AREA_SECRETS = "secret_handling"
AREA_STAGING = "staging_review"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FORK: 'Forking: forking private projects for release preparation',
    AREA_SANITIZE: 'Sanitization: stripping secrets and sensitive data from the codebase',
    AREA_PACKAGE: 'Packaging: preparing the project for public release',
    AREA_APPROVAL: 'User approval: requiring user approval before pushing to GitHub',
    AREA_SECRETS: 'Secret handling: parameterizing secrets rather than deleting them',
    AREA_STAGING: 'Staging review: using staging directory for review before publishing',
}

IDIOMS: Dict[str, str] = {
    AREA_FORK: 'Fork the private project before release preparation',
    AREA_SANITIZE: 'Run the sanitizer as the safety gate before packaging',
    AREA_PACKAGE: 'Package the sanitized project for public release',
    AREA_APPROVAL: 'Require user approval before pushing to GitHub',
    AREA_SECRETS: 'Parameterize secrets rather than deleting them',
    AREA_STAGING: 'Use the staging directory for review before publishing',
}

ANTI_PATTERNS: Dict[str, str] = {
    'push_without_approval': 'Pushing to GitHub without user approval',
    'skip_sanitizer': 'Skipping the sanitizer safety gate',
    'proceed_after_fail': 'Proceeding after sanitizer failure',
    'multi_commit_push': 'Pushing with multiple commits or uncommitted changes',
    'leftover_secrets': 'Leaving secrets in the staging directory',
    'delete_secrets': 'Deleting secrets instead of parameterizing',
}

def _check_push_without_approval(code: str) -> bool:
    if not re.search(r"code\ pushed\ to\ github\ without\ user\ approval", code, re.IGNORECASE):
        return False
    return not re.search(r"\buser\ approval\ obtained\ before\ pushing\ to\ github\b", code, re.IGNORECASE)

def _check_skip_sanitizer(code: str) -> bool:
    if not re.search(r"sanitizer\ skipped\ during\ the\ open\ source\ pipeline", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsanitizer\ run\ as\ the\ safety\ gate\ before\ packaging\b", code, re.IGNORECASE)

def _check_proceed_after_fail(code: str) -> bool:
    if not re.search(r"pipeline\ proceeds\ after\ sanitizer\ failure\ without\ fixing\ critical\ findings", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcritical\ findings\ fixed\ before\ proceeding\ after\ sanitizer\ failure\b", code, re.IGNORECASE)

def _check_multi_commit_push(code: str) -> bool:
    if not re.search(r"pushed\ with\ multiple\ commits\ or\ uncommitted\ changes", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsingle\ commit\ pushed\ with\ no\ uncommitted\ changes\b", code, re.IGNORECASE)

def _check_leftover_secrets(code: str) -> bool:
    if not re.search(r"env\ files\ pem\ files\ or\ credentials\ left\ in\ the\ staging\ directory", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsecrets\ removed\ or\ parameterized\ from\ the\ staging\ directory\b", code, re.IGNORECASE)

def _check_delete_secrets(code: str) -> bool:
    if not re.search(r"secrets\ deleted\ instead\ of\ parameterized\ preserving\ functionality", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsecrets\ parameterized\ rather\ than\ deleted\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'push_without_approval': _check_push_without_approval,
    'skip_sanitizer': _check_skip_sanitizer,
    'proceed_after_fail': _check_proceed_after_fail,
    'multi_commit_push': _check_multi_commit_push,
    'leftover_secrets': _check_leftover_secrets,
    'delete_secrets': _check_delete_secrets
}

_CLASSIFY_SIGNALS = {
    AREA_FORK: ['forking', 'fork the project', 'release preparation'],
    AREA_SANITIZE: ['sanitization', 'sanitizer', 'stripping secrets', 'safety gate'],
    AREA_PACKAGE: ['packaging', 'package the project', 'public release'],
    AREA_APPROVAL: ['user approval', 'approval before pushing', 'github approval'],
    AREA_SECRETS: ['secret handling', 'parameterize secrets', 'secrets parameterized'],
    AREA_STAGING: ['staging review', 'staging directory', 'review before publishing'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_FORK, AREA_SANITIZE, AREA_PACKAGE, AREA_APPROVAL, AREA_SECRETS, AREA_STAGING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_FORK


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_FORK])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def opensource_pipeline_patterns_forking_decision(ok: bool) -> dict:
    """Decide the forking decision.

    Grounded in the opensource_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"forking": bool, "reason": str}``.
    """
    if ok:
        return {"forking": True, "reason": "Fork the private project before release preparation"}
    return {"forking": False, "reason": "the forking idiom is not satisfied"}
def opensource_pipeline_patterns_sanitization_decision(ok: bool) -> dict:
    """Decide the sanitization decision.

    Grounded in the opensource_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sanitization": bool, "reason": str}``.
    """
    if ok:
        return {"sanitization": True, "reason": "Run the sanitizer as the safety gate before packaging"}
    return {"sanitization": False, "reason": "the sanitization idiom is not satisfied"}
def opensource_pipeline_patterns_packaging_decision(ok: bool) -> dict:
    """Decide the packaging decision.

    Grounded in the opensource_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"packaging": bool, "reason": str}``.
    """
    if ok:
        return {"packaging": True, "reason": "Package the sanitized project for public release"}
    return {"packaging": False, "reason": "the packaging idiom is not satisfied"}
def opensource_pipeline_patterns_user_approval_decision(ok: bool) -> dict:
    """Decide the user_approval decision.

    Grounded in the opensource_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"user_approval": bool, "reason": str}``.
    """
    if ok:
        return {"user_approval": True, "reason": "Require user approval before pushing to GitHub"}
    return {"user_approval": False, "reason": "the user_approval idiom is not satisfied"}
def opensource_pipeline_patterns_secret_handling_decision(ok: bool) -> dict:
    """Decide the secret_handling decision.

    Grounded in the opensource_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"secret_handling": bool, "reason": str}``.
    """
    if ok:
        return {"secret_handling": True, "reason": "Parameterize secrets rather than deleting them"}
    return {"secret_handling": False, "reason": "the secret_handling idiom is not satisfied"}
def opensource_pipeline_patterns_staging_review_decision(ok: bool) -> dict:
    """Decide the staging_review decision.

    Grounded in the opensource_pipeline_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"staging_review": bool, "reason": str}``.
    """
    if ok:
        return {"staging_review": True, "reason": "Use the staging directory for review before publishing"}
    return {"staging_review": False, "reason": "the staging_review idiom is not satisfied"}
def opensource_pipeline_patterns_anti_push_without_approval_decision(clean: bool) -> dict:
    """Decide the opensource_pipeline_patterns anti-push_without_approval decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Pushing to GitHub without user approval"}
    return {"clean": False, "reason": "anti-pattern present: Pushing to GitHub without user approval"}
def opensource_pipeline_patterns_anti_skip_sanitizer_decision(clean: bool) -> dict:
    """Decide the opensource_pipeline_patterns anti-skip_sanitizer decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the sanitizer safety gate"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the sanitizer safety gate"}
def opensource_pipeline_patterns_anti_proceed_after_fail_decision(clean: bool) -> dict:
    """Decide the opensource_pipeline_patterns anti-proceed_after_fail decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Proceeding after sanitizer failure"}
    return {"clean": False, "reason": "anti-pattern present: Proceeding after sanitizer failure"}
def opensource_pipeline_patterns_anti_multi_commit_push_decision(clean: bool) -> dict:
    """Decide the opensource_pipeline_patterns anti-multi_commit_push decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Pushing with multiple commits or uncommitted changes"}
    return {"clean": False, "reason": "anti-pattern present: Pushing with multiple commits or uncommitted changes"}
def opensource_pipeline_patterns_anti_leftover_secrets_decision(clean: bool) -> dict:
    """Decide the opensource_pipeline_patterns anti-leftover_secrets decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Leaving secrets in the staging directory"}
    return {"clean": False, "reason": "anti-pattern present: Leaving secrets in the staging directory"}
def opensource_pipeline_patterns_anti_delete_secrets_decision(clean: bool) -> dict:
    """Decide the opensource_pipeline_patterns anti-delete_secrets decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Deleting secrets instead of parameterizing"}
    return {"clean": False, "reason": "anti-pattern present: Deleting secrets instead of parameterizing"}


@dataclass(frozen=True)
class OpenSourcePipelineReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_opensource_pipeline_code(code: str) -> OpenSourcePipelineReview:
    area = classify_pattern_area(code)
    return OpenSourcePipelineReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: OpenSourcePipelineReview) -> str:
    lines = ["# Open Source Pipeline Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
