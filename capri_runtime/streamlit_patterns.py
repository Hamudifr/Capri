"""Streamlit data-app patterns core (S816).

Deterministic, stdlib-only model of the Streamlit agent-native data app
framework. A Streamlit app is a single Python script run by the Streamlit
runtime: the **rerun model** re-executes the script on interaction,
**session state** (``st.session_state``) holds per-session values,
**caching** (``@st.cache_data``/``@st.cache_resource``/``@st.fragment``)
controls recomputation and partial reruns, **components** (``st.*`` widgets,
tables, charts) build the interface, **theming** gives a shared brand look,
**sign-in** (``st.login``) gates access, and **AppTest** drives the app for
testing and agent use.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Streamlit area
  a concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Streamlit anti-patterns;
* ``StreamlitReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_RERUN_MODEL",
    "AREA_STATE",
    "AREA_CACHING",
    "AREA_COMPONENTS",
    "AREA_THEMING",
    "AREA_SIGN_IN",
    "AREA_APP_TESTING",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_rerun_kind",
    "select_state_kind",
    "select_cache_kind",
    "select_component_kind",
    "select_theme_kind",
    "select_auth_kind",
    "select_test_kind",
    "detect_anti_pattern",
    "streamlit_rerun_model_decision",
    "streamlit_state_decision",
    "streamlit_caching_decision",
    "streamlit_components_decision",
    "streamlit_theming_decision",
    "streamlit_sign_in_decision",
    "streamlit_app_testing_decision",
    "streamlit_anti_state_in_global_decision",
    "streamlit_anti_cache_without_invalidation_decision",
    "streamlit_anti_blocking_in_fragment_decision",
    "streamlit_anti_untyped_widget_decision",
    "streamlit_anti_untested_app_decision",
    "streamlit_anti_unbounded_rerun_decision",
    "StreamlitReview",
    "format_review",
    "StreamlitPlan",
    "plan_app",
    "format_plan",
]

AREA_RERUN_MODEL = "rerun_model"
AREA_STATE = "state"
AREA_CACHING = "caching"
AREA_COMPONENTS = "components"
AREA_THEMING = "theming"
AREA_SIGN_IN = "sign_in"
AREA_APP_TESTING = "app_testing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RERUN_MODEL: "Design the script around the Streamlit rerun model",
    AREA_STATE: "Store per-session values in st.session_state",
    AREA_CACHING: "Cache data and resources, and rerun fragments selectively",
    AREA_COMPONENTS: "Build the interface with st.* components and charts",
    AREA_THEMING: "Apply a shared brand theme across the app",
    AREA_SIGN_IN: "Gate access with built-in sign-in",
    AREA_APP_TESTING: "Drive the app with AppTest for tests and agents",
}

IDIOMS: Dict[str, str] = {
    AREA_RERUN_MODEL: "Write the script to be safe to re-run from the top on every interaction",
    AREA_STATE: "Keep mutable values in session_state, never in module globals",
    AREA_CACHING: "Cache with a key and TTL, and fragment the expensive sections",
    AREA_COMPONENTS: "Use keyed, typed components and let Streamlit own the layout",
    AREA_THEMING: "Define one theme and apply it to every app",
    AREA_SIGN_IN: "Put the sign-in gate before any protected logic",
    AREA_APP_TESTING: "Exercise the app through AppTest so agents and CI can drive it",
}

_CLASSIFY_SIGNALS = {
    AREA_RERUN_MODEL: ("rerun", "rerun model", "script rerun", "re-execute", "rerun behavior"),
    AREA_STATE: ("state", "session_state", "session state", "persistent state", "st.session_state"),
    AREA_CACHING: ("cache", "caching", "cache_data", "cache_resource", "fragment", "ttl"),
    AREA_COMPONENTS: ("component", "st.button", "st.slider", "st.chart", "widget", "chart", "table"),
    AREA_THEMING: ("theme", "theming", "brand", "style", "config theme"),
    AREA_SIGN_IN: ("sign-in", "sign in", "login", "st.login", "authentication"),
    AREA_APP_TESTING: ("apptest", "app testing", "testing", "app test", "ci test"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "state_in_global": "mutable state is stored in module globals instead of session_state",
    "cache_without_invalidation": "a cache has no key, TTL, or invalidation",
    "blocking_in_fragment": "a blocking call runs inside a fragment",
    "untyped_widget": "a widget is created without a type or key",
    "untested_app": "an app has no AppTest coverage",
    "unbounded_rerun": "the script reruns in a loop without a stopping condition",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Streamlit concern into a Streamlit pattern area."""
    c = concern.strip().lower()
    for area in (AREA_RERUN_MODEL, AREA_STATE, AREA_CACHING, AREA_COMPONENTS,
                 AREA_THEMING, AREA_SIGN_IN, AREA_APP_TESTING):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_RERUN_MODEL


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Streamlit area."""
    return IDIOMS.get(area, IDIOMS[AREA_RERUN_MODEL])


def select_rerun_kind(kind: str) -> str:
    """Select a rerun kind (full/fragment/background)."""
    k = kind.strip().lower()
    if "fragment" in k or "partial" in k:
        return "fragment"
    if "background" in k or "ttl" in k:
        return "background"
    return "full"


def select_state_kind(kind: str) -> str:
    """Select a state kind (session/widget/persistent)."""
    k = kind.strip().lower()
    if "widget" in k or "control" in k:
        return "widget"
    if "persistent" in k or "storage" in k or "file" in k:
        return "persistent"
    return "session"


def select_cache_kind(kind: str) -> str:
    """Select a cache kind (data/resource/fragment)."""
    k = kind.strip().lower()
    if "resource" in k or "connection" in k or "model" in k:
        return "resource"
    if "fragment" in k:
        return "fragment"
    return "data"


def select_component_kind(kind: str) -> str:
    """Select a component kind (widget/chart/table/layout)."""
    k = kind.strip().lower()
    if "chart" in k or "plot" in k or "visual" in k:
        return "chart"
    if "table" in k or "dataframe" in k or "grid" in k:
        return "table"
    if "layout" in k or "container" in k or "column" in k:
        return "layout"
    return "widget"


def select_theme_kind(kind: str) -> str:
    """Select a theme kind (brand/minimal/custom)."""
    k = kind.strip().lower()
    if "brand" in k or "company" in k:
        return "brand"
    if "custom" in k:
        return "custom"
    return "minimal"


def select_auth_kind(kind: str) -> str:
    """Select an auth kind (login/oauth/none)."""
    k = kind.strip().lower()
    if "oauth" in k or "google" in k or "github" in k:
        return "oauth"
    if "none" in k or "open" in k:
        return "none"
    return "login"


def select_test_kind(kind: str) -> str:
    """Select a test kind (widget/interaction/assertion)."""
    k = kind.strip().lower()
    if "widget" in k or "control" in k:
        return "widget"
    if "interaction" in k or "click" in k or "run" in k:
        return "interaction"
    return "assertion"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "state_in_global": {
        "affirm": ("state stored in module globals", "mutable state in globals", "state in global scope", "global state instead of session_state"),
        "guard": ("state in session_state", "state stored in session", "session_state used", "state in session state"),
    },
    "cache_without_invalidation": {
        "affirm": ("cache without invalidation", "cache with no key or ttl", "cache never invalidated", "cache without a ttl"),
        "guard": ("cache with a ttl", "cache key set", "cache invalidated", "cache with invalidation"),
    },
    "blocking_in_fragment": {
        "affirm": ("blocking call in a fragment", "blocking inside a fragment", "sync call in fragment", "fragment blocks"),
        "guard": ("fragment async", "fragment non-blocking", "fragment streams", "fragment uses async"),
    },
    "untyped_widget": {
        "affirm": ("widget without a type or key", "untyped widget", "widget with no key", "widget missing a key"),
        "guard": ("widget typed", "widget keyed", "widget has a key", "widget configured"),
    },
    "untested_app": {
        "affirm": ("app without apptest coverage", "untested app", "no apptest for the app", "app has no apptest"),
        "guard": ("app covered by apptest", "apptest present", "app tested", "apptest covers the app"),
    },
    "unbounded_rerun": {
        "affirm": ("script reruns in a loop", "unbounded rerun", "rerun loop without a stop", "rerun without a condition"),
        "guard": ("rerun bounded", "rerun has a stop", "rerun condition set", "rerun limited"),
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


def streamlit_rerun_model_decision(ok: bool) -> dict:
    """Decide the rerun_model decision.

    Grounded in the Streamlit idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rerun_model": bool, "reason": str}``.
    """
    if ok:
        return {"rerun_model": True, "reason": "Write the script to be safe to re-run from the top on every interaction"}
    return {"rerun_model": False, "reason": "the rerun_model idiom is not satisfied"}


def streamlit_state_decision(ok: bool) -> dict:
    """Decide the state decision.

    Grounded in the Streamlit idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"state": bool, "reason": str}``.
    """
    if ok:
        return {"state": True, "reason": "Keep mutable values in session_state, never in module globals"}
    return {"state": False, "reason": "the state idiom is not satisfied"}


def streamlit_caching_decision(ok: bool) -> dict:
    """Decide the caching decision.

    Grounded in the Streamlit idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"caching": bool, "reason": str}``.
    """
    if ok:
        return {"caching": True, "reason": "Cache with a key and TTL, and fragment the expensive sections"}
    return {"caching": False, "reason": "the caching idiom is not satisfied"}


def streamlit_components_decision(ok: bool) -> dict:
    """Decide the components decision.

    Grounded in the Streamlit idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"components": bool, "reason": str}``.
    """
    if ok:
        return {"components": True, "reason": "Use keyed, typed components and let Streamlit own the layout"}
    return {"components": False, "reason": "the components idiom is not satisfied"}


def streamlit_theming_decision(ok: bool) -> dict:
    """Decide the theming decision.

    Grounded in the Streamlit idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"theming": bool, "reason": str}``.
    """
    if ok:
        return {"theming": True, "reason": "Define one theme and apply it to every app"}
    return {"theming": False, "reason": "the theming idiom is not satisfied"}


def streamlit_sign_in_decision(ok: bool) -> dict:
    """Decide the sign_in decision.

    Grounded in the Streamlit idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sign_in": bool, "reason": str}``.
    """
    if ok:
        return {"sign_in": True, "reason": "Put the sign-in gate before any protected logic"}
    return {"sign_in": False, "reason": "the sign_in idiom is not satisfied"}


def streamlit_app_testing_decision(ok: bool) -> dict:
    """Decide the app_testing decision.

    Grounded in the Streamlit idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"app_testing": bool, "reason": str}``.
    """
    if ok:
        return {"app_testing": True, "reason": "Exercise the app through AppTest so agents and CI can drive it"}
    return {"app_testing": False, "reason": "the app_testing idiom is not satisfied"}


def streamlit_anti_state_in_global_decision(clean: bool) -> dict:
    """Decide the streamlit anti-state_in_global decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: mutable state is stored in module globals instead of session_state"}
    return {"clean": False, "reason": "anti-pattern present: mutable state is stored in module globals instead of session_state"}


def streamlit_anti_cache_without_invalidation_decision(clean: bool) -> dict:
    """Decide the streamlit anti-cache_without_invalidation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a cache has no key, TTL, or invalidation"}
    return {"clean": False, "reason": "anti-pattern present: a cache has no key, TTL, or invalidation"}


def streamlit_anti_blocking_in_fragment_decision(clean: bool) -> dict:
    """Decide the streamlit anti-blocking_in_fragment decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a blocking call runs inside a fragment"}
    return {"clean": False, "reason": "anti-pattern present: a blocking call runs inside a fragment"}


def streamlit_anti_untyped_widget_decision(clean: bool) -> dict:
    """Decide the streamlit anti-untyped_widget decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a widget is created without a type or key"}
    return {"clean": False, "reason": "anti-pattern present: a widget is created without a type or key"}


def streamlit_anti_untested_app_decision(clean: bool) -> dict:
    """Decide the streamlit anti-untested_app decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an app has no AppTest coverage"}
    return {"clean": False, "reason": "anti-pattern present: an app has no AppTest coverage"}


def streamlit_anti_unbounded_rerun_decision(clean: bool) -> dict:
    """Decide the streamlit anti-unbounded_rerun decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: the script reruns in a loop without a stopping condition"}
    return {"clean": False, "reason": "anti-pattern present: the script reruns in a loop without a stopping condition"}


@dataclass(frozen=True)
class StreamlitReview:
    """A deterministic Streamlit review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: StreamlitReview) -> str:
    """Render the Streamlit review report."""
    lines = ["# Streamlit Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class StreamlitPlan:
    """A deterministic Streamlit plan."""

    concern: str
    area: str
    rerun_kind: str
    state_kind: str
    cache_kind: str
    component_kind: str
    theme_kind: str
    auth_kind: str
    test_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_app(
    concern: str,
    rerun: str = "",
    state: str = "",
    cache: str = "",
    component: str = "",
    theme: str = "",
    auth: str = "",
    test: str = "",
) -> StreamlitPlan:
    """Compose a deterministic Streamlit plan from the inputs."""
    area = classify_pattern_area(concern)
    rerun_text = rerun or concern
    state_text = state or concern
    cache_text = cache or concern
    component_text = component or concern
    theme_text = theme or concern
    auth_text = auth or concern
    test_text = test or concern
    hits = detect_anti_pattern(concern + " " + state + " " + cache)
    return StreamlitPlan(
        concern=concern,
        area=area,
        rerun_kind=select_rerun_kind(rerun_text),
        state_kind=select_state_kind(state_text),
        cache_kind=select_cache_kind(cache_text),
        component_kind=select_component_kind(component_text),
        theme_kind=select_theme_kind(theme_text),
        auth_kind=select_auth_kind(auth_text),
        test_kind=select_test_kind(test_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: StreamlitPlan) -> str:
    """Render the Streamlit plan."""
    lines = ["# Streamlit App Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- rerun: {plan.rerun_kind}")
    lines.append(f"- state: {plan.state_kind}")
    lines.append(f"- cache: {plan.cache_kind}")
    lines.append(f"- component: {plan.component_kind}")
    lines.append(f"- theme: {plan.theme_kind}")
    lines.append(f"- auth: {plan.auth_kind}")
    lines.append(f"- test: {plan.test_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
