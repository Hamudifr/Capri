"""SwiftUI patterns core (S385).

Deterministic, stdlib-only model of ECC's swiftui-patterns skill: declarative,
performant SwiftUI interfaces on Apple platforms. The skill ships code
examples, a property-wrapper selection table, and anti-patterns; the
adoptable deterministic core is the **classification, idiom (property
wrapper / technique) selection, anti-pattern detection, and review
machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the SwiftUI
  pattern area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (legacy ObservableObject wrappers, async work in body/init,
  view models as @State in child views, AnyView type erasure, ignoring
  Sendable);
* ``SwiftUIReview`` / ``review_swiftui_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The Swift/Xcode build is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_STATE", "AREA_COMPOSITION", "AREA_NAVIGATION", "AREA_PERFORMANCE",
    "AREA_PREVIEWS", "AREA_ENVIRONMENT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SwiftUIReview", "review_swiftui_code", "format_review",
]

AREA_STATE = "state_management"
AREA_COMPOSITION = "view_composition"
AREA_NAVIGATION = "navigation"
AREA_PERFORMANCE = "performance"
AREA_PREVIEWS = "previews"
AREA_ENVIRONMENT = "environment"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STATE: "@State, @Binding, @Observable, @Bindable property wrappers",
    AREA_COMPOSITION: "subview extraction, ViewModifier, @ViewBuilder",
    AREA_NAVIGATION: "NavigationStack, NavigationPath, navigationDestination",
    AREA_PERFORMANCE: "LazyVStack/LazyHStack, stable IDs, Equatable, .task",
    AREA_PREVIEWS: "#Preview macro with inline mock data",
    AREA_ENVIRONMENT: "@Environment dependency injection",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_STATE: "Use the simplest wrapper: @State for view-local values, @Binding for two-way parent links, @Observable for owned models",
    AREA_COMPOSITION: "Extract small focused subviews and reuse styling via ViewModifier",
    AREA_NAVIGATION: "Use NavigationStack with NavigationPath and navigationDestination for type-safe routing",
    AREA_PERFORMANCE: "Use LazyVStack/LazyHStack, stable Identifiable IDs, .task for async work, and Equatable to skip re-renders",
    AREA_PREVIEWS: "Use the #Preview macro with inline mock data for fast iteration",
    AREA_ENVIRONMENT: "Replace @EnvironmentObject with @Environment for shared dependency injection",
}

# Anti-pattern -> detection predicate over code text.
def _legacy_wrappers(code: str) -> bool:
    return bool(re.search(r"(ObservableObject|@Published|@StateObject|@EnvironmentObject)", code))


def _async_in_body(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*(var|func)\s+body\b.*\b(await|Task\s*\{|async)", code)) or bool(
        re.search(r"(?m)^\s*(init|var body)\b[^\n]*\b(await|async)\b", code)
    )


def _viewmodel_as_state_child(code: str) -> bool:
    return bool(re.search(
        r"@State\s+(?:private\s+)?var\s+\w+\s*=\s*\w*(?:VM|ViewModel)\w*\s*\(",
        code,
    ))


def _anyview(code: str) -> bool:
    return "AnyView" in code


def _ignore_sendable(code: str) -> bool:
    # actor present but the data crossing its boundary is not marked Sendable
    # or handled with nonisolated.
    return "actor" in code and "Sendable" not in code and "nonisolated" not in code


ANTI_PATTERNS: Dict[str, str] = {
    "legacy_wrappers": "ObservableObject/@Published/@StateObject/@EnvironmentObject in new code",
    "async_in_body": "async work directly in body or init instead of .task/load methods",
    "viewmodel_as_state": "view model as @State in a child view that does not own the data",
    "anyview": "AnyView type erasure instead of @ViewBuilder or Group",
    "ignore_sendable": "ignoring Sendable requirements when passing data to/from actors",
}
_ANTI_CHECKS = {
    "legacy_wrappers": _legacy_wrappers,
    "async_in_body": _async_in_body,
    "viewmodel_as_state": _viewmodel_as_state_child,
    "anyview": _anyview,
    "ignore_sendable": _ignore_sendable,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a SwiftUI pattern area.

    Matches keyword signals; defaults to state_management for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_STATE: ("@state", "@binding", "@observable", "@bindable", "property wrapper", "state management", "view model"),
        AREA_COMPOSITION: ("subview", "view modifier", "viewcomposition", "composition", "viewbuilder", "extract"),
        AREA_NAVIGATION: ("navigationstack", "navigationpath", "navigation", "navigationdestination", "routing"),
        AREA_PERFORMANCE: ("performance", "lazyvstack", "lazyhstack", "stable id", "identifable", "equatable", "re-render", "render"),
        AREA_PREVIEWS: ("preview", "#preview", "mock data", "swiftui preview"),
        AREA_ENVIRONMENT: ("@environment", "environment injection", "dependency injection", ".environment("),
    }
    for area in (AREA_STATE, AREA_COMPOSITION, AREA_NAVIGATION, AREA_PERFORMANCE,
                 AREA_PREVIEWS, AREA_ENVIRONMENT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_STATE


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_STATE])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented SwiftUI anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class SwiftUIReview:
    """A deterministic SwiftUI code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_swiftui_code(code: str) -> SwiftUIReview:
    """Review SwiftUI code: classify the area, detect anti-patterns,
    recommend an idiom."""
    area = classify_pattern_area(code)
    return SwiftUIReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: SwiftUIReview) -> str:
    """Render the SwiftUI code review report."""
    lines = ["# SwiftUI Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
