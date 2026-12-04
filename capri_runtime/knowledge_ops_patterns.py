"""Knowledge Ops patterns core (S490).

Deterministic, stdlib-only model of ECC's `knowledge-ops` skill:
operationalizing knowledge acquisition and validation across a
layered store (GitHub/Linear, `~/.claude` memory, MCP memory graph,
knowledge-base repo, external store, local archive) with classify,
dedupe, store, and index steps plus redaction. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> layer area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (one store for everything, no layer, no dedupe, no
  redaction, no routing, no index, full snapshot dump);
* ``KnowledgeOpsReview`` / ``review_knowledge_ops_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SOURCE", "AREA_LOCAL", "AREA_GRAPH", "AREA_REPO", "AREA_EXTERNAL",
    "AREA_ARCHIVE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "KnowledgeOpsReview", "review_knowledge_ops_code", "format_review",
"knowledge_ops_patterns_source_store_decision", "knowledge_ops_patterns_local_memory_decision", "knowledge_ops_patterns_memory_graph_decision", "knowledge_ops_patterns_knowledge_repo_decision", "knowledge_ops_patterns_external_store_decision", "knowledge_ops_patterns_local_archive_decision", "knowledge_ops_patterns_anti_one_store_decision", "knowledge_ops_patterns_anti_no_layer_decision", "knowledge_ops_patterns_anti_no_dedupe_decision", "knowledge_ops_patterns_anti_no_redaction_decision", "knowledge_ops_patterns_anti_no_routing_decision", "knowledge_ops_patterns_anti_no_index_decision", "knowledge_ops_patterns_anti_full_dump_decision", ]

AREA_SOURCE = "source_store"
AREA_LOCAL = "local_memory"
AREA_GRAPH = "memory_graph"
AREA_REPO = "knowledge_repo"
AREA_EXTERNAL = "external_store"
AREA_ARCHIVE = "local_archive"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SOURCE: "GitHub/Linear canonical source layer for durable project knowledge",
    AREA_LOCAL: "`~/.claude` memory: durable user, project, reference, feedback, persona",
    AREA_GRAPH: "MCP memory graph: queryable knowledge with sources and related-entity pointers",
    AREA_REPO: "Knowledge-base repo layer for docs, playbooks, ADRs, guides",
    AREA_EXTERNAL: "External store layer (browser history, app export) for delegated recall",
    AREA_ARCHIVE: "Local archive of the other layers so a fresh session can self-heal",
}

IDIOMS: Dict[str, str] = {
    AREA_SOURCE: "Route durable project knowledge to its canonical source store",
    AREA_LOCAL: "Store preferences/context in local memory with a kind and body",
    AREA_GRAPH: "Query the memory graph; attach sources and related entities",
    AREA_REPO: "Keep shared docs in the knowledge repo with clear ownership",
    AREA_EXTERNAL: "Use external stores for delegated recall, never as the only copy",
    AREA_ARCHIVE: "Archive layers so a new session can recover context without re-learning",
}


def _one_store(code: str) -> bool:
    return bool(re.search(r"(?i)(store|stores|memory|repo)", code)) and bool(
        re.search(r"(?i)(all.*store|one.*store|single.*store|everything)", code)
    ) and not bool(re.search(r"(?i)(layer|layers|multi.?store)", code))


def _no_layer(code: str) -> bool:
    return bool(re.search(r"(?i)(knowledge|memory|store)", code)) and bool(
        re.search(r"(?i)(acquir|learn|capture)", code)
    ) and not bool(re.search(r"(?i)(layer|layers|architecture)", code))


def _no_dedupe(code: str) -> bool:
    return bool(re.search(r"(?i)(store|save|capture|record)", code)) and bool(
        re.search(r"(?i)(knowledge|memory|fact)", code)
    ) and not bool(re.search(r"(?i)(dedupe|merge|existing|identify.*duplicate)", code))


def _no_redaction(code: str) -> bool:
    return bool(re.search(r"(?i)(store|save|capture|commit|export)", code)) and bool(
        re.search(r"(?i)(secret|credential|token|api.?key|password|pii)", code)
    ) and not bool(re.search(r"(?i)(redact|sanitize|scrub)", code))


def _no_routing(code: str) -> bool:
    return bool(re.search(r"(?i)(store|save|save.*knowledge)", code)) and bool(
        re.search(r"(?i)(preference|project.*fact|feedback|document)", code)
    ) and not bool(re.search(r"(?i)(route|routing|appropriate.?layer)", code))


def _no_index(code: str) -> bool:
    return bool(re.search(r"(?i)(store|archive|graph)", code)) and bool(
        re.search(r"(?i)(recover|recall|lookup)", code)
    ) and not bool(re.search(r"(?i)(index|summarize|related|entry)", code))


def _full_dump(code: str) -> bool:
    return bool(re.search(r"(?i)(dump|snapshot|copy.*all|backup)", code)) and bool(
        re.search(r"(?i)(memory|knowledge|store)", code)
    ) and not bool(re.search(r"(?i)(actionable|high.?value|relevant|concise)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "one_store": "Putting all knowledge in one store instead of using layers",
    "no_layer": "Acquiring knowledge without a layered store architecture",
    "no_dedupe": "Storing without deduplicating and merging existing memories",
    "no_redaction": "Storing secrets/credentials without redaction",
    "no_routing": "Storing without routing each kind to its appropriate layer",
    "no_index": "Storing without index or related pointers for recall",
    "full_dump": "Dumping full snapshots instead of actionable, high-value knowledge",
}
_ANTI_CHECKS = {
    "one_store": _one_store,
    "no_layer": _no_layer,
    "no_dedupe": _no_dedupe,
    "no_redaction": _no_redaction,
    "no_routing": _no_routing,
    "no_index": _no_index,
    "full_dump": _full_dump,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SOURCE: ("source store", "github linear", "canonical source", "linear"),
        AREA_LOCAL: ("local memory", "~/.claude", "persona", "local memory file"),
        AREA_GRAPH: ("memory graph", "mcp memory", "memory-graph", "graph"),
        AREA_REPO: ("knowledge repo", "kb repo", "docs", "playbooks"),
        AREA_EXTERNAL: ("external store", "browser history", "external"),
        AREA_ARCHIVE: ("archive", "local archive", "self-heal"),
    }
    for area in (AREA_SOURCE, AREA_LOCAL, AREA_GRAPH, AREA_REPO, AREA_EXTERNAL, AREA_ARCHIVE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SOURCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SOURCE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def knowledge_ops_patterns_source_store_decision(ok: bool) -> dict:
    """Decide the source_store decision.

    Grounded in the knowledge_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"source_store": bool, "reason": str}``.
    """
    if ok:
        return {"source_store": True, "reason": "Route durable project knowledge to its canonical source store"}
    return {"source_store": False, "reason": "the source_store idiom is not satisfied"}
def knowledge_ops_patterns_local_memory_decision(ok: bool) -> dict:
    """Decide the local_memory decision.

    Grounded in the knowledge_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"local_memory": bool, "reason": str}``.
    """
    if ok:
        return {"local_memory": True, "reason": "Store preferences/context in local memory with a kind and body"}
    return {"local_memory": False, "reason": "the local_memory idiom is not satisfied"}
def knowledge_ops_patterns_memory_graph_decision(ok: bool) -> dict:
    """Decide the memory_graph decision.

    Grounded in the knowledge_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"memory_graph": bool, "reason": str}``.
    """
    if ok:
        return {"memory_graph": True, "reason": "Query the memory graph; attach sources and related entities"}
    return {"memory_graph": False, "reason": "the memory_graph idiom is not satisfied"}
def knowledge_ops_patterns_knowledge_repo_decision(ok: bool) -> dict:
    """Decide the knowledge_repo decision.

    Grounded in the knowledge_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"knowledge_repo": bool, "reason": str}``.
    """
    if ok:
        return {"knowledge_repo": True, "reason": "Keep shared docs in the knowledge repo with clear ownership"}
    return {"knowledge_repo": False, "reason": "the knowledge_repo idiom is not satisfied"}
def knowledge_ops_patterns_external_store_decision(ok: bool) -> dict:
    """Decide the external_store decision.

    Grounded in the knowledge_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"external_store": bool, "reason": str}``.
    """
    if ok:
        return {"external_store": True, "reason": "Use external stores for delegated recall, never as the only copy"}
    return {"external_store": False, "reason": "the external_store idiom is not satisfied"}
def knowledge_ops_patterns_local_archive_decision(ok: bool) -> dict:
    """Decide the local_archive decision.

    Grounded in the knowledge_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"local_archive": bool, "reason": str}``.
    """
    if ok:
        return {"local_archive": True, "reason": "Archive layers so a new session can recover context without re-learning"}
    return {"local_archive": False, "reason": "the local_archive idiom is not satisfied"}
def knowledge_ops_patterns_anti_one_store_decision(clean: bool) -> dict:
    """Decide the knowledge_ops_patterns anti-one_store decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Putting all knowledge in one store instead of using layers"}
    return {"clean": False, "reason": "anti-pattern present: Putting all knowledge in one store instead of using layers"}
def knowledge_ops_patterns_anti_no_layer_decision(clean: bool) -> dict:
    """Decide the knowledge_ops_patterns anti-no_layer decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Acquiring knowledge without a layered store architecture"}
    return {"clean": False, "reason": "anti-pattern present: Acquiring knowledge without a layered store architecture"}
def knowledge_ops_patterns_anti_no_dedupe_decision(clean: bool) -> dict:
    """Decide the knowledge_ops_patterns anti-no_dedupe decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Storing without deduplicating and merging existing memories"}
    return {"clean": False, "reason": "anti-pattern present: Storing without deduplicating and merging existing memories"}
def knowledge_ops_patterns_anti_no_redaction_decision(clean: bool) -> dict:
    """Decide the knowledge_ops_patterns anti-no_redaction decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Storing secrets/credentials without redaction"}
    return {"clean": False, "reason": "anti-pattern present: Storing secrets/credentials without redaction"}
def knowledge_ops_patterns_anti_no_routing_decision(clean: bool) -> dict:
    """Decide the knowledge_ops_patterns anti-no_routing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Storing without routing each kind to its appropriate layer"}
    return {"clean": False, "reason": "anti-pattern present: Storing without routing each kind to its appropriate layer"}
def knowledge_ops_patterns_anti_no_index_decision(clean: bool) -> dict:
    """Decide the knowledge_ops_patterns anti-no_index decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Storing without index or related pointers for recall"}
    return {"clean": False, "reason": "anti-pattern present: Storing without index or related pointers for recall"}
def knowledge_ops_patterns_anti_full_dump_decision(clean: bool) -> dict:
    """Decide the knowledge_ops_patterns anti-full_dump decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dumping full snapshots instead of actionable, high-value knowledge"}
    return {"clean": False, "reason": "anti-pattern present: Dumping full snapshots instead of actionable, high-value knowledge"}


@dataclass(frozen=True)
class KnowledgeOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_knowledge_ops_code(code: str) -> KnowledgeOpsReview:
    area = classify_pattern_area(code)
    return KnowledgeOpsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: KnowledgeOpsReview) -> str:
    lines = ["# Knowledge Ops Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
