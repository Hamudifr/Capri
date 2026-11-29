"""Structured knowledge for news- and event-driven stock-movement prediction.

This module codifies the prediction methodology as explicit, reusable
Capri knowledge: the pipeline stages, the event taxonomy, the feature
definitions, the signal rules, the validation discipline, and the honest
caveats. It is the "increase Capri's knowledge" layer — structured so an
agent (or a person) can query, reason about, and apply the method without
re-deriving it from code.

The knowledge is deliberately explicit and conservative. It records what
works, what does not, and where the traps are, so the method is applied
with its limits attached rather than oversold.

Only the Python standard library is used. This is a research/teaching
module under ``research/``, not a production runtime path.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping


# ---------------------------------------------------------------------------
# Knowledge records
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class KnowledgeEntry:
    """One structured piece of Capri knowledge."""

    topic: str
    kind: str  # "principle", "step", "definition", "caveat", "rule"
    statement: str
    detail: str = ""


@dataclass
class KnowledgeBase:
    """A queryable collection of Capri knowledge about prediction."""

    entries: list[KnowledgeEntry] = field(default_factory=list)

    def add(self, entry: KnowledgeEntry) -> None:
        self.entries.append(entry)

    def by_kind(self, kind: str) -> list[KnowledgeEntry]:
        return [e for e in self.entries if e.kind == kind]

    def by_topic(self, topic: str) -> list[KnowledgeEntry]:
        return [e for e in self.entries if e.topic == topic]

    def find(self, query: str) -> list[KnowledgeEntry]:
        needle = query.lower()
        return [
            e for e in self.entries
            if needle in e.topic.lower() or needle in e.statement.lower()
        ]


# ---------------------------------------------------------------------------
# The methodology, as structured knowledge
# ---------------------------------------------------------------------------

def build_prediction_knowledge() -> KnowledgeBase:
    """Build the canonical Capri knowledge base for news-driven prediction.

    Returns a ``KnowledgeBase`` capturing the full methodology: the guiding
    principles, the pipeline steps, the definitions, the signal rules, the
    validation discipline, and the honest caveats. This is the knowledge
    that "increases Capri's understanding" of how to predict stock movement
    from news and events.
    """
    kb = KnowledgeBase()

    # --- Guiding principles ---------------------------------------------------
    kb.add(KnowledgeEntry(
        "guiding_principles", "principle",
        "A forecast is a probability distribution over future returns, not a single guess.",
        "Never predict a price. Predict a distribution (bullish / flat / bearish) with "
        "probabilities, an expected return, uncertainty, and invalidation conditions.",
    ))
    kb.add(KnowledgeEntry(
        "guiding_principles", "principle",
        "Point-in-time correctness is non-negotiable.",
        "Only use information available to the market at the decision timestamp. A signal "
        "built on future data is worthless and seductively wrong in backtest.",
    ))
    kb.add(KnowledgeEntry(
        "guiding_principles", "principle",
        "Source quality and surprise matter more than raw headline counts.",
        "A single primary filing with a large surprise moves markets more than many rumors. "
        "Weight by source tier and standardized surprise, not volume alone.",
    ))
    kb.add(KnowledgeEntry(
        "guiding_principles", "principle",
        "Validation discipline determines whether a method is real.",
        "A signal that looks brilliant in backtest and fails live is the norm, not the "
        "exception, because markets are non-stationary. Walk-forward + untouched holdout.",
    ))

    # --- Pipeline steps -----------------------------------------------------
    kb.add(KnowledgeEntry(
        "pipeline", "step",
        "Step 1 — Classify the news into a category with a directional lean.",
        "Map each event to a semantic category (earnings, guidance, product, regulatory, "
        "management, m&a, macro, litigation) and a lean in [-1, +1] via an inspectable "
        "lexicon, scaled by source-tier trust.",
    ))
    kb.add(KnowledgeEntry(
        "pipeline", "step",
        "Step 2 — Build a feature vector from the many aspects.",
        "Assemble sentiment, standardized surprise, recency, source quality, category "
        "diversity, intensity, and cross-asset transmission from events available before "
        "the decision time.",
    ))
    kb.add(KnowledgeEntry(
        "pipeline", "step",
        "Step 3 — Convert features into a probability-weighted forecast.",
        "Map the composite score through a logistic curve into bullish/bearish probabilities "
        "and a flat remainder; emit expected return and invalidation conditions.",
    ))
    kb.add(KnowledgeEntry(
        "pipeline", "step",
        "Step 4 — Validate honestly out of sample.",
        "Expanding-window walk-forward folds: train on the past, predict the next slice, "
        "score it; reserve a final holdout scored once and never tuned on.",
    ))

    # --- Definitions --------------------------------------------------------
    kb.add(KnowledgeEntry(
        "definitions", "definition",
        "Event category: the semantic type of a news item.",
        "Determines which lexicon applies and the default directional lean. Categories: "
        "earnings, guidance, product, regulatory, management, m&a, macro, litigation.",
    ))
    kb.add(KnowledgeEntry(
        "definitions", "definition",
        "Directional lean: how bullish or bearish a single event is.",
        "A value in [-1, +1]. +1 strongly bullish, -1 strongly bearish, 0 neutral. Derived "
        "from the category prior plus lexicon keywords, scaled by source-tier trust weight.",
    ))
    kb.add(KnowledgeEntry(
        "definitions", "definition",
        "Source-tier trust weight: how much to rely on a signal from a given source.",
        "primary=1.0, official_secondary=0.8, reputable_secondary=0.6, community=0.2, "
        "unverified=0.1. Primary filings carry the most; unverified chatter almost none.",
    ))
    kb.add(KnowledgeEntry(
        "definitions", "definition",
        "Standardized surprise: the numeric surprise scaled by its historical dispersion.",
        "(actual - consensus) / historical_std, adjusted for favorable direction. A beat "
        "measured in standard deviations, not just percentage points.",
    ))
    kb.add(KnowledgeEntry(
        "definitions", "definition",
        "Cross-asset transmission: how an event on one instrument propagates to others.",
        "Macro and sector events transmit through correlation; a sector shock raises the "
        "feature score of correlated instruments, dampened by transmission lag.",
    ))
    kb.add(KnowledgeEntry(
        "definitions", "definition",
        "Composite score: the weighted sum of all feature aspects.",
        "The single number that feeds the signal model. Weights are explicit choices, tuned "
        "on validation data only.",
    ))

    # --- Signal rules -------------------------------------------------------
    kb.add(KnowledgeEntry(
        "signal_rules", "rule",
        "Direction must follow the sign of the composite score.",
        "Bullish probability is read from the score; bearish from its negation. A forecast "
        "where bullish and bearish are always equal predicts nothing.",
    ))
    kb.add(KnowledgeEntry(
        "signal_rules", "rule",
        "Cap confidence: no forecast is ever 100% certain.",
        "Clamp bullish/bearish probabilities to [0.05, 0.95] and renormalize. Uncertainty "
        "is a feature, not a flaw.",
    ))
    kb.add(KnowledgeEntry(
        "signal_rules", "rule",
        "State invalidation conditions explicitly.",
        "Every forecast carries the conditions under which it is wrong: contradicting primary "
        "news, a sign-flipped surprise, recency decay. A forecast that cannot be invalidated "
        "is not a forecast.",
    ))
    kb.add(KnowledgeEntry(
        "signal_rules", "rule",
        "Calibrate probabilities before trusting them.",
        "A model can be well-directed but poorly calibrated (overconfident). Check reliability "
        "bins: predicted 0.7 should be up ~70% of the time.",
    ))

    # --- Validation discipline ---------------------------------------------
    kb.add(KnowledgeEntry(
        "validation", "rule",
        "Never evaluate on the data you trained on.",
        "In-sample performance is meaningless for live prediction. Every score must be "
        "out-of-sample.",
    ))
    kb.add(KnowledgeEntry(
        "validation", "rule",
        "Keep a final holdout and do not tune on it.",
        "Reserve the most recent slice. Adjust nothing based on its result. It is the only "
        "unbiased estimate of live performance.",
    ))
    kb.add(KnowledgeEntry(
        "validation", "rule",
        "Score with multiple metrics, not just accuracy.",
        "Brier score (calibration), log loss (confidence), direction accuracy (sign). A model "
        "can win on one and lose on another; look at all three.",
    ))
    kb.add(KnowledgeEntry(
        "validation", "rule",
        "Watch for non-stationarity and regime drift.",
        "A method that worked in one regime may fail in another. Report regime-specific "
        "results and sample sizes, not just aggregates.",
    ))

    # --- Honest caveats -----------------------------------------------------
    kb.add(KnowledgeEntry(
        "caveats", "caveat",
        "Nobody reliably predicts stocks.",
        "If someone could, they would compound capital quietly rather than sell the method. "
        "The goal is a better-than-coin-flip expected return over many trades with risk control.",
    ))
    kb.add(KnowledgeEntry(
        "caveats", "caveat",
        "Markets are close to efficient and non-stationary.",
        "Most information is already priced in. The rules that worked yesterday may stop "
        "working tomorrow. Past performance is not predictive.",
    ))
    kb.add(KnowledgeEntry(
        "caveats", "caveat",
        "Overfitting is the norm, not the exception.",
        "With enough parameters and noise, you can fit history perfectly and fail completely "
        "going forward. Simplicity and out-of-sample discipline are defenses, not limitations.",
    ))
    kb.add(KnowledgeEntry(
        "caveats", "caveat",
        "Risk management matters more than prediction.",
        "Position sizing, stops, diversification, and drawdown control determine outcomes far "
        "more than the accuracy of any single forecast.",
    ))
    kb.add(KnowledgeEntry(
        "caveats", "caveat",
        "This is research, not financial advice.",
        "The module is isolated under research/ with no execution path. It measures whether a "
        "method works; it does not assert that it does, and it is not advice.",
    ))

    return kb


# ---------------------------------------------------------------------------
# Rendering for humans and agents
# ---------------------------------------------------------------------------

def render_knowledge_report(kb: KnowledgeBase) -> str:
    """Render the knowledge base as a structured text report."""
    lines: list[str] = []
    lines.append("=" * 70)
    lines.append("CAPRI KNOWLEDGE — News- and Event-Driven Stock Prediction")
    lines.append("=" * 70)
    for kind in ("principle", "step", "definition", "rule", "caveat"):
        entries = kb.by_kind(kind)
        if not entries:
            continue
        label = {
            "principle": "GUIDING PRINCIPLES",
            "step": "PIPELINE STEPS",
            "definition": "DEFINITIONS",
            "rule": "SIGNAL & VALIDATION RULES",
            "caveat": "HONEST CAVEATS",
        }[kind]
        lines.append("")
        lines.append(f"## {label}")
        for entry in entries:
            lines.append(f"- {entry.statement}")
            if entry.detail:
                lines.append(f"    {entry.detail}")
    lines.append("")
    lines.append("=" * 70)
    return "\n".join(lines)


def knowledge_summary(kb: KnowledgeBase) -> Mapping[str, int]:
    """Return a count of knowledge entries by kind."""
    counts: dict[str, int] = {}
    for entry in kb.entries:
        counts[entry.kind] = counts.get(entry.kind, 0) + 1
    return counts


if __name__ == "__main__":
    kb = build_prediction_knowledge()
    print(render_knowledge_report(kb))
    print(f"Total knowledge entries: {len(kb.entries)}")
    print("Breakdown:", dict(knowledge_summary(kb)))
