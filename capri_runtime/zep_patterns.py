"""Zep agent-context patterns core (S815).

Deterministic, stdlib-only model of Zep's enterprise context layer for
reliable agents. Zep gives agents governed access to company knowledge
via **Context Graphs**, builds **agent memory** (session, long-term, and
user memory) from conversations, extracts **facts** (fact triples), and
turns agent tasks into reusable **skills**, with a bulk **ingestion**
pipeline (Slack, documents, email, JSON/CSV).

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Zep area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Zep anti-patterns;
* ``ZepReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_CONTEXT_GRAPH",
    "AREA_SESSION_MEMORY",
    "AREA_LONG_TERM_MEMORY",
    "AREA_USER_MEMORY",
    "AREA_FACTS",
    "AREA_SKILLS",
    "AREA_INGESTION",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_memory_scope",
    "select_fact_kind",
    "select_ingestion_source",
    "select_retrieval_strategy",
    "detect_anti_pattern",
    "zep_context_graph_decision",
    "zep_session_memory_decision",
    "zep_long_term_memory_decision",
    "zep_user_memory_decision",
    "zep_facts_decision",
    "zep_skills_decision",
    "zep_ingestion_decision",
    "zep_anti_memory_without_governance_decision",
    "zep_anti_stale_context_decision",
    "zep_anti_fact_without_source_decision",
    "zep_anti_session_leak_decision",
    "zep_anti_unscoped_retrieval_decision",
    "zep_anti_orphan_skill_decision",
    "ZepReview",
    "format_review",
    "ZepPlan",
    "plan_context",
    "format_plan",
]

AREA_CONTEXT_GRAPH = "context_graph"
AREA_SESSION_MEMORY = "session_memory"
AREA_LONG_TERM_MEMORY = "long_term_memory"
AREA_USER_MEMORY = "user_memory"
AREA_FACTS = "facts"
AREA_SKILLS = "skills"
AREA_INGESTION = "ingestion"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONTEXT_GRAPH: "Build a governed Context Graph that unifies business data for agents",
    AREA_SESSION_MEMORY: "Store the current session's memory for the active conversation",
    AREA_LONG_TERM_MEMORY: "Consolidate memory across sessions for durable, cross-run recall",
    AREA_USER_MEMORY: "Store per-user memory so agents personalize to the user",
    AREA_FACTS: "Extract fact triples from content for grounded, checkable knowledge",
    AREA_SKILLS: "Turn agent tasks into reusable skills the agent follows",
    AREA_INGESTION: "Bulk-ingest external sources (Slack, docs, email, JSON/CSV) into the graph",
}

IDIOMS: Dict[str, str] = {
    AREA_CONTEXT_GRAPH: "Build the Context Graph with governed, source-tagged nodes and edges",
    AREA_SESSION_MEMORY: "Keep session memory scoped to the active conversation and discard on end",
    AREA_LONG_TERM_MEMORY: "Consolidate session memory into long-term memory with a dedupe step",
    AREA_USER_MEMORY: "Store user memory keyed to the user, separate from global knowledge",
    AREA_FACTS: "Extract fact triples with a source and confidence so they are checkable",
    AREA_SKILLS: "Distill recurring agent tasks into skills with explicit steps",
    AREA_INGESTION: "Ingest via the bulk pipeline with source tagging and a transform step",
}

_CLASSIFY_SIGNALS = {
    AREA_CONTEXT_GRAPH: ("context graph", "context lake", "governed knowledge", "graph", "business data"),
    AREA_SESSION_MEMORY: ("session memory", "current session", "active conversation", "session context"),
    AREA_LONG_TERM_MEMORY: ("long-term memory", "long term", "cross-session", "consolidat", "durable memory"),
    AREA_USER_MEMORY: ("user memory", "per-user", "personalize", "user profile", "user memory"),
    AREA_FACTS: ("fact", "fact triple", "extraction", "grounded knowledge", "triple"),
    AREA_SKILLS: ("skill", "agent skill", "reusable skill", "task skill", "skills"),
    AREA_INGESTION: ("ingest", "ingestion", "bulk", "slack", "document", "email", "source"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "memory_without_governance": "memory is stored without governance, source tagging, or a policy",
    "stale_context": "the context graph serves stale or outdated knowledge",
    "fact_without_source": "a fact is stored without a source or confidence",
    "session_leak": "session memory leaks into long-term or user memory",
    "unscoped_retrieval": "retrieval returns context without a scope or user filter",
    "orphan_skill": "a skill is created but never used or referenced",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Zep concern into a Zep pattern area."""
    c = concern.strip().lower()
    for area in (AREA_CONTEXT_GRAPH, AREA_SESSION_MEMORY, AREA_LONG_TERM_MEMORY,
                 AREA_USER_MEMORY, AREA_FACTS, AREA_SKILLS, AREA_INGESTION):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_CONTEXT_GRAPH


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Zep area."""
    return IDIOMS.get(area, IDIOMS[AREA_CONTEXT_GRAPH])


def select_memory_scope(scope: str) -> str:
    """Select a memory scope (session/long_term/user/global)."""
    s = scope.strip().lower()
    if "long" in s or "cross-session" in s or "durable" in s:
        return "long_term"
    if "user" in s or "per-user" in s or "profile" in s:
        return "user"
    if "global" in s or "company" in s or "shared" in s:
        return "global"
    return "session"


def select_fact_kind(kind: str) -> str:
    """Select a fact kind (relation/attribute/event)."""
    k = kind.strip().lower()
    if "relation" in k or "relat" in k or "edge" in k:
        return "relation"
    if "attribute" in k or "prop" in k or "propert" in k:
        return "attribute"
    return "event"


def select_ingestion_source(source: str) -> str:
    """Select an ingestion source kind (slack/document/email/structured)."""
    s = source.strip().lower()
    if "slack" in s or "chat" in s or "channel" in s:
        return "slack"
    if "email" in s or "mail" in s:
        return "email"
    if "json" in s or "csv" in s or "structured" in s or "table" in s:
        return "structured"
    return "document"


def select_retrieval_strategy(need: str) -> str:
    """Select a retrieval strategy (graph/vector/hybrid)."""
    n = need.strip().lower()
    if "graph" in n or "relation" in n or "traversal" in n:
        return "graph"
    if "vector" in n or "similarity" in n or "embedding" in n:
        return "vector"
    return "hybrid"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "memory_without_governance": {
        "affirm": ("memory without governance", "memory without a policy", "ungoverned memory", "memory without source tagging"),
        "guard": ("memory governed", "policy applied", "source tagged", "memory has governance"),
    },
    "stale_context": {
        "affirm": ("stale context", "outdated knowledge", "context out of date", "stale knowledge"),
        "guard": ("context refreshed", "knowledge updated", "context current", "context refreshed"),
    },
    "fact_without_source": {
        "affirm": ("fact without a source", "fact without confidence", "unsourced fact", "fact with no source"),
        "guard": ("fact has a source", "source attached", "confidence set", "fact sourced"),
    },
    "session_leak": {
        "affirm": ("session memory leaks", "session leaks into long-term", "session memory leaked", "session crosses scope"),
        "guard": ("session scoped", "session contained", "session not leaked", "session isolated"),
    },
    "unscoped_retrieval": {
        "affirm": ("retrieval without a scope", "retrieval no user filter", "unscoped retrieval", "retrieval without filter"),
        "guard": ("retrieval scoped", "user filter applied", "scope set", "retrieval filtered"),
    },
    "orphan_skill": {
        "affirm": ("skill never used", "orphan skill", "skill not referenced", "skill created but unused"),
        "guard": ("skill used", "skill referenced", "skill consumed", "skill in use"),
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


def zep_context_graph_decision(ok: bool) -> dict:
    """Decide the context_graph decision.

    Grounded in the Zep idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"context_graph": bool, "reason": str}``.
    """
    if ok:
        return {"context_graph": True, "reason": "Build the Context Graph with governed, source-tagged nodes and edges"}
    return {"context_graph": False, "reason": "the context_graph idiom is not satisfied"}


def zep_session_memory_decision(ok: bool) -> dict:
    """Decide the session_memory decision.

    Grounded in the Zep idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"session_memory": bool, "reason": str}``.
    """
    if ok:
        return {"session_memory": True, "reason": "Keep session memory scoped to the active conversation and discard on end"}
    return {"session_memory": False, "reason": "the session_memory idiom is not satisfied"}


def zep_long_term_memory_decision(ok: bool) -> dict:
    """Decide the long_term_memory decision.

    Grounded in the Zep idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"long_term_memory": bool, "reason": str}``.
    """
    if ok:
        return {"long_term_memory": True, "reason": "Consolidate session memory into long-term memory with a dedupe step"}
    return {"long_term_memory": False, "reason": "the long_term_memory idiom is not satisfied"}


def zep_user_memory_decision(ok: bool) -> dict:
    """Decide the user_memory decision.

    Grounded in the Zep idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"user_memory": bool, "reason": str}``.
    """
    if ok:
        return {"user_memory": True, "reason": "Store user memory keyed to the user, separate from global knowledge"}
    return {"user_memory": False, "reason": "the user_memory idiom is not satisfied"}


def zep_facts_decision(ok: bool) -> dict:
    """Decide the facts decision.

    Grounded in the Zep idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"facts": bool, "reason": str}``.
    """
    if ok:
        return {"facts": True, "reason": "Extract fact triples with a source and confidence so they are checkable"}
    return {"facts": False, "reason": "the facts idiom is not satisfied"}


def zep_skills_decision(ok: bool) -> dict:
    """Decide the skills decision.

    Grounded in the Zep idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"skills": bool, "reason": str}``.
    """
    if ok:
        return {"skills": True, "reason": "Distill recurring agent tasks into skills with explicit steps"}
    return {"skills": False, "reason": "the skills idiom is not satisfied"}


def zep_ingestion_decision(ok: bool) -> dict:
    """Decide the ingestion decision.

    Grounded in the Zep idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ingestion": bool, "reason": str}``.
    """
    if ok:
        return {"ingestion": True, "reason": "Ingest via the bulk pipeline with source tagging and a transform step"}
    return {"ingestion": False, "reason": "the ingestion idiom is not satisfied"}


def zep_anti_memory_without_governance_decision(clean: bool) -> dict:
    """Decide the zep anti-memory_without_governance decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: memory is stored without governance, source tagging, or a policy"}
    return {"clean": False, "reason": "anti-pattern present: memory is stored without governance, source tagging, or a policy"}


def zep_anti_stale_context_decision(clean: bool) -> dict:
    """Decide the zep anti-stale_context decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: the context graph serves stale or outdated knowledge"}
    return {"clean": False, "reason": "anti-pattern present: the context graph serves stale or outdated knowledge"}


def zep_anti_fact_without_source_decision(clean: bool) -> dict:
    """Decide the zep anti-fact_without_source decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a fact is stored without a source or confidence"}
    return {"clean": False, "reason": "anti-pattern present: a fact is stored without a source or confidence"}


def zep_anti_session_leak_decision(clean: bool) -> dict:
    """Decide the zep anti-session_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: session memory leaks into long-term or user memory"}
    return {"clean": False, "reason": "anti-pattern present: session memory leaks into long-term or user memory"}


def zep_anti_unscoped_retrieval_decision(clean: bool) -> dict:
    """Decide the zep anti-unscoped_retrieval decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: retrieval returns context without a scope or user filter"}
    return {"clean": False, "reason": "anti-pattern present: retrieval returns context without a scope or user filter"}


def zep_anti_orphan_skill_decision(clean: bool) -> dict:
    """Decide the zep anti-orphan_skill decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a skill is created but never used or referenced"}
    return {"clean": False, "reason": "anti-pattern present: a skill is created but never used or referenced"}


@dataclass(frozen=True)
class ZepReview:
    """A deterministic Zep context review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: ZepReview) -> str:
    """Render the Zep context review report."""
    lines = ["# Zep Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class ZepPlan:
    """A deterministic Zep context plan."""

    concern: str
    area: str
    memory_scope: str
    fact_kind: str
    ingestion_source: str
    retrieval_strategy: str
    idiom: str
    anti_pattern: Optional[str]


def plan_context(
    concern: str,
    scope: str = "",
    kind: str = "",
    source: str = "",
    need: str = "",
) -> ZepPlan:
    """Compose a deterministic Zep context plan from the inputs."""
    area = classify_pattern_area(concern)
    scope_text = scope or concern
    kind_text = kind or concern
    source_text = source or concern
    need_text = need or concern
    hits = detect_anti_pattern(concern + " " + scope + " " + source)
    return ZepPlan(
        concern=concern,
        area=area,
        memory_scope=select_memory_scope(scope_text),
        fact_kind=select_fact_kind(kind_text),
        ingestion_source=select_ingestion_source(source_text),
        retrieval_strategy=select_retrieval_strategy(need_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: ZepPlan) -> str:
    """Render the Zep context plan."""
    lines = ["# Zep Context Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- memory scope: {plan.memory_scope}")
    lines.append(f"- fact kind: {plan.fact_kind}")
    lines.append(f"- ingestion source: {plan.ingestion_source}")
    lines.append(f"- retrieval strategy: {plan.retrieval_strategy}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
