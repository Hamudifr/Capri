"""Tests for the coverage-audit CLI entry point (S30)."""
from __future__ import annotations

import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from capri_runtime.coverage_audit_cli import main


class CoverageCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = tempfile.mkdtemp(prefix="capri-cli-")
        self.pkg = os.path.join(self.root, "pkg")
        os.makedirs(self.pkg)
        self.tests = os.path.join(self.root, "tests")
        os.makedirs(self.tests)

    def _write(self, path: str, content: str) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)

    def _module(self, name: str, source: str) -> None:
        self._write(os.path.join(self.pkg, f"{name}.py"), source)

    def _test(self, name: str, source: str) -> None:
        self._write(os.path.join(self.tests, f"{name}.py"), source)

    def test_empty_package_list_returns_zero(self) -> None:
        with redirect_stdout(io.StringIO()):
            code = main(packages=(), tests_dir=self.tests)
        self.assertEqual(code, 0)

    def test_covered_package_returns_zero(self) -> None:
        self._module("alpha", "class Alpha: ...\n")
        self._test("test_a", "from pkg.alpha import Alpha\n")
        with redirect_stdout(io.StringIO()):
            code = main(packages=(self.pkg,), tests_dir=self.tests)
        self.assertEqual(code, 0)

    def test_uncovered_package_returns_one(self) -> None:
        self._module("beta", "class Beta: ...\n")  # no test references it
        with redirect_stdout(io.StringIO()):
            code = main(packages=(self.pkg,), tests_dir=self.tests)
        self.assertEqual(code, 1)

    def test_mixed_packages_return_one_if_any_uncovered(self) -> None:
        covered = os.path.join(self.root, "covered")
        os.makedirs(covered)
        self._write(os.path.join(covered, "ok.py"), "class Ok: ...\n")
        self._test("test_ok", "from covered.ok import Ok\n")
        self._module("beta", "class Beta: ...\n")  # uncovered
        with redirect_stdout(io.StringIO()):
            code = main(packages=(covered, self.pkg), tests_dir=self.tests)
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
