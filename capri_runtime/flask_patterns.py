"""Flask web-framework patterns core (S817).

Deterministic, stdlib-only model of the Flask lightweight WSGI web
application framework. Flask is a simple wrapper around Werkzeug and Jinja:
it provides **routing** (``@app.route``), **blueprints** for modular apps,
**request/response** wrappers, **templating** via Jinja, an **app context**
and request context, **configuration**, and a plugin **extensions** system.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Flask area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Flask anti-patterns;
* ``FlaskReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_ROUTING",
    "AREA_BLUEPRINTS",
    "AREA_REQUEST_RESPONSE",
    "AREA_TEMPLATING",
    "AREA_APP_CONTEXT",
    "AREA_CONFIG",
    "AREA_EXTENSIONS",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_http_method",
    "select_blueprint_kind",
    "select_request_kind",
    "select_template_kind",
    "select_config_kind",
    "select_extension_kind",
    "detect_anti_pattern",
    "flask_routing_decision",
    "flask_blueprints_decision",
    "flask_request_response_decision",
    "flask_templating_decision",
    "flask_app_context_decision",
    "flask_config_decision",
    "flask_extensions_decision",
    "flask_anti_route_without_method_decision",
    "flask_anti_blueprint_without_url_prefix_decision",
    "flask_anti_global_mutable_state_decision",
    "flask_anti_template_autoescape_off_decision",
    "flask_anti_missing_error_handler_decision",
    "flask_anti_unvalidated_request_data_decision",
    "FlaskReview",
    "format_review",
    "FlaskPlan",
    "plan_app",
    "format_plan",
]

AREA_ROUTING = "routing"
AREA_BLUEPRINTS = "blueprints"
AREA_REQUEST_RESPONSE = "request_response"
AREA_TEMPLATING = "templating"
AREA_APP_CONTEXT = "app_context"
AREA_CONFIG = "config"
AREA_EXTENSIONS = "extensions"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ROUTING: "Map URLs to view functions with Flask routing",
    AREA_BLUEPRINTS: "Split the app into blueprints with url_prefix",
    AREA_REQUEST_RESPONSE: "Read the request and build the response via wrappers",
    AREA_TEMPLATING: "Render Jinja templates with autoescape and context",
    AREA_APP_CONTEXT: "Manage the app and request context stack",
    AREA_CONFIG: "Load and layer configuration from files and env",
    AREA_EXTENSIONS: "Integrate functionality through Flask extensions",
}

IDIOMS: Dict[str, str] = {
    AREA_ROUTING: "Register routes with explicit methods and stable endpoints",
    AREA_BLUEPRINTS: "Group routes in blueprints with a url_prefix",
    AREA_REQUEST_RESPONSE: "Read typed request data and return a proper response",
    AREA_TEMPLATING: "Render templates with autoescape on and a typed context",
    AREA_APP_CONTEXT: "Push context around request handling, not at module scope",
    AREA_CONFIG: "Layer config from defaults, files, and environment",
    AREA_EXTENSIONS: "Initialize extensions on the app, not ad hoc",
}

_CLASSIFY_SIGNALS = {
    AREA_ROUTING: ("route", "routing", "url rule", "endpoint", "@app.route"),
    AREA_BLUEPRINTS: ("blueprint", "url_prefix", "blueprint registration", "modular app"),
    AREA_REQUEST_RESPONSE: ("request", "response", "request wrapper", "response wrapper", "request context"),
    AREA_TEMPLATING: ("template", "jinja", "render", "autoescape", "template context"),
    AREA_APP_CONTEXT: ("app context", "request context", "context stack", "ctx", "appctx"),
    AREA_CONFIG: ("config", "configuration", "config object", "environment config"),
    AREA_EXTENSIONS: ("extension", "flask extension", "plugin", "extension init"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "route_without_method": "a route is registered without an explicit HTTP method",
    "blueprint_without_url_prefix": "a blueprint is registered without a url_prefix",
    "global_mutable_state": "mutable state is stored in module globals",
    "template_autoescape_off": "template autoescape is disabled",
    "missing_error_handler": "the app has no error handler for failures",
    "unvalidated_request_data": "request data is used without validation",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Flask concern into a Flask pattern area."""
    c = concern.strip().lower()
    for area in (AREA_ROUTING, AREA_BLUEPRINTS, AREA_REQUEST_RESPONSE, AREA_TEMPLATING,
                 AREA_APP_CONTEXT, AREA_CONFIG, AREA_EXTENSIONS):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_ROUTING


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Flask area."""
    return IDIOMS.get(area, IDIOMS[AREA_ROUTING])


def select_http_method(method: str) -> str:
    """Select an HTTP method (get/post/put/delete/patch)."""
    m = method.strip().lower()
    if "post" in m:
        return "post"
    if "put" in m:
        return "put"
    if "delete" in m or "remove" in m:
        return "delete"
    if "patch" in m:
        return "patch"
    return "get"


def select_blueprint_kind(kind: str) -> str:
    """Select a blueprint kind (feature/admin/api/core)."""
    k = kind.strip().lower()
    if "admin" in k:
        return "admin"
    if "api" in k or "rest" in k:
        return "api"
    if "core" in k or "main" in k:
        return "core"
    return "feature"


def select_request_kind(kind: str) -> str:
    """Select a request kind (form/json/args/file)."""
    k = kind.strip().lower()
    if "json" in k or "body" in k:
        return "json"
    if "file" in k or "upload" in k:
        return "file"
    if "form" in k:
        return "form"
    return "args"


def select_template_kind(kind: str) -> str:
    """Select a template kind (base/detail/list/partial)."""
    k = kind.strip().lower()
    if "base" in k or "layout" in k:
        return "base"
    if "partial" in k or "fragment" in k or "include" in k:
        return "partial"
    if "list" in k or "collection" in k:
        return "list"
    return "detail"


def select_config_kind(kind: str) -> str:
    """Select a config kind (default/file/env/instance)."""
    k = kind.strip().lower()
    if "env" in k or "environment" in k:
        return "env"
    if "file" in k or "config file" in k:
        return "file"
    if "instance" in k:
        return "instance"
    return "default"


def select_extension_kind(kind: str) -> str:
    """Select an extension kind (db/auth/admin/tool)."""
    k = kind.strip().lower()
    if "db" in k or "database" in k or "sql" in k:
        return "db"
    if "auth" in k or "login" in k:
        return "auth"
    if "admin" in k:
        return "admin"
    return "tool"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "route_without_method": {
        "affirm": ("route without an explicit method", "route registered without a method", "route missing a method", "route has no method"),
        "guard": ("route with a method", "method set on route", "route method set", "explicit method on route"),
    },
    "blueprint_without_url_prefix": {
        "affirm": ("blueprint without a url_prefix", "blueprint registered without a prefix", "blueprint has no url_prefix", "blueprint missing a prefix"),
        "guard": ("blueprint with a url_prefix", "url_prefix set on blueprint", "blueprint prefixed", "blueprint has a prefix"),
    },
    "global_mutable_state": {
        "affirm": ("mutable state in module globals", "state stored in module globals", "global mutable state", "state in global scope"),
        "guard": ("state in app context", "state stored in context", "context-scoped state", "state in request context"),
    },
    "template_autoescape_off": {
        "affirm": ("template autoescape disabled", "autoescape turned off", "autoescape off in template", "template without autoescape"),
        "guard": ("autoescape enabled", "autoescape on", "template autoescape on", "autoescape set"),
    },
    "missing_error_handler": {
        "affirm": ("app without an error handler", "missing error handler", "no error handler on the app", "error handler absent"),
        "guard": ("error handler registered", "error handler present", "app has an error handler", "error handler set"),
    },
    "unvalidated_request_data": {
        "affirm": ("request data used without validation", "unvalidated request data", "request data not validated", "raw request data used"),
        "guard": ("request data validated", "request validated", "request data checked", "input validated"),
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


def flask_routing_decision(ok: bool) -> dict:
    """Decide the routing decision.

    Grounded in the Flask idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"routing": bool, "reason": str}``.
    """
    if ok:
        return {"routing": True, "reason": "Register routes with explicit methods and stable endpoints"}
    return {"routing": False, "reason": "the routing idiom is not satisfied"}


def flask_blueprints_decision(ok: bool) -> dict:
    """Decide the blueprints decision.

    Grounded in the Flask idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"blueprints": bool, "reason": str}``.
    """
    if ok:
        return {"blueprints": True, "reason": "Group routes in blueprints with a url_prefix"}
    return {"blueprints": False, "reason": "the blueprints idiom is not satisfied"}


def flask_request_response_decision(ok: bool) -> dict:
    """Decide the request_response decision.

    Grounded in the Flask idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"request_response": bool, "reason": str}``.
    """
    if ok:
        return {"request_response": True, "reason": "Read typed request data and return a proper response"}
    return {"request_response": False, "reason": "the request_response idiom is not satisfied"}


def flask_templating_decision(ok: bool) -> dict:
    """Decide the templating decision.

    Grounded in the Flask idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"templating": bool, "reason": str}``.
    """
    if ok:
        return {"templating": True, "reason": "Render templates with autoescape on and a typed context"}
    return {"templating": False, "reason": "the templating idiom is not satisfied"}


def flask_app_context_decision(ok: bool) -> dict:
    """Decide the app_context decision.

    Grounded in the Flask idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"app_context": bool, "reason": str}``.
    """
    if ok:
        return {"app_context": True, "reason": "Push context around request handling, not at module scope"}
    return {"app_context": False, "reason": "the app_context idiom is not satisfied"}


def flask_config_decision(ok: bool) -> dict:
    """Decide the config decision.

    Grounded in the Flask idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"config": bool, "reason": str}``.
    """
    if ok:
        return {"config": True, "reason": "Layer config from defaults, files, and environment"}
    return {"config": False, "reason": "the config idiom is not satisfied"}


def flask_extensions_decision(ok: bool) -> dict:
    """Decide the extensions decision.

    Grounded in the Flask idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"extensions": bool, "reason": str}``.
    """
    if ok:
        return {"extensions": True, "reason": "Initialize extensions on the app, not ad hoc"}
    return {"extensions": False, "reason": "the extensions idiom is not satisfied"}


def flask_anti_route_without_method_decision(clean: bool) -> dict:
    """Decide the flask anti-route_without_method decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a route is registered without an explicit HTTP method"}
    return {"clean": False, "reason": "anti-pattern present: a route is registered without an explicit HTTP method"}


def flask_anti_blueprint_without_url_prefix_decision(clean: bool) -> dict:
    """Decide the flask anti-blueprint_without_url_prefix decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a blueprint is registered without a url_prefix"}
    return {"clean": False, "reason": "anti-pattern present: a blueprint is registered without a url_prefix"}


def flask_anti_global_mutable_state_decision(clean: bool) -> dict:
    """Decide the flask anti-global_mutable_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: mutable state is stored in module globals"}
    return {"clean": False, "reason": "anti-pattern present: mutable state is stored in module globals"}


def flask_anti_template_autoescape_off_decision(clean: bool) -> dict:
    """Decide the flask anti-template_autoescape_off decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: template autoescape is disabled"}
    return {"clean": False, "reason": "anti-pattern present: template autoescape is disabled"}


def flask_anti_missing_error_handler_decision(clean: bool) -> dict:
    """Decide the flask anti-missing_error_handler decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: the app has no error handler for failures"}
    return {"clean": False, "reason": "anti-pattern present: the app has no error handler for failures"}


def flask_anti_unvalidated_request_data_decision(clean: bool) -> dict:
    """Decide the flask anti-unvalidated_request_data decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: request data is used without validation"}
    return {"clean": False, "reason": "anti-pattern present: request data is used without validation"}


@dataclass(frozen=True)
class FlaskReview:
    """A deterministic Flask review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: FlaskReview) -> str:
    """Render the Flask review report."""
    lines = ["# Flask Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class FlaskPlan:
    """A deterministic Flask plan."""

    concern: str
    area: str
    http_method: str
    blueprint_kind: str
    request_kind: str
    template_kind: str
    config_kind: str
    extension_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_app(
    concern: str,
    method: str = "",
    blueprint: str = "",
    request: str = "",
    template: str = "",
    config: str = "",
    extension: str = "",
) -> FlaskPlan:
    """Compose a deterministic Flask plan from the inputs."""
    area = classify_pattern_area(concern)
    method_text = method or concern
    blueprint_text = blueprint or concern
    request_text = request or concern
    template_text = template or concern
    config_text = config or concern
    extension_text = extension or concern
    hits = detect_anti_pattern(concern + " " + blueprint + " " + template)
    return FlaskPlan(
        concern=concern,
        area=area,
        http_method=select_http_method(method_text),
        blueprint_kind=select_blueprint_kind(blueprint_text),
        request_kind=select_request_kind(request_text),
        template_kind=select_template_kind(template_text),
        config_kind=select_config_kind(config_text),
        extension_kind=select_extension_kind(extension_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: FlaskPlan) -> str:
    """Render the Flask plan."""
    lines = ["# Flask App Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- method: {plan.http_method}")
    lines.append(f"- blueprint: {plan.blueprint_kind}")
    lines.append(f"- request: {plan.request_kind}")
    lines.append(f"- template: {plan.template_kind}")
    lines.append(f"- config: {plan.config_kind}")
    lines.append(f"- extension: {plan.extension_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
