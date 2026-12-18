"""Tests for the deterministic module-coverage audit (S29)."""
from __future__ import annotations

import os
import tempfile
import unittest

from capri_runtime.coverage_audit import (
    audit_coverage,
    render_report,
)


class AuditHarness(unittest.TestCase):
    def setUp(self) -> None:
        self.root = tempfile.mkdtemp(prefix="capri-cov-")
        self.pkg = os.path.join(self.root, "pkg")
        self.tests = os.path.join(self.root, "tests")
        os.makedirs(self.pkg)
        os.makedirs(self.tests)

    def _write(self, path: str, content: str) -> str:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        return path

    def _module(self, name: str, source: str) -> str:
        return self._write(os.path.join(self.pkg, f"{name}.py"), source)

    def _test(self, name: str, source: str) -> str:
        return self._write(os.path.join(self.tests, f"{name}.py"), source)


class TestPublicSymbols(AuditHarness):
    def test_reads_all_when_present(self) -> None:
        self._module(
            "alpha",
            '__all__ = ["Alpha", "beta", "gamma"]\n\n'
            "class Alpha: ...\n\ndef beta(): ...\n",
        )
        report = audit_coverage(self.pkg, self.tests)
        mod = next(m for m in report.modules if m.module == "pkg.alpha")
        self.assertEqual(mod.public_symbols, ("Alpha", "beta", "gamma"))

    def test_falls_back_to_top_level_defs(self) -> None:
        self._module(
            "beta",
            "class Thing:\n    pass\n\ndef helper():\n    pass\n",
        )
        report = audit_coverage(self.pkg, self.tests)
        mod = next(m for m in report.modules if m.module == "pkg.beta")
        self.assertEqual(mod.public_symbols, ("Thing", "helper"))

    def test_no_public_symbols(self) -> None:
        self._module("gamma", "X = 1\n")
        report = audit_coverage(self.pkg, self.tests)
        mod = next(m for m in report.modules if m.module == "pkg.gamma")
        self.assertEqual(mod.public_symbols, ())


class TestCoverageMatching(AuditHarness):
    def test_module_import_reference_counts_as_covered(self) -> None:
        self._module("alpha", "class Alpha: ...\n")
        self._test("test_x", "from pkg.alpha import Alpha\n")
        report = audit_coverage(self.pkg, self.tests)
        mod = next(m for m in report.modules if m.module == "pkg.alpha")
        self.assertTrue(mod.covered)
        self.assertEqual(mod.covered_by, ("test_x.py",))

    def test_symbol_reference_counts_as_covered(self) -> None:
        self._module("beta", "class BetaThing: ...\n")
        self._test("test_y", "# uses BetaThing somewhere\nb = BetaThing()\n")
        report = audit_coverage(self.pkg, self.tests)
        mod = next(m for m in report.modules if m.module == "pkg.beta")
        self.assertTrue(mod.covered)

    def test_no_reference_is_uncovered(self) -> None:
        self._module("gamma", "class Gamma: ...\n")
        self._test("test_z", "import os\n")
        report = audit_coverage(self.pkg, self.tests)
        mod = next(m for m in report.modules if m.module == "pkg.gamma")
        self.assertFalse(mod.covered)
        self.assertEqual(mod.covered_by, ())

    def test_ignores_substring_false_positive(self) -> None:
        # A symbol name that only appears as a substring of another token
        # must not count as a reference.
        self._module("delta", "class Delta: ...\n")
        self._test("test_d", "x = DeltaExtra\n")  # DeltaExtra != Delta
        report = audit_coverage(self.pkg, self.tests)
        mod = next(m for m in report.modules if m.module == "pkg.delta")
        self.assertFalse(mod.covered)

    def test_generic_symbol_is_not_coverage_evidence(self) -> None:
        # LL-09: a module whose only public symbol is a generic name like
        # ``main`` must NOT be flagged covered just because a test uses the
        # word "main" without importing the module.
        self._module("cli", "def main(): ...\n")
        self._test("test_c", "result = main()\n")  # uses "main" but not pkg.cli
        report = audit_coverage(self.pkg, self.tests)
        mod = next(m for m in report.modules if m.module == "pkg.cli")
        self.assertFalse(mod.covered)

    def test_generic_symbol_covered_via_dotted_import(self) -> None:
        # A generic symbol is strong evidence once the module is imported.
        self._module("cli2", "def main(): ...\n")
        self._test("test_c2", "from pkg.cli2 import main\n")
        report = audit_coverage(self.pkg, self.tests)
        mod = next(m for m in report.modules if m.module == "pkg.cli2")
        self.assertTrue(mod.covered)

    def test_distinctive_symbol_still_counts(self) -> None:
        self._module("tool", "def run_doctor(): ...\n")
        self._test("test_t", "run_doctor()\n")
        report = audit_coverage(self.pkg, self.tests)
        mod = next(m for m in report.modules if m.module == "pkg.tool")
        self.assertTrue(mod.covered)

    def test_nested_package_module(self) -> None:
        nested = os.path.join(self.pkg, "sub")
        os.makedirs(nested)
        self._write(os.path.join(nested, "deep.py"), "class Deep: ...\n")
        self._test("test_n", "from pkg.sub.deep import Deep\n")
        report = audit_coverage(self.pkg, self.tests)
        mod = next(m for m in report.modules if m.module == "pkg.sub.deep")
        self.assertTrue(mod.covered)

    def test_skips_init_and_pycache(self) -> None:
        self._write(os.path.join(self.pkg, "__init__.py"), "from .alpha import Alpha\n")
        self._module("alpha", "class Alpha: ...\n")
        report = audit_coverage(self.pkg, self.tests)
        names = {m.module for m in report.modules}
        self.assertNotIn("pkg", names)  # __init__ excluded
        self.assertIn("pkg.alpha", names)


class TestReport(AuditHarness):
    def test_report_fields(self) -> None:
        self._module("alpha", "class Alpha: ...\n")
        self._test("test_a", "from pkg.alpha import Alpha\n")
        report = audit_coverage(self.pkg, self.tests)
        self.assertEqual(report.total, 1)
        self.assertEqual(report.covered_count, 1)
        self.assertEqual(report.uncovered, ())

    def test_uncovered_listing(self) -> None:
        self._module("alpha", "class Alpha: ...\n")
        self._module("beta", "class Beta: ...\n")
        report = audit_coverage(self.pkg, self.tests)
        self.assertEqual(report.covered_count, 0)
        self.assertEqual(
            {m.module for m in report.uncovered}, {"pkg.alpha", "pkg.beta"}
        )

    def test_render_report_includes_status(self) -> None:
        self._module("alpha", "class Alpha: ...\n")
        self._test("test_a", "from pkg.alpha import Alpha\n")
        report = audit_coverage(self.pkg, self.tests)
        text = render_report(report)
        self.assertIn("[covered] pkg.alpha", text)
        self.assertIn("1/1 modules", text)

    def test_render_report_flags_uncovered(self) -> None:
        self._module("beta", "class Beta: ...\n")
        report = audit_coverage(self.pkg, self.tests)
        text = render_report(report)
        self.assertIn("[UNCOVERED] pkg.beta", text)
        self.assertIn("Uncovered modules", text)


class TestDeterminism(AuditHarness):
    def test_output_is_sorted_and_stable(self) -> None:
        for name in ("zeta", "alpha", "mid"):
            self._module(name, f"class {name.title()}: ...\n")
        first = audit_coverage(self.pkg, self.tests)
        second = audit_coverage(self.pkg, self.tests)
        self.assertEqual(
            [m.module for m in first.modules], [m.module for m in second.modules]
        )
        self.assertEqual(
            [m.module for m in first.modules],
            ["pkg.alpha", "pkg.mid", "pkg.zeta"],
        )


if __name__ == "__main__":
    unittest.main()
