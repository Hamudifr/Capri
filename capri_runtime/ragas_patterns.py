"""Ragas patterns core (S779).

Deterministic, stdlib-only model of explodinggradients/ragas — the
toolkit for evaluating and optimizing LLM applications with objective
metrics (LLM-based and traditional), intelligent test generation, and
data-driven feedback loops. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, review, and
executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (metric_unselected, metric_kind_mismatch, ground_truth_absent,
  dataset_ungrounded, traditional_for_llm, feedback_loop_unclosed);
* ``metric_kind_decision(goal)`` -> the Ragas metric kind;
* ``metric_engine_decision(metric)`` -> LLM-based vs traditional;
* ``turn_kind_decision(conversation)`` -> single-turn vs multi-turn;
* ``ground_truth_decision(requires_truth)`` -> ground-truth decision;
* ``dataset_decision(samples)`` -> the eval-dataset decision;
* ``feedback_loop_decision(improved)`` -> the feedback-loop decision;
* ``RagasReview`` / ``review_ragas_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/ragas/``): README, metrics
base, evaluation, dataset_schema. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_METRICS", "AREA_ENGINES", "AREA_TURNS", "AREA_GROUNDTRUTH",
    "AREA_DATASETS", "AREA_FEEDBACK",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "METRIC_KINDS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "metric_kind_decision", "metric_engine_decision", "turn_kind_decision",
    "ground_truth_decision", "dataset_decision", "feedback_loop_decision",
    "metric_threshold_decision", "llm_evaluator_decision",
    "sample_coverage_decision",
    "sample_kind_decision", "embedding_decision", "evaluation_result_decision",
    "metric_language_decision", "metric_loss_decision",
    "allowed_values_decision", "metric_output_decision",
    "metric_type_decision", "sample_turn_decision", "context_field_decision",
    "RagasReview", "review_ragas_code", "format_review",
    "evaluation_mode_decision",
    "dataset_schema_decision",
    "metric_weight_decision",
    "metric_family_decision",
    "metric_ensember_decision",
    "metric_mode_decision",
]

AREA_METRICS = "metrics"
AREA_ENGINES = "engines"
AREA_TURNS = "turns"
AREA_GROUNDTRUTH = "groundtruth"
AREA_DATASETS = "datasets"
AREA_FEEDBACK = "feedback"

PATTERN_AREAS: Dict[str, str] = {
    AREA_METRICS: 'Metrics: objective measures of LLM quality (faithfulness, relevancy, precision, recall, correctness)',
    AREA_ENGINES: 'Engines: LLM-based metrics vs traditional metrics that compute a score',
    AREA_TURNS: 'Turns: single-turn metrics vs multi-turn metrics for conversational evaluation',
    AREA_GROUNDTRUTH: 'Ground truth: the reference facts or labels a metric compares against',
    AREA_DATASETS: 'Datasets: the eval dataset of samples evaluated with the chosen metrics',
    AREA_FEEDBACK: 'Feedback: closing the loop from production data to continuous improvement',
}

IDIOMS: Dict[str, str] = {
    AREA_METRICS: "Select the objective metric that matches the quality you are measuring (faithfulness, relevancy, precision, recall, correctness).",
    AREA_ENGINES: "Pick the metric engine — LLM-based for judgment, traditional for exact text similarity.",
    AREA_TURNS: "Use a single-turn metric for one exchange and a multi-turn metric for a conversation.",
    AREA_GROUNDTRUTH: "Provide the ground truth a metric needs so the score is calibrated against the reference.",
    AREA_DATASETS: "Assemble an eval dataset of samples that exercise the metric before scoring.",
    AREA_FEEDBACK: "Close the loop by feeding production results back to improve the application.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "metric_unselected": {
        "description": "An evaluation with no metric selected, so quality is not measured",
        "affirm": r"evaluation with no metric|no metric selected|evaluation without a metric",
        "guard": r"metric selected|metric configured|metrics configured",
    },
    "metric_kind_mismatch": {
        "description": "A metric that does not match the quality being measured",
        "affirm": r"metric that does not match the quality|metric mismatched to the goal|wrong metric for the goal",
        "guard": r"metric matching the quality|metric matched to the goal",
    },
    "ground_truth_absent": {
        "description": "A metric that needs ground truth but has none, so the score is uncalibrated",
        "affirm": r"metric with no ground truth|ground truth absent|no ground truth provided",
        "guard": r"ground truth provided|ground truth present",
    },
    "dataset_ungrounded": {
        "description": "An evaluation with no dataset of samples, so nothing is scored",
        "affirm": r"evaluation with no dataset|no eval dataset|evaluation without samples",
        "guard": r"eval dataset|dataset of samples|samples assembled",
    },
    "traditional_for_llm": {
        "description": "A traditional metric used where an LLM-based judgment is needed, so the score is misleading",
        "affirm": r"traditional metric where an llm judgment is needed|traditional metric for an llm quality|llm quality measured by traditional metric",
        "guard": r"llm-based metric for the judgment|llm-based score",
    },
    "feedback_loop_unclosed": {
        "description": "An evaluation whose results are not fed back to improve the application",
        "affirm": r"results not fed back|feedback loop unclosed|evaluation results not used to improve",
        "guard": r"results fed back|feedback loop closed|results used to improve",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

METRIC_KINDS = (
    "faithfulness", "answer_relevancy", "context_precision",
    "context_recall", "answer_correctness", "answer_similarity",
    "bleu", "rouge", "aspect_critic",
)

# quality -> metric kind
_METRIC_FOR: Dict[str, str] = {
    "faithful": "faithfulness",
    "faithfulness": "faithfulness",
    "hallucinat": "faithfulness",
    "relevan": "answer_relevancy",
    "answer relevancy": "answer_relevancy",
    "precision": "context_precision",
    "context precision": "context_precision",
    "recall": "context_recall",
    "context recall": "context_recall",
    "correct": "answer_correctness",
    "correctness": "answer_correctness",
    "similar": "answer_similarity",
    "similarity": "answer_similarity",
    "bleu": "bleu",
    "rouge": "rouge",
    "aspect": "aspect_critic",
}

# metrics that need ground truth
_TRUTH_METRICS = {"context_recall", "answer_correctness", "answer_similarity"}

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_ENGINES, ("llm-based", "traditional metric", "metric engine", "compute a score")),
    (AREA_TURNS, ("single-turn", "multi-turn", "single turn", "multi turn", "conversational")),
    (AREA_GROUNDTRUTH, ("ground truth", "reference facts", "reference labels", "calibrate")),
    (AREA_DATASETS, ("dataset", "eval dataset", "samples", "test generation")),
    (AREA_FEEDBACK, ("feedback loop", "production data", "continuous improvement", "improve the application")),
    (AREA_METRICS, ("metric", "metrics", "faithfulness", "relevancy", "precision", "recall", "correctness", "score")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Ragas pattern area, most-specific first.

    Defaults to ``metrics`` — the central activity — when no keyword
    matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_METRICS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_METRICS])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def metric_kind_decision(goal: str) -> str:
    """Decide the Ragas metric kind for a quality goal.

    Mirrors Ragas' objective metrics: faithfulness, answer relevancy,
    context precision, context recall, answer correctness, answer
    similarity, BLEU, ROUGE, aspect critic.

    Args:
        goal: the quality to measure.

    Returns:
        One of the metric kinds, defaulting to ``answer_relevancy``.
    """
    g = str(goal or "").strip().lower()
    for key, kind in _METRIC_FOR.items():
        if key in g:
            return {"metric_kind": kind, "reason": "Decide the Ragas metric kind for a quality goal."}
    return {"metric_kind": "answer_relevancy", "reason": "Decide the Ragas metric kind for a quality goal."}


def metric_engine_decision(metric: str) -> str:
    """Decide the Ragas metric engine.

    Mirrors Ragas' engines: ``llm_based`` for judgment metrics and
    ``traditional`` for exact text-similarity metrics.

    Args:
        metric: the metric kind name.

    Returns:
        ``"llm_based"`` or ``"traditional"``.
    """
    m = str(metric or "").strip().lower()
    if m in ("bleu", "rouge", "answer_similarity", "chrf"):
        return {"metric_engine": "traditional", "reason": "Decide the Ragas metric engine."}
    return {"metric_engine": "llm_based", "reason": "Decide the Ragas metric engine."}


def turn_kind_decision(conversation: bool) -> str:
    """Decide the Ragas turn kind.

    Mirrors Ragas' single-turn vs multi-turn metrics.

    Args:
        conversation: whether the evaluation is a multi-turn conversation.

    Returns:
        ``"multi_turn"`` or ``"single_turn"``.
    """
    return {"turn_kind": "multi_turn" if conversation else "single_turn", "reason": "Decide the Ragas turn kind."}


def ground_truth_decision(requires_truth: bool, provided: bool) -> Dict[str, object]:
    """Decide the Ragas ground-truth decision.

    Mirrors Ragas' ground truth: a metric that needs ground truth must
    have it to calibrate the score.

    Args:
        requires_truth: whether the metric needs ground truth.
        provided: whether ground truth is provided.

    Returns:
        A dict: ``{"calibrated", "reason"}``.
    """
    if requires_truth and not provided:
        return {"calibrated": False,
                "reason": "metric needs ground truth but none is provided; the score is uncalibrated"}
    if not requires_truth:
        return {"calibrated": True,
                "reason": "metric does not need ground truth; the score is self-contained"}
    return {"calibrated": True,
            "reason": "ground truth provided; the score is calibrated against the reference"}


def dataset_decision(samples: int) -> Dict[str, object]:
    """Decide the Ragas eval-dataset decision.

    Mirrors Ragas' datasets: an eval dataset of samples must be present
    before scoring.

    Args:
        samples: the number of samples in the eval dataset.

    Returns:
        A dict: ``{"ready", "reason"}``.
    """
    if samples <= 0:
        return {"ready": False, "reason": "no eval samples; the dataset is ungrounded"}
    return {"ready": True, "reason": f"{samples} eval samples assembled for scoring"}


def feedback_loop_decision(improved: bool) -> Dict[str, object]:
    """Decide the Ragas feedback-loop decision.

    Mirrors Ragas' feedback loops: evaluation results are fed back to
    improve the application.

    Args:
        improved: whether the results were used to improve the app.

    Returns:
        A dict: ``{"closed", "reason"}``.
    """
    if improved:
        return {"closed": True, "reason": "evaluation results fed back to improve the application"}
    return {"closed": False, "reason": "evaluation results not fed back; the loop is unclosed"}


def metric_threshold_decision(score: float, threshold: float) -> Dict[str, object]:
    """Decide the Ragas metric pass/fail against a threshold.

    Mirrors Ragas' metrics: a computed quality score is compared to a
    threshold; meeting it passes, falling below fails the metric.

    Args:
        score: the computed metric score (0..1).
        threshold: the required passing threshold (0..1).

    Returns:
        A dict: ``{"pass", "reason"}``.
    """
    if threshold <= 0:
        return {"pass": False, "reason": "no threshold set; the metric cannot be graded"}
    if score >= threshold:
        return {"pass": True, "reason": f"score {score} meets threshold {threshold}"}
    return {"pass": False, "reason": f"score {score} below threshold {threshold}"}


def llm_evaluator_decision(needs_llm: bool) -> Dict[str, object]:
    """Decide the Ragas LLM-evaluator setup.

    Mirrors Ragas' LLM-based metrics: judgment metrics are evaluated
    by an LLM-as-judge, requiring a judge model.

    Args:
        needs_llm: whether the metric needs an LLM judge.

    Returns:
        A dict: ``{"judged", "reason"}``.
    """
    if needs_llm:
        return {"judged": True,
                "reason": "LLM-based metric; an LLM judge evaluates the judgment"}
    return {"judged": False,
            "reason": "traditional metric; no LLM judge needed for exact scoring"}


def sample_coverage_decision(samples: int, total: int) -> Dict[str, object]:
    """Decide the Ragas dataset sample-coverage decision.

    Mirrors Ragas' datasets: the sample count is checked against the
    coverage needed to score reliably.

    Args:
        samples: the number of samples in the dataset.
        total: the number of samples needed for coverage.

    Returns:
        A dict: ``{"covered", "reason"}``.
    """
    if samples <= 0:
        return {"covered": False, "reason": "no samples; the dataset has no coverage"}
    if samples < total:
        return {"covered": False,
                "reason": f"{samples} samples below the {total} needed; coverage is partial"}
    return {"covered": True,
            "reason": f"{samples} samples meet the {total} needed; coverage is full"}


def sample_kind_decision(multi: bool) -> Dict[str, object]:
    """Decide the Ragas sample-kind decision.

    Mirrors Ragas' dataset schema: a sample is either a single-turn
    sample (one question/answer) or a multi-turn conversation sample.

    Args:
        multi: whether the sample is multi-turn.

    Returns:
        A dict: ``{"kind", "reason"}``.
    """
    if multi:
        return {"kind": "multi_turn",
                "reason": "multi-turn sample; the evaluation covers a conversation"}
    return {"kind": "single_turn",
            "reason": "single-turn sample; the evaluation covers one question/answer"}


def embedding_decision(embedded: bool) -> Dict[str, object]:
    """Decide the Ragas embedding decision.

    Mirrors Ragas' metrics: the LLM provider is inferred to derive the
    embedding provider needed for the metric computation.

    Args:
        embedded: whether embeddings are available for the metric.

    Returns:
        A dict: ``{"embedded", "reason"}``.
    """
    if embedded:
        return {"embedded": True,
                "reason": "embedding provider available; the metric can be computed"}
    return {"embedded": False,
            "reason": "no embedding provider; the metric cannot be computed"}


def evaluation_result_decision(computed: bool) -> Dict[str, object]:
    """Decide the Ragas evaluation-result decision.

    Mirrors Ragas' evaluation: the computed EvaluationResult holds the
    per-metric scores for the dataset.

    Args:
        computed: whether the evaluation result is computed.

    Returns:
        A dict: ``{"computed", "reason"}``.
    """
    if computed:
        return {"computed": True,
                "reason": "evaluation result computed; per-metric scores are held"}
    return {"computed": False,
            "reason": "evaluation result not computed; there are no per-metric scores"}


def metric_language_decision(language: str) -> Dict[str, object]:
    """Decide the Ragas metric-language decision.

    Mirrors Ragas' metrics: each metric has a language it evaluates in,
    resolved via get_metric_language so the metric matches the content.

    Args:
        language: the metric language description.

    Returns:
        A dict: ``{"language", "reason"}``.
    """
    l = str(language or "").strip().lower()
    if not l:
        return {"language": "default",
                "reason": "no metric language; the metric uses its default language"}
    return {"language": l,
            "reason": f"metric language {l!r}; the metric is matched to the content's language"}


def metric_loss_decision(loss: str) -> str:
    """Decide the Ragas metric-loss decision.

    Mirrors Ragas' losses: a metric loss (BinaryMetricLoss, MSELoss)
    trains the metric, either binary or continuous.

    Args:
        loss: the metric loss description.

    Returns:
        One of ``binary``, ``mse``, or ``none``.
    """
    l = str(loss or "").strip().lower()
    if "binary" in l:
        return {"metric_loss": "binary", "reason": "Decide the Ragas metric-loss decision."}
    if "mse" in l or "mean" in l or "squared" in l:
        return {"metric_loss": "mse", "reason": "Decide the Ragas metric-loss decision."}
    if "none" in l:
        return {"metric_loss": "none", "reason": "Decide the Ragas metric-loss decision."}
    return {"metric_loss": "binary", "reason": "Decide the Ragas metric-loss decision."}


def allowed_values_decision(allowed: bool) -> Dict[str, object]:
    """Decide the Ragas allowed-values decision.

    Mirrors Ragas' metric validators: AllowedValuesType restricts a
    metric's output to an allowed set of values.

    Args:
        allowed: whether allowed values are enforced.

    Returns:
        A dict: ``{"allowed", "reason"}``.
    """
    if allowed:
        return {"allowed": True,
                "reason": "allowed values enforced; the metric output is restricted to the set"}
    return {"allowed": False,
            "reason": "allowed values not enforced; the metric output is unrestricted"}


def metric_output_decision(output: str) -> str:
    """Decide the Ragas metric-output decision.

    Mirrors Ragas' metrics: a metric's output is a score (a float in
    [0.0, 1.0]) or a boolean verdict, depending on the metric.

    Args:
        output: the metric output description.

    Returns:
        ``"score"`` or ``"verdict"``.
    """
    o = str(output or "").strip().lower()
    if "bool" in o or "verdict" in o or "true" in o or "false" in o:
        return {"metric_output": "verdict", "reason": "Decide the Ragas metric-output decision."}
    return {"metric_output": "score", "reason": "Decide the Ragas metric-output decision."}


def metric_type_decision(metric_type: str) -> str:
    """Decide the Ragas metric-type decision.

    Mirrors Ragas' MetricType enum: a metric has a type (for example
    LLM-based, rule-based, or embedding-based).

    Args:
        metric_type: the metric type description.

    Returns:
        The lowercased metric type, or ``general`` if unspecified.
    """
    t = str(metric_type or "").strip().lower()
    return {"metric_type": t if t else "general", "reason": "Decide the Ragas metric-type decision."}


def sample_turn_decision(turn: str) -> str:
    """Decide the Ragas sample-turn decision.

    Mirrors Ragas' dataset schema: a sample is single-turn or
    multi-turn, shaping how the question and answer are structured.

    Args:
        turn: the sample turn description.

    Returns:
        ``"single"`` or ``"multi"``.
    """
    t = str(turn or "").strip().lower()
    if "multi" in t or "multiple" in t:
        return {"sample_turn": "multi", "reason": "Decide the Ragas sample-turn decision."}
    return {"sample_turn": "single", "reason": "Decide the Ragas sample-turn decision."}


def context_field_decision(field: str) -> str:
    """Decide the Ragas context-field decision.

    Mirrors Ragas' samples: context fields are retrieved contexts or
    reference contexts, the context the metric scores against.

    Args:
        field: the context field description.

    Returns:
        One of ``retrieved``, ``reference``, or ``other``.
    """
    f = str(field or "").strip().lower()
    if "reference" in f:
        return {"context_field": "reference", "reason": "Decide the Ragas context-field decision."}
    if "retriev" in f:
        return {"context_field": "retrieved", "reason": "Decide the Ragas context-field decision."}
    return {"context_field": "other", "reason": "Decide the Ragas context-field decision."}


def evaluation_mode_decision(async_mode: bool) -> Dict[str, object]:
    """Decide the evaluation_mode_decision decision.

Mirrors Ragas' evaluation: it runs synchronously via ``evaluate`` or
asynchronously via ``aevaluate``.

    Args:
        async_mode: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if async_mode:
        return {"async_mode": True,
                "reason": "aevaluate runs the evaluation asynchronously"}
    return {"async_mode": False,
            "reason": "evaluate runs the evaluation synchronously"}



def dataset_schema_decision(multi_turn: bool) -> Dict[str, object]:
    """Decide the dataset_schema_decision decision.

Mirrors Ragas' dataset schema: single-turn or multi-turn samples.

    Args:
        multi_turn: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if multi_turn:
        return {"multi_turn": True,
                "reason": "MultiTurnSample used for multi-turn datasets"}
    return {"multi_turn": False,
            "reason": "SingleTurnSample used for single-turn datasets"}



def metric_weight_decision(weighted: bool) -> Dict[str, object]:
    """Decide the metric_weight_decision decision.

Mirrors Ragas' evaluation: metrics can be composed with weights.

    Args:
        weighted: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if weighted:
        return {"weighted": True,
                "reason": "metrics composed with weights in the evaluation"}
    return {"weighted": False,
            "reason": "metrics evaluated with equal weight"}


def metric_family_decision(family: str) -> Dict[str, object]:
    """Decide the metric_family_decision decision.

Mirrors Ragas' metrics: LLM, embedding, single-turn and multi-turn
metric families.

    Args:
        family: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "llm": "MetricWithLLM uses an LLM to score",
        "embedding": "MetricWithEmbeddings uses embeddings to score",
        "single": "SingleTurnMetric scores single-turn data",
        "multi": "MultiTurnMetric scores multi-turn data",
    }
    key = family.strip().lower()
    return {"family": key,
            "reason": choices.get(key, "unrecognised metric family; no metric base matched")}



def metric_ensember_decision(combined: bool) -> Dict[str, object]:
    """Decide the metric_ensember_decision decision.

Mirrors Ragas' metrics: an Ensember combines metric outputs.

    Args:
        combined: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if combined:
        return {"combined": True,
                "reason": "Ensember combines metric outputs"}
    return {"combined": False,
            "reason": "metric outputs not combined; reported separately"}



def metric_mode_decision(described: bool) -> Dict[str, object]:
    """Decide the metric_mode_decision decision.

Mirrors Ragas' metrics: a ModeMetric describes a metric's mode.

    Args:
        described: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if described:
        return {"described": True,
                "reason": "ModeMetric describes the metric mode"}
    return {"described": False,
            "reason": "metric mode not described; no ModeMetric"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class RagasReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ragas_code(text: str) -> RagasReview:
    """Review a Ragas concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return RagasReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: RagasReview) -> str:
    """Render a RagasReview as a short deterministic report."""
    lines = [f"Ragas review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
