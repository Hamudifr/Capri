"""Deterministic pattern rules for the ui-canvas skill (S649).

Adopts the ui-canvas ECC skill: an approve-before-you-build loop where a
self-contained HTML mockup is opened in a local browser canvas, edited
by hand, and the exported markup is ported into the production
component.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_MOCKUP", "AREA_OPEN", "AREA_FEEDBACK", "AREA_APPLY",
    "AREA_FINISH", "AREA_LOOPBACK",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "UiCanvasReview", "review_ui_canvas_code", "format_review",
"ui_canvas_patterns_mockup_write_decision", "ui_canvas_patterns_open_listen_decision", "ui_canvas_patterns_handle_feedback_decision", "ui_canvas_patterns_apply_edits_decision", "ui_canvas_patterns_finish_port_decision", "ui_canvas_patterns_loopback_rules_decision", "ui_canvas_patterns_anti_real_app_url_opened_decision", "ui_canvas_patterns_anti_framework_build_mockup_decision", "ui_canvas_patterns_anti_pending_edits_doubled_decision", "ui_canvas_patterns_anti_polling_loop_decision", "ui_canvas_patterns_anti_chat_left_unanswered_decision", "ui_canvas_patterns_anti_edited_artifacts_committed_decision", ]

AREA_MOCKUP = "mockup_write"
AREA_OPEN = "open_listen"
AREA_FEEDBACK = "handle_feedback"
AREA_APPLY = "apply_edits"
AREA_FINISH = "finish_port"
AREA_LOOPBACK = "loopback_rules"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MOCKUP: "Mockup write: one self-contained HTML file with the project's real tokens, fonts, and states",
    AREA_OPEN: "Open and listen: open the file with a viewport, then run the await loop in the background",
    AREA_FEEDBACK: "Handle feedback: answer chat requests in the canvas and acknowledge batches by ID",
    AREA_APPLY: "Apply edits: write hand edits into the mockup only from edits or finish payloads",
    AREA_FINISH: "Finish port: diff the export against the mockup and reproduce the look in the real component",
    AREA_LOOPBACK: "Loopback rules: serve local files only, keep the server loopback-only, and never commit previews",
}

IDIOMS: Dict[str, str] = {
    AREA_MOCKUP: "Write one self-contained HTML mockup with the project's real tokens and states",
    AREA_OPEN: "Open the file with a viewport and run the await loop in the background",
    AREA_FEEDBACK: "Answer chat requests in the canvas and acknowledge each batch by feedback ID",
    AREA_APPLY: "Apply hand edits only from edits or finish payloads, never from chat pending edits",
    AREA_FINISH: "Diff the export against the mockup and reproduce the look in the real component",
    AREA_LOOPBACK: "Serve local files only, keep the server loopback-only, and never commit previews",
}


def _real_app_url_opened(code: str) -> bool:
    return bool(re.search(r"(?i)(canvas|url|open)", code)) and bool(
        re.search(r"(?i)(real.*app.*url.*opened|app.*url.*instead.*of.*mockup|remote.*url.*served)", code)
    ) and not bool(re.search(r"(?i)(local.*file.*served|mockup.*instead)", code))


def _framework_build_mockup(code: str) -> bool:
    return bool(re.search(r"(?i)(mockup|framework|build)", code)) and bool(
        re.search(r"(?i)(framework.*build.*step.*for.*mockup|mockup.*built.*with.*framework.*build)", code)
    ) and not bool(re.search(r"(?i)(plain.*html.*mockup|self.contained.*html)", code))


def _pending_edits_doubled(code: str) -> bool:
    return bool(re.search(r"(?i)(pending.?edits|chat)", code)) and bool(
        re.search(r"(?i)(pending.?edits.*applied.*by.*agent|pending.?edits.*baked.*into.*file|pending.?edits.*doubled)", code)
    ) and not bool(re.search(r"(?i)(pending.?edits.*not.*applied|pending.?edits.*left.*to.*canvas)", code))


def _polling_loop(code: str) -> bool:
    return bool(re.search(r"(?i)(poll|await|timeout)", code)) and bool(
        re.search(r"(?i)(polling.*loop.*with.*timeout|--timeout.?ms.*loop|polling.*instead.*of.*await)", code)
    ) and not bool(re.search(r"(?i)(plain.*await|await.*running)", code))


def _chat_left_unanswered(code: str) -> bool:
    return bool(re.search(r"(?i)(chat|request|reply)", code)) and bool(
        re.search(r"(?i)(chat.*request.*left.*unanswered|request.*sits.*unanswered|chat.*not.*replied)", code)
    ) and not bool(re.search(r"(?i)(reply.*in.*canvas|typing.*state)", code))


def _edited_artifacts_committed(code: str) -> bool:
    return bool(re.search(r"(?i)(commit|artifact|edited)", code)) and bool(
        re.search(r"(?i)(edited.*artifacts.*committed|.*edited.html.*committed|.*edits.json.*committed)", code)
    ) and not bool(re.search(r"(?i)(artifacts.*not.*committed|previews.*deleted)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "real_app_url_opened": "The real app's URL is opened instead of a local mockup",
    "framework_build_mockup": "The mockup is built with a framework build step instead of plain HTML",
    "pending_edits_doubled": "Pending edits from a chat item are applied by the agent, doubling the canvas edits",
    "polling_loop": "The await is polled in a loop with a timeout instead of left running",
    "chat_left_unanswered": "A chat request is left unanswered while the human watches the preview",
    "edited_artifacts_committed": "Exported .edited.html or .edits.json preview artifacts are committed",
}

_ANTI_CHECKS = {
    "real_app_url_opened": _real_app_url_opened,
    "framework_build_mockup": _framework_build_mockup,
    "pending_edits_doubled": _pending_edits_doubled,
    "polling_loop": _polling_loop,
    "chat_left_unanswered": _chat_left_unanswered,
    "edited_artifacts_committed": _edited_artifacts_committed,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_MOCKUP: ("mockup", "html", "tokens", "markup"),
        AREA_OPEN: ("open", "listen", "await", "viewport"),
        AREA_FEEDBACK: ("feedback", "chat", "reply", "acknowledge"),
        AREA_APPLY: ("apply", "edit", "payload", "export"),
        AREA_FINISH: ("finish", "port", "diff", "component"),
        AREA_LOOPBACK: ("loopback", "local", "server", "rules"),
    }
    for area in (AREA_MOCKUP, AREA_OPEN, AREA_FEEDBACK, AREA_APPLY,
                 AREA_FINISH, AREA_LOOPBACK):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MOCKUP


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_MOCKUP])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def ui_canvas_patterns_mockup_write_decision(ok: bool) -> dict:
    """Decide the mockup_write decision.

    Grounded in the ui_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mockup_write": bool, "reason": str}``.
    """
    if ok:
        return {"mockup_write": True, "reason": "Write one self-contained HTML mockup with the project's real tokens and states"}
    return {"mockup_write": False, "reason": "the mockup_write idiom is not satisfied"}
def ui_canvas_patterns_open_listen_decision(ok: bool) -> dict:
    """Decide the open_listen decision.

    Grounded in the ui_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"open_listen": bool, "reason": str}``.
    """
    if ok:
        return {"open_listen": True, "reason": "Open the file with a viewport and run the await loop in the background"}
    return {"open_listen": False, "reason": "the open_listen idiom is not satisfied"}
def ui_canvas_patterns_handle_feedback_decision(ok: bool) -> dict:
    """Decide the handle_feedback decision.

    Grounded in the ui_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"handle_feedback": bool, "reason": str}``.
    """
    if ok:
        return {"handle_feedback": True, "reason": "Answer chat requests in the canvas and acknowledge each batch by feedback ID"}
    return {"handle_feedback": False, "reason": "the handle_feedback idiom is not satisfied"}
def ui_canvas_patterns_apply_edits_decision(ok: bool) -> dict:
    """Decide the apply_edits decision.

    Grounded in the ui_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"apply_edits": bool, "reason": str}``.
    """
    if ok:
        return {"apply_edits": True, "reason": "Apply hand edits only from edits or finish payloads, never from chat pending edits"}
    return {"apply_edits": False, "reason": "the apply_edits idiom is not satisfied"}
def ui_canvas_patterns_finish_port_decision(ok: bool) -> dict:
    """Decide the finish_port decision.

    Grounded in the ui_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"finish_port": bool, "reason": str}``.
    """
    if ok:
        return {"finish_port": True, "reason": "Diff the export against the mockup and reproduce the look in the real component"}
    return {"finish_port": False, "reason": "the finish_port idiom is not satisfied"}
def ui_canvas_patterns_loopback_rules_decision(ok: bool) -> dict:
    """Decide the loopback_rules decision.

    Grounded in the ui_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"loopback_rules": bool, "reason": str}``.
    """
    if ok:
        return {"loopback_rules": True, "reason": "Serve local files only, keep the server loopback-only, and never commit previews"}
    return {"loopback_rules": False, "reason": "the loopback_rules idiom is not satisfied"}
def ui_canvas_patterns_anti_real_app_url_opened_decision(clean: bool) -> dict:
    """Decide the ui_canvas_patterns anti-real_app_url_opened decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The real app's URL is opened instead of a local mockup"}
    return {"clean": False, "reason": "anti-pattern present: The real app's URL is opened instead of a local mockup"}
def ui_canvas_patterns_anti_framework_build_mockup_decision(clean: bool) -> dict:
    """Decide the ui_canvas_patterns anti-framework_build_mockup decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The mockup is built with a framework build step instead of plain HTML"}
    return {"clean": False, "reason": "anti-pattern present: The mockup is built with a framework build step instead of plain HTML"}
def ui_canvas_patterns_anti_pending_edits_doubled_decision(clean: bool) -> dict:
    """Decide the ui_canvas_patterns anti-pending_edits_doubled decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Pending edits from a chat item are applied by the agent, doubling the canvas edits"}
    return {"clean": False, "reason": "anti-pattern present: Pending edits from a chat item are applied by the agent, doubling the canvas edits"}
def ui_canvas_patterns_anti_polling_loop_decision(clean: bool) -> dict:
    """Decide the ui_canvas_patterns anti-polling_loop decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The await is polled in a loop with a timeout instead of left running"}
    return {"clean": False, "reason": "anti-pattern present: The await is polled in a loop with a timeout instead of left running"}
def ui_canvas_patterns_anti_chat_left_unanswered_decision(clean: bool) -> dict:
    """Decide the ui_canvas_patterns anti-chat_left_unanswered decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A chat request is left unanswered while the human watches the preview"}
    return {"clean": False, "reason": "anti-pattern present: A chat request is left unanswered while the human watches the preview"}
def ui_canvas_patterns_anti_edited_artifacts_committed_decision(clean: bool) -> dict:
    """Decide the ui_canvas_patterns anti-edited_artifacts_committed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Exported .edited.html or .edits.json preview artifacts are committed"}
    return {"clean": False, "reason": "anti-pattern present: Exported .edited.html or .edits.json preview artifacts are committed"}


@dataclass(frozen=True)
class UiCanvasReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ui_canvas_code(code: str) -> UiCanvasReview:
    area = classify_pattern_area(code)
    return UiCanvasReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: UiCanvasReview) -> str:
    lines = [
        "# UI Canvas Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
