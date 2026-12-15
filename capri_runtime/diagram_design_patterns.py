"""diagram_design patterns core (S808).

Deterministic, stdlib-only model of cathrynlavery/diagram-design — the
slash-command Agent Skill that renders fifty-plus diagram types as
self-contained, accessible, editorially-designed HTML/SVG. A semantic
pattern (behavior) and a visual type (layout) are two separate axes; a
style-guide gate, a six-rule connector contract, a complexity budget and
machine verifiers gate the output before it ships. The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (type_mismatch, coral_overused, budget_exceeded,
  connector_breach, label_unmasked, mono_blanket, hidden_disclosure,
  import_rendered, output_contract_invented, table_would_do);
* the routing, selection, focal, budget, connector, label, typography,
  style-gate, accessibility, import, motion, autoplay, verification and
  taxonomy distillations below;
* ``DiagramDesignReview`` / ``review_diagram_design_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/diagram_design/``):
SKILL.md (selection table, universal anti-patterns, connector rules,
complexity budget, pre-output checklist, import dials),
references/{semantic-patterns,primitives-core,style-guide,layout-budget,
output-spec,animation,import-*}.md and docs/adr/0001-0020 (static by
default, semantic patterns never expand the taxonomy, reveal autoplay,
byte cap, label geometry verified, no hidden disclosure).

Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SELECTION", "AREA_TAXONOMY", "AREA_LAYOUT", "AREA_CONNECTORS",
    "AREA_TYPOGRAPHY", "AREA_VERIFICATION", "AREA_IMPORT", "AREA_MOTION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "COMPLEXITY_BUDGET",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "semantic_pattern_route_decision", "visual_type_select_decision",
    "type_fit_decision", "focal_accent_decision",
    "complexity_budget_decision", "connector_orthogonal_decision",
    "label_mask_decision", "typography_role_decision",
    "style_gate_decision", "accessible_svg_decision",
    "import_extract_decision", "motion_static_decision",
    "autoplay_reveal_decision", "preoutput_gate_decision",
    "taxonomy_admission_decision",
    "DiagramDesignReview", "review_diagram_design_code", "format_review",
]

AREA_SELECTION = "selection"
AREA_TAXONOMY = "taxonomy"
AREA_LAYOUT = "layout"
AREA_CONNECTORS = "connectors"
AREA_TYPOGRAPHY = "typography"
AREA_VERIFICATION = "verification"
AREA_IMPORT = "import"
AREA_MOTION = "motion"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SELECTION: "Selection: routing a request through a semantic pattern (behavior) then the nearest visual type (layout), or straight to a type when no pattern matches",
    AREA_TAXONOMY: "Taxonomy: the two-axis rule that behavior is a pattern and layout is a type, and that a new type is admitted only for a genuinely new layout grammar",
    AREA_LAYOUT: "Layout: the 4px structural grid, the per-diagram complexity budget and the split-into-overview-and-detail rule",
    AREA_CONNECTORS: "Connectors: the six mandatory SVG connector rules (orthogonal elbows, label masks, no overlaps, fan attach points, no transit, mask before node)",
    AREA_TYPOGRAPHY: "Typography: the typeface role contract (sans for names, mono for technical content, serif for titles) and the no-JetBrains-Mono rule",
    AREA_VERIFICATION: "Verification: the machine-verified gates (self_check.py, verify_geometry.py) that must pass before output",
    AREA_IMPORT: "Import: extract-not-render, the four output dials, redraw-never-convert, and the fidelity ledger",
    AREA_MOTION: "Motion: static-by-default output, the single byte-matched controller, and reveal as the only sanctioned autoplay",
}

IDIOMS: Dict[str, str] = {
    AREA_SELECTION: "Choose one primary semantic pattern for behavior, then the nearest visual type for layout; load the chosen type reference before drawing.",
    AREA_TAXONOMY: "Treat behavior and layout as separate axes; add a type only when a genuinely new layout grammar appears.",
    AREA_LAYOUT: "Keep nodes, arrows, coral and callouts inside the complexity budget and split into overview plus detail when exceeded.",
    AREA_CONNECTORS: "Draw arrows before boxes, keep connectors orthogonal, mask every label, and avoid overlaps and transit behind boxes.",
    AREA_TYPOGRAPHY: "Assign typefaces by role: Geist sans for names, Geist Mono for technical content, Instrument Serif for titles.",
    AREA_VERIFICATION: "Run self_check.py and verify_geometry.py from the installed skill directory and fix each finding before output.",
    AREA_IMPORT: "Extract the source, set the four dials, redraw rather than convert, and report the fidelity ledger.",
    AREA_MOTION: "Keep output static by default; use one byte-matched controller and let reveal be the only autoplay.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "type_mismatch": {
        "description": "A visual type chosen without checking the semantic pattern, so the layout cannot carry the behavior",
        "affirm": r"type chosen with no semantic pattern|layout selected before behavior|pattern not routed to a type",
        "guard": r"semantic pattern routed to the nearest type|pattern and type both selected|behavior routed before layout",
    },
    "coral_overused": {
        "description": "Coral applied to many focal nodes, erasing the editorial signal it is meant to carry",
        "affirm": r"coral on every important node|coral applied to many nodes|coral used as a signaling system",
        "guard": r"coral on one or two focal nodes|accent limited to the focal element|coral kept to the focal nodes",
    },
    "budget_exceeded": {
        "description": "A diagram over its complexity budget (nodes, arrows, coral, callouts) rendered as one figure instead of split",
        "affirm": r"diagram over the complexity budget|more nodes than the budget allows|budget exceeded without splitting",
        "guard": r"within the complexity budget|split into overview and detail|budget checked before drawing",
    },
    "connector_breach": {
        "description": "A breach of the six connector rules: diagonal slants, overlapping paths, shared attach points or transit behind a box",
        "affirm": r"diagonal connector|overlapping connector paths|shared attach point|transit behind a non-endpoint box",
        "guard": r"orthogonal connectors only|connectors on distinct attach points|no transit behind a box",
    },
    "label_unmasked": {
        "description": "An arrow label with no opaque mask, so it bleeds through the line it labels",
        "affirm": r"arrow label with no mask|label bleeding through the stroke|label sitting on the line",
        "guard": r"label on an opaque mask|label gap from its stroke|mask rect behind the label",
    },
    "mono_blanket": {
        "description": "A monospace font used as a blanket dev font or JetBrains Mono anywhere, instead of mono for technical content only",
        "affirm": r"mono used as a blanket dev font|jetbrains mono anywhere|mono applied to all text",
        "guard": r"mono for technical content only|sans for names, mono for commands|no jetbrains mono",
    },
    "hidden_disclosure": {
        "description": "Content concealed behind a hidden-by-default hover or target panel that the default frame does not carry",
        "affirm": r"hidden-by-default panel|content concealed until hover|disclosure behind a target panel|hidden until interaction",
        "guard": r"default frame carries every fact|static-frame completeness|content visible without interaction",
    },
    "import_rendered": {
        "description": "An import that reuses the source renderer layout or silently drops a component instead of redrawing and reporting the ledger",
        "affirm": r"source renderer layout reused|component silently dropped on import|import rendered rather than redrawn",
        "guard": r"redraw, never convert|fidelity ledger reported|content kept, coordinates discarded",
    },
    "output_contract_invented": {
        "description": "An invented saved path, source line or replacement block substituted for the diagram's real output contract",
        "affirm": r"invented saved path|fabricated source line|replacement block for the output contract",
        "guard": r"output contract honored|real artifact path reported|engine output relayed",
    },
    "table_would_do": {
        "description": "A diagram drawn where a table, bullets or a paragraph would communicate the same thing",
        "affirm": r"diagram where a table would do|list rendered as a diagram|a paragraph would communicate the same",
        "guard": r"a reader learns more from the visual|table would not do the job|visual carries more than prose",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

COMPLEXITY_BUDGET: Dict[str, int] = {
    "max_nodes": 9,
    "max_arrows": 12,
    "max_coral": 2,
    "max_callouts": 2,
}

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_MOTION, ("motion", "animation", "autoplay", "reveal", "controller", "prefers-reduced-motion")),
    (AREA_IMPORT, ("import", "drawio", "mermaid", "excalidraw", "plantuml", "extract", "fidelity ledger", "convert")),
    (AREA_VERIFICATION, ("self_check", "verify_geometry", "verifier", "machine-verified", "geometry check")),
    (AREA_CONNECTORS, ("connector", "arrow", "label mask", "orthogonal", "attach point", "elbow")),
    (AREA_TYPOGRAPHY, ("typography", "font", "mono", "sans", "serif", "jetbrains")),
    (AREA_TAXONOMY, ("taxonomy", "visual type count", "new layout grammar", "two-axis", "pattern count", "type count")),
    (AREA_LAYOUT, ("layout", "budget", "nodes", "grid", "complexity", "overview and detail", "spacing")),
    (AREA_SELECTION, ("selection", "semantic pattern", "visual type", "when to use", "type guide", "focal")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a diagram_design pattern area, most-specific first.

    Defaults to ``selection`` — the semantic-pattern/visual-type routing
    every diagram passes through — when no keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_SELECTION


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_SELECTION])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def semantic_pattern_route_decision(routed: bool) -> Dict[str, object]:
    """Decide the diagram_design semantic-pattern route decision.

    Mirrors the two-axis selection: when behavior, state, enforcement or
    risk carries the meaning, choose one primary semantic pattern first,
    then the nearest visual type for layout.

    Args:
        routed: whether a semantic pattern was chosen before the type.

    Returns:
        ``{"routed": bool, "reason": str}``.
    """
    if routed:
        return {
            "routed": True,
            "reason": "behavior is load-bearing; choose one semantic pattern, then the nearest visual type for layout",
        }
    return {
        "routed": False,
        "reason": "no semantic pattern matched; choose the visual type directly",
    }


def visual_type_select_decision(typename: str) -> Dict[str, object]:
    """Decide the diagram_design visual-type selection decision.

    Mirrors the 54-entry visual-type guide: each "if you're showing X"
    maps to one type reference to load before drawing.

    Args:
        typename: the chosen visual type name.

    Returns:
        ``{"type": str, "reason": str}``.
    """
    norm = typename.strip().lower()
    known = {
        "architecture", "architecture delta", "flowchart", "sequence",
        "state machine", "er", "data model", "steps", "timeline",
        "git graph", "swimlane", "quadrant", "radar", "polar", "loop",
        "nested", "tree", "org chart", "layer stack", "venn", "pyramid",
        "bar", "waterfall", "treemap", "heatmap", "line", "gantt",
        "scatter", "process", "medallion", "data flow", "sankey",
        "fishbone", "wardley", "kanban", "user journey", "service blueprint",
        "deployment", "dependency graph", "uml class", "story map",
        "database schema", "sbgn", "requirement traceability",
        "event modeling", "schedule network", "packet structure",
        "procedure chart", "exploded", "axonometric",
    }
    if norm in known or any(norm == k or norm.startswith(k) for k in known):
        return {"type": typename.strip(), "reason": "type matches the visual-type guide; load its reference before drawing"}
    return {
        "type": typename.strip(),
        "reason": f"'{typename}' is not a catalogued type; pick from the visual-type guide or state it as an assumption",
    }


def type_fit_decision(would_draw: bool) -> Dict[str, object]:
    """Decide the diagram_design type-fit decision.

    Mirrors "When to Use": if a table, bullets or a paragraph would
    communicate the same thing, do not draw.

    Args:
        would_draw: whether a visual would teach the reader more than prose.

    Returns:
        ``{"draw": bool, "reason": str}``.
    """
    if would_draw:
        return {"draw": True, "reason": "a reader learns more from the visual than from prose, a table or bullets"}
    return {"draw": False, "reason": "a table or paragraph would do the same job; do not draw"}


def focal_accent_decision(count: int) -> Dict[str, object]:
    """Decide the diagram_design focal-accent decision.

    Mirrors the focal rule: coral (``accent``) goes on 1-2 elements per
    diagram maximum; everything else is ink/muted/soft.

    Args:
        count: the number of elements accented.

    Returns:
        ``{"focal": bool, "reason": str}``.
    """
    if count <= COMPLEXITY_BUDGET["max_coral"]:
        return {
            "focal": True,
            "reason": f"{count} accented element(s); coral is 1-2 editorial focal accents, within the focal rule",
        }
    return {
        "focal": False,
        "reason": f"{count} accented elements exceed the 2-element focal rule; decide what is actually focal",
    }


def complexity_budget_decision(nodes: int, arrows: int) -> Dict[str, object]:
    """Decide the diagram_design complexity-budget decision.

    Mirrors the per-diagram complexity budget: at most 9 nodes and 12
    arrows/transitions; if exceeded, split into overview plus detail.

    Args:
        nodes: the number of nodes.
        arrows: the number of arrows/transitions.

    Returns:
        ``{"within_budget": bool, "reason": str}``.
    """
    max_nodes = COMPLEXITY_BUDGET["max_nodes"]
    max_arrows = COMPLEXITY_BUDGET["max_arrows"]
    if nodes > max_nodes or arrows > max_arrows:
        return {
            "within_budget": False,
            "reason": f"budget exceeded ({nodes} nodes / {arrows} arrows vs {max_nodes}/{max_arrows}); split into overview and detail",
        }
    return {
        "within_budget": True,
        "reason": f"within budget ({nodes} nodes / {arrows} arrows vs {max_nodes}/{max_arrows})",
    }


def connector_orthogonal_decision(orthogonal: bool) -> Dict[str, object]:
    """Decide the diagram_design connector-orthogonal decision.

    Mirrors connector rule 1: connectors are orthogonal rounded elbows at
    ``r=8``; a straight line only when both ends share x or y; diagonals
    fail.

    Args:
        orthogonal: whether the connector is orthogonal.

    Returns:
        ``{"orthogonal": bool, "reason": str}``.
    """
    if orthogonal:
        return {"orthogonal": True, "reason": "connector is an orthogonal rounded elbow; draw arrows before boxes"}
    return {"orthogonal": False, "reason": "connector is diagonal; use an orthogonal rounded elbow at r=8"}


def label_mask_decision(masked: bool) -> Dict[str, object]:
    """Decide the diagram_design label-mask decision.

    Mirrors connector rule 2: every arrow label sits on an opaque mask
    with a visible 6-10px gap from its stroke, never on the line.

    Args:
        masked: whether the label sits on an opaque mask.

    Returns:
        ``{"masked": bool, "reason": str}``.
    """
    if masked:
        return {"masked": True, "reason": "label sits on an opaque mask with a visible gap from its stroke"}
    return {"masked": False, "reason": "label is unmasked and would bleed through the line; add an opaque mask rect"}


def typography_role_decision(role: str) -> Dict[str, object]:
    """Decide the diagram_design typography-role decision.

    Mirrors the typeface role contract: Geist sans for node names,
    Geist Mono for ports/commands/URLs, Instrument Serif for the title,
    and no JetBrains Mono anywhere.

    Args:
        role: the content role (``"name"``, ``"technical"``, ``"title"``
            or ``"callout"``).

    Returns:
        ``{"role": str, "face": str, "reason": str}``.
    """
    norm = role.strip().lower()
    choices = {
        "name": ("Geist sans", "node names use Geist sans 600"),
        "technical": ("Geist Mono", "ports, commands and URLs are technical content in Geist Mono"),
        "title": ("Instrument Serif", "the page title uses Instrument Serif"),
        "callout": ("Instrument Serif italic", "annotation callouts use italic Instrument Serif"),
    }
    if norm in choices:
        face, why = choices[norm]
        return {"role": norm, "face": face, "reason": why}
    return {"role": "unknown", "face": "Geist sans", "reason": f"unrecognised role '{role}'; default to Geist sans for names"}


def style_gate_decision(customized: bool) -> Dict[str, object]:
    """Decide the diagram_design style-gate decision.

    Mirrors the first-time style-guide gate: before the first diagram in
    a new project, verify the style guide is customized; default tokens
    trigger a pause and ask, and a resolved profile bypasses the gate.

    Args:
        customized: whether the style guide has been customized or a
            profile resolved.

    Returns:
        ``{"gate": str, "reason": str}``.
    """
    if customized:
        return {"gate": "open", "reason": "style guide customized or a profile resolved; skip the gate on later runs"}
    return {
        "gate": "pause",
        "reason": "first diagram in a new project with default tokens; pause and ask the user to customize before drawing",
    }


def accessible_svg_decision(accessible: bool) -> Dict[str, object]:
    """Decide the diagram_design accessible-svg decision.

    Mirrors the accessible SVG contract: ``role="img"``, ``<title>`` as
    the first child, and prefixed ``<slug>-title``/``<slug>-desc`` IDs.

    Args:
        accessible: whether the SVG meets the accessible contract.

    Returns:
        ``{"accessible": bool, "reason": str}``.
    """
    if accessible:
        return {
            "accessible": True,
            "reason": "svg carries role=img, a title as first child and prefixed title/desc IDs",
        }
    return {
        "accessible": False,
        "reason": "svg is missing the accessible contract; add role, the first-child title and prefixed IDs",
    }


def import_extract_decision(extract_only: bool) -> Dict[str, object]:
    """Decide the diagram_design import-extract decision.

    Mirrors the import flow: extract the source, set the four output
    dials, redraw rather than convert, and report the fidelity ledger;
    never silently drop a component.

    Args:
        extract_only: whether the import extracts content rather than
            reusing the source renderer layout.

    Returns:
        ``{"redraw": bool, "reason": str}``.
    """
    if extract_only:
        return {
            "redraw": True,
            "reason": "extract the source, set the four dials, redraw and report the fidelity ledger",
        }
    return {
        "redraw": False,
        "reason": "import reused the source renderer layout; extract content and redraw instead of converting",
    }


def motion_static_decision(static: bool) -> Dict[str, object]:
    """Decide the diagram_design motion-static decision (ADR 0001).

    Mirrors ADR 0001: output is static and script-free by default; when
    motion is requested the file may carry exactly one controller block
    that byte-matches the reviewed template.

    Args:
        static: whether the output is static by default.

    Returns:
        ``{"static": bool, "reason": str}``.
    """
    if static:
        return {"static": True, "reason": "output is static and script-free by default; no controller block"}
    return {
        "static": False,
        "reason": "motion requested: allow exactly one controller block that byte-matches template-motion.html",
    }


def autoplay_reveal_decision(mode: str) -> Dict[str, object]:
    """Decide the diagram_design autoplay-reveal decision (ADR 0003).

    Mirrors ADR 0003: ``reveal`` is the only sanctioned autoplay — it may
    run once on initial load and then remains complete; every other mode
    is user-initiated or CSS-scoped, and ``none`` stays inert.

    Args:
        mode: the motion mode (``"none"``, ``"reveal"``, ``"step"`` or
            ``"loop"``).

    Returns:
        ``{"autoplay": bool, "reason": str}``.
    """
    norm = mode.strip().lower()
    if norm == "reveal":
        return {"autoplay": True, "reason": "reveal may autoplay once on initial load, then remains complete"}
    if norm in ("step", "loop"):
        return {"autoplay": False, "reason": f"'{norm}' is user-initiated or CSS-scoped; never autoplay"}
    if norm == "none":
        return {"autoplay": False, "reason": "none stays inert; the static frame carries every fact"}
    return {"autoplay": False, "reason": f"unrecognised motion mode '{mode}'; none, reveal, step or loop"}


def preoutput_gate_decision(verified: bool) -> Dict[str, object]:
    """Decide the diagram_design verification-gate decision.

    Mirrors the pre-output checklist: run ``self_check.py`` and
    ``verify_geometry.py`` from the installed skill directory and fix each
    finding before producing the diagram.

    Args:
        verified: whether both verifiers passed.

    Returns:
        ``{"verified": bool, "reason": str}``.
    """
    if verified:
        return {
            "verified": True,
            "reason": "self_check.py and verify_geometry.py passed; all connector rules hold",
        }
    return {
        "verified": False,
        "reason": "a verifier finding remains; fix each finding as it is reported before output",
    }


def taxonomy_admission_decision(new_grammar: bool) -> Dict[str, object]:
    """Decide the diagram_design taxonomy-admission decision (ADR 0002).

    Mirrors ADR 0002: a new visual type is admitted only when a genuinely
    new *layout grammar* appears; a new behavior costs one pattern section
    plus a routing-table row, not a new type.

    Args:
        new_grammar: whether the proposal is a genuinely new layout
            grammar.

    Returns:
        ``{"admission": str, "reason": str}``.
    """
    if new_grammar:
        return {
            "admission": "new_type",
            "reason": "a genuinely new layout grammar; admit a new visual type with the full shipping set",
        }
    return {
        "admission": "pattern",
        "reason": "behavior only: add a semantic pattern section and a routing-table row, not a new type",
    }


def summary_card_decision(varied: bool) -> Dict[str, object]:
    """Decide the diagram_design summary-card decision.

    Mirrors the summary card pattern: do not use three identical generic
    cards; vary the treatment with different column widths, a hairline
    border and a small radius, and no box-shadow.

    Args:
        varied: whether the card treatments are varied.

    Returns:
        ``{"varied": bool, "reason": str}``.
    """
    if varied:
        return {
            "varied": True,
            "reason": "card treatments varied by width and treatment; no three identical generic cards",
        }
    return {
        "varied": False,
        "reason": "three identical generic cards; vary the column widths and treatment",
    }


def layout_grid_decision(on_grid: bool) -> Dict[str, object]:
    """Decide the diagram_design layout-grid decision.

    Mirrors the 4px structural grid: node origins, widths, heights, gaps
    and padding divide by 4; type sizes, radii and data-derived positions
    are the deliberate off-grid exceptions.

    Args:
        on_grid: whether the structural geometry sits on the 4px grid.

    Returns:
        ``{"on_grid": bool, "reason": str}``.
    """
    if on_grid:
        return {
            "on_grid": True,
            "reason": "structural geometry (origins, sizes, gaps, padding) sits on the 4px grid",
        }
    return {
        "on_grid": False,
        "reason": "structural geometry is off-grid; snap node geometry to the 4px grid",
    }


def export_gate_decision(requested: bool) -> Dict[str, object]:
    """Decide the diagram_design export-gate decision.

    Mirrors the export contract: export is manual only, never run
    unprompted, and both PNG and SVG deliver the diagram only (the
    ``<svg>`` node), dropping editorial wrappers unless asked.

    Args:
        requested: whether the user explicitly requested an export.

    Returns:
        ``{"export": bool, "reason": str}``.
    """
    if requested:
        return {
            "export": True,
            "reason": "explicit export request: run the helper and deliver the diagram-only svg node",
        }
    return {
        "export": False,
        "reason": "export is manual only; never produce export files unprompted",
    }


def import_dials_decision(dials_set: bool) -> Dict[str, object]:
    """Decide the diagram_design import-dials decision.

    Mirrors the four output dials: format, size, detail level and audience
    are set before drawing an import, governing the viewBox, type ramp and
    fidelity.

    Args:
        dials_set: whether the four dials were set before drawing.

    Returns:
        ``{"dials": bool, "reason": str}``.
    """
    if dials_set:
        return {
            "dials": True,
            "reason": "format, size, detail and audience dials set before drawing; viewBox and type ramp follow the size preset",
        }
    return {
        "dials": False,
        "reason": "dials unset; set format, size, detail and audience before drawing the import",
    }


def template_variant_decision(variant: str) -> Dict[str, object]:
    """Decide the diagram_design template-variant decision.

    Mirrors the variant set: minimal light is the default, with minimal
    dark, full editorial, the quadrant consultant special, an optional
    sketchy hand-drawn stroke and an optional terminal chrome variant.

    Args:
        variant: the chosen variant (``"minimal"``, ``"dark"``,
            ``"full"``, ``"sketchy"`` or ``"terminal"``).

    Returns:
        ``{"variant": str, "reason": str}``.
    """
    norm = variant.strip().lower()
    choices = {
        "minimal": "minimal light is the default, screenshot-ready",
        "dark": "minimal dark for dark-mode sites, slides and high-contrast posts",
        "full": "full editorial for long-form posts where the diagram is the hero",
        "sketchy": "optional hand-drawn stroke filter for essays, not technical docs",
        "terminal": "optional CLI-window chrome for dev-tool posts",
    }
    if norm in choices:
        return {"variant": norm, "reason": choices[norm]}
    return {"variant": "unknown", "reason": f"unrecognised variant '{variant}'; minimal, dark, full, sketchy or terminal"}


def report_issue_decision(is_bug: bool) -> Dict[str, object]:
    """Decide the diagram_design report-issue decision.

    Mirrors reporting a problem: a shipped script that crashes, an import
    or export that breaks, contradictory docs or an unservable request is
    a bug; a user mistake or a taste difference is not. The draft is
    scrubbed and shown, and submitted only after the user says yes.

    Args:
        is_bug: whether the problem is a genuine skill bug or gap.

    Returns:
        ``{"report": bool, "reason": str}``.
    """
    if is_bug:
        return {
            "report": True,
            "reason": "a genuine skill bug or gap: draft the issue, show the scrubbed draft, submit only after the user says yes",
        }
    return {
        "report": False,
        "reason": "a user mistake or a difference in taste is not a bug; do not report it",
    }


def semantic_primitive_decision(redundant: bool) -> Dict[str, object]:
    """Decide the diagram_design semantic-primitive decision.

    Mirrors the semantic-primitive rule: every primitive carries text,
    count, symbol, pattern or outline in addition to color, so meaning
    survives without color and the figure stays accessible.

    Args:
        redundant: whether the primitive carries a non-color channel.

    Returns:
        ``{"semantic": bool, "reason": str}``.
    """
    if redundant:
        return {
            "semantic": True,
            "reason": "primitive carries a text, count, symbol, pattern or outline channel in addition to color",
        }
    return {
        "semantic": False,
        "reason": "primitive relies on color alone; add a text, count, symbol, pattern or outline channel",
    }


def profile_resolution_decision(resolved: bool) -> Dict[str, object]:
    """Decide the diagram_design profile-resolution decision.

    Mirrors client-profile resolution: a profile is a full style guide
    stored outside the install so updates cannot erase it; resolution is
    marker-first, the ``default`` profile is reserved, and slugs are
    lowercase filename stems with no path separators.

    Args:
        resolved: whether a client profile (or the working copy) resolved.

    Returns:
        ``{"profile": bool, "reason": str}``.
    """
    if resolved:
        return {
            "profile": True,
            "reason": "a client profile or the working copy resolved; the effective style guide is selected for this generation",
        }
    return {
        "profile": False,
        "reason": "no profile resolved; fall back to the protected built-in default style guide",
    }


def doctor_check_decision(mode: str) -> Dict[str, object]:
    """Decide the diagram_design doctor-check decision.

    Mirrors the environment doctor: a one-shot readiness report that runs
    in installed-skill mode by default (or maintainer-checkout mode when
    the install root is a repository), reports each check as pass, warn
    or fail, and never mutates user files.

    Args:
        mode: the diagnostic mode (``"installed"`` or ``"maintainer"``).

    Returns:
        ``{"mode": str, "reason": str}``.
    """
    norm = mode.strip().lower()
    if norm == "installed":
        return {"mode": "installed", "reason": "installed-skill mode: check the runtime and resolved installation, no maintainer files"}
    if norm == "maintainer":
        return {"mode": "maintainer", "reason": "maintainer-checkout mode: add the repository integrity checks"}
    return {"mode": "unknown", "reason": f"unrecognised doctor mode '{mode}'; installed or maintainer"}


def style_guide_token_decision(resolved: bool) -> Dict[str, object]:
    """Decide the diagram_design style-guide-token decision.

    Mirrors the style-guide contract: every token is referred to by
    semantic role, and placeholders are resolved against
    ``style-guide.md`` — the single source of truth — before emitting;
    hex values are never inlined in other reference files.

    Args:
        resolved: whether every placeholder was resolved against the
            style guide.

    Returns:
        ``{"tokens": bool, "reason": str}``.
    """
    if resolved:
        return {
            "tokens": True,
            "reason": "every semantic-role placeholder resolved against style-guide.md before emitting",
        }
    return {
        "tokens": False,
        "reason": "placeholders left unresolved; resolve every role against style-guide.md, never inline hex",
    }


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class DiagramDesignReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_diagram_design_code(text: str) -> DiagramDesignReview:
    """Review a diagram_design concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return DiagramDesignReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: DiagramDesignReview) -> str:
    """Render a deterministic diagram_design review as text."""
    lines = [
        f"diagram_design pattern area: {review.area}",
        f"recommended idiom: {review.idiom}",
    ]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none detected")
    return "\n".join(lines)
