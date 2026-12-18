"""Angular Developer patterns core (S561).

Deterministic, stdlib-only model of ECC's `angular-developer` skill:
generating Angular code and providing architectural guidance —
project/component/service generation, reactivity (signals,
linkedSignal, resource), forms, dependency injection, routing, SSR,
accessibility (ARIA), animations, styling, testing, and CLI tooling.
The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> angular area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no version analysis, no build check, non-CLI
  scaffolding, version pinned without prompt, css inlined without
  component styles, signal forms used on old version);
* ``AngularDeveloperReview`` / ``review_angular_developer_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PROJECT", "AREA_GENERATION", "AREA_REACTIVITY", "AREA_FORMS",
    "AREA_DI", "AREA_ROUTING", "AREA_TOOLING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AngularDeveloperReview", "review_angular_developer_code", "format_review",
"angular_developer_patterns_project_setup_decision", "angular_developer_patterns_code_generation_decision", "angular_developer_patterns_reactivity_decision", "angular_developer_patterns_forms_decision", "angular_developer_patterns_dependency_injection_decision", "angular_developer_patterns_routing_ssr_decision", "angular_developer_patterns_cli_tooling_decision", "angular_developer_patterns_anti_no_version_analysis_decision", "angular_developer_patterns_anti_no_build_check_decision", "angular_developer_patterns_anti_non_cli_scaffold_decision", "angular_developer_patterns_anti_version_pinned_without_prompt_decision", "angular_developer_patterns_anti_css_inlined_without_styles_decision", "angular_developer_patterns_anti_signal_forms_old_version_decision", ]

AREA_PROJECT = "project_setup"
AREA_GENERATION = "code_generation"
AREA_REACTIVITY = "reactivity"
AREA_FORMS = "forms"
AREA_DI = "dependency_injection"
AREA_ROUTING = "routing_ssr"
AREA_TOOLING = "cli_tooling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PROJECT: "Project setup: analyze the Angular version, choose CLI scaffolding and defaults",
    AREA_GENERATION: "Code generation: components, services, directives, pipes, guards, resolvers via CLI",
    AREA_REACTIVITY: "Reactivity: signals, linkedSignal, resource with version-aware guidance",
    AREA_FORMS: "Forms: signal forms, reactive forms, or template-driven chosen to match the version",
    AREA_DI: "Dependency injection: providers, injectables, and lazy loading boundaries",
    AREA_ROUTING: "Routing and SSR: lazy loading, route guards, server-side rendering setup",
    AREA_TOOLING: "CLI tooling: ng commands, Angular MCP server, build and test tooling",
}

IDIOMS: Dict[str, str] = {
    AREA_PROJECT: "Analyze the installed Angular version before choosing guidance or commands",
    AREA_GENERATION: "Scaffold with the Angular CLI and run ng build to verify",
    AREA_REACTIVITY: "Use signals where the version supports them and verify version compatibility",
    AREA_FORMS: "Pick the form style the target version actually supports",
    AREA_DI: "Provide dependencies at the right boundary with injectable services",
    AREA_ROUTING: "Lazy-load routes and guard them before enabling SSR",
    AREA_TOOLING: "Drive everything through the Angular CLI and verify builds",
}


def _no_version_analysis(code: str) -> bool:
    return bool(re.search(r"(?i)(angular|ng)", code)) and bool(
        re.search(r"(?i)(skip.*version.*check|no.*version.*analysis|version.*not.*analyzed|guidance.*without.*version)", code)
    ) and not bool(re.search(r"(?i)(version.*analyzed|ng.*version.*checked|version.*confirmed)", code))


def _no_build_check(code: str) -> bool:
    return bool(re.search(r"(?i)(ng build|angular)", code)) and bool(
        re.search(r"(?i)(no.*build.*check|skip.*ng.*build|build.*check.*skipped|build.*errors.*ignored)", code)
    ) and not bool(re.search(r"(?i)(ng.*build.*ran|build.*verified|build.*errors.*fixed)", code))


def _non_cli_scaffold(code: str) -> bool:
    return bool(re.search(r"(?i)(component|service|scaffold)", code)) and bool(
        re.search(r"(?i)(hand.*write.*component.*instead.*of.*cli|manual.*scaffold.*no.*ng.*generate|generate.*without.*ng.*cli)", code)
    ) and not bool(re.search(r"(?i)(ng.*generate.*used|cli.*scaffold)", code))


def _version_pinned_without_prompt(code: str) -> bool:
    return bool(re.search(r"(?i)(ng new|@angular/cli)", code)) and bool(
        re.search(r"(?i)(pin.*version.*without.*prompt|version.*pinned.*without.*prompt|version.*hardcoded.*new)", code)
    ) and not bool(re.search(r"(?i)(version.*requested.*by.*user|user.*specified.*version)", code))


def _css_inlined_without_styles(code: str) -> bool:
    return bool(re.search(r"(?i)(styles?|css)", code)) and bool(
        re.search(r"(?i)(global.*css.*no.*component.*styles|inline.*style.*no.*component.*css|style.*no.*scoped)", code)
    ) and not bool(re.search(r"(?i)(component.*styles.*used|scoped.*styles.*used)", code))


def _signal_forms_old_version(code: str) -> bool:
    return bool(re.search(r"(?i)(signal.*form|signalforms)", code)) and bool(
        re.search(r"(?i)(signal.*forms.*old.*version|signal.*forms.*unsupported.*version|signal.*form.*before.*supported)", code)
    ) and not bool(re.search(r"(?i)(version.*supports.*signal.*forms|signal.*forms.*version.*verified)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_version_analysis": "Providing Angular guidance without analyzing the project version",
    "no_build_check": "Finishing code generation without running ng build to verify",
    "non_cli_scaffold": "Hand-writing components or scaffolding instead of using the Angular CLI",
    "version_pinned_without_prompt": "Pinning an Angular version when the user never requested one",
    "css_inlined_without_styles": "Using global CSS or inline styles without component styles",
    "signal_forms_old_version": "Using signal forms on an Angular version that does not support them",
}
_ANTI_CHECKS = {
    "no_version_analysis": _no_version_analysis,
    "no_build_check": _no_build_check,
    "non_cli_scaffold": _non_cli_scaffold,
    "version_pinned_without_prompt": _version_pinned_without_prompt,
    "css_inlined_without_styles": _css_inlined_without_styles,
    "signal_forms_old_version": _signal_forms_old_version,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PROJECT: ("project", "ng new", "scaffold", "setup", "version"),
        AREA_GENERATION: ("component", "service", "directive", "pipe", "guard", "resolver", "generate"),
        AREA_REACTIVITY: ("signal", "linkedsignal", "resource", "reactivity", "reactive"),
        AREA_FORMS: ("form", "forms"),
        AREA_DI: ("dependency injection", "injectable", "provider", "di"),
        AREA_ROUTING: ("routing", "route", "lazy", "ssr", "navigation"),
        AREA_TOOLING: ("cli", "tooling", "ng build", "mcp", "angular cli"),
    }
    for area in (AREA_PROJECT, AREA_GENERATION, AREA_REACTIVITY, AREA_FORMS, AREA_DI, AREA_ROUTING, AREA_TOOLING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PROJECT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PROJECT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def angular_developer_patterns_project_setup_decision(ok: bool) -> dict:
    """Decide the project_setup decision.

    Grounded in the angular_developer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"project_setup": bool, "reason": str}``.
    """
    if ok:
        return {"project_setup": True, "reason": "Analyze the installed Angular version before choosing guidance or commands"}
    return {"project_setup": False, "reason": "the project_setup idiom is not satisfied"}
def angular_developer_patterns_code_generation_decision(ok: bool) -> dict:
    """Decide the code_generation decision.

    Grounded in the angular_developer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"code_generation": bool, "reason": str}``.
    """
    if ok:
        return {"code_generation": True, "reason": "Scaffold with the Angular CLI and run ng build to verify"}
    return {"code_generation": False, "reason": "the code_generation idiom is not satisfied"}
def angular_developer_patterns_reactivity_decision(ok: bool) -> dict:
    """Decide the reactivity decision.

    Grounded in the angular_developer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reactivity": bool, "reason": str}``.
    """
    if ok:
        return {"reactivity": True, "reason": "Use signals where the version supports them and verify version compatibility"}
    return {"reactivity": False, "reason": "the reactivity idiom is not satisfied"}
def angular_developer_patterns_forms_decision(ok: bool) -> dict:
    """Decide the forms decision.

    Grounded in the angular_developer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"forms": bool, "reason": str}``.
    """
    if ok:
        return {"forms": True, "reason": "Pick the form style the target version actually supports"}
    return {"forms": False, "reason": "the forms idiom is not satisfied"}
def angular_developer_patterns_dependency_injection_decision(ok: bool) -> dict:
    """Decide the dependency_injection decision.

    Grounded in the angular_developer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_injection": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_injection": True, "reason": "Provide dependencies at the right boundary with injectable services"}
    return {"dependency_injection": False, "reason": "the dependency_injection idiom is not satisfied"}
def angular_developer_patterns_routing_ssr_decision(ok: bool) -> dict:
    """Decide the routing_ssr decision.

    Grounded in the angular_developer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"routing_ssr": bool, "reason": str}``.
    """
    if ok:
        return {"routing_ssr": True, "reason": "Lazy-load routes and guard them before enabling SSR"}
    return {"routing_ssr": False, "reason": "the routing_ssr idiom is not satisfied"}
def angular_developer_patterns_cli_tooling_decision(ok: bool) -> dict:
    """Decide the cli_tooling decision.

    Grounded in the angular_developer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cli_tooling": bool, "reason": str}``.
    """
    if ok:
        return {"cli_tooling": True, "reason": "Drive everything through the Angular CLI and verify builds"}
    return {"cli_tooling": False, "reason": "the cli_tooling idiom is not satisfied"}
def angular_developer_patterns_anti_no_version_analysis_decision(clean: bool) -> dict:
    """Decide the angular_developer_patterns anti-no_version_analysis decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Providing Angular guidance without analyzing the project version"}
    return {"clean": False, "reason": "anti-pattern present: Providing Angular guidance without analyzing the project version"}
def angular_developer_patterns_anti_no_build_check_decision(clean: bool) -> dict:
    """Decide the angular_developer_patterns anti-no_build_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Finishing code generation without running ng build to verify"}
    return {"clean": False, "reason": "anti-pattern present: Finishing code generation without running ng build to verify"}
def angular_developer_patterns_anti_non_cli_scaffold_decision(clean: bool) -> dict:
    """Decide the angular_developer_patterns anti-non_cli_scaffold decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hand-writing components or scaffolding instead of using the Angular CLI"}
    return {"clean": False, "reason": "anti-pattern present: Hand-writing components or scaffolding instead of using the Angular CLI"}
def angular_developer_patterns_anti_version_pinned_without_prompt_decision(clean: bool) -> dict:
    """Decide the angular_developer_patterns anti-version_pinned_without_prompt decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Pinning an Angular version when the user never requested one"}
    return {"clean": False, "reason": "anti-pattern present: Pinning an Angular version when the user never requested one"}
def angular_developer_patterns_anti_css_inlined_without_styles_decision(clean: bool) -> dict:
    """Decide the angular_developer_patterns anti-css_inlined_without_styles decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using global CSS or inline styles without component styles"}
    return {"clean": False, "reason": "anti-pattern present: Using global CSS or inline styles without component styles"}
def angular_developer_patterns_anti_signal_forms_old_version_decision(clean: bool) -> dict:
    """Decide the angular_developer_patterns anti-signal_forms_old_version decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using signal forms on an Angular version that does not support them"}
    return {"clean": False, "reason": "anti-pattern present: Using signal forms on an Angular version that does not support them"}


@dataclass(frozen=True)
class AngularDeveloperReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_angular_developer_code(code: str) -> AngularDeveloperReview:
    area = classify_pattern_area(code)
    return AngularDeveloperReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AngularDeveloperReview) -> str:
    lines = ["# Angular Developer Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
