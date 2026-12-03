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
]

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
