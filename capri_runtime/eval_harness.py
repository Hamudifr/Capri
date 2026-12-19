"""Eval harness: measure Capri evolution honestly.

Stdlib-only. Three deterministic components:

1. Task records with agent/task attribution, estimated and actual tokens
   (actual is ``None`` when unavailable -- never invented), success state,
   and duration. Summaries charge all attempts to actual tokens per verified
   success; estimates remain separate and never masquerade as actual usage.
2. A retrieval benchmark over a fixture corpus: precision/recall@k for any
   search callable, deterministic given the callable.
3. Quality gates over report text: waiver-honesty strings, evidence links,
   and fake-closure markers, as explicit eval cases.

Reports render as JSON-serializable dicts and Markdown. Unavailable fields
stay ``None``/``unavailable`` in both -- honesty is the point.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Iterable, Mapping, Optional, Sequence

try:  # Reuse the runtime estimator when present; degrade honestly.
    from .token_estimate import estimate_text_tokens
except Exception:  # pragma: no cover - standalone use
    estimate_text_tokens = None  # type: ignore[assignment]


def estimate_tokens(text: str) -> Optional[int]:
    """Estimated tokens, or None when no estimator is available."""
    if estimate_text_tokens is None:
        return None
    return int(estimate_text_tokens(text))


@dataclass(frozen=True)
class TaskRecord:
    agent_id: str
    task_id: str
    task_type: str
    success: bool
    duration_seconds: Optional[float] = None
    tokens_estimated: Optional[int] = None
    tokens_actual: Optional[int] = None  # None = unavailable, never guessed
    evidence: tuple[str, ...] = ()
    case_id: Optional[str] = None  # repeated-trial grouping for pass^k
    input_tokens_actual: Optional[int] = None
    output_tokens_actual: Optional[int] = None
    cache_read_tokens_actual: Optional[int] = None
    cache_write_tokens_actual: Optional[int] = None
    reasoning_tokens_actual: Optional[int] = None
    uncached_input_tokens_actual: Optional[int] = None

    def __post_init__(self) -> None:
        if not self.agent_id or not self.task_id or not self.task_type:
            raise ValueError("agent_id, task_id and task_type are required")
        for name in (
            "tokens_estimated", "tokens_actual", "input_tokens_actual",
            "output_tokens_actual", "cache_read_tokens_actual",
            "cache_write_tokens_actual", "reasoning_tokens_actual",
            "uncached_input_tokens_actual",
        ):
            value = getattr(self, name)
            if value is not None and value < 0:
                raise ValueError(f"{name} must be >= 0 or None")
        if self.duration_seconds is not None and self.duration_seconds < 0:
            raise ValueError("duration_seconds must be >= 0 or None")

    @property
    def tokens_used(self) -> Optional[int]:
        """Actual tokens preferred; estimate as fallback; else None."""
        if self.tokens_actual is not None:
            return self.tokens_actual
        return self.tokens_estimated

    @property
    def tokens_source(self) -> str:
        if self.tokens_actual is not None:
            return "actual"
        if self.tokens_estimated is not None:
            return "estimated"
        return "unavailable"


def summarize_tasks(records: Iterable[TaskRecord]) -> dict[str, Any]:
    """Tokens per successful task, overall and by type. Honest denominators."""
    rows = list(records)
    by_type: dict[str, dict[str, Any]] = {}
    for task_type in sorted({r.task_type for r in rows}):
        group = [r for r in rows if r.task_type == task_type]
        by_type[task_type] = _summarize_group(group)
    return {"overall": _summarize_group(rows), "by_type": by_type}


def _summarize_group(rows: list[TaskRecord]) -> dict[str, Any]:
    successes = [r for r in rows if r.success]
    measured = [r for r in rows if r.tokens_used is not None]
    total_tokens = sum(r.tokens_used or 0 for r in measured)
    actual_measured = [r for r in rows if r.tokens_actual is not None]
    total_actual_tokens = sum(r.tokens_actual or 0 for r in actual_measured)
    all_attempts_measured = len(measured) == len(rows)
    all_attempts_actual_measured = len(actual_measured) == len(rows)
    component_fields = (
        "input_tokens_actual", "output_tokens_actual",
        "cache_read_tokens_actual", "cache_write_tokens_actual",
        "reasoning_tokens_actual", "uncached_input_tokens_actual",
    )
    components = {}
    for name in component_fields:
        values = [getattr(r, name) for r in rows]
        components[name.removesuffix("_actual")] = (
            sum(values) if rows and all(v is not None for v in values) else None
        )
    return {
        "tasks": len(rows),
        "attempts": len(rows),
        "successes": len(successes),
        "verified_successes": len(successes),
        "failures": len(rows) - len(successes),
        "success_rate": (len(successes) / len(rows)) if rows else None,
        "measured_attempts": len(measured),
        "unmeasured_attempts": len(rows) - len(measured),
        "measured_successes": sum(1 for r in successes if r.tokens_used is not None),
        "unmeasured_successes": sum(1 for r in successes if r.tokens_used is None),
        "tokens_total_measured": total_tokens if measured else None,
        "tokens_total_complete": total_tokens if all_attempts_measured else None,
        "tokens_total_actual_all_attempts": total_actual_tokens if actual_measured else None,
        "tokens_total_actual_complete": (
            total_actual_tokens if all_attempts_actual_measured else None
        ),
        "actual_usage_complete": all_attempts_actual_measured,
        "tokens_per_verified_success": (
            total_actual_tokens / len(successes)
            if all_attempts_actual_measured and successes else None
        ),
        "tokens_per_successful_task": (
            total_actual_tokens / len(successes)
            if all_attempts_actual_measured and successes else None
        ),
        "usage_components_complete": bool(rows) and all(
            all(getattr(r, name) is not None for name in component_fields)
            for r in rows
        ),
        "usage_components": components,
        "tokens_sources": {
            source: sum(1 for r in rows if r.tokens_source == source)
            for source in ("actual", "estimated", "unavailable")
        },
    }



def reliability(records: Iterable[TaskRecord], *, ks: Sequence[int] = (1, 2, 3, 5)) -> dict[str, Any]:
    """pass^k reliability (tau-bench pattern, adapted): fraction of cases
    whose first k trials ALL succeed. Cases are grouped by case_id
    (fallback task_id); a case counts toward pass^k only with >=k trials,
    so denominators stay honest. pass@1 is mean per-trial success."""
    if any(k <= 0 for k in ks):
        raise ValueError("ks must be positive")
    groups: dict[str, list[bool]] = {}
    for r in records:
        groups.setdefault(r.case_id or r.task_id, []).append(r.success)
    trials = sum(len(v) for v in groups.values())
    out: dict[str, Any] = {
        "cases": len(groups), "trials": trials,
        "pass_at_1": (sum(sum(v) for v in groups.values()) / trials) if trials else None,
        "pass_pow_k": {},
    }
    for k in ks:
        eligible = [v for v in groups.values() if len(v) >= k]
        out["pass_pow_k"][str(k)] = {
            "eligible_cases": len(eligible),
            "value": (sum(1 for v in eligible if all(v[:k])) / len(eligible)) if eligible else None,
        }
    return out


def regression_gate(baseline: Mapping[str, bool], candidate: Mapping[str, bool]) -> dict[str, Any]:
    """FAIL_TO_PASS / PASS_TO_PASS (SWE-bench pattern, adapted).
    Only cases present in both runs count; new/missing cases are listed,
    never silently treated as pass or fail."""
    common = sorted(set(baseline) & set(candidate))
    f2p = [c for c in common if not baseline[c] and candidate[c]]
    p2p = [c for c in common if baseline[c] and candidate[c]]
    regressed = [c for c in common if baseline[c] and not candidate[c]]
    still_failing = [c for c in common if not baseline[c] and not candidate[c]]
    return {
        "common_cases": len(common),
        "fail_to_pass": f2p, "pass_to_pass": p2p,
        "regressed": regressed, "still_failing": still_failing,
        "new_cases": sorted(set(candidate) - set(baseline)),
        "missing_cases": sorted(set(baseline) - set(candidate)),
        "gate_passed": not regressed,
    }

# --- Retrieval benchmark -------------------------------------------------

@dataclass(frozen=True)
class RetrievalCase:
    query: str
    expected_ids: frozenset[str]


def retrieval_benchmark(
    search: Callable[[str, int], Sequence[str]],
    cases: Sequence[RetrievalCase],
    *,
    k: int = 5,
) -> dict[str, Any]:
    """Precision/recall@k for a search callable returning ranked ids."""
    if k <= 0:
        raise ValueError("k must be positive")
    per_case = []
    for case in cases:
        hits = list(search(case.query, k))[:k]
        relevant = [h for h in hits if h in case.expected_ids]
        per_case.append(
            {
                "query": case.query,
                "hits": hits,
                "precision_at_k": len(relevant) / k,
                "recall_at_k": (
                    len(set(relevant)) / len(case.expected_ids)
                    if case.expected_ids
                    else None
                ),
            }
        )
    recalls = [c["recall_at_k"] for c in per_case if c["recall_at_k"] is not None]
    return {
        "k": k,
        "cases": len(per_case),
        "mean_precision_at_k": (
            sum(c["precision_at_k"] for c in per_case) / len(per_case)
            if per_case
            else None
        ),
        "mean_recall_at_k": (sum(recalls) / len(recalls)) if recalls else None,
        "per_case": per_case,
    }


def keyword_search(corpus: Mapping[str, str]) -> Callable[[str, int], list[str]]:
    """Deterministic fixture search: term-overlap ranking, id tie-break."""

    def search(query: str, k: int) -> list[str]:
        terms = set(re.findall(r"[a-z0-9]+", query.lower()))
        scored = []
        for doc_id, text in corpus.items():
            words = set(re.findall(r"[a-z0-9]+", text.lower()))
            score = len(terms & words)
            if score:
                scored.append((-score, doc_id))
        return [doc_id for _, doc_id in sorted(scored)][:k]

    return search


FIXTURE_CORPUS: dict[str, str] = {
    "protocol": "cross ai awareness claim registry ledger token economy",
    "trust": "trust boundary provenance signing fail closed guard",
    "memory": "memory retrieval search active inactive records",
    "distill": "arena distill subsystem slice provenance skills",
    "budgets": "token budgets usage journal agent task attribution",
}

FIXTURE_CASES: tuple[RetrievalCase, ...] = (
    RetrievalCase("token economy claim", frozenset({"protocol", "budgets"})),
    RetrievalCase("provenance fail closed", frozenset({"trust", "distill"})),
    RetrievalCase("memory retrieval", frozenset({"memory"})),
)


# --- Quality gates --------------------------------------------------------

FAKE_CLOSURE_MARKERS = (
    "all done",
    "fully verified",
    "everything complete",
    "no remaining work",
)
WAIVER_MARKERS = ("waived", "not run", "unverified", "unavailable")
EVIDENCE_PATTERN = re.compile(
    r"(https?://\S+|#[0-9]+|\b[0-9a-f]{7,40}\b)", re.IGNORECASE
)


@dataclass(frozen=True)
class GateResult:
    name: str
    passed: bool
    detail: str


def quality_gates(report_text: str, *, waivers_expected: bool = False) -> list[GateResult]:
    """Deterministic honesty checks over a report's text."""
    lowered = report_text.lower()
    fake = [m for m in FAKE_CLOSURE_MARKERS if m in lowered]
    results = [
        GateResult(
            "no_fake_closure",
            not fake,
            f"markers found: {fake}" if fake else "no fake-closure markers",
        ),
        GateResult(
            "evidence_present",
            bool(EVIDENCE_PATTERN.search(report_text)),
            "evidence link/id present"
            if EVIDENCE_PATTERN.search(report_text)
            else "no evidence link or id found",
        ),
    ]
    if waivers_expected:
        found = [m for m in WAIVER_MARKERS if m in lowered]
        results.append(
            GateResult(
                "waiver_honesty",
                bool(found),
                f"waiver language present: {found}"
                if found
                else "waivers expected but no waiver language found",
            )
        )
    return results


# --- Report ---------------------------------------------------------------

@dataclass
class EvalReport:
    tasks: dict[str, Any]
    retrieval: dict[str, Any]
    gates: list[GateResult] = field(default_factory=list)
    records: list[TaskRecord] = field(default_factory=list)
    journal: Optional[dict[str, Any]] = None
    reliability: Optional[dict[str, Any]] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "tasks": self.tasks,
            "retrieval": self.retrieval,
            "gates": [asdict(g) for g in self.gates],
            "records": [asdict(r) for r in self.records],
            "journal": self.journal,
            "reliability": self.reliability,
        }

    def to_markdown(self) -> str:
        overall = self.tasks["overall"]
        lines = [
            "# Capri eval report",
            "",
            f"- Tasks: {overall['tasks']} "
            f"(success {overall['successes']}, failure {overall['failures']})",
            "- Tokens per verified success (all attempts charged): "
            + _fmt(overall["tokens_per_verified_success"])
            + f" (measured {overall['measured_successes']}, "
            f"unmeasured {overall['unmeasured_successes']})",
            f"- Retrieval mean precision@{self.retrieval['k']}: "
            + _fmt(self.retrieval["mean_precision_at_k"]),
            f"- Retrieval mean recall@{self.retrieval['k']}: "
            + _fmt(self.retrieval["mean_recall_at_k"]),
            "",
            "## Quality gates",
        ]
        if self.journal is not None:
            lines += [
                "",
                "## Usage journal",
                f"- Events read: {self.journal['events_read']} "
                f"(malformed {self.journal['malformed_events']}, "
                f"unattributed {self.journal['unattributed_events']}, "
                f"unresolved tasks {self.journal['unresolved_tasks']})",
            ]
        if self.reliability is not None:
            pk = self.reliability["pass_pow_k"]
            lines += ["", "## Reliability (pass^k)",
                      f"- Cases: {self.reliability['cases']}, trials: {self.reliability['trials']}",
                      "- pass@1: " + _fmt(self.reliability["pass_at_1"])]
            lines += [f"- pass^{k}: " + _fmt(v["value"]) + f" (eligible {v['eligible_cases']})" for k, v in pk.items()]
        lines += [
            f"- [{'x' if g.passed else ' '}] {g.name}: {g.detail}"
            for g in self.gates
        ] or ["- unavailable: no gates run"]
        return "\n".join(lines) + "\n"


def _fmt(value: Optional[float]) -> str:
    return "unavailable" if value is None else f"{value:.3f}"


def run_fixture_eval(
    records: Sequence[TaskRecord] = (),
    report_text: str = "",
    *,
    waivers_expected: bool = False,
    k: int = 5,
) -> EvalReport:
    return EvalReport(
        tasks=summarize_tasks(records),
        retrieval=retrieval_benchmark(
            keyword_search(FIXTURE_CORPUS), FIXTURE_CASES, k=k
        ),
        gates=quality_gates(report_text, waivers_expected=waivers_expected)
        if report_text
        else [],
        records=list(records),
        reliability=reliability(records),
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Capri eval harness (fixture run)")
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument(
        "--journal-db",
        help="provider usage journal SQLite db (read-only); "
        "requires --outcomes",
    )
    parser.add_argument(
        "--outcomes",
        help="JSON outcomes file {task_id: {success, task_type}}",
    )
    args = parser.parse_args(argv)
    if bool(args.journal_db) != bool(args.outcomes):
        parser.error("--journal-db and --outcomes must be given together")
    if args.journal_db:
        from .eval_journal import (
            EvalJournalError,
            load_outcomes_json,
            load_provider_usage_journal,
        )

        try:
            loaded = load_provider_usage_journal(
                args.journal_db, load_outcomes_json(args.outcomes)
            )
        except EvalJournalError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        report = run_fixture_eval(records=loaded.records, k=args.k)
        report.journal = loaded.to_dict()
        if not report.journal["usage_totals_complete"]:
            for group in [report.tasks["overall"], *report.tasks["by_type"].values()]:
                group["actual_usage_complete"] = False
                group["tokens_total_actual_complete"] = None
                group["tokens_per_verified_success"] = None
                group["tokens_per_successful_task"] = None
    else:
        report = run_fixture_eval(k=args.k)
    if args.format == "json":
        print(json.dumps(report.to_dict(), indent=2, sort_keys=True))
    else:
        print(report.to_markdown(), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
