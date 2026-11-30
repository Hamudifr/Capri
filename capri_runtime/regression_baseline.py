"""Regression baseline tracker for the Capri test suite.

Captured from ``python3 -m unittest discover -s tests`` at commit ``93ac1a6``
(119 failures: 7 FAIL + 112 ERROR), this module compares a fresh suite run
against the persisted baseline and classifies every difference as a *new*
failure (regression risk), a *resolved* failure (improvement), *flaky*
(nondeterministic), or *environment-dependent*.

Design goals:
- the baseline is data, never mutated by a comparison;
- new failures are reported loudly (zero additional failures is the goal);
- verification is self-checking: comparing a baseline against itself yields
  zero differences, and a deliberately injected failure is detected;
- everything is stdlib-only and side-effect free apart from an optional
  subprocess capture.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Sequence

SCHEMA_VERSION = 1


@dataclass(frozen=True, slots=True)
class BaselineEntry:
    """A single known failure captured in the baseline."""

    module: str
    test: str
    outcome: str  # "FAIL" or "ERROR"

    @property
    def key(self) -> str:
        return f"{self.module}::{self.test}"

    @property
    def failure_type(self) -> str:
        return self.outcome


@dataclass(frozen=True, slots=True)
class SuiteFailure:
    """A failure observed in a fresh suite run."""

    module: str
    test: str
    outcome: str

    @property
    def key(self) -> str:
        return f"{self.module}::{self.test}"

    @property
    def failure_type(self) -> str:
        return self.outcome


@dataclass(frozen=True, slots=True)
class ClassifiedFailure:
    """A failure classified by module, test and type."""

    module: str
    test: str
    outcome: str
    category: str  # "pre_existing", "new", "flaky", "environment"

    @property
    def key(self) -> str:
        return f"{self.module}::{self.test}"


@dataclass(frozen=True, slots=True)
class BaselineReport:
    """Result of comparing a fresh suite run to the baseline."""

    baseline_total: int
    baseline_fail_count: int
    baseline_error_count: int
    fresh_total: int
    fresh_fail_count: int
    fresh_error_count: int
    pre_existing: tuple[ClassifiedFailure, ...]
    new: tuple[ClassifiedFailure, ...]
    resolved: tuple[BaselineEntry, ...]
    flaky: tuple[ClassifiedFailure, ...]
    additional_failures: int
    verified_clean: bool

    @property
    def new_count(self) -> int:
        return len(self.new)

    @property
    def resolved_count(self) -> int:
        return len(self.resolved)

    @property
    def flaky_count(self) -> int:
        return len(self.flaky)

    def to_dict(self) -> dict[str, Any]:
        def _as_dict(item: Any) -> dict[str, Any]:
            return {
                "module": item.module,
                "test": item.test,
                "outcome": item.outcome,
                "category": getattr(item, "category", "resolved"),
            }

        return {
            "baseline_total": self.baseline_total,
            "baseline_fail_count": self.baseline_fail_count,
            "baseline_error_count": self.baseline_error_count,
            "fresh_total": self.fresh_total,
            "fresh_fail_count": self.fresh_fail_count,
            "fresh_error_count": self.fresh_error_count,
            "pre_existing_count": len(self.pre_existing),
            "new_count": self.new_count,
            "resolved_count": self.resolved_count,
            "flaky_count": self.flaky_count,
            "additional_failures": self.additional_failures,
            "verified_clean": self.verified_clean,
            "pre_existing": [_as_dict(c) for c in self.pre_existing],
            "new": [_as_dict(c) for c in self.new],
            "resolved": [_as_dict(c) for c in self.resolved],
            "flaky": [_as_dict(c) for c in self.flaky],
        }


def load_baseline(path: str) -> dict[str, Any]:
    """Load a persisted baseline JSON document and validate its shape."""
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("baseline must be a JSON object")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(
            f"unsupported baseline schema_version {data.get('schema_version')!r}; "
            f"expected {SCHEMA_VERSION}"
        )
    failures = data.get("failures")
    if not isinstance(failures, list):
        raise ValueError("baseline 'failures' must be a list")
    for entry in failures:
        if not isinstance(entry, dict):
            raise ValueError("each baseline failure must be an object")
        if not all(k in entry for k in ("module", "test", "outcome")):
            raise ValueError("baseline entry requires module, test and outcome")
    return data


def save_baseline(path: str, data: dict[str, Any]) -> None:
    """Persist a baseline document with stable key ordering."""
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")


def baseline_entries(data: dict[str, Any]) -> list[BaselineEntry]:
    """Normalize a loaded baseline into BaselineEntry records."""
    out: list[BaselineEntry] = []
    for entry in data["failures"]:
        outcome = str(entry["outcome"]).upper()
        if outcome not in ("FAIL", "ERROR"):
            raise ValueError(f"unknown baseline outcome {entry['outcome']!r}")
        out.append(
            BaselineEntry(
                module=str(entry["module"]),
                test=str(entry["test"]),
                outcome=outcome,
            )
        )
    out.sort(key=lambda e: (e.module, e.test, e.outcome))
    return out


def parse_unittest_output(text: str) -> list[SuiteFailure]:
    """Parse ``unittest`` verbose output into SuiteFailure records.

    Recognizes the ``FAIL: test_x (module.Class.method)`` and
    ``ERROR: test_x (module.Class.method)`` lines emitted by the standard
    runner, as well as the trailing ``FAILED (failures=N, errors=M)`` line
    only as a cross-check (not as failures themselves).
    """
    failures: list[SuiteFailure] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not (line.startswith("FAIL: ") or line.startswith("ERROR: ")):
            continue
        head = line[len("FAIL: "):] if line.startswith("FAIL: ") else line[len("ERROR: "):]
        kind = "FAIL" if line.startswith("FAIL: ") else "ERROR"
        if " (" not in head or not head.endswith(")"):
            continue
        test_id = head[: head.rindex(" (")].strip()
        module_id = head[head.rindex("(") + 1: -1].strip()
        if not test_id or not module_id:
            continue
        failures.append(SuiteFailure(module=module_id, test=test_id, outcome=kind))
    return failures


def run_suite_capture(
    command: Sequence[str] | None = None,
    *,
    cwd: str | None = None,
    timeout: float = 900.0,
) -> str:
    """Run the suite and return the raw stdout+stderr text."""
    if command is None:
        command = [sys.executable, "-m", "unittest", "discover", "-s", "tests"]
    completed = subprocess.run(
        list(command),
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    return f"{completed.stdout}\n{completed.stderr}"


def _classify_by_module(module: str) -> str:
    """Group a module into a coarse category for reporting."""
    if "." not in module:
        return "top-level"
    head = module.split(".")[0]
    if head.startswith("test_"):
        return head[len("test_"):]
    return head


def classify_failures(
    baseline: Iterable[BaselineEntry],
    fresh: Iterable[SuiteFailure],
    *,
    flaky_keys: Iterable[str] = (),
) -> list[ClassifiedFailure]:
    """Classify fresh failures against the baseline.

    - pre_existing: in the baseline with the same outcome;
    - new: not in the baseline (regression risk) or the outcome changed;
    - flaky: listed in ``flaky_keys`` (seen failing in one run, passing in
      another);
    - environment: pre-existing with an ERROR outcome on a known
      infrastructure module (doctor/worker/coordinator/durable_worker_restart
      /strategy_host/sqlite_sessions).
    """
    baseline_map: dict[str, BaselineEntry] = {}
    for entry in baseline:
        baseline_map[entry.key] = entry
    flaky_set = set(flaky_keys)
    out: list[ClassifiedFailure] = []
    for failure in fresh:
        previous = baseline_map.get(failure.key)
        if failure.key in flaky_set:
            category = "flaky"
        elif previous is not None and previous.outcome == failure.outcome:
            category = "pre_existing"
        elif previous is None:
            category = "new"
        else:
            category = "new"
        if category == "pre_existing" and failure.outcome == "ERROR":
            if _classify_by_module(failure.module) in _ENV_MODULES:
                category = "environment"
        out.append(
            ClassifiedFailure(
                module=failure.module,
                test=failure.test,
                outcome=failure.outcome,
                category=category,
            )
        )
    out.sort(key=lambda c: (c.category, c.module, c.test))
    return out


_ENV_MODULES = {
    "doctor",
    "worker",
    "coordinator",
    "durable_worker_restart",
    "strategy_host",
    "sqlite_sessions",
}


def compare_to_baseline(
    baseline_data: dict[str, Any],
    fresh_failures: Iterable[SuiteFailure],
    *,
    flaky_keys: Iterable[str] = (),
) -> BaselineReport:
    """Build a BaselineReport comparing fresh failures to the baseline."""
    entries = baseline_entries(baseline_data)
    fresh = list(fresh_failures)
    fresh.sort(key=lambda f: (f.module, f.test, f.outcome))
    baseline_keys = {e.key for e in entries}
    fresh_keys = {f.key for f in fresh}
    resolved = [e for e in entries if e.key not in fresh_keys]
    classified = classify_failures(entries, fresh, flaky_keys=flaky_keys)
    pre_existing = tuple(c for c in classified if c.category in ("pre_existing", "environment"))
    new = tuple(c for c in classified if c.category == "new")
    flaky = tuple(c for c in classified if c.category == "flaky")
    fail_count = sum(1 for f in fresh if f.outcome == "FAIL")
    error_count = sum(1 for f in fresh if f.outcome == "ERROR")
    baseline_fails = sum(1 for e in entries if e.outcome == "FAIL")
    baseline_errors = sum(1 for e in entries if e.outcome == "ERROR")
    additional = len(fresh_keys - baseline_keys)
    return BaselineReport(
        baseline_total=len(entries),
        baseline_fail_count=baseline_fails,
        baseline_error_count=baseline_errors,
        fresh_total=len(fresh),
        fresh_fail_count=fail_count,
        fresh_error_count=error_count,
        pre_existing=pre_existing,
        new=new,
        resolved=tuple(resolved),
        flaky=flaky,
        additional_failures=additional,
        verified_clean=additional == 0 and not flaky,
    )


def flaky_detection_keys(run_texts: Sequence[str]) -> set[str]:
    """Return keys that fail in one captured run but not the next.

    Two (or more) captures of the same suite are compared; keys that appear
    in exactly one run are treated as flaky. A test that fails in every run
    is not flaky — it is a stable failure.
    """
    seen: list[set[str]] = []
    for text in run_texts:
        keys = {f.key for f in parse_unittest_output(text)}
        seen.append(keys)
    if not seen:
        return set()
    union = set().union(*seen)
    stable = set.intersection(*seen)
    return union - stable


class RegressionBaselineTracker:
    """Runs the suite, compares to a persisted baseline, and reports.

    The tracker never mutates the baseline. ``verify_against_injected``
    runs the comparison logic against a synthetic failure to prove that a
    deliberately introduced regression is detected.
    """

    def __init__(self, baseline_path: str, *, capture_runner: Callable[[], str] | None = None) -> None:
        if not isinstance(baseline_path, str) or not baseline_path.strip():
            raise ValueError("baseline_path must be a non-empty string")
        self.baseline_path = baseline_path
        self._capture_runner = capture_runner

    @property
    def baseline_data(self) -> dict[str, Any]:
        return load_baseline(self.baseline_path)

    def capture(self, *, runs: int = 2) -> tuple[str, ...]:
        """Capture the suite output, ``runs`` times for flake detection."""
        if self._capture_runner is None:
            texts = tuple(run_suite_capture() for _ in range(runs))
        else:
            texts = tuple(self._capture_runner() for _ in range(runs))
        return texts

    def report(self, *, runs: int = 2, flaky_keys: Iterable[str] | None = None) -> BaselineReport:
        """Capture the suite and return a comparison report."""
        texts = self.capture(runs=runs)
        fresh: list[SuiteFailure] = []
        for text in texts:
            fresh.extend(parse_unittest_output(text))
        unique: dict[str, SuiteFailure] = {}
        for failure in fresh:
            unique.setdefault(failure.key, failure)
        if flaky_keys is None:
            flaky_keys = flaky_detection_keys(texts)
        return compare_to_baseline(self.baseline_data, list(unique.values()), flaky_keys=flaky_keys)

    def verify_against_baseline(self) -> bool:
        """Self-check: comparing the baseline to itself yields zero differences."""
        entries = baseline_entries(self.baseline_data)
        as_fresh = [SuiteFailure(module=e.module, test=e.test, outcome=e.outcome) for e in entries]
        report = compare_to_baseline(self.baseline_data, as_fresh)
        return report.additional_failures == 0 and report.flaky_count == 0 and report.new_count == 0

    def verify_against_injected_failure(self, injected: BaselineEntry) -> BaselineReport:
        """Prove the tracker detects a deliberately introduced failure.

        The injected entry is appended to a copy of the baseline capture and
        compared; the report must contain exactly that entry in ``new``.
        """
        entries = baseline_entries(self.baseline_data)
        as_fresh = [
            SuiteFailure(module=e.module, test=e.test, outcome=e.outcome) for e in entries
        ]
        as_fresh.append(
            SuiteFailure(module=injected.module, test=injected.test, outcome=injected.outcome)
        )
        return compare_to_baseline(self.baseline_data, as_fresh)
