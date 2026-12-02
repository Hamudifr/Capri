"""UI to Vue conversion patterns core (S421).

Deterministic, stdlib-only model of ECC's `ui-to-vue` skill: batch
converting UI design screenshots into Vue 3 Composition API component
code (with Vant, Element Plus, or Ant Design Vue). The skill documents a
CLI converter; the adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the conversion
  area a concern belongs to (page grouping, UI library mapping, asset
  priority, component extraction, output review, security/privacy);
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (committing API keys/config, missing UI library,
  extracting shared components without clear reuse, committing customer
  screenshots, ignoring supported cut-image dirs, mismatched units);
* ``UiToVueReview`` / ``review_ui_to_vue(text)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PAGE_GROUPING", "AREA_UI_LIBRARY", "AREA_ASSET_PRIORITY",
    "AREA_COMPONENT_EXTRACTION", "AREA_OUTPUT_REVIEW", "AREA_SECURITY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "UiToVueReview", "review_ui_to_vue", "format_review",
]

AREA_PAGE_GROUPING = "page_grouping"
AREA_UI_LIBRARY = "ui_library"
AREA_ASSET_PRIORITY = "asset_priority"
AREA_COMPONENT_EXTRACTION = "component_extraction"
AREA_OUTPUT_REVIEW = "output_review"
AREA_SECURITY = "security_privacy"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PAGE_GROUPING: "group related screenshots into one page component",
    AREA_UI_LIBRARY: "map native elements to Vant, Element Plus, or Ant Design Vue",
    AREA_ASSET_PRIORITY: "resolve cut-image priority: page-level, module-level, global",
    AREA_COMPONENT_EXTRACTION: "extract repeated UI regions into shared components",
    AREA_OUTPUT_REVIEW: "review generated Vue code before committing",
    AREA_SECURITY: "handle design screenshots and credentials safely",
}

IDIOMS: Dict[str, str] = {
    AREA_PAGE_GROUPING: "Combine list, detail, form, loading, and empty states into one page component",
    AREA_UI_LIBRARY: "Map native visual elements to the chosen UI library where practical",
    AREA_ASSET_PRIORITY: "Prefer page-level assets, then module-level, then global shared assets",
    AREA_COMPONENT_EXTRACTION: "Extract repeated UI regions into shared components only when reuse is clear",
    AREA_OUTPUT_REVIEW: "Verify generated components against the review checklist and formatter/lint/build",
    AREA_SECURITY: "Prefer environment credentials and never commit config files or customer designs",
}


def _committing_api_keys(text: str) -> bool:
    return bool(re.search(r"(?i)\b(dashscope|api[\s_-]*key)\b[^\n]*(\"|')[A-Za-z0-9_\-]{16,}(\"|')", text)) or bool(
        re.search(r"(?i)apiKey\s*:\s*[\"'][A-Za-z0-9_\-]{16,}[\"']", text)
    )


def _committing_config_file(text: str) -> bool:
    return bool(re.search(r"\.ui-to-vue\.config\.json\s*$", text, re.MULTILINE)) or bool(
        re.search(r"(?i)commit.*\.ui-to-vue\.config\.json", text)
    )


def _missing_ui_library(text: str) -> bool:
    # A library is imported but the requested UI (--ui) was never selected.
    return bool(re.search(r"(?i)from\s+[\"'](vant|element-plus|ant-design-vue)", text)) and not bool(
        re.search(r"(?i)--ui\s+\w+", text)
    )


def _extract_shared_without_reuse(text: str) -> bool:
    # A component is extracted into components/ without a clear reuse signal.
    return bool(re.search(r"(?i)(components/|shared component)", text)) and bool(
        re.search(r"(?i)extract", text)
    ) and not bool(re.search(r"(?i)(more than once|reuse|repeated)", text))


def _committing_customer_screenshots(text: str) -> bool:
    return bool(re.search(r"(?i)(customer|private).*(screenshot|design|image)", text)) and bool(
        re.search(r"(?i)commit|track|add\s+[\"']", text)
    )


def _unpinned_converter_version(text: str) -> bool:
    # Using @latest instead of a pinned converter version in repeatable flows.
    return bool(re.search(r"(?i)ui-to-vue-converter\s*@latest", text)) or bool(
        re.search(r"(?i)ui-to-vue\s*@latest", text)
    )


def _mismatched_units(text: str) -> bool:
    return bool(re.search(r"(?i)px\b", text)) and bool(re.search(r"(?i)(rem|vw|em)\b", text)) and bool(
        re.search(r"(?i)(unit|baseline|size)", text)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "committing_api_keys": "committing API keys or credentials in config files",
    "committing_config_file": "committing the .ui-to-vue.config.json file",
    "missing_ui_library": "generated components ignore the requested UI library",
    "extract_shared_without_reuse": "extracting shared components without a clear reuse signal",
    "committing_customer_screenshots": "committing private customer screenshots or designs",
    "unpinned_converter_version": "using @latest instead of a pinned converter version",
    "mismatched_units": "generated CSS units mismatch the design baseline",
}
_ANTI_CHECKS = {
    "committing_api_keys": _committing_api_keys,
    "committing_config_file": _committing_config_file,
    "missing_ui_library": _missing_ui_library,
    "extract_shared_without_reuse": _extract_shared_without_reuse,
    "committing_customer_screenshots": _committing_customer_screenshots,
    "unpinned_converter_version": _unpinned_converter_version,
    "mismatched_units": _mismatched_units,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or conversion step into a UI-to-Vue area.

    Matches keyword signals; defaults to page_grouping for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_PAGE_GROUPING: ("page grouping", "page component", "group screenshots", "list detail form", "loading empty state"),
        AREA_UI_LIBRARY: ("ui library", "ui mapping", "vant", "element plus", "ant design vue", "component library"),
        AREA_ASSET_PRIORITY: ("asset priority", "cut-image", "cut image", "asset", "shared asset", "sprites"),
        AREA_COMPONENT_EXTRACTION: ("component extraction", "shared component", "extract", "repeated ui", "reuse"),
        AREA_OUTPUT_REVIEW: ("output review", "review checklist", "generated code", "lint", "formatter"),
        AREA_SECURITY: ("security", "privacy", "api key", "credential", "customer design", "config file"),
    }
    for area in (AREA_PAGE_GROUPING, AREA_UI_LIBRARY, AREA_ASSET_PRIORITY,
                 AREA_COMPONENT_EXTRACTION, AREA_OUTPUT_REVIEW, AREA_SECURITY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PAGE_GROUPING


def select_idiom(area: str) -> str:
    """Return the recommended technique for a conversion area."""
    return IDIOMS.get(area, IDIOMS[AREA_PAGE_GROUPING])


def detect_anti_pattern(text: str) -> List[str]:
    """Detect documented UI-to-Vue anti-patterns in text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(text):
            found.append(name)
    return found


@dataclass(frozen=True)
class UiToVueReview:
    """A deterministic UI-to-Vue conversion review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ui_to_vue(text: str) -> UiToVueReview:
    """Review a UI-to-Vue conversion job: classify the area, detect
    anti-patterns, recommend a technique."""
    area = classify_pattern_area(text)
    return UiToVueReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(text)),
        idiom=select_idiom(area),
    )


def format_review(review: UiToVueReview) -> str:
    """Render the UI-to-Vue conversion review report."""
    lines = ["# UI To Vue Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
