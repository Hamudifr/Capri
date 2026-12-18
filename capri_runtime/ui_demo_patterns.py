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
"ui_demo_patterns_discovery_phase_decision", "ui_demo_patterns_rehearse_phase_decision", "ui_demo_patterns_cursor_overlay_decision", "ui_demo_patterns_pacing_control_decision", "ui_demo_patterns_reveal_scripting_decision", "ui_demo_patterns_export_saving_decision", "ui_demo_patterns_anti_script_before_discover_decision", "ui_demo_patterns_anti_record_before_rehearse_decision", "ui_demo_patterns_anti_silent_catch_decision", "ui_demo_patterns_anti_cursor_not_reinjected_decision", "ui_demo_patterns_anti_page_screenshot_instead_decision", "ui_demo_patterns_anti_assume_inputs_without_reading_decision", ]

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


def ui_demo_patterns_discovery_phase_decision(ok: bool) -> dict:
    """Decide the discovery_phase decision.

    Grounded in the ui_demo_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"discovery_phase": bool, "reason": str}``.
    """
    if ok:
        return {"discovery_phase": True, "reason": "Explore the actual UI to learn selectors and the real flow before scripting"}
    return {"discovery_phase": False, "reason": "the discovery_phase idiom is not satisfied"}
def ui_demo_patterns_rehearse_phase_decision(ok: bool) -> dict:
    """Decide the rehearse_phase decision.

    Grounded in the ui_demo_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rehearse_phase": bool, "reason": str}``.
    """
    if ok:
        return {"rehearse_phase": True, "reason": "Run ensureVisible on every selector with a rehearsal flag before recording"}
    return {"rehearse_phase": False, "reason": "the rehearse_phase idiom is not satisfied"}
def ui_demo_patterns_cursor_overlay_decision(ok: bool) -> dict:
    """Decide the cursor_overlay decision.

    Grounded in the ui_demo_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cursor_overlay": bool, "reason": str}``.
    """
    if ok:
        return {"cursor_overlay": True, "reason": "Inject the SVG cursor before the first action and re-inject after every navigation"}
    return {"cursor_overlay": False, "reason": "the cursor_overlay idiom is not satisfied"}
def ui_demo_patterns_pacing_control_decision(ok: bool) -> dict:
    """Decide the pacing_control decision.

    Grounded in the ui_demo_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pacing_control": bool, "reason": str}``.
    """
    if ok:
        return {"pacing_control": True, "reason": "Use visible delays and key pauses at logins, navigation, and modals"}
    return {"pacing_control": False, "reason": "the pacing_control idiom is not satisfied"}
def ui_demo_patterns_reveal_scripting_decision(ok: bool) -> dict:
    """Decide the reveal_scripting decision.

    Grounded in the ui_demo_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reveal_scripting": bool, "reason": str}``.
    """
    if ok:
        return {"reveal_scripting": True, "reason": "Reveal with smooth scroll and subtitles at major transitions, assuming nothing"}
    return {"reveal_scripting": False, "reason": "the reveal_scripting idiom is not satisfied"}
def ui_demo_patterns_export_saving_decision(ok: bool) -> dict:
    """Decide the export_saving decision.

    Grounded in the ui_demo_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"export_saving": bool, "reason": str}``.
    """
    if ok:
        return {"export_saving": True, "reason": "Copy the video to a stable named output path and log any failure"}
    return {"export_saving": False, "reason": "the export_saving idiom is not satisfied"}
def ui_demo_patterns_anti_script_before_discover_decision(clean: bool) -> dict:
    """Decide the ui_demo_patterns anti-script_before_discover decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The flow is scripted before discovery of the actual UI"}
    return {"clean": False, "reason": "anti-pattern present: The flow is scripted before discovery of the actual UI"}
def ui_demo_patterns_anti_record_before_rehearse_decision(clean: bool) -> dict:
    """Decide the ui_demo_patterns anti-record_before_rehearse decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Recording starts before the rehearsal phase has passed"}
    return {"clean": False, "reason": "anti-pattern present: Recording starts before the rehearsal phase has passed"}
def ui_demo_patterns_anti_silent_catch_decision(clean: bool) -> dict:
    """Decide the ui_demo_patterns anti-silent_catch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A catch block swallows errors instead of logging a warning"}
    return {"clean": False, "reason": "anti-pattern present: A catch block swallows errors instead of logging a warning"}
def ui_demo_patterns_anti_cursor_not_reinjected_decision(clean: bool) -> dict:
    """Decide the ui_demo_patterns anti-cursor_not_reinjected decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The cursor overlay is not re-injected after navigation"}
    return {"clean": False, "reason": "anti-pattern present: The cursor overlay is not re-injected after navigation"}
def ui_demo_patterns_anti_page_screenshot_instead_decision(clean: bool) -> dict:
    """Decide the ui_demo_patterns anti-page_screenshot_instead decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Page screenshots are used instead of video capture"}
    return {"clean": False, "reason": "anti-pattern present: Page screenshots are used instead of video capture"}
def ui_demo_patterns_anti_assume_inputs_without_reading_decision(clean: bool) -> dict:
    """Decide the ui_demo_patterns anti-assume_inputs_without_reading decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Input types or placeholder values are assumed without being discovered"}
    return {"clean": False, "reason": "anti-pattern present: Input types or placeholder values are assumed without being discovered"}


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
