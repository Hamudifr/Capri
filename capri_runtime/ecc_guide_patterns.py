"""ECC Guide patterns core (S498).

Deterministic, stdlib-only model of ECC's `ecc-guide` skill: answering
ECC questions by reading the live repo surface (agents, skills,
commands, hooks, rules, install profiles, docs) instead of memory. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> guide area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (memory answer, full catalog dump, catalog instead of
  skill, unmanaged install, unverified component, stale catalog,
  retired shim, claim without check);
* ``EccGuideReview`` / ``review_ecc_guide_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SOURCE", "AREA_SURFACE", "AREA_NAVIGATE", "AREA_INSTALL", "AREA_STYLE",
    "AREA_ONBOARD", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "EccGuideReview", "review_ecc_guide_code", "format_review",
"ecc_guide_patterns_live_source_decision", "ecc_guide_patterns_surface_map_decision", "ecc_guide_patterns_navigation_decision", "ecc_guide_patterns_install_guidance_decision", "ecc_guide_patterns_response_style_decision", "ecc_guide_patterns_onboarding_decision", "ecc_guide_patterns_anti_memory_answer_decision", "ecc_guide_patterns_anti_full_catalog_dump_decision", "ecc_guide_patterns_anti_catalog_instead_of_skill_decision", "ecc_guide_patterns_anti_unmanaged_install_decision", "ecc_guide_patterns_anti_unverified_component_decision", "ecc_guide_patterns_anti_stale_catalog_decision", "ecc_guide_patterns_anti_retired_shim_decision", "ecc_guide_patterns_anti_claim_without_check_decision", ]

AREA_SOURCE = "live_source"
AREA_SURFACE = "surface_map"
AREA_NAVIGATE = "navigation"
AREA_INSTALL = "install_guidance"
AREA_STYLE = "response_style"
AREA_ONBOARD = "onboarding"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SOURCE: "Answer from current files, not memory",
    AREA_SURFACE: "Repository map of agents, skills, commands, hooks, rules, profiles",
    AREA_NAVIGATE: "Lead with the answer, then exact file/command to inspect",
    AREA_INSTALL: "Managed install paths via scripts/install-plan.js",
    AREA_STYLE: "Short recommendation shape; avoid catalog dumps",
    AREA_ONBOARD: "Short menu for new users; point to README and /project-init",
}

IDIOMS: Dict[str, str] = {
    AREA_SOURCE: "Inspect the relevant files before answering",
    AREA_SURFACE: "Use the smallest set of live reads for the question",
    AREA_NAVIGATE: "Lead with the answer, then the file to inspect and a next action",
    AREA_INSTALL: "Use the managed installer; warn against stacking installs",
    AREA_STYLE: "Avoid dumping catalogs; recommend a single path",
    AREA_ONBOARD: "Give a short menu and point to README/project-init",
}


def _memory_answer(code: str) -> bool:
    return bool(re.search(r"(?i)(ecc|guide|skill|command)", code)) and bool(
        re.search(r"(?i)(from.?memory|remember|training|hardcode)", code)
    ) and not bool(re.search(r"(?i)(read|inspect|live|current files)", code))


def _full_catalog_dump(code: str) -> bool:
    return bool(re.search(r"(?i)(catalog|skill|command|list)", code)) and bool(
        re.search(r"(?i)(dump|full|every|all.*skills|list.*all)", code)
    ) and not bool(re.search(r"(?i)(smallest|recommend|one|select)", code))


def _catalog_instead_of_skill(code: str) -> bool:
    return bool(re.search(r"(?i)(command|slash.?command|catalog)", code)) and bool(
        re.search(r"(?i)(recommend|choose|prefer)", code)
    ) and not bool(re.search(r"(?i)(skill.?first|prefer.?skills|skills.?primary|use .?skill)", code))


def _unmanaged_install(code: str) -> bool:
    return bool(re.search(r"(?i)(install|installer)", code)) and bool(
        re.search(r"(?i)(copy|manual.?copy|cp -r|stack)", code)
    ) and not bool(re.search(r"(?i)(managed|install-plan|install-apply)", code))


def _unverified_component(code: str) -> bool:
    return bool(re.search(r"(?i)(component|skill|command|hook)", code)) and bool(
        re.search(r"(?i)(exists|available)", code)
    ) and not bool(re.search(r"(?i)(check|filesystem|verify|inspect)", code))


def _stale_catalog(code: str) -> bool:
    return bool(re.search(r"(?i)(catalog|count|feature|list)", code)) and bool(
        re.search(r"(?i)(stale|hardcoded|outdated|old)", code)
    ) and not bool(re.search(r"(?i)(live|current|dynamic)", code))


def _retired_shim(code: str) -> bool:
    return bool(re.search(r"(?i)(command|shim|slash.?command)", code)) and bool(
        re.search(r"(?i)(retired|deprecated|removed|old.*command)", code)
    ) and not bool(re.search(r"(?i)(skill.?first|recommend)", code))


def _claim_without_check(code: str) -> bool:
    return bool(re.search(r"(?i)(component|skill|install|profile)", code)) and bool(
        re.search(r"(?i)(claim|assert|exists|supports)", code)
    ) and not bool(re.search(r"(?i)(check|inspect|verify|filesystem)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "memory_answer": "Answering ECC questions from memory instead of live files",
    "full_catalog_dump": "Dumping every skill/command by default",
    "catalog_instead_of_skill": "Recommending commands when skills are the primary surface",
    "unmanaged_install": "Manual copies instead of the managed installer",
    "unverified_component": "Claiming a component exists without checking",
    "stale_catalog": "Hardcoded stale counts or feature lists",
    "retired_shim": "Recommending retired command shims",
    "claim_without_check": "Claiming capability without a filesystem check",
}
_ANTI_CHECKS = {
    "memory_answer": _memory_answer,
    "full_catalog_dump": _full_catalog_dump,
    "catalog_instead_of_skill": _catalog_instead_of_skill,
    "unmanaged_install": _unmanaged_install,
    "unverified_component": _unverified_component,
    "stale_catalog": _stale_catalog,
    "retired_shim": _retired_shim,
    "claim_without_check": _claim_without_check,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SOURCE: ("live source", "current files", "not memory", "inspect files"),
        AREA_SURFACE: ("surface map", "repository map", "repo map", "surface"),
        AREA_NAVIGATE: ("navigation", "lead with the answer", "exact file"),
        AREA_INSTALL: ("install guidance", "install", "install-plan", "managed install"),
        AREA_STYLE: ("response style", "recommendation shape", "catalog dump"),
        AREA_ONBOARD: ("onboarding", "new user", "guided path", "project-init"),
    }
    for area in (AREA_SOURCE, AREA_SURFACE, AREA_NAVIGATE, AREA_INSTALL, AREA_STYLE, AREA_ONBOARD):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SOURCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SOURCE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def ecc_guide_patterns_live_source_decision(ok: bool) -> dict:
    """Decide the live_source decision.

    Grounded in the ecc_guide_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"live_source": bool, "reason": str}``.
    """
    if ok:
        return {"live_source": True, "reason": "Inspect the relevant files before answering"}
    return {"live_source": False, "reason": "the live_source idiom is not satisfied"}
def ecc_guide_patterns_surface_map_decision(ok: bool) -> dict:
    """Decide the surface_map decision.

    Grounded in the ecc_guide_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"surface_map": bool, "reason": str}``.
    """
    if ok:
        return {"surface_map": True, "reason": "Use the smallest set of live reads for the question"}
    return {"surface_map": False, "reason": "the surface_map idiom is not satisfied"}
def ecc_guide_patterns_navigation_decision(ok: bool) -> dict:
    """Decide the navigation decision.

    Grounded in the ecc_guide_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"navigation": bool, "reason": str}``.
    """
    if ok:
        return {"navigation": True, "reason": "Lead with the answer, then the file to inspect and a next action"}
    return {"navigation": False, "reason": "the navigation idiom is not satisfied"}
def ecc_guide_patterns_install_guidance_decision(ok: bool) -> dict:
    """Decide the install_guidance decision.

    Grounded in the ecc_guide_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"install_guidance": bool, "reason": str}``.
    """
    if ok:
        return {"install_guidance": True, "reason": "Use the managed installer; warn against stacking installs"}
    return {"install_guidance": False, "reason": "the install_guidance idiom is not satisfied"}
def ecc_guide_patterns_response_style_decision(ok: bool) -> dict:
    """Decide the response_style decision.

    Grounded in the ecc_guide_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"response_style": bool, "reason": str}``.
    """
    if ok:
        return {"response_style": True, "reason": "Avoid dumping catalogs; recommend a single path"}
    return {"response_style": False, "reason": "the response_style idiom is not satisfied"}
def ecc_guide_patterns_onboarding_decision(ok: bool) -> dict:
    """Decide the onboarding decision.

    Grounded in the ecc_guide_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"onboarding": bool, "reason": str}``.
    """
    if ok:
        return {"onboarding": True, "reason": "Give a short menu and point to README/project-init"}
    return {"onboarding": False, "reason": "the onboarding idiom is not satisfied"}
def ecc_guide_patterns_anti_memory_answer_decision(clean: bool) -> dict:
    """Decide the ecc_guide_patterns anti-memory_answer decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Answering ECC questions from memory instead of live files"}
    return {"clean": False, "reason": "anti-pattern present: Answering ECC questions from memory instead of live files"}
def ecc_guide_patterns_anti_full_catalog_dump_decision(clean: bool) -> dict:
    """Decide the ecc_guide_patterns anti-full_catalog_dump decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dumping every skill/command by default"}
    return {"clean": False, "reason": "anti-pattern present: Dumping every skill/command by default"}
def ecc_guide_patterns_anti_catalog_instead_of_skill_decision(clean: bool) -> dict:
    """Decide the ecc_guide_patterns anti-catalog_instead_of_skill decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Recommending commands when skills are the primary surface"}
    return {"clean": False, "reason": "anti-pattern present: Recommending commands when skills are the primary surface"}
def ecc_guide_patterns_anti_unmanaged_install_decision(clean: bool) -> dict:
    """Decide the ecc_guide_patterns anti-unmanaged_install decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Manual copies instead of the managed installer"}
    return {"clean": False, "reason": "anti-pattern present: Manual copies instead of the managed installer"}
def ecc_guide_patterns_anti_unverified_component_decision(clean: bool) -> dict:
    """Decide the ecc_guide_patterns anti-unverified_component decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Claiming a component exists without checking"}
    return {"clean": False, "reason": "anti-pattern present: Claiming a component exists without checking"}
def ecc_guide_patterns_anti_stale_catalog_decision(clean: bool) -> dict:
    """Decide the ecc_guide_patterns anti-stale_catalog decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hardcoded stale counts or feature lists"}
    return {"clean": False, "reason": "anti-pattern present: Hardcoded stale counts or feature lists"}
def ecc_guide_patterns_anti_retired_shim_decision(clean: bool) -> dict:
    """Decide the ecc_guide_patterns anti-retired_shim decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Recommending retired command shims"}
    return {"clean": False, "reason": "anti-pattern present: Recommending retired command shims"}
def ecc_guide_patterns_anti_claim_without_check_decision(clean: bool) -> dict:
    """Decide the ecc_guide_patterns anti-claim_without_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Claiming capability without a filesystem check"}
    return {"clean": False, "reason": "anti-pattern present: Claiming capability without a filesystem check"}


@dataclass(frozen=True)
class EccGuideReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ecc_guide_code(code: str) -> EccGuideReview:
    area = classify_pattern_area(code)
    return EccGuideReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: EccGuideReview) -> str:
    lines = ["# ECC Guide Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
