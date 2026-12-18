"""Architecture Decision Records patterns core (S659).

Deterministic, stdlib-only model of ECC's `architecture-decision-records` skill: short, human-readable decision records that capture context, the decision, alternatives, and consequences with an indexed, dated lifecycle The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (trivial_adr, no_alternatives, backfill_unmarked, stale_superseded, write_without_approval, essay_adr);
* ``ArchitectureDecisionRecordsReview`` / ``review_architecture_decision_records_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_TRIGGER", "AREA_CONTEXT", "AREA_ALTS", "AREA_NUMBER", "AREA_INDEX", "AREA_LIFECYCLE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ArchitectureDecisionRecordsReview", "review_architecture_decision_records_code", "format_review",
"adr_trigger_decision", ]

AREA_TRIGGER = "when_to_record"
AREA_CONTEXT = "context_and_decision"
AREA_ALTS = "alternatives"
AREA_NUMBER = "numbering"
AREA_INDEX = "index_update"
AREA_LIFECYCLE = "lifecycle"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TRIGGER: 'When to record: decide if a decision is architectural enough to warrant an ADR',
    AREA_CONTEXT: 'Context and decision: state the problem and the chosen decision briefly',
    AREA_ALTS: 'Alternatives: list the options considered and why they were rejected',
    AREA_NUMBER: 'Numbering: assign the next ADR number from existing files',
    AREA_INDEX: 'Index update: keep the ADR index in sync after writing',
    AREA_LIFECYCLE: 'Lifecycle: supersede, link, and date-stamp ADRs over time',
}

IDIOMS: Dict[str, str] = {
    AREA_TRIGGER: 'Record an ADR only for architectural decisions',
    AREA_CONTEXT: 'State the context and decision in a few lines',
    AREA_ALTS: 'Always list the alternatives considered',
    AREA_NUMBER: 'Number from the existing ADR set, never from memory',
    AREA_INDEX: 'Update the index immediately after writing',
    AREA_LIFECYCLE: 'Supersede with a link, never rewrite history silently',
}

ANTI_PATTERNS: Dict[str, str] = {
    'trivial_adr': 'Record an ADR for a trivial formatting decision',
    'no_alternatives': 'Record an ADR without listing alternatives',
    'backfill_unmarked': 'Backfill a past decision without marking the original date',
    'stale_superseded': 'Leave a superseded ADR without linking its replacement',
    'write_without_approval': 'Write the ADR file before user approval',
    'essay_adr': 'Write an ADR as a long essay instead of a short document',
}

def _check_trivial_adr(code: str) -> bool:
    if not re.search(r"an\ adr\ is\ recorded\ for\ a\ trivial\ formatting\ decision", code, re.IGNORECASE):
        return False
    return not re.search(r"\badrs\ reserved\ for\ architectural\ decisions\b", code, re.IGNORECASE)

def _check_no_alternatives(code: str) -> bool:
    if not re.search(r"an\ adr\ recorded\ without\ listing\ alternatives", code, re.IGNORECASE):
        return False
    return not re.search(r"\badrs\ always\ list\ the\ alternatives\ considered\b", code, re.IGNORECASE)

def _check_backfill_unmarked(code: str) -> bool:
    if not re.search(r"a\ past\ decision\ backfilled\ without\ marking\ the\ original\ date", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbackfilled\ decisions\ marked\ with\ their\ original\ date\b", code, re.IGNORECASE)

def _check_stale_superseded(code: str) -> bool:
    if not re.search(r"a\ superseded\ adr\ left\ without\ linking\ its\ replacement", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsuperseded\ adr\ links\ to\ its\ replacement\b", code, re.IGNORECASE)

def _check_write_without_approval(code: str) -> bool:
    if not re.search(r"the\ adr\ file\ written\ before\ user\ approval", code, re.IGNORECASE):
        return False
    return not re.search(r"\badr\ drafted\ and\ approved\ before\ writing\b", code, re.IGNORECASE)

def _check_essay_adr(code: str) -> bool:
    if not re.search(r"an\ adr\ written\ as\ a\ long\ essay", code, re.IGNORECASE):
        return False
    return not re.search(r"\badrs\ kept\ short\ and\ readable\ in\ two\ minutes\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'trivial_adr': _check_trivial_adr,
    'no_alternatives': _check_no_alternatives,
    'backfill_unmarked': _check_backfill_unmarked,
    'stale_superseded': _check_stale_superseded,
    'write_without_approval': _check_write_without_approval,
    'essay_adr': _check_essay_adr
}

_CLASSIFY_SIGNALS = {
    AREA_TRIGGER: ['architectural enough', 'decide whether'],
    AREA_CONTEXT: ['context and the chosen', 'state the context'],
    AREA_ALTS: ['options considered', 'why rejected', 'list the options'],
    AREA_NUMBER: ['next number', 'existing adr set'],
    AREA_INDEX: ['sync the index', 'update the index'],
    AREA_LIFECYCLE: ['supersede an old', 'links to its replacement'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_TRIGGER, AREA_CONTEXT, AREA_ALTS, AREA_NUMBER, AREA_INDEX, AREA_LIFECYCLE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_TRIGGER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TRIGGER])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def adr_trigger_decision(architectural: bool) -> Dict[str, object]:
    """Decide the adr trigger decision.

    Mirrors the when-to-record idiom: record an ADR only for
    architectural decisions.

    Args:
        architectural: whether the decision is architectural.

    Returns:
        ``{"record": bool, "reason": str}``.
    """
    if architectural:
        return {"record": True, "reason": "architectural decision; record an ADR"}
    return {"record": False, "reason": "trivial decision; ADRs are reserved for architectural decisions"}


def adr_context_decision(stated: bool) -> Dict[str, object]:
    """Decide the adr context decision.

    Mirrors the context area: state the problem and the chosen decision
    briefly.

    Args:
        stated: whether the context and decision are stated.

    Returns:
        ``{"stated": bool, "reason": str}``.
    """
    if stated:
        return {"stated": True, "reason": "context and chosen decision stated in a few lines"}
    return {"stated": False, "reason": "context and decision not stated; state them briefly"}


def adr_alternatives_decision(listed: bool) -> Dict[str, object]:
    """Decide the adr alternatives decision (anti-pattern no_alternatives).

    Args:
        listed: whether the alternatives considered are listed.

    Returns:
        ``{"listed": bool, "reason": str}``.
    """
    if listed:
        return {"listed": True, "reason": "alternatives considered are listed with why they were rejected"}
    return {"listed": False, "reason": "ADR recorded without alternatives; always list the options considered"}


def adr_numbering_decision(from_set: bool) -> Dict[str, object]:
    """Decide the adr numbering decision.

    Mirrors the numbering idiom: number from the existing ADR set, never
    from memory.

    Args:
        from_set: whether the number is assigned from the existing set.

    Returns:
        ``{"from_set": bool, "reason": str}``.
    """
    if from_set:
        return {"from_set": True, "reason": "ADR number assigned from the existing set"}
    return {"from_set": False, "reason": "ADR numbered from memory; number from the existing set"}


def adr_index_decision(synced: bool) -> Dict[str, object]:
    """Decide the adr index decision.

    Mirrors the index idiom: update the index immediately after writing.

    Args:
        synced: whether the index is kept in sync.

    Returns:
        ``{"synced": bool, "reason": str}``.
    """
    if synced:
        return {"synced": True, "reason": "ADR index updated immediately after writing"}
    return {"synced": False, "reason": "ADR index out of sync; update it after writing"}


def adr_lifecycle_decision(superseded: bool) -> Dict[str, object]:
    """Decide the adr lifecycle decision.

    Mirrors the lifecycle idiom: supersede with a link, never rewrite
    history silently.

    Args:
        superseded: whether superseded ADRs link to their replacement.

    Returns:
        ``{"superseded": bool, "reason": str}``.
    """
    if superseded:
        return {"superseded": True, "reason": "superseded ADR links to its replacement; history not rewritten"}
    return {"superseded": False, "reason": "superseded ADR left unlinked; link its replacement"}


def adr_trivial_decision(trivial: bool) -> Dict[str, object]:
    """Decide the adr trivial decision (anti-pattern trivial_adr).

    Args:
        trivial: whether the ADR is for a trivial formatting decision.

    Returns:
        ``{"trivial": bool, "reason": str}``.
    """
    if trivial:
        return {"trivial": True, "reason": "ADR recorded for a trivial formatting decision; skip it"}
    return {"trivial": False, "reason": "ADR is for a non-trivial architectural decision"}


def adr_backfill_decision(marked: bool) -> Dict[str, object]:
    """Decide the adr backfill decision (anti-pattern backfill_unmarked).

    Args:
        marked: whether a backfilled decision is marked with its original date.

    Returns:
        ``{"marked": bool, "reason": str}``.
    """
    if marked:
        return {"marked": True, "reason": "backfilled decision marked with its original date"}
    return {"marked": False, "reason": "backfilled decision unmarked; mark the original date"}


def adr_superseded_link_decision(linked: bool) -> Dict[str, object]:
    """Decide the adr superseded-link decision (anti-pattern stale_superseded).

    Args:
        linked: whether a superseded ADR links to its replacement.

    Returns:
        ``{"linked": bool, "reason": str}``.
    """
    if linked:
        return {"linked": True, "reason": "superseded ADR links to its replacement"}
    return {"linked": False, "reason": "superseded ADR left stale; link its replacement"}


def adr_approval_decision(approved: bool) -> Dict[str, object]:
    """Decide the adr approval decision (anti-pattern write_without_approval).

    Args:
        approved: whether the ADR is drafted and approved before writing.

    Returns:
        ``{"approved": bool, "reason": str}``.
    """
    if approved:
        return {"approved": True, "reason": "ADR drafted and approved before writing the file"}
    return {"approved": False, "reason": "ADR file written before user approval; draft and approve first"}


def adr_length_decision(short: bool) -> Dict[str, object]:
    """Decide the adr length decision (anti-pattern essay_adr).

    Args:
        short: whether the ADR is kept short and readable.

    Returns:
        ``{"short": bool, "reason": str}``.
    """
    if short:
        return {"short": True, "reason": "ADR kept short and readable in two minutes"}
    return {"short": False, "reason": "ADR written as a long essay; keep it a short document"}


def adr_format_decision(structured: bool) -> Dict[str, object]:
    """Decide the adr format decision.

    Mirrors the ADR shape: a structured short document with context,
    decision, alternatives and consequences.

    Args:
        structured: whether the ADR is a structured short document.

    Returns:
        ``{"structured": bool, "reason": str}``.
    """
    if structured:
        return {"structured": True, "reason": "ADR is a structured short document"}
    return {"structured": False, "reason": "ADR is not structured; use the context/decision/alternatives/consequences shape"}


@dataclass(frozen=True)
class ArchitectureDecisionRecordsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_architecture_decision_records_code(code: str) -> ArchitectureDecisionRecordsReview:
    area = classify_pattern_area(code)
    return ArchitectureDecisionRecordsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ArchitectureDecisionRecordsReview) -> str:
    lines = ["# Architecture Decision Records Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
