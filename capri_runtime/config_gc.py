"""Config GC permission-redundancy detector - the redundancy scan, made deterministic.

ECC's ``config-gc`` skill is garbage collection for a configuration setup: it
periodically scans accumulation channels (skills, memory, hooks, permissions,
MCP servers, caches) for redundant, stale, orphaned, or low-value items and
walks the user through a confirm-each-deletion cleanup. Its buildable core is
the **redundancy detection** for the highest-value channel, permissions:
**duplicate** allow-entries, and **specific grants shadowed by a wildcard**
(e.g. ``Bash(git push)`` is redundant when ``Bash(*)`` is already allowed).
Candidates are ranked by confidence (redundant = high) and capped.

This module turns that scan into a deterministic, count-backed detector.
`parse_grant` splits a ``Tool(spec)`` permission entry into its tool and spec.
`scan_permissions` takes a list of allow-entries and classifies them into
**duplicates** (exact repeats), **shadowed** (a specific grant already covered
by a wildcard grant of the same tool), and **clean** (unique and not
shadowed), producing a ranked list of GC candidates with their evidence and a
confidence. A redundant grant is a candidate for removal; a clean grant is
kept.

The point is that "which permission entries are redundant?" becomes a
checkable, deterministic answer - duplicates and wildcard-shadowed grants are
surfaced with their evidence rather than left for a manual review. Deterministic,
offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class ConfigGCError(ValueError):
    """Config-GC input violates the bounded contract."""


@dataclass(frozen=True, slots=True)
class Grant:
    """A parsed permission grant: a tool and its spec."""

    tool: str
    spec: str
    raw: str

    def __post_init__(self) -> None:
        if type(self.tool) is not str or not self.tool.strip() or len(self.tool) > 64:
            raise ConfigGCError("tool is invalid")
        if type(self.spec) is not str or len(self.spec) > 512:
            raise ConfigGCError("spec is invalid")
        if type(self.raw) is not str or len(self.raw) > 1024:
            raise ConfigGCError("raw is invalid")


@dataclass(frozen=True, slots=True)
class GcCandidate:
    """One redundant permission entry, with its evidence and confidence."""

    grant: str
    signal: str
    confidence: str
    evidence: str

    def __post_init__(self) -> None:
        if type(self.grant) is not str or not self.grant.strip():
            raise ConfigGCError("grant is invalid")
        if self.signal not in ("duplicate", "shadowed"):
            raise ConfigGCError("signal must be 'duplicate' or 'shadowed'")
        if self.confidence not in ("high", "medium"):
            raise ConfigGCError("confidence must be 'high' or 'medium'")
        if type(self.evidence) is not str or len(self.evidence) > 512:
            raise ConfigGCError("evidence is invalid")


@dataclass(frozen=True, slots=True)
class PermissionScan:
    """The redundancy verdict over a set of permission allow-entries."""

    total: int
    duplicates: tuple
    shadowed: tuple
    clean: tuple
    candidates: tuple

    def __post_init__(self) -> None:
        for name in ("duplicates", "shadowed", "clean"):
            value = getattr(self, name)
            if type(value) is not tuple or any(type(v) is not str for v in value):
                raise ConfigGCError(f"{name} must be a tuple of str")
        if type(self.candidates) is not tuple or any(
                type(c) is not GcCandidate for c in self.candidates):
            raise ConfigGCError("candidates must be a tuple of GcCandidate")
        if isinstance(self.total, bool) or not isinstance(self.total, int):
            raise ConfigGCError("total must be an integer")


def parse_grant(entry: str):
    """Parse a ``Tool(spec)`` permission entry into a :class:`Grant`.

    Returns ``None`` for entries not in the ``Tool(spec)`` form (which are
    treated as non-shadowable and left alone).
    """
    if type(entry) is not str or not entry.strip():
        raise ConfigGCError("entry must be a non-empty string")
    if contains_surrogate(entry):
        raise ConfigGCError("entry contains invalid Unicode")
    start = entry.find("(")
    end = entry.rfind(")")
    if start <= 0 or end <= start or not entry.endswith(")"):
        return None
    tool = entry[:start]
    spec = entry[start + 1:end]
    return Grant(tool, spec, entry)


def scan_permissions(entries) -> PermissionScan:
    """Scan allow-entries for duplicates and wildcard-shadowed grants.

    A grant is **duplicate** if the exact entry appears more than once. A
    grant is **shadowed** if the same tool has a wildcard (``*``) grant, so a
    specific grant for that tool is redundant. Duplicates and shadowed grants
    become high-confidence GC candidates; the rest are clean.
    """
    if type(entries) is not tuple or any(type(e) is not str for e in entries):
        raise ConfigGCError("entries must be a tuple of str")

    counts: dict = {}
    for entry in entries:
        counts[entry] = counts.get(entry, 0) + 1
    duplicates = tuple(sorted(entry for entry, n in counts.items() if n > 1))

    parsed = [parse_grant(e) for e in entries]
    wildcard_tools = {g.tool for g in parsed
                      if g is not None and g.spec == "*"}
    shadowed = tuple(sorted({
        g.raw for g in parsed
        if g is not None and g.spec != "*" and g.tool in wildcard_tools}))

    candidates = tuple(
        GcCandidate(dup, "duplicate", "high",
                    f"appears {counts[dup]} times")
        for dup in duplicates)
    candidates += tuple(
        GcCandidate(sh, "shadowed", "high",
                    f"covered by a wildcard grant")
        for sh in shadowed)
    # Rank: duplicates first, then shadowed, both already sorted.
    candidates = tuple(sorted(candidates, key=lambda c: (c.signal, c.grant)))

    redundant = set(duplicates) | set(shadowed)
    clean = tuple(sorted(e for e in entries if e not in redundant))

    return PermissionScan(len(entries), duplicates, shadowed, clean, candidates)
