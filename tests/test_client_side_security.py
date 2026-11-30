"""Tests for S97 — client-side / browser security."""

from __future__ import annotations

import unittest

from capri_runtime.client_side_security import (
    CSPVerdict,
    CSPDirective,
    CSPPolicy,
    DomAnalysis,
    FramingPolicy,
    FramingVerdict,
    SandboxFlags,
    SandboxVerdict,
    ScriptTrust,
    ScriptVerdict,
    WebStorage,
    analyze_dom,
    check_framing,
    check_sandbox,
    evaluate_csp,
    evaluate_scripts,
    evaluate_storage,
)


class TestCSP(unittest.TestCase):
    def _policy(self) -> CSPPolicy:
        policy = CSPPolicy()
        policy.add(CSPDirective("script-src", ("'self'",)))
        return policy

    def test_self_allowed(self) -> None:
        verdict: CSPVerdict = evaluate_csp(
            self._policy(), "script", "app.example.com")
        self.assertTrue(verdict.allowed)

    def test_external_blocked(self) -> None:
        verdict = evaluate_csp(self._policy(), "script", "evil.com")
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.violated_directive, "script-src")

    def test_directive_missing(self) -> None:
        verdict = evaluate_csp(CSPPolicy(), "script", "evil.com")
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "directive-missing")

    def test_inline_blocked(self) -> None:
        verdict = evaluate_csp(self._policy(), "script", "", inline=True)
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "inline-blocked")

    def test_no_governing_directive(self) -> None:
        verdict = evaluate_csp(self._policy(), "audio", "x.com")
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "no-directive-governs-type")


class TestSandbox(unittest.TestCase):
    def test_fully_sandboxed(self) -> None:
        verdict: SandboxVerdict = check_sandbox(SandboxFlags())
        self.assertTrue(verdict.sandboxed)
        self.assertEqual(verdict.reason, "fully-sandboxed")

    def test_escape_risk(self) -> None:
        verdict = check_sandbox(SandboxFlags(allow_scripts=True,
                                             allow_same_origin=True))
        self.assertEqual(verdict.reason, "sandboxed-but-escape-risk")

    def test_permissions(self) -> None:
        verdict = check_sandbox(SandboxFlags(allow_scripts=True))
        self.assertEqual(verdict.reason, "sandboxed-with-permissions")


class TestStorage(unittest.TestCase):
    def test_sensitive_in_localstorage(self) -> None:
        storage = WebStorage("localStorage")
        storage.add("token", "abc123")
        verdict = evaluate_storage(storage, {"token", "password"})
        self.assertTrue(verdict.risky)
        self.assertEqual(verdict.sensitive_keys, ["token"])

    def test_sensitive_in_sessionstorage_ok(self) -> None:
        storage = WebStorage("sessionStorage")
        storage.add("token", "abc123")
        verdict = evaluate_storage(storage, {"token"})
        self.assertFalse(verdict.risky)


class TestFraming(unittest.TestCase):
    def test_denied(self) -> None:
        verdict: FramingVerdict = check_framing(
            FramingPolicy(), "evil.com")
        self.assertTrue(verdict.safe)
        self.assertEqual(verdict.reason, "framing-denied")

    def test_xfo_deny(self) -> None:
        verdict = check_framing(
            FramingPolicy(allow_framing=True, x_frame_options="DENY"),
            "example.com")
        self.assertFalse(verdict.safe)

    def test_sameorigin(self) -> None:
        verdict = check_framing(
            FramingPolicy(allow_framing=True, x_frame_options="SAMEORIGIN"),
            "app.example.com")
        self.assertTrue(verdict.safe)

    def test_allowlist(self) -> None:
        verdict = check_framing(
            FramingPolicy(allow_framing=True,
                          allowed_origins=frozenset({"trusted.com"})),
            "trusted.com")
        self.assertTrue(verdict.safe)
        verdict2 = check_framing(
            FramingPolicy(allow_framing=True,
                          allowed_origins=frozenset({"trusted.com"})),
            "evil.com")
        self.assertFalse(verdict2.safe)


class TestDom(unittest.TestCase):
    def test_dangerous_flow(self) -> None:
        analysis: DomAnalysis = analyze_dom(
            "var q = location.search; el.innerHTML = q;")
        self.assertTrue(analysis.risky)
        self.assertIn("innerHTML", analysis.dangerous_sinks)
        self.assertIn("location.search", analysis.untrusted_sources)

    def test_safe_code(self) -> None:
        analysis = analyze_dom("el.textContent = 'hello';")
        self.assertFalse(analysis.risky)


class TestScripts(unittest.TestCase):
    def test_allowlisted_with_sri(self) -> None:
        script = ScriptTrust("https://cdn.example.com/a.js",
                             "cdn.example.com", allowed=True,
                             sri_hash="sha384-abc")
        verdict: ScriptVerdict = evaluate_scripts(
            script, frozenset({"cdn.example.com"}))
        self.assertTrue(verdict.trusted)

    def test_origin_blocked(self) -> None:
        script = ScriptTrust("https://evil.com/a.js", "evil.com",
                             allowed=True, sri_hash="sha384-abc")
        verdict = evaluate_scripts(script, frozenset({"cdn.example.com"}))
        self.assertFalse(verdict.trusted)

    def test_missing_sri(self) -> None:
        script = ScriptTrust("https://cdn.example.com/a.js",
                             "cdn.example.com")
        verdict = evaluate_scripts(script, frozenset({"cdn.example.com"}))
        self.assertFalse(verdict.trusted)
        self.assertEqual(verdict.reason, "missing-sri-hash")


if __name__ == "__main__":
    unittest.main()
