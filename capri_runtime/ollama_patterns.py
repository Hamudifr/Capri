"""Ollama local-LLM patterns core (S816).

Deterministic, stdlib-only model of the Ollama local LLM runtime. Ollama runs
open models locally (or in the cloud) via a REST API: it manages **models**
(pull, list, show, delete) with **modelfiles** for custom definitions, runs
**inference** (chat/generate/completion) through pluggable **backends**
(llama.cpp, MLX, GPU), **streams** responses token-by-token, exposes a
**REST API** (``/api/chat`` etc.), and integrates with agents through
**OpenAI-compatible** and other integration surfaces.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Ollama area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Ollama anti-patterns;
* ``OllamaReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_MODEL_MANAGEMENT",
    "AREA_INFERENCE",
    "AREA_STREAMING",
    "AREA_API",
    "AREA_MODELFILE",
    "AREA_BACKENDS",
    "AREA_INTEGRATIONS",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_model_op",
    "select_inference_mode",
    "select_stream_mode",
    "select_api_kind",
    "select_modelfile_kind",
    "select_backend_kind",
    "select_integration_kind",
    "detect_anti_pattern",
    "ollama_model_management_decision",
    "ollama_inference_decision",
    "ollama_streaming_decision",
    "ollama_api_decision",
    "ollama_modelfile_decision",
    "ollama_backends_decision",
    "ollama_integrations_decision",
    "ollama_anti_unmanaged_model_decision",
    "ollama_anti_blocking_inference_decision",
    "ollama_anti_oversized_context_decision",
    "ollama_anti_missing_auth_decision",
    "ollama_anti_stale_model_decision",
    "ollama_anti_unbounded_request_decision",
    "OllamaReview",
    "format_review",
    "OllamaPlan",
    "plan_runtime",
    "format_plan",
]

AREA_MODEL_MANAGEMENT = "model_management"
AREA_INFERENCE = "inference"
AREA_STREAMING = "streaming"
AREA_API = "api"
AREA_MODELFILE = "modelfile"
AREA_BACKENDS = "backends"
AREA_INTEGRATIONS = "integrations"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODEL_MANAGEMENT: "Pull, list, show, and delete models on the local runtime",
    AREA_INFERENCE: "Run chat, generate, and completion inference against a model",
    AREA_STREAMING: "Stream inference responses token by token",
    AREA_API: "Expose and consume the Ollama REST API endpoints",
    AREA_MODELFILE: "Author custom models with a Modelfile",
    AREA_BACKENDS: "Select and configure the inference backend and hardware",
    AREA_INTEGRATIONS: "Integrate Ollama with agents and OpenAI-compatible clients",
}

IDIOMS: Dict[str, str] = {
    AREA_MODEL_MANAGEMENT: "Manage models explicitly with pull/list/show and versioned tags",
    AREA_INFERENCE: "Run inference with a pinned model and a bounded request",
    AREA_STREAMING: "Stream responses and handle partial token deltas",
    AREA_API: "Call the REST API with the right endpoint and request shape",
    AREA_MODELFILE: "Define custom models in a Modelfile with explicit parameters",
    AREA_BACKENDS: "Match the backend and GPU allocation to the model's needs",
    AREA_INTEGRATIONS: "Wire agents through the OpenAI-compatible or native interface",
}

_CLASSIFY_SIGNALS = {
    AREA_MODEL_MANAGEMENT: ("model management", "pull model", "list model", "model show", "delete model"),
    AREA_INFERENCE: ("inference", "chat", "generate", "completion", "run model"),
    AREA_STREAMING: ("stream", "streaming", "token stream", "stream response", "delta"),
    AREA_API: ("rest api", "api endpoint", "api/chat", "http endpoint", "api call"),
    AREA_MODELFILE: ("modelfile", "custom model", "model definition", "modelfile parameter"),
    AREA_BACKENDS: ("backend", "llama.cpp", "mlx", "gpu", "hardware", "backend kind"),
    AREA_INTEGRATIONS: ("integration", "openai compatible", "openai-compatible", "agent integration", "integration surface"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "unmanaged_model": "a model is used without lifecycle management or versioning",
    "blocking_inference": "a request blocks instead of streaming the response",
    "oversized_context": "a request exceeds the model's context window",
    "missing_auth": "the runtime API is exposed without authentication",
    "stale_model": "a model is stale and not kept up to date",
    "unbounded_request": "a request has no timeout or resource limits",
}


def classify_pattern_area(concern: str) -> str:
    """Classify an Ollama concern into an Ollama pattern area."""
    c = concern.strip().lower()
    for area in (AREA_MODEL_MANAGEMENT, AREA_INFERENCE, AREA_STREAMING, AREA_API,
                 AREA_MODELFILE, AREA_BACKENDS, AREA_INTEGRATIONS):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_MODEL_MANAGEMENT


def select_idiom(area: str) -> str:
    """Return the recommended technique for an Ollama area."""
    return IDIOMS.get(area, IDIOMS[AREA_MODEL_MANAGEMENT])


def select_model_op(op: str) -> str:
    """Select a model operation (pull/list/show/delete)."""
    o = op.strip().lower()
    if "list" in o:
        return "list"
    if "show" in o or "inspect" in o:
        return "show"
    if "delete" in o or "rm" in o or "remove" in o:
        return "delete"
    return "pull"


def select_inference_mode(mode: str) -> str:
    """Select an inference mode (chat/generate/completion)."""
    m = mode.strip().lower()
    if "generate" in m or "completion" in m:
        return "generate"
    if "completion" in m:
        return "completion"
    return "chat"


def select_stream_mode(mode: str) -> str:
    """Select a stream mode (tokens/messages/off)."""
    m = mode.strip().lower()
    if "message" in m:
        return "messages"
    if "off" in m or "none" in m or "false" in m:
        return "off"
    return "tokens"


def select_api_kind(kind: str) -> str:
    """Select an API kind (chat/generate/tags/show)."""
    k = kind.strip().lower()
    if "generate" in k:
        return "generate"
    if "tags" in k or "list" in k:
        return "tags"
    if "show" in k or "model show" in k:
        return "show"
    return "chat"


def select_modelfile_kind(kind: str) -> str:
    """Select a Modelfile concern (parameter/template/system/tool)."""
    k = kind.strip().lower()
    if "temp" in k or "param" in k:
        return "parameter"
    if "template" in k or "prompt" in k:
        return "template"
    if "system" in k:
        return "system"
    return "tool"


def select_backend_kind(kind: str) -> str:
    """Select a backend kind (cpu/gpu/mlx/llamacpp)."""
    k = kind.strip().lower()
    if "gpu" in k or "cuda" in k:
        return "gpu"
    if "mlx" in k:
        return "mlx"
    if "llama.cpp" in k or "llamacpp" in k:
        return "llamacpp"
    return "cpu"


def select_integration_kind(kind: str) -> str:
    """Select an integration kind (openai/native/agent/cli)."""
    k = kind.strip().lower()
    if "openai" in k:
        return "openai"
    if "agent" in k:
        return "agent"
    if "cli" in k or "command" in k:
        return "cli"
    return "native"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "unmanaged_model": {
        "affirm": ("model without lifecycle management", "model without versioning", "unmanaged model", "model not versioned"),
        "guard": ("model managed", "model versioned", "model lifecycle tracked", "model tagged"),
    },
    "blocking_inference": {
        "affirm": ("request blocks instead of streaming", "blocking inference", "inference blocks the request", "non-streaming blocking request"),
        "guard": ("inference streamed", "streaming response", "request streams", "streamed inference"),
    },
    "oversized_context": {
        "affirm": ("request exceeds the context window", "oversized context", "context window overrun", "prompt over context window"),
        "guard": ("context bounded", "context within window", "context trimmed", "prompt within context"),
    },
    "missing_auth": {
        "affirm": ("api exposed without authentication", "runtime api without auth", "api open without auth", "server without authentication"),
        "guard": ("api authenticated", "auth enabled", "api secured", "authentication enabled"),
    },
    "stale_model": {
        "affirm": ("model is stale", "stale model", "model not kept up to date", "model out of date"),
        "guard": ("model up to date", "model updated", "model current", "model refreshed"),
    },
    "unbounded_request": {
        "affirm": ("request without a timeout", "unbounded request", "no resource limits", "request has no limits"),
        "guard": ("request bounded", "timeout set", "request limited", "resource limits set"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def ollama_model_management_decision(ok: bool) -> dict:
    """Decide the model_management decision.

    Grounded in the Ollama idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"model_management": bool, "reason": str}``.
    """
    if ok:
        return {"model_management": True, "reason": "Manage models explicitly with pull/list/show and versioned tags"}
    return {"model_management": False, "reason": "the model_management idiom is not satisfied"}


def ollama_inference_decision(ok: bool) -> dict:
    """Decide the inference decision.

    Grounded in the Ollama idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"inference": bool, "reason": str}``.
    """
    if ok:
        return {"inference": True, "reason": "Run inference with a pinned model and a bounded request"}
    return {"inference": False, "reason": "the inference idiom is not satisfied"}


def ollama_streaming_decision(ok: bool) -> dict:
    """Decide the streaming decision.

    Grounded in the Ollama idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"streaming": bool, "reason": str}``.
    """
    if ok:
        return {"streaming": True, "reason": "Stream responses and handle partial token deltas"}
    return {"streaming": False, "reason": "the streaming idiom is not satisfied"}


def ollama_api_decision(ok: bool) -> dict:
    """Decide the api decision.

    Grounded in the Ollama idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"api": bool, "reason": str}``.
    """
    if ok:
        return {"api": True, "reason": "Call the REST API with the right endpoint and request shape"}
    return {"api": False, "reason": "the api idiom is not satisfied"}


def ollama_modelfile_decision(ok: bool) -> dict:
    """Decide the modelfile decision.

    Grounded in the Ollama idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"modelfile": bool, "reason": str}``.
    """
    if ok:
        return {"modelfile": True, "reason": "Define custom models in a Modelfile with explicit parameters"}
    return {"modelfile": False, "reason": "the modelfile idiom is not satisfied"}


def ollama_backends_decision(ok: bool) -> dict:
    """Decide the backends decision.

    Grounded in the Ollama idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"backends": bool, "reason": str}``.
    """
    if ok:
        return {"backends": True, "reason": "Match the backend and GPU allocation to the model's needs"}
    return {"backends": False, "reason": "the backends idiom is not satisfied"}


def ollama_integrations_decision(ok: bool) -> dict:
    """Decide the integrations decision.

    Grounded in the Ollama idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"integrations": bool, "reason": str}``.
    """
    if ok:
        return {"integrations": True, "reason": "Wire agents through the OpenAI-compatible or native interface"}
    return {"integrations": False, "reason": "the integrations idiom is not satisfied"}


def ollama_anti_unmanaged_model_decision(clean: bool) -> dict:
    """Decide the ollama anti-unmanaged_model decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a model is used without lifecycle management or versioning"}
    return {"clean": False, "reason": "anti-pattern present: a model is used without lifecycle management or versioning"}


def ollama_anti_blocking_inference_decision(clean: bool) -> dict:
    """Decide the ollama anti-blocking_inference decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a request blocks instead of streaming the response"}
    return {"clean": False, "reason": "anti-pattern present: a request blocks instead of streaming the response"}


def ollama_anti_oversized_context_decision(clean: bool) -> dict:
    """Decide the ollama anti-oversized_context decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a request exceeds the model's context window"}
    return {"clean": False, "reason": "anti-pattern present: a request exceeds the model's context window"}


def ollama_anti_missing_auth_decision(clean: bool) -> dict:
    """Decide the ollama anti-missing_auth decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: the runtime API is exposed without authentication"}
    return {"clean": False, "reason": "anti-pattern present: the runtime API is exposed without authentication"}


def ollama_anti_stale_model_decision(clean: bool) -> dict:
    """Decide the ollama anti-stale_model decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a model is stale and not kept up to date"}
    return {"clean": False, "reason": "anti-pattern present: a model is stale and not kept up to date"}


def ollama_anti_unbounded_request_decision(clean: bool) -> dict:
    """Decide the ollama anti-unbounded_request decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a request has no timeout or resource limits"}
    return {"clean": False, "reason": "anti-pattern present: a request has no timeout or resource limits"}


@dataclass(frozen=True)
class OllamaReview:
    """A deterministic Ollama review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: OllamaReview) -> str:
    """Render the Ollama review report."""
    lines = ["# Ollama Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class OllamaPlan:
    """A deterministic Ollama plan."""

    concern: str
    area: str
    model_op: str
    inference_mode: str
    stream_mode: str
    api_kind: str
    modelfile_kind: str
    backend_kind: str
    integration_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_runtime(
    concern: str,
    op: str = "",
    mode: str = "",
    stream: str = "",
    api: str = "",
    modelfile: str = "",
    backend: str = "",
    integration: str = "",
) -> OllamaPlan:
    """Compose a deterministic Ollama plan from the inputs."""
    area = classify_pattern_area(concern)
    op_text = op or concern
    mode_text = mode or concern
    stream_text = stream or concern
    api_text = api or concern
    modelfile_text = modelfile or concern
    backend_text = backend or concern
    integration_text = integration or concern
    hits = detect_anti_pattern(concern + " " + mode + " " + stream)
    return OllamaPlan(
        concern=concern,
        area=area,
        model_op=select_model_op(op_text),
        inference_mode=select_inference_mode(mode_text),
        stream_mode=select_stream_mode(stream_text),
        api_kind=select_api_kind(api_text),
        modelfile_kind=select_modelfile_kind(modelfile_text),
        backend_kind=select_backend_kind(backend_text),
        integration_kind=select_integration_kind(integration_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: OllamaPlan) -> str:
    """Render the Ollama plan."""
    lines = ["# Ollama Runtime Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- model op: {plan.model_op}")
    lines.append(f"- inference mode: {plan.inference_mode}")
    lines.append(f"- stream mode: {plan.stream_mode}")
    lines.append(f"- api kind: {plan.api_kind}")
    lines.append(f"- modelfile: {plan.modelfile_kind}")
    lines.append(f"- backend: {plan.backend_kind}")
    lines.append(f"- integration: {plan.integration_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
