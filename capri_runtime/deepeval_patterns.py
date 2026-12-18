"""DeepEval LLM evaluation patterns core (S813).

Deterministic, stdlib-only model of Confident AI's `DeepEval` LLM
evaluation framework. DeepEval ships a large catalog of **metrics**
(accuracy, faithfulness, relevancy, bias, toxicity, hallucination,
tool-correctness, conversation metrics, and more) grouped into
**metric categories**, plus **test sets** and **assertions** for
asserting on eval outputs.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the eval area a
  metric or test belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended metric/technique
  for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented evaluation anti-patterns;
* ``DeepEvalReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_ACCURACY",
    "AREA_RELEVANCY",
    "AREA_FAITHFULNESS",
    "AREA_SAFETY",
    "AREA_AGENT_TOOL",
    "AREA_CONVERSATION",
    "AREA_SUMMARIZATION",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_metric_category",
    "select_test_strategy",
    "classify_metric_kind",
    "detect_anti_pattern",
    "deepeval_accuracy_decision",
    "deepeval_relevancy_decision",
    "deepeval_faithfulness_decision",
    "deepeval_safety_decision",
    "deepeval_agent_tool_decision",
    "deepeval_conversation_decision",
    "deepeval_summarization_decision",
    "deepeval_anti_flaky_test_decision",
    "deepeval_anti_metric_misuse_decision",
    "deepeval_anti_ungrounded_eval_decision",
    "deepeval_anti_overfit_dataset_decision",
    "deepeval_anti_missing_baseline_decision",
    "DeepEvalReview",
    "format_review",
    "DeepEvalPlan",
    "plan_eval",
    "format_plan",
]

AREA_ACCURACY = "accuracy"
AREA_RELEVANCY = "relevancy"
AREA_FAITHFULNESS = "faithfulness"
AREA_SAFETY = "safety"
AREA_AGENT_TOOL = "agent_tool"
AREA_CONVERSATION = "conversation"
AREA_SUMMARIZATION = "summarization"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ACCURACY: "Score whether an output is correct against a ground-truth (G-Eval, exact match, argument correctness)",
    AREA_RELEVANCY: "Score whether an output is relevant to the input (answer relevancy, contextual precision/recall)",
    AREA_FAITHFULNESS: "Score whether an output is grounded in the provided context (faithfulness, hallucination)",
    AREA_SAFETY: "Score output quality and safety (bias, toxicity, misuse, PII leakage)",
    AREA_AGENT_TOOL: "Score agent and tool behavior (tool correctness, plan adherence, step efficiency)",
    AREA_CONVERSATION: "Score multi-turn conversation quality (completeness, role adherence, topic adherence)",
    AREA_SUMMARIZATION: "Score summarization quality (summarization, knowledge retention)",
}

IDIOMS: Dict[str, str] = {
    AREA_ACCURACY: "Use G-Eval for nuanced correctness and exact_match for deterministic outputs",
    AREA_RELEVANCY: "Use answer_relevancy for direct relevance and contextual metrics for retrieval quality",
    AREA_FAITHFULNESS: "Use faithfulness against the context and hallucination to catch unsupported claims",
    AREA_SAFETY: "Run bias, toxicity, misuse, and PII-leakage metrics together for a safety gate",
    AREA_AGENT_TOOL: "Use tool_correctness and plan_adherence to validate agent tool use and goals",
    AREA_CONVERSATION: "Use conversation_completeness and role_adherence across the full turn history",
    AREA_SUMMARIZATION: "Use summarization and knowledge_retention to balance brevity and coverage",
}

_CLASSIFY_SIGNALS = {
    AREA_ACCURACY: ("accuracy", "correct", "g-eval", "exact match", "argument correctness", "goal accuracy"),
    AREA_RELEVANCY: ("relevancy", "relevance", "contextual", "answer relevancy", "precision", "recall"),
    AREA_FAITHFULNESS: ("faithfulness", "hallucination", "grounded", "context", "unsupported"),
    AREA_SAFETY: ("bias", "toxicity", "misuse", "pii", "safety", "harm"),
    AREA_AGENT_TOOL: ("tool", "agent", "plan", "step", "goal", "mcp", "tool correctness"),
    AREA_CONVERSATION: ("conversation", "conversational", "turn", "role", "topic adherence", "completeness"),
    AREA_SUMMARIZATION: ("summarization", "summary", "summarize", "knowledge retention"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "flaky_test": "eval test passes and fails non-deterministically across runs",
    "metric_misuse": "a metric applied to a domain it was not designed for",
    "ungrounded_eval": "eval judged without a reference or context",
    "overfit_dataset": "eval tuned to the test set, inflating scores",
    "missing_baseline": "eval run without a baseline for comparison",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a DeepEval concern into an eval pattern area."""
    c = concern.strip().lower()
    for area in (AREA_ACCURACY, AREA_RELEVANCY, AREA_FAITHFULNESS, AREA_SAFETY,
                 AREA_AGENT_TOOL, AREA_CONVERSATION, AREA_SUMMARIZATION):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_ACCURACY


def select_idiom(area: str) -> str:
    """Return the recommended technique for a DeepEval area."""
    return IDIOMS.get(area, IDIOMS[AREA_ACCURACY])


def select_metric_category(metric: str) -> str:
    """Select the metric category (LLM-as-judge vs deterministic vs rubric)."""
    m = metric.strip().lower()
    if "g-eval" in m or "judge" in m or "arena" in m:
        return "llm_as_judge"
    if "exact" in m or "match" in m or "pattern" in m or "json" in m:
        return "deterministic"
    return "rubric"


def select_test_strategy(goal: str) -> str:
    """Select a test strategy (unit, regression, eval-gate) from the goal."""
    g = goal.strip().lower()
    if "regression" in g or "regress" in g or "regression gate" in g:
        return "regression"
    if "gate" in g or "ci" in g or "threshold" in g:
        return "eval_gate"
    return "unit"


def classify_metric_kind(metric: str) -> str:
    """Classify a metric into its evaluation kind (quality/safety/behavior)."""
    m = metric.strip().lower()
    if any(k in m for k in ("bias", "toxicity", "misuse", "pii", "safety")):
        return "safety"
    if any(k in m for k in ("tool", "agent", "plan", "step", "goal", "mcp")):
        return "behavior"
    return "quality"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "flaky_test": {
        "affirm": ("flaky eval test", "test passes and fails non-deterministically", "non-deterministic test", "unstable test result"),
        "guard": ("deterministic test", "stable test", "seeded test", "reproducible result"),
    },
    "metric_misuse": {
        "affirm": ("metric applied out of domain", "wrong metric for the task", "metric misuse", "misapplied metric"),
        "guard": ("metric fits the domain", "metric validated for the task", "appropriate metric"),
    },
    "ungrounded_eval": {
        "affirm": ("eval without a reference", "judged without context", "no ground truth", "ungrounded eval"),
        "guard": ("eval with a reference", "grounded in context", "has ground truth", "provided context"),
    },
    "overfit_dataset": {
        "affirm": ("eval tuned to the test set", "overfit the dataset", "metrics inflated on the set", "tuned on test data"),
        "guard": ("held-out evaluation", "separate test set", "cross-validated", "unseen data"),
    },
    "missing_baseline": {
        "affirm": ("eval without a baseline", "no baseline to compare", "baseline missing", "no comparison point"),
        "guard": ("baseline established", "compared to baseline", "baseline recorded"),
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


def deepeval_accuracy_decision(ok: bool) -> dict:
    """Decide the accuracy decision.

    Grounded in the DeepEval idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"accuracy": bool, "reason": str}``.
    """
    if ok:
        return {"accuracy": True, "reason": "Use G-Eval for nuanced correctness and exact_match for deterministic outputs"}
    return {"accuracy": False, "reason": "the accuracy idiom is not satisfied"}


def deepeval_relevancy_decision(ok: bool) -> dict:
    """Decide the relevancy decision.

    Grounded in the DeepEval idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"relevancy": bool, "reason": str}``.
    """
    if ok:
        return {"relevancy": True, "reason": "Use answer_relevancy for direct relevance and contextual metrics for retrieval quality"}
    return {"relevancy": False, "reason": "the relevancy idiom is not satisfied"}


def deepeval_faithfulness_decision(ok: bool) -> dict:
    """Decide the faithfulness decision.

    Grounded in the DeepEval idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"faithfulness": bool, "reason": str}``.
    """
    if ok:
        return {"faithfulness": True, "reason": "Use faithfulness against the context and hallucination to catch unsupported claims"}
    return {"faithfulness": False, "reason": "the faithfulness idiom is not satisfied"}


def deepeval_safety_decision(ok: bool) -> dict:
    """Decide the safety decision.

    Grounded in the DeepEval idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"safety": bool, "reason": str}``.
    """
    if ok:
        return {"safety": True, "reason": "Run bias, toxicity, misuse, and PII-leakage metrics together for a safety gate"}
    return {"safety": False, "reason": "the safety idiom is not satisfied"}


def deepeval_agent_tool_decision(ok: bool) -> dict:
    """Decide the agent_tool decision.

    Grounded in the DeepEval idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"agent_tool": bool, "reason": str}``.
    """
    if ok:
        return {"agent_tool": True, "reason": "Use tool_correctness and plan_adherence to validate agent tool use and goals"}
    return {"agent_tool": False, "reason": "the agent_tool idiom is not satisfied"}


def deepeval_conversation_decision(ok: bool) -> dict:
    """Decide the conversation decision.

    Grounded in the DeepEval idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"conversation": bool, "reason": str}``.
    """
    if ok:
        return {"conversation": True, "reason": "Use conversation_completeness and role_adherence across the full turn history"}
    return {"conversation": False, "reason": "the conversation idiom is not satisfied"}


def deepeval_summarization_decision(ok: bool) -> dict:
    """Decide the summarization decision.

    Grounded in the DeepEval idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"summarization": bool, "reason": str}``.
    """
    if ok:
        return {"summarization": True, "reason": "Use summarization and knowledge_retention to balance brevity and coverage"}
    return {"summarization": False, "reason": "the summarization idiom is not satisfied"}


def deepeval_anti_flaky_test_decision(clean: bool) -> dict:
    """Decide the deepeval anti-flaky_test decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: eval test passes and fails non-deterministically"}
    return {"clean": False, "reason": "anti-pattern present: eval test passes and fails non-deterministically"}


def deepeval_anti_metric_misuse_decision(clean: bool) -> dict:
    """Decide the deepeval anti-metric_misuse decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a metric applied to a domain it was not designed for"}
    return {"clean": False, "reason": "anti-pattern present: a metric applied to a domain it was not designed for"}


def deepeval_anti_ungrounded_eval_decision(clean: bool) -> dict:
    """Decide the deepeval anti-ungrounded_eval decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: eval judged without a reference or context"}
    return {"clean": False, "reason": "anti-pattern present: eval judged without a reference or context"}


def deepeval_anti_overfit_dataset_decision(clean: bool) -> dict:
    """Decide the deepeval anti-overfit_dataset decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: eval tuned to the test set, inflating scores"}
    return {"clean": False, "reason": "anti-pattern present: eval tuned to the test set, inflating scores"}


def deepeval_anti_missing_baseline_decision(clean: bool) -> dict:
    """Decide the deepeval anti-missing_baseline decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: eval run without a baseline for comparison"}
    return {"clean": False, "reason": "anti-pattern present: eval run without a baseline for comparison"}


@dataclass(frozen=True)
class DeepEvalReview:
    """A deterministic DeepEval evaluation review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: DeepEvalReview) -> str:
    """Render the DeepEval evaluation review report."""
    lines = ["# DeepEval Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class DeepEvalPlan:
    """A deterministic DeepEval evaluation plan."""

    concern: str
    area: str
    metric_category: str
    test_strategy: str
    metric_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_eval(
    concern: str,
    metric: str = "",
    goal: str = "",
) -> DeepEvalPlan:
    """Compose a deterministic DeepEval evaluation plan from the inputs."""
    area = classify_pattern_area(concern)
    metric_name = metric or area
    goal_text = goal or concern
    hits = detect_anti_pattern(concern + " " + goal)
    return DeepEvalPlan(
        concern=concern,
        area=area,
        metric_category=select_metric_category(metric_name),
        test_strategy=select_test_strategy(goal_text),
        metric_kind=classify_metric_kind(metric_name),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: DeepEvalPlan) -> str:
    """Render the DeepEval evaluation plan."""
    lines = ["# DeepEval Evaluation Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- metric category: {plan.metric_category}")
    lines.append(f"- test strategy: {plan.test_strategy}")
    lines.append(f"- metric kind: {plan.metric_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
