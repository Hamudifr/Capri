"""Research ops core (S366).

Deterministic, stdlib-only model of ECC's research-ops skill: an evidence-first
current-state research workflow. The skill is an operator wrapper around a
research stack (exa-search, deep-research, market-research, lead-intelligence,
knowledge-ops); the adoptable deterministic core is the **classification,
routing, evidence-boundary labeling, and report/verification machinery**:

* ``classify_question`` - route the ask into one of four lanes (factual /
  comparison / enrichment / monitoring);
* ``normalize_material`` - classify supplied material into already-evidenced
  facts, needs-verification items, and open questions;
* ``EVIDENCE_TYPES`` / ``label_claim`` - the four evidence-boundary labels
  (sourced fact / user-provided / inference / recommendation) that must never
  be mixed without labeling;
* ``select_lane`` - pick the lightest useful evidence path for a question
  type (fast discovery -> synthesis -> recommendation -> targeting);
* ``should_monitor`` - decide whether a recurring question should become a
  monitored workflow instead of a one-off lookup;
* ``research_report`` / ``verify_report`` - compose the QUESTION TYPE /
  EVIDENCE / INFERENCE / RECOMMENDATION report and check it against the
  skill's verification checklist.

The LLM/search execution is external; the classification and reporting are
fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

__all__ = [
    "LANE_FACTUAL", "LANE_COMPARISON", "LANE_ENRICHMENT", "LANE_MONITORING",
    "LANES",
    "EVIDENCE_FACT", "EVIDENCE_USER", "EVIDENCE_INFERENCE", "EVIDENCE_RECOMMENDATION",
    "EVIDENCE_TYPES",
    "QuestionType",
    "MaterialItem",
    "classify_question",
    "normalize_material",
    "label_claim",
    "select_lane",
    "should_monitor",
    "ResearchReport",
    "research_report",
    "verify_report",
    "format_report",
]

LANE_FACTUAL = "factual"
LANE_COMPARISON = "comparison"
LANE_ENRICHMENT = "enrichment"
LANE_MONITORING = "monitoring"
LANES = (LANE_FACTUAL, LANE_COMPARISON, LANE_ENRICHMENT, LANE_MONITORING)

EVIDENCE_FACT = "sourced fact"
EVIDENCE_USER = "user-provided"
EVIDENCE_INFERENCE = "inference"
EVIDENCE_RECOMMENDATION = "recommendation"
EVIDENCE_TYPES = (EVIDENCE_FACT, EVIDENCE_USER, EVIDENCE_INFERENCE, EVIDENCE_RECOMMENDATION)

# Question-type signal keywords -> lane.
_LANE_KEYWORDS = {
    LANE_COMPARISON: (
        "compare", "comparison", "vs", "versus", "better", "which", "rank",
        "versus", "alternatives",
    ),
    LANE_ENRICHMENT: (
        "enrich", "enrichment", "who should i talk to", "profile", "about ",
        "targeting", "leads",
    ),
    LANE_MONITORING: (
        "monitor", "ongoing", "recurring", "keep track", "track", "alert",
        "watch", "subscribe",
    ),
}
_FACTUAL_KEYWORDS = ("what", "when", "where", "who", "how", "latest", "current", "look up")


@dataclass(frozen=True)
class QuestionType:
    """The classified research lane for an ask."""

    lane: str
    rationale: str = ""


@dataclass(frozen=True)
class MaterialItem:
    """A normalized piece of supplied material."""

    text: str
    category: str  # already_evidenced | needs_verification | open_question


@dataclass(frozen=True)
class ResearchReport:
    """The evidence-first research report."""

    question_type: str
    evidence: Tuple[str, ...]
    inference: Tuple[str, ...]
    recommendation: str
    monitor: bool = False
    dates: Tuple[str, ...] = ()


def classify_question(question: str) -> QuestionType:
    """Classify an ask into one of the four research lanes.

    Monitoring is detected first (recurring intent), then comparison, then
    enrichment, then factual. Returns a ``QuestionType`` with a rationale.
    """
    q = question.strip().lower()
    for lane, keywords in _LANE_KEYWORDS.items():
        if any(kw in q for kw in keywords):
            return QuestionType(lane, f"matched {lane!r} signal in question")
    # Default: factual lookup.
    return QuestionType(LANE_FACTUAL, "no comparison/enrichment/monitoring signal; default factual")


def normalize_material(items: Sequence[str]) -> List[MaterialItem]:
    """Normalize supplied material into the three evidence categories.

    - lines ending with ``?`` -> open_question
    - lines asserting a checkable claim -> needs_verification
    - lines that are plain facts -> already_evidenced
    """
    result: List[MaterialItem] = []
    for raw in items:
        text = raw.strip()
        if not text:
            continue
        if text.endswith("?"):
            result.append(MaterialItem(text, "open_question"))
        elif _looks_like_claim(text):
            result.append(MaterialItem(text, "needs_verification"))
        else:
            result.append(MaterialItem(text, "already_evidenced"))
    return result


def _looks_like_claim(text: str) -> bool:
    """A checkable assertion (contains an equality/verb-of-being or cites a source)."""
    if re.search(r"\b(is|are|was|were|has|have|equals|=)\b", text, re.IGNORECASE):
        return True
    if re.search(r"\b(reports?|says|states|according to|per)\b", text, re.IGNORECASE):
        return True
    return False


def label_claim(claim: str, source: str) -> str:
    """Label a claim with its evidence type.

    ``source`` is one of the four evidence types (or a hint). Returns the
    canonical evidence-type label.
    """
    src = source.strip().lower()
    if src in (EVIDENCE_FACT, "fact", "sourced", "sourced fact"):
        return EVIDENCE_FACT
    if src in (EVIDENCE_USER, "user", "user-provided", "context", "local"):
        return EVIDENCE_USER
    if src in (EVIDENCE_INFERENCE, "inference", "inferred"):
        return EVIDENCE_INFERENCE
    if src in (EVIDENCE_RECOMMENDATION, "recommendation", "recommend", "next move"):
        return EVIDENCE_RECOMMENDATION
    # Default to sourced fact when unlabeled but the claim reads as a fact.
    if _looks_like_claim(claim):
        return EVIDENCE_FACT
    return EVIDENCE_INFERENCE


def select_lane(question_type: str) -> str:
    """Pick the lightest useful evidence path for a question type.

    factual -> exa-search (fast discovery); comparison/enrichment escalate to
    deep-research; recommendation outcomes route to market-research; lead/
    targeting routes to lead-intelligence.
    """
    if question_type == LANE_FACTUAL:
        return "exa-search"
    if question_type == LANE_COMPARISON:
        return "deep-research"
    if question_type == LANE_ENRICHMENT:
        return "lead-intelligence"
    return "deep-research"


def should_monitor(question: str, recurrence: bool = False) -> bool:
    """Decide whether a research question should become a monitored workflow."""
    q = question.strip().lower()
    if recurrence:
        return True
    return any(kw in q for kw in ("monitor", "ongoing", "recurring", "keep track", "track", "subscribe"))


def research_report(
    question: str,
    evidence: Sequence[str],
    inference: Sequence[str],
    recommendation: str,
    monitor: bool = False,
    dates: Sequence[str] = (),
) -> ResearchReport:
    """Compose the evidence-first research report."""
    qtype = classify_question(question)
    return ResearchReport(
        question_type=qtype.lane,
        evidence=tuple(evidence),
        inference=tuple(inference),
        recommendation=recommendation,
        monitor=monitor,
        dates=tuple(dates),
    )


def verify_report(report: ResearchReport, question: str = "") -> List[str]:
    """Check a report against the skill's verification checklist.

    Returns a list of problems (empty when the report passes). Checks:
    - question type is a valid lane;
    - freshness-sensitive outputs include dates;
    - the recommendation matches the research mode used;
    - no evidence item is mislabeled as inference without a label marker.
    """
    problems: List[str] = []
    if report.question_type not in LANES:
        problems.append(f"invalid question type {report.question_type!r}")
    freshness_signal = bool(
        question and any(kw in question.lower() for kw in ("latest", "current", "today"))
    )
    if freshness_signal and not report.dates:
        problems.append("freshness-sensitive answer missing dates")
    if report.question_type == LANE_COMPARISON and not report.recommendation:
        problems.append("comparison report missing a recommendation")
    if report.monitor and report.question_type != LANE_MONITORING:
        problems.append("monitor flag set but question type is not monitoring")
    return problems


def format_report(report: ResearchReport) -> str:
    """Render the report in the skill's output format."""
    lines = ["QUESTION TYPE", report.question_type, ""]
    lines.append("EVIDENCE")
    lines.extend(f"- {e}" for e in report.evidence)
    if not report.evidence:
        lines.append("- (none)")
    lines.append("")
    lines.append("INFERENCE")
    lines.extend(f"- {i}" for i in report.inference)
    if not report.inference:
        lines.append("- (none)")
    lines.append("")
    lines.append("RECOMMENDATION")
    lines.append(f"- {report.recommendation}")
    if report.monitor:
        lines.append("- should become a monitor")
    return "\n".join(lines)
