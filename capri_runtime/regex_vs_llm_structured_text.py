"""Regex vs LLM structured-text parsing core (S355).

Deterministic, offline, stdlib-only model of ECC's regex-vs-llm-structured-text
skill: a decision framework for parsing structured text (quizzes, forms,
invoices, receipts, tables) with a hybrid regex-first pipeline - regex
extraction handles the majority cheaply and deterministically, a confidence
scorer flags low-confidence items, and an LLM validator fixes only the edge
cases.

The buildable core is the **parsing and scoring machinery**, not the LLM call:

* ``parse_structured_text`` extracts quiz-style items (id, text, choices,
  answer) with a compiled regex;
* ``score_confidence`` scores an item's extraction confidence and flags issues
  (few choices, missing answer, short text);
* ``identify_low_confidence`` returns the items below a threshold;
* ``choose_approach`` applies the decision framework (regex-first when the
  format is consistent/repeating and >90% follows a pattern, else LLM direct);
* ``clean_text`` removes noise (page numbers, markers);
* ``process_document`` runs the hybrid pipeline (regex -> confidence check ->
  LLM validator for edge cases), with the LLM validator an injectable callable
  so the pipeline is deterministic and testable without a client.

Parsed items are frozen - cleaning and validation return new instances, never
mutate the originals.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

__all__ = [
    "ParsedItem",
    "ConfidenceFlag",
    "parse_structured_text",
    "score_confidence",
    "identify_low_confidence",
    "choose_approach",
    "clean_text",
    "process_document",
    "pipeline_metrics",
]

# The quiz-item regex from the skill: id, text, choices, answer.
_ITEM_RE = re.compile(
    r"(?P<id>\d+)\.\s*(?P<text>.+?)\n"
    r"(?P<choices>(?:[A-D]\..+?\n)+)"
    r"Answer:\s*(?P<answer>[A-D])",
    re.MULTILINE | re.DOTALL,
)
_CHOICE_RE = re.compile(r"[A-D]\.\s*(.+)")

# Noise patterns removed by the text cleaner.
_PAGE_NUMBER_RE = re.compile(r"^\s*(?:page\s+)?\d+\s*$", re.IGNORECASE)


@dataclass(frozen=True)
class ParsedItem:
    """One extracted structured-text item (frozen - never mutated)."""

    id: str
    text: str
    choices: Tuple[str, ...]
    answer: str
    confidence: float = 1.0


@dataclass(frozen=True)
class ConfidenceFlag:
    """A confidence score and the reasons that lowered it."""

    item_id: str
    score: float
    reasons: Tuple[str, ...]


def parse_structured_text(content: str) -> List[ParsedItem]:
    """Parse structured (quiz-style) text using regex extraction."""
    items: List[ParsedItem] = []
    for match in _ITEM_RE.finditer(content):
        choices = tuple(
            c.strip() for c in _CHOICE_RE.findall(match.group("choices"))
        )
        items.append(
            ParsedItem(
                id=match.group("id"),
                text=match.group("text").strip(),
                choices=choices,
                answer=match.group("answer"),
            )
        )
    return items


def score_confidence(item: ParsedItem) -> ConfidenceFlag:
    """Score extraction confidence and flag issues.

    Starts at 1.0 and subtracts: 0.3 for fewer than 3 choices, 0.5 for a
    missing answer, and 0.2 for text shorter than 10 characters. The score is
    clamped to 0.0.
    """
    reasons: List[str] = []
    score = 1.0

    if len(item.choices) < 3:
        reasons.append("few_choices")
        score -= 0.3

    if not item.answer:
        reasons.append("missing_answer")
        score -= 0.5

    if len(item.text) < 10:
        reasons.append("short_text")
        score -= 0.2

    return ConfidenceFlag(
        item_id=item.id,
        score=max(0.0, score),
        reasons=tuple(reasons),
    )


def identify_low_confidence(
    items: List[ParsedItem], threshold: float = 0.95
) -> List[ConfidenceFlag]:
    """Return the confidence flags for items below the threshold."""
    flags = [score_confidence(item) for item in items]
    return [f for f in flags if f.score < threshold]


def choose_approach(consistent: bool, repeating: bool,
                    pattern_fraction: float) -> str:
    """Apply the regex-vs-LLM decision framework.

    Start with regex when the format is consistent and repeating and more than
    90% of the text follows a pattern; otherwise use the LLM directly.
    """
    if consistent and repeating and pattern_fraction > 0.90:
        return "regex_first"
    return "llm_direct"


def clean_text(content: str) -> str:
    """Remove noise (page numbers, standalone markers) from the text."""
    kept: List[str] = []
    for line in content.splitlines():
        if _PAGE_NUMBER_RE.match(line):
            continue
        kept.append(line)
    return "\n".join(kept)


def process_document(
    content: str,
    llm_validator: Optional[Callable[[ParsedItem, str], ParsedItem]] = None,
    confidence_threshold: float = 0.95,
) -> List[ParsedItem]:
    """Run the hybrid pipeline: regex -> confidence check -> LLM edge cases.

    Extracts with regex, flags low-confidence items, and - only when an LLM
    validator is supplied and there are flagged items - validates just those
    items. Without a validator (or with none flagged) the regex results are
    returned unchanged.
    """
    items = parse_structured_text(content)
    low_confidence = identify_low_confidence(items, confidence_threshold)

    if not low_confidence or llm_validator is None:
        return items

    low_ids = {f.item_id for f in low_confidence}
    result: List[ParsedItem] = []
    for item in items:
        if item.id in low_ids:
            result.append(llm_validator(item, content))
        else:
            result.append(item)
    return result


def pipeline_metrics(items: List[ParsedItem],
                     low_confidence: List[ConfidenceFlag]) -> dict:
    """Compute pipeline health metrics from the parsed items and flags."""
    total = len(items)
    low_count = len(low_confidence)
    regex_success = (total - low_count) / total if total else 1.0
    return {
        "total_items": total,
        "regex_success_rate": regex_success,
        "low_confidence_count": low_count,
        "llm_calls": low_count,
    }
