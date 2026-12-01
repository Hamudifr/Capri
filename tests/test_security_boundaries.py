"""Tests for capri_runtime.security_boundaries - trust-boundary validators."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from capri_runtime.security_boundaries import (
    SecurityBoundaryError,
    require_agent_id,
    require_env,
    validate_url,
    workspace_path,
)


class RequireAgentIdTests(unittest.TestCase):

    def test_valid(self) -> None:
        self.assertEqual(require_agent_id("agent-42_x"), "agent-42_x")
        self.assertEqual(require_agent_id("a", max_length=1), "a")

    def test_invalid_chars_rejected(self) -> None:
        for bad in ["", "-leading", "has space", "semi;colon", "dot.name", "slash/name"]:
            with self.assertRaises(SecurityBoundaryError):
                require_agent_id(bad)

    def test_oversize_rejected(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            require_agent_id("a" * 65)

    def test_max_length_boundary(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            require_agent_id("x", max_length=0)
        with self.assertRaises(SecurityBoundaryError):
            require_agent_id("x", max_length=65)

    def test_non_string_rejected(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            require_agent_id(123)


class RequireEnvTests(unittest.TestCase):

    def test_valid(self) -> None:
        self.assertEqual(require_env("KEY", {"KEY": "value"}), "value")

    def test_missing_rejected(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            require_env("MISSING", {})

    def test_whitespace_rejected(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            require_env("EMPTY", {"EMPTY": "   "})

    def test_invalid_name_rejected(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            require_env("", {})


class WorkspacePathTests(unittest.TestCase):

    def setUp(self) -> None:
        self._dir = tempfile.mkdtemp()
        self.ws = Path(self._dir).resolve(strict=True)
        (self.ws / "sub").mkdir(exist_ok=True)

    def test_valid_relative(self) -> None:
        self.assertEqual(
            workspace_path(self.ws, "file.txt"),
            (self.ws / "file.txt").resolve(strict=False),
        )

    def test_valid_nested(self) -> None:
        self.assertEqual(
            workspace_path(self.ws, "sub/nested.txt"),
            (self.ws / "sub" / "nested.txt").resolve(strict=False),
        )

    def test_absolute_rejected(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            workspace_path(self.ws, "/etc/passwd")

    def test_traversal_rejected(self) -> None:
        for p in ["../../etc/passwd", "sub/../../../etc", "../sibling"]:
            with self.assertRaises(SecurityBoundaryError):
                workspace_path(self.ws, p)

    def test_windows_unsafe_rejected(self) -> None:
        for p in ["CON", "nul.txt", "report.txt:ads", "trailing.", "trailing "]:
            with self.assertRaises(SecurityBoundaryError):
                workspace_path(self.ws, p)

    def test_invalid_workspace_rejected(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            workspace_path("not-a-path", "file.txt")


class ValidateUrlTests(unittest.TestCase):

    def test_valid_https(self) -> None:
        self.assertEqual(validate_url("https://example.com/path"), "https://example.com/path")

    def test_custom_scheme_allowlist(self) -> None:
        self.assertEqual(
            validate_url("http://example.com", allowed_schemes=("http", "https")),
            "http://example.com",
        )

    def test_disallowed_scheme_rejected(self) -> None:
        for u in ["http://example.com", "ftp://example.com"]:
            with self.assertRaises(SecurityBoundaryError):
                validate_url(u)

    def test_no_host_rejected(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            validate_url("https://")

    def test_embedded_credentials_rejected(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            validate_url("https://user:pass@example.com")

    def test_private_destinations_rejected(self) -> None:
        for u in ["https://localhost", "https://127.0.0.1", "https://10.0.0.1",
                  "https://192.168.1.1", "https://169.254.1.1",
                  "https://[::1]", "https://[fe80::1]"]:
            with self.assertRaises(SecurityBoundaryError):
                validate_url(u)

    def test_empty_schemes_rejected(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            validate_url("https://example.com", allowed_schemes=())

    def test_invalid_input_rejected(self) -> None:
        with self.assertRaises(SecurityBoundaryError):
            validate_url("")


if __name__ == "__main__":
    unittest.main()
