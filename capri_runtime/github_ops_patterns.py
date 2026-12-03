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
]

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
