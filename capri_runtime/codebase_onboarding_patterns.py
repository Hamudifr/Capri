"""Codebase Onboarding patterns core (S501).

Deterministic, stdlib-only model of ECC's `codebase-onboarding`
skill: systematically analyzing an unfamiliar codebase (reconnaissance,
architecture mapping, convention detection) and producing an
onboarding guide and a starter CLAUDE.md. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> phase area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (read-everything, guessed stack, replaced CLAUDE.md,
  verbose guide, listing all deps, obvious dirs, README copy,
  unverified convention, no artifact);
* ``CodebaseOnboardingReview`` /
  ``review_codebase_onboarding_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_RECON", "AREA_ARCH", "AREA_CONVENTION", "AREA_GUIDE", "AREA_CLAUDE",
    "AREA_FLOW", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CodebaseOnboardingReview", "review_codebase_onboarding_code",
    "format_review",
"codebase_onboarding_patterns_reconnaissance_decision", "codebase_onboarding_patterns_architecture_mapping_decision", "codebase_onboarding_patterns_convention_detection_decision", "codebase_onboarding_patterns_onboarding_guide_decision", "codebase_onboarding_patterns_starter_claude_md_decision", "codebase_onboarding_patterns_request_lifecycle_decision", "codebase_onboarding_patterns_anti_read_everything_decision", "codebase_onboarding_patterns_anti_guessed_stack_decision", "codebase_onboarding_patterns_anti_replaced_claude_md_decision", "codebase_onboarding_patterns_anti_verbose_guide_decision", "codebase_onboarding_patterns_anti_listing_all_deps_decision", "codebase_onboarding_patterns_anti_obvious_dirs_decision", "codebase_onboarding_patterns_anti_readme_copy_decision", "codebase_onboarding_patterns_anti_unverified_convention_decision", "codebase_onboarding_patterns_anti_no_artifact_decision", ]

AREA_RECON = "reconnaissance"
AREA_ARCH = "architecture_mapping"
AREA_CONVENTION = "convention_detection"
AREA_GUIDE = "onboarding_guide"
AREA_CLAUDE = "starter_claude_md"
AREA_FLOW = "request_lifecycle"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RECON: "Parallel recon: manifests, frameworks, entry points, tree, tooling, tests",
    AREA_ARCH: "Map stack, architecture pattern, key directories, data flow",
    AREA_CONVENTION: "Detect naming, code, git conventions from the repo",
    AREA_GUIDE: "Onboarding guide: stack, architecture, entry points, map, conventions",
    AREA_CLAUDE: "Starter CLAUDE.md, enhanced if one exists",
    AREA_FLOW: "Trace one request from entry to response",
}

IDIOMS: Dict[str, str] = {
    AREA_RECON: "Use glob/grep reconnaissance in parallel; read selectively",
    AREA_ARCH: "Map stack, pattern, directories, and one request's data flow",
    AREA_CONVENTION: "Detect conventions from actual files and git history",
    AREA_GUIDE: "Produce a scannable guide with stack, map, lifecycle, tasks",
    AREA_CLAUDE: "Enhance an existing CLAUDE.md; call out what was added",
    AREA_FLOW: "Trace one request end-to-end and document its lifecycle",
}


def _read_everything(code: str) -> bool:
    return bool(re.search(r"(?i)(onboarding|recon|codebase)", code)) and bool(
        re.search(r"(?i)(read.*every|every.*file|read all)", code)
    ) and not bool(re.search(r"(?i)(glob|grep|selective|parallel)", code))


def _guessed_stack(code: str) -> bool:
    return bool(re.search(r"(?i)(stack|framework|detect)", code)) and bool(
        re.search(r"(?i)(guess|assum|invent|wrong)", code)
    ) and not bool(re.search(r"(?i)(verify|trust.*code|evidence)", code))


def _replaced_claude_md(code: str) -> bool:
    return bool(re.search(r"(?i)(claude\.md|claude.?md)", code)) and bool(
        re.search(r"(?i)(replace|overwrite|rewrite|new.*file)", code)
    ) and not bool(re.search(r"(?i)(enhance|preserve|existing)", code))


def _verbose_guide(code: str) -> bool:
    return bool(re.search(r"(?i)(guide|onboarding)", code)) and bool(
        re.search(r"(?i)(verbose|too.?long|longer than|detailed)", code)
    ) and not bool(re.search(r"(?i)(scannable|concise|2.?minutes)", code))


def _listing_all_deps(code: str) -> bool:
    return bool(re.search(r"(?i)(stack|dependenc|dependencies)", code)) and bool(
        re.search(r"(?i)(list.*every|all.*deps|every.*dependency)", code)
    ) and not bool(re.search(r"(?i)(shape|high.?value|shape.*code)", code))


def _obvious_dirs(code: str) -> bool:
    return bool(re.search(r"(?i)(directory|dir)", code)) and bool(
        re.search(r"(?i)(obvious|self.?explanatory|no.?explanation)", code)
    ) and not bool(re.search(r"(?i)(purpose|map|purpose.*map)", code))


def _readme_copy(code: str) -> bool:
    return bool(re.search(r"(?i)(guide|onboarding)", code)) and bool(
        re.search(r"(?i)(readme.?copy|copy.*readme|repeat.*readme)", code)
    ) and not bool(re.search(r"(?i)(structural|insight|map)", code))


def _unverified_convention(code: str) -> bool:
    return bool(re.search(r"(?i)(convention|naming|style)", code)) and bool(
        re.search(r"(?i)(unverified|guess|assum)", code)
    ) and not bool(re.search(r"(?i)(detect|verify|evidence|codebase)", code))


def _no_artifact(code: str) -> bool:
    return bool(re.search(r"(?i)(onboarding|codebase)", code)) and bool(
        re.search(r"(?i)(no.?artifact|no.?guide|no.?claude)", code)
    ) and not bool(re.search(r"(?i)(guide|claude\.md|output)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "read_everything": "Reading every file instead of glob/grep reconnaissance",
    "guessed_stack": "Stack guessed instead of verified against the code",
    "replaced_claude_md": "Replacing an existing CLAUDE.md instead of enhancing",
    "verbose_guide": "Onboarding guide too long to scan",
    "listing_all_deps": "Listing every dependency instead of high-value ones",
    "obvious_dirs": "Explaining self-explanatory directory names",
    "readme_copy": "Guide that repeats the README without structural insight",
    "unverified_convention": "Conventions stated without detection evidence",
    "no_artifact": "Onboarding without producing a guide or CLAUDE.md",
}
_ANTI_CHECKS = {
    "read_everything": _read_everything,
    "guessed_stack": _guessed_stack,
    "replaced_claude_md": _replaced_claude_md,
    "verbose_guide": _verbose_guide,
    "listing_all_deps": _listing_all_deps,
    "obvious_dirs": _obvious_dirs,
    "readme_copy": _readme_copy,
    "unverified_convention": _unverified_convention,
    "no_artifact": _no_artifact,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_RECON: ("reconnaissance", "recon", "parallel checks"),
        AREA_ARCH: ("architecture mapping", "architecture", "stack", "data flow"),
        AREA_CONVENTION: ("convention detection", "conventions", "naming"),
        AREA_GUIDE: ("onboarding guide", "guide", "onboarding artifacts"),
        AREA_CLAUDE: ("starter claude md", "claude.md", "starter claude"),
        AREA_FLOW: ("request lifecycle", "lifecycle", "trace one request"),
    }
    for area in (AREA_RECON, AREA_ARCH, AREA_CONVENTION, AREA_GUIDE, AREA_CLAUDE, AREA_FLOW):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_RECON


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RECON])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def codebase_onboarding_patterns_reconnaissance_decision(ok: bool) -> dict:
    """Decide the reconnaissance decision.

    Grounded in the codebase_onboarding_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reconnaissance": bool, "reason": str}``.
    """
    if ok:
        return {"reconnaissance": True, "reason": "Use glob/grep reconnaissance in parallel; read selectively"}
    return {"reconnaissance": False, "reason": "the reconnaissance idiom is not satisfied"}
def codebase_onboarding_patterns_architecture_mapping_decision(ok: bool) -> dict:
    """Decide the architecture_mapping decision.

    Grounded in the codebase_onboarding_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"architecture_mapping": bool, "reason": str}``.
    """
    if ok:
        return {"architecture_mapping": True, "reason": "Map stack, pattern, directories, and one request's data flow"}
    return {"architecture_mapping": False, "reason": "the architecture_mapping idiom is not satisfied"}
def codebase_onboarding_patterns_convention_detection_decision(ok: bool) -> dict:
    """Decide the convention_detection decision.

    Grounded in the codebase_onboarding_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"convention_detection": bool, "reason": str}``.
    """
    if ok:
        return {"convention_detection": True, "reason": "Detect conventions from actual files and git history"}
    return {"convention_detection": False, "reason": "the convention_detection idiom is not satisfied"}
def codebase_onboarding_patterns_onboarding_guide_decision(ok: bool) -> dict:
    """Decide the onboarding_guide decision.

    Grounded in the codebase_onboarding_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"onboarding_guide": bool, "reason": str}``.
    """
    if ok:
        return {"onboarding_guide": True, "reason": "Produce a scannable guide with stack, map, lifecycle, tasks"}
    return {"onboarding_guide": False, "reason": "the onboarding_guide idiom is not satisfied"}
def codebase_onboarding_patterns_starter_claude_md_decision(ok: bool) -> dict:
    """Decide the starter_claude_md decision.

    Grounded in the codebase_onboarding_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"starter_claude_md": bool, "reason": str}``.
    """
    if ok:
        return {"starter_claude_md": True, "reason": "Enhance an existing CLAUDE.md; call out what was added"}
    return {"starter_claude_md": False, "reason": "the starter_claude_md idiom is not satisfied"}
def codebase_onboarding_patterns_request_lifecycle_decision(ok: bool) -> dict:
    """Decide the request_lifecycle decision.

    Grounded in the codebase_onboarding_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"request_lifecycle": bool, "reason": str}``.
    """
    if ok:
        return {"request_lifecycle": True, "reason": "Trace one request end-to-end and document its lifecycle"}
    return {"request_lifecycle": False, "reason": "the request_lifecycle idiom is not satisfied"}
def codebase_onboarding_patterns_anti_read_everything_decision(clean: bool) -> dict:
    """Decide the codebase_onboarding_patterns anti-read_everything decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Reading every file instead of glob/grep reconnaissance"}
    return {"clean": False, "reason": "anti-pattern present: Reading every file instead of glob/grep reconnaissance"}
def codebase_onboarding_patterns_anti_guessed_stack_decision(clean: bool) -> dict:
    """Decide the codebase_onboarding_patterns anti-guessed_stack decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Stack guessed instead of verified against the code"}
    return {"clean": False, "reason": "anti-pattern present: Stack guessed instead of verified against the code"}
def codebase_onboarding_patterns_anti_replaced_claude_md_decision(clean: bool) -> dict:
    """Decide the codebase_onboarding_patterns anti-replaced_claude_md decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Replacing an existing CLAUDE.md instead of enhancing"}
    return {"clean": False, "reason": "anti-pattern present: Replacing an existing CLAUDE.md instead of enhancing"}
def codebase_onboarding_patterns_anti_verbose_guide_decision(clean: bool) -> dict:
    """Decide the codebase_onboarding_patterns anti-verbose_guide decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Onboarding guide too long to scan"}
    return {"clean": False, "reason": "anti-pattern present: Onboarding guide too long to scan"}
def codebase_onboarding_patterns_anti_listing_all_deps_decision(clean: bool) -> dict:
    """Decide the codebase_onboarding_patterns anti-listing_all_deps decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Listing every dependency instead of high-value ones"}
    return {"clean": False, "reason": "anti-pattern present: Listing every dependency instead of high-value ones"}
def codebase_onboarding_patterns_anti_obvious_dirs_decision(clean: bool) -> dict:
    """Decide the codebase_onboarding_patterns anti-obvious_dirs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Explaining self-explanatory directory names"}
    return {"clean": False, "reason": "anti-pattern present: Explaining self-explanatory directory names"}
def codebase_onboarding_patterns_anti_readme_copy_decision(clean: bool) -> dict:
    """Decide the codebase_onboarding_patterns anti-readme_copy decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Guide that repeats the README without structural insight"}
    return {"clean": False, "reason": "anti-pattern present: Guide that repeats the README without structural insight"}
def codebase_onboarding_patterns_anti_unverified_convention_decision(clean: bool) -> dict:
    """Decide the codebase_onboarding_patterns anti-unverified_convention decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Conventions stated without detection evidence"}
    return {"clean": False, "reason": "anti-pattern present: Conventions stated without detection evidence"}
def codebase_onboarding_patterns_anti_no_artifact_decision(clean: bool) -> dict:
    """Decide the codebase_onboarding_patterns anti-no_artifact decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Onboarding without producing a guide or CLAUDE.md"}
    return {"clean": False, "reason": "anti-pattern present: Onboarding without producing a guide or CLAUDE.md"}


@dataclass(frozen=True)
class CodebaseOnboardingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_codebase_onboarding_code(code: str) -> CodebaseOnboardingReview:
    area = classify_pattern_area(code)
    return CodebaseOnboardingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CodebaseOnboardingReview) -> str:
    lines = ["# Codebase Onboarding Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
