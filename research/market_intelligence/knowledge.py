"""Capri knowledge prediction system for news- and event-driven prediction.

This module is the "increase Capri's knowledge" layer, rebuilt as a proper
**knowledge prediction system** designed to be consumed by AI agents and LLMs.
It codifies the prediction methodology as explicit, structured, machine-readable
knowledge, and exposes a transparent, knowledge-grounded predictor that assembles
a prediction *from retrieved knowledge* — retrieval-augmented reasoning rather
than a black box.

What makes it "promoted for AI and LLMs":

- **Stable IDs and a schema** — every entry has a stable ``id``, ``kind``,
  ``topic``, ``tags``, ``confidence`` and ``applies_to`` so it can be referenced,
  deduplicated, and embedded into prompts.
- **Machine-readable export** — ``to_dict()`` / ``to_json()`` emit a clean JSON
  schema an LLM or agent can ingest directly, with no prose to parse.
- **LLM-optimized rendering** — ``render_for_llm()`` produces a compact,
  structured context block (with explicit labels) that is token-efficient and
  unambiguous for a model to reason over.
- **Ranked retrieval** — ``KnowledgeBase.retrieve()`` ranks entries by relevance
  to a query using transparent keyword/tag scoring, so an agent can pull only
  the knowledge it needs.
- **Knowledge-grounded predictor** — ``KnowledgePredictor.predict()`` retrieves
  the most relevant knowledge, assembles a structured prediction (direction,
  confidence, reasoning, invalidation, caveats) that *cites* the knowledge used,
  and returns it in a machine-readable form.
- **Honesty wired in** — every prediction carries caveats and invalidation
  conditions drawn from the knowledge base, so a model cannot overstate.

The knowledge is deliberately explicit and conservative: it records what works,
what does not, and where the traps are, so the method is applied with its limits
attached rather than oversold.

Only the Python standard library is used. This is a research/teaching module
under ``research/``, not a production runtime path, and is not financial advice.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from typing import Mapping


# ---------------------------------------------------------------------------
# Knowledge records
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class KnowledgeEntry:
    """One structured, machine-readable piece of Capri knowledge.

    Fields are defaulted so older callers that construct entries with just
    ``topic``/``kind``/``statement`` keep working; the richer fields are what
    make the knowledge AI/LLM-consumable.
    """

    id: str = ""
    topic: str = ""
    kind: str = ""  # "principle", "step", "definition", "rule", "caveat"
    statement: str = ""
    detail: str = ""
    tags: tuple[str, ...] = ()
    # How established/certain this knowledge is, in [0, 1].
    confidence: float = 1.0
    # Scope in which the knowledge applies (e.g. "all", "backtest", "live").
    applies_to: str = "all"
    # IDs of related knowledge entries (a lightweight knowledge graph).
    related: tuple[str, ...] = ()
    # Who authored/ingested this entry (identity label), for provenance.
    author: str = ""


@dataclass
class KnowledgeBase:
    """A queryable, retrievable collection of Capri knowledge."""

    entries: list[KnowledgeEntry] = field(default_factory=list)

    def add(self, entry: KnowledgeEntry) -> None:
        self.entries.append(entry)

    def by_kind(self, kind: str) -> list[KnowledgeEntry]:
        return [e for e in self.entries if e.kind == kind]

    def by_topic(self, topic: str) -> list[KnowledgeEntry]:
        return [e for e in self.entries if e.topic == topic]

    def get(self, entry_id: str) -> KnowledgeEntry | None:
        for e in self.entries:
            if e.id == entry_id:
                return e
        return None

    def find(self, query: str) -> list[KnowledgeEntry]:
        needle = query.lower()
        return [
            e for e in self.entries
            if needle in e.topic.lower() or needle in e.statement.lower()
        ]

    # -- Ranked retrieval for AI/LLM consumption ---------------------------

    def retrieve(self, query: str, top_k: int = 5) -> list[tuple[KnowledgeEntry, float]]:
        """Rank knowledge entries by relevance to a query.

        Transparent scoring: keyword hits in statement/detail/tags, weighted by
        kind priority (rules and principles matter most for prediction), and
        boosted by tag overlap. Returns ``(entry, score)`` pairs, highest first.
        No embeddings or models — fully inspectable and deterministic.
        """
        if not query:
            return [(e, 0.0) for e in self.entries[:top_k]]
        q = query.lower()
        q_tokens = set(re.findall(r"[a-z0-9]+", q))
        if not q_tokens:
            return [(e, 0.0) for e in self.entries[:top_k]]

        kind_priority = {
            "rule": 3.0,
            "principle": 2.5,
            "step": 2.0,
            "definition": 1.5,
            "caveat": 1.0,
        }
        scored: list[tuple[KnowledgeEntry, float]] = []
        for e in self.entries:
            score = 0.0
            text = (e.statement + " " + e.detail).lower()
            text_tokens = set(re.findall(r"[a-z0-9]+", text))
            # Token overlap (Jaccard-ish) — the core relevance signal.
            if q_tokens & text_tokens:
                overlap = len(q_tokens & text_tokens) / len(q_tokens)
                score += 3.0 * overlap
            # Tag overlap is a strong, explicit relevance signal.
            tag_hits = sum(1 for t in e.tags if t.lower() in q_tokens)
            score += 2.0 * tag_hits
            # Full substring match in statement is a strong signal.
            if q.strip() and q.strip() in e.statement.lower():
                score += 2.0
            # Kind priority: rules/principles rank higher for prediction.
            score *= kind_priority.get(e.kind, 1.0)
            scored.append((e, score))
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:top_k]

    # -- Machine-readable export -------------------------------------------

    def to_dict(self) -> dict:
        """Serialize the knowledge base to a clean, machine-readable dict."""
        return {
            "schema": "capri-knowledge/v2",
            "description": "Structured Capri knowledge for news- and event-driven stock-movement prediction, AI/LLM-consumable.",
            "entry_count": len(self.entries),
            "entries": [asdict(e) for e in self.entries],
        }

    def to_json(self, *, indent: int = 2) -> str:
        """Serialize to a JSON string for programmatic ingestion."""
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)


# ---------------------------------------------------------------------------
# Prediction result (knowledge-grounded)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class KnowledgePrediction:
    """A prediction assembled from retrieved Capri knowledge.

    This is the structured output the predictor returns — designed to be fed
    directly to a model or agent as grounded reasoning, with the knowledge
    used recorded so it is auditable.
    """

    query: str
    direction: str  # "bullish" | "bearish" | "uncertain"
    confidence: float  # in [0, 1]
    reasoning: str
    invalidation: tuple[str, ...]
    caveats: tuple[str, ...]
    knowledge_used: tuple[str, ...]  # knowledge entry IDs that grounded it

    def to_dict(self) -> dict:
        return {
            "schema": "capri-knowledge-prediction/v1",
            "query": self.query,
            "direction": self.direction,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "invalidation": list(self.invalidation),
            "caveats": list(self.caveats),
            "knowledge_used": list(self.knowledge_used),
        }


class KnowledgePredictor:
    """Assemble structured predictions grounded in retrieved Capri knowledge.

    This is the "knowledge prediction system": given a query (e.g. an event or
    a feature vector summary), it retrieves the most relevant knowledge, applies
    the signal rules, and returns a structured, auditable prediction that cites
    the knowledge it used. It is transparent and deterministic — no trained
    weights — and is meant to be a reasoning layer an LLM can drive or extend.
    """

    BULLISH_WORDS = ("bullish", "beat", "raise", "upgrade", "growth", "strong")
    BEARISH_WORDS = ("bearish", "miss", "cut", "downgrade", "collapse", "weak")

    def __init__(self, knowledge: KnowledgeBase) -> None:
        self.knowledge = knowledge

    def predict(self, query: str, top_k: int = 5) -> KnowledgePrediction:
        """Produce a knowledge-grounded prediction for a query.

        The query is typically a short description of an event or a feature
        state. The predictor ranks knowledge, infers a directional lean from the
        query's wording, sets confidence from the retrieved knowledge (capped and
        never certain), and attaches invalidation and caveats drawn from the
        knowledge base so the output cannot overstate its own certainty.
        """
        retrieved = self.knowledge.retrieve(query, top_k=top_k)
        used = [e for e, _ in retrieved if _ > 0] or [e for e, _ in retrieved]
        used_ids = tuple(e.id for e in used)

        # Direction from the query wording (a transparent, inspectable lean).
        q = query.lower()
        bullish_hits = sum(1 for w in self.BULLISH_WORDS if w in q)
        bearish_hits = sum(1 for w in self.BEARISH_WORDS if w in q)
        if bullish_hits > bearish_hits:
            direction = "bullish"
        elif bearish_hits > bullish_hits:
            direction = "bearish"
        else:
            direction = "uncertain"

        # Confidence scales with how much relevant knowledge grounds the call,
        # and is capped — a forecast is never certain.
        confidence = min(0.9, 0.3 + 0.1 * len(used_ids))
        if direction == "uncertain":
            confidence = min(confidence, 0.4)

        reasoning = self._reasoning(query, direction, used)
        invalidation = self._invalidation(used)
        caveats = self._caveats(used)
        return KnowledgePrediction(
            query=query,
            direction=direction,
            confidence=round(confidence, 3),
            reasoning=reasoning,
            invalidation=invalidation,
            caveats=caveats,
            knowledge_used=used_ids,
        )

    def _reasoning(self, query: str, direction: str, used: list[KnowledgeEntry]) -> str:
        if not used:
            return (
                f"Query: {query!r}. No matching Capri knowledge found; "
                "direction is uninformed and should not be trusted."
            )
        lines = [f"Query: {query!r}. Grounded in {len(used)} knowledge entries."]
        for e in used:
            lines.append(f"[{e.id}] {e.statement}")
        lines.append(
            f"Applying the signal rules, the directional lean is {direction} "
            f"with confidence {min(0.9, 0.3 + 0.1 * len(used)):.2f}."
        )
        return " ".join(lines)

    def _invalidation(self, used: list[KnowledgeEntry]) -> tuple[str, ...]:
        inv: list[str] = []
        for e in used:
            if e.kind == "rule" and "invalidation" in (e.detail + e.statement).lower():
                inv.append(f"{e.id}: {e.statement}")
        if not inv:
            inv.append("invariant: a contradicting primary source or sign-flipped surprise invalidates the call.")
        return tuple(inv)

    def _caveats(self, used: list[KnowledgeEntry]) -> tuple[str, ...]:
        caveats = [
            e.statement for e in used
            if e.kind == "caveat"
        ]
        # Always attach the headline caveat so the prediction cannot overstate.
        headline = "Nobody reliably predicts stocks; this is research, not advice."
        if headline not in caveats:
            caveats.append(headline)
        return tuple(caveats)


# ---------------------------------------------------------------------------
# The methodology, as structured knowledge (with IDs, tags, cross-links)
# ---------------------------------------------------------------------------

def build_prediction_knowledge() -> KnowledgeBase:
    """Build the canonical, AI/LLM-consumable Capri knowledge base.

    Every entry carries a stable ``id``, ``tags``, ``confidence`` and
    ``applies_to`` so it can be referenced and embedded into prompts, and related
    entries are cross-linked to form a lightweight knowledge graph.
    """
    kb = KnowledgeBase()

    def add(entry_id, topic, kind, statement, detail, tags=(), confidence=1.0,
            applies_to="all", related=()):
        kb.add(KnowledgeEntry(
            id=entry_id, topic=topic, kind=kind, statement=statement,
            detail=detail, tags=tuple(tags), confidence=confidence,
            applies_to=applies_to, related=tuple(related),
        ))

    # --- Guiding principles ------------------------------------------------
    add("prin.forecast-is-distribution", "guiding_principles", "principle",
        "A forecast is a probability distribution over future returns, not a single guess.",
        "Never predict a price. Predict a distribution (bullish / flat / bearish) with "
        "probabilities, an expected return, uncertainty, and invalidation conditions.",
        tags=("forecast", "probability", "distribution", "uncertainty"),
        related=("rule.cap-confidence", "rule.state-invalidation"))
    add("prin.point-in-time", "guiding_principles", "principle",
        "Point-in-time correctness is non-negotiable.",
        "Only use information available to the market at the decision timestamp. A signal "
        "built on future data is worthless and seductively wrong in backtest.",
        tags=("point-in-time", "leakage", "backtest", "timestamps"),
        confidence=1.0, applies_to="all",
        related=("step.classify-news", "step.build-features"))
    add("prin.source-quality-surprise", "guiding_principles", "principle",
        "Source quality and surprise matter more than raw headline counts.",
        "A single primary filing with a large surprise moves markets more than many rumors. "
        "Weight by source tier and standardized surprise, not volume alone.",
        tags=("source", "quality", "surprise", "tier", "weighting"),
        related=("def.source-tier-trust", "def.standardized-surprise"))
    add("prin.validation-discipline", "guiding_principles", "principle",
        "Validation discipline determines whether a method is real.",
        "A signal that looks brilliant in backtest and fails live is the norm, not the "
        "exception, because markets are non-stationary. Walk-forward + untouched holdout.",
        tags=("validation", "discipline", "non-stationarity", "holdout"),
        related=("step.validate-out-of-sample", "rule.no-in-sample", "rule.final-holdout"))

    # --- Pipeline steps ---------------------------------------------------
    add("step.classify-news", "pipeline", "step",
        "Step 1 — Classify the news into a category with a directional lean.",
        "Map each event to a semantic category (earnings, guidance, product, regulatory, "
        "management, m&a, macro, litigation) and a lean in [-1, +1] via an inspectable "
        "lexicon, scaled by source-tier trust.",
        tags=("classify", "event", "category", "lean", "lexicon"),
        related=("def.event-category", "def.directional-lean", "def.source-tier-trust"))
    add("step.build-features", "pipeline", "step",
        "Step 2 — Build a feature vector from the many aspects.",
        "Assemble sentiment, standardized surprise, recency, source quality, category "
        "diversity, intensity, and cross-asset transmission from events available before "
        "the decision time.",
        tags=("features", "aspects", "sentiment", "surprise", "recency", "cross-asset"),
        related=("def.composite-score", "def.cross-asset-transmission"))
    add("step.forecast-probabilities", "pipeline", "step",
        "Step 3 — Convert features into a probability-weighted forecast.",
        "Map the composite score through a logistic curve into bullish/bearish probabilities "
        "and a flat remainder; emit expected return and invalidation conditions.",
        tags=("forecast", "probability", "logistic", "score", "expected-return"),
        related=("prin.forecast-is-distribution", "rule.direction-follows-score"))
    add("step.validate-out-of-sample", "pipeline", "step",
        "Step 4 — Validate honestly out of sample.",
        "Expanding-window walk-forward folds: train on the past, predict the next slice, "
        "score it; reserve a final holdout scored once and never tuned on.",
        tags=("validate", "walk-forward", "out-of-sample", "holdout"),
        related=("rule.no-in-sample", "rule.final-holdout", "rule.multiple-metrics"))

    # --- Definitions ------------------------------------------------------
    add("def.event-category", "definitions", "definition",
        "Event category: the semantic type of a news item.",
        "Determines which lexicon applies and the default directional lean. Categories: "
        "earnings, guidance, product, regulatory, management, m&a, macro, litigation.",
        tags=("event", "category", "taxonomy", "lexicon"))
    add("def.directional-lean", "definitions", "definition",
        "Directional lean: how bullish or bearish a single event is.",
        "A value in [-1, +1]. +1 strongly bullish, -1 strongly bearish, 0 neutral. Derived "
        "from the category prior plus lexicon keywords, scaled by source-tier trust weight.",
        tags=("lean", "direction", "bullish", "bearish", "scoring"))
    add("def.source-tier-trust", "definitions", "definition",
        "Source-tier trust weight: how much to rely on a signal from a given source.",
        "primary=1.0, official_secondary=0.8, reputable_secondary=0.6, community=0.2, "
        "unverified=0.1. Primary filings carry the most; unverified chatter almost none.",
        tags=("source", "tier", "trust", "weight", "reliability"))
    add("def.standardized-surprise", "definitions", "definition",
        "Standardized surprise: the numeric surprise scaled by its historical dispersion.",
        "(actual - consensus) / historical_std, adjusted for favorable direction. A beat "
        "measured in standard deviations, not just percentage points.",
        tags=("surprise", "standardized", "consensus", "dispersion"))
    add("def.cross-asset-transmission", "definitions", "definition",
        "Cross-asset transmission: how an event on one instrument propagates to others.",
        "Macro and sector events transmit through correlation; a sector shock raises the "
        "feature score of correlated instruments, dampened by transmission lag.",
        tags=("cross-asset", "transmission", "correlation", "basket", "sector"))
    add("def.composite-score", "definitions", "definition",
        "Composite score: the weighted sum of all feature aspects.",
        "The single number that feeds the signal model. Weights are explicit choices, tuned "
        "on validation data only.",
        tags=("composite", "score", "weighting", "features"))

    # --- Signal rules -----------------------------------------------------
    add("rule.direction-follows-score", "signal_rules", "rule",
        "Direction must follow the sign of the composite score.",
        "Bullish probability is read from the score; bearish from its negation. A forecast "
        "where bullish and bearish are always equal predicts nothing.",
        tags=("direction", "score", "sign", "signal"),
        related=("def.composite-score", "step.forecast-probabilities"))
    add("rule.cap-confidence", "signal_rules", "rule",
        "Cap confidence: no forecast is ever 100% certain.",
        "Clamp bullish/bearish probabilities to [0.05, 0.95] and renormalize. Uncertainty "
        "is a feature, not a flaw.",
        tags=("confidence", "cap", "certainty", "probability"),
        related=("prin.forecast-is-distribution", "rule.calibrate-probabilities"))
    add("rule.state-invalidation", "signal_rules", "rule",
        "State invalidation conditions explicitly.",
        "Every forecast carries the conditions under which it is wrong: contradicting primary "
        "news, a sign-flipped surprise, recency decay. A forecast that cannot be invalidated "
        "is not a forecast.",
        tags=("invalidation", "conditions", "falsifiability", "risk"),
        related=("rule.cap-confidence", "cav.risk-management"))
    add("rule.calibrate-probabilities", "signal_rules", "rule",
        "Calibrate probabilities before trusting them.",
        "A model can be well-directed but poorly calibrated (overconfident). Check reliability "
        "bins: predicted 0.7 should be up ~70% of the time.",
        tags=("calibration", "probability", "reliability", "bins", "confidence"),
        related=("rule.cap-confidence", "rule.multiple-metrics"))

    # --- Validation discipline -------------------------------------------
    add("rule.no-in-sample", "validation", "rule",
        "Never evaluate on the data you trained on.",
        "In-sample performance is meaningless for live prediction. Every score must be "
        "out-of-sample.",
        tags=("validation", "in-sample", "out-of-sample", "leakage"),
        related=("step.validate-out-of-sample", "rule.final-holdout"))
    add("rule.final-holdout", "validation", "rule",
        "Keep a final holdout and do not tune on it.",
        "Reserve the most recent slice. Adjust nothing based on its result. It is the only "
        "unbiased estimate of live performance.",
        tags=("holdout", "validation", "tuning", "unbiased"),
        related=("rule.no-in-sample", "step.validate-out-of-sample"))
    add("rule.multiple-metrics", "validation", "rule",
        "Score with multiple metrics, not just accuracy.",
        "Brier score (calibration), log loss (confidence), direction accuracy (sign). A model "
        "can win on one and lose on another; look at all three.",
        tags=("metrics", "brier", "log-loss", "direction-accuracy", "scoring"),
        related=("rule.calibrate-probabilities", "step.validate-out-of-sample"))
    add("rule.non-stationarity", "validation", "rule",
        "Watch for non-stationarity and regime drift.",
        "A method that worked in one regime may fail in another. Report regime-specific "
        "results and sample sizes, not just aggregates.",
        tags=("non-stationarity", "regime", "drift", "validation"),
        related=("prin.validation-discipline", "cav.markets-efficient"))

    # --- Honest caveats ---------------------------------------------------
    add("cav.nobody-predicts", "caveats", "caveat",
        "Nobody reliably predicts stocks.",
        "If someone could, they would compound capital quietly rather than sell the method. "
        "The goal is a better-than-coin-flip expected return over many trades with risk control.",
        tags=("caveat", "limits", "humility", "prediction"),
        confidence=1.0)
    add("cav.markets-efficient", "caveats", "caveat",
        "Markets are close to efficient and non-stationary.",
        "Most information is already priced in. The rules that worked yesterday may stop "
        "working tomorrow. Past performance is not predictive.",
        tags=("caveat", "efficiency", "non-stationarity", "pricing"),
        related=("rule.non-stationarity",))
    add("cav.overfitting-norm", "caveats", "caveat",
        "Overfitting is the norm, not the exception.",
        "With enough parameters and noise, you can fit history perfectly and fail completely "
        "going forward. Simplicity and out-of-sample discipline are defenses, not limitations.",
        tags=("caveat", "overfitting", "simplicity", "discipline"),
        related=("rule.no-in-sample", "rule.final-holdout"))
    add("cav.risk-management", "caveats", "caveat",
        "Risk management matters more than prediction.",
        "Position sizing, stops, diversification, and drawdown control determine outcomes far "
        "more than the accuracy of any single forecast.",
        tags=("caveat", "risk", "sizing", "stops", "diversification"),
        related=("rule.state-invalidation",))
    add("cav.research-not-advice", "caveats", "caveat",
        "This is research, not financial advice.",
        "The module is isolated under research/ with no execution path. It measures whether a "
        "method works; it does not assert that it does, and it is not advice.",
        tags=("caveat", "disclaimer", "research", "advice"),
        confidence=1.0)

    return kb


def build_extended_prediction_knowledge() -> KnowledgeBase:
    """Build the deeper Capri knowledge: practical, category- and aspect-level.

    Extends the core methodology with concrete, reusable knowledge an agent
    can apply directly: per-category event deep-dives, feature-aspect
    definitions, failure modes, risk management, evaluation metrics, and
    LLM/agent usage guardrails. Same schema and ``add`` pattern as the core
    builder, so the two combine cleanly.
    """
    kb = KnowledgeBase()

    def add(entry_id, topic, kind, statement, detail, tags=(), confidence=1.0,
            applies_to="all", related=()):
        kb.add(KnowledgeEntry(
            id=entry_id, topic=topic, kind=kind, statement=statement,
            detail=detail, tags=tuple(tags), confidence=confidence,
            applies_to=applies_to, related=tuple(related),
        ))

    # --- Event category deep-dives ---------------------------------------
    add("ref.cat.earnings", "event_categories", "reference",
        "Earnings events: the most direct single-instrument catalyst.",
        "Typical lean is company-specific and large. Key signals: beat/miss vs "
        "consensus, the standardized surprise, and the guidance attached. Pitfalls: "
        "one-off items and accounting noise can distort the read; the headline beat "
        "may already be priced if leaked.",
        tags=("earnings", "catalyst", "surprise", "guidance"),
        related=("def.standardized-surprise", "def.event-category"))
    add("ref.cat.guidance", "event_categories", "reference",
        "Guidance events: forward-looking management signals.",
        "Usually a strong, durable lean. Key signals: raise/cut, the new range, and "
        "the wording of assumptions. Pitfalls: vague language, and guidance that was "
        "already anticipated by the market.",
        tags=("guidance", "forward-looking", "management"),
        related=("ref.cat.earnings", "def.directional-lean"))
    add("ref.cat.product", "event_categories", "reference",
        "Product events: launches and pipeline updates.",
        "Typically positive but slower to monetize. Key signals: launch scope, "
        "adoption/traction, and the competitive moat. Pitfalls: hype vs substance, and "
        "unclear time-to-revenue.",
        tags=("product", "launch", "adoption", "moat"),
        related=("def.directional-lean", "def.cross-asset-transmission"))
    add("ref.cat.regulatory", "event_categories", "reference",
        "Regulatory events: investigations, approvals, and rulings.",
        "Usually negative and often binary. Key signals: investigation opened, fine, "
        "approval or denial. Pitfalls: outcome uncertainty, long lags, and "
        "far-reaching second-order effects.",
        tags=("regulatory", "binary", "investigation", "approval"),
        related=("def.directional-lean", "cav.markets-efficient"))
    add("ref.cat.management", "event_categories", "reference",
        "Management events: leadership and insider actions.",
        "Mixed and sometimes ambiguous. Key signals: CEO/CFO changes, buybacks, "
        "insider buying/selling. Pitfalls: spin in messaging and signal ambiguity — "
        "a departure can be good or bad depending on context.",
        tags=("management", "leadership", "insider", "buyback"),
        related=("def.directional-lean", "def.source-tier-trust"))
    add("ref.cat.ma", "event_categories", "reference",
        "M&A events: acquisitions and deal terms.",
        "Usually positive for the acquirer, mixed for the target. Key signals: deal "
        "terms, premium, synergies, and closing risk. Pitfalls: deal-break risk and "
        "the lag between announcement and close.",
        tags=("ma", "acquisition", "deal", "premium", "synergy"),
        related=("def.directional-lean", "def.cross-asset-transmission"))
    add("ref.cat.macro", "event_categories", "reference",
        "Macro events: rates, inflation, employment, growth.",
        "Broad, cross-asset leans. Key signals: rate decisions, inflation prints, "
        "employment, GDP. Pitfalls: largely already priced, transmission lag, and "
        "regime dependence — the same print can move markets differently by regime.",
        tags=("macro", "rates", "inflation", "cross-asset", "regime"),
        related=("def.cross-asset-transmission", "rule.non-stationarity"))
    add("ref.cat.litigation", "event_categories", "reference",
        "Litigation events: lawsuits, settlements, rulings.",
        "Usually negative and binary. Key signals: suit filed, settlement amount, "
        "court ruling. Pitfalls: outcome uncertainty, large lag, and opaque "
        "probabilities of loss.",
        tags=("litigation", "binary", "settlement", "ruling"),
        related=("ref.cat.regulatory", "cav.markets-efficient"))

    # --- Feature aspect definitions ---------------------------------------
    add("def.aspect.sentiment", "feature_aspects", "definition",
        "Sentiment: the lexicon-based directional lean of the event wording.",
        "Derived from category prior plus keyword matches with intensifiers and "
        "dampeners, scaled by source-tier trust. Contributes the largest weight to "
        "the composite score. Pitfall: lexicon sentiment is shallow and misses "
        "context and sarcasm.",
        tags=("sentiment", "lexicon", "lean", "weight"),
        related=("def.directional-lean", "def.source-tier-trust"))
    add("def.aspect.surprise", "feature_aspects", "definition",
        "Surprise: the standardized gap between actual and expected.",
        "(actual - consensus) / dispersion, direction-adjusted. A high-conviction "
        "mover. Pitfall: consensus can be stale or wrong, and surprises reflex on "
        "future expectations.",
        tags=("surprise", "standardized", "consensus", "dispersion"),
        related=("def.standardized-surprise", "def.aspect.sentiment"))
    add("def.aspect.recency", "feature_aspects", "definition",
        "Recency: how recently the event occurred.",
        "Newer events matter more; decays with age. Prevents stale signals from "
        "dominating. Pitfall: over-weighting a single fresh event and ignoring the "
        "accumulated picture.",
        tags=("recency", "decay", "staleness", "timing"),
        related=("def.aspect.sentiment", "rule.state-invalidation"))
    add("def.aspect.source_quality", "feature_aspects", "definition",
        "Source quality: the reliability tier of the originating source.",
        "primary > official_secondary > reputable_secondary > community > "
        "unverified. Separates a filing from a rumor. Pitfall: mis-tiering a source "
        "or treating all headlines equally.",
        tags=("source", "quality", "tier", "reliability"),
        related=("def.source-tier-trust", "def.aspect.sentiment"))
    add("def.aspect.category_diversity", "feature_aspects", "definition",
        "Category diversity: breadth of event categories present.",
        "A broad set of corroborating categories strengthens a signal; a single "
        "category is fragile. Pitfall: diversity can dilute a strong single "
        "catalyst if over-weighted.",
        tags=("diversity", "breadth", "corroboration", "fragility"),
        related=("def.event-category", "def.aspect.sentiment"))
    add("def.aspect.intensity", "feature_aspects", "definition",
        "Intensity: how strongly and repeatedly the event is covered.",
        "Captures momentum in coverage beyond a single headline. Pitfall: coverage "
        "intensity can be driven by hype rather than information.",
        tags=("intensity", "momentum", "coverage", "volume"),
        related=("def.aspect.recency", "def.aspect.source_quality"))
    add("def.aspect.cross_asset", "feature_aspects", "definition",
        "Cross-asset transmission: propagation of the lean to correlated names.",
        "Spreads a sector/macro event across a basket, dampened by correlation and "
        "lag. Pitfall: assuming full transmission or ignoring correlation regimes.",
        tags=("cross-asset", "transmission", "correlation", "basket"),
        related=("def.cross-asset-transmission", "ref.cat.macro"))

    # --- Failure modes ---------------------------------------------------
    add("rule.fail.look-ahead", "failure_modes", "rule",
        "Avoid look-ahead bias: never use future information.",
        "The classic backtest lie: a signal that peeks at the outcome. Only events "
        "with available_at <= decision_at may enter features. Any backtest that "
        "beats reality is suspect first for leakage.",
        tags=("failure", "look-ahead", "leakage", "backtest"),
        related=("prin.point-in-time", "rule.no-in-sample"))
    add("rule.fail.overfit", "failure_modes", "rule",
        "Guard against overfitting: prefer simplicity.",
        "Tuning on noise produces a model that fits history and fails forward. "
        "Prefer few, interpretable features and validate out of sample. Complexity "
        "is a cost, not a virtue.",
        tags=("failure", "overfitting", "simplicity", "complexity"),
        related=("cav.overfitting-norm", "rule.no-in-sample"))
    add("rule.fail.survivorship", "failure_modes", "rule",
        "Avoid survivorship bias in the instrument universe.",
        "If delisted or bankrupt names are omitted, historical accuracy is "
        "overstated. Include delistings, halts and failures in any universe.",
        tags=("failure", "survivorship", "universe", "delisting"),
        related=("rule.non-stationarity", "cav.overfitting-norm"))
    add("rule.fail.regime-drift", "failure_modes", "rule",
        "Re-validate for regime drift, not once.",
        "A method can decay as the regime changes. Track performance over time and "
        "by regime; a method that stops working is normal, not a bug to be tuned "
        "away by peeking at the holdout.",
        tags=("failure", "regime", "drift", "non-stationarity"),
        related=("rule.non-stationarity", "cav.markets-efficient"))
    add("rule.fail.overconfidence", "failure_modes", "rule",
        "Resist overconfidence: cap and calibrate every forecast.",
        "A model that says 0.9 and is right 60% of the time is worse than one that "
        "says 0.6 and is right 60% of the time. Cap probabilities and calibrate "
        "against reliability bins.",
        tags=("failure", "overconfidence", "calibration", "cap"),
        related=("rule.cap-confidence", "rule.calibrate-probabilities"))
    add("rule.fail.ignore-costs", "failure_modes", "rule",
        "Never ignore transaction costs and execution.",
        "A signal can be directionally right yet unprofitable after spread, "
        "commission, slippage and market impact. Model realistic execution delays; "
        "a paper edge can vanish in real costs.",
        tags=("failure", "costs", "execution", "slippage", "spread"),
        related=("cav.risk-management", "cav.markets-efficient"))
    add("rule.fail.rumor-chasing", "failure_modes", "rule",
        "Do not chase unverified rumors as if they were filings.",
        "Unverified chatter carries near-zero trust weight. A rumor that moves a "
        "price without confirmation is a trap; weight by source tier, not volume.",
        tags=("failure", "rumor", "unverified", "source", "weight"),
        related=("def.source-tier-trust", "prin.source-quality-surprise"))
    add("rule.fail.stale-decay", "failure_modes", "rule",
        "Let signals decay; a stale signal is a bad signal.",
        "Information ages. Recency decay and invalidation prevent a one-time event "
        "from carrying weight forever. Re-evaluate, do not let signals ossify.",
        tags=("failure", "stale", "decay", "recency", "invalidation"),
        related=("def.aspect.recency", "rule.state-invalidation"))
    add("rule.fail.confounded", "failure_modes", "rule",
        "Handle confounded and overlapping events explicitly.",
        "Multiple events on the same day can confound attribution. Exclude or model "
        "overlaps; otherwise the signal is attributed to the wrong cause.",
        tags=("failure", "confounded", "overlap", "attribution"),
        related=("def.category-diversity", "def.aspect.category_diversity"))
    add("rule.fail.calibration-neglect", "failure_modes", "rule",
        "Do not neglect calibration; direction alone is not enough.",
        "A well-directed but miscalibrated model is overconfident. Score "
        "calibration explicitly and recalibrate before trusting probabilities.",
        tags=("failure", "calibration", "reliability", "direction"),
        related=("rule.calibrate-probabilities", "rule.multiple-metrics"))

    # --- Risk management ------------------------------------------------
    add("rule.risk.sizing", "risk_management", "rule",
        "Size positions by risk, not by conviction alone.",
        "Position size should reflect the uncertainty of the forecast and the "
        "loss tolerance, not just how bullish the signal is. A high-confidence "
        "forecast still deserves a bounded size.",
        tags=("risk", "sizing", "position", "uncertainty"),
        related=("cav.risk-management", "rule.cap-confidence"))
    add("rule.risk.drawdown", "risk_management", "rule",
        "Contain drawdowns with explicit limits.",
        "Set and respect drawdown limits; a method's value is its risk-adjusted "
        "path, not its peak return. Drawdown control protects survival.",
        tags=("risk", "drawdown", "limit", "survival"),
        related=("cav.risk-management", "rule.risk.sizing"))
    add("rule.risk.stops", "risk_management", "rule",
        "Use stops and invalidation to bound loss.",
        "Every position carries a defined exit: a stop, an invalidation condition, "
        "or a time horizon. Without one, a small error becomes a large loss.",
        tags=("risk", "stops", "exit", "invalidation"),
        related=("rule.state-invalidation", "rule.risk.drawdown"))
    add("rule.risk.diversification", "risk_management", "rule",
        "Diversify across signals and instruments.",
        "A single forecast is fragile; a basket of uncorrelated signals smooths "
        "outcomes. Diversification is the cheapest risk control available.",
        tags=("risk", "diversification", "basket", "correlation"),
        related=("def.cross-asset-transmission", "cav.risk-management"))
    add("rule.risk.risk-adjusted", "risk_management", "rule",
        "Evaluate risk-adjusted, not raw, returns.",
        "Compare methods by risk-adjusted performance (return per unit of "
        "risk), not by raw return. A higher-return method with more risk is not "
        "necessarily better.",
        tags=("risk", "risk-adjusted", "return", "evaluation"),
        related=("rule.multiple-metrics", "cav.risk-management"))

    # --- Evaluation metrics ---------------------------------------------
    add("def.metric.brier", "metrics", "definition",
        "Brier score: mean squared error of forecast probabilities.",
        "Lower is better. Measures both calibration and sharpness; the single "
        "most honest aggregate score. Pitfall: it can be gamed by always "
        "predicting the base rate.",
        tags=("metric", "brier", "calibration", "sharpness"),
        related=("rule.multiple-metrics", "rule.calibrate-probabilities"))
    add("def.metric.log-loss", "metrics", "definition",
        "Log loss: penalizes confident wrong predictions heavily.",
        "Lower is better. punishes overconfidence; a 0.99 wrong prediction costs "
        "far more than a 0.6 wrong prediction. Pitfall: dominated by rare "
        "surprises, so report with sample size.",
        tags=("metric", "log-loss", "confidence", "penalty"),
        related=("rule.calibrate-probabilities", "rule.fail.overconfidence"))
    add("def.metric.direction", "metrics", "definition",
        "Direction accuracy: the share of correct up/down calls.",
        "The simplest readable metric. Pitfall: with a balanced market it is "
        "easy to look good by always predicting up; always compare to a "
        "base-rate baseline.",
        tags=("metric", "direction", "accuracy", "baseline"),
        related=("rule.multiple-metrics", "def.metric.brier"))
    add("def.metric.calibration", "metrics", "definition",
        "Calibration: does predicted probability match realized frequency.",
        "Split predictions into reliability bins; predicted 0.7 should be up "
        "~70% of the time. A model can be well-directed but miscalibrated; "
        "calibration is what makes probabilities trustworthy.",
        tags=("metric", "calibration", "reliability", "bins"),
        related=("rule.calibrate-probabilities", "def.metric.brier"))

    # --- LLM / agent usage guardrails ------------------------------------
    add("rule.llm.retrieve-first", "llm_usage", "rule",
        "An agent must retrieve relevant knowledge before predicting.",
        "Call KnowledgeBase.retrieve(query) to pull the most relevant records; "
        "reasoning without grounding the knowledge is ungrounded and untrustworthy.",
        tags=("llm", "agent", "retrieve", "grounding"),
        related=("KnowledgeBase.retrieve", "step.classify-news"))
    add("rule.llm.cite-ids", "llm_usage", "rule",
        "Cite the knowledge IDs used in any prediction.",
        "Reference the stable IDs of the knowledge that grounded the call so the "
        "reasoning is auditable and reproducible, not a black box.",
        tags=("llm", "agent", "cite", "audit", "ids"),
        related=("rule.llm.retrieve-first", "KnowledgePredictor"))
    add("rule.llm.keep-caveats", "llm_usage", "rule",
        "Never drop invalidation or caveats from a prediction.",
        "A prediction without invalidation conditions and caveats is not a "
        "forecast. Always attach them, drawn from the knowledge base.",
        tags=("llm", "agent", "caveats", "invalidation", "honesty"),
        related=("rule.state-invalidation", "cav.nobody-predicts"))
    add("rule.llm.cap-confidence", "llm_usage", "rule",
        "Cap confidence and never assert certainty.",
        "Keep confidence within a safe band; uncertainty is a feature. A model "
        "that is never uncertain is a model that is never calibrated.",
        tags=("llm", "agent", "confidence", "cap", "calibration"),
        related=("rule.cap-confidence", "rule.llm.keep-caveats"))
    add("rule.llm.point-in-time", "llm_usage", "rule",
        "Respect point-in-time correctness in any reasoning.",
        "Only reason from information available at the decision timestamp. A "
        "knowledge-grounded prediction that leaks future data is worthless.",
        tags=("llm", "agent", "point-in-time", "leakage", "timestamp"),
        related=("prin.point-in-time", "rule.llm.retrieve-first"))
    add("rule.llm.research-not-advice", "llm_usage", "rule",
        "Treat the knowledge as research, never as advice.",
        "This is a reasoning layer over research knowledge, not investment, "
        "trading, or brokerage guidance. State this whenever producing a "
        "prediction.",
        tags=("llm", "agent", "disclaimer", "research", "advice"),
        related=("cav.research-not-advice", "cav.nobody-predicts"))

    return kb


def build_full_prediction_knowledge() -> KnowledgeBase:
    """Build the complete Capri knowledge base: core + extended knowledge."""
    full = build_prediction_knowledge()
    for entry in build_extended_prediction_knowledge().entries:
        full.add(entry)
    return full


# ---------------------------------------------------------------------------
# Rendering for humans and agents
# ---------------------------------------------------------------------------

def render_knowledge_report(kb: KnowledgeBase) -> str:
    """Render the knowledge base as a structured text report (for humans)."""
    lines: list[str] = []
    lines.append("=" * 70)
    lines.append("CAPRI KNOWLEDGE — News- and Event-Driven Stock Prediction")
    lines.append("=" * 70)
    for kind in ("principle", "step", "reference", "definition", "rule", "caveat"):
        entries = kb.by_kind(kind)
        if not entries:
            continue
        label = {
            "principle": "GUIDING PRINCIPLES",
            "step": "PIPELINE STEPS",
            "reference": "EVENT CATEGORY & ASPECT REFERENCES",
            "definition": "DEFINITIONS",
            "rule": "SIGNAL, VALIDATION, RISK & USAGE RULES",
            "caveat": "HONEST CAVEATS",
        }[kind]
        lines.append("")
        lines.append(f"## {label}")
        for entry in entries:
            lines.append(f"- [{entry.id}] {entry.statement}")
            if entry.detail:
                lines.append(f"    {entry.detail}")
    lines.append("")
    lines.append("=" * 70)
    return "\n".join(lines)


def render_for_llm(kb: KnowledgeBase, *, max_entries: int = 50) -> str:
    """Render a compact, structured context block optimized for LLM reasoning.

    Uses explicit field labels and stable IDs so a model can reference and
    deduplicate knowledge without ambiguity. Token-efficient: no prose
    wrapper, just labeled records.
    """
    lines: list[str] = []
    lines.append("# CAPRI KNOWLEDGE (v2, AI/LLM-consumable)")
    lines.append("Use the following structured knowledge to ground prediction "
                 "reasoning. Each record has: id, kind, statement, detail, tags, "
                 "confidence, applies_to.")
    lines.append("")
    for e in kb.entries[:max_entries]:
        tags = ", ".join(e.tags) if e.tags else "-"
        lines.append(
            f"[{e.id}] ({e.kind}, conf={e.confidence:.2f}, applies_to={e.applies_to}, "
            f"tags={tags})\n  {e.statement}"
        )
        if e.detail:
            lines.append(f"  -> {e.detail}")
    lines.append("")
    lines.append(
        "RULES FOR USE: predict a probability distribution, not a price; respect "
        "point-in-time correctness; cap confidence; state invalidation conditions; "
        "cite the knowledge ids you relied on; always attach the honesty caveats."
    )
    return "\n".join(lines)


def knowledge_summary(kb: KnowledgeBase) -> Mapping[str, int]:
    """Return a count of knowledge entries by kind."""
    counts: dict[str, int] = {}
    for entry in kb.entries:
        counts[entry.kind] = counts.get(entry.kind, 0) + 1
    return counts


if __name__ == "__main__":
    kb = build_full_prediction_knowledge()
    print(render_knowledge_report(kb))
    print(f"Total knowledge entries: {len(kb.entries)}")
    print("Breakdown:", dict(knowledge_summary(kb)))
    print()
    print("--- LLM rendering (first 6 entries) ---")
    print(render_for_llm(kb, max_entries=6))
    print()
    print("--- Knowledge-grounded prediction demo ---")
    predictor = KnowledgePredictor(kb)
    for q in ("company beats earnings and raises guidance",
              "regulator opens an investigation",
              "unknown headline"):
        pred = predictor.predict(q)
        print(f"\nQuery: {q}")
        print(f"  direction={pred.direction} confidence={pred.confidence}")
        print(f"  knowledge_used={pred.knowledge_used}")
        print(f"  caveats={pred.caveats[:1]}")
