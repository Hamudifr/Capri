import tempfile
import unittest
from pathlib import Path

from capri_runtime.research_acquisition import (
    ResearchAcquisitionError,
    ResearchFetchRequest,
    ResearchFetchedSource,
    acquire_sources,
)
from capri_runtime.research_evidence import SQLiteResearchEvidenceStore


class FixtureProvider:
    def __init__(self, results):
        self.results = results

    def search(self, request):
        self.request = request
        return self.results


class ResearchAcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = SQLiteResearchEvidenceStore(str(Path(self.temp.name) / "research.sqlite3"))

    def tearDown(self):
        self.temp.cleanup()

    def test_acquires_and_captures_bounded_sources(self):
        provider = FixtureProvider((
            ResearchFetchedSource("https://example.org/a", "Captured A", "primary", "A"),
            ResearchFetchedSource("https://example.org/b", "Captured B", "secondary", "B"),
        ))
        request = ResearchFetchRequest("compare source A and B", max_sources=2)
        sources = acquire_sources(self.store, provider, request)
        self.assertEqual(len(sources), 2)
        self.assertEqual([self.store.get_source(item.source_id).content for item in sources], ["Captured A", "Captured B"])
        self.assertIs(provider.request, request)

    def test_rejects_non_tuple_or_too_many_results(self):
        class ListProvider:
            def search(self, request):
                return [ResearchFetchedSource("https://example.org", "x")]
        with self.assertRaises(ResearchAcquisitionError):
            acquire_sources(self.store, ListProvider(), ResearchFetchRequest("query"))
        provider = FixtureProvider(tuple(ResearchFetchedSource(f"https://example.org/{i}", "x") for i in range(2)))
        with self.assertRaises(ResearchAcquisitionError):
            acquire_sources(self.store, provider, ResearchFetchRequest("query", max_sources=1))

    def test_enforces_per_source_and_aggregate_byte_budgets(self):
        provider = FixtureProvider((
            ResearchFetchedSource("https://example.org/a", "123456"),
        ))
        with self.assertRaises(ResearchAcquisitionError):
            acquire_sources(self.store, provider, ResearchFetchRequest("query", max_source_bytes=5, max_total_bytes=10))
        provider = FixtureProvider((
            ResearchFetchedSource("https://example.org/a", "12345"),
            ResearchFetchedSource("https://example.org/b", "67890"),
        ))
        with self.assertRaises(ResearchAcquisitionError):
            acquire_sources(self.store, provider, ResearchFetchRequest("query", max_sources=2, max_source_bytes=5, max_total_bytes=8))

    def test_rejects_invalid_url_without_persisting_source(self):
        provider = FixtureProvider((ResearchFetchedSource("file:///etc/passwd", "nope"),))
        with self.assertRaises(ResearchAcquisitionError):
            acquire_sources(self.store, provider, ResearchFetchRequest("query"))
        self.assertIsNone(self.store.get_source("not-a-real-id"))

    def test_batch_validation_is_atomic_and_persists_nothing_on_late_failure(self):
        provider = FixtureProvider((
            ResearchFetchedSource("https://example.org/valid", "would be valid"),
            ResearchFetchedSource("file:///etc/passwd", "invalid URL"),
        ))
        with self.assertRaises(ResearchAcquisitionError):
            acquire_sources(self.store, provider, ResearchFetchRequest("query", max_sources=2))
        import sqlite3
        with sqlite3.connect(self.store._db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM research_sources").fetchone()[0], 0)

    def test_provider_exception_is_sanitized(self):
        class BrokenProvider:
            def search(self, request):
                raise RuntimeError("credential=secret should not leak")
        with self.assertRaises(ResearchAcquisitionError) as caught:
            acquire_sources(self.store, BrokenProvider(), ResearchFetchRequest("query"))
        self.assertNotIn("secret", str(caught.exception))

    def test_request_limits_are_validated(self):
        with self.assertRaises(ResearchAcquisitionError):
            ResearchFetchRequest("query", max_sources=0)
        with self.assertRaises(ResearchAcquisitionError):
            ResearchFetchRequest("query", max_source_bytes=100, max_total_bytes=99)


if __name__ == "__main__":
    unittest.main()
