"""Angular developer patterns core (S397).

Deterministic, stdlib-only model of ECC's `angular-developer` skill:
project scaffolding, components, reactivity with Signals, forms,
dependency injection, routing, styling/animations, accessibility, testing,
and tooling for Angular applications. The skill ships guidance and
reference pointers; the adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review
machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Angular
  pattern area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (null signal form field values, accessing field state
  without calling the field, older form API when Signal Forms available,
  HTML attrs on formField, inject outside injection context, effect for
  derived state, $parent.$index in @for);
* ``AngularReview`` / ``review_angular_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The Angular runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PROJECTS", "AREA_COMPONENTS", "AREA_SIGNALS", "AREA_FORMS",
    "AREA_DI", "AREA_ROUTING", "AREA_STYLING", "AREA_A11Y",
    "AREA_TESTING", "AREA_TOOLING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AngularReview", "review_angular_code", "format_review",
]

AREA_PROJECTS = "projects"
AREA_COMPONENTS = "components"
AREA_SIGNALS = "reactivity_signals"
AREA_FORMS = "forms"
AREA_DI = "dependency_injection"
AREA_ROUTING = "routing"
AREA_STYLING = "styling_animations"
AREA_A11Y = "accessibility"
AREA_TESTING = "testing"
AREA_TOOLING = "tooling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PROJECTS: "ng new scaffolding, version selection, CLI project setup",
    AREA_COMPONENTS: "component anatomy, inputs/outputs, host elements, control flow",
    AREA_SIGNALS: "signal, computed, linkedSignal, resource, effect, untracked",
    AREA_FORMS: "signal forms, reactive forms, template-driven forms",
    AREA_DI: "inject(), providedIn, InjectionToken, injection context, injectors",
    AREA_ROUTING: "routes, lazy loading, outlets, guards, resolvers, rendering",
    AREA_STYLING: "component styles, Tailwind, animations",
    AREA_A11Y: "Angular Aria headless components, ARIA attributes",
    AREA_TESTING: "unit testing, TestBed, component harnesses, E2E",
    AREA_TOOLING: "Angular CLI, MCP server, build tooling",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_PROJECTS: "Use the latest stable Angular and the Angular CLI (or npx) to scaffold projects",
    AREA_COMPONENTS: "Use signal-based inputs/outputs, model inputs, and @if/@for/@switch control flow",
    AREA_SIGNALS: "Use signal/computed for state, linkedSignal for dependent state, resource for async, effect sparingly",
    AREA_FORMS: "Prefer signal forms for new apps; reactive forms for complex forms; template-driven for simple forms",
    AREA_DI: "Use inject() within an injection context and providedIn: 'root' for root services",
    AREA_ROUTING: "Define routes with lazy loading, use guards for access control, and resolvers for prefetch",
    AREA_STYLING: "Use component styles with encapsulation, Tailwind for utility styling, native CSS for animations",
    AREA_A11Y: "Build headless accessible components with Angular Aria and correct ARIA attributes",
    AREA_TESTING: "Use TestBed for units, component harnesses for interaction, and Cypress/Playwright for E2E",
    AREA_TOOLING: "Use the Angular CLI for scaffolding/generation and run ng build to verify",
}

# Anti-pattern -> detection predicate over code text.
def _null_signal_field(code: str) -> bool:
    return bool(re.search(r"\bsignal\s*\(\s*(null|undefined)\s*\)", code))


def _field_state_no_call(code: str) -> bool:
    # accessing a form field state flag without calling the field first
    return bool(re.search(r"\.\w+\.(valid|invalid|dirty|touched|value)\b", code))


def _older_form_api(code: str) -> bool:
    return bool(re.search(r"\b(formBuilder|FormControl|FormGroup|reactiveForm|fb\.group|formControl)\b", code)) and "signal form" not in code.lower()


def _html_attr_on_formfield(code: str) -> bool:
    return bool(re.search(r"\[formField\][^>]*\b(min|max|value|disabled|readonly)\b", code))


def _inject_outside_context(code: str) -> bool:
    return bool(re.search(r"\binject\s*\(", code)) and "runInInjectionContext" not in code


def _effect_for_derived(code: str) -> bool:
    return bool(re.search(r"\beffect\s*\(", code)) and "computed" not in code


def _parent_index_in_for(code: str) -> bool:
    return bool(re.search(r"\$parent\.\$index", code))


ANTI_PATTERNS: Dict[str, str] = {
    "null_signal_field": "using null/undefined as initial signal form field value",
    "field_state_no_call": "accessing form field state without calling the field first",
    "older_form_api": "starting new forms with an older form API when Signal Forms are available",
    "html_attr_on_formfield": "setting HTML attributes on [formField] instead of schema rules",
    "inject_outside_context": "calling inject() outside an injection context",
    "effect_for_derived": "using effect() for derived state that should use computed()",
    "parent_index_in_for": "referencing $parent.$index in nested @for loops",
}
_ANTI_CHECKS = {
    "null_signal_field": _null_signal_field,
    "field_state_no_call": _field_state_no_call,
    "older_form_api": _older_form_api,
    "html_attr_on_formfield": _html_attr_on_formfield,
    "inject_outside_context": _inject_outside_context,
    "effect_for_derived": _effect_for_derived,
    "parent_index_in_for": _parent_index_in_for,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into an Angular pattern area.

    Matches keyword signals; defaults to components for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_PROJECTS: ("project", "ng new", "scaffold", "angular cli new", "create project", "project setup"),
        AREA_COMPONENTS: ("component", "@input", "@output", "host element", "@if", "@for", "@switch", "model input"),
        AREA_SIGNALS: ("signal", "computed", "linkedsignal", "resource", "effect", "untracked", "reactivity"),
        AREA_FORMS: ("form", "signal form", "reactive form", "template-driven", "formfield", "form control"),
        AREA_DI: ("dependency injection", "inject(", "providedin", "injectiontoken", "injection context", "injector"),
        AREA_ROUTING: ("routing", "route", "lazy load", "router-outlet", "guard", "resolver", "routerlink"),
        AREA_STYLING: ("styling", "tailwind", "animation", "component style", "css", "view transition"),
        AREA_A11Y: ("accessibility", "aria", "angular aria", "headless component", "accordion", "listbox", "combobox"),
        AREA_TESTING: ("testing", "test", "testbed", "component harness", "e2e", "cypress", "playwright"),
        AREA_TOOLING: ("tooling", "angular cli", "mcp server", "ng build", "cli tooling", "generation"),
    }
    for area in (AREA_PROJECTS, AREA_COMPONENTS, AREA_FORMS, AREA_SIGNALS,
                 AREA_DI, AREA_ROUTING, AREA_STYLING, AREA_A11Y,
                 AREA_TESTING, AREA_TOOLING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_COMPONENTS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_COMPONENTS])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Angular anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class AngularReview:
    """A deterministic Angular code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_angular_code(code: str) -> AngularReview:
    """Review Angular code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return AngularReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: AngularReview) -> str:
    """Render the Angular code review report."""
    lines = ["# Angular Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
