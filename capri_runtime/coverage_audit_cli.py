"""Command-line entry point for the Capri module-coverage audit.

Audits every Capri Python package against the test suite and exits non-zero if
any module is unreferenced by tests, so it can serve as a CI/pre-push gate
(see ``make coverage``). Motivated by learnings LL-08 and LL-09.
"""
from __future__ import annotations

import sys

from .coverage_audit import audit_coverage, render_report

_PACKAGES = ("capri_core", "capri_runtime", "research", "integrations")


def main(
    argv: list[str] | None = None,
    *,
    packages: tuple[str, ...] = _PACKAGES,
    tests_dir: str = "tests",
) -> int:
    exit_code = 0
    for package in packages:
        report = audit_coverage(package, tests_dir)
        print(render_report(report))
        print()
        if report.uncovered:
            exit_code = 1
    if exit_code == 0:
        print("coverage: all audited packages fully referenced by tests")
    else:
        print("coverage: uncovered modules present (see above)", file=sys.stderr)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
