"""uvicorn ASGI-server patterns core (S820).

Deterministic, stdlib-only model of the uvicorn ASGI web server. uvicorn is
configured through a **Config** object, runs a **server lifecycle**,
implements the ASGI **protocols** (HTTP and WebSocket), layers
**middleware**, manages the startup/shutdown **lifespan**, selects
**event loops**, and supervises **workers** for multiprocess serving.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the uvicorn area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented uvicorn anti-patterns;
* ``UvicornReview`` / ``format_review(review)`` -> render a deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_CONFIG",
    "AREA_LIFECYCLE",
    "AREA_PROTOCOLS",
    "AREA_MIDDLEWARE",
    "AREA_LIFESPAN",
    "AREA_LOOPS",
    "AREA_WORKERS",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_config_kind",
    "select_lifecycle_kind",
    "select_protocol_kind",
    "select_middleware_kind",
    "select_lifespan_kind",
    "select_loop_kind",
    "select_worker_kind",
    "detect_anti_pattern",
    "uvicorn_config_decision",
    "uvicorn_lifecycle_decision",
    "uvicorn_protocols_decision",
    "uvicorn_middleware_decision",
    "uvicorn_lifespan_decision",
    "uvicorn_loops_decision",
    "uvicorn_workers_decision",
    "uvicorn_anti_blocking_in_async_decision",
    "uvicorn_anti_missing_lifespan_decision",
    "uvicorn_anti_unbounded_workers_decision",
    "uvicorn_anti_no_timeout_decision",
    "uvicorn_anti_unvalidated_config_decision",
    "uvicorn_anti_middleware_order_decision",
    "UvicornReview",
    "format_review",
    "UvicornPlan",
    "plan_server",
    "format_plan",
]

AREA_CONFIG = "configuration"
AREA_LIFECYCLE = "server_lifecycle"
AREA_PROTOCOLS = "protocols"
AREA_MIDDLEWARE = "middleware"
AREA_LIFESPAN = "lifespan"
AREA_LOOPS = "event_loops"
AREA_WORKERS = "worker_management"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONFIG: "Configure the server via the Config object",
    AREA_LIFECYCLE: "Run the server serve/run lifecycle",
    AREA_PROTOCOLS: "Implement the ASGI HTTP and WebSocket protocols",
    AREA_MIDDLEWARE: "Layer middleware around the ASGI app",
    AREA_LIFESPAN: "Manage startup and shutdown lifespan events",
    AREA_LOOPS: "Select the asyncio event-loop policy",
    AREA_WORKERS: "Supervise workers for multiprocess serving",
}

IDIOMS: Dict[str, str] = {
    AREA_CONFIG: "Set host, port, log, and loop in Config explicitly",
    AREA_LIFECYCLE: "Run the server within an explicit serve lifecycle",
    AREA_PROTOCOLS: "Let uvicorn select the HTTP/WebSocket protocol",
    AREA_MIDDLEWARE: "Keep middleware minimal and ordered",
    AREA_LIFESPAN: "Handle startup and shutdown in a lifespan context",
    AREA_LOOPS: "Choose an event loop matched to the platform",
    AREA_WORKERS: "Scale with bounded worker processes",
}

_CLASSIFY_SIGNALS = {
    AREA_CONFIG: ("config", "configuration", "host", "port", "uvicorn config", "server config"),
    AREA_LIFECYCLE: ("lifecycle", "server lifecycle", "serve", "run server", "start server"),
    AREA_PROTOCOLS: ("protocol", "protocols", "asgi protocol", "http protocol", "websocket"),
    AREA_MIDDLEWARE: ("middleware", "asgi middleware", "middleware layer", "middleware stack"),
    AREA_LIFESPAN: ("lifespan", "startup", "shutdown", "lifespan context", "startup event"),
    AREA_LOOPS: ("event loop", "event_loop", "loop", "asyncio loop", "loop policy"),
    AREA_WORKERS: ("worker", "workers", "multiprocess", "worker management", "reload"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "blocking_in_async": "a blocking call is made inside async request handling",
    "missing_lifespan": "the app is served without a lifespan handler",
    "unbounded_workers": "worker processes are sized without a bound",
    "no_timeout": "requests are served without a timeout",
    "unvalidated_config": "server configuration is accepted without validation",
    "middleware_order": "middleware is ordered incorrectly",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a uvicorn concern into a uvicorn pattern area."""
    c = concern.strip().lower()
    for area in (AREA_CONFIG, AREA_LIFECYCLE, AREA_PROTOCOLS, AREA_MIDDLEWARE,
                 AREA_LIFESPAN, AREA_LOOPS, AREA_WORKERS):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_CONFIG


def select_idiom(area: str) -> str:
    """Return the recommended technique for a uvicorn area."""
    return IDIOMS.get(area, IDIOMS[AREA_CONFIG])


def select_config_kind(kind: str) -> str:
    """Select a config kind (explicit/default/env/file)."""
    k = kind.strip().lower()
    if "env" in k:
        return "env"
    if "file" in k or "ini" in k:
        return "file"
    if "default" in k:
        return "default"
    return "explicit"


def select_lifecycle_kind(kind: str) -> str:
    """Select a lifecycle kind (serve/run/context/manual)."""
    k = kind.strip().lower()
    if "run" in k:
        return "run"
    if "context" in k:
        return "context"
    if "manual" in k:
        return "manual"
    return "serve"


def select_protocol_kind(kind: str) -> str:
    """Select a protocol kind (http/websocket/auto/asgi)."""
    k = kind.strip().lower()
    if "websocket" in k or "ws" in k:
        return "websocket"
    if "auto" in k:
        return "auto"
    if "asgi" in k:
        return "asgi"
    return "http"


def select_middleware_kind(kind: str) -> str:
    """Select a middleware kind (ordered/minimal/none/custom)."""
    k = kind.strip().lower()
    if "minimal" in k:
        return "minimal"
    if "none" in k:
        return "none"
    if "custom" in k:
        return "custom"
    return "ordered"


def select_lifespan_kind(kind: str) -> str:
    """Select a lifespan kind (on/off/auto/explicit)."""
    k = kind.strip().lower()
    if "off" in k or "none" in k:
        return "off"
    if "auto" in k:
        return "auto"
    if "explicit" in k:
        return "explicit"
    return "on"


def select_loop_kind(kind: str) -> str:
    """Select a loop kind (auto/uvloop/asyncio/custom)."""
    k = kind.strip().lower()
    if "uvloop" in k:
        return "uvloop"
    if "asyncio" in k:
        return "asyncio"
    if "custom" in k:
        return "custom"
    return "auto"


def select_worker_kind(kind: str) -> str:
    """Select a worker kind (bounded/auto/reload/none)."""
    k = kind.strip().lower()
    if "reload" in k:
        return "reload"
    if "none" in k:
        return "none"
    if "auto" in k:
        return "auto"
    return "bounded"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "blocking_in_async": {
        "affirm": ("blocking call made inside async request handling", "blocking call in async request handling", "blocking in async request handling", "sync call in async request handling"),
        "guard": ("non-blocking call in async handling", "await used in async handling", "async-native request handling", "non-blocking request handling"),
    },
    "missing_lifespan": {
        "affirm": ("app served without a lifespan handler", "without a lifespan handler", "no lifespan handler on the app", "lifespan handler missing"),
        "guard": ("lifespan handler present", "app has a lifespan handler", "lifespan configured", "lifespan handler set"),
    },
    "unbounded_workers": {
        "affirm": ("worker processes sized without a bound", "workers without a bound", "unbounded worker processes", "worker count unbounded"),
        "guard": ("workers bounded", "bounded worker processes", "worker count bounded", "workers sized to a bound"),
    },
    "no_timeout": {
        "affirm": ("requests served without a timeout", "request without a timeout", "no timeout on requests", "serving without a timeout"),
        "guard": ("timeout set on requests", "requests with a timeout", "timeout configured", "timeouts set"),
    },
    "unvalidated_config": {
        "affirm": ("server configuration accepted without validation", "config accepted without validation", "unvalidated server configuration", "configuration not validated"),
        "guard": ("config validated", "configuration validated", "config validated on load", "validated configuration"),
    },
    "middleware_order": {
        "affirm": ("middleware ordered incorrectly", "middleware order is wrong", "incorrect middleware ordering", "middleware ordering incorrect"),
        "guard": ("middleware ordered correctly", "correct middleware ordering", "middleware order correct", "middleware ordering correct"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def uvicorn_config_decision(ok: bool) -> dict:
    """Decide the config decision.

    Grounded in the uvicorn idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"config": bool, "reason": str}``.
    """
    if ok:
        return {"config": True, "reason": "Set host, port, log, and loop in Config explicitly"}
    return {"config": False, "reason": "the config idiom is not satisfied"}


def uvicorn_lifecycle_decision(ok: bool) -> dict:
    """Decide the lifecycle decision.

    Grounded in the uvicorn idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"lifecycle": bool, "reason": str}``.
    """
    if ok:
        return {"lifecycle": True, "reason": "Run the server within an explicit serve lifecycle"}
    return {"lifecycle": False, "reason": "the lifecycle idiom is not satisfied"}


def uvicorn_protocols_decision(ok: bool) -> dict:
    """Decide the protocols decision.

    Grounded in the uvicorn idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"protocols": bool, "reason": str}``.
    """
    if ok:
        return {"protocols": True, "reason": "Let uvicorn select the HTTP/WebSocket protocol"}
    return {"protocols": False, "reason": "the protocols idiom is not satisfied"}


def uvicorn_middleware_decision(ok: bool) -> dict:
    """Decide the middleware decision.

    Grounded in the uvicorn idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"middleware": bool, "reason": str}``.
    """
    if ok:
        return {"middleware": True, "reason": "Keep middleware minimal and ordered"}
    return {"middleware": False, "reason": "the middleware idiom is not satisfied"}


def uvicorn_lifespan_decision(ok: bool) -> dict:
    """Decide the lifespan decision.

    Grounded in the uvicorn idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"lifespan": bool, "reason": str}``.
    """
    if ok:
        return {"lifespan": True, "reason": "Handle startup and shutdown in a lifespan context"}
    return {"lifespan": False, "reason": "the lifespan idiom is not satisfied"}


def uvicorn_loops_decision(ok: bool) -> dict:
    """Decide the loops decision.

    Grounded in the uvicorn idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"loops": bool, "reason": str}``.
    """
    if ok:
        return {"loops": True, "reason": "Choose an event loop matched to the platform"}
    return {"loops": False, "reason": "the loops idiom is not satisfied"}


def uvicorn_workers_decision(ok: bool) -> dict:
    """Decide the workers decision.

    Grounded in the uvicorn idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"workers": bool, "reason": str}``.
    """
    if ok:
        return {"workers": True, "reason": "Scale with bounded worker processes"}
    return {"workers": False, "reason": "the workers idiom is not satisfied"}


def uvicorn_anti_blocking_in_async_decision(clean: bool) -> dict:
    """Decide the uvicorn anti-blocking_in_async decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a blocking call is made inside async request handling"}
    return {"clean": False, "reason": "anti-pattern present: a blocking call is made inside async request handling"}


def uvicorn_anti_missing_lifespan_decision(clean: bool) -> dict:
    """Decide the uvicorn anti-missing_lifespan decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: the app is served without a lifespan handler"}
    return {"clean": False, "reason": "anti-pattern present: the app is served without a lifespan handler"}


def uvicorn_anti_unbounded_workers_decision(clean: bool) -> dict:
    """Decide the uvicorn anti-unbounded_workers decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: worker processes are sized without a bound"}
    return {"clean": False, "reason": "anti-pattern present: worker processes are sized without a bound"}


def uvicorn_anti_no_timeout_decision(clean: bool) -> dict:
    """Decide the uvicorn anti-no_timeout decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: requests are served without a timeout"}
    return {"clean": False, "reason": "anti-pattern present: requests are served without a timeout"}


def uvicorn_anti_unvalidated_config_decision(clean: bool) -> dict:
    """Decide the uvicorn anti-unvalidated_config decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: server configuration is accepted without validation"}
    return {"clean": False, "reason": "anti-pattern present: server configuration is accepted without validation"}


def uvicorn_anti_middleware_order_decision(clean: bool) -> dict:
    """Decide the uvicorn anti-middleware_order decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: middleware is ordered incorrectly"}
    return {"clean": False, "reason": "anti-pattern present: middleware is ordered incorrectly"}


@dataclass(frozen=True)
class UvicornReview:
    """A deterministic uvicorn review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: UvicornReview) -> str:
    """Render the uvicorn review report."""
    lines = ["# uvicorn Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class UvicornPlan:
    """A deterministic uvicorn plan."""

    concern: str
    area: str
    config_kind: str
    lifecycle_kind: str
    protocol_kind: str
    middleware_kind: str
    lifespan_kind: str
    loop_kind: str
    worker_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_server(
    concern: str,
    config: str = "",
    lifecycle: str = "",
    protocol: str = "",
    middleware: str = "",
    lifespan: str = "",
    loop: str = "",
    worker: str = "",
) -> UvicornPlan:
    """Compose a deterministic uvicorn plan from the inputs."""
    area = classify_pattern_area(concern)
    config_text = config or concern
    lifecycle_text = lifecycle or concern
    protocol_text = protocol or concern
    middleware_text = middleware or concern
    lifespan_text = lifespan or concern
    loop_text = loop or concern
    worker_text = worker or concern
    hits = detect_anti_pattern(concern + " " + config + " " + lifespan)
    return UvicornPlan(
        concern=concern,
        area=area,
        config_kind=select_config_kind(config_text),
        lifecycle_kind=select_lifecycle_kind(lifecycle_text),
        protocol_kind=select_protocol_kind(protocol_text),
        middleware_kind=select_middleware_kind(middleware_text),
        lifespan_kind=select_lifespan_kind(lifespan_text),
        loop_kind=select_loop_kind(loop_text),
        worker_kind=select_worker_kind(worker_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: UvicornPlan) -> str:
    """Render the uvicorn plan."""
    lines = ["# uvicorn Server Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- config: {plan.config_kind}")
    lines.append(f"- lifecycle: {plan.lifecycle_kind}")
    lines.append(f"- protocol: {plan.protocol_kind}")
    lines.append(f"- middleware: {plan.middleware_kind}")
    lines.append(f"- lifespan: {plan.lifespan_kind}")
    lines.append(f"- loop: {plan.loop_kind}")
    lines.append(f"- worker: {plan.worker_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
