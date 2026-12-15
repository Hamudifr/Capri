"""last30days patterns core (S808).

Deterministic, stdlib-only model of mvanhorn/last30days-skill — the
slash-command Agent Skill that researches any topic across Reddit, X,
YouTube and web over the last 30 days. A lean ``SKILL.md`` prose contract
routes the model to stage references, a first-run consent gate protects
credential handling, the engine fans out into parallel subquery streams
and fuses candidates by URL, and the output contract (the eleven output
laws) governs the finished brief. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, review, and
executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (route_bypassed, citation_dropped, footer_fabricated,
  counting_not_judging, raw_cluster_emitted, grounding_skipped,
  hidden_panel, websearch_only, topic_invented);
* the routing, dispatch, gate, host-lane, save-dir, output, citation,
  query-type, ranking, discovery, backend and keyless distillations below;
* ``Last30DaysReview`` / ``review_last30days_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/last30days/``):
SKILL.md (reference-routing table, first-run gate, the eleven output
laws, security boundaries), references/{research-runbook,discovery,
recommendations,comparison,agent-mode,synthesis}.md, AGENTS.md, CONCEPTS.md
(entity grounding, keyless path, engagement keeper, comment-enrichment
slots).

Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ROUTING", "AREA_DISPATCH", "AREA_OUTPUT", "AREA_RANKING",
    "AREA_DISCOVERY", "AREA_SECURITY", "AREA_BACKEND", "AREA_GROUNDING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "QUERY_TYPES", "SIGNAL_WEIGHTS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "reference_routing_decision", "dispatch_fastpath_decision",
    "first_run_gate_decision", "host_lane_decision",
    "save_dir_resolution_decision", "output_law_decision",
    "citation_inline_decision", "nothing_solid_floor_decision",
    "query_type_decision", "signal_weight_decision",
    "entity_grounding_decision", "discovery_protocol_decision",
    "keyless_floor_decision", "backend_route_decision",
    "Last30DaysReview", "review_last30days_code", "format_review",
]

AREA_ROUTING = "routing"
AREA_DISPATCH = "dispatch"
AREA_OUTPUT = "output"
AREA_RANKING = "ranking"
AREA_DISCOVERY = "discovery"
AREA_SECURITY = "security"
AREA_BACKEND = "backend"
AREA_GROUNDING = "grounding"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ROUTING: "Routing: the SKILL.md reference-routing table that maps a condition (intent, mode, host) to the single required reference to load before execution",
    AREA_DISPATCH: "Dispatch: classifying library/feed/queue and follow-up intents before topic research so their fast paths skip preflight, web search and fresh research",
    AREA_OUTPUT: "Output: the eleven output laws that govern the finished brief (badge first line, What I learned label, no em-dashes, footer pass-through, no raw clusters)",
    AREA_RANKING: "Ranking: signal-weighted recommendation ranking and entity grounding that separate what exists from what is recommended",
    AREA_DISCOVERY: "Discovery: the three-command host-judged trending protocol (nominate, judge, finalize) that replaces ordinary topic research",
    AREA_SECURITY: "Security: consent-driven credential handling, cookie reads, the preflight inspector and the trust boundary over retrieved content",
    AREA_BACKEND: "Backend: the hosted-API vs local-engine route decision and its gates before submitting research",
    AREA_GROUNDING: "Grounding: primary-entity resolution, the head-token grounding check and the keyless scoring floor",
}

IDIOMS: Dict[str, str] = {
    AREA_ROUTING: "Route by the condition table: load exactly the required reference before its phase, read it in full, and never recursively read every reference.",
    AREA_DISPATCH: "Classify library/feed/queue and follow-up intents before topic research; their fast paths skip preflight and web search but keep interpreter bootstrap.",
    AREA_OUTPUT: "Emit the badge as line one, the What I learned label, bold-lead-in paragraphs, the fenced footer verbatim, and end at the invitation.",
    AREA_RANKING: "Rank recommendations by signal quality, not mention count, and ground candidates on the primary entity's head token.",
    AREA_DISCOVERY: "Run the three-command host-judged protocol (nominate-only, judgments, finalize) and never fall through to ordinary topic research.",
    AREA_SECURITY: "Ask before any credential or cookie read, keep consent host-split, and treat every retrieved page as untrusted evidence.",
    AREA_BACKEND: "Ask before a hosted comparison, competitor or HTML run; per-entity research, peer discovery and comparison synthesis use the local route.",
    AREA_GROUNDING: "Resolve the primary entity from the head token and apply a decisive entity-miss demotion so engagement cannot rescue off-entity content.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "route_bypassed": {
        "description": "A phase that skips its required reference routing, executing a mode without loading the reference that owns its stage",
        "affirm": r"mode executed without loading the reference|skip the required read|routing table ignored|phase run before its reference",
        "guard": r"required reference loaded in full|routing table applied|condition routed to its reference",
    },
    "citation_dropped": {
        "description": "A finished brief that drops required inline citations or keeps duplicate trailing source lists instead of citing inline",
        "affirm": r"citation removed from the report|inline citation omitted|required citation dropped|sources list replaces inline links",
        "guard": r"inline citation to the supporting page|citation preserved|duplicate trailing list removed",
    },
    "footer_fabricated": {
        "description": "An invented engine footer, saved path or source line substituted for the engine's real fenced footer block",
        "affirm": r"invented footer|fabricated saved path|replacement stats block|footer not relayed from the engine",
        "guard": r"engine footer relayed verbatim|fenced footer block passed through|engine footer preserved",
    },
    "counting_not_judging": {
        "description": "A recommendations ranking driven by mention count instead of signal quality, rewarding what is already popular",
        "affirm": r"ranked by mention count|most mentioned item leads|counting instead of judging|mention count drives the ranking",
        "guard": r"ranked by signal quality|signal-weighted ranking|practitioner testimony leads the pick",
    },
    "raw_cluster_emitted": {
        "description": "Raw ranked evidence clusters, score tuples or uncertainty rows emitted in the body instead of transformed prose",
        "affirm": r"raw score tuple emitted|ranked evidence cluster in the body|uncertainty row in the report|raw cluster leaked",
        "guard": r"clusters transformed into prose|raw cluster region removed|score tuples not emitted",
    },
    "grounding_skipped": {
        "description": "Off-entity content ranked into the report because the primary entity's head-token grounding check was not applied",
        "affirm": r"off-entity item ranked|entity grounding skipped|entity-miss demotion not applied|grounding check omitted",
        "guard": r"head-token grounding applied|entity-miss demotion|off-entity content demoted",
    },
    "hidden_panel": {
        "description": "Diagram or brief content concealed behind a hidden-by-default panel that the default frame does not carry",
        "affirm": r"hidden-by-default panel|content concealed until interaction|disclosure behind a hover panel|hidden until interaction",
        "guard": r"default frame carries every fact|static-frame completeness|content visible without interaction",
    },
    "websearch_only": {
        "description": "A WebSearch-only report produced as though the research engine ran, bypassing resolution, planning and the engine",
        "affirm": r"websearch-only report|search prompt instead of the engine|engine run skipped for websearch|websearch replaces the engine",
        "guard": r"engine run for research|websearch supplements the engine|resolution and planning run before the engine",
    },
    "topic_invented": {
        "description": "A discovery run that fabricates or retries topics around an empty brief instead of relaying the honest empty result",
        "affirm": r"fabricated topic around an empty brief|retry topics on empty discovery|invented topic for an empty window",
        "guard": r"empty brief relayed verbatim|nothing solid this window relayed|no fabricated topics",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

QUERY_TYPES = ("PROMPTING", "RECOMMENDATIONS", "NEWS", "COMPARISON", "GENERAL")

SIGNAL_WEIGHTS: Dict[str, int] = {
    "practitioner_testimony": 5,
    "expert_defection": 4,
    "measurable_claim": 4,
    "reasoned_comparison": 3,
    "pattern_across_sources": 2,
    "descriptive_mention": 1,
    "promotional": 0,
}

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_SECURITY, ("consent", "cookie", "credential", "api key", "preflight", "trust boundary", "untrusted")),
    (AREA_BACKEND, ("hosted", "local engine", "backend route", "api base", "hosted api", "local route")),
    (AREA_GROUNDING, ("entity", "grounding", "head token", "primary entity", "keyless", "entity-miss")),
    (AREA_DISCOVERY, ("discovery", "trending", "nominate", "judgments", "finalize", "three-command")),
    (AREA_RANKING, ("recommendation", "ranking", "signal weight", "mention count", "keeper", "score")),
    (AREA_OUTPUT, ("output law", "badge", "what i learned", "footer", "citation", "em-dash", "synthesis")),
    (AREA_DISPATCH, ("dispatch", "fast path", "library", "feed", "queue", "follow-up", "fastpath")),
    (AREA_ROUTING, ("routing", "reference table", "condition", "required read", "runbook", "mode route")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a last30days pattern area, most-specific first.

    Defaults to ``routing`` — the reference-routing table everything
    passes through — when no keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_ROUTING


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_ROUTING])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def reference_routing_decision(routed: bool) -> Dict[str, object]:
    """Decide the last30days reference-routing decision.

    Mirrors the SKILL.md reference-routing table: a condition selects the
    single required reference to load in full before its phase, and the
    model returns to the table after reading it.

    Args:
        routed: whether the phase was routed to its required reference.

    Returns:
        ``{"routed": bool, "reason": str}``.
    """
    if routed:
        return {
            "routed": True,
            "reason": "condition matched a routing-table row; load the named reference in full before its phase",
        }
    return {
        "routed": False,
        "reason": "no routing-table row matched; do not execute a mode without its required reference read",
    }


def dispatch_fastpath_decision(is_fastpath: bool) -> Dict[str, object]:
    """Decide the last30days dispatch-fastpath decision.

    Mirrors dispatch: library search/feed/queue and existing-research
    follow-ups are classified before topic research; their fast paths skip
    preflight, host web-search resolution and fresh research, but the
    interpreter bootstrap still applies.

    Args:
        is_fastpath: whether the run is a library/feed/queue or follow-up
            fast path.

    Returns:
        ``{"fastpath": bool, "reason": str}``.
    """
    if is_fastpath:
        return {
            "fastpath": True,
            "reason": "library/feed/queue or follow-up intent: run the offline fast path and skip preflight, web search and fresh research",
        }
    return {
        "fastpath": False,
        "reason": "fresh topic research: run preflight, resolution, planning and the engine",
    }


def first_run_gate_decision(gate_token: str) -> Dict[str, object]:
    """Decide the last30days first-run gate decision.

    Mirrors the FIRST-RUN GATE: it prints ``1`` (setup complete),
    ``REDDIT_OFFER`` (setup complete, take the Reddit session offer) or
    ``FIRST_RUN_DETECTED`` (read the setup wizard through its root gate).

    Args:
        gate_token: one of ``"1"``, ``"REDDIT_OFFER"``,
            ``"FIRST_RUN_DETECTED"``.

    Returns:
        ``{"action": str, "reason": str}``.
    """
    tok = gate_token.strip().upper()
    if tok == "1":
        return {"action": "proceed", "reason": "setup is complete; continue to the original requested route"}
    if tok == "REDDIT_OFFER":
        return {
            "action": "reddit_offer",
            "reason": "setup is complete; take the Reddit session offer route, then the original route",
        }
    if tok == "FIRST_RUN_DETECTED":
        return {
            "action": "setup_wizard",
            "reason": "first run detected; read the setup-wizard reference through its root gate before topic research",
        }
    return {"action": "unknown", "reason": f"unrecognised gate token; the gate prints only 1, REDDIT_OFFER or FIRST_RUN_DETECTED"}


def host_lane_decision(host: str) -> Dict[str, object]:
    """Decide the last30days host-lane decision.

    Mirrors the host prose-flow split: Grok Bot runs the Grok Bot Prose
    Flow and never reads a browser session; other non-modal hosts relay
    the engine welcome verbatim; Claude Code uses the Modal Flow.

    Args:
        host: the host lane (``"grok-bot"``, ``"modal"`` or ``"prose"``).

    Returns:
        ``{"lane": str, "reason": str}``.
    """
    key = host.strip().lower()
    if key == "grok-bot":
        return {
            "lane": "grok-bot",
            "reason": "Grok Bot lane: try built-in X tools then the X connector, never read a browser session",
        }
    if key == "modal":
        return {
            "lane": "modal",
            "reason": "modal lane: drive the AskUserQuestion-driven onboarding; the welcome is embedded in the modal question",
        }
    if key == "prose":
        return {
            "lane": "prose",
            "reason": "non-modal prose lane: relay the engine welcome verbatim",
        }
    return {"lane": "unknown", "reason": f"unrecognised host lane; lanes are grok-bot, modal or prose"}


def save_dir_resolution_decision(resolved: bool, empty: bool = False) -> Dict[str, object]:
    """Decide the last30days save-directory resolution decision.

    Mirrors save-directory resolution: query the trusted engine with
    ``--resolve-save-dir``, never source a ``.env`` file. An absent setting
    defaults to ``~/Documents/Last30Days``; an explicitly empty value
    disables saves and the saved appendix.

    Args:
        resolved: whether the resolver returned a value.
        empty: whether the resolved value was explicitly empty.

    Returns:
        ``{"saves": bool, "reason": str}``.
    """
    if empty:
        return {
            "saves": False,
            "reason": "resolved save directory is explicitly empty; saves and the saved appendix are disabled",
        }
    if resolved:
        return {
            "saves": True,
            "reason": "resolver returned a save directory; carry the exact value into every later command",
        }
    return {
        "saves": True,
        "reason": "no setting resolved; default to ~/Documents/Last30Days and carry that value forward",
    }


def output_law_decision(compliant: bool) -> Dict[str, object]:
    """Decide the last30days output-law decision.

    Mirrors the eleven output laws: badge is line one, the body opens with
    the ``What I learned:`` label, no em/en dashes, no ``##`` body headers,
    the fenced footer is relayed verbatim, and no raw evidence clusters.

    Args:
        compliant: whether the finished brief satisfies the output laws.

    Returns:
        ``{"compliant": bool, "reason": str}``.
    """
    if compliant:
        return {
            "compliant": True,
            "reason": "badge first, What I learned label, no em-dashes, footer relayed verbatim, no raw clusters",
        }
    return {
        "compliant": False,
        "reason": "output law breach; fix the badge, label, dashes, headers or footer before emitting",
    }


def citation_inline_decision(inline: bool) -> Dict[str, object]:
    """Decide the last30days citation-inline decision (LAW 1).

    Mirrors LAW 1: meet required citations with inline links to the pages
    that support each claim, omit duplicate ``Sources:``/``References:``
    lists, and end at the invitation.

    Args:
        inline: whether citations are inline.

    Returns:
        ``{"inline": bool, "reason": str}``.
    """
    if inline:
        return {
            "inline": True,
            "reason": "cite inline to each supporting page and omit duplicate trailing source lists",
        }
    return {
        "inline": False,
        "reason": "citations must be inline links; a trailing list never replaces required visible citations",
    }


def nothing_solid_floor_decision(solid: bool) -> Dict[str, object]:
    """Decide the last30days nothing-solid floor decision.

    Mirrors the GENERAL nothing-solid floor: when ranked clusters say
    ``Nothing solid this window``, relay the honest empty result and do not
    fabricate or retry topics around it.

    Args:
        solid: whether the window carried solid ranked evidence.

    Returns:
        ``{"solid": bool, "reason": str}``.
    """
    if solid:
        return {"solid": True, "reason": "ranked clusters carry solid evidence; synthesize the grounded brief"}
    return {
        "solid": False,
        "reason": "nothing-solid floor: relay the empty result verbatim and do not fabricate topics",
    }


def query_type_decision(qtype: str) -> Dict[str, object]:
    """Decide the last30days query-type decision.

    Mirrors intent parsing: ``PROMPTING``, ``RECOMMENDATIONS``, ``NEWS``,
    ``COMPARISON`` or ``GENERAL`` select the research shape and its output
    template.

    Args:
        qtype: the query type.

    Returns:
        ``{"query_type": str, "reason": str}``.
    """
    norm = qtype.strip().upper()
    choices = {
        "PROMPTING": "techniques and copy-paste prompts",
        "RECOMMENDATIONS": "a ranked list of specific picks",
        "NEWS": "current events and updates",
        "COMPARISON": "a side-by-side comparison with a comparison template",
        "GENERAL": "broad understanding, using the general template",
    }
    if norm in choices:
        return {"query_type": norm, "reason": f"{norm}: the user wants {choices[norm]}"}
    return {
        "query_type": "GENERAL",
        "reason": f"unrecognised query type '{qtype}'; fall back to GENERAL broad understanding",
    }


def signal_weight_decision(signal: str) -> Dict[str, object]:
    """Decide the last30days signal-weight decision.

    Mirrors the recommendations signal weights: practitioner testimony (5)
    and expert defection/measurable claim (4) outrank reasoned comparison
    (3), pattern across sources (2), descriptive mention (1) and
    promotional content (0, skip entirely).

    Args:
        signal: the signal kind.

    Returns:
        ``{"signal": str, "weight": int, "reason": str}``.
    """
    norm = signal.strip().lower().replace(" ", "_")
    labels = {
        "practitioner_testimony": "first-person practitioner testimony",
        "expert_defection": "domain insider publicly switching or endorsing",
        "measurable_claim": "a specific number, benchmark or production proof",
        "reasoned_comparison": "side-by-side analysis with tradeoffs named",
        "pattern_across_sources": "independent voices converging on the pick",
        "descriptive_mention": "existence only, not a recommendation",
        "promotional": "promotional or bootcamp content, skip entirely",
    }
    if norm in SIGNAL_WEIGHTS:
        w = SIGNAL_WEIGHTS[norm]
        return {"signal": norm, "weight": w, "reason": f"{labels[norm]} carries signal weight {w}"}
    return {"signal": "unknown", "weight": 0, "reason": f"unrecognised signal '{signal}'; no weight assigned"}


def entity_grounding_decision(grounded: bool) -> Dict[str, object]:
    """Decide the last30days entity-grounding decision.

    Mirrors entity grounding: ground on the primary entity's head token,
    and apply a decisive entity-miss demotion so engagement cannot rescue
    off-entity content.

    Args:
        grounded: whether the candidate plausibly mentions the primary
            entity's head token.

    Returns:
        ``{"grounded": bool, "reason": str}``.
    """
    if grounded:
        return {
            "grounded": True,
            "reason": "candidate passes head-token grounding on the primary entity; keep it in ranking",
        }
    return {
        "grounded": False,
        "reason": "candidate misses the primary entity's head token; apply the decisive entity-miss demotion",
    }


def discovery_protocol_decision(leg: str) -> Dict[str, object]:
    """Decide the last30days discovery-protocol decision (LAW 11).

    Mirrors the three-command host-judged discovery protocol: leg 1
    ``--nominate-only``, leg 2 ``--judgments``, leg 3 ``--finalize``; the
    host judges worthiness, never an external service.

    Args:
        leg: the protocol leg (``"nominate"``, ``"judgments"`` or
            ``"finalize"``).

    Returns:
        ``{"leg": str, "reason": str}``.
    """
    norm = leg.strip().lower()
    choices = {
        "nominate": "leg 1: sweep listings and write the nominations bundle",
        "judgments": "leg 2: the host judges every nomination (name, junk, worthiness)",
        "finalize": "leg 3: the host writes content angles and the engine renders",
    }
    if norm in choices:
        return {"leg": norm, "reason": choices[norm]}
    return {"leg": "unknown", "reason": f"unrecognised discovery leg '{leg}'; the protocol is nominate, judgments, finalize"}


def keyless_floor_decision(keyless: bool) -> Dict[str, object]:
    """Decide the last30days keyless-floor decision.

    Mirrors the keyless path: with no API keys the engine scrapes public
    pages and ranking falls back to local scoring, so lexical safeguards
    like entity grounding matter most.

    Args:
        keyless: whether the run is on the keyless path.

    Returns:
        ``{"keyless": bool, "reason": str}``.
    """
    if keyless:
        return {
            "keyless": True,
            "reason": "no API keys: scrape public pages, score locally, and lean hardest on entity grounding",
        }
    return {
        "keyless": False,
        "reason": "keys present: the configured backends and any LLM rerank are available",
    }


def backend_route_decision(hosted: bool) -> Dict[str, object]:
    """Decide the last30days backend-route decision.

    Mirrors the backend gate: a hosted route runs Step 0.45 and skips
    Steps 0.5-0.75, but per-entity research, peer discovery and comparison
    synthesis use the local route — and the model asks before a hosted
    comparison, competitor or HTML run.

    Args:
        hosted: whether the diagnostic selected the hosted API backend.

    Returns:
        ``{"route": str, "reason": str}``.
    """
    if hosted:
        return {
            "route": "hosted",
            "reason": "hosted backend selected; announce it, run Step 0.45 and skip Steps 0.5-0.75",
        }
    return {
        "route": "local",
        "reason": "local engine route: run resolution, planning and the engine with full targeting",
    }


def library_fastpath_decision(is_library: bool) -> Dict[str, object]:
    """Decide the last30days library-fastpath decision.

    Mirrors the library/feed/queue fast paths: a library search, feed,
    harvest or topic-queue request overrides every research/setup step and
    runs deterministically offline, never falling through to fresh research
    because the library is empty or SQLite lacks FTS5.

    Args:
        is_library: whether the intent is a library/feed/queue fast path.

    Returns:
        ``{"offline": bool, "reason": str}``.
    """
    if is_library:
        return {
            "offline": True,
            "reason": "library/feed/queue intent: run the offline fast path and relay its result, never fall through to fresh research",
        }
    return {
        "offline": False,
        "reason": "not a library intent: run the normal research/setup route",
    }


def followup_route_decision(intent: str) -> Dict[str, object]:
    """Decide the last30days followup-route decision.

    Mirrors follow-up intent matching: a question is answered from the
    existing research, a drill re-researches one cluster, a register or
    ELI5 change re-synthesizes without refetching, and a create/prompt
    request writes one perfect prompt.

    Args:
        intent: the follow-up intent (``"question"``, ``"drill"``,
            ``"register"``, ``"eli5"``, ``"freshness"``, ``"create"`` or
            ``"cover"``).

    Returns:
        ``{"route": str, "reason": str}``.
    """
    norm = intent.strip().lower()
    choices = {
        "question": "answer from the existing research without new searches",
        "drill": "re-research one cluster at deep depth and merge the evidence",
        "register": "re-synthesize the current research in the chosen register, no refetch",
        "eli5": "re-synthesize in the ELI5 register, no refetch",
        "freshness": "point-refetch only supported grounded data and render the freshness table",
        "create": "write one perfect prompt for the create request",
        "cover": "mark the topic as covered in the queue",
    }
    if norm in choices:
        return {"route": norm, "reason": choices[norm]}
    return {"route": "unknown", "reason": f"unrecognised follow-up intent '{intent}'; match it to a documented route"}


def hiring_secret_signal_decision(qualifies: bool) -> Dict[str, object]:
    """Decide the last30days hiring-secret-signal decision.

    Mirrors the Jobs Page Secret Signals bar: a candidate signal qualifies
    when it meets at least two of out-of-character, names something
    concrete, and is large-and-hard-to-undo, or when it bears on a story
    in the report; a cluster of three or more counts as one signal.

    Args:
        qualifies: whether the candidate signal clears the bar.

    Returns:
        ``{"signal": bool, "reason": str}``.
    """
    if qualifies:
        return {
            "signal": True,
            "reason": "candidate clears the bar (two of out-of-character, concrete, large-and-hard-to-undo, or bears on a story)",
        }
    return {
        "signal": False,
        "reason": "candidate fails the bar; leave the section out rather than inflate a weak posting",
    }


def agent_mode_output_decision(machine: bool) -> Dict[str, object]:
    """Decide the last30days agent-mode output decision.

    Mirrors agent mode: skip the intro, questions, pause and invitation,
    run the engine normally, and for explicit machine-readable JSON use
    ``--emit=json`` and pass the engine stdout through verbatim.

    Args:
        machine: whether the request is machine-readable JSON output.

    Returns:
        ``{"structured": bool, "reason": str}``.
    """
    if machine:
        return {
            "structured": True,
            "reason": "machine-readable request: use --emit=json and pass the engine stdout through verbatim",
        }
    return {
        "structured": False,
        "reason": "agent mode: skip the intro, questions, pause and invitation, then output the report and stop",
    }


def save_html_gate_decision(requested: bool) -> Dict[str, object]:
    """Decide the last30days save-html-gate decision.

    Mirrors the HTML-brief contract: the HTML artifact is produced only
    when the user asked, saved to a local file first, and never uploaded
    or published without an explicit sharing request and disclosure that
    the link may be public or indexed.

    Args:
        requested: whether the user explicitly asked for an HTML brief.

    Returns:
        ``{"html": bool, "reason": str}``.
    """
    if requested:
        return {
            "html": True,
            "reason": "explicit HTML request: render the local artifact and give a concise handoff; publish only on an explicit sharing request",
        }
    return {
        "html": False,
        "reason": "HTML is saved only when the user asked for it; do not save HTML unprompted",
    }


def reddit_session_consent_decision(consented: bool) -> Dict[str, object]:
    """Decide the last30days reddit-session-consent decision.

    Mirrors the Reddit session offer: the logged-in Reddit layer needs its
    own yes, asked once as its own question; X consent never implies it,
    a skip is a no, and the offer is never made on a Grok Bot host.

    Args:
        consented: whether the user gave an explicit Reddit-session yes.

    Returns:
        ``{"consented": bool, "reason": str}``.
    """
    if consented:
        return {
            "consented": True,
            "reason": "explicit Reddit-session yes; read only the reddit_session cookie, sent only to reddit.com",
        }
    return {
        "consented": False,
        "reason": "no explicit Reddit yes; keep Reddit logged out, X consent never implies it",
    }


def comparison_local_gate_decision(local: bool) -> Dict[str, object]:
    """Decide the last30days comparison-local-gate decision.

    Mirrors the comparison backend gate: comparison execution uses the
    local engine only, and if the runbook selects the hosted API the model
    asks whether to run locally and waits before resolving entities,
    planning or submitting.

    Args:
        local: whether the comparison is routed to the local engine.

    Returns:
        ``{"local": bool, "reason": str}``.
    """
    if local:
        return {
            "local": True,
            "reason": "comparison runs on the local engine; fan out one pipeline per entity",
        }
    return {
        "local": False,
        "reason": "hosted selected for a comparison; ask whether to run locally and wait before planning",
    }


def preflight_inspector_decision(opt_in: bool) -> Dict[str, object]:
    """Decide the last30days preflight-inspector decision.

    Mirrors the ``--preflight`` permission inspector: it is opt-in,
    reports the config source, planned writes and available sources, and
    does not read browser-cookie values, write files or run live research.
    It is not a required first-run step.

    Args:
        opt_in: whether the user opted into the preflight inspector.

    Returns:
        ``{"preflight": bool, "reason": str}``.
    """
    if opt_in:
        return {
            "preflight": True,
            "reason": "opt-in preflight: report config source, planned writes and available sources without reading cookies or running research",
        }
    return {
        "preflight": False,
        "reason": "preflight is opt-in; do not run it as a required first-run step",
    }


def recommendations_delta_decision(delta: bool) -> Dict[str, object]:
    """Decide the last30days recommendations-delta decision.

    Mirrors the recommendations rule: lead with the 30-day DELTA, not the
    status-quo baseline — the interesting movement, who is switching, the
    contrarian signal; a status-quo leader with no movement is a footer
    item, not the headline.

    Args:
        delta: whether the ranking leads with a real 30-day movement.

    Returns:
        ``{"delta": bool, "reason": str}``.
    """
    if delta:
        return {
            "delta": True,
            "reason": "lead with the 30-day movement, who is switching or the contrarian signal",
        }
    return {
        "delta": False,
        "reason": "status-quo baseline with no movement is a footer item, not the headline",
    }


def synthesis_quote_decision(quoted: bool) -> Dict[str, object]:
    """Decide the last30days synthesis-quote decision.

    Mirrors the PULLED QUOTE rule: the report's best six community quotes
    go on their own blockquote lines, a ceiling not a target, and tooling
    meta-commentary is never narrated.

    Args:
        quoted: whether the quotes are pulled onto blockquote lines.

    Returns:
        ``{"quoted": bool, "reason": str}``.
    """
    if quoted:
        return {
            "quoted": True,
            "reason": "best six quotes pulled onto blockquote lines; tooling mechanics kept out of the prose",
        }
    return {
        "quoted": False,
        "reason": "quotes must be pulled onto blockquote lines; never narrate the ranking or tooling",
    }


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class Last30DaysReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_last30days_code(text: str) -> Last30DaysReview:
    """Review a last30days concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return Last30DaysReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: Last30DaysReview) -> str:
    """Render a deterministic last30days review as text."""
    lines = [
        f"last30days pattern area: {review.area}",
        f"recommended idiom: {review.idiom}",
    ]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none detected")
    return "\n".join(lines)
