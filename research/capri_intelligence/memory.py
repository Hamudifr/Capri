"""Capri memory: a system that improves memory over time.

The knowledge base is *semantic* (distilled, general). This module invents a
**memory system** that improves Capri's memory by combining two kinds of
memory and a consolidation loop:

- **Episodic memory** — records of concrete events: a query/context, the
  prediction made, the outcome, and a lesson. This is the raw experience.
- **Semantic memory** — distilled, general lessons derived from episodes.
  These are the durable, reusable facts Capri "remembers".

The improvement loop:

1. **Store** an episode when a prediction is made.
2. **Record** the outcome and feedback (was the prediction correct?).
3. **Retrieve** from memory by relevance, recency and importance.
4. **Consolidate** — periodically distill episodes into semantic lessons,
   which can be fed back into the knowledge refinery as new knowledge.
5. **Reinforce/decay** — correct predictions reinforce the memory (raise
   confidence/importance); wrong ones decay it, so stale or wrong memories
   fade rather than persisting.

This is the "improve memory" layer: memory is no longer a flat log — it is
structured, feedback-shaped, and self-pruning.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence


# ---------------------------------------------------------------------------
# Memory records
# ---------------------------------------------------------------------------

@dataclass
class Episode:
    """A single episodic memory: a prediction and its outcome."""

    id: str
    timestamp: str
    context: str            # the query / situation that triggered the prediction
    prediction: str         # what was predicted
    outcome: str = ""       # what actually happened (filled in later)
    correct: bool | None = None
    confidence: float = 0.5
    lesson: str = ""
    importance: float = 0.5
    tags: tuple[str, ...] = ()
    # The skill that produced this prediction (set at store time), so
    # reflection can link the outcome back to the exact skill that made it.
    skill_id: str = ""
    # Feedback-driven state.
    reinforcement: float = 0.5


@dataclass(frozen=True)
class SemanticMemory:
    """A distilled, durable lesson derived from episodic memory."""

    id: str
    statement: str
    detail: str
    confidence: float
    source_episode_ids: tuple[str, ...]
    tags: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# The Memory Store
# ---------------------------------------------------------------------------

class MemoryStore:
    """A structured memory with episodic records, retrieval, consolidation.

    Memory is improved through three operations:

    - ``store()`` records an episode (a prediction, later its outcome).
    - ``feedback()`` records the outcome, updating the episode's reinforcement
      and importance — correct predictions reinforce, wrong ones decay.
    - ``consolidate()`` distills episodes into semantic lessons, and can hand
      those lessons to a knowledge refinery so memory feeds knowledge.
    """

    def __init__(self) -> None:
        self.episodes: list[Episode] = []
        self.semantic: list[SemanticMemory] = []
        self._counter = 0

    # -- Episodic memory --------------------------------------------------

    def _next_id(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}-{self._counter:04d}"

    def store(self, timestamp: str, context: str, prediction: str,
              *, confidence: float = 0.5, tags: Sequence[str] = (),
              episode_id: str | None = None,
              skill_id: str = "") -> Episode:
        """Record a prediction as an episodic memory."""
        ep = Episode(
            id=episode_id or self._next_id("ep"),
            timestamp=timestamp, context=context, prediction=prediction,
            confidence=confidence, tags=tuple(tags), skill_id=skill_id,
        )
        self.episodes.append(ep)
        return ep

    def feedback(self, episode_id: str, *, outcome: str, correct: bool,
                 lesson: str = "") -> Episode:
        """Record the outcome of a prediction and update its reinforcement.

        Correct predictions reinforce the memory (raise reinforcement and
        importance); wrong ones decay it. Reinforcement is bounded so a memory
        is never certain, and decay prevents stale or wrong memories from
        persisting forever.
        """
        ep = self._find(episode_id)
        if ep is None:
            raise ValueError(f"no such episode: {episode_id}")
        ep.outcome = outcome
        ep.correct = correct
        if lesson:
            ep.lesson = lesson
        if correct:
            ep.reinforcement = min(0.95, ep.reinforcement + 0.15)
            ep.importance = min(1.0, ep.importance + 0.1)
        else:
            ep.reinforcement = max(0.05, ep.reinforcement - 0.2)
            ep.importance = max(0.0, ep.importance - 0.15)
        return ep

    # -- Retrieval --------------------------------------------------------

    def retrieve(self, query: str, *, top_k: int = 5) -> list[Episode]:
        """Retrieve episodes by relevance, recency and importance.

        Ranking combines keyword relevance to the query, the episode's
        importance, and its reinforcement (a proxy for how well-supported the
        memory is). Wrong, decayed memories rank lower.
        """
        if not query:
            return sorted(
                self.episodes, key=lambda e: (e.importance, e.reinforcement),
                reverse=True,
            )[:top_k]
        q_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))
        ranked: list[tuple[Episode, float]] = []
        for ep in self.episodes:
            text = " ".join((ep.context, ep.prediction, ep.outcome, ep.lesson))
            tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
            overlap = len(q_tokens & tokens) / len(q_tokens) if q_tokens else 0.0
            score = overlap * 3.0 + ep.importance + ep.reinforcement
            ranked.append((ep, score))
        ranked.sort(key=lambda pair: pair[1], reverse=True)
        return [ep for ep, _ in ranked[:top_k]]

    # -- Consolidation: episodic -> semantic -> knowledge ----------------

    def consolidate(self, *, to_refinery=None) -> list[SemanticMemory]:
        """Distill episodes into semantic memory lessons.

        Groups episodes by their lesson/tags, counts correct vs incorrect, and
        produces a semantic memory per group with a confidence equal to the
        empirical success rate (capped). If a ``to_refinery`` callable is
        provided (a KnowledgeRefinery.ingest-compatible function), the
        distilled lessons are also offered to the knowledge refinery, closing
        the memory -> knowledge improvement loop.
        """
        if not self.episodes:
            return []
        groups: dict[str, list[Episode]] = {}
        for ep in self.episodes:
            key = ep.lesson or " ".join(ep.tags) or ep.context[:40]
            groups.setdefault(key.strip().lower(), []).append(ep)

        new_semantic: list[SemanticMemory] = []
        for key, eps in groups.items():
            if not key:
                continue
            total = len(eps)
            correct = sum(1 for e in eps if e.correct)
            conf = correct / total if total else 0.0
            statement = key[:160]
            detail = (
                f"Distilled from {total} episode(s); "
                f"{correct} correct ({conf:.0%}). "
                + (eps[0].lesson or "")
            )
            sem = SemanticMemory(
                id=self._next_id("sem"), statement=statement,
                detail=detail, confidence=round(max(0.1, min(0.9, conf)), 3),
                source_episode_ids=tuple(e.id for e in eps),
                tags=eps[0].tags,
            )
            self.semantic.append(sem)
            new_semantic.append(sem)
            if to_refinery is not None:
                to_refinery(
                    statement=statement, detail=detail,
                    topic="memory_lessons", kind="reference",
                    entry_id=sem.id,
                )
        return new_semantic

    # -- Insight mining: memory -> reusable patterns -------------------

    def generate_insights(self) -> dict:
        """Mine memory for reusable patterns and trends.

        Returns a structured summary of what memory has learned: the top
        lessons (most-reinforced semantic memories), recurring mistakes
        (episodes that were wrong, grouped by lesson), and confidence
        trends (mean reinforcement over time). These insights are candidates
        for promotion into knowledge, closing the memory -> knowledge loop
        at the pattern level rather than only the episode level.
        """
        # Top lessons, ranked by confidence and support count.
        lessons = sorted(
            self.semantic,
            key=lambda s: (s.confidence, len(s.source_episode_ids)),
            reverse=True,
        )[:5]

        # Recurring mistakes: wrong episodes grouped by lesson.
        mistakes: dict[str, list[Episode]] = {}
        for ep in self.episodes:
            if ep.correct is False:
                key = (ep.lesson or " ".join(ep.tags) or ep.context[:40]).lower()
                mistakes.setdefault(key, []).append(ep)
        recurring_mistakes = [
            {"lesson": key, "count": len(eps),
             "statement": f"Recurring mistake: {key} ({len(eps)} times)."}
            for key, eps in sorted(mistakes.items(), key=lambda kv: -len(kv[1]))
        ][:5]

        # Confidence trend: mean reinforcement, split early vs late.
        n = len(self.episodes)
        if n:
            half = n // 2
            early = (sum(e.reinforcement for e in self.episodes[:half])
                     / max(1, half))
            late = (sum(e.reinforcement for e in self.episodes[half:])
                    / max(1, n - half))
            trend = "improving" if late > early + 0.05 else (
                "decaying" if late < early - 0.05 else "stable"
            )
        else:
            early = late = 0.0
            trend = "unknown"

        return {
            "top_lessons": [
                {"id": s.id, "statement": s.statement,
                 "confidence": s.confidence,
                 "support": len(s.source_episode_ids)}
                for s in lessons
            ],
            "recurring_mistakes": recurring_mistakes,
            "confidence_trend": {
                "early_mean": round(early, 3),
                "late_mean": round(late, 3),
                "trend": trend,
            },
        }

    def promote_insights(self, *, to_refinery=None) -> list[str]:
        """Promote top lessons and recurring mistakes into knowledge.

        Turns the mined insights into knowledge entries (via a refinery
        callable) so memory patterns become durable, versioned knowledge.
        Returns the ids of the promoted entries.
        """
        insights = self.generate_insights()
        promoted: list[str] = []
        if to_refinery is None:
            return promoted
        for lesson in insights["top_lessons"]:
            promoted.append(to_refinery(
                statement=lesson["statement"],
                detail=f"Promoted from memory insight {lesson['id']} "
                       f"(confidence {lesson['confidence']}).",
                topic="memory_insights", kind="reference",
                entry_id=f"insight.{lesson['id']}",
            ))
        for mistake in insights["recurring_mistakes"]:
            promoted.append(to_refinery(
                statement=mistake["statement"],
                detail="Promoted from a recurring memory mistake; guard against it.",
                topic="memory_insights", kind="rule",
                entry_id=f"insight.{mistake['lesson'][:20]}",
            ))
        return promoted

    # -- Access / stats --------------------------------------------------

    def _find(self, episode_id: str) -> Episode | None:
        for ep in self.episodes:
            if ep.id == episode_id:
                return ep
        return None

    def stats(self) -> dict:
        total = len(self.episodes)
        answered = sum(1 for e in self.episodes if e.correct is not None)
        correct = sum(1 for e in self.episodes if e.correct)
        return {
            "episodes": total,
            "answered": answered,
            "correct": correct,
            "accuracy": (correct / answered) if answered else 0.0,
            "semantic_memories": len(self.semantic),
            "mean_reinforcement": (
                sum(e.reinforcement for e in self.episodes) / total
            ) if total else 0.0,
        }


if __name__ == "__main__":
    mem = MemoryStore()

    ep1 = mem.store("2026-11-29T09:00:00Z", "earnings beat on NVDA",
                    "bullish, confidence 0.7", confidence=0.7,
                    tags=("earnings", "bullish"))
    ep2 = mem.store("2026-11-29T10:00:00Z", "regulatory investigation",
                    "bearish, confidence 0.6", confidence=0.6,
                    tags=("regulatory", "bearish"))
    mem.feedback(ep1.id, outcome="stock rose 2%", correct=True,
                 lesson="A large earnings beat with guidance tends to lift the stock.")
    mem.feedback(ep2.id, outcome="stock fell 1%", correct=True,
                 lesson="A regulatory investigation tends to weigh on the stock.")

    # A wrong prediction that should decay.
    ep3 = mem.store("2026-11-29T11:00:00Z", "rumor of a takeover",
                    "bullish, confidence 0.5", confidence=0.5,
                    tags=("rumor", "bullish"))
    mem.feedback(ep3.id, outcome="stock flat, rumor denied", correct=False,
                 lesson="Unverified rumors should not be treated as strong bullish signals.")

    print("Memory stats:", mem.stats())
    print("\nRetrieve 'earnings':",
          [(e.id, e.prediction, round(e.reinforcement, 2))
           for e in mem.retrieve("earnings", top_k=2)])

    print("\nConsolidating episodes into semantic memory...")
    sem = mem.consolidate()
    for s in sem:
        print(f"  {s.id}: conf={s.confidence} :: {s.statement[:60]}")
