"""Deterministic pattern rules for the liquid-glass-design skill (S615).

Adopts the liquid-glass-design ECC skill: iOS 26 Liquid Glass UI in
SwiftUI, UIKit, and WidgetKit — glass effects, container grouping,
morphing transitions, and the integration details that keep them working.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_SWIFTUI", "AREA_SHAPE", "AREA_BUTTONS", "AREA_CONTAINER",
    "AREA_MORPHING", "AREA_INTEGRATION",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LiquidGlassDesignReview", "review_liquid_glass_design_code",
    "format_review",
]

AREA_SWIFTUI = "swiftui_glass"
AREA_SHAPE = "shape_tint"
AREA_BUTTONS = "button_styles"
AREA_CONTAINER = "container_grouping"
AREA_MORPHING = "morphing_transitions"
AREA_INTEGRATION = "uikit_widgetkit"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SWIFTUI: "SwiftUI glass: apply .glassEffect() to views with the right variant",
    AREA_SHAPE: "Shape and tint: choose capsule, rect, or circle shapes with tint and interactive options",
    AREA_BUTTONS: "Button styles: use .glass and .glassProminent button styles",
    AREA_CONTAINER: "Container grouping: always wrap multiple glass views in GlassEffectContainer",
    AREA_MORPHING: "Morphing transitions: use glassEffectID and namespaces for smooth appear/disappear",
    AREA_INTEGRATION: "UIKit/WidgetKit: clipsToBounds, accented rendering mode, and translucent backgrounds",
}

IDIOMS: Dict[str, str] = {
    AREA_SWIFTUI: "Apply glassEffect to views that need depth, not to every view",
    AREA_SHAPE: "Pick the shape and tint that match the element's role",
    AREA_BUTTONS: "Use glass button styles for interactive controls",
    AREA_CONTAINER: "Wrap multiple glass views in GlassEffectContainer for morphing and performance",
    AREA_MORPHING: "Use glassEffectID with a namespace for morphing transitions",
    AREA_INTEGRATION: "Set clipsToBounds, honor accented rendering, and keep backgrounds translucent",
}


def _standalone_glass(code: str) -> bool:
    return bool(re.search(r"(?i)(glass|container)", code)) and bool(
        re.search(r"(?i)(standalone.*glass.*without.*container|glass.*views.*not.*wrapped|no.*container)", code)
    ) and not bool(re.search(r"(?i)(glasseffectcontainer|wrapped.*in.*container)", code))


def _glass_overuse(code: str) -> bool:
    return bool(re.search(r"(?i)(glass|nest)", code)) and bool(
        re.search(r"(?i)(too.*many.*glass.*effects|glass.*nested.*too.*deep|glass.*overuse)", code)
    ) and not bool(re.search(r"(?i)(glass.*limited|nesting.*reduced)", code))


def _glass_everywhere(code: str) -> bool:
    return bool(re.search(r"(?i)(glass|view)", code)) and bool(
        re.search(r"(?i)(glass.*on.*every.*view|glass.*applied.*everywhere|every.*element.*glass)", code)
    ) and not bool(re.search(r"(?i)(glass.*reserved|glass.*only.*interactive)", code))


def _clips_forgotten(code: str) -> bool:
    return bool(re.search(r"(?i)(uikit|clips|corner)", code)) and bool(
        re.search(r"(?i)(clips.*forgotten|clipstobounds.*missing|clips.*not.*set)", code)
    ) and not bool(re.search(r"(?i)(clipsToBounds.*true|clips.*enabled)", code))


def _widget_accent_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(widget|accent|tint)", code)) and bool(
        re.search(r"(?i)(accented.*rendering.*ignored|widget.*tint.*broken|accent.*mode.*skipped)", code)
    ) and not bool(re.search(r"(?i)(accented.*rendering.*honored|widget.*tint.*checked)", code))


def _opaque_background(code: str) -> bool:
    return bool(re.search(r"(?i)(background|translucent|opaque)", code)) and bool(
        re.search(r"(?i)(opaque.*background.*behind.*glass|translucenty.*defeated)", code)
    ) and not bool(re.search(r"(?i)(translucent.*background|background.*transparent)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "standalone_glass": "Multiple standalone glassEffect views are used without a GlassEffectContainer",
    "glass_overuse": "Glass effects are nested too deeply, degrading performance and clarity",
    "glass_everywhere": "Glass is applied to every view instead of reserved for interactive elements",
    "clips_forgotten": "clipsToBounds is forgotten in UIKit when using corner radii",
    "widget_accent_ignored": "Accented rendering mode is ignored in widgets, breaking tinted Home Screen appearance",
    "opaque_background": "Opaque backgrounds behind glass defeat the translucency effect",
}

_ANTI_CHECKS = {
    "standalone_glass": _standalone_glass,
    "glass_overuse": _glass_overuse,
    "glass_everywhere": _glass_everywhere,
    "clips_forgotten": _clips_forgotten,
    "widget_accent_ignored": _widget_accent_ignored,
    "opaque_background": _opaque_background,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SWIFTUI: ("swiftui", "glasseffect", "glass effect"),
        AREA_SHAPE: ("shape", "tint", "capsule", "cornerradius"),
        AREA_BUTTONS: ("button", "glassprominent", "button style"),
        AREA_CONTAINER: ("container", "grouping", "spacing"),
        AREA_MORPHING: ("morph", "transition", "namespace", "glasseffectid"),
        AREA_INTEGRATION: ("uikit", "widgetkit", "clips", "accented"),
    }
    for area in (AREA_SWIFTUI, AREA_SHAPE, AREA_BUTTONS, AREA_CONTAINER,
                 AREA_MORPHING, AREA_INTEGRATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SWIFTUI


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SWIFTUI])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class LiquidGlassDesignReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_liquid_glass_design_code(code: str) -> LiquidGlassDesignReview:
    area = classify_pattern_area(code)
    return LiquidGlassDesignReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: LiquidGlassDesignReview) -> str:
    lines = [
        "# Liquid Glass Design Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
