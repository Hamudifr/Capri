"""Letta patterns core (S761).

Deterministic, stdlib-only model of Letta's (f.k.a. MemGPT) memory
architecture: a tiered, self-editing context store with progressive
disclosure, backed by git, with hard constraint validation. The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (core_bloated, index_stale, log_not_analysis,
  secret_stored, duplicate_context, depth_overflow,
  constraint_unvalidated);
* ``MEMORY_TIERS`` / ``memory_tier(semantics)`` -> the memory tier a
  memory item implies (core, deferred, recall, shared, skill);
* ``progressive_disclosure(need, shallow, deep)`` -> the disclosure
  decision (how deep to load);
* ``memory_index_valid(tree)`` -> validate a ``MEMORY.md`` index chain;
* ``memory_budget(core_chars, max_core)`` -> the core-memory budget check;
* ``constraint_check(files, ...)`` -> validate a memory tree against the
  maxDepth / maxFileCharacters / maxCoreMemoryCharacters constraints;
* ``memory_commit(origin, learning)`` -> a provenance-bearing memory commit
  message;
* ``frontmatter_valid(text)`` -> validate a memory file's frontmatter;
* ``LettaReview`` / ``review_letta_code(text)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_CORE", "AREA_DEFERRED", "AREA_RECALL", "AREA_SHARED",
    "AREA_SKILLS", "AREA_CONSTRAINTS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "MEMORY_TIERS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "memory_tier", "progressive_disclosure", "memory_index_valid",
    "memory_budget", "constraint_check", "memory_commit",
    "frontmatter_valid", "revision_decision", "discovery_path", "priority_kind",
    "core_memory_role_decision", "memory_block_order_decision", "deferred_memory_decision",
    "memory_file_limit_decision", "core_memory_limit_decision", "duplicate_context_decision",
    "memory_identity_decision", "generalize_decision", "memory_frontmatter_decision",
    "deferred_knowledge_decision", "shared_memory_decision", "commit_message_decision",
    "LettaReview", "review_letta_code", "format_review",
    "memory_constraint_decision",
    "memfs_layout_decision",
    "init_flow_decision",
    "core_memory_shrink_decision",
    "deferred_index_decision",
    "shared_repo_decision",
]

AREA_CORE = "core"
AREA_DEFERRED = "deferred"
AREA_RECALL = "recall"
AREA_SHARED = "shared"
AREA_SKILLS = "skills"
AREA_CONSTRAINTS = "constraints"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CORE: 'Core memory: the editable, in-context system prompt compiled from root Markdown every turn',
    AREA_DEFERRED: 'Deferred memory: indexed child directories loaded on demand via progressive disclosure',
    AREA_RECALL: 'Recall memory: the auto-stored, searchable message history of past experience',
    AREA_SHARED: 'Shared memory: cross-agent git repositories attached to and detached from multiple agents',
    AREA_SKILLS: 'Skills: procedural memory (triggered procedures) kept separate from knowledge memory',
    AREA_CONSTRAINTS: 'Constraints: validate the memory tree against maxDepth, maxFileCharacters, and core budget',
}

IDIOMS: Dict[str, str] = {
    AREA_CORE: 'Keep core memory lean: behavioral rules and indexes, not bulk detail or derivable facts',
    AREA_DEFERRED: 'Organize deferred memory by subject with a live MEMORY.md index chain for discovery',
    AREA_RECALL: 'Search recall memory for past experience instead of duplicating it into memory files',
    AREA_SHARED: 'Share context across agents via git repos with per-agent projection roots',
    AREA_SKILLS: 'Store procedures with a trigger in skills, not as knowledge in memory files',
    AREA_CONSTRAINTS: 'Validate every memory tree against its constraints before committing',
}

MEMORY_TIERS: Dict[str, str] = {
    "core": 'In-context, compiled into the system prompt on every turn (root Markdown)',
    "deferred": 'On-demand knowledge in indexed child directories (progressive disclosure)',
    "recall": 'Auto-stored, searchable message history (cannot be mutated)',
    "shared": 'Cross-agent git repositories projected into multiple agents',
    "skill": 'Procedural memory: a procedure with a trigger, kept separate from knowledge',
}

# The anti-patterns: name -> (affirmation that fires it, guard that suppresses it).
_ANTI_DEFS: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "core_bloated": (
        ("core memory bloated with derivable or transient detail",
         "core memory filled with bulk detail",
         "core memory crowded with derivable facts",
         "transient items in core memory"),
        ("core memory kept lean",
         "core memory holds behavioral rules",
         "detail moved to deferred memory"),
    ),
    "index_stale": (
        ("a stale MEMORY.md index that does not name new topics",
         "the index is not updated when memory changes",
         "a topic no index mentions",
         "index goes stale as memory fills"),
        ("the index is updated",
         "index names every topic",
         "index rewritten when memory changes"),
    ),
    "log_not_analysis": (
        ("deferred memory storing a log of events instead of analysis",
         "storing dated entries instead of analysis",
         "a memory file that is just a log",
         "appending an incident narrative"),
        ("memory holds analysis not logs",
         "analysis written instead of logs",
         "the file is analysis, not a log"),
    ),
    "secret_stored": (
        ("storing a secret or credential in memory",
         "an api key written into memory",
         "a token saved in a memory file",
         "credentials in memory"),
        ("secrets referenced by name only",
         "no secrets in memory",
         "secrets kept in the harness store"),
    ),
    "duplicate_context": (
        ("duplicating context that belongs to the environment",
         "copying the environment's own context into memory",
         "the same fact in two core files",
         "duplicating AGENTS.md or README content"),
        ("context linked to its owner",
         "only the delta kept",
         "no duplicated context"),
    ),
    "depth_overflow": (
        ("a memory file whose path has no MEMORY.md on the way",
         "a directory without a MEMORY.md index",
         "a file beyond the maxDepth limit",
         "a memory file with a broken index path"),
        ("every directory on the path has a MEMORY.md",
         "the index chain is complete",
         "depth within the limit"),
    ),
    "constraint_unvalidated": (
        ("a memory tree committed without constraint validation",
         "no validation before committing memory",
         "constraints not checked",
         "memory tree not validated"),
        ("the memory tree is validated",
         "constraints checked before commit",
         "validation passed"),
    ),
}

ANTI_PATTERNS: Dict[str, str] = {
    "core_bloated": 'Core memory bloated with derivable or transient detail that should be deferred',
    "index_stale": 'A stale MEMORY.md index that fails to name topics as memory changes',
    "log_not_analysis": 'Deferred memory storing a log of events instead of the analysis of the agent',
    "secret_stored": 'Storing a secret or credential in memory instead of referencing it by name',
    "duplicate_context": 'Duplicating context that belongs to the environment instead of linking its owner',
    "depth_overflow": 'A memory file whose path lacks a MEMORY.md index or exceeds the depth limit',
    "constraint_unvalidated": 'Committing a memory tree without validating it against its constraints',
}


def classify_pattern_area(text: str) -> str:
    """Classify a concern into one of the six Letta memory areas."""
    t = text.lower()
    if any(k in t for k in ("constraint", "maxdepth", "maxfile", "maxcore", "validate the memory tree", "budget check")):
        return AREA_CONSTRAINTS
    if any(k in t for k in ("skill", "procedural", "procedure with a trigger")):
        return AREA_SKILLS
    if any(k in t for k in ("shared memory", "cross-agent", "shared repository", "across agents", "across multiple agents", "project across agents")):
        return AREA_SHARED
    if any(k in t for k in ("recall", "message history", "past experience", "searchable history")):
        return AREA_RECALL
    if any(k in t for k in ("deferred", "progressive disclosure", "indexed child", "on-demand knowledge")):
        return AREA_DEFERRED
    if any(k in t for k in ("core memory", "system prompt", "in-context memory", "editable prompt")):
        return AREA_CORE
    return AREA_CORE


def select_idiom(area: str) -> str:
    """Return the recommended technique idiom for an area."""
    return IDIOMS.get(area, IDIOMS[AREA_CORE])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, (fires, guards) in _ANTI_DEFS.items():
        fires_l = [f.lower() for f in fires]
        guards_l = [g.lower() for g in guards]
        if any(f in t for f in fires_l) and not any(g in t for g in guards_l):
            found.append(name)
    return found


def memory_tier(semantics: str) -> str:
    """Return the memory tier a memory item implies."""
    t = semantics.lower()
    if any(k in t for k in ("procedure", "trigger", "skill", "when to run", "how to do")):
        return "skill"
    if any(k in t for k in ("shared", "cross-agent", "multiple agents", "another agent", "across agents")):
        return "shared"
    if any(k in t for k in ("recall", "message history", "past conversation", "what happened", "search history")):
        return "recall"
    if any(k in t for k in ("on demand", "only when it comes up", "only when the subject comes up", "subject comes up", "rarely needed", "deeper detail", "deferred")):
        return "deferred"
    if any(k in t for k in ("every turn", "system prompt", "always in context", "core behavior", "identity")):
        return "core"
    return "core"


def progressive_disclosure(need: str, shallow_has: bool, deep_has: bool = False) -> str:
    """Return the disclosure decision: how deep to load.

    Mirrors Letta's progressive disclosure: each level gives the agent enough
    to decide whether to go deeper, and nothing it must read past to
    decide.

    Args:
        need: what the agent needs, e.g. "orientation", "a specific topic".
        shallow_has: whether the shallow (root / index) level already holds it.
        deep_has: whether the deep (deferred) level holds it.

    Returns:
        ``"stay"`` (the shallow level suffices), ``"open"`` (open one
        deeper level), or ``"unavailable"`` (not found anywhere).
    """
    if shallow_has:
        return "stay"
    if deep_has:
        return "open"
    return "unavailable"


def memory_index_valid(tree: List[str]) -> Dict[str, object]:
    """Validate a ``MEMORY.md`` index chain over a memory tree.

    Mirrors Letta's rule that every directory on the path to a memory file
    needs its own frontmatter-free ``MEMORY.md``, and the root ``MEMORY.md``
    must exist.

    Args:
        tree: the memory file paths (relative to the memory root), e.g.
            ``["MEMORY.md", "projects/MEMORY.md", "projects/acme.md"]``.

    Returns:
        A dict: ``{"valid", "missing_indices", "root_present"}``.
    """
    root_present = "MEMORY.md" in tree
    # Collect every directory that appears on a path.
    dirs: set = set()
    for path in tree:
        parts = path.split("/")
        for i in range(1, len(parts)):
            dirs.add("/".join(parts[:i]))
    missing: List[str] = []
    for d in sorted(dirs):
        if f"{d}/MEMORY.md" not in tree:
            missing.append(f"{d}/MEMORY.md")
    valid = root_present and not missing
    return {"valid": valid, "missing_indices": missing, "root_present": root_present}


def memory_budget(core_chars: int, max_core: Optional[int] = None) -> Dict[str, object]:
    """Return the core-memory budget check.

    Mirrors Letta's ``maxCoreMemoryCharacters`` ceiling on the total size of
    root Markdown.

    Args:
        core_chars: the current total core-memory character count.
        max_core: the ceiling; when None, no limit is enforced.

    Returns:
        A dict: ``{"within", "core_chars", "max_core", "utilization"}``.
    """
    if max_core is None:
        return {"within": True, "core_chars": core_chars, "max_core": None, "utilization": 0.0}
    utilization = core_chars / max_core if max_core > 0 else 0.0
    return {
        "within": core_chars <= max_core,
        "core_chars": core_chars,
        "max_core": max_core,
        "utilization": round(utilization, 4),
    }


def constraint_check(
    files: List[Dict[str, object]],
    max_depth: int = 2,
    max_file_chars: Optional[int] = 20000,
    max_core_chars: Optional[int] = 65536,
) -> Dict[str, object]:
    """Validate a memory tree against Letta's constraints.

    Mirrors Letta's ``validateMemoryTreeConstraints``: enforce ``maxDepth``
    (path depth), ``maxFileCharacters`` (per-file size), and
    ``maxCoreMemoryCharacters`` (total root Markdown size).

    Args:
        files: list of ``{"path", "chars"}`` dicts describing the memory
            tree; ``path`` is relative to the memory root, ``chars`` the
            file's character count.
        max_depth: maximum directory depth (default 2).
        max_file_chars: per-file character ceiling (default 20000).
        max_core_chars: total root-Markdown character ceiling (default 65536).

    Returns:
        A dict: ``{"valid", "errors", "core_chars", "max_depth"}`` where
        ``errors`` lists the constraint violations.
    """
    errors: List[str] = []
    core_chars = 0
    for f in files:
        path = str(f.get("path", ""))
        chars = int(f.get("chars", 0))
        depth = path.count("/")
        if depth > max_depth:
            errors.append(f"{path}: depth {depth} exceeds maxDepth {max_depth}")
        if max_file_chars is not None and chars > max_file_chars:
            errors.append(f"{path}: {chars} characters exceeds maxFileCharacters {max_file_chars}")
        # Root Markdown (no "/" in path) counts toward the core budget.
        if "/" not in path:
            core_chars += chars
    if max_core_chars is not None and core_chars > max_core_chars:
        errors.append(
            f"core memory: {core_chars} characters exceeds maxCoreMemoryCharacters {max_core_chars}"
        )
    return {"valid": not errors, "errors": errors, "core_chars": core_chars, "max_depth": max_depth}


def memory_commit(origin: str, learning: str, sources: str = "unknown") -> str:
    """Build a provenance-bearing memory commit message.

    Mirrors Letta's commit discipline: the subject states the learning, the
    body tells the story, and ``Sources:`` lists the evidence.

    Args:
        origin: ``"self"`` or ``"dream"`` (a reflection subagent).
        learning: the learning itself (the subject).
        sources: the evidence line (conversation ID, message IDs, etc.).

    Returns:
        The full commit message string.
    """
    if origin not in ("self", "dream"):
        origin = "self"
    return (
        f"memory({origin}): {learning}\n"
        f"\n"
        f"Learned from experience; persisted to memory so a future turn acts on it.\n"
        f"\n"
        f"Sources:\n"
        f"- {sources}"
    )


def frontmatter_valid(text: str) -> Dict[str, object]:
    """Validate a memory file's frontmatter.

    Mirrors Letta's contract: every non-index memory file has exactly ``name``
    and ``description`` frontmatter; ``MEMORY.md`` index files have none.

    Args:
        text: the file content.

    Returns:
        A dict: ``{"valid", "is_index", "keys", "reason"}``.
    """
    stripped = text.lstrip()
    if not stripped.startswith("---"):
        # No frontmatter: only valid for an index (MEMORY.md) file.
        first_line = text.splitlines()[0] if text.splitlines() else ""
        is_index = "MEMORY.md" in first_line or first_line.startswith("#")
        return {
            "valid": is_index,
            "is_index": is_index,
            "keys": [],
            "reason": "no frontmatter (valid only for an index file)" if not is_index else "index file, no frontmatter required",
        }
    # Parse the frontmatter block.
    parts = stripped.split("---", 2)
    if len(parts) < 3:
        return {"valid": False, "is_index": False, "keys": [], "reason": "unterminated frontmatter block"}
    block = parts[1]
    keys: List[str] = []
    for line in block.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" in line:
            keys.append(line.split(":", 1)[0].strip())
    valid = keys == ["name", "description"]
    return {
        "valid": valid,
        "is_index": False,
        "keys": keys,
        "reason": "exactly name and description" if valid else f"expected exactly ['name', 'description'], got {keys}",
    }


# --- S765 deepening: revision, discovery & priority distillations ---------
# Deterministic decision functions grounded in Letta's deferred-memory skill:
# the revision/provenance contract, the index-discovery path, and the
# acceptance-criterion priority model.


def revision_decision(ac_failed, constraint_found=False, blocking=False):
    """Decide the revision action when an acceptance criterion fails.

    Mirrors Letta's revision discipline: when an AC cannot be satisfied due to
    an architectural, platform, or external constraint, do not silently drop
    or workaround it — mark it ``[revised]``, state the constraint, adjust
    scope or verification, increment the revision number, and re-present only
    the changed criteria. Explicit confirmation is required only when the
    revision changes a blocking decision or materially reduces safety or
    correctness guarantees.

    Args:
        ac_failed: whether the acceptance criterion failed.
        constraint_found: whether a constraint caused the failure.
        blocking: whether the revision changes a blocking decision or
            materially reduces safety/correctness.

    Returns:
        A dict: ``{"action", "revised", "confirmation_required", "reason"}``.
    """
    if not ac_failed:
        return {"action": "none", "revised": False, "confirmation_required": False,
                "reason": "criterion satisfied; no revision needed"}
    if constraint_found:
        reason = ("criterion failed due to a constraint; mark [revised], state the "
                  "constraint, adjust scope or verification, increment revision")
    else:
        reason = "criterion failed; mark [revised] and adjust scope or verification"
    return {"action": "revise", "revised": True, "confirmation_required": blocking,
            "reason": reason}


def discovery_path(index_entries, target):
    """Decide whether a target topic is discoverable through the index.

    Mirrors Letta's rule that indexes are the only way the agent finds deferred
    memory: it opens a file only when every entry on the path from root names
    what it is looking for. A topic no index mentions is effectively lost.

    Args:
        index_entries: the topics/entries the current ``MEMORY.md`` index names.
        target: the topic a future request would look for.

    Returns:
        A dict: ``{"discoverable", "entry", "reason"}``.
    """
    entries = {str(e).lower() for e in index_entries}
    t = str(target).lower()
    if t in entries:
        return {"discoverable": True, "entry": t,
                "reason": "target is named in the index; discoverable"}
    return {"discoverable": False, "entry": "",
            "reason": "target is not named in the index; the topic is effectively lost until the index is updated"}


def priority_kind(text):
    """Classify an acceptance criterion's priority.

    Mirrors Letta's priority model: Required, Important, or Optional.

    Args:
        text: the criterion text or its priority statement.

    Returns:
        ``"Required"``, ``"Important"``, or ``"Optional"``.
    """
    t = str(text).lower()
    if any(k in t for k in ("optional", "nice to have", "nice-to-have", "can skip", "if time")):
        return "Optional"
    if any(k in t for k in ("required", "must", "blocking", "critical", "mandatory")):
        return "Required"
    if any(k in t for k in ("important", "should", "recommended")):
        return "Important"
    return "Required"


def core_memory_role_decision(core: bool) -> Dict[str, object]:
    """Decide the Letta core-memory-role decision.

    Mirrors Letta's memory model: core memory is the agent's core
    program, compiled into the system prompt on every call.

    Args:
        core: whether the content is core memory.

    Returns:
        A dict: ``{"core", "reason"}``.
    """
    if core:
        return {"core": True,
                "reason": "core memory; it compiles into the system prompt on every call"}
    return {"core": False,
            "reason": "not core memory; it is deferred and loaded only when read"}


def memory_block_order_decision(ordered: bool) -> Dict[str, object]:
    """Decide the Letta memory-block-order decision.

    Mirrors Letta's core-memory compilation: each root file except
    MEMORY.md becomes a block named after the file, in alphabetical
    order, followed by the root MEMORY.md.

    Args:
        ordered: whether root blocks are ordered alphabetically.

    Returns:
        A dict: ``{"ordered", "reason"}``.
    """
    if ordered:
        return {"ordered": True,
                "reason": "root blocks ordered alphabetically then MEMORY.md; the prompt is deterministic"}
    return {"ordered": False,
            "reason": "root blocks not ordered; the compiled prompt order is unspecified"}


def deferred_memory_decision(deferred: bool) -> Dict[str, object]:
    """Decide the Letta deferred-memory decision.

    Mirrors Letta's progressive disclosure: nested Markdown is deferred
    until something reads it, with each directory's MEMORY.md describing
    its immediate children.

    Args:
        deferred: whether memory is deferred behind progressive disclosure.

    Returns:
        A dict: ``{"deferred", "reason"}``.
    """
    if deferred:
        return {"deferred": True,
                "reason": "memory deferred; nested Markdown loads only when read"}
    return {"deferred": False,
            "reason": "memory not deferred; all content loads eagerly"}


def memory_file_limit_decision(limit) -> Dict[str, object]:
    """Decide the Letta memory-file-limit decision.

    Mirrors Letta's MemoryConstraintsConfig: ``maxFileCharacters``
    bounds the character size of an individual memory file.

    Args:
        limit: the per-file character limit, or None.

    Returns:
        A dict: ``{"limit", "reason"}``.
    """
    if limit is None:
        return {"limit": None,
                "reason": "no per-file limit; memory files may grow unbounded"}
    return {"limit": limit,
            "reason": f"per-file limit {limit!r}; memory files are bounded in size"}


def core_memory_limit_decision(limit) -> Dict[str, object]:
    """Decide the Letta core-memory-limit decision.

    Mirrors Letta's MemoryConstraintsConfig: ``maxCoreMemoryCharacters``
    bounds the total size of core memory.

    Args:
        limit: the core-memory character limit, or None.

    Returns:
        A dict: ``{"limit", "reason"}``.
    """
    if limit is None:
        return {"limit": None,
                "reason": "no core-memory limit; core memory may grow unbounded"}
    return {"limit": limit,
            "reason": f"core-memory limit {limit!r}; the compiled prompt is bounded in size"}


def duplicate_context_decision(duplicated: bool) -> Dict[str, object]:
    """Decide the Letta duplicate-context decision.

    Mirrors Letta's memory guidance: do not duplicate context you can
    point to (AGENTS.md, CLAUDE.md, README belong to the environment).

    Args:
        duplicated: whether context is duplicated across memory files.

    Returns:
        A dict: ``{"duplicated", "reason"}``.
    """
    if duplicated:
        return {"duplicated": True,
                "reason": "context duplicated; the same fact is stored in more than one place"}
    return {"duplicated": False,
            "reason": "context not duplicated; each fact is linked to its owner"}


def memory_identity_decision(identity: bool) -> Dict[str, object]:
    """Decide the Letta memory-identity decision.

    Mirrors Letta's memory guidance: build identity and continuity that
    survives a model swap, recording values, perspective, and traits.

    Args:
        identity: whether identity and continuity are maintained.

    Returns:
        A dict: ``{"identity", "reason"}``.
    """
    if identity:
        return {"identity": True,
                "reason": "identity and continuity maintained; the self survives a model swap"}
    return {"identity": False,
            "reason": "identity not maintained; the self does not survive a model swap"}


def generalize_decision(generalized: bool) -> Dict[str, object]:
    """Decide the Letta generalize-memory decision.

    Mirrors Letta's memory guidance: generalize, don't memorize — store
    the pattern, not the episode, with a concrete command or failure.

    Args:
        generalized: whether memory generalizes rather than memorizes.

    Returns:
        A dict: ``{"generalized", "reason"}``.
    """
    if generalized:
        return {"generalized": True,
                "reason": "memory generalized; patterns are stored, not episode details"}
    return {"generalized": False,
            "reason": "memory memorized; episode details are stored instead of patterns"}


def memory_frontmatter_decision(has_frontmatter: bool) -> Dict[str, object]:
    """Decide the Letta memory-frontmatter decision.

    Mirrors Letta's memory rules: no MEMORY.md may have YAML
    frontmatter.

    Args:
        has_frontmatter: whether a MEMORY.md has YAML frontmatter.

    Returns:
        A dict: ``{"frontmatter", "reason"}``.
    """
    if has_frontmatter:
        return {"frontmatter": True,
                "reason": "MEMORY.md has YAML frontmatter; this violates the memory rule"}
    return {"frontmatter": False,
            "reason": "MEMORY.md has no frontmatter; this follows the memory rule"}


def deferred_knowledge_decision(knowledge: bool) -> Dict[str, object]:
    """Decide the Letta deferred-knowledge decision.

    Mirrors Letta's deferred memory: it stores accumulated knowledge,
    analysis, and observations made over time, for when a subject
    comes up.

    Args:
        knowledge: whether deferred memory stores derived knowledge.

    Returns:
        A dict: ``{"knowledge", "reason"}``.
    """
    if knowledge:
        return {"knowledge": True,
                "reason": "deferred memory stores derived knowledge; it is loaded when relevant"}
    return {"knowledge": False,
            "reason": "deferred memory stores no derived knowledge; it is empty"}


def shared_memory_decision(shared: bool) -> Dict[str, object]:
    """Decide the Letta shared-memory decision.

    Mirrors Letta's shared memory: a git-tracked repository hosted on
    Letta Cloud, attached to one or more agents and projected into
    their filesystems.

    Args:
        shared: whether shared memory is attached.

    Returns:
        A dict: ``{"shared", "reason"}``.
    """
    if shared:
        return {"shared": True,
                "reason": "shared memory attached; a git repo is projected into the agent's filesystem"}
    return {"shared": False,
            "reason": "no shared memory; the agent uses only its own MemFS"}


def commit_message_decision(committed: bool) -> Dict[str, object]:
    """Decide the Letta commit-message decision.

    Mirrors Letta's memory guidance: justifications, reasons, and
    sources for memory updates belong in the commit message, not the
    memory file itself.

    Args:
        committed: whether memory changes are committed with a message.

    Returns:
        A dict: ``{"committed", "reason"}``.
    """
    if committed:
        return {"committed": True,
                "reason": "memory changes committed with a message; reasons and sources are recorded"}
    return {"committed": False,
            "reason": "memory changes not committed; reasons and sources are not recorded"}


def memory_constraint_decision(constraint: str) -> Dict[str, object]:
    """Decide the memory_constraint_decision decision.

Mirrors Letta's memory constraints: file and core memory limits are
enforced.

    Args:
        constraint: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "file_limit": "memory file limit enforced",
        "core_limit": "core memory block limit enforced",
    }
    key = constraint.strip().lower()
    return {"constraint": key,
            "reason": choices.get(key, "unrecognised memory constraint; no limit applied")}



def memfs_layout_decision(layout: str) -> Dict[str, object]:
    """Decide the memfs_layout_decision decision.

Mirrors Letta's memfs architecture: memory is laid out across core and
deferred stores.

    Args:
        layout: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "core": "core memory layout for always-on facts",
        "deferred": "deferred memory layout for progressive disclosure",
    }
    key = layout.strip().lower()
    return {"layout": key,
            "reason": choices.get(key, "unrecognised memfs layout; core default")}



def init_flow_decision(flow: str) -> Dict[str, object]:
    """Decide the init_flow_decision decision.

Mirrors Letta's memory initialization: inspect, cohort and curate the
approved history.

    Args:
        flow: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "inspect": "inspect existing memory and session data",
        "cohort": "export and cohort the approved history",
        "curate": "curate the results into memory",
    }
    key = flow.strip().lower()
    return {"flow": key,
            "reason": choices.get(key, "unrecognised init step; inspect first")}



def core_memory_shrink_decision(shrunk: bool) -> Dict[str, object]:
    """Decide the core_memory_shrink_decision decision.

Mirrors Letta's core-memory maintenance: core memory is shrunk before
it is grown.

    Args:
        shrunk: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if shrunk:
        return {"shrunk": True,
                "reason": "core memory shrunk before it is grown"}
    return {"shrunk": False,
            "reason": "core memory grown without shrinking first"}



def deferred_index_decision(indexed: bool) -> Dict[str, object]:
    """Decide the deferred_index_decision decision.

Mirrors Letta's deferred-memory maintenance: deferred memory writes
its indexes.

    Args:
        indexed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if indexed:
        return {"indexed": True,
                "reason": "deferred memory writes its indexes"}
    return {"indexed": False,
            "reason": "deferred memory indexes not written"}



def shared_repo_decision(managed: bool) -> Dict[str, object]:
    """Decide the shared_repo_decision decision.

Mirrors Letta's shared memory: repositories are created, attached and
detached.

    Args:
        managed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if managed:
        return {"managed": True,
                "reason": "shared repositories created, attached and detached"}
    return {"managed": False,
            "reason": "shared repositories not managed"}



@dataclass(frozen=True)
class LettaReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_letta_code(text: str) -> LettaReview:
    """Produce a deterministic review of a Letta memory concern."""
    return LettaReview(
        area=classify_pattern_area(text),
        anti_patterns=tuple(detect_anti_pattern(text)),
        idiom=select_idiom(classify_pattern_area(text)),
    )


def format_review(review: LettaReview) -> str:
    """Render a Letta review as a human-readable string."""
    lines = [
        "Letta Review",
        f"  area: {review.area}",
        f"  idiom: {review.idiom}",
    ]
    if review.anti_patterns:
        lines.append(f"  anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("  anti-patterns: none")
    return "\n".join(lines)
