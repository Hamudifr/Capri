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
]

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
