"""Langfuse patterns core (S782).

Deterministic, stdlib-only model of langfuse/langfuse — the open-source
AI engineering platform for agent evals and observability: one platform
to trace and evaluate every AI call, track usage and costs, manage
prompts, and use production data to ship better AI. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, review, and executable distillation**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (trace_uninstrumented, eval_unscored, prompt_unversioned,
  cost_untracked, alert_unconfigured, gateway_unguarded);
* ``trace_kind_decision(op)`` -> the trace operation kind;
* ``eval_method_decision(method)`` -> the evaluation method;
* ``prompt_version_decision(versioned)`` -> the prompt-version decision;
* ``cost_decision(tracked)`` -> the cost-tracking decision;
* ``alert_decision(alerted)`` -> the alert decision;
* ``gateway_decision(guarded)`` -> the AI-gateway decision;
* ``LangfuseReview`` / ``review_langfuse_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/langfuse/``): README.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TRACING", "AREA_EVALS", "AREA_PROMPTS", "AREA_COSTS",
    "AREA_ALERTS", "AREA_GATEWAY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "TRACE_OPS", "EVAL_METHODS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "trace_kind_decision", "eval_method_decision", "prompt_version_decision",
    "cost_decision", "alert_decision", "gateway_decision",
    "topic_decision", "skill_version_decision", "session_decision",
    "self_host_decision", "playground_decision", "feedback_decision",
    "manual_label_decision", "dataset_experiment_decision", "sdk_decision",
    "ai_gateway_decision", "skill_versioning_decision", "topic_cluster_decision",
    "LangfuseReview", "review_langfuse_code", "format_review",
    "topic_dimension_decision",
    "prompt_cache_decision",
    "gateway_key_decision",
    "feedback_collection_decision",
    "metric_dashboard_decision",
    "api_workflow_decision",
]

AREA_TRACING = "tracing"
AREA_EVALS = "evals"
AREA_PROMPTS = "prompts"
AREA_COSTS = "costs"
AREA_ALERTS = "alerts"
AREA_GATEWAY = "gateway"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TRACING: "Tracing: ingesting traces (LLM calls, retrieval, embedding, agent actions) via OpenTelemetry to debug sessions",
    AREA_EVALS: "Evals: LLM-as-a-judge, code evaluators, user feedback, and datasets/experiments for agent evaluation",
    AREA_PROMPTS: "Prompts: centrally version-controlled, collaborative prompt management with an LLM playground",
    AREA_COSTS: "Costs: tracking usage and AI spend across any dimension",
    AREA_ALERTS: "Alerts: monitoring latency, cost, and quality with alerts",
    AREA_GATEWAY: "Gateway: one endpoint for model calls, centralizing credentials and approvals",
}

IDIOMS: Dict[str, str] = {
    AREA_TRACING: "Instrument the app with OpenTelemetry traces so every LLM call, retrieval and agent action is captured and debuggable.",
    AREA_EVALS: "Score traces with an evaluation method (LLM-as-a-judge, code, user feedback) and build datasets and experiments.",
    AREA_PROMPTS: "Version and manage prompts centrally, iterating in the playground without adding application latency.",
    AREA_COSTS: "Track usage and AI spend per user, key, and model so costs are observable.",
    AREA_ALERTS: "Configure alerts over latency, cost and quality so regressions are caught.",
    AREA_GATEWAY: "Route model calls through a gateway that centralizes credentials and approvals and records every call as a trace.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "trace_uninstrumented": {
        "description": "An AI call with no trace instrumentation, so it is not observable",
        "affirm": r"ai call with no trace|uninstrumented call|call not traced|no tracing on the call",
        "guard": r"call traced|trace instrumentation|traced call",
    },
    "eval_unscored": {
        "description": "A trace with no evaluation, so its quality is not scored",
        "affirm": r"trace with no evaluation|trace not scored|unscored trace|no eval on the trace",
        "guard": r"trace evaluated|trace scored|eval on the trace",
    },
    "prompt_unversioned": {
        "description": "A prompt with no version control, so changes are not tracked",
        "affirm": r"prompt with no version control|unversioned prompt|prompt not versioned",
        "guard": r"prompt versioned|version-controlled prompt|prompt under version control",
    },
    "cost_untracked": {
        "description": "AI spend with no cost tracking, so spend is not observable",
        "affirm": r"ai spend with no cost tracking|cost not tracked|untracked cost|no cost tracking",
        "guard": r"cost tracked|cost tracking enabled|spend tracked",
    },
    "alert_unconfigured": {
        "description": "A latency or quality regression with no alert, so it is not caught",
        "affirm": r"regression with no alert|alert not configured|no alert on the regression",
        "guard": r"alert configured|alert on the regression|alert enabled",
    },
    "gateway_unguarded": {
        "description": "Model calls that bypass the gateway, so credentials and approvals are not centralized",
        "affirm": r"model calls bypassing the gateway|calls that bypass the gateway|gateway not guarding the calls",
        "guard": r"calls routed through the gateway|gateway guarding the calls|gateway routes calls",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

TRACE_OPS = ("llm_call", "retrieval", "embedding", "agent_action", "tool_call")
EVAL_METHODS = ("llm_judge", "code", "user_feedback", "manual_label")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_GATEWAY, ("gateway", "centralize credentials", "approve models", "ai gateway")),
    (AREA_ALERTS, ("alert", "alerts", "monitor latency", "regression caught")),
    (AREA_COSTS, ("cost", "costs", "usage tracking", "ai spend", "spend")),
    (AREA_PROMPTS, ("prompt", "prompts", "version control", "playground", "prompt management")),
    (AREA_EVALS, ("eval", "evals", "evaluation", "llm-as-a-judge", "dataset", "experiment", "benchmark")),
    (AREA_TRACING, ("trace", "traces", "tracing", "opentelemetry", "instrument", "debug session")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Langfuse pattern area, most-specific first.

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
    """Decide the Langfuse trace operation kind.

    Mirrors Langfuse's traces: llm_call, retrieval, embedding,
    agent_action, tool_call.

    Args:
        op: the operation to trace.

    Returns:
        One of the trace ops, defaulting to ``llm_call``.
    """
    o = str(op or "").strip().lower()
    if "retriev" in o:
        return {"trace_kind": "retrieval", "reason": "Decide the Langfuse trace operation kind."}
    if "embed" in o:
        return {"trace_kind": "embedding", "reason": "Decide the Langfuse trace operation kind."}
    if "agent" in o:
        return {"trace_kind": "agent_action", "reason": "Decide the Langfuse trace operation kind."}
    if "tool" in o:
        return {"trace_kind": "tool_call", "reason": "Decide the Langfuse trace operation kind."}
    if "llm" in o or "model" in o:
        return {"trace_kind": "llm_call", "reason": "Decide the Langfuse trace operation kind."}
    return {"trace_kind": "llm_call", "reason": "Decide the Langfuse trace operation kind."}


def eval_method_decision(method: str) -> str:
    """Decide the Langfuse evaluation method.

    Mirrors Langfuse's evaluations: llm_judge, code, user_feedback,
    manual_label.

    Args:
        method: the evaluation method description.

    Returns:
        One of the eval methods, defaulting to ``llm_judge``.
    """
    m = str(method or "").strip().lower()
    if "code" in m:
        return {"eval_method": "code", "reason": "Decide the Langfuse evaluation method."}
    if "user" in m or "feedback" in m:
        return {"eval_method": "user_feedback", "reason": "Decide the Langfuse evaluation method."}
    if "manual" in m or "label" in m:
        return {"eval_method": "manual_label", "reason": "Decide the Langfuse evaluation method."}
    return {"eval_method": "llm_judge", "reason": "Decide the Langfuse evaluation method."}


def prompt_version_decision(versioned: bool) -> Dict[str, object]:
    """Decide the Langfuse prompt-version decision.

    Mirrors Langfuse's prompt management: prompts are centrally
    version-controlled.

    Args:
        versioned: whether the prompt is version-controlled.

    Returns:
        A dict: ``{"versioned", "reason"}``.
    """
    if versioned:
        return {"versioned": True,
                "reason": "prompt is centrally version-controlled; changes are tracked"}
    return {"versioned": False,
            "reason": "prompt is not version-controlled; changes are not tracked"}


def cost_decision(tracked: bool) -> Dict[str, object]:
    """Decide the Langfuse cost-tracking decision.

    Mirrors Langfuse's cost tracking: usage and AI spend are tracked.

    Args:
        tracked: whether cost is tracked.

    Returns:
        A dict: ``{"tracked", "reason"}``.
    """
    if tracked:
        return {"tracked": True, "reason": "usage and AI spend are tracked"}
    return {"tracked": False, "reason": "cost is not tracked; spend is not observable"}


def alert_decision(alerted: bool) -> Dict[str, object]:
    """Decide the Langfuse alert decision.

    Mirrors Langfuse's alerts: latency, cost, and quality regressions are
    alerted.

    Args:
        alerted: whether alerts are configured.

    Returns:
        A dict: ``{"alerted", "reason"}``.
    """
    if alerted:
        return {"alerted": True, "reason": "alerts configured over latency, cost and quality"}
    return {"alerted": False, "reason": "no alert configured; regressions are not caught"}


def gateway_decision(guarded: bool) -> Dict[str, object]:
    """Decide the Langfuse AI-gateway decision.

    Mirrors Langfuse's AI Gateway: model calls are routed through one
    endpoint that centralizes credentials and approvals.

    Args:
        guarded: whether calls are routed through the gateway.

    Returns:
        A dict: ``{"guarded", "reason"}``.
    """
    if guarded:
        return {"guarded": True,
                "reason": "model calls routed through the gateway; credentials and approvals centralized"}
    return {"guarded": False,
            "reason": "model calls bypass the gateway; credentials and approvals are not centralized"}


def topic_decision(topics: int) -> Dict[str, object]:
    """Decide the Langfuse topic-clustering decision.

    Mirrors Langfuse's Topics: production traces are continuously
    clustered into named topics (Intent, Sentiment, Outcome, Issues) so
    usage and breakage are visible without reading every trace.

    Args:
        topics: the number of active topic clusters.

    Returns:
        A dict: ``{"clustered", "reason"}``.
    """
    if topics <= 0:
        return {"clustered": False,
                "reason": "no topic clusters; traces are not grouped for usage/breakage views"}
    return {"clustered": True,
            "reason": f"{topics} topic cluster(s) active; production traces are grouped"}


def skill_version_decision(versioned: bool) -> Dict[str, object]:
    """Decide the Langfuse skill-version decision.

    Mirrors Langfuse's Skill Management: agent skills carry versioning
    and labels, and skill versions are linked to the traces they produced.

    Args:
        versioned: whether the skill is version-controlled.

    Returns:
        A dict: ``{"versioned", "reason"}``.
    """
    if versioned:
        return {"versioned": True,
                "reason": "skill version-controlled; versions link to the traces they produced"}
    return {"versioned": False,
            "reason": "skill not version-controlled; versions are not linked to traces"}


def session_decision(session_tracked: bool) -> Dict[str, object]:
    """Decide the Langfuse session-tracing decision.

    Mirrors Langfuse's observability: user sessions are traced so
    complex multi-step agent flows can be inspected and debugged.

    Args:
        session_tracked: whether user sessions are traced.

    Returns:
        A dict: ``{"traced", "reason"}``.
    """
    if session_tracked:
        return {"traced": True,
                "reason": "user sessions traced; multi-step agent flows are inspectable"}
    return {"traced": False,
            "reason": "user sessions not traced; multi-step flows lose their session context"}


def self_host_decision(self_hosted: bool) -> Dict[str, object]:
    """Decide the Langfuse self-host decision.

    Mirrors Langfuse's deployment: it runs on Langfuse Cloud or can be
    self-hosted for data that must stay in-environment.

    Args:
        self_hosted: whether Langfuse is self-hosted.

    Returns:
        A dict: ``{"self_hosted", "reason"}``.
    """
    if self_hosted:
        return {"self_hosted": True,
                "reason": "Langfuse self-hosted; data stays in-environment"}
    return {"self_hosted": False,
            "reason": "Langfuse on cloud; data is sent to the cloud service"}


def playground_decision(used: bool) -> Dict[str, object]:
    """Decide the Langfuse playground decision.

    Mirrors Langfuse's LLM Playground: prompts and model configs are
    tested in the playground, and a bad trace jumps straight to it.

    Args:
        used: whether the playground is used.

    Returns:
        A dict: ``{"used", "reason"}``.
    """
    if used:
        return {"used": True,
                "reason": "playground used to test prompts and model configs; bad traces iterate there"}
    return {"used": False,
            "reason": "playground not used; prompts and configs are not tested in-loop"}


def feedback_decision(collected: bool) -> Dict[str, object]:
    """Decide the Langfuse feedback decision.

    Mirrors Langfuse's evaluations: user feedback collection is one of
    the supported evaluation methods feeding the eval loop.

    Args:
        collected: whether user feedback is collected.

    Returns:
        A dict: ``{"collected", "reason"}``.
    """
    if collected:
        return {"collected": True,
                "reason": "user feedback collected; it feeds the evaluation loop"}
    return {"collected": False,
            "reason": "user feedback not collected; the evaluation lacks user signals"}


def manual_label_decision(labeled: bool) -> Dict[str, object]:
    """Decide the Langfuse manual-label decision.

    Mirrors Langfuse's evaluations: manual labeling is one of the
    supported evaluation methods, feeding human-labeled scores.

    Args:
        labeled: whether manual labeling is used.

    Returns:
        A dict: ``{"labeled", "reason"}``.
    """
    if labeled:
        return {"labeled": True,
                "reason": "manual labeling used; human-labeled scores feed the evaluation"}
    return {"labeled": False,
            "reason": "no manual labeling; the evaluation lacks human-labeled scores"}


def dataset_experiment_decision(benchmarked: bool) -> Dict[str, object]:
    """Decide the Langfuse dataset-experiment decision.

    Mirrors Langfuse's datasets and experiments: test sets and
    benchmarks are built for pre-deployment testing and continuous
    improvement.

    Args:
        benchmarked: whether datasets and experiments are used.

    Returns:
        A dict: ``{"benchmarked", "reason"}``.
    """
    if benchmarked:
        return {"benchmarked": True,
                "reason": "datasets and experiments built; pre-deployment testing is benchmarked"}
    return {"benchmarked": False,
            "reason": "no datasets or experiments; there is no pre-deployment benchmark"}


def sdk_decision(sdk: bool) -> Dict[str, object]:
    """Decide the Langfuse SDK decision.

    Mirrors Langfuse's access: the platform is reachable via the SDK,
    API, MCP, and CLI.

    Args:
        sdk: whether the SDK/API is used to access Langfuse.

    Returns:
        A dict: ``{"sdk", "reason"}``.
    """
    if sdk:
        return {"sdk": True,
                "reason": "SDK/API used; Langfuse is accessed programmatically"}
    return {"sdk": False,
            "reason": "no SDK/API; Langfuse is not accessed programmatically"}


def ai_gateway_decision(gateway: bool) -> Dict[str, object]:
    """Decide the Langfuse AI-gateway decision.

    Mirrors Langfuse's AI Gateway: one endpoint for model calls, with
    central credential management, per-user/service keys, and spend
    tracking per user, key, and model.

    Args:
        gateway: whether the AI Gateway is used.

    Returns:
        A dict: ``{"gateway", "reason"}``.
    """
    if gateway:
        return {"gateway": True,
                "reason": "AI Gateway used; one endpoint with central credentials and spend tracking"}
    return {"gateway": False,
            "reason": "AI Gateway not used; model calls go directly to providers"}


def skill_versioning_decision(versioned: bool) -> Dict[str, object]:
    """Decide the Langfuse skill-versioning decision.

    Mirrors Langfuse's Skill Management: skills carry versioning and
    labels, so versions can be promoted or rolled back without code
    changes and linked to the traces they produced.

    Args:
        versioned: whether skill versioning is used.

    Returns:
        A dict: ``{"versioned", "reason"}``.
    """
    if versioned:
        return {"versioned": True,
                "reason": "skill versioning used; versions are promoted/rolled back and trace-linked"}
    return {"versioned": False,
            "reason": "skill versioning not used; skills are not version-tracked"}


def topic_cluster_decision(clustered: bool) -> Dict[str, object]:
    """Decide the Langfuse topic-cluster decision.

    Mirrors Langfuse's Topics: production traces are continuously
    clustered into named topics across Intent, Sentiment, Outcome, and
    Issues.

    Args:
        clustered: whether traces are clustered into topics.

    Returns:
        A dict: ``{"clustered", "reason"}``.
    """
    if clustered:
        return {"clustered": True,
                "reason": "traces clustered into topics; intent/sentiment/outcome/issues are surfaced"}
    return {"clustered": False,
            "reason": "traces not clustered; topics are not surfaced"}


def topic_dimension_decision(dimension: str) -> Dict[str, object]:
    """Decide the topic_dimension_decision decision.

Mirrors Langfuse's Topics: production traces cluster into named topics
across intent, sentiment, outcome and issues dimensions.

    Args:
        dimension: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "intent": "topic clustered on Intent",
        "sentiment": "topic clustered on Sentiment",
        "outcome": "topic clustered on Outcome",
        "issues": "topic clustered on Issues",
    }
    key = dimension.strip().lower()
    return {"dimension": key,
            "reason": choices.get(key, "unrecognised topic dimension; no clustering field")}



def prompt_cache_decision(cached: bool) -> Dict[str, object]:
    """Decide the prompt_cache_decision decision.

Mirrors Langfuse's prompt management: strong server and client side
caching keeps prompt iteration latency-free.

    Args:
        cached: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if cached:
        return {"cached": True,
                "reason": "prompt management uses strong server and client side caching"}
    return {"cached": False,
            "reason": "prompts resolved without caching"}



def gateway_key_decision(keyed: bool) -> Dict[str, object]:
    """Decide the gateway_key_decision decision.

Mirrors Langfuse's AI Gateway: it issues per-user or service-account
gateway keys.

    Args:
        keyed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if keyed:
        return {"keyed": True,
                "reason": "AI Gateway issues per-user or service-account keys"}
    return {"keyed": False,
            "reason": "AI Gateway not used; provider credentials used directly"}


def feedback_collection_decision(collected: bool) -> Dict[str, object]:
    """Decide the feedback_collection_decision decision.

Mirrors Langfuse's evaluations: user feedback collection is a
supported evaluation signal.

    Args:
        collected: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if collected:
        return {"collected": True,
                "reason": "user feedback collection is a supported evaluation signal"}
    return {"collected": False,
            "reason": "user feedback not collected; no feedback signal"}



def metric_dashboard_decision(tracked: bool) -> Dict[str, object]:
    """Decide the metric_dashboard_decision decision.

Mirrors Langfuse's metrics: latency, cost and quality are tracked on
custom dashboards.

    Args:
        tracked: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if tracked:
        return {"tracked": True,
                "reason": "latency, cost and quality tracked on custom dashboards"}
    return {"tracked": False,
            "reason": "metrics not tracked on a dashboard"}



def api_workflow_decision(driven: bool) -> Dict[str, object]:
    """Decide the api_workflow_decision decision.

Mirrors Langfuse's comprehensive API: bespoke workflows use the
OpenAPI spec, SDKs and CLI.

    Args:
        driven: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if driven:
        return {"driven": True,
                "reason": "bespoke workflow driven via the OpenAPI spec, SDKs and CLI"}
    return {"driven": False,
            "reason": "workflow uses the SDK directly, not the full API surface"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class LangfuseReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_langfuse_code(text: str) -> LangfuseReview:
    """Review a Langfuse concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return LangfuseReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: LangfuseReview) -> str:
    """Render a LangfuseReview as a short deterministic report."""
    lines = [f"Langfuse review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
