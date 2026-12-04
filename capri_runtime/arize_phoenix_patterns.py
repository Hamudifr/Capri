"""Arize Phoenix patterns core (S783).

Deterministic, stdlib-only model of Arize-ai/phoenix — the open-source
AI observability platform for experimentation, evaluation, and
troubleshooting: OpenTelemetry-based tracing, LLM evaluations, versioned
datasets, experiments, a prompt playground, and prompt management. The
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, review, and executable distillation**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (trace_uninstrumented, eval_unscored, dataset_unversioned,
  experiment_untracked, prompt_unversioned, playground_unused);
* ``trace_kind_decision(op)`` -> the Phoenix trace operation kind;
* ``eval_kind_decision(kind)`` -> the Phoenix eval kind (response/retrieval);
* ``dataset_version_decision(versioned)`` -> the dataset decision;
* ``experiment_decision(tracked)`` -> the experiment decision;
* ``prompt_version_decision(versioned)`` -> the prompt decision;
* ``playground_decision(used)`` -> the playground decision;
* ``ArizePhoenixReview`` / ``review_arize_phoenix_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/arize-phoenix/``): README.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TRACING", "AREA_EVALS", "AREA_DATASETS", "AREA_EXPERIMENTS",
    "AREA_PROMPTS", "AREA_PLAYGROUND",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "TRACE_OPS", "EVAL_KINDS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "trace_kind_decision", "eval_kind_decision", "dataset_version_decision",
    "experiment_decision", "prompt_version_decision", "playground_decision",
    "span_nesting_decision", "annotation_decision", "model_registration_decision",
    "trace_replay_decision", "experiment_comparison_decision",
    "dataset_sample_decision",
    "troubleshooting_decision", "ax_decision", "experimentation_decision",
    "tracing_decision", "retrieval_eval_decision", "playground_replay_decision",
    "ArizePhoenixReview", "review_arize_phoenix_code", "format_review",
    "span_processor_decision",
    "vector_store_decision",
    "telemetry_decision",
    "sandbox_decision",
    "human_agent_decision",
    "tracing_integration_decision",
]

AREA_TRACING = "tracing"
AREA_EVALS = "evals"
AREA_DATASETS = "datasets"
AREA_EXPERIMENTS = "experiments"
AREA_PROMPTS = "prompts"
AREA_PLAYGROUND = "playground"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TRACING: "Tracing: OpenTelemetry-based instrumentation that traces the LLM application runtime",
    AREA_EVALS: "Evals: LLM-based response and retrieval evaluations that benchmark application performance",
    AREA_DATASETS: "Datasets: versioned datasets of examples for experimentation, evaluation and fine-tuning",
    AREA_EXPERIMENTS: "Experiments: tracking and evaluating changes to prompts, LLMs and retrieval",
    AREA_PROMPTS: "Prompts: version-controlled, tagged prompt management",
    AREA_PLAYGROUND: "Playground: optimizing prompts, comparing models, adjusting parameters and replaying traced calls",
}

IDIOMS: Dict[str, str] = {
    AREA_TRACING: "Instrument the application with OpenTelemetry traces so the runtime is traceable.",
    AREA_EVALS: "Benchmark performance with response and retrieval LLM evals.",
    AREA_DATASETS: "Build versioned datasets of examples to drive experimentation and evaluation.",
    AREA_EXPERIMENTS: "Track each change to prompts, LLMs and retrieval as an experiment.",
    AREA_PROMPTS: "Manage prompts under version control with tagging so changes are systematic.",
    AREA_PLAYGROUND: "Iterate on prompts and models in the playground and replay traced calls to debug.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "trace_uninstrumented": {
        "description": "An application with no OpenTelemetry tracing, so the runtime is not observable",
        "affirm": r"application with no tracing|uninstrumented application|runtime not traced|no opentelemetry tracing",
        "guard": r"application traced|opentelemetry instrumentation|runtime traced",
    },
    "eval_unscored": {
        "description": "A traced call with no evaluation, so performance is not benchmarked",
        "affirm": r"call with no evaluation|trace not benchmarked|unscored call|no eval on the call",
        "guard": r"call evaluated|call benchmarked|eval on the call",
    },
    "dataset_unversioned": {
        "description": "A dataset with no versioning, so example changes are not tracked",
        "affirm": r"dataset with no version|unversioned dataset|dataset not versioned",
        "guard": r"dataset is versioned|dataset version-controlled|versioned dataset present",
    },
    "experiment_untracked": {
        "description": "A change to prompts or models with no experiment tracking, so it is not compared",
        "affirm": r"change with no experiment tracking|experiment not tracked|untracked change",
        "guard": r"experiment tracked|change tracked as an experiment",
    },
    "prompt_unversioned": {
        "description": "A prompt with no version control, so prompt changes are not systematic",
        "affirm": r"prompt with no version control|unversioned prompt|prompt not under version control",
        "guard": r"prompt versioned|version-controlled prompt|prompt under version control",
    },
    "playground_unused": {
        "description": "Traced calls that are not replayed in the playground, so they are not debugged",
        "affirm": r"traced calls not replayed|playground not used|calls not debugged in the playground",
        "guard": r"calls replayed in the playground|playground used|calls debugged in the playground",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

TRACE_OPS = ("llm_call", "retrieval", "embedding", "agent_action", "tool_call")
EVAL_KINDS = ("response", "retrieval")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_PLAYGROUND, ("playground", "replay", "compare models", "adjust parameters")),
    (AREA_DATASETS, ("dataset", "datasets", "versioned examples", "fine-tuning examples")),
    (AREA_EXPERIMENTS, ("experiment", "experiments", "track changes", "compare prompt changes")),
    (AREA_PROMPTS, ("prompt management", "prompt", "prompts", "version control", "tagging")),
    (AREA_EVALS, ("eval", "evals", "evaluation", "benchmark", "response eval", "retrieval eval")),
    (AREA_TRACING, ("trace", "traces", "tracing", "opentelemetry", "instrument", "runtime")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Phoenix pattern area, most-specific first.

    Defaults to ``tracing`` — the foundational observability activity —
    when no keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_TRACING


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_TRACING])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def trace_kind_decision(op: str) -> str:
    """Decide the Phoenix trace operation kind.

    Mirrors Phoenix's OpenTelemetry traces: llm_call, retrieval,
    embedding, agent_action, tool_call.

    Args:
        op: the operation to trace.

    Returns:
        One of the trace ops, defaulting to ``llm_call``.
    """
    o = str(op or "").strip().lower()
    if "retriev" in o:
        return {"trace_kind": "retrieval", "reason": "Decide the Phoenix trace operation kind."}
    if "embed" in o:
        return {"trace_kind": "embedding", "reason": "Decide the Phoenix trace operation kind."}
    if "agent" in o:
        return {"trace_kind": "agent_action", "reason": "Decide the Phoenix trace operation kind."}
    if "tool" in o:
        return {"trace_kind": "tool_call", "reason": "Decide the Phoenix trace operation kind."}
    return {"trace_kind": "llm_call", "reason": "Decide the Phoenix trace operation kind."}


def eval_kind_decision(kind: str) -> str:
    """Decide the Phoenix eval kind.

    Mirrors Phoenix's LLM evals: response evals and retrieval evals.

    Args:
        kind: the eval kind description.

    Returns:
        ``"response"`` or ``"retrieval"``.
    """
    k = str(kind or "").strip().lower()
    if "retriev" in k:
        return {"eval_kind": "retrieval", "reason": "Decide the Phoenix eval kind."}
    return {"eval_kind": "response", "reason": "Decide the Phoenix eval kind."}


def dataset_version_decision(versioned: bool) -> Dict[str, object]:
    """Decide the Phoenix dataset decision.

    Mirrors Phoenix's datasets: versioned datasets of examples.

    Args:
        versioned: whether the dataset is versioned.

    Returns:
        A dict: ``{"versioned", "reason"}``.
    """
    if versioned:
        return {"versioned": True,
                "reason": "dataset is versioned; example changes are tracked"}
    return {"versioned": False,
            "reason": "dataset is not versioned; example changes are not tracked"}


def experiment_decision(tracked: bool) -> Dict[str, object]:
    """Decide the Phoenix experiment decision.

    Mirrors Phoenix's experiments: changes to prompts, LLMs and
    retrieval are tracked as experiments.

    Args:
        tracked: whether the change is tracked as an experiment.

    Returns:
        A dict: ``{"tracked", "reason"}``.
    """
    if tracked:
        return {"tracked": True,
                "reason": "change tracked as an experiment for comparison"}
    return {"tracked": False,
            "reason": "change not tracked; it is not compared against a baseline"}


def prompt_version_decision(versioned: bool) -> Dict[str, object]:
    """Decide the Phoenix prompt decision.

    Mirrors Phoenix's prompt management: prompts are version-controlled
    with tagging.

    Args:
        versioned: whether the prompt is version-controlled.

    Returns:
        A dict: ``{"versioned", "reason"}``.
    """
    if versioned:
        return {"versioned": True,
                "reason": "prompt is version-controlled with tagging; changes are systematic"}
    return {"versioned": False,
            "reason": "prompt is not version-controlled; changes are not systematic"}


def playground_decision(used: bool) -> Dict[str, object]:
    """Decide the Phoenix playground decision.

    Mirrors Phoenix's playground: traced calls are replayed to debug,
    prompts optimized, models compared.

    Args:
        used: whether the playground is used.

    Returns:
        A dict: ``{"used", "reason"}``.
    """
    if used:
        return {"used": True,
                "reason": "playground used to optimize prompts, compare models and replay traced calls"}
    return {"used": False,
            "reason": "playground not used; traced calls are not replayed or debugged"}


def span_nesting_decision(nested: bool) -> Dict[str, object]:
    """Decide the Phoenix span-nesting decision.

    Mirrors Phoenix's traces: operations are nested as spans inside a
    trace so the hierarchy of an LLM call is reconstructable.

    Args:
        nested: whether spans are nested within a trace.

    Returns:
        A dict: ``{"nested", "reason"}``.
    """
    if nested:
        return {"nested": True,
                "reason": "spans nested within a trace; the operation hierarchy is reconstructable"}
    return {"nested": False,
            "reason": "spans not nested; the operation hierarchy is flat and not reconstructable"}


def annotation_decision(annotated: bool) -> Dict[str, object]:
    """Decide the Phoenix annotation decision.

    Mirrors Phoenix's evaluation: traces and spans can be annotated and
    labeled, feeding the evaluation and experiment workflows.

    Args:
        annotated: whether traces/spans are annotated.

    Returns:
        A dict: ``{"annotated", "reason"}``.
    """
    if annotated:
        return {"annotated": True,
                "reason": "traces and spans annotated; labels feed the evaluation workflow"}
    return {"annotated": False,
            "reason": "traces and spans not annotated; the evaluation has no labels"}


def model_registration_decision(registered: bool) -> Dict[str, object]:
    """Decide the Phoenix model-registration decision.

    Mirrors Phoenix's model management: models are registered so their
    performance can be tracked and compared over time.

    Args:
        registered: whether the model is registered.

    Returns:
        A dict: ``{"registered", "reason"}``.
    """
    if registered:
        return {"registered": True,
                "reason": "model registered; its performance is tracked and compared"}
    return {"registered": False,
            "reason": "model not registered; its performance is not tracked"}


def trace_replay_decision(replayed: bool) -> Dict[str, object]:
    """Decide the Phoenix trace-replay decision.

    Mirrors Phoenix's playground: traced calls are replayed to debug
    and iterate on prompts, models, and retrieval.

    Args:
        replayed: whether traced calls are replayed.

    Returns:
        A dict: ``{"replayed", "reason"}``.
    """
    if replayed:
        return {"replayed": True,
                "reason": "traced calls replayed; they are debugged and iterated on"}
    return {"replayed": False,
            "reason": "traced calls not replayed; they are not debugged or iterated on"}


def experiment_comparison_decision(compared: bool) -> Dict[str, object]:
    """Decide the Phoenix experiment-comparison decision.

    Mirrors Phoenix's experiments: an experiment is compared against a
    baseline to measure the effect of a prompt, LLM, or retrieval change.

    Args:
        compared: whether the experiment is compared against a baseline.

    Returns:
        A dict: ``{"compared", "reason"}``.
    """
    if compared:
        return {"compared": True,
                "reason": "experiment compared against a baseline; the change's effect is measured"}
    return {"compared": False,
            "reason": "experiment not compared; the change's effect is not measured"}


def dataset_sample_decision(samples: int) -> Dict[str, object]:
    """Decide the Phoenix dataset-sample decision.

    Mirrors Phoenix's datasets: a dataset holds the example samples an
    experiment or eval runs over.

    Args:
        samples: the number of samples in the dataset.

    Returns:
        A dict: ``{"samples", "reason"}``.
    """
    if samples <= 0:
        return {"samples": 0, "reason": "no dataset samples; the eval has nothing to run over"}
    return {"samples": samples,
            "reason": f"{samples} dataset sample(s); the eval runs over them"}


def troubleshooting_decision(troubleshoot: bool) -> Dict[str, object]:
    """Decide the Phoenix troubleshooting decision.

    Mirrors Phoenix's purpose: it is an observability platform for
    experimentation, evaluation, and troubleshooting.

    Args:
        troubleshoot: whether troubleshooting is a focus.

    Returns:
        A dict: ``{"troubleshooting", "reason"}``.
    """
    if troubleshoot:
        return {"troubleshooting": True,
                "reason": "troubleshooting is a focus; the platform is used to diagnose failures"}
    return {"troubleshooting": False,
            "reason": "troubleshooting is not a focus; failures are not diagnosed"}


def ax_decision(managed: bool) -> Dict[str, object]:
    """Decide the Phoenix AX decision.

    Mirrors Phoenix's deployment: Phoenix is the open-source platform;
    Arize AX is the managed production workflow.

    Args:
        managed: whether the managed Arize AX is used.

    Returns:
        A dict: ``{"managed", "reason"}``.
    """
    if managed:
        return {"managed": True,
                "reason": "managed Arize AX used; production workflows are hosted"}
    return {"managed": False,
            "reason": "open-source Phoenix used; production workflows are self-hosted"}


def experimentation_decision(experiment: bool) -> Dict[str, object]:
    """Decide the Phoenix experimentation decision.

    Mirrors Phoenix's purpose: it is an observability platform for
    experimentation, evaluation, and troubleshooting.

    Args:
        experiment: whether experimentation is a focus.

    Returns:
        A dict: ``{"experimentation", "reason"}``.
    """
    if experiment:
        return {"experimentation": True,
                "reason": "experimentation is a focus; changes are tested and compared"}
    return {"experimentation": False,
            "reason": "experimentation is not a focus; changes are not tested"}


def tracing_decision(traced: bool) -> Dict[str, object]:
    """Decide the Phoenix tracing decision.

    Mirrors Phoenix's tracing: LLM application runtime is traced using
    OpenTelemetry-based instrumentation, recording spans and traces.

    Args:
        traced: whether OpenTelemetry tracing is used.

    Returns:
        A dict: ``{"traced", "reason"}``.
    """
    if traced:
        return {"traced": True,
                "reason": "OpenTelemetry tracing used; the runtime is traced with spans and traces"}
    return {"traced": False,
            "reason": "tracing not used; the runtime is not instrumented"}


def retrieval_eval_decision(retrieval: bool) -> Dict[str, object]:
    """Decide the Phoenix retrieval-eval decision.

    Mirrors Phoenix's evaluation: LLMs benchmark the application using
    response and retrieval evals.

    Args:
        retrieval: whether retrieval evals are used.

    Returns:
        A dict: ``{"retrieval", "reason"}``.
    """
    if retrieval:
        return {"retrieval": True,
                "reason": "retrieval evals used; retrieval quality is benchmarked with LLMs"}
    return {"retrieval": False,
            "reason": "retrieval evals not used; only response evals are run"}


def playground_replay_decision(replayed: bool) -> Dict[str, object]:
    """Decide the Phoenix playground-replay decision.

    Mirrors Phoenix's Playground: prompts are optimised, models
    compared, parameters adjusted, and traced LLM calls replayed.

    Args:
        replayed: whether traced LLM calls are replayed in the playground.

    Returns:
        A dict: ``{"replayed", "reason"}``.
    """
    if replayed:
        return {"replayed": True,
                "reason": "traced calls replayed in the playground; prompts and models are iterated"}
    return {"replayed": False,
            "reason": "traced calls not replayed; the playground is not iterating on them"}


def span_processor_decision(processor: str) -> Dict[str, object]:
    """Decide the span_processor_decision decision.

Mirrors Arize Phoenix's tracing: span processors shape how spans are
collected and exported.

    Args:
        processor: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "otel": "OpenTelemetry span processor collects spans",
        "custom": "a custom span processor is configured",
    }
    key = processor.strip().lower()
    return {"processor": key,
            "reason": choices.get(key, "unrecognised span processor; default processor used")}



def vector_store_decision(store: str) -> Dict[str, object]:
    """Decide the vector_store_decision decision.

Mirrors Arize Phoenix's vector databases: many vector stores are
supported for embeddings and retrieval.

    Args:
        store: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "pgvector": "Postgres pgvector store",
        "chroma": "Chroma vector store",
        "qdrant": "Qdrant vector store",
    }
    key = store.strip().lower()
    return {"store": key,
            "reason": choices.get(key, "unrecognised vector store; default store used")}



def telemetry_decision(enabled: bool) -> Dict[str, object]:
    """Decide the telemetry_decision decision.

Mirrors Arize Phoenix's security and privacy: telemetry collection is
opt-in.

    Args:
        enabled: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if enabled:
        return {"enabled": True,
                "reason": "Phoenix privacy telemetry enabled"}
    return {"enabled": False,
            "reason": "Phoenix privacy telemetry disabled"}


def sandbox_decision(sandboxed: bool) -> Dict[str, object]:
    """Decide the sandbox_decision decision.

Mirrors Arize Phoenix's sandboxes: it can run in a sandboxed
environment.

    Args:
        sandboxed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if sandboxed:
        return {"sandboxed": True,
                "reason": "Phoenix runs in a sandboxed environment"}
    return {"sandboxed": False,
            "reason": "Phoenix runs without a sandbox"}



def human_agent_decision(served: bool) -> Dict[str, object]:
    """Decide the human_agent_decision decision.

Mirrors Arize Phoenix: it serves both humans and coding agents.

    Args:
        served: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if served:
        return {"served": True,
                "reason": "Phoenix serves both humans and coding agents"}
    return {"served": False,
            "reason": "Phoenix configured for a single audience"}



def tracing_integration_decision(integrated: bool) -> Dict[str, object]:
    """Decide the tracing_integration_decision decision.

Mirrors Arize Phoenix's tracing integrations: many language
integrations are supported.

    Args:
        integrated: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if integrated:
        return {"integrated": True,
                "reason": "a language tracing integration is wired up"}
    return {"integrated": False,
            "reason": "no tracing integration wired up"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class ArizePhoenixReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_arize_phoenix_code(text: str) -> ArizePhoenixReview:
    """Review a Phoenix concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return ArizePhoenixReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: ArizePhoenixReview) -> str:
    """Render an ArizePhoenixReview as a short deterministic report."""
    lines = [f"Arize Phoenix review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
