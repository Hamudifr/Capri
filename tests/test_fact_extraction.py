"""Tests for capri_runtime.fact_extraction — the clean-extraction fact foundation.

Offline, stdlib-only contract tests covering validation, the source adapters,
fail-closed quarantine, contradiction handling in the ledger, and the
untrusted serialization boundary.
"""

import unittest

from capri_runtime.fact_extraction import (
    ExtractedFact,
    ExtractionResult,
    FactExtractionError,
    FactLedger,
    QuarantinedFact,
    extract_from_key_value,
    extract_from_structured,
    extract_from_text,
    fact_id_for,
    serialize_facts,
)


def make_fact(**overrides) -> ExtractedFact:
    base = dict(
        subject="Capri",
        predicate="is",
        value="a runtime",
        source="https://example.com/doc",
        provenance="Reported",
        confidence=0.5,
        extracted_at="2026-11-29T00:00:00+00:00",
    )
    base.update(overrides)
    return ExtractedFact(**base)


class FactValidationTests(unittest.TestCase):
    def test_deterministic_id_when_empty(self):
        f1 = make_fact(value="a runtime")
        f2 = make_fact(value="a runtime")
        self.assertTrue(f1.fact_id)
        self.assertEqual(f1.fact_id, f2.fact_id)
        self.assertEqual(
            fact_id_for("Capri", "is", "a runtime"), f1.fact_id
        )

    def test_explicit_id_preserved(self):
        f = make_fact(fact_id="fact.custom")
        self.assertEqual(f.fact_id, "fact.custom")

    def test_confidence_bounds(self):
        with self.assertRaises(FactExtractionError):
            make_fact(confidence=1.5)
        with self.assertRaises(FactExtractionError):
            make_fact(confidence="high")
        # bool is not a valid confidence
        with self.assertRaises(FactExtractionError):
            make_fact(confidence=True)

    def test_provenance_vocabulary(self):
        with self.assertRaises(FactExtractionError):
            make_fact(provenance="MadeUp")

    def test_surrogate_rejected(self):
        with self.assertRaises(FactExtractionError):
            make_fact(value="bad \ud800 value")

    def test_bounded_fields(self):
        with self.assertRaises(FactExtractionError):
            make_fact(subject="x" * 300)
        with self.assertRaises(FactExtractionError):
            make_fact(tags=("t",) * 30)


class StructuredAdapterTests(unittest.TestCase):
    def test_success(self):
        f = extract_from_structured(
            {"subject": "Capri", "predicate": "is", "value": "a runtime"},
            source="https://example.com",
            confidence=0.7,
        )
        self.assertEqual(f.subject, "Capri")
        self.assertEqual(f.value, "a runtime")
        self.assertEqual(f.confidence, 0.7)
        self.assertEqual(f.provenance, "Reported")

    def test_fail_closed_missing_fields(self):
        with self.assertRaises(FactExtractionError):
            extract_from_structured({"subject": "Capri", "value": "x"}, source="s")
        with self.assertRaises(FactExtractionError):
            extract_from_structured({"subject": "Capri"}, source="s")

    def test_non_mapping_rejected(self):
        with self.assertRaises(FactExtractionError):
            extract_from_structured("not a mapping", source="s")  # type: ignore[arg-type]


class TextAdapterTests(unittest.TestCase):
    def test_extracts_sentences_as_facts(self):
        result = extract_from_text(
            "Capri is a runtime. It runs offline.",
            source="https://example.com/notes",
        )
        self.assertIsInstance(result, ExtractionResult)
        self.assertEqual(len(result.facts), 2)
        self.assertEqual(result.facts[0].predicate, "states")
        self.assertIn("Capri is a runtime", result.facts[0].value)
        self.assertEqual(result.quarantined, ())

    def test_short_sentences_skipped(self):
        result = extract_from_text("Ok. Hi.", source="s")
        self.assertEqual(result.facts, ())

    def test_surrogate_sentence_quarantined(self):
        result = extract_from_text("Good sentence here. bad \ud800 one.", source="s")
        self.assertEqual(len(result.facts), 1)
        self.assertEqual(len(result.quarantined), 1)
        self.assertIn("invalid Unicode", result.quarantined[0].reason)

    def test_oversized_input_quarantined(self):
        result = extract_from_text("x" * 250_000, source="s")
        self.assertEqual(result.facts, ())
        self.assertIn("200 KB", result.quarantined[0].reason)

    def test_non_string_rejected(self):
        with self.assertRaises(FactExtractionError):
            extract_from_text(123, source="s")  # type: ignore[arg-type]


class KeyValueAdapterTests(unittest.TestCase):
    def test_parses_key_value_lines(self):
        result = extract_from_key_value(
            ["runtime: Capri", "lang = Python", "  spaced : ok  "],
            source="s",
        )
        self.assertEqual(len(result.facts), 3)
        self.assertEqual(result.facts[0].subject, "runtime")
        self.assertEqual(result.facts[0].value, "Capri")
        self.assertEqual(result.facts[0].predicate, "has")

    def test_non_matching_lines_quarantined(self):
        result = extract_from_key_value(
            ["runtime: Capri", "this line has no colon marker really"],
            source="s",
        )
        self.assertEqual(len(result.facts), 1)
        self.assertEqual(len(result.quarantined), 1)

    def test_accepts_string_and_file(self):
        from io import StringIO
        result = extract_from_key_value(StringIO("a: b\nc: d"), source="s")
        self.assertEqual(len(result.facts), 2)


class LedgerTests(unittest.TestCase):
    def test_add_and_get(self):
        ledger = FactLedger()
        f = make_fact()
        ledger.add(f)
        self.assertEqual(ledger.get("Capri", "is"), (f,))
        self.assertEqual(len(ledger), 1)

    def test_matching_value_collapses_to_most_confident(self):
        ledger = FactLedger()
        ledger.add(make_fact(confidence=0.4))
        ledger.add(make_fact(confidence=0.8))
        stored = ledger.get("Capri", "is")
        self.assertEqual(len(stored), 1)
        self.assertEqual(stored[0].confidence, 0.8)
        self.assertFalse(stored[0].conflict)

    def test_contradiction_keeps_both_flagged(self):
        ledger = FactLedger()
        ledger.add(make_fact(value="a runtime"))
        ledger.add(make_fact(value="a different thing"))
        stored = ledger.get("Capri", "is")
        self.assertEqual(len(stored), 2)
        self.assertTrue(all(f.conflict for f in stored))
        groups = ledger.conflicts()
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(groups[0]), 2)

    def test_value_comparison_is_normalized(self):
        # Whitespace/case differences are not a real disagreement.
        ledger = FactLedger()
        ledger.add(make_fact(value="A Runtime"))
        ledger.add(make_fact(value="a   runtime"))
        self.assertEqual(len(ledger.get("Capri", "is")), 1)

    def test_add_many(self):
        ledger = FactLedger()
        facts = (make_fact(), make_fact(subject="Other", predicate="x", value="y"))
        ledger.add_many(facts)
        self.assertEqual(len(ledger), 2)

    def test_add_non_fact_rejected(self):
        ledger = FactLedger()
        with self.assertRaises(FactExtractionError):
            ledger.add("not a fact")  # type: ignore[arg-type]

    def test_add_same_fact_does_not_duplicate(self):
        ledger = FactLedger()
        ledger.add(make_fact())
        ledger.add(make_fact())  # identical value -> collapses
        self.assertEqual(len(ledger), 1)


class SerializationTests(unittest.TestCase):
    def test_wrapped_as_untrusted_text(self):
        out = serialize_facts((make_fact(),))
        self.assertTrue(out.startswith("<untrusted_text>"))
        self.assertTrue(out.endswith("</untrusted_text>"))
        self.assertIn("capri.extracted-facts.v1", out)

    def test_escaped_angle_brackets(self):
        f = make_fact(value="use <b>bold</b> tags")
        out = serialize_facts(f)
        self.assertNotIn("<b>", out)
        self.assertIn("\\u003c", out)

    def test_single_fact_accepted(self):
        out = serialize_facts(make_fact())
        self.assertIn("capri.extracted-facts.v1", out)


if __name__ == "__main__":
    unittest.main()
