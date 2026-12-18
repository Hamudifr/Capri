"""Plan Canvas patterns core (S492).

Deterministic, stdlib-only model of ECC's `plan-canvas` skill: a
browser-based plan review loop driven by the `ecc-plan-canvas` CLI
(`open` / `await` / `end`) with loopback-only serving (port 4517),
JSON feedback (annotation, verdict, chat kinds), and annotated
Mermaid rendering. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> canvas area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (renderer-only, blocked client, remote-host serving,
  merged feedback, missing loop, stale plans, unsandboxed diagrams,
  no-resolution loop);
* ``PlanCanvasReview`` / ``review_plan_canvas_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_OPEN", "AREA_AWAIT", "AREA_END", "AREA_RENDER", "AREA_FEEDBACK",
    "AREA_BOUND", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PlanCanvasReview", "review_plan_canvas_code", "format_review",
"plan_canvas_patterns_open_canvas_decision", "plan_canvas_patterns_await_feedback_decision", "plan_canvas_patterns_end_loop_decision", "plan_canvas_patterns_render_decision", "plan_canvas_patterns_feedback_contract_decision", "plan_canvas_patterns_loopback_bound_decision", "plan_canvas_patterns_anti_renderer_only_decision", "plan_canvas_patterns_anti_blocked_client_decision", "plan_canvas_patterns_anti_remote_host_decision", "plan_canvas_patterns_anti_merged_feedback_decision", "plan_canvas_patterns_anti_missing_loop_decision", "plan_canvas_patterns_anti_stale_plan_decision", "plan_canvas_patterns_anti_unsandboxed_diagrams_decision", "plan_canvas_patterns_anti_no_resolution_loop_decision", ]

AREA_OPEN = "open_canvas"
AREA_AWAIT = "await_feedback"
AREA_END = "end_loop"
AREA_RENDER = "render"
AREA_FEEDBACK = "feedback_contract"
AREA_BOUND = "loopback_bound"

PATTERN_AREAS: Dict[str, str] = {
    AREA_OPEN: "ecc-plan-canvas open renders plan and Mermaid and opens the browser",
    AREA_AWAIT: "ecc-plan-canvas await blocks for JSON feedback; reject missing client",
    AREA_END: "ecc-plan-canvas end closes the review loop after planned review",
    AREA_RENDER: "Annotated Mermaid rendering of plan phases",
    AREA_FEEDBACK: "Annotate/verdict/chat feedback contract shape",
    AREA_BOUND: "Canvas server bound to loopback (127.0.0.1:4517) only",
}

IDIOMS: Dict[str, str] = {
    AREA_OPEN: "Render plan and Mermaid, open browser, start the review session",
    AREA_AWAIT: "Block for feedback; reject a missing render client before continuing",
    AREA_END: "End the canvas loop after the planned review is complete",
    AREA_RENDER: "Render plan phases and Mermaid to the canvas browser",
    AREA_FEEDBACK: "Validate feedback as annotation, verdict, or chat JSON",
    AREA_BOUND: "Serve the canvas only on loopback; never expose it remotely",
}


def _renderer_only(code: str) -> bool:
    return bool(re.search(r"(?i)(canvas|plan)", code)) and bool(
        re.search(r"(?i)(render|render.?only|display)", code)
    ) and not bool(re.search(r"(?i)(feedback|annotation|verdict|await)", code))


def _blocked_client(code: str) -> bool:
    return bool(re.search(r"(?i)(await|feedback|render.?client)", code)) and bool(
        re.search(r"(?i)(canvas|plan)", code)
    ) and bool(re.search(r"(?i)(no|missing|absent|without)[^.]{0,25}client", code)) and not bool(
        re.search(r"(?i)(reject|error|fail|block|require)", code)
    )


def _remote_host(code: str) -> bool:
    return bool(re.search(r"(?i)(host|host\.name|0\.0\.0\.0|port|serve)", code)) and bool(
        re.search(r"(?i)(canvas|plan)", code)
    ) and bool(re.search(r"(?i)(0\.0\.0\.0|host\.name|remote|public|exposed)", code))


def _merged_feedback(code: str) -> bool:
    return bool(re.search(r"(?i)(feedback|annotation|verdict)", code)) and bool(
        re.search(r"(?i)(merge|conflate|combine|same.?payload)", code)
    ) and not bool(re.search(r"(?i)(distinct|separate|kind|type)", code))


def _missing_loop(code: str) -> bool:
    return bool(re.search(r"(?i)(canvas|plan)", code)) and bool(
        re.search(r"(?i)(open|await|end)", code)
    ) and not bool(re.search(r"(?i)(loop|cycle|revise)", code))


def _stale_plan(code: str) -> bool:
    return bool(re.search(r"(?i)(plan)", code)) and bool(
        re.search(r"(?i)(stale|old|outdated|unchanged)", code)
    ) and not bool(re.search(r"(?i)(refresh|re-render|update|reload)", code))


def _unsandboxed_diagrams(code: str) -> bool:
    return bool(re.search(r"(?i)(mermaid|diagram)", code)) and bool(
        re.search(r"(?i)(unsandboxed|unsafe|raw|script)", code)
    ) and not bool(re.search(r"(?i)(sandbox|sanitize|sanitized|escape)", code))


def _no_resolution_loop(code: str) -> bool:
    return bool(re.search(r"(?i)(loop|feedback)", code)) and bool(
        re.search(r"(?i)(canvas|plan)", code)
    ) and not bool(re.search(r"(?i)(resolve|iterate|revise|address)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "renderer_only": "Plan canvas rendered but feedback loop ignored",
    "blocked_client": "Await proceeds despite a missing render client",
    "remote_host": "Canvas served on remote/public host instead of loopback",
    "merged_feedback": "Annotation/verdict/chat feedback merged into one payload",
    "missing_loop": "No open/await/end review loop around the canvas",
    "stale_plan": "Canvas shows a stale plan without re-rendering",
    "unsandboxed_diagrams": "Mermaid diagrams rendered unsandboxed or unsanitized",
    "no_resolution_loop": "Feedback loop never resolves or addresses issues",
}
_ANTI_CHECKS = {
    "renderer_only": _renderer_only,
    "blocked_client": _blocked_client,
    "remote_host": _remote_host,
    "merged_feedback": _merged_feedback,
    "missing_loop": _missing_loop,
    "stale_plan": _stale_plan,
    "unsandboxed_diagrams": _unsandboxed_diagrams,
    "no_resolution_loop": _no_resolution_loop,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_OPEN: ("open canvas", "open render", "open", "render plan"),
        AREA_AWAIT: ("await feedback", "block for feedback", "await"),
        AREA_END: ("end loop", "end the canvas", "close canvas"),
        AREA_RENDER: ("render", "mermaid", "annotated diagram", "diagram"),
        AREA_FEEDBACK: ("feedback contract", "annotation", "verdict", "chat"),
        AREA_BOUND: ("loopback", "127.0.0.1", "4517", "loopback bound"),
    }
    for area in (AREA_OPEN, AREA_AWAIT, AREA_RENDER, AREA_END, AREA_FEEDBACK, AREA_BOUND):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_OPEN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_OPEN])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def plan_canvas_patterns_open_canvas_decision(ok: bool) -> dict:
    """Decide the open_canvas decision.

    Grounded in the plan_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"open_canvas": bool, "reason": str}``.
    """
    if ok:
        return {"open_canvas": True, "reason": "Render plan and Mermaid, open browser, start the review session"}
    return {"open_canvas": False, "reason": "the open_canvas idiom is not satisfied"}
def plan_canvas_patterns_await_feedback_decision(ok: bool) -> dict:
    """Decide the await_feedback decision.

    Grounded in the plan_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"await_feedback": bool, "reason": str}``.
    """
    if ok:
        return {"await_feedback": True, "reason": "Block for feedback; reject a missing render client before continuing"}
    return {"await_feedback": False, "reason": "the await_feedback idiom is not satisfied"}
def plan_canvas_patterns_end_loop_decision(ok: bool) -> dict:
    """Decide the end_loop decision.

    Grounded in the plan_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"end_loop": bool, "reason": str}``.
    """
    if ok:
        return {"end_loop": True, "reason": "End the canvas loop after the planned review is complete"}
    return {"end_loop": False, "reason": "the end_loop idiom is not satisfied"}
def plan_canvas_patterns_render_decision(ok: bool) -> dict:
    """Decide the render decision.

    Grounded in the plan_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"render": bool, "reason": str}``.
    """
    if ok:
        return {"render": True, "reason": "Render plan phases and Mermaid to the canvas browser"}
    return {"render": False, "reason": "the render idiom is not satisfied"}
def plan_canvas_patterns_feedback_contract_decision(ok: bool) -> dict:
    """Decide the feedback_contract decision.

    Grounded in the plan_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"feedback_contract": bool, "reason": str}``.
    """
    if ok:
        return {"feedback_contract": True, "reason": "Validate feedback as annotation, verdict, or chat JSON"}
    return {"feedback_contract": False, "reason": "the feedback_contract idiom is not satisfied"}
def plan_canvas_patterns_loopback_bound_decision(ok: bool) -> dict:
    """Decide the loopback_bound decision.

    Grounded in the plan_canvas_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"loopback_bound": bool, "reason": str}``.
    """
    if ok:
        return {"loopback_bound": True, "reason": "Serve the canvas only on loopback; never expose it remotely"}
    return {"loopback_bound": False, "reason": "the loopback_bound idiom is not satisfied"}
def plan_canvas_patterns_anti_renderer_only_decision(clean: bool) -> dict:
    """Decide the plan_canvas_patterns anti-renderer_only decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Plan canvas rendered but feedback loop ignored"}
    return {"clean": False, "reason": "anti-pattern present: Plan canvas rendered but feedback loop ignored"}
def plan_canvas_patterns_anti_blocked_client_decision(clean: bool) -> dict:
    """Decide the plan_canvas_patterns anti-blocked_client decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Await proceeds despite a missing render client"}
    return {"clean": False, "reason": "anti-pattern present: Await proceeds despite a missing render client"}
def plan_canvas_patterns_anti_remote_host_decision(clean: bool) -> dict:
    """Decide the plan_canvas_patterns anti-remote_host decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Canvas served on remote/public host instead of loopback"}
    return {"clean": False, "reason": "anti-pattern present: Canvas served on remote/public host instead of loopback"}
def plan_canvas_patterns_anti_merged_feedback_decision(clean: bool) -> dict:
    """Decide the plan_canvas_patterns anti-merged_feedback decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Annotation/verdict/chat feedback merged into one payload"}
    return {"clean": False, "reason": "anti-pattern present: Annotation/verdict/chat feedback merged into one payload"}
def plan_canvas_patterns_anti_missing_loop_decision(clean: bool) -> dict:
    """Decide the plan_canvas_patterns anti-missing_loop decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No open/await/end review loop around the canvas"}
    return {"clean": False, "reason": "anti-pattern present: No open/await/end review loop around the canvas"}
def plan_canvas_patterns_anti_stale_plan_decision(clean: bool) -> dict:
    """Decide the plan_canvas_patterns anti-stale_plan decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Canvas shows a stale plan without re-rendering"}
    return {"clean": False, "reason": "anti-pattern present: Canvas shows a stale plan without re-rendering"}
def plan_canvas_patterns_anti_unsandboxed_diagrams_decision(clean: bool) -> dict:
    """Decide the plan_canvas_patterns anti-unsandboxed_diagrams decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mermaid diagrams rendered unsandboxed or unsanitized"}
    return {"clean": False, "reason": "anti-pattern present: Mermaid diagrams rendered unsandboxed or unsanitized"}
def plan_canvas_patterns_anti_no_resolution_loop_decision(clean: bool) -> dict:
    """Decide the plan_canvas_patterns anti-no_resolution_loop decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Feedback loop never resolves or addresses issues"}
    return {"clean": False, "reason": "anti-pattern present: Feedback loop never resolves or addresses issues"}


@dataclass(frozen=True)
class PlanCanvasReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_plan_canvas_code(code: str) -> PlanCanvasReview:
    area = classify_pattern_area(code)
    return PlanCanvasReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: PlanCanvasReview) -> str:
    lines = ["# Plan Canvas Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
