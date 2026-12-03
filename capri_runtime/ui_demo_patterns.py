"""Deterministic pattern rules for the ui-demo skill (S650).

Adopts the ui-demo ECC skill: recording a Playwright demo video of a
browser-driven walkthrough through Discover, Rehearse, Record, and
Export phases — deterministic waits, visible cursor, subtitles, and no
silent catches.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_DISCOVER", "AREA_REHEARSE", "AREA_CURSOR", "AREA_PACING",
    "AREA_REVEAL", "AREA_EXPORT",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "UiDemoReview", "review_ui_demo_code", "format_review",
]

AREA_DISCOVER = "discovery_phase"
AREA_REHEARSE = "rehearse_phase"
AREA_CURSOR = "cursor_overlay"
AREA_PACING = "pacing_control"
AREA_REVEAL = "reveal_scripting"
AREA_EXPORT = "export_saving"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DISCOVER: "Discovery phase: explore the actual UI to learn selectors and the real flow before scripting",
    AREA_REHEARSE: "Rehearse phase: run ensureVisible on every selector with a rehearsal flag before recording",
    AREA_CURSOR: "Cursor overlay: inject the SVG cursor before the first action and re-inject after every navigation",
    AREA_PACING: "Pacing control: delays large enough to be visible, key pauses at logins, navigation, and modals",
    AREA_REVEAL: "Reveal scripting: smooth scroll, subtitles at major transitions, and no assumptions about inputs",
    AREA_EXPORT: "Export saving: copy the video to a stable named output path and log any failures",
}

IDIOMS: Dict[str, str] = {
    AREA_DISCOVER: "Explore the actual UI to learn selectors and the real flow before scripting",
    AREA_REHEARSE: "Run ensureVisible on every selector with a rehearsal flag before recording",
    AREA_CURSOR: "Inject the SVG cursor before the first action and re-inject after every navigation",
    AREA_PACING: "Use visible delays and key pauses at logins, navigation, and modals",
    AREA_REVEAL: "Reveal with smooth scroll and subtitles at major transitions, assuming nothing",
    AREA_EXPORT: "Copy the video to a stable named output path and log any failure",
}


def _script_before_discover(code: str) -> bool:
    return bool(re.search(r"(?i)(script|discover)", code)) and bool(
        re.search(r"(?i)(script.*before.*discovery|assume.*flow.*without.*exploring|script.*before.*discovery)", code)
    ) and not bool(re.search(r"(?i)(discovery.*completed|selectors.*learned)", code))


def _record_before_rehearse(code: str) -> bool:
    return bool(re.search(r"(?i)(record|rehearse)", code)) and bool(
        re.search(r"(?i)(record.*before.*rehearse|skip.*rehearsal|record.*without.*rehearsal)", code)
    ) and not bool(re.search(r"(?i)(rehearse.*before.*record|rehearsal.*passes)", code))


def _silent_catch(code: str) -> bool:
    return bool(re.search(r"(?i)(catch|swallow|warn)", code)) and bool(
        re.search(r"(?i)(silent.*catch|catch.*block.*swallows|swallows.*errors|catch.*silent)", code)
    ) and not bool(re.search(r"(?i)(log.*warning|no.*silent.*catch)", code))


def _cursor_not_reinjected(code: str) -> bool:
    return bool(re.search(r"(?i)(cursor|navigation)", code)) and bool(
        re.search(r"(?i)(cursor.*not.*re.?injected|re.?injection.*skipped|cursor.*not.*reinjected)", code)
    ) and not bool(re.search(r"(?i)(re.?inject.*after.*navigation|cursor.*re.?injected)", code))


def _page_screenshot_instead(code: str) -> bool:
    return bool(re.search(r"(?i)(screenshot|video|canvas)", code)) and bool(
        re.search(r"(?i)(page.*screenshot.*instead.*of.*video|screenshots.*instead.*of.*video|screenshot.*capture.*used)", code)
    ) and not bool(re.search(r"(?i)(record.?video.*used|video.*capture)", code))


def _assume_inputs_without_reading(code: str) -> bool:
    return bool(re.search(r"(?i)(input|placeholder|discover)", code)) and bool(
        re.search(r"(?i)(assume.*input.*types|input.*types.*assumed|placeholders.*assumed.*real)", code)
    ) and not bool(re.search(r"(?i)(discover.*inputs|read.*placeholder.*values)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "script_before_discover": "The flow is scripted before discovery of the actual UI",
    "record_before_rehearse": "Recording starts before the rehearsal phase has passed",
    "silent_catch": "A catch block swallows errors instead of logging a warning",
    "cursor_not_reinjected": "The cursor overlay is not re-injected after navigation",
    "page_screenshot_instead": "Page screenshots are used instead of video capture",
    "assume_inputs_without_reading": "Input types or placeholder values are assumed without being discovered",
}

_ANTI_CHECKS = {
    "script_before_discover": _script_before_discover,
    "record_before_rehearse": _record_before_rehearse,
    "silent_catch": _silent_catch,
    "cursor_not_reinjected": _cursor_not_reinjected,
    "page_screenshot_instead": _page_screenshot_instead,
    "assume_inputs_without_reading": _assume_inputs_without_reading,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_DISCOVER: ("discover", "explore", "selector"),
        AREA_REHEARSE: ("rehearse", "rehearsal", "ensurevisible"),
        AREA_CURSOR: ("cursor", "overlay", "re.?inject"),
        AREA_PACING: ("pacing", "delay", "pause"),
        AREA_REVEAL: ("reveal", "subtitle", "smooth.?scroll"),
        AREA_EXPORT: ("export", "video.?path", "save", "output"),
    }
    for area in (AREA_DISCOVER, AREA_REHEARSE, AREA_CURSOR, AREA_PACING,
                 AREA_REVEAL, AREA_EXPORT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DISCOVER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DISCOVER])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class UiDemoReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ui_demo_code(code: str) -> UiDemoReview:
    area = classify_pattern_area(code)
    return UiDemoReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: UiDemoReview) -> str:
    lines = [
        "# UI Demo Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
