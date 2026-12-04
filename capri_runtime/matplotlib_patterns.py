"""matplotlib plotting patterns core (S820).

Deterministic, stdlib-only model of the matplotlib plotting library.
Matplotlib renders **figures** that hold **axes**, drives a stateful
**pyplot** workflow, draws **artists** (lines, text, images), selects
**backends** for rendering, applies **styling** (styles and rcParams), and
maps **data and units** (colors, dates, units) onto the canvas.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the matplotlib
  area a concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented matplotlib anti-patterns;
* ``MatplotlibReview`` / ``format_review(review)`` -> render a deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_FIGURES",
    "AREA_AXES",
    "AREA_PYPLOT",
    "AREA_ARTISTS",
    "AREA_BACKENDS",
    "AREA_STYLING",
    "AREA_DATA",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_figure_kind",
    "select_axes_kind",
    "select_pyplot_kind",
    "select_artist_kind",
    "select_backend_kind",
    "select_style_kind",
    "select_data_kind",
    "detect_anti_pattern",
    "matplotlib_figures_decision",
    "matplotlib_axes_decision",
    "matplotlib_pyplot_decision",
    "matplotlib_artists_decision",
    "matplotlib_backends_decision",
    "matplotlib_styling_decision",
    "matplotlib_data_decision",
    "matplotlib_anti_figure_not_closed_decision",
    "matplotlib_anti_pyplot_state_leak_decision",
    "matplotlib_anti_unclosed_figure_decision",
    "matplotlib_anti_wrong_backend_decision",
    "matplotlib_anti_nan_plotting_decision",
    "matplotlib_anti_unnormalized_data_decision",
    "MatplotlibReview",
    "format_review",
    "MatplotlibPlan",
    "plan_plotting",
    "format_plan",
]

AREA_FIGURES = "figures"
AREA_AXES = "axes"
AREA_PYPLOT = "pyplot_workflow"
AREA_ARTISTS = "artists"
AREA_BACKENDS = "backends"
AREA_STYLING = "styling"
AREA_DATA = "data_units"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FIGURES: "Create and manage Figure containers",
    AREA_AXES: "Build axes and subplots",
    AREA_PYPLOT: "Drive the stateful pyplot workflow",
    AREA_ARTISTS: "Draw artists (lines, text, images)",
    AREA_BACKENDS: "Select the rendering backend",
    AREA_STYLING: "Apply styles and rcParams",
    AREA_DATA: "Map data, colors, dates, and units",
}

IDIOMS: Dict[str, str] = {
    AREA_FIGURES: "Create figures explicitly and close them when done",
    AREA_AXES: "Create axes/subplots with explicit geometry",
    AREA_PYPLOT: "Use pyplot deliberately and release state",
    AREA_ARTISTS: "Add artists with explicit properties",
    AREA_BACKENDS: "Select a backend matched to the environment",
    AREA_STYLING: "Apply styles and rcParams deliberately",
    AREA_DATA: "Normalize data and map units before plotting",
}

_CLASSIFY_SIGNALS = {
    AREA_FIGURES: ("figure", "figures", "plt.figure", "figure container", "create figure"),
    AREA_AXES: ("axes", "subplot", "subplots", "ax", "plot axes", "subplot grid"),
    AREA_PYPLOT: ("pyplot", "plt", "pyplot workflow", "stateful pyplot", "matplotlib.pyplot"),
    AREA_ARTISTS: ("artist", "artists", "line", "text", "image", "scatter", "draw artist"),
    AREA_BACKENDS: ("backend", "backends", "agg", "qt", "render backend", "gui backend"),
    AREA_STYLING: ("style", "styling", "rcparams", "rcParams", "stylesheet", "theme"),
    AREA_DATA: ("data", "color", "date", "unit", "scale", "normalize data", "log scale"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "figure_not_closed": "a figure is left open after rendering",
    "pyplot_state_leak": "pyplot state leaks across unrelated plots",
    "unclosed_figure": "figures are created without being closed",
    "wrong_backend": "the rendering backend is mismatched to the environment",
    "nan_plotting": "NaNs are plotted without handling",
    "unnormalized_data": "data is plotted without normalization or unit handling",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a matplotlib concern into a matplotlib pattern area."""
    c = concern.strip().lower()
    for area in (AREA_FIGURES, AREA_AXES, AREA_PYPLOT, AREA_ARTISTS,
                 AREA_BACKENDS, AREA_STYLING, AREA_DATA):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_FIGURES


def select_idiom(area: str) -> str:
    """Return the recommended technique for a matplotlib area."""
    return IDIOMS.get(area, IDIOMS[AREA_FIGURES])


def select_figure_kind(kind: str) -> str:
    """Select a figure kind (explicit/subplot/managed/default)."""
    k = kind.strip().lower()
    if "subplot" in k:
        return "subplot"
    if "managed" in k:
        return "managed"
    if "default" in k:
        return "default"
    return "explicit"


def select_axes_kind(kind: str) -> str:
    """Select an axes kind (subplots/single/grid/twin)."""
    k = kind.strip().lower()
    if "grid" in k:
        return "grid"
    if "twin" in k:
        return "twin"
    if "single" in k:
        return "single"
    return "subplots"


def select_pyplot_kind(kind: str) -> str:
    """Select a pyplot kind (stateful/object_oriented/none/hybrid)."""
    k = kind.strip().lower()
    if "object" in k or "oo" in k:
        return "object_oriented"
    if "none" in k:
        return "none"
    if "hybrid" in k:
        return "hybrid"
    return "stateful"


def select_artist_kind(kind: str) -> str:
    """Select an artist kind (line/scatter/text/image)."""
    k = kind.strip().lower()
    if "scatter" in k:
        return "scatter"
    if "text" in k:
        return "text"
    if "image" in k:
        return "image"
    return "line"


def select_backend_kind(kind: str) -> str:
    """Select a backend kind (agg/qt/svg/gui)."""
    k = kind.strip().lower()
    if "agg" in k:
        return "agg"
    if "svg" in k:
        return "svg"
    if "gui" in k:
        return "gui"
    return "qt"


def select_style_kind(kind: str) -> str:
    """Select a style kind (rcparams/stylesheet/default/theme)."""
    k = kind.strip().lower()
    if "stylesheet" in k or "style" in k:
        return "stylesheet"
    if "theme" in k:
        return "theme"
    if "default" in k:
        return "default"
    return "rcparams"


def select_data_kind(kind: str) -> str:
    """Select a data kind (normalized/units/raw/log)."""
    k = kind.strip().lower()
    if "log" in k:
        return "log"
    if "units" in k:
        return "units"
    if "raw" in k:
        return "raw"
    return "normalized"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "figure_not_closed": {
        "affirm": ("figure left open after rendering", "figure not closed after render", "figure left open", "figure not closed"),
        "guard": ("figure closed after render", "figure closed promptly", "figure closed when done", "figure released after render"),
    },
    "pyplot_state_leak": {
        "affirm": ("pyplot state leaks across unrelated plots", "pyplot state leak", "state leaks across plots", "pyplot state leaking"),
        "guard": ("pyplot state isolated", "state scoped per plot", "no state leak across plots", "pyplot state reset"),
    },
    "unclosed_figure": {
        "affirm": ("figures created without being closed", "figures not closed", "figure created without closing", "unclosed figures created"),
        "guard": ("figures closed after creation", "figure closed after use", "figures closed when done", "figure closed after plotting"),
    },
    "wrong_backend": {
        "affirm": ("rendering backend mismatched to the environment", "wrong rendering backend", "backend mismatched to environment", "backend not matched to environment"),
        "guard": ("backend matched to the environment", "correct backend selected", "backend matched to the runtime", "backend appropriate for environment"),
    },
    "nan_plotting": {
        "affirm": ("nans plotted without handling", "nan plotted without handling", "nans left unhandled in plotting", "nan values plotted unhandled"),
        "guard": ("nans handled before plotting", "nan values filtered", "nan-safe plotting", "nans cleaned before plotting"),
    },
    "unnormalized_data": {
        "affirm": ("data plotted without normalization or unit handling", "data plotted unnormalized", "unnormalized data plotted", "data plotted without unit handling"),
        "guard": ("data normalized before plotting", "units handled before plotting", "data normalized and scaled", "data mapped to units before plotting"),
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


def matplotlib_figures_decision(ok: bool) -> dict:
    """Decide the figures decision.

    Grounded in the matplotlib idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"figures": bool, "reason": str}``.
    """
    if ok:
        return {"figures": True, "reason": "Create figures explicitly and close them when done"}
    return {"figures": False, "reason": "the figures idiom is not satisfied"}


def matplotlib_axes_decision(ok: bool) -> dict:
    """Decide the axes decision.

    Grounded in the matplotlib idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"axes": bool, "reason": str}``.
    """
    if ok:
        return {"axes": True, "reason": "Create axes/subplots with explicit geometry"}
    return {"axes": False, "reason": "the axes idiom is not satisfied"}


def matplotlib_pyplot_decision(ok: bool) -> dict:
    """Decide the pyplot decision.

    Grounded in the matplotlib idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pyplot": bool, "reason": str}``.
    """
    if ok:
        return {"pyplot": True, "reason": "Use pyplot deliberately and release state"}
    return {"pyplot": False, "reason": "the pyplot idiom is not satisfied"}


def matplotlib_artists_decision(ok: bool) -> dict:
    """Decide the artists decision.

    Grounded in the matplotlib idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"artists": bool, "reason": str}``.
    """
    if ok:
        return {"artists": True, "reason": "Add artists with explicit properties"}
    return {"artists": False, "reason": "the artists idiom is not satisfied"}


def matplotlib_backends_decision(ok: bool) -> dict:
    """Decide the backends decision.

    Grounded in the matplotlib idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"backends": bool, "reason": str}``.
    """
    if ok:
        return {"backends": True, "reason": "Select a backend matched to the environment"}
    return {"backends": False, "reason": "the backends idiom is not satisfied"}


def matplotlib_styling_decision(ok: bool) -> dict:
    """Decide the styling decision.

    Grounded in the matplotlib idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"styling": bool, "reason": str}``.
    """
    if ok:
        return {"styling": True, "reason": "Apply styles and rcParams deliberately"}
    return {"styling": False, "reason": "the styling idiom is not satisfied"}


def matplotlib_data_decision(ok: bool) -> dict:
    """Decide the data decision.

    Grounded in the matplotlib idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data": bool, "reason": str}``.
    """
    if ok:
        return {"data": True, "reason": "Normalize data and map units before plotting"}
    return {"data": False, "reason": "the data idiom is not satisfied"}


def matplotlib_anti_figure_not_closed_decision(clean: bool) -> dict:
    """Decide the matplotlib anti-figure_not_closed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a figure is left open after rendering"}
    return {"clean": False, "reason": "anti-pattern present: a figure is left open after rendering"}


def matplotlib_anti_pyplot_state_leak_decision(clean: bool) -> dict:
    """Decide the matplotlib anti-pyplot_state_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: pyplot state leaks across unrelated plots"}
    return {"clean": False, "reason": "anti-pattern present: pyplot state leaks across unrelated plots"}


def matplotlib_anti_unclosed_figure_decision(clean: bool) -> dict:
    """Decide the matplotlib anti-unclosed_figure decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: figures are created without being closed"}
    return {"clean": False, "reason": "anti-pattern present: figures are created without being closed"}


def matplotlib_anti_wrong_backend_decision(clean: bool) -> dict:
    """Decide the matplotlib anti-wrong_backend decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: the rendering backend is mismatched to the environment"}
    return {"clean": False, "reason": "anti-pattern present: the rendering backend is mismatched to the environment"}


def matplotlib_anti_nan_plotting_decision(clean: bool) -> dict:
    """Decide the matplotlib anti-nan_plotting decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: NaNs are plotted without handling"}
    return {"clean": False, "reason": "anti-pattern present: NaNs are plotted without handling"}


def matplotlib_anti_unnormalized_data_decision(clean: bool) -> dict:
    """Decide the matplotlib anti-unnormalized_data decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: data is plotted without normalization or unit handling"}
    return {"clean": False, "reason": "anti-pattern present: data is plotted without normalization or unit handling"}


@dataclass(frozen=True)
class MatplotlibReview:
    """A deterministic matplotlib review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: MatplotlibReview) -> str:
    """Render the matplotlib review report."""
    lines = ["# matplotlib Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class MatplotlibPlan:
    """A deterministic matplotlib plan."""

    concern: str
    area: str
    figure_kind: str
    axes_kind: str
    pyplot_kind: str
    artist_kind: str
    backend_kind: str
    style_kind: str
    data_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_plotting(
    concern: str,
    figure: str = "",
    axes: str = "",
    pyplot: str = "",
    artist: str = "",
    backend: str = "",
    style: str = "",
    data: str = "",
) -> MatplotlibPlan:
    """Compose a deterministic matplotlib plan from the inputs."""
    area = classify_pattern_area(concern)
    figure_text = figure or concern
    axes_text = axes or concern
    pyplot_text = pyplot or concern
    artist_text = artist or concern
    backend_text = backend or concern
    style_text = style or concern
    data_text = data or concern
    hits = detect_anti_pattern(concern + " " + figure + " " + backend)
    return MatplotlibPlan(
        concern=concern,
        area=area,
        figure_kind=select_figure_kind(figure_text),
        axes_kind=select_axes_kind(axes_text),
        pyplot_kind=select_pyplot_kind(pyplot_text),
        artist_kind=select_artist_kind(artist_text),
        backend_kind=select_backend_kind(backend_text),
        style_kind=select_style_kind(style_text),
        data_kind=select_data_kind(data_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: MatplotlibPlan) -> str:
    """Render the matplotlib plan."""
    lines = ["# matplotlib Plotting Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- figure: {plan.figure_kind}")
    lines.append(f"- axes: {plan.axes_kind}")
    lines.append(f"- pyplot: {plan.pyplot_kind}")
    lines.append(f"- artist: {plan.artist_kind}")
    lines.append(f"- backend: {plan.backend_kind}")
    lines.append(f"- style: {plan.style_kind}")
    lines.append(f"- data: {plan.data_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
