"""GitHub Ops patterns core (S528).

Deterministic, stdlib-only model of ECC's `github-ops` skill: daily
maintenance of GitHub repositories with the `gh` CLI — triage
queues, branch/PR hygiene, CI health, releases, and security. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> ops area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (markdown-rendered gh output, blind marking,
  scripted comment, unsanitized output, disabled permissions,
  missing destructive check, broken pagination, missing attribution);
* ``GitHubOpsReview`` / ``review_github_ops_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TRIAGE", "AREA_HYGIENE", "AREA_CI", "AREA_RELEASE", "AREA_SECURITY", "AREA_ATTRIBUTION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "GitHubOpsReview", "review_github_ops_code", "format_review",
"github_ops_patterns_triage_decision", "github_ops_patterns_hygiene_decision", "github_ops_patterns_ci_health_decision", "github_ops_patterns_releases_decision", "github_ops_patterns_security_decision", "github_ops_patterns_attribution_decision", "github_ops_patterns_anti_markdown_rendered_decision", "github_ops_patterns_anti_blind_marking_decision", "github_ops_patterns_anti_scripted_comment_decision", "github_ops_patterns_anti_unsanitized_output_decision", "github_ops_patterns_anti_disabled_permissions_decision", "github_ops_patterns_anti_missing_destructive_decision", "github_ops_patterns_anti_broken_pagination_decision", "github_ops_patterns_anti_missing_attribution_decision", ]

AREA_TRIAGE = "triage"
AREA_HYGIENE = "hygiene"
AREA_CI = "ci_health"
AREA_RELEASE = "releases"
AREA_SECURITY = "security"
AREA_ATTRIBUTION = "attribution"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TRIAGE: "Triage: label queues, find actionable items, group repeats, never auto-close",
    AREA_HYGIENE: "Hygiene: delete merged branches, rebase PRs, keep the tree tidy",
    AREA_CI: "CI health: check required checks before declaring green; respect approvals",
    AREA_RELEASE: "Releases: cut from the mainline tag, keep the release checklist ordered",
    AREA_SECURITY: "Security: review Dependabot output, classify findings, never disable protections",
    AREA_ATTRIBUTION: "Attribution: robot identity, originating trigger, and a clear why on actions",
}

IDIOMS: Dict[str, str] = {
    AREA_TRIAGE: "Triage with a label queue; group repeats; never auto-close",
    AREA_HYGIENE: "Delete merged branches and rebase PRs instead of stacking",
    AREA_CI: "Check required checks and approvals before declaring CI green",
    AREA_RELEASE: "Cut releases from the mainline tag with an ordered checklist",
    AREA_SECURITY: "Review and classify findings; never disable repository protections",
    AREA_ATTRIBUTION: "Attribute robot actions with identity, trigger, and reason",
}


def _markdown_rendered(code: str) -> bool:
    return bool(re.search(r"(?i)(gh |gh cli|github)", code)) and bool(
        re.search(r"(?i)(markdown.*rendered|md.*rendered|render.*as.*md)", code)
    ) and not bool(re.search(r"(?i)(plain.*text|raw.*output)", code))


def _blind_marking(code: str) -> bool:
    return bool(re.search(r"(?i)(label|triage|mark)", code)) and bool(
        re.search(r"(?i)(mark.*blind|label.*without.*read|no.*read.*before)", code)
    ) and not bool(re.search(r"(?i)(read.*before.*marking|read.*first.*then.*mark|read.*the.*issue.*before.*mark)", code))


def _scripted_comment(code: str) -> bool:
    return bool(re.search(r"(?i)(comment|comments)", code)) and bool(
        re.search(r"(?i)(scripted.*comment|template.*without.*content|copy.*paste.*comment)", code)
    ) and not bool(re.search(r"(?i)(informed.*comment|context.*comment)", code))


def _unsanitized_output(code: str) -> bool:
    return bool(re.search(r"(?i)(gh |output)", code)) and bool(
        re.search(r"(?i)(unsanitized|no.*escape|raw.*markdown.*render)", code)
    ) and not bool(re.search(r"(?i)(sanitize.*output|escape.*output)", code))


def _disabled_permissions(code: str) -> bool:
    return bool(re.search(r"(?i)(permission|protection|security)", code)) and bool(
        re.search(r"(?i)(disable.*permission|disable.*protection|turn.*off.*protection)", code)
    ) and not bool(re.search(r"(?i)(keep.*protection|preserve.*protection)", code))


def _missing_destructive(code: str) -> bool:
    return bool(re.search(r"(?i)(delete|close|merge|force)", code)) and bool(
        re.search(r"(?i)(no.*destructive.*check|destructive.*without.*check|skip.*destructive.*check)", code)
    ) and not bool(re.search(r"(?i)(destructive.*check.*performed|confirm.*before.*destructive|destructive.*check.*done)", code))


def _broken_pagination(code: str) -> bool:
    return bool(re.search(r"(?i)(gh |list|pag)", code)) and bool(
        re.search(r"(?i)(broken.*pagination|no.*pagination|first.*page.*only)", code)
    ) and not bool(re.search(r"(?i)(handle.*pagination|--paginate)", code))


def _missing_attribution(code: str) -> bool:
    return bool(re.search(r"(?i)(robot|bot|action)", code)) and bool(
        re.search(r"(?i)(no.*attribution|missing.*identity|no.*trigger.*note)", code)
    ) and not bool(re.search(r"(?i)(identity.*stated|attribution.*note)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "markdown_rendered": "Rendering gh CLI output as markdown in places that do not render it",
    "blind_marking": "Marking or labelling without reading the issue or PR first",
    "scripted_comment": "Posting scripted comments without informed content",
    "unsanitized_output": "Inserting unsanitized gh output into text",
    "disabled_permissions": "Disabling repository permissions or protections",
    "missing_destructive": "Running destructive actions without a check",
    "broken_pagination": "Missing or broken pagination when listing items",
    "missing_attribution": "Robot actions without identity or trigger attribution",
}
_ANTI_CHECKS = {
    "markdown_rendered": _markdown_rendered,
    "blind_marking": _blind_marking,
    "scripted_comment": _scripted_comment,
    "unsanitized_output": _unsanitized_output,
    "disabled_permissions": _disabled_permissions,
    "missing_destructive": _missing_destructive,
    "broken_pagination": _broken_pagination,
    "missing_attribution": _missing_attribution,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TRIAGE: ("triage", "label queue", "actionable items", "repeats"),
        AREA_HYGIENE: ("hygiene", "merged branches", "rebase pr", "tree tidy"),
        AREA_CI: ("ci health", "required checks", "ci green", "approvals"),
        AREA_RELEASE: ("releases", "release", "mainline tag", "checklist"),
        AREA_SECURITY: ("security", "dependabot", "findings", "protections"),
        AREA_ATTRIBUTION: ("attribution", "robot identity", "trigger", "why"),
    }
    for area in (AREA_TRIAGE, AREA_HYGIENE, AREA_CI, AREA_RELEASE, AREA_SECURITY, AREA_ATTRIBUTION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TRIAGE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TRIAGE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def github_ops_patterns_triage_decision(ok: bool) -> dict:
    """Decide the triage decision.

    Grounded in the github_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"triage": bool, "reason": str}``.
    """
    if ok:
        return {"triage": True, "reason": "Triage with a label queue; group repeats; never auto-close"}
    return {"triage": False, "reason": "the triage idiom is not satisfied"}
def github_ops_patterns_hygiene_decision(ok: bool) -> dict:
    """Decide the hygiene decision.

    Grounded in the github_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hygiene": bool, "reason": str}``.
    """
    if ok:
        return {"hygiene": True, "reason": "Delete merged branches and rebase PRs instead of stacking"}
    return {"hygiene": False, "reason": "the hygiene idiom is not satisfied"}
def github_ops_patterns_ci_health_decision(ok: bool) -> dict:
    """Decide the ci_health decision.

    Grounded in the github_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ci_health": bool, "reason": str}``.
    """
    if ok:
        return {"ci_health": True, "reason": "Check required checks and approvals before declaring CI green"}
    return {"ci_health": False, "reason": "the ci_health idiom is not satisfied"}
def github_ops_patterns_releases_decision(ok: bool) -> dict:
    """Decide the releases decision.

    Grounded in the github_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"releases": bool, "reason": str}``.
    """
    if ok:
        return {"releases": True, "reason": "Cut releases from the mainline tag with an ordered checklist"}
    return {"releases": False, "reason": "the releases idiom is not satisfied"}
def github_ops_patterns_security_decision(ok: bool) -> dict:
    """Decide the security decision.

    Grounded in the github_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"security": bool, "reason": str}``.
    """
    if ok:
        return {"security": True, "reason": "Review and classify findings; never disable repository protections"}
    return {"security": False, "reason": "the security idiom is not satisfied"}
def github_ops_patterns_attribution_decision(ok: bool) -> dict:
    """Decide the attribution decision.

    Grounded in the github_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"attribution": bool, "reason": str}``.
    """
    if ok:
        return {"attribution": True, "reason": "Attribute robot actions with identity, trigger, and reason"}
    return {"attribution": False, "reason": "the attribution idiom is not satisfied"}
def github_ops_patterns_anti_markdown_rendered_decision(clean: bool) -> dict:
    """Decide the github_ops_patterns anti-markdown_rendered decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Rendering gh CLI output as markdown in places that do not render it"}
    return {"clean": False, "reason": "anti-pattern present: Rendering gh CLI output as markdown in places that do not render it"}
def github_ops_patterns_anti_blind_marking_decision(clean: bool) -> dict:
    """Decide the github_ops_patterns anti-blind_marking decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Marking or labelling without reading the issue or PR first"}
    return {"clean": False, "reason": "anti-pattern present: Marking or labelling without reading the issue or PR first"}
def github_ops_patterns_anti_scripted_comment_decision(clean: bool) -> dict:
    """Decide the github_ops_patterns anti-scripted_comment decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Posting scripted comments without informed content"}
    return {"clean": False, "reason": "anti-pattern present: Posting scripted comments without informed content"}
def github_ops_patterns_anti_unsanitized_output_decision(clean: bool) -> dict:
    """Decide the github_ops_patterns anti-unsanitized_output decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Inserting unsanitized gh output into text"}
    return {"clean": False, "reason": "anti-pattern present: Inserting unsanitized gh output into text"}
def github_ops_patterns_anti_disabled_permissions_decision(clean: bool) -> dict:
    """Decide the github_ops_patterns anti-disabled_permissions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Disabling repository permissions or protections"}
    return {"clean": False, "reason": "anti-pattern present: Disabling repository permissions or protections"}
def github_ops_patterns_anti_missing_destructive_decision(clean: bool) -> dict:
    """Decide the github_ops_patterns anti-missing_destructive decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Running destructive actions without a check"}
    return {"clean": False, "reason": "anti-pattern present: Running destructive actions without a check"}
def github_ops_patterns_anti_broken_pagination_decision(clean: bool) -> dict:
    """Decide the github_ops_patterns anti-broken_pagination decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing or broken pagination when listing items"}
    return {"clean": False, "reason": "anti-pattern present: Missing or broken pagination when listing items"}
def github_ops_patterns_anti_missing_attribution_decision(clean: bool) -> dict:
    """Decide the github_ops_patterns anti-missing_attribution decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Robot actions without identity or trigger attribution"}
    return {"clean": False, "reason": "anti-pattern present: Robot actions without identity or trigger attribution"}


@dataclass(frozen=True)
class GitHubOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_github_ops_code(code: str) -> GitHubOpsReview:
    area = classify_pattern_area(code)
    return GitHubOpsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: GitHubOpsReview) -> str:
    lines = ["# GitHub Ops Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
