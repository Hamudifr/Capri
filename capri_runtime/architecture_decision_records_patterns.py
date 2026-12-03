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
]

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
