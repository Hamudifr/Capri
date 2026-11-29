"""Tests for the bounded retry policy."""
from __future__ import annotations

import random
import unittest

from capri_runtime.retry_policy import (
    RetryOutcome,
    RetryPolicy,
    RetryPolicyError,
    default_retryable,
    retry_call,
    retryable_exceptions,
)


class TimeoutError_(Exception):
    pass


class ValueError_(Exception):
    pass


class PolicyValidationTests(unittest.TestCase):
    def test_default_policy_valid(self) -> None:
        p = RetryPolicy()
        self.assertEqual(p.max_attempts, 3)

    def test_invalid_max_attempts(self) -> None:
        with self.assertRaises(RetryPolicyError):
            RetryPolicy(max_attempts=0)
        with self.assertRaises(RetryPolicyError):
            RetryPolicy(max_attempts=True)  # bool

    def test_invalid_delays(self) -> None:
        with self.assertRaises(RetryPolicyError):
            RetryPolicy(base_delay=-1)
        with self.assertRaises(RetryPolicyError):
            RetryPolicy(max_delay=1.0, base_delay=2.0)

    def test_invalid_jitter(self) -> None:
        with self.assertRaises(RetryPolicyError):
            RetryPolicy(jitter=1.5)

    def test_invalid_retryable(self) -> None:
        with self.assertRaises(RetryPolicyError):
            RetryPolicy(retryable="not-callable")  # type: ignore[arg-type]


class DelayTests(unittest.TestCase):
    def test_exponential_backoff_no_jitter(self) -> None:
        p = RetryPolicy(base_delay=0.5, max_delay=8.0, jitter=0.0)
        self.assertEqual(p.delay_for(1), 0.5)
        self.assertEqual(p.delay_for(2), 1.0)
        self.assertEqual(p.delay_for(3), 2.0)

    def test_max_delay_cap(self) -> None:
        p = RetryPolicy(base_delay=2.0, max_delay=3.0, jitter=0.0)
        self.assertEqual(p.delay_for(1), 2.0)
        self.assertEqual(p.delay_for(2), 3.0)  # 4.0 capped to 3.0
        self.assertEqual(p.delay_for(3), 3.0)

    def test_jitter_reduces_delay(self) -> None:
        p = RetryPolicy(base_delay=1.0, max_delay=10.0, jitter=0.5)
        rng = random.Random(0)
        for _ in range(20):
            d = p.delay_for(1, rng=rng)
            self.assertGreaterEqual(d, 0.5)
            self.assertLessEqual(d, 1.0)

    def test_invalid_attempt(self) -> None:
        p = RetryPolicy()
        with self.assertRaises(RetryPolicyError):
            p.delay_for(0)


class RetryCallTests(unittest.TestCase):
    def test_success_first_attempt(self) -> None:
        calls = {"n": 0}
        def ok():
            calls["n"] += 1
            return "done"
        result, outcome = retry_call(ok, RetryPolicy(max_attempts=3))
        self.assertEqual(result, "done")
        self.assertTrue(outcome.succeeded)
        self.assertEqual(outcome.attempts, 1)
        self.assertEqual(outcome.total_delay, 0.0)

    def test_success_after_retries(self) -> None:
        calls = {"n": 0}
        def flaky():
            calls["n"] += 1
            if calls["n"] < 3:
                raise TimeoutError_("boom")
            return "ok"
        result, outcome = retry_call(flaky, RetryPolicy(max_attempts=5))
        self.assertEqual(result, "ok")
        self.assertEqual(outcome.attempts, 3)
        # Two retries: delays before attempt 2 and 3.
        self.assertAlmostEqual(outcome.total_delay, 0.5 + 1.0, places=6)

    def test_exhausts_attempts_raises_last(self) -> None:
        def always_fail():
            raise TimeoutError_("still failing")
        with self.assertRaises(TimeoutError_):
            retry_call(always_fail, RetryPolicy(max_attempts=3))

    def test_non_retryable_propagates_immediately(self) -> None:
        calls = {"n": 0}
        def bad():
            calls["n"] += 1
            raise ValueError_("not transient")
        pred = retryable_exceptions((TimeoutError_,))
        with self.assertRaises(ValueError_):
            retry_call(bad, RetryPolicy(max_attempts=5, retryable=pred))
        self.assertEqual(calls["n"], 1)  # no retries

    def test_custom_retryable_predicate(self) -> None:
        pred = retryable_exceptions((TimeoutError_,))
        calls = {"n": 0}
        def mixed():
            calls["n"] += 1
            if calls["n"] == 1:
                raise TimeoutError_("retry me")
            raise ValueError_("do not retry")
        with self.assertRaises(ValueError_):
            retry_call(mixed, RetryPolicy(max_attempts=5, retryable=pred))
        self.assertEqual(calls["n"], 2)  # retried once, then ValueError propagated

    def test_clock_observes_delays(self) -> None:
        observed: list[float] = []
        def flaky():
            if len(observed) < 1:
                raise TimeoutError_("x")
            return "ok"
        result, outcome = retry_call(
            flaky, RetryPolicy(max_attempts=3),
            clock=lambda d: observed.append(d),
        )
        self.assertEqual(result, "ok")
        self.assertEqual(len(observed), 1)
        self.assertAlmostEqual(observed[0], 0.5, places=6)

    def test_deterministic_with_seeded_rng(self) -> None:
        def make_flaky():
            state = {"n": 0}
            def flaky():
                state["n"] += 1
                if state["n"] <= 2:
                    raise TimeoutError_("x")
                return "ok"
            return flaky
        # Deterministic: same seeded rng -> same total (jittered) delay.
        _, o1 = retry_call(make_flaky(), RetryPolicy(base_delay=1.0, jitter=0.5),
                           rng=random.Random(7))
        _, o2 = retry_call(make_flaky(), RetryPolicy(base_delay=1.0, jitter=0.5),
                           rng=random.Random(7))
        self.assertEqual(o1.total_delay, o2.total_delay)
        self.assertGreater(o1.total_delay, 0.0)

    def test_outcome_validation(self) -> None:
        with self.assertRaises(RetryPolicyError):
            RetryOutcome("not-bool", 1, 0.0, "")


class PredicateTests(unittest.TestCase):
    def test_default_retryable_heuristic(self) -> None:
        self.assertTrue(default_retryable(TimeoutError_("x")))
        self.assertTrue(default_retryable(ValueError_("x")) is False)

    def test_retryable_exceptions_empty_rejected(self) -> None:
        with self.assertRaises(RetryPolicyError):
            retryable_exceptions(())

    def test_retryable_exceptions_invalid_entry(self) -> None:
        with self.assertRaises(RetryPolicyError):
            retryable_exceptions(("not-a-type",))  # type: ignore[list-item]


if __name__ == "__main__":
    unittest.main()
