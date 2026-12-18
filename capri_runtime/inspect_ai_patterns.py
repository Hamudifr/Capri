"""Inspect AI patterns core (S758).

Deterministic, stdlib-only model of UKGovernmentBEIS/inspect_ai's evaluation
disciplines: the framework for measuring whether an agent actually does what
it claims. The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, review, and executable distillation**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented anti-patterns
  (unmeasured_claim, scorer_mismatch, metric_misuse, log_unreproducible,
  score_overwritten_silently, check_skipped);
* ``SCORER_FORMS`` / ``select_scorer(use_case)`` -> the scorer form a use case
  implies (extract / similarity / model_graded / rubric);
* ``compute_metric(metric, scores)`` -> deterministic metric computation
  (accuracy, mean, stderr, ci_wilson, frequency);
* ``headline_metric(scores, metric_name)`` -> the headline metric selection;
* ``scoring_action(preserve)`` -> the append-vs-overwrite decision for
  re-scoring;
* ``check_sample(value, target, mode)`` -> the value-vs-target check
  comparison;
* ``eval_log_identity(name, version, tags)`` -> build/validate eval-log
  identity for reproducibility;
* ``InspectAIReview`` / ``review_inspect_ai_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_TASK", "AREA_SCORER", "AREA_METRIC", "AREA_WORKFLOW",
    "AREA_LOG", "AREA_CHECK",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "SCORER_FORMS", "METRIC_NAMES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "select_scorer", "compute_metric", "headline_metric",
    "scoring_action", "check_sample", "eval_log_identity",
    "scoring_outcome", "task_complete", "metric_denominator",
    "scorer_form_decision", "unscored_score_decision", "score_on_error_decision",
    "retry_on_error_decision", "fail_on_error_decision", "metric_override_decision",
    "epoch_reduction_decision", "multiple_scorers_decision", "model_graded_decision",
    "perplexity_decision",
    "task_reuse_decision", "solver_strategy_decision", "log_storage_decision",
    "InspectAIReview", "review_inspect_ai_code", "format_review",
    "scoring_outcome_decision",
    "metric_reducer_decision",
    "standard_scorer_decision",
    "log_redaction_decision",
    "deferred_scoring_decision",
    "log_format_decision",
]

AREA_TASK = "task"
AREA_SCORER = "scorer"
AREA_METRIC = "metric"
AREA_WORKFLOW = "workflow"
AREA_LOG = "log"
AREA_CHECK = "check"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TASK: 'Task: define the evaluation as dataset + solver + scorer with options and parameters',
    AREA_SCORER: 'Scorer: select the scorer form that fits the use case and defines its metrics',
    AREA_METRIC: 'Metric: aggregate scores into accuracy, mean, stderr, and confidence intervals',
    AREA_WORKFLOW: 'Workflow: defer, re-score, and choose append-vs-overwrite for the scoring lifecycle',
    AREA_LOG: 'Log: preserve reproducible eval-log identity, metadata, and format',
    AREA_CHECK: 'Check: compare each sample value against its target with a comparison mode',
}

IDIOMS: Dict[str, str] = {
    AREA_TASK: 'Define the task as dataset + solver + scorer before running anything',
    AREA_SCORER: 'Pick the scorer form that matches the use case, never a default',
    AREA_METRIC: 'Aggregate scores with the right metric and report uncertainty',
    AREA_WORKFLOW: 'Defer scoring when iterating; re-score with append to preserve history',
    AREA_LOG: 'Record identity and metadata so every eval is reproducible',
    AREA_CHECK: 'Compare every sample value against its target with an explicit mode',
}

# The four scorer forms Inspect AI documents, each with the use cases it fits.
SCORER_FORMS: Dict[str, str] = {
    "extract": 'Extract a specific answer from the output using heuristics',
    "similarity": 'Apply a text-similarity algorithm against the target',
    "model_graded": 'Use another model to assess whether the output satisfies the target',
    "rubric": 'Apply a custom rubric (e.g. valid file format, structured check)',
}

# The deterministic metrics supported by compute_metric().
METRIC_NAMES: Tuple[str, ...] = ("accuracy", "mean", "stderr", "ci_wilson", "frequency")

ANTI_PATTERNS: Dict[str, str] = {
    'unmeasured_claim': 'A claim or output with no scorer or metric measuring it',
    'scorer_mismatch': 'A scorer form that does not fit the use case',
    'metric_misuse': 'Aggregating scores with the wrong metric or no uncertainty',
    'log_unreproducible': 'An evaluation without reproducible identity or metadata',
    'score_overwritten_silently': 'Overwriting scores without preserving the prior result',
    'check_skipped': 'A sample checked without an explicit comparison mode',
}

# Each anti-pattern is data: a human description, the affirmative regex
# (trigger), and the guard regex (the positive restatement that suppresses a
# false positive).
_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    'unmeasured_claim': {
        'description': 'A claim or output with no scorer or metric measuring it',
        'affirm': r"claim or output with no scorer or metric measuring it",
        'guard': r"every claim and output is scored by a scorer and metric",
    },
    'scorer_mismatch': {
        'description': 'A scorer form that does not fit the use case',
        'affirm': r"scorer form that does not fit the use case",
        'guard': r"scorer form selected to match the use case",
    },
    'metric_misuse': {
        'description': 'Aggregating scores with the wrong metric or no uncertainty',
        'affirm': r"scores aggregated with the wrong metric or no uncertainty",
        'guard': r"scores aggregated with the right metric and uncertainty reported",
    },
    'log_unreproducible': {
        'description': 'An evaluation without reproducible identity or metadata',
        'affirm': r"evaluation without reproducible identity or metadata",
        'guard': r"evaluation records reproducible identity and metadata",
    },
    'score_overwritten_silently': {
        'description': 'Overwriting scores without preserving the prior result',
        'affirm': r"scores overwritten without preserving the prior result",
        'guard': r"prior scores preserved via append before overwrite",
    },
    'check_skipped': {
        'description': 'A sample checked without an explicit comparison mode',
        'affirm': r"sample checked without an explicit comparison mode",
        'guard': r"every sample checked with an explicit comparison mode",
    },
}

# Classify signals per area: distinctive phrases derived from CONCERNS.
_CLASSIFY_SIGNALS = {
    AREA_TASK: ['task definition', 'dataset and solver', 'task options'],
    AREA_SCORER: ['scorer form', 'scorer selection', 'scorer that fits'],
    AREA_METRIC: ['metric aggregation', 'accuracy and stderr', 'confidence interval'],
    AREA_WORKFLOW: ['scoring workflow', 'defer scoring', 're-score logs'],
    AREA_LOG: ['eval-log identity', 'reproducible eval', 'eval log metadata'],
    AREA_CHECK: ['sample check', 'comparison mode', 'value against target'],
}


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    """Return True if an anti-pattern fires: affirm matches and guard does not."""
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_TASK, AREA_SCORER, AREA_METRIC,
                 AREA_WORKFLOW, AREA_LOG, AREA_CHECK):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_TASK


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TASK])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# Keyword -> scorer form. Ordered so the most specific match wins.
_SCORER_KEYWORDS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("rubric", ("rubric", "file format", "structured check", "custom check")),
    ("model_graded", ("model graded", "model-graded", "grade with a model", "grader model")),
    ("similarity", ("similarity", "close to the target", "text similarity", "near match")),
    ("extract", ("extract", "specific answer", "parse the answer", "extract the answer")),
)


def select_scorer(use_case: str) -> str:
    """Return the scorer form that fits a use case.

    Matches the use case against the per-form keyword sets, most-specific
    first. Defaults to ``extract`` (the simplest form) when no keyword
    matches — the conservative default is to extract a concrete answer
    rather than guess at a heavier grading method.
    """
    u = use_case.strip().lower()
    for form, keywords in _SCORER_KEYWORDS:
        if any(kw in u for kw in keywords):
            return form
    return "extract"


def compute_metric(metric: str, scores: List[float]) -> object:
    """Return the computed value of ``metric`` over ``scores``.

    Supported metrics: ``accuracy`` (mean of 1/0.5/0 scores), ``mean``,
    ``stderr`` (standard error of the mean), ``ci_wilson`` (Wilson score
    confidence interval for a binary proportion, returned as a dict with
    ``lower`` and ``upper``), and ``frequency`` (a dict of value -> count).
    An unknown metric or empty scores raise ``ValueError``.
    """
    if not scores:
        raise ValueError("cannot compute a metric over empty scores")
    if metric not in METRIC_NAMES:
        raise ValueError(f"unknown metric: {metric}")
    n = len(scores)
    if metric == "accuracy":
        return sum(scores) / n
    if metric == "mean":
        return sum(scores) / n
    if metric == "stderr":
        mean = sum(scores) / n
        var = sum((x - mean) ** 2 for x in scores) / (n - 1) if n > 1 else 0.0
        return math.sqrt(var / n)
    if metric == "ci_wilson":
        # Wilson score interval for a binary proportion (scores in [0, 1]).
        p = sum(scores) / n
        z = 1.959963984540054  # 95% two-sided
        denom = 1 + z * z / n
        centre = (p + z * z / (2 * n)) / denom
        half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
        return {"lower": max(0.0, centre - half), "upper": min(1.0, centre + half)}
    if metric == "frequency":
        freq: Dict[float, int] = {}
        for s in scores:
            freq[s] = freq.get(s, 0) + 1
        return freq
    raise ValueError(f"unknown metric: {metric}")


def headline_metric(
    scores: List[Dict[str, object]],
    scorer_name: Optional[str] = None,
) -> Dict[str, object]:
    """Return the headline metric selection from a list of score records.

    Each score record is a dict with ``scorer`` and ``metrics`` (a dict of
    metric name -> value). If ``scorer_name`` is given, the first score
    whose scorer matches it is selected and its first metric returned
    (Inspect's convention: a plain string names the scorer). Otherwise the
    first metric of the first score is the headline (the default). Returns a
    dict with the selected scorer, metric, and value.
    """
    if not scores:
        return {"scorer": None, "metric": None, "value": None}
    selected = None
    if scorer_name:
        for rec in scores:
            if rec.get("scorer") == scorer_name:
                selected = rec
                break
    if selected is None:
        selected = scores[0]
    metrics = selected.get("metrics", {})
    if metrics:
        first_metric = next(iter(metrics))
        return {
            "scorer": selected.get("scorer"),
            "metric": first_metric,
            "value": metrics[first_metric],
        }
    return {"scorer": selected.get("scorer"), "metric": None, "value": None}


def scoring_action(preserve: bool = True) -> str:
    """Return the re-scoring action: ``"append"`` or ``"overwrite"``.

    Inspect's default is append (keep the prior scores alongside the new
    ones); overwrite is chosen only when the prior result should be discarded.
    """
    return "append" if preserve else "overwrite"


def check_sample(
    value: str,
    target: str,
    *,
    mode: str = "exact",
) -> Dict[str, object]:
    """Compare a sample ``value`` against its ``target`` and return a verdict.

    ``mode`` is one of ``exact``, ``contains``, ``endswith``, or ``partial``.
    ``partial`` awards 0.5 when the target is contained but not equal, 1.0 when
    equal, and 0.0 otherwise. Returns a dict with the ``verdict``
    (``correct`` / ``partial`` / ``incorrect``) and a numeric ``score``
    (1.0 / 0.5 / 0.0) suitable for metric aggregation.
    """
    v = (value or "").strip()
    t = (target or "").strip()
    if mode == "exact":
        ok = v == t
        return {"verdict": "correct" if ok else "incorrect", "score": 1.0 if ok else 0.0}
    if mode == "contains":
        ok = t in v
        return {"verdict": "correct" if ok else "incorrect", "score": 1.0 if ok else 0.0}
    if mode == "endswith":
        ok = v.endswith(t)
        return {"verdict": "correct" if ok else "incorrect", "score": 1.0 if ok else 0.0}
    if mode == "partial":
        if v == t:
            return {"verdict": "correct", "score": 1.0}
        if t in v:
            return {"verdict": "partial", "score": 0.5}
        return {"verdict": "incorrect", "score": 0.0}
    raise ValueError(f"unknown check mode: {mode}")


def eval_log_identity(
    name: str,
    version: str = "1.0.0",
    tags: Optional[List[str]] = None,
) -> Dict[str, object]:
    """Build and validate an eval-log identity for reproducibility.

    Returns a dict with the ``name``, ``version``, ``tags`` (sorted, de-duped),
    and a ``complete`` flag that is True only when a non-empty name and a
    version are present — the minimum identity an eval log needs to be
    reproducible. An empty name makes the identity incomplete.
    """
    clean_tags = sorted(set(tags or []))
    complete = bool(name.strip()) and bool(version.strip())
    return {
        "name": name.strip(),
        "version": version.strip(),
        "tags": clean_tags,
        "complete": complete,
    }


# --- S769 deepening: outcome-routing, task & denominator distillations ---
# Deterministic decision functions grounded in Inspect AI's scoring-policy
# and task source: the scorer's three-way outcome routing
# (scoring-policy.qmd), the task recipe (tasks.qmd Task Basics), and the
# metric-denominator handling of scored/unscored/errored samples
# (scoring-policy.qmd accuracy example).


def scoring_outcome(result):
    """Route a scorer result to its downstream handling.

    Mirrors Inspect's scoring policy: a scorer records what happened in one
    of three ways — return a scored verdict (enters metrics), return
    ``Score.unscored()`` (a NaN value excluded from metrics, counted as
    unscored), or return ``None`` (no score entry, adds nothing). Raising an
    error routes the sample to ``sample.error`` with no score.

    Args:
        result: one of ``"scored"``, ``"unscored"``, ``"none"``, or
            ``"error"``.

    Returns:
        A dict: ``{"route", "counts_toward_metrics", "reason"}``.
    """
    r = str(result or "").strip().lower()
    if r == "scored":
        return {"route": "scored", "counts_toward_metrics": True,
                "reason": "scorer assigned a verdict; the score enters metrics"}
    if r == "unscored":
        return {"route": "unscored", "counts_toward_metrics": False,
                "reason": "Score.unscored() (NaN); excluded from metrics, counted as unscored"}
    if r == "none":
        return {"route": "none", "counts_toward_metrics": False,
                "reason": "scorer returned None; no score entry, adds nothing"}
    if r == "error":
        return {"route": "error", "counts_toward_metrics": False,
                "reason": "scorer raised; recorded in sample.error, no score produced"}
    return {"route": "unknown", "counts_toward_metrics": False,
            "reason": f"unknown scorer result: {result!r}"}


def task_complete(has_dataset, has_solver, has_scorer):
    """Decide whether a task recipe has its required components.

    Mirrors Inspect's Task Basics: a task is a recipe consisting minimally of
    a dataset, a solver, and a scorer. All three are required for a complete,
    runnable task.

    Args:
        has_dataset: whether a dataset is present.
        has_solver: whether a solver is present.
        has_scorer: whether a scorer is present.

    Returns:
        A dict: ``{"complete", "missing", "reason"}``.
    """
    missing: List[str] = []
    if not has_dataset:
        missing.append("dataset")
    if not has_solver:
        missing.append("solver")
    if not has_scorer:
        missing.append("scorer")
    if missing:
        return {"complete": False, "missing": missing,
                "reason": f"task incomplete: missing {', '.join(missing)}"}
    return {"complete": True, "missing": [],
            "reason": "task has dataset, solver, and scorer"}


def metric_denominator(samples):
    """Decide the denominator for a metric over a list of sample outcomes.

    Mirrors Inspect's accuracy handling: only *scored* samples enter the
    denominator; unscored (NaN) samples are excluded and counted separately;
    errored samples are recorded in ``sample.error`` and excluded unless
    ``score_on_error`` is set. Each sample is a dict with an ``outcome`` of
    ``"scored"``, ``"unscored"``, or ``"error"``.

    Args:
        samples: a list of sample-outcome dicts.

    Returns:
        A dict: ``{"denominator", "scored", "unscored", "errored"}``.
    """
    scored = unscored = errored = 0
    for s in samples:
        outcome = str((s or {}).get("outcome", "")).strip().lower()
        if outcome == "scored":
            scored += 1
        elif outcome == "unscored":
            unscored += 1
        elif outcome == "error":
            errored += 1
    return {"denominator": scored, "scored": scored,
            "unscored": unscored, "errored": errored}


def scorer_form_decision(form: str) -> str:
    """Decide the Inspect AI scorer form.

    Mirrors Inspect's scorer forms: a scorer extracts a specific
    answer, applies a text similarity algorithm, uses another model to
    grade, or applies a different rubric entirely.

    Args:
        form: the scorer form description.

    Returns:
        One of ``extract``, ``similarity``, ``model_graded``, or ``rubric``.
    """
    f = str(form or "").strip().lower()
    if "similar" in f or "close" in f:
        return {"scorer_form": "similarity", "reason": "Decide the Inspect AI scorer form."}
    if "model" in f or "grader" in f or "llm" in f:
        return {"scorer_form": "model_graded", "reason": "Decide the Inspect AI scorer form."}
    if "rubric" in f or "format" in f or "file" in f:
        return {"scorer_form": "rubric", "reason": "Decide the Inspect AI scorer form."}
    if "extract" in f or "answer" in f or "heuristic" in f:
        return {"scorer_form": "extract", "reason": "Decide the Inspect AI scorer form."}
    return {"scorer_form": "extract", "reason": "Decide the Inspect AI scorer form."}


def unscored_score_decision(unscored: bool) -> Dict[str, object]:
    """Decide the Inspect AI unscored-score decision.

    Mirrors Inspect's scoring policy: ``Score.unscored()`` creates a
    NaN score that is excluded from metrics, preserving reason and
    explanation, with unscored counts calculated after epoch reduction.

    Args:
        unscored: whether the scorer returns Score.unscored().

    Returns:
        A dict: ``{"unscored", "reason"}``.
    """
    if unscored:
        return {"unscored": True,
                "reason": "Score.unscored(); NaN excluded from metrics, counted after epoch reduction"}
    return {"unscored": False,
            "reason": "verdict rendered; the score counts in the metric denominator"}


def score_on_error_decision(enabled: bool) -> Dict[str, object]:
    """Decide the Inspect AI score-on-error decision.

    Mirrors Inspect's ``score_on_error`` run option: it runs the
    scorer on whatever partial state was reached after a solve error
    and counts the result in the denominator.

    Args:
        enabled: whether score_on_error is enabled.

    Returns:
        A dict: ``{"enabled", "reason"}``.
    """
    if enabled:
        return {"enabled": True,
                "reason": "score_on_error; the scorer runs on partial state and counts"}
    return {"enabled": False,
            "reason": "score_on_error off; errored samples stay out of the denominator"}


def retry_on_error_decision(retry: bool) -> Dict[str, object]:
    """Decide the Inspect AI retry-on-error decision.

    Mirrors Inspect's ``retry_on_error`` setting: it controls whether
    a sample that raises a scoring error is retried.

    Args:
        retry: whether samples are retried on error.

    Returns:
        A dict: ``{"retry", "reason"}``.
    """
    if retry:
        return {"retry": True,
                "reason": "retry_on_error; the errored sample is retried"}
    return {"retry": False,
            "reason": "retry_on_error off; the errored sample is not retried"}


def fail_on_error_decision(fail: bool) -> Dict[str, object]:
    """Decide the Inspect AI fail-on-error decision.

    Mirrors Inspect's ``fail_on_error`` failure threshold: it controls
    whether the run fails when a scoring error crosses the threshold.

    Args:
        fail: whether the run fails on error.

    Returns:
        A dict: ``{"fail", "reason"}``.
    """
    if fail:
        return {"fail": True,
                "reason": "fail_on_error; the run fails when errors cross the threshold"}
    return {"fail": False,
            "reason": "fail_on_error off; the run continues past errors"}


def metric_override_decision(override: bool) -> Dict[str, object]:
    """Decide the Inspect AI metric-override decision.

    Mirrors Inspect's metrics: a Task can override a scorer's built-in
    metrics by passing an alternate ``metrics`` list.

    Args:
        override: whether the built-in metrics are overridden.

    Returns:
        A dict: ``{"override", "reason"}``.
    """
    if override:
        return {"override": True,
                "reason": "built-in metrics overridden; a custom metrics list is used"}
    return {"override": False,
            "reason": "built-in metrics kept; the scorer's defaults are used"}


def epoch_reduction_decision(reduce_epochs: bool) -> Dict[str, object]:
    """Decide the Inspect AI epoch-reduction decision.

    Mirrors Inspect's metrics: epoch reduction aggregates scores across
    repeated samples before the metric is computed.

    Args:
        reduce_epochs: whether epochs are reduced before aggregation.

    Returns:
        A dict: ``{"reduced", "reason"}``.
    """
    if reduce_epochs:
        return {"reduced": True,
                "reason": "epochs reduced; scores are aggregated across repeated samples"}
    return {"reduced": False,
            "reason": "epochs not reduced; each sample is scored independently"}


def multiple_scorers_decision(multi: bool) -> Dict[str, object]:
    """Decide the Inspect AI multiple-scorers decision.

    Mirrors Inspect's multiple scorers: several scorers can run
    together, emitting multiple scores that are each retained and
    reduced.

    Args:
        multi: whether multiple scorers are combined.

    Returns:
        A dict: ``{"multi", "reason"}``.
    """
    if multi:
        return {"multi": True,
                "reason": "multiple scorers combined; each emits a retained score"}
    return {"multi": False,
            "reason": "single scorer; one score is emitted per sample"}


def model_graded_decision(graded: bool) -> Dict[str, object]:
    """Decide the Inspect AI model-graded decision.

    Mirrors Inspect's model-graded scorers: another model assesses
    whether the completion satisfies the ideal answer description.

    Args:
        graded: whether the scorer is model-graded.

    Returns:
        A dict: ``{"graded", "reason"}``.
    """
    if graded:
        return {"graded": True,
                "reason": "model-graded; another model assesses the completion"}
    return {"graded": False,
            "reason": "not model-graded; the scorer uses heuristics or similarity"}


def perplexity_decision(perplexity: bool) -> Dict[str, object]:
    """Decide the Inspect AI perplexity decision.

    Mirrors Inspect's perplexity scorer: it scores how well a model
    predicts text using prompt log probabilities.

    Args:
        perplexity: whether the perplexity scorer is used.

    Returns:
        A dict: ``{"perplexity", "reason"}``.
    """
    if perplexity:
        return {"perplexity": True,
                "reason": "perplexity scorer; text is scored via prompt log probabilities"}
    return {"perplexity": False,
            "reason": "perplexity scorer not used; text is scored by other means"}


def task_reuse_decision(reused: bool) -> Dict[str, object]:
    """Decide the Inspect AI task-reuse decision.

    Mirrors Inspect's tasks: a task can be flexibly derived and reused
    from an existing task definition instead of being rebuilt.

    Args:
        reused: whether the task is derived and reused.

    Returns:
        A dict: ``{"reused", "reason"}``.
    """
    if reused:
        return {"reused": True,
                "reason": "task derived and reused; it builds on an existing task definition"}
    return {"reused": False,
            "reason": "task not reused; it is defined from scratch"}


def solver_strategy_decision(strategy: str) -> str:
    """Decide the Inspect AI solver-strategy decision.

    Mirrors Inspect's solvers: a task can be paired with many solvers,
    each a strategy for producing the model's answer.

    Args:
        strategy: the solver strategy description.

    Returns:
        The lowercased strategy, or ``default`` if unspecified.
    """
    s = str(strategy or "").strip().lower()
    return {"solver_strategy": s if s else "default", "reason": "Decide the Inspect AI solver-strategy decision."}


def log_storage_decision(stored: bool) -> Dict[str, object]:
    """Decide the Inspect AI log-storage decision.

    Mirrors Inspect's eval logs: every eval writes a log (by default to
    the ``./logs`` sub-directory) for developing, debugging, and
    analyzing evaluations.

    Args:
        stored: whether the eval log is written to storage.

    Returns:
        A dict: ``{"stored", "reason"}``.
    """
    if stored:
        return {"stored": True,
                "reason": "eval log written; it is stored for debugging and analysis"}
    return {"stored": False,
            "reason": "eval log not written; there is no stored run record"}


def scoring_outcome_decision(outcome: str) -> Dict[str, object]:
    """Decide the scoring_outcome_decision decision.

Mirrors Inspect AI's scoring policy: each sample resolves to one of
three outcomes.

    Args:
        outcome: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "correct": "sample scored correct",
        "incorrect": "sample scored incorrect",
        "error": "sample ended in an error and is unscoreable",
    }
    key = outcome.strip().lower()
    return {"outcome": key,
            "reason": choices.get(key, "unrecognised outcome; treated as an error")}



def metric_reducer_decision(reducer: str) -> Dict[str, object]:
    """Decide the metric_reducer_decision decision.

Mirrors Inspect AI's metrics: epoch results are reduced by a built-in
reducer.

    Args:
        reducer: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "mean": "mean reducer averages epoch scores",
        "max": "max reducer takes the best epoch score",
        "last": "last reducer takes the final epoch score",
    }
    key = reducer.strip().lower()
    return {"reducer": key,
            "reason": choices.get(key, "unrecognised reducer; mean default")}



def standard_scorer_decision(scorer: str) -> Dict[str, object]:
    """Decide the standard_scorer_decision decision.

Mirrors Inspect AI's standard scorers: built-in scorers such as exact
match are provided.

    Args:
        scorer: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "exact_match": "exact_match standard scorer",
        "contains": "contains standard scorer",
        "regex": "regex standard scorer",
    }
    key = scorer.strip().lower()
    return {"scorer": key,
            "reason": choices.get(key, "unrecognised standard scorer; custom scorer used")}



def log_redaction_decision(redacted: bool) -> Dict[str, object]:
    """Decide the log_redaction_decision decision.

Mirrors Inspect AI's eval logs: credentials are redacted from logs.

    Args:
        redacted: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if redacted:
        return {"redacted": True,
                "reason": "credentials redacted from eval logs"}
    return {"redacted": False,
            "reason": "credentials not redacted; logs may leak secrets"}



def deferred_scoring_decision(deferred: bool) -> Dict[str, object]:
    """Decide the deferred_scoring_decision decision.

Mirrors Inspect AI's scoring workflow: scoring can be deferred and
run later with the score command.

    Args:
        deferred: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if deferred:
        return {"deferred": True,
                "reason": "scoring deferred and run later with the score command"}
    return {"deferred": False,
            "reason": "scoring runs inline; not deferred"}



def log_format_decision(formatted: bool) -> Dict[str, object]:
    """Decide the log_format_decision decision.

Mirrors Inspect AI's eval logs: the log format is selectable.

    Args:
        formatted: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if formatted:
        return {"formatted": True,
                "reason": "log written in the selected format option"}
    return {"formatted": False,
            "reason": "log format not selected; default format"}



@dataclass(frozen=True)
class InspectAIReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_inspect_ai_code(text: str) -> InspectAIReview:
    area = classify_pattern_area(text)
    return InspectAIReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(text)),
        idiom=select_idiom(area),
    )


def format_review(review: InspectAIReview) -> str:
    lines = ["# Inspect AI Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
