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
"angular_projects_decision", ]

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


def angular_projects_decision(latest_cli: bool) -> Dict[str, object]:
    """Decide the Angular projects decision.

    Mirrors the projects idiom: use the latest stable Angular and the
    Angular CLI (or npx) to scaffold projects.

    Args:
        latest_cli: whether the latest stable Angular CLI scaffolds projects.

    Returns:
        ``{"latest_cli": bool, "reason": str}``.
    """
    if latest_cli:
        return {"latest_cli": True, "reason": "latest stable Angular scaffolded with the Angular CLI"}
    return {"latest_cli": False, "reason": "outdated scaffolding; use the latest stable Angular via the CLI"}


def angular_components_decision(signal_io: bool) -> Dict[str, object]:
    """Decide the Angular components decision.

    Mirrors the components idiom: signal-based inputs/outputs, model
    inputs, and @if/@for/@switch control flow.

    Args:
        signal_io: whether components use signal-based inputs/outputs.

    Returns:
        ``{"signal_io": bool, "reason": str}``.
    """
    if signal_io:
        return {"signal_io": True, "reason": "signal-based inputs/outputs with @if/@for/@switch control flow"}
    return {"signal_io": False, "reason": "components not signal-based; use signal inputs and new control flow"}


def angular_reactivity_decision(signal_computed: bool) -> Dict[str, object]:
    """Decide the Angular reactivity decision.

    Mirrors the reactivity_signals idiom: signal/computed for state,
    linkedSignal for dependent state, resource for async, effect sparingly.

    Args:
        signal_computed: whether signal/computed are used for state.

    Returns:
        ``{"signal_computed": bool, "reason": str}``.
    """
    if signal_computed:
        return {"signal_computed": True, "reason": "state via signal/computed, linkedSignal for dependents, resource for async"}
    return {"signal_computed": False, "reason": "state not signal-based; use signal/computed for state"}


def angular_forms_decision(signal_forms: bool) -> Dict[str, object]:
    """Decide the Angular forms decision.

    Mirrors the forms idiom: prefer signal forms for new apps; reactive
    forms for complex forms; template-driven for simple forms.

    Args:
        signal_forms: whether signal forms are preferred for new apps.

    Returns:
        ``{"signal_forms": bool, "reason": str}``.
    """
    if signal_forms:
        return {"signal_forms": True, "reason": "signal forms for new apps, reactive for complex, template-driven for simple"}
    return {"signal_forms": False, "reason": "new apps not on signal forms; adopt signal forms"}


def angular_di_decision(injection_context: bool) -> Dict[str, object]:
    """Decide the Angular dependency-injection decision.

    Mirrors the dependency_injection idiom: use inject() within an
    injection context and providedIn: 'root' for root services.

    Args:
        injection_context: whether inject() is used within a context.

    Returns:
        ``{"in_context": bool, "reason": str}``.
    """
    if injection_context:
        return {"in_context": True, "reason": "inject() used within an injection context, root services via providedIn"}
    return {"in_context": False, "reason": "inject() used outside a context; provide services with providedIn"}


def angular_routing_decision(lazy_routes: bool) -> Dict[str, object]:
    """Decide the Angular routing decision.

    Mirrors the routing idiom: define routes with lazy loading, use
    guards for access control, and resolvers for prefetch.

    Args:
        lazy_routes: whether routes are lazy with guards.

    Returns:
        ``{"lazy_routes": bool, "reason": str}``.
    """
    if lazy_routes:
        return {"lazy_routes": True, "reason": "routes lazy-loaded, with guards for access and resolvers for prefetch"}
    return {"lazy_routes": False, "reason": "routes not lazy; enable lazy loading and add guards"}


def angular_styling_decision(encapsulated: bool) -> Dict[str, object]:
    """Decide the Angular styling/animations decision.

    Mirrors the styling_animations idiom: component styles with
    encapsulation, Tailwind for utility styling, native CSS for animations.

    Args:
        encapsulated: whether component styles use encapsulation.

    Returns:
        ``{"encapsulated": bool, "reason": str}``.
    """
    if encapsulated:
        return {"encapsulated": True, "reason": "component styles encapsulated, Tailwind for utilities, native CSS for animation"}
    return {"encapsulated": False, "reason": "styles leak; use component style encapsulation"}


def angular_a11y_decision(headless: bool) -> Dict[str, object]:
    """Decide the Angular accessibility decision.

    Mirrors the accessibility idiom: build headless accessible components
    with Angular Aria and correct ARIA attributes.

    Args:
        headless: whether components are headless and accessible.

    Returns:
        ``{"accessible": bool, "reason": str}``.
    """
    if headless:
        return {"accessible": True, "reason": "headless accessible components with Angular Aria and correct ARIA"}
    return {"accessible": False, "reason": "components not accessible; build headless components with ARIA"}


def angular_testing_decision(testbed: bool) -> Dict[str, object]:
    """Decide the Angular testing decision.

    Mirrors the testing idiom: TestBed for units, component harnesses for
    interaction, and Cypress/Playwright for E2E.

    Args:
        testbed: whether TestBed and harnesses are used.

    Returns:
        ``{"testbed": bool, "reason": str}``.
    """
    if testbed:
        return {"testbed": True, "reason": "TestBed for units, component harnesses for interaction, E2E via Cypress/Playwright"}
    return {"testbed": False, "reason": "tests not using TestBed/harnesses; adopt them with E2E"}


def angular_tooling_decision(cli_verified: bool) -> Dict[str, object]:
    """Decide the Angular tooling decision.

    Mirrors the tooling idiom: use the Angular CLI for
    scaffolding/generation and run ng build to verify.

    Args:
        cli_verified: whether the CLI is used and ng build verifies.

    Returns:
        ``{"cli_verified": bool, "reason": str}``.
    """
    if cli_verified:
        return {"cli_verified": True, "reason": "Angular CLI for scaffolding and ng build to verify"}
    return {"cli_verified": False, "reason": "not verified via ng build; use the Angular CLI and run ng build"}


def angular_anti_null_signal_decision(signal: bool) -> Dict[str, object]:
    """Decide the Angular anti-null-signal-field decision.

    Args:
        signal: whether state uses a signal rather than a null field.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if signal:
        return {"clean": True, "reason": "state uses a signal, not a plain null field"}
    return {"clean": False, "reason": "state held in a plain null field; use a signal instead"}


def angular_anti_parent_index_for_decision(stable_key: bool) -> Dict[str, object]:
    """Decide the Angular anti-parent-index-in-for decision.

    Args:
        stable_key: whether @for uses a stable key, not the parent index.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if stable_key:
        return {"clean": True, "reason": "@for uses a stable key, not the parent index"}
    return {"clean": False, "reason": "@for keyed by the parent index; use a stable key"}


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
