"""Contract tests for the structured Capri prediction knowledge base."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

RESEARCH_ROOT = Path(__file__).resolve().parents[1] / "research"
sys.path.insert(0, str(RESEARCH_ROOT))

from market_intelligence.knowledge import (  # noqa: E402
    KnowledgeEntry,
    KnowledgePredictor,
    build_extended_prediction_knowledge,
    build_full_prediction_knowledge,
    build_prediction_knowledge,
    knowledge_summary,
    render_for_llm,
    render_knowledge_report,
)


class KnowledgeBaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_prediction_knowledge()

    def test_knowledge_base_is_non_empty(self) -> None:
        self.assertGreater(len(self.kb.entries), 0)

    def test_has_all_kinds(self) -> None:
        kinds = {e.kind for e in self.kb.entries}
        for kind in ("principle", "step", "definition", "rule", "caveat"):
            self.assertIn(kind, kinds)

    def test_pipeline_has_four_steps(self) -> None:
        steps = self.kb.by_kind("step")
        self.assertEqual(len(steps), 4)
        # Steps are ordered and cover classify -> features -> forecast -> validate.
        text = " ".join(s.statement.lower() for s in steps)
        for word in ("classify", "feature", "forecast", "validate"):
            self.assertIn(word, text)

    def test_has_guiding_principles(self) -> None:
        principles = self.kb.by_kind("principle")
        self.assertGreaterEqual(len(principles), 3)

    def test_has_signal_and_validation_rules(self) -> None:
        rules = self.kb.by_kind("rule")
        self.assertGreaterEqual(len(rules), 4)

    def test_has_honest_caveats(self) -> None:
        caveats = self.kb.by_kind("caveat")
        self.assertGreaterEqual(len(caveats), 4)
        # The honesty caveat must be present.
        found = any(
            "nobody reliably predicts" in c.statement.lower()
            for c in caveats
        )
        self.assertTrue(found)

    def test_by_topic(self) -> None:
        pipeline = self.kb.by_topic("pipeline")
        self.assertGreater(len(pipeline), 0)
        for entry in pipeline:
            self.assertEqual(entry.topic, "pipeline")

    def test_find_by_query(self) -> None:
        results = self.kb.find("surprise")
        self.assertGreater(len(results), 0)

    def test_render_report(self) -> None:
        report = render_knowledge_report(self.kb)
        self.assertIn("CAPRI KNOWLEDGE", report)
        self.assertIn("PIPELINE STEPS", report)
        self.assertIn("HONEST CAVEATS", report)

    def test_knowledge_summary_counts(self) -> None:
        summary = knowledge_summary(self.kb)
        total = sum(summary.values())
        self.assertEqual(total, len(self.kb.entries))

    def test_entry_is_immutable(self) -> None:
        entry = KnowledgeEntry(topic="t", kind="principle", statement="s")
        with self.assertRaises(Exception):
            entry.statement = "changed"  # type: ignore[misc]


class KnowledgeRetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_prediction_knowledge()

    def test_entries_have_stable_ids(self) -> None:
        ids = [e.id for e in self.kb.entries]
        self.assertEqual(len(ids), len(set(ids)), "knowledge IDs must be unique")
        for entry_id in ids:
            self.assertTrue(entry_id)
            self.assertIsNotNone(self.kb.get(entry_id))

    def test_entries_have_tags(self) -> None:
        for entry in self.kb.entries:
            self.assertGreater(len(entry.tags), 0, f"{entry.id} has no tags")

    def test_retrieve_ranks_relevant(self) -> None:
        results = self.kb.retrieve("cross-asset transmission correlation", top_k=3)
        self.assertGreater(len(results), 0)
        # The cross-asset definition should be among the top hits.
        ids = [e.id for e, _ in results]
        self.assertIn("def.cross-asset-transmission", ids)
        # Scores must be sorted descending.
        scores = [s for _, s in results]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_retrieve_empty_query_returns_entries(self) -> None:
        results = self.kb.retrieve("", top_k=3)
        self.assertEqual(len(results), 3)

    def test_retrieve_top_k_bounds(self) -> None:
        results = self.kb.retrieve("surprise", top_k=2)
        self.assertLessEqual(len(results), 2)

    def test_by_topic_and_kind(self) -> None:
        self.assertGreater(len(self.kb.by_topic("caveats")), 0)
        self.assertGreater(len(self.kb.by_kind("rule")), 0)


class KnowledgeExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_prediction_knowledge()

    def test_to_dict_schema(self) -> None:
        data = self.kb.to_dict()
        self.assertEqual(data["schema"], "capri-knowledge/v2")
        self.assertEqual(data["entry_count"], len(self.kb.entries))
        self.assertEqual(len(data["entries"]), len(self.kb.entries))
        first = data["entries"][0]
        for key in ("id", "kind", "topic", "statement", "detail",
                    "tags", "confidence", "applies_to", "related"):
            self.assertIn(key, first)

    def test_to_json_is_valid(self) -> None:
        raw = self.kb.to_json()
        data = json.loads(raw)
        self.assertEqual(data["schema"], "capri-knowledge/v2")

    def test_render_for_llm(self) -> None:
        out = render_for_llm(self.kb, max_entries=4)
        self.assertIn("CAPRI KNOWLEDGE (v2", out)
        self.assertIn("RULES FOR USE", out)
        # Stable IDs and labels appear.
        self.assertIn("conf=", out)
        self.assertIn("tags=", out)

    def test_render_for_llm_respects_max_entries(self) -> None:
        out = render_for_llm(self.kb, max_entries=3)
        # Each entry block begins with a [id] marker; count them.
        marker_count = sum(1 for line in out.splitlines() if line.startswith("["))
        self.assertLessEqual(marker_count, 3)


class KnowledgePredictorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_prediction_knowledge()
        cls.predictor = KnowledgePredictor(cls.kb)

    def test_bullish_query(self) -> None:
        pred = self.predictor.predict("company beats earnings and raises guidance")
        self.assertEqual(pred.direction, "bullish")
        self.assertGreater(pred.confidence, 0.0)
        self.assertLessEqual(pred.confidence, 0.9)
        self.assertTrue(pred.knowledge_used)

    def test_bearish_query(self) -> None:
        pred = self.predictor.predict("company misses and cuts guidance, weak results")
        self.assertEqual(pred.direction, "bearish")

    def test_unknown_query_is_uncertain_and_caveated(self) -> None:
        pred = self.predictor.predict("zzzz unrelated gibberish")
        self.assertEqual(pred.direction, "uncertain")
        self.assertLessEqual(pred.confidence, 0.4)
        # The honesty caveat is always attached.
        self.assertTrue(any("Nobody reliably predicts" in c for c in pred.caveats))

    def test_prediction_never_certain(self) -> None:
        for q in ("beat raise strong", "miss cut weak collapse", "plain text"):
            pred = self.predictor.predict(q)
            self.assertLess(pred.confidence, 1.0)

    def test_prediction_has_invalidation(self) -> None:
        pred = self.predictor.predict("company beats earnings")
        self.assertTrue(pred.invalidation, "prediction must carry invalidation")

    def test_prediction_cites_knowledge_ids(self) -> None:
        pred = self.predictor.predict("cross-asset transmission sector shock")
        for entry_id in pred.knowledge_used:
            self.assertIsNotNone(self.kb.get(entry_id))

    def test_prediction_to_dict_schema(self) -> None:
        pred = self.predictor.predict("company raises guidance")
        data = pred.to_dict()
        self.assertEqual(data["schema"], "capri-knowledge-prediction/v1")
        for key in ("query", "direction", "confidence", "reasoning",
                    "invalidation", "caveats", "knowledge_used"):
            self.assertIn(key, data)

    def test_prediction_is_frozen(self) -> None:
        pred = self.predictor.predict("company raises guidance")
        with self.assertRaises(Exception):
            pred.direction = "changed"  # type: ignore[misc]


class ExtendedKnowledgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ext = build_extended_prediction_knowledge()
        cls.full = build_full_prediction_knowledge()

    def test_extended_is_non_empty(self) -> None:
        self.assertGreater(len(self.ext.entries), 30)

    def test_extended_ids_unique_and_retrievable(self) -> None:
        ids = [e.id for e in self.ext.entries]
        self.assertEqual(len(ids), len(set(ids)))
        for entry_id in ids:
            self.assertIsNotNone(self.ext.get(entry_id))

    def test_has_all_reference_kinds(self) -> None:
        kinds = {e.kind for e in self.ext.entries}
        self.assertIn("reference", kinds)
        self.assertIn("definition", kinds)
        self.assertIn("rule", kinds)

    def test_event_category_deep_dives_cover_eight_categories(self) -> None:
        refs = self.ext.by_topic("event_categories")
        self.assertEqual(len(refs), 8)
        cats = {e.id.split(".")[-1] for e in refs}
        for cat in ("earnings", "guidance", "product", "regulatory",
                    "management", "ma", "macro", "litigation"):
            self.assertIn(cat, cats)

    def test_feature_aspects_cover_seven(self) -> None:
        aspects = self.ext.by_topic("feature_aspects")
        self.assertEqual(len(aspects), 7)

    def test_failure_modes_present(self) -> None:
        fails = self.ext.by_topic("failure_modes")
        self.assertGreaterEqual(len(fails), 8)

    def test_risk_management_present(self) -> None:
        risk = self.ext.by_topic("risk_management")
        self.assertGreaterEqual(len(risk), 4)

    def test_metrics_present(self) -> None:
        metrics = self.ext.by_topic("metrics")
        self.assertGreaterEqual(len(metrics), 4)

    def test_llm_usage_guardrails_present(self) -> None:
        llm = self.ext.by_topic("llm_usage")
        self.assertGreaterEqual(len(llm), 4)

    def test_full_combines_core_and_extended(self) -> None:
        self.assertEqual(
            len(self.full.entries),
            len(build_prediction_knowledge().entries)
            + len(self.ext.entries),
        )
        # No duplicate IDs across the combined base.
        ids = [e.id for e in self.full.entries]
        self.assertEqual(len(ids), len(set(ids)))

    def test_full_retrieval_still_ranks(self) -> None:
        results = self.full.retrieve("earnings surprise beat", top_k=3)
        self.assertGreater(len(results), 0)
        ids = [e.id for e, _ in results]
        self.assertTrue(any("earnings" in i for i in ids))

    def test_full_json_valid(self) -> None:
        data = json.loads(self.full.to_json())
        self.assertEqual(data["entry_count"], len(self.full.entries))


if __name__ == "__main__":
    unittest.main()
