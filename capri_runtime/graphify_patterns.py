"""Graphify patterns core (S755).

Deterministic, stdlib-only model of Graphify-Labs/graphify's audit/review
disciplines: turning a codebase into a queryable knowledge graph with an
honest audit trail (three-tier provenance), integrity gates, composite
surprise scoring, question generation, noise exclusion, and cycle detection.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (invented_edge, ambiguity_hidden, corruption_hidden, coverage_skipped,
  noise_ranked, cycle_ignored);
* ``PROVENANCE_TIERS`` / ``classify_provenance(evidence)`` -> EXTRACTED /
  INFERRED / AMBIGUOUS (the three-tier honest-audit discipline);
* ``score_surprise(...)`` -> composite surprise score with resolver-pollution
  suppression;
* ``question_type_for(signal)`` -> the review-question type a signal implies;
* ``graphify_ladder(...)`` -> the when-to-use decision ladder (query existing
  graph -> grep for one lookup -> build graph for many/structural questions);
* ``check_integrity(...)`` -> the integrity-gate warnings for a graph;
* ``GraphifyReview`` / ``review_graphify_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
"AREA_PROVENANCE", "AREA_INTEGRITY", "AREA_SURPRISE", "AREA_QUESTIONS",
    "AREA_NOISE", "AREA_CYCLES",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "PROVENANCE_TIERS", "EXTRACTED", "INFERRED", "AMBIGUOUS",
    "QUESTION_TYPES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "classify_provenance", "score_surprise", "question_type_for",
    "graphify_ladder", "check_integrity", "detect_cycles", "is_noise_node",
    "GraphifyReview", "review_graphify_code", "format_review",
"graphify_patterns_provenance_decision", "graphify_patterns_integrity_decision", "graphify_patterns_surprise_decision", "graphify_patterns_questions_decision", "graphify_patterns_noise_decision", "graphify_patterns_cycles_decision", "graphify_patterns_anti_invented_edge_decision", "graphify_patterns_anti_ambiguity_hidden_decision", "graphify_patterns_anti_corruption_hidden_decision", "graphify_patterns_anti_coverage_skipped_decision", "graphify_patterns_anti_noise_ranked_decision", "graphify_patterns_anti_cycle_ignored_decision", ]

AREA_PROVENANCE = "provenance"
AREA_INTEGRITY = "integrity"
AREA_SURPRISE = "surprise"
AREA_QUESTIONS = "questions"
AREA_NOISE = "noise"
AREA_CYCLES = "cycles"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PROVENANCE: 'Provenance: tag every finding with a confidence tier so the audit trail stays honest and nothing is invented',
    AREA_INTEGRITY: 'Integrity: gate the graph with integrity checks for dangling endpoints, empty builds, and shrink risk before trusting it',
    AREA_SURPRISE: 'Surprise: score findings by how non-obvious they are, suppressing resolver pollution',
    AREA_QUESTIONS: 'Questions: generate review questions from signals, interleaving types and separating low-confidence findings',
    AREA_NOISE: 'Noise: exclude noise from rankings so real abstractions surface',
    AREA_CYCLES: 'Cycles: detect circular dependencies at the file level, excluding deferred and type-only imports',
}

IDIOMS: Dict[str, str] = {
    AREA_PROVENANCE: 'Tag every finding with its provenance tier, never invent a relationship',
    AREA_INTEGRITY: 'Gate the graph with integrity checks before trusting it',
    AREA_SURPRISE: 'Score findings by surprise, suppressing resolver pollution',
    AREA_QUESTIONS: 'Generate review questions from signals, interleaving types',
    AREA_NOISE: 'Exclude noise from rankings, rank real abstractions only',
    AREA_CYCLES: 'Detect cycles at the file level, excluding erased imports',
}

# Three-tier provenance: the honest-audit discipline. EXTRACTED = explicit in
# source; INFERRED = reasonable deduction; AMBIGUOUS = uncertain, flag for
# review (never omit, never invent).
EXTRACTED = "EXTRACTED"
INFERRED = "INFERRED"
AMBIGUOUS = "AMBIGUOUS"
PROVENANCE_TIERS: Tuple[str, ...] = (EXTRACTED, INFERRED, AMBIGUOUS)

# The review-question types Graphify's suggest_questions() derives from signals.
QUESTION_TYPES: Dict[str, str] = {
    "ambiguous_edge": 'Flag an AMBIGUOUS edge for the exact relationship',
    "bridge_node": 'Ask why a high-betweenness node bridges communities',
    "verify_inferred": 'Ask whether INFERRED relationships around a hub are correct',
    "isolated_nodes": 'Ask what connects weakly-connected nodes to the system',
    "low_cohesion": 'Ask whether a weakly-cohesive community should split',
}

ANTI_PATTERNS: Dict[str, str] = {
    'invented_edge': 'A relationship stated as fact with no evidence',
    'ambiguity_hidden': 'An uncertain relationship omitted instead of flagged',
    'corruption_hidden': 'A graph integrity problem not surfaced',
    'coverage_skipped': 'A file partly read but treated as fully extracted',
    'noise_ranked': 'A noise node ranked as a real abstraction',
    'cycle_ignored': 'A circular dependency not detected',
}

# Each anti-pattern is data: a human description, the affirmative regex
# (EXTRACTED-path trigger), and the guard regex (the positive restatement
# that suppresses a false positive).
_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    'invented_edge': {
        'description': 'A relationship stated as fact with no evidence',
        'affirm': r"relationship stated as fact with no evidence",
        'guard': r"relationship tagged with its provenance",
    },
    'ambiguity_hidden': {
        'description': 'An uncertain relationship omitted instead of flagged',
        'affirm': r"uncertain relationship omitted instead of flagged",
        'guard': r"uncertain relationship flagged ambiguous",
    },
    'corruption_hidden': {
        'description': 'A graph integrity problem not surfaced',
        'affirm': r"graph integrity problem not surfaced",
        'guard': r"graph integrity problem surfaced",
    },
    'coverage_skipped': {
        'description': 'A file partly read but treated as fully extracted',
        'affirm': r"file partly read but treated as fully extracted",
        'guard': r"file read to its end before extraction",
    },
    'noise_ranked': {
        'description': 'A noise node ranked as a real abstraction',
        'affirm': r"noise node ranked as a real abstraction",
        'guard': r"noise node excluded from the ranking",
    },
    'cycle_ignored': {
        'description': 'A circular dependency not detected',
        'affirm': r"circular dependency not detected",
        'guard': r"circular dependency detected and reported",
    },
}

# Marker word sets for classify_provenance(). Ordered strongest-to-weakest:
# explicit evidence -> inference -> uncertainty. The first matching set wins.
_PROVENANCE_MARKERS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    (EXTRACTED, (
        "explicit in the source", "import statement", "direct call",
        "stated explicitly", "seen directly", "verbatim",
    )),
    (INFERRED, (
        "reasonable deduction", "inferred", "implied dependency",
        "shared data structure", "co-occurrence",
    )),
    (AMBIGUOUS, (
        "uncertain", "unsure", "unclear", "flagged for review",
        "speculative", "cannot confirm",
    )),
)


def _check_anti(defs: Dict[str, str], code: str) -> bool:
    """Return True if an anti-pattern fires: affirm matches and guard does not."""
    if not re.search(defs["affirm"], code, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], code, re.IGNORECASE)


_CLASSIFY_SIGNALS = {
    AREA_PROVENANCE: ['provenance', 'audit trail', 'confidence tier'],
    AREA_INTEGRITY: ['integrity', 'dangling', 'corruption', 'shrink'],
    AREA_SURPRISE: ['surprise', 'non-obvious', 'bridge node', 'peripheral'],
    AREA_QUESTIONS: ['review question', 'isolated node', 'low cohesion'],
    AREA_NOISE: ['noise', 'builtin label', 'file hub', 'concept node'],
    AREA_CYCLES: ['cycle detection', 'circular'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_PROVENANCE, AREA_INTEGRITY, AREA_SURPRISE,
                 AREA_QUESTIONS, AREA_NOISE, AREA_CYCLES):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_PROVENANCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PROVENANCE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, code):
            hits.append(name)
    return sorted(hits)


def classify_provenance(evidence: str) -> str:
    """Return the provenance tier for a piece of evidence.

    EXTRACTED when the evidence is explicitly present in the source;
    INFERRED when it is a reasonable deduction; AMBIGUOUS when it is
    uncertain. Defaults to AMBIGUOUS when no marker matches -- the honest
    default is to flag for review rather than assert or omit.
    """
    e = evidence.strip().lower()
    for tier, markers in _PROVENANCE_MARKERS:
        if any(marker in e for marker in markers):
            return tier
    return AMBIGUOUS


def score_surprise(
    *,
    confidence: str = EXTRACTED,
    crosses_file_type: bool = False,
    crosses_community: bool = False,
    peripheral_to_hub: bool = False,
    is_semantic_similarity: bool = False,
    resolver_pollution: bool = False,
) -> int:
    """Return the composite surprise score for a connection.

    Confidence weight (AMBIGUOUS > INFERRED > EXTRACTED), plus bonuses for
    crossing file types, communities, and a peripheral-to-hub reach, and a
    semantic-similarity multiplier. ``resolver_pollution`` (a cross-language
    INFERRED call or a code-to-doc call) suppresses all structural bonuses,
    matching Graphify's resolver-pollution suppression.
    """
    conf_bonus = {"AMBIGUOUS": 3, "INFERRED": 2, "EXTRACTED": 1}.get(confidence, 1)
    if resolver_pollution:
        conf_bonus = 0
    score = conf_bonus
    if crosses_file_type and not resolver_pollution:
        score += 2
    if crosses_community and not resolver_pollution:
        score += 1
    if peripheral_to_hub and not resolver_pollution:
        score += 1
    if is_semantic_similarity:
        score = int(score * 1.5)
    return score


def question_type_for(signal: str) -> str:
    """Return the review-question type a signal implies.

    Maps an audit signal to one of the five question types; unknown signals
    default to the ambiguous_edge type (flag for review).
    """
    s = signal.strip().lower()
    if "ambiguous" in s or "uncertain" in s or "low confidence" in s:
        return "ambiguous_edge"
    if "bridge" in s or "betweenness" in s or "hub" in s:
        return "bridge_node"
    if "inferred" in s or "verify" in s:
        return "verify_inferred"
    if "isolated" in s or "weakly" in s or "disconnected" in s:
        return "isolated_nodes"
    if "cohesion" in s or "split" in s:
        return "low_cohesion"
    return "ambiguous_edge"


def graphify_ladder(
    *,
    graph_exists: bool = False,
    many_questions: bool = False,
    structural: bool = False,
    one_lookup: bool = False,
) -> str:
    """Return the when-to-use decision for a codebase question.

    The lazy-evaluation ladder Graphify applies before building:
    ``query`` when a graph already exists; ``grep`` for a single targeted
    lookup on an ordinary codebase; ``build`` when many questions are
    expected, the corpus is large or unfamiliar, the question needs links
    text search cannot see, or it is structural.
    """
    if graph_exists:
        return "query"
    if one_lookup and not (many_questions or structural):
        return "grep"
    return "build"


def check_integrity(
    *,
    empty: bool = False,
    dangling: bool = False,
    shrink_risk: bool = False,
    coverage_complete: bool = True,
) -> List[str]:
    """Return the integrity-gate warnings for a graph build.

    Each flagged condition produces one warning string; an empty list means
    the graph passed every gate. These mirror Graphify's honest-audit
    integrity checks: never hide an empty build, dangling endpoints, a
    shrink, or incomplete coverage.
    """
    warnings: List[str] = []
    if empty:
        warnings.append("graph is empty - extraction produced no nodes")
    if dangling:
        warnings.append("dangling-endpoint edges present - graph may be incomplete")
    if shrink_risk:
        warnings.append("graph shrink detected - refusing to overwrite a larger graph without --force")
    if not coverage_complete:
        warnings.append("coverage incomplete - some files were only partly read")
    return warnings


# Builtin/library labels that can appear as annotation-derived nodes but are
# not real project abstractions; excluded from ranking (mirrors Graphify's
# god_node noise exclusion, #1147).
_BUILTIN_NOISE_LABELS: frozenset = frozenset({
    "str", "int", "float", "bool", "bytes", "bytearray", "complex", "object",
    "true", "false", "path", "any", "optional", "list", "dict", "set",
    "tuple", "union", "callable", "type", "protocol", "counter",
    "datetime", "enum", "os", "sys", "re", "json", "io", "abc", "typing",
    "foundation", "swiftui", "uikit", "appkit", "combine", "string", "int",
    "double", "float", "bool", "data", "url", "date", "uuid", "nsobject",
    "nsstring", "nserror", "view", "color", "font",
})

# JSON key labels that are schema scaffolding, not real concepts.
_JSON_NOISE_LABELS: frozenset = frozenset({
    "start", "end", "name", "id", "type", "properties", "value", "key",
    "data", "items", "title", "description", "version", "dependencies",
})


def detect_cycles(
    edges: List[Tuple[str, str]],
    *,
    max_cycle_length: int = 5,
    top_n: int = 20,
) -> List[List[str]]:
    """Return simple import cycles among file-level edges.

    ``edges`` is a list of ``(source_file, target_file)`` import/re-export
    pairs. Builds a directed file graph and finds simple cycles up to
    ``max_cycle_length``. Each cycle starts at its smallest filename (dedup
    by rotation), and cycles are returned shortest-first then sorted
    deterministically. Mirrors Graphify's file-level cycle detection
    (``find_import_cycles``), which excludes deferred and type-only imports
    at the source.
    """
    adj: Dict[str, set] = {}
    for src, tgt in edges:
        adj.setdefault(src, set()).add(tgt)
        adj.setdefault(tgt, set())
    nodes = sorted(adj)
    found: List[List[str]] = []

    def _dfs(start: str, node: str, path: List[str], visited: set) -> None:
        if len(found) >= top_n:
            return
        for nxt in sorted(adj.get(node, ())):
            if nxt == start:
                if 1 <= len(path) <= max_cycle_length:
                    found.append(list(path))
            elif nxt > start and nxt not in visited and len(path) < max_cycle_length:
                visited.add(nxt)
                path.append(nxt)
                _dfs(start, nxt, path, visited)
                path.pop()
                visited.discard(nxt)

    for start in nodes:
        _dfs(start, start, [start], set())

    seen: set = set()
    unique: List[tuple] = []
    for cyc in found:
        mn = min(cyc)
        rot = tuple(cyc[cyc.index(mn):] + cyc[:cyc.index(mn)])
        if rot not in seen:
            seen.add(rot)
            unique.append(rot)
    unique.sort()
    return [list(c) for c in unique[:top_n]]


def is_noise_node(label: str, source_file: str) -> bool:
    """Return True if a node is noise that should be excluded from ranking.

    Mirrors Graphify's god-node noise exclusion: builtin/library labels,
    file hubs (the label matches the source filename), concept nodes (an
    empty or extensionless ``source_file``), and JSON key nodes.
    """
    label_l = (label or "").strip().lower()
    src = (source_file or "").strip()
    if not label_l:
        return True
    if label_l in _BUILTIN_NOISE_LABELS:
        return True
    if src.lower().endswith(".json") and label_l in _JSON_NOISE_LABELS:
        return True
    if not src:
        return True  # concept node: no source file
    basename = src.replace("\\", "/").rsplit("/", 1)[-1]
    basename_l = basename.lower()
    stem_l = basename_l.rsplit(".", 1)[0] if "." in basename_l else basename_l
    if label_l == basename_l or label_l == stem_l:
        return True  # file hub: label matches the source filename
    if "." not in basename_l:
        return True  # concept node: source_file has no extension
    return False


def graphify_patterns_provenance_decision(ok: bool) -> dict:
    """Decide the provenance decision.

    Grounded in the graphify_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"provenance": bool, "reason": str}``.
    """
    if ok:
        return {"provenance": True, "reason": "Tag every finding with its provenance tier, never invent a relationship"}
    return {"provenance": False, "reason": "the provenance idiom is not satisfied"}
def graphify_patterns_integrity_decision(ok: bool) -> dict:
    """Decide the integrity decision.

    Grounded in the graphify_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"integrity": bool, "reason": str}``.
    """
    if ok:
        return {"integrity": True, "reason": "Gate the graph with integrity checks before trusting it"}
    return {"integrity": False, "reason": "the integrity idiom is not satisfied"}
def graphify_patterns_surprise_decision(ok: bool) -> dict:
    """Decide the surprise decision.

    Grounded in the graphify_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"surprise": bool, "reason": str}``.
    """
    if ok:
        return {"surprise": True, "reason": "Score findings by surprise, suppressing resolver pollution"}
    return {"surprise": False, "reason": "the surprise idiom is not satisfied"}
def graphify_patterns_questions_decision(ok: bool) -> dict:
    """Decide the questions decision.

    Grounded in the graphify_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"questions": bool, "reason": str}``.
    """
    if ok:
        return {"questions": True, "reason": "Generate review questions from signals, interleaving types"}
    return {"questions": False, "reason": "the questions idiom is not satisfied"}
def graphify_patterns_noise_decision(ok: bool) -> dict:
    """Decide the noise decision.

    Grounded in the graphify_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"noise": bool, "reason": str}``.
    """
    if ok:
        return {"noise": True, "reason": "Exclude noise from rankings, rank real abstractions only"}
    return {"noise": False, "reason": "the noise idiom is not satisfied"}
def graphify_patterns_cycles_decision(ok: bool) -> dict:
    """Decide the cycles decision.

    Grounded in the graphify_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cycles": bool, "reason": str}``.
    """
    if ok:
        return {"cycles": True, "reason": "Detect cycles at the file level, excluding erased imports"}
    return {"cycles": False, "reason": "the cycles idiom is not satisfied"}
def graphify_patterns_anti_invented_edge_decision(clean: bool) -> dict:
    """Decide the graphify_patterns anti-invented_edge decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A relationship stated as fact with no evidence"}
    return {"clean": False, "reason": "anti-pattern present: A relationship stated as fact with no evidence"}
def graphify_patterns_anti_ambiguity_hidden_decision(clean: bool) -> dict:
    """Decide the graphify_patterns anti-ambiguity_hidden decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: An uncertain relationship omitted instead of flagged"}
    return {"clean": False, "reason": "anti-pattern present: An uncertain relationship omitted instead of flagged"}
def graphify_patterns_anti_corruption_hidden_decision(clean: bool) -> dict:
    """Decide the graphify_patterns anti-corruption_hidden decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A graph integrity problem not surfaced"}
    return {"clean": False, "reason": "anti-pattern present: A graph integrity problem not surfaced"}
def graphify_patterns_anti_coverage_skipped_decision(clean: bool) -> dict:
    """Decide the graphify_patterns anti-coverage_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A file partly read but treated as fully extracted"}
    return {"clean": False, "reason": "anti-pattern present: A file partly read but treated as fully extracted"}
def graphify_patterns_anti_noise_ranked_decision(clean: bool) -> dict:
    """Decide the graphify_patterns anti-noise_ranked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A noise node ranked as a real abstraction"}
    return {"clean": False, "reason": "anti-pattern present: A noise node ranked as a real abstraction"}
def graphify_patterns_anti_cycle_ignored_decision(clean: bool) -> dict:
    """Decide the graphify_patterns anti-cycle_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A circular dependency not detected"}
    return {"clean": False, "reason": "anti-pattern present: A circular dependency not detected"}


@dataclass(frozen=True)
class GraphifyReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_graphify_code(code: str) -> GraphifyReview:
    area = classify_pattern_area(code)
    return GraphifyReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: GraphifyReview) -> str:
    lines = ["# Graphify Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
