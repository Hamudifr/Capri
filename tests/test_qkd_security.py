"""Tests for S84 — quantum key distribution."""

from __future__ import annotations

import random
import unittest

from capri_runtime.qkd_security import (
    BB84Result,
    Eavesdropper,
    KeyDistillation,
    QKDError,
    distill,
    evaluate_qber,
    run_bb84,
)


class TestBB84(unittest.TestCase):
    def test_clean_session(self) -> None:
        result = run_bb84(200, rng=random.Random(42))
        self.assertGreater(result.sifted_bits, 50)
        self.assertEqual(len(result.key), result.sifted_bits)
        self.assertTrue(result.secure)
        self.assertLess(result.qber, 0.11)

    def test_empty_sift(self) -> None:
        # With 1 round, sifting can yield 0 bits.
        result = run_bb84(1, rng=random.Random(0))
        self.assertIn(result.sifted_bits, (0, 1))

    def test_invalid_rounds(self) -> None:
        with self.assertRaises(QKDError):
            run_bb84(0)


class TestQBER(unittest.TestCase):
    def test_zones(self) -> None:
        self.assertTrue(evaluate_qber(0.05).secure)
        self.assertEqual(evaluate_qber(0.05).zone, "secure")
        self.assertEqual(evaluate_qber(0.15).zone, "warning")
        self.assertFalse(evaluate_qber(0.15).secure)
        self.assertEqual(evaluate_qber(0.30).zone, "insecure")


class TestEavesdropper(unittest.TestCase):
    def test_attack_raises_qber(self) -> None:
        clean = run_bb84(500, rng=random.Random(7))
        eve = Eavesdropper(active=True)
        attacked = run_bb84(500, eavesdropper=eve, rng=random.Random(7))
        # The eavesdropper introduces errors on intercepted rounds.
        self.assertGreaterEqual(attacked.qber, clean.qber)

    def test_inactive_noop(self) -> None:
        eve = Eavesdropper(active=False)
        result = run_bb84(100, eavesdropper=eve, rng=random.Random(3))
        self.assertTrue(result.secure)


class TestDistillation(unittest.TestCase):
    def test_secure_session_distills(self) -> None:
        result = run_bb84(200, rng=random.Random(11))
        key = distill(result, rng=random.Random(5))
        self.assertTrue(key.secure)
        self.assertGreater(len(key.key), 0)
        self.assertLessEqual(len(key.key), result.sifted_bits)

    def test_insecure_session_empty(self) -> None:
        result = BB84Result(rounds=100, sifted_bits=50, key="1" * 50,
                            qber=0.3, secure=False)
        key = distill(result)
        self.assertFalse(key.secure)
        self.assertEqual(key.key, "")

    def test_distilled_length(self) -> None:
        distiller = KeyDistillation(qber=0.0)
        self.assertEqual(distiller.distilled_length(100), 100)
        distiller2 = KeyDistillation(qber=0.2)
        self.assertLess(distiller2.distilled_length(100), 100)
        with self.assertRaises(QKDError):
            distiller.distilled_length(0)


if __name__ == "__main__":
    unittest.main()
