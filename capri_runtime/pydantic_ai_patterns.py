"""Pydantic AI patterns core (S770).

Deterministic, stdlib-only model of pydantic/pydantic-ai — the typed
agent framework: typed tool interfaces, structured output, model
fallback, subagents, planning and durable execution. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (untyped_tool, output_untyped, retry_unbounded,
  fallback_missing, signature_opaque, durable_unselected);
* ``tool_kind(text)`` -> the tool-declaration kind (function / output /
  mcp / runcontext);
* ``output_mode_decision(output_type)`` -> the OutputMode decision
  (text / tool / native / prompted);
* ``retry_budget(tools, output)`` -> the per-category retry budget;
* ``fallback_chain_decision(models, predicates)`` -> the model-fallback
  chain decision (primary, fallbacks, exhaustion);
* ``signature_type_expr(type_repr)`` -> the function-signature type
  expression (simple / literal / generic / union);
* ``durable_backend_decision(requirement)`` -> the durable-execution
  backend decision;
* ``PydanticAIReview`` / ``review_pydantic_ai_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/pydantic_ai/``): tools.py,
output.py, retries.py, _fallback.py, function_signature.py.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_TOOLS", "AREA_OUTPUT", "AREA_RETRIES", "AREA_FALLBACK",
    "AREA_SIGNATURE", "AREA_DURABLE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "TOOL_KINDS", "OUTPUT_MODES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "tool_kind", "output_mode_decision", "retry_budget",
    "fallback_chain_decision", "signature_type_expr",
    "durable_backend_decision", "strict_mode_decision",
    "dependency_decision", "retry_strategy_decision",
    "tool_schema_decision", "deferred_tool_decision",
    "output_validation_decision",
    "fallback_predicate_decision", "retry_after_decision",
    "attempt_log_decision", "result_model_decision",
    "tool_namespace_decision", "output_stream_decision", "strict_schema_decision",
    "PydanticAIReview", "review_pydantic_ai_code", "format_review",
    "retry_wait_decision",
    "function_signature_decision",
    "fallback_rejection_decision",
    "output_kind_decision",
    "tool_definition_decision",
    "choice_output_decision",
]

AREA_TOOLS = "tools"
AREA_OUTPUT = "output"
AREA_RETRIES = "retries"
AREA_FALLBACK = "fallback"
AREA_SIGNATURE = "signature"
AREA_DURABLE = "durable"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TOOLS: 'Tools: typed tool interfaces, RunContext dependency access, ModelRetry argument correction, and strict mode',
    AREA_OUTPUT: 'Output: structured output modes (text/tool/native/prompted) and typed output contracts',
    AREA_RETRIES: 'Retries: per-category retry budgets (tools/output) and wait strategies',
    AREA_FALLBACK: 'Fallback: model fallback chains with failure predicates and exhaustion handling',
    AREA_SIGNATURE: 'Signature: generated function signatures and type expressions for LLM tool calling',
    AREA_DURABLE: 'Durable: durable execution backends for resumable, crash-safe agent runs',
}

IDIOMS: Dict[str, str] = {
    AREA_TOOLS: "Type every tool with @tool and inject dependencies via RunContext; raise ModelRetry to ask the model to correct arguments.",
    AREA_OUTPUT: "Declare a typed output contract and pick the OutputMode that matches the model's native structured-output support.",
    AREA_RETRIES: "Set explicit per-category retry budgets (tools vs output) with a bounded wait strategy, never an unbounded loop.",
    AREA_FALLBACK: "Order a fallback chain by cost/reliability and name explicit failure predicates so only real failures trigger fallback.",
    AREA_SIGNATURE: "Let signatures be generated from the function + JSON schema so the LLM sees clean, typed parameter shapes.",
    AREA_DURABLE: "Choose a durable-execution backend when a run must survive crashes and resume from checkpoints.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "untyped_tool": {
        "description": "A tool with no typed signature or docstring cannot be called reliably by the model",
        "affirm": r"tool with no typed signature|untyped tool|tool without a docstring|tool with no docstring",
        "guard": r"tool with a typed signature and docstring|@tool.*typed",
    },
    "output_untyped": {
        "description": "An untyped output contract leaves structured results to chance and forces ad-hoc parsing",
        "affirm": r"output contract with no type|untyped output|output with no structured type",
        "guard": r"typed output contract|structured output type",
    },
    "retry_unbounded": {
        "description": "An unbounded or unspecified retry budget can loop forever on a deterministic failure",
        "affirm": r"retry with no budget|unbounded retry|retry forever|retry with no limit",
        "guard": r"bounded retry budget|retry budget of|max_attempts",
    },
    "fallback_missing": {
        "description": "A model call with no fallback chain fails the whole run on a single provider error",
        "affirm": r"no fallback chain|without a fallback|no fallback configured|single provider with no fallback",
        "guard": r"fallback chain configured|fallback model|fallback_on",
    },
    "signature_opaque": {
        "description": "An opaque or hand-written signature hides the real parameter types from the model",
        "affirm": r"opaque signature|hand-written signature|signature with no types|signature hiding types",
        "guard": r"generated signature|typed signature|json schema signature",
    },
    "durable_unselected": {
        "description": "A long-running run with no durable backend loses all progress on a crash",
        "affirm": r"long-running run with no durable backend|durable run with no backend|crash without a durable backend",
        "guard": r"durable backend selected|durable execution backend|temporal backend|prefect backend",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

# Concern-keyword sets for classify_pattern_area, most-specific first.
_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_FALLBACK, ("fallback", "fall back", "fallback chain", "model fallback", "provider error", "failover")),
    (AREA_DURABLE, ("durable", "resume", "checkpoint", "crash", "resumable", "durable execution", "temporal", "prefect", "hatchet")),
    (AREA_RETRIES, ("retry", "retries", "retry budget", "backoff", "wait strategy", "max_attempts")),
    (AREA_OUTPUT, ("output", "structured output", "output mode", "output type", "output contract", "native output", "prompted output")),
    (AREA_SIGNATURE, ("signature", "type expression", "function signature", "json schema", "tool schema", "parameter type")),
    (AREA_TOOLS, ("tool", "tools", "runcontext", "modelretry", "tool decorator", "tool call", "tool argument")),
]

TOOL_KINDS = ("function", "output", "mcp", "runcontext")
OUTPUT_MODES = ("text", "tool", "native", "prompted", "tool_or_text", "image", "auto")


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    """Return True if an anti-pattern fires: affirm matches and guard does not."""
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Pydantic AI pattern area.

    Matches the concern against the per-area keyword sets, most-specific
    first. Defaults to ``tools`` — the foundational area — when no keyword
    matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_TOOLS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_TOOLS])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def tool_kind(text: str) -> str:
    """Return the tool-declaration kind for a tool definition.

    Mirrors Pydantic AI's tool model: a plain ``@tool`` function, an
    output tool (``ToolOutput``), an MCP tool, or a tool that takes
    ``RunContext`` for dependency access.

    Args:
        text: the tool declaration text.

    Returns:
        One of ``function``, ``output``, ``mcp``, ``runcontext``.
    """
    t = str(text).lower()
    if "runcontext" in t or "run context" in t or "ctx:" in t:
        return "runcontext"
    if "tooloutput" in t or "output tool" in t or "max_retries" in t:
        return "output"
    if "mcp" in t or "model context protocol" in t:
        return "mcp"
    return "function"


def output_mode_decision(output_type: str) -> Dict[str, object]:
    """Decide the OutputMode for a structured output contract.

    Mirrors Pydantic AI's ``OutputMode`` (text / tool / native / prompted):
    ``native`` when the model supports native structured output and a
    typed contract is declared, ``tool`` when structured output is driven
    through a tool call, ``prompted`` when the model only needs a
    prompt-guided contract, and ``text`` for plain string output.

    Args:
        output_type: the declared output type or contract.

    Returns:
        A dict: ``{"mode", "reason"}``.
    """
    t = str(output_type or "").strip().lower()
    if not t or t in ("str", "string", "text"):
        return {"mode": "text", "reason": "plain string output; no structured contract"}
    if "native" in t:
        return {"mode": "native", "reason": "model supports native structured output with a typed contract"}
    if "tool" in t or "tooloutput" in t:
        return {"mode": "tool", "reason": "structured output driven through a tool call"}
    if "prompted" in t or "prompt" in t:
        return {"mode": "prompted", "reason": "structured output guided by a prompt contract"}
    # A typed contract (TypedDict / pydantic model) defaults to native.
    return {"mode": "native", "reason": "typed output contract; use native structured output"}


def retry_budget(tools: Optional[int] = None, output: Optional[int] = None) -> Dict[str, object]:
    """Return the per-category retry budget decision.

    Mirrors Pydantic AI's ``AgentRetries``: a bare int sets both the
    tools and output budgets; a dict sets them per category. A budget of
    0 or None means no retries for that category.

    Args:
        tools: the tool-call retry budget.
        output: the output-validation retry budget.

    Returns:
        A dict: ``{"tools", "output", "bounded", "reason"}``.
    """
    t = tools if tools is not None else 0
    o = output if output is not None else 0
    bounded = t >= 0 and o >= 0 and (t <= 10 and o <= 10)
    if not bounded:
        return {"tools": t, "output": o, "bounded": False,
                "reason": "retry budget is unbounded or unreasonably large"}
    return {"tools": t, "output": o, "bounded": True,
            "reason": f"bounded retry budget: tools={t}, output={o}"}


def fallback_chain_decision(models: List[str], predicates: Optional[List[str]] = None) -> Dict[str, object]:
    """Decide the model-fallback chain.

    Mirrors Pydantic AI's ``FallbackModel``/``ModelFallback``: a chain of
    models walked in order, with failure predicates that decide what
    counts as a fallback trigger, and ``FallbackChain`` raised when the
    chain is exhausted.

    Args:
        models: the ordered list of fallback models (primary first).
        predicates: the failure predicates that trigger fallback.

    Returns:
        A dict: ``{"primary", "fallbacks", "has_predicates", "exhausted_raises", "reason"}``.
    """
    models = [m for m in (models or []) if m]
    if not models:
        return {"primary": None, "fallbacks": [], "has_predicates": False,
                "exhausted_raises": True,
                "reason": "no fallback chain configured; a single provider error fails the run"}
    preds = [p for p in (predicates or []) if p]
    primary = models[0]
    fallbacks = models[1:]
    reason = f"fallback chain: primary={primary}, {len(fallbacks)} fallback(s)"
    if not preds:
        reason += "; no failure predicates, so any error triggers fallback"
    return {"primary": primary, "fallbacks": fallbacks,
            "has_predicates": bool(preds), "exhausted_raises": True, "reason": reason}


def signature_type_expr(type_repr: str) -> str:
    """Classify a function-signature type expression.

    Mirrors Pydantic AI's ``function_signature`` type expressions:
    ``simple`` (a bare type name), ``literal`` (``Literal[...]``),
    ``generic`` (``Base[Arg, ...]``), or ``union`` (``A | B``).

    Args:
        type_repr: the type representation string.

    Returns:
        One of ``simple``, ``literal``, ``generic``, ``union``.
    """
    t = str(type_repr or "").strip()
    if "|" in t:
        return "union"
    if t.lower().startswith("literal["):
        return "literal"
    if "[" in t and t.endswith("]"):
        return "generic"
    return "simple"


def durable_backend_decision(requirement: str) -> Dict[str, object]:
    """Decide the durable-execution backend for a run.

    Mirrors Pydantic AI's ``durable_exec`` backends (hatchet, prefect,
    temporal, dbos): a backend is required when a run must survive
    crashes and resume from checkpoints; short-lived runs need none.

    Args:
        requirement: a description of the durability requirement.

    Returns:
        A dict: ``{"needs_backend", "backend", "reason"}``.
    """
    r = str(requirement or "").strip().lower()
    if not r or r in ("none", "short", "short-lived", "ephemeral", "transient"):
        return {"needs_backend": False, "backend": None,
                "reason": "short-lived run; no durable backend required"}
    if "temporal" in r:
        return {"needs_backend": True, "backend": "temporal",
                "reason": "long-running durable run; Temporal backend for checkpoint/resume"}
    if "prefect" in r:
        return {"needs_backend": True, "backend": "prefect",
                "reason": "durable run; Prefect backend for resumable workflows"}
    if "hatchet" in r:
        return {"needs_backend": True, "backend": "hatchet",
                "reason": "durable run; Hatchet backend for event-driven workflows"}
    if "dbos" in r:
        return {"needs_backend": True, "backend": "dbos",
                "reason": "durable run; DBOS backend for transactional durability"}
    return {"needs_backend": True, "backend": "temporal",
            "reason": "long-running durable run; default to the Temporal backend"}


def strict_mode_decision(strict: bool) -> Dict[str, object]:
    """Decide the strict-mode decision.

    Mirrors Pydantic AI's strict mode: tool outputs are validated
    strictly against the declared schema, rejecting any shape the schema
    does not permit.

    Args:
        strict: whether strict validation is enabled.

    Returns:
        A dict: ``{"strict", "reason"}``.
    """
    if strict:
        return {"strict": True,
                "reason": "strict mode on; tool outputs validated strictly against the schema"}
    return {"strict": False,
            "reason": "strict mode off; tool outputs are validated leniently"}


def dependency_decision(via_context: bool) -> Dict[str, object]:
    """Decide the dependency-injection decision.

    Mirrors Pydantic AI's ``RunContext``: dependencies (DB handles,
    API clients, state) are injected through the context rather than
    captured in the closure.

    Args:
        via_context: whether dependencies are injected via RunContext.

    Returns:
        A dict: ``{"injected", "reason"}``.
    """
    if via_context:
        return {"injected": True,
                "reason": "dependencies injected via RunContext; tools stay pure and testable"}
    return {"injected": False,
            "reason": "dependencies captured in the closure; tools are harder to test"}


def retry_strategy_decision(strategy: str) -> str:
    """Decide the retry wait strategy.

    Mirrors Pydantic AI's retry wait strategies: ``exponential``
    backoff, ``fixed`` wait, or ``none``.

    Args:
        strategy: the retry wait strategy description.

    Returns:
        One of ``exponential``, ``fixed``, ``none``.
    """
    s = str(strategy or "").strip().lower()
    if "exponential" in s or "backoff" in s:
        return {"retry_strategy": "exponential", "reason": "Decide the retry wait strategy."}
    if "fixed" in s or "constant" in s:
        return {"retry_strategy": "fixed", "reason": "Decide the retry wait strategy."}
    if "none" in s or "no wait" in s:
        return {"retry_strategy": "none", "reason": "Decide the retry wait strategy."}
    return {"retry_strategy": "exponential", "reason": "Decide the retry wait strategy."}


def tool_schema_decision(has_schema: bool) -> Dict[str, object]:
    """Decide the tool-schema decision.

    Mirrors Pydantic AI's tools: each tool exposes a JSON schema
    derived from its signature so calls are validated before execution.

    Args:
        has_schema: whether the tool exposes a JSON schema.

    Returns:
        A dict: ``{"schema_declared", "reason"}``.
    """
    if has_schema:
        return {"schema_declared": True,
                "reason": "tool exposes a JSON schema; calls are validated before execution"}
    return {"schema_declared": False,
            "reason": "tool declares no schema; calls are not validated against a shape"}


def deferred_tool_decision(deferred: bool) -> Dict[str, object]:
    """Decide the deferred-tool decision.

    Mirrors Pydantic AI's deferred tools: a tool call can be deferred
    for approval or deferred execution instead of running immediately.

    Args:
        deferred: whether tool calls can be deferred.

    Returns:
        A dict: ``{"deferred", "reason"}``.
    """
    if deferred:
        return {"deferred": True,
                "reason": "tool calls deferred for approval or execution; unsafe calls are gated"}
    return {"deferred": False,
            "reason": "tool calls run immediately; there is no approval gate"}


def output_validation_decision(validated: bool) -> Dict[str, object]:
    """Decide the output-validation decision.

    Mirrors Pydantic AI's output: the model output is validated against
    the declared output schema before it is returned.

    Args:
        validated: whether the output is validated against the schema.

    Returns:
        A dict: ``{"validated", "reason"}``.
    """
    if validated:
        return {"validated": True,
                "reason": "model output validated against the output schema before return"}
    return {"validated": False,
            "reason": "model output not validated; malformed output can pass through"}


def fallback_predicate_decision(predicate: str) -> str:
    """Decide the Pydantic AI fallback predicate.

    Mirrors Pydantic AI's fallback predicates: what counts as a
    failure that triggers falling back to the next model in the chain.

    Args:
        predicate: the failure predicate description.

    Returns:
        One of ``exception``, ``output``, ``latency``, or ``none``.
    """
    p = str(predicate or "").strip().lower()
    if "output" in p or "schema" in p or "validation" in p:
        return {"fallback_predicate": "output", "reason": "Decide the Pydantic AI fallback predicate."}
    if "latency" in p or "timeout" in p or "slow" in p:
        return {"fallback_predicate": "latency", "reason": "Decide the Pydantic AI fallback predicate."}
    if "exception" in p or "error" in p or "raise" in p:
        return {"fallback_predicate": "exception", "reason": "Decide the Pydantic AI fallback predicate."}
    if "none" in p:
        return {"fallback_predicate": "none", "reason": "Decide the Pydantic AI fallback predicate."}
    return {"fallback_predicate": "exception", "reason": "Decide the Pydantic AI fallback predicate."}


def retry_after_decision(retry_after: bool) -> Dict[str, object]:
    """Decide the Pydantic AI retry-after decision.

    Mirrors Pydantic AI's retry wait strategies: ``wait_retry_after``
    respects the HTTP Retry-After header instead of a fixed wait.

    Args:
        retry_after: whether the Retry-After header is respected.

    Returns:
        A dict: ``{"respected", "reason"}``.
    """
    if retry_after:
        return {"respected": True,
                "reason": "Retry-After header respected; the wait honours the server's hint"}
    return {"respected": False,
            "reason": "Retry-After not respected; the wait uses a fixed or exponential schedule"}


def attempt_log_decision(logged: bool) -> Dict[str, object]:
    """Decide the Pydantic AI attempt-log decision.

    Mirrors Pydantic AI's AttemptLog: the records and spans of failed
    attempts are kept so a fallback or retry can inspect why it fired.

    Args:
        logged: whether failed attempts are logged.

    Returns:
        A dict: ``{"logged", "reason"}``.
    """
    if logged:
        return {"logged": True,
                "reason": "failed attempts logged; the fallback/retry can inspect why it fired"}
    return {"logged": False,
            "reason": "failed attempts not logged; the fallback/retry has no failure record"}


def result_model_decision(validated: bool) -> Dict[str, object]:
    """Decide the Pydantic AI result-model decision.

    Mirrors Pydantic AI: the agent's result is validated against a
    result model before it is returned, so the output is typed and
    checked.

    Args:
        validated: whether the result is validated against a model.

    Returns:
        A dict: ``{"validated", "reason"}``.
    """
    if validated:
        return {"validated": True,
                "reason": "result validated against a result model; the output is typed and checked"}
    return {"validated": False,
            "reason": "result not validated; the output is returned without type checking"}


def tool_namespace_decision(namespaced: bool) -> Dict[str, object]:
    """Decide the Pydantic AI tool-namespace decision.

    Mirrors Pydantic AI's tools: tools can be grouped into namespaces so
    a model can select among many tools without a single overloaded
    schema.

    Args:
        namespaced: whether tools are grouped into namespaces.

    Returns:
        A dict: ``{"namespaced", "reason"}``.
    """
    if namespaced:
        return {"namespaced": True,
                "reason": "tools grouped into namespaces; the schema is split across groups"}
    return {"namespaced": False,
            "reason": "tools not namespaced; all tools share one schema"}


def output_stream_decision(streamed: bool) -> Dict[str, object]:
    """Decide the Pydantic AI output-stream decision.

    Mirrors Pydantic AI's output: the agent's output can be streamed,
    with the output tool part emitted incrementally as it is produced.

    Args:
        streamed: whether the output is streamed.

    Returns:
        A dict: ``{"streamed", "reason"}``.
    """
    if streamed:
        return {"streamed": True,
                "reason": "output streamed; the output tool part is emitted incrementally"}
    return {"streamed": False,
            "reason": "output not streamed; the full output is produced at once"}


def strict_schema_decision(strict: bool) -> Dict[str, object]:
    """Decide the Pydantic AI strict-schema decision.

    Mirrors Pydantic AI's output: the output schema can be validated
    strictly, so the model's output must conform to the JSON schema.

    Args:
        strict: whether the output schema is validated strictly.

    Returns:
        A dict: ``{"strict", "reason"}``.
    """
    if strict:
        return {"strict": True,
                "reason": "output schema validated strictly; the output must conform"}
    return {"strict": False,
            "reason": "output schema not strict; the output is accepted more loosely"}


def retry_wait_decision(wait_after: bool) -> Dict[str, object]:
    """Decide the retry_wait_decision decision.

Mirrors Pydantic AI's retry wait policy: the RetryConfig honours the
response ``Retry-After`` header and waits before the next attempt.

    Args:
        wait_after: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if wait_after:
        return {"wait_after": True,
                "reason": "retry wait honours the response Retry-After header before the next attempt"}
    return {"wait_after": False,
            "reason": "retry does not wait; the next attempt proceeds without a Retry-After wait"}



def function_signature_decision(explicit: bool) -> Dict[str, object]:
    """Decide the function_signature_decision decision.

Mirrors Pydantic AI's function signature machinery: tools can carry an
explicit ``FunctionSignature`` built from a JSON schema.

    Args:
        explicit: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if explicit:
        return {"explicit_signature": True,
                "reason": "explicit FunctionSignature built from the tool JSON schema"}
    return {"explicit_signature": False,
            "reason": "signature inferred from the Python callable annotations"}



def fallback_rejection_decision(rejected: bool) -> Dict[str, object]:
    """Decide the fallback_rejection_decision decision.

Mirrors Pydantic AI's fallback chain: a rejected response raises
``ResponseRejected`` and advances to the next model in the chain.

    Args:
        rejected: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if rejected:
        return {"rejected": True,
                "reason": "ResponseRejected raised; the fallback chain advances to the next model"}
    return {"rejected": False,
            "reason": "response accepted; the fallback chain does not advance"}


def output_kind_decision(kind: str) -> Dict[str, object]:
    """Decide the output_kind_decision decision.

Mirrors Pydantic AI's output module: the agent output can be a
ToolOutput, NativeOutput, PromptedOutput or TextOutput.

    Args:
        kind: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "tool": "ToolOutput emits a tool result as the output",
        "native": "NativeOutput uses the model native structured output",
        "prompted": "PromptedOutput prompts for the structured output",
        "text": "TextOutput emits plain text",
    }
    key = kind.strip().lower()
    return {"kind": key,
            "reason": choices.get(key, "unrecognised output kind; no output type matched")}



def tool_definition_decision(defined: bool) -> Dict[str, object]:
    """Decide the tool_definition_decision decision.

Mirrors Pydantic AI's tools module: a ``ToolDefinition`` describes a
tool's schema and invocation.

    Args:
        defined: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if defined:
        return {"defined": True,
                "reason": "ToolDefinition describes the tool schema and invocation"}
    return {"defined": False,
            "reason": "tool has no explicit ToolDefinition; schema is inferred"}



def choice_output_decision(restricted: bool) -> Dict[str, object]:
    """Decide the choice_output_decision decision.

Mirrors Pydantic AI's output module: ``Choice`` restricts output to a
set of allowed choices.

    Args:
        restricted: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if restricted:
        return {"restricted": True,
                "reason": "Choice restricts the output to the allowed choices"}
    return {"restricted": False,
            "reason": "output not restricted to a set of choices"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class PydanticAIReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_pydantic_ai_code(text: str) -> PydanticAIReview:
    """Review a Pydantic AI concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return PydanticAIReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: PydanticAIReview) -> str:
    """Render a PydanticAIReview as a short deterministic report."""
    lines = [f"Pydantic AI review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
