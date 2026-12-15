"""Tests for capri_runtime.introspection_debug - four-phase self-debug loop."""
from __future__ import annotations

import unittest

from capri_runtime.introspection_debug import (
    DebugReport,
    DebugResult,
    DebugSession,
    FailurePattern,
    IntrospectionError,
    classify_failure,
)


class ClassifyTests(unittest.TestCase):

    def test_loop(self) -> None:
        self.assertIs(classify_failure(repeated_tool_calls=3), FailurePattern.LOOP)
        self.assertIs(classify_failure(repeated_tool_calls=10), FailurePattern.LOOP)

    def test_context_overflow(self) -> None:
        self.assertIs(classify_failure(context_pressure=True), FailurePattern.CONTEXT_OVERFLOW)

    def test_connection_refused(self) -> None:
        self.assertIs(classify_failure(error="ECONNREFUSED"), FailurePattern.CONNECTION_REFUSED)
        self.assertIs(classify_failure(error="request timed out"), FailurePattern.CONNECTION_REFUSED)
        self.assertIs(classify_failure(connection_error=True), FailurePattern.CONNECTION_REFUSED)

    def test_quota_exhaustion(self) -> None:
        self.assertIs(classify_failure(quota_exhausted=True), FailurePattern.QUOTA_EXHAUSTION)
        self.assertIs(classify_failure(error="HTTP 429 rate limited"), FailurePattern.QUOTA_EXHAUSTION)

    def test_stale_file(self) -> None:
        self.assertIs(classify_failure(stale_state=True), FailurePattern.STALE_FILE)
        self.assertIs(classify_failure(error="No such file or directory"), FailurePattern.STALE_FILE)

    def test_wrong_hypothesis(self) -> None:
        self.assertIs(classify_failure(tests_failing_after_fix=True), FailurePattern.WRONG_HYPOTHESIS)

    def test_unknown(self) -> None:
        self.assertIs(classify_failure(), FailurePattern.UNKNOWN)

    def test_priority_loop_first(self) -> None:
        self.assertIs(
            classify_failure(repeated_tool_calls=3, context_pressure=True,
                             error="ECONNREFUSED"),
            FailurePattern.LOOP,
        )


class DebugReportTests(unittest.TestCase):

    def test_valid(self) -> None:
        r = DebugReport("s", "goal", "", FailurePattern.LOOP, "cause",
                        "action", DebugResult.SUCCESS, "evidence", "follow-up")
        self.assertEqual(r.pattern, FailurePattern.LOOP)

    def test_invalid_pattern_rejected(self) -> None:
        with self.assertRaises(IntrospectionError):
            DebugReport("s", "goal", "", "loop", "cause", "action",
                        DebugResult.SUCCESS, "e", "f")

    def test_invalid_result_rejected(self) -> None:
        with self.assertRaises(IntrospectionError):
            DebugReport("s", "goal", "", FailurePattern.LOOP, "cause",
                        "action", "done", "e", "f")


class DebugSessionTests(unittest.TestCase):

    def test_record_and_retrieve(self) -> None:
        sess = DebugSession("sess")
        r = sess.report(goal="build client", pattern=FailurePattern.CONNECTION_REFUSED,
                        result=DebugResult.SUCCESS)
        self.assertEqual(sess.count(), 1)
        self.assertEqual(sess.reports(), (r,))

    def test_bounded_fifo(self) -> None:
        sess = DebugSession("s", max_size=2)
        for i in range(4):
            sess.report(goal=f"g{i}", pattern=FailurePattern.UNKNOWN,
                        result=DebugResult.BLOCKED)
        self.assertEqual(sess.count(), 2)
        self.assertEqual([r.goal for r in sess.reports()], ["g2", "g3"])

    def test_invalid_session_rejected(self) -> None:
        with self.assertRaises(IntrospectionError):
            DebugSession("")

    def test_invalid_max_size_rejected(self) -> None:
        with self.assertRaises(IntrospectionError):
            DebugSession("s", max_size=0)
        with self.assertRaises(IntrospectionError):
            DebugSession("s", max_size=100)

    def test_invalid_report_args_rejected(self) -> None:
        sess = DebugSession("s")
        with self.assertRaises(IntrospectionError):
            sess.report(goal="g", pattern="loop")
        with self.assertRaises(IntrospectionError):
            sess.report(goal="g", result="done")


if __name__ == "__main__":
    unittest.main()
