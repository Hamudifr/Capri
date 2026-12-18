"""Tests for S56 — digital forensics."""

from __future__ import annotations

import unittest

from capri_runtime.digital_forensics import (
    ChainOfCustody,
    CustodyTransfer,
    EvidenceArtifact,
    correlate_events,
    reconstruct_timeline,
    verify_chain,
)


def ev(name: str, source: str, ts: float, content: bytes = b"x") -> EvidenceArtifact:
    return EvidenceArtifact(name, source, ts, content)


class TestTimeline(unittest.TestCase):
    def test_sorted_and_gaps(self) -> None:
        timeline = reconstruct_timeline([
            ev("a", "disk", 100.0),
            ev("b", "disk", 100.0 + 10000.0),  # 10000s gap
            ev("c", "disk", 100.0 + 10000.0 + 10.0),
        ])
        events = timeline.sorted_events()
        self.assertEqual([e.name for e in events], ["a", "b", "c"])
        gaps = timeline.gaps(max_gap=3600.0)
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0], (100.0, 10100.0))

    def test_no_gaps_when_dense(self) -> None:
        timeline = reconstruct_timeline([
            ev("a", "disk", 100.0),
            ev("b", "disk", 200.0),
        ])
        self.assertEqual(timeline.gaps(), [])

    def test_anomalies(self) -> None:
        # A cluster at 100, a lone event at 10000, cluster at 10100.
        timeline = reconstruct_timeline([
            ev("a", "disk", 100.0),
            ev("lone", "disk", 10000.0),
            ev("c", "disk", 10100.0),
        ])
        anomalies = timeline.anomalies(window=300.0)
        self.assertEqual([a.name for a in anomalies], ["lone"])

    def test_digest_stable(self) -> None:
        artifact = ev("f", "disk", 1.0, b"evidence content")
        self.assertEqual(artifact.digest, artifact.digest)  # deterministic
        self.assertEqual(len(artifact.digest), 64)


class TestChainOfCustody(unittest.TestCase):
    def _chain(self) -> ChainOfCustody:
        chain = ChainOfCustody("item-1", "digest-abc")
        chain.record_transfer(CustodyTransfer("collector", "analyst-1", 100.0, "sig-1"))
        chain.record_transfer(CustodyTransfer("analyst-1", "analyst-2", 200.0, "sig-2"))
        return chain

    def test_complete_chain(self) -> None:
        chain = self._chain()
        self.assertTrue(chain.is_complete())
        self.assertEqual(chain.holder_at(150.0), "analyst-1")
        self.assertEqual(chain.holder_at(250.0), "analyst-2")

    def test_broken_chain(self) -> None:
        chain = ChainOfCustody("item-1", "digest-abc")
        chain.record_transfer(CustodyTransfer("collector", "analyst-1", 100.0, "s1"))
        chain.record_transfer(CustodyTransfer("someone-else", "analyst-2", 200.0, "s2"))
        self.assertFalse(chain.is_complete())

    def test_tamper_detection(self) -> None:
        chain = self._chain()
        self.assertFalse(chain.is_tampered("digest-abc"))
        self.assertTrue(chain.is_tampered("modified"))
        report = verify_chain(chain, "modified")
        self.assertFalse(report["integrity_ok"])
        self.assertTrue(report["chain_complete"])

    def test_empty_chain_incomplete(self) -> None:
        chain = ChainOfCustody("item-1", "digest-abc")
        self.assertFalse(chain.is_complete())


class TestCorrelation(unittest.TestCase):
    def test_match_by_proximity_and_detail(self) -> None:
        disk = [ev("login.dat", "disk", 100.0)]
        logs = [ev("login.dat log", "log", 102.0)]
        pairs = correlate_events(disk, logs, tolerance=5.0)
        self.assertEqual(len(pairs), 1)

    def test_no_match_outside_tolerance(self) -> None:
        disk = [ev("login.dat", "disk", 100.0)]
        logs = [ev("login.dat log", "log", 500.0)]
        self.assertEqual(correlate_events(disk, logs, tolerance=5.0), [])


if __name__ == "__main__":
    unittest.main()
