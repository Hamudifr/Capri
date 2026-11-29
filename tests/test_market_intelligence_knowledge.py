"""Contract tests for the structured Capri prediction knowledge base."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

RESEARCH_ROOT = Path(__file__).resolve().parents[1] / "research"
sys.path.insert(0, str(RESEARCH_ROOT))

from market_intelligence.knowledge import (  # noqa: E402
    KnowledgeEntry,
    build_prediction_knowledge,
    knowledge_summary,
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


if __name__ == "__main__":
    unittest.main()
