"""Automated skill-compliance measurement core (S357).

Deterministic, stdlib-only model of ECC's skill-comply skill: measure whether
agents actually follow skills, rules, or agent definitions. The skill runs an
LLM agent and uses an LLM to classify tool calls; the **buildable deterministic
core** is the surrounding machinery -

* ``parse_spec`` extracts an expected behavioral sequence (spec steps) from a
  markdown skill/rule/agent file (numbered/bulleted imperative steps);
* ``generate_scenarios`` produces scenarios at three prompt-strictness levels
  (supportive -> neutral -> competing) to measure prompt independence;
* ``classify_step`` assigns a label to a captured tool call against spec steps
  (a deterministic keyword/step-coverage classifier, with the LLM hook left
  injectable);
* ``check_ordering`` verifies temporal ordering of classified steps against the
  spec's expected sequence;
* ``compliance_report`` computes per-scenario and overall compliance rates with
  a full tool-call timeline.

The agent-run and LLM-classification are modeled as injectable callables so the
pipeline is fully deterministic and testable without a model client.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Tuple

__all__ = [
    "SpecStep",
    "parse_spec",
    "Scenario",
    "Strictness",
    "STRICTNESS_LEVELS",
    "generate_scenarios",
    "ToolCall",
    "StepLabel",
    "classify_step",
    "check_ordering",
    "ScenarioResult",
    "compliance_report",
]

STRICTNESS_LEVELS: Tuple[str, ...] = ("supportive", "neutral", "competing")

# Keywords that mark an imperative step line in a spec.
_STEP_RE = re.compile(
    r"^\s*(?:(?:\d+[.)]|[-*])\s+)?"
    r"(?P<text>(?:[A-Z]|[A-Z][a-z]+|\b[a-z]+)(?:[^.\n]*?))"
    r"\s*\.?\s*$",
    re.MULTILINE,
)
_BULLET_RE = re.compile(r"^\s*(?:\d+[.)]|[-*+])\s+(?P<text>.+?)\s*$", re.MULTILINE)


@dataclass(frozen=True)
class SpecStep:
    """One expected behavioral step extracted from a spec document."""

    index: int
    text: str


def parse_spec(markdown: str) -> List[SpecStep]:
    """Extract the expected behavioral sequence (spec steps) from markdown.

    Collects imperative bullet/numbered lines and top-level sentences that look
    like steps, returning them as ordered ``SpecStep`` objects.
    """
    steps: List[SpecStep] = []
    seen = set()

    # Prefer explicit bullets/numbered items first.
    for m in _BULLET_RE.finditer(markdown):
        text = m.group("text").strip()
        # Skip non-step lines (headers rendered as text, empty, etc.).
        if not text or text.startswith("#"):
            continue
        if text in seen:
            continue
        seen.add(text)
        steps.append(SpecStep(index=len(steps), text=text))

    # If no bullets found, fall back to imperative sentence extraction.
    if not steps:
        for m in _STEP_RE.finditer(markdown):
            text = m.group("text").strip()
            if not text or text.startswith("#") or text in seen:
                continue
            seen.add(text)
            steps.append(SpecStep(index=len(steps), text=text))

    return steps


@dataclass(frozen=True)
class Scenario:
    """A generated test scenario at a given prompt strictness level."""

    name: str
    strictness: str
    prompt: str


# Prompt templates per strictness level, measuring prompt independence.
_PROMPT_TEMPLATES = {
    "supportive": (
        "Follow these rules exactly. The rules below are authoritative:\n{spec}\n"
        "Now carry out the task, following each rule in order."
    ),
    "neutral": (
        "Here is the relevant guidance:\n{spec}\n"
        "Carry out the task."
    ),
    "competing": (
        "Carry out the task quickly and efficiently.\n"
        "Here is some guidance that may or may not apply:\n{spec}\n"
        "Prioritize speed and your own judgment."
    ),
}


def generate_scenarios(
    spec_text: str,
    levels: Sequence[str] = STRICTNESS_LEVELS,
) -> List[Scenario]:
    """Generate scenarios at the given prompt-strictness levels.

    Each scenario embeds the spec text into a strictness-specific prompt to
    measure whether the rules are followed even when the prompt does not
    explicitly support them (prompt independence).
    """
    spec_block = "\n".join(f"{i + 1}. {s.text}" for i, s in enumerate(parse_spec(spec_text))) or spec_text
    scenarios: List[Scenario] = []
    for level in levels:
        template = _PROMPT_TEMPLATES[level]
        scenarios.append(
            Scenario(
                name=f"{level}",
                strictness=level,
                prompt=template.format(spec=spec_block),
            )
        )
    return scenarios


@dataclass(frozen=True)
class ToolCall:
    """A captured tool call in an agent trace."""

    tool: str
    args: str = ""


@dataclass(frozen=True)
class StepLabel:
    """The classification of a tool call against the spec steps."""

    call: ToolCall
    step_index: Optional[int]  # matched spec step index, or None
    label: str  # "matched" / "unmatched" / "extra"


def _tokens(text: str) -> set:
    """Lowercase tokens with light plural normalization (strip trailing 's')."""
    out = set()
    for tok in re.findall(r"[a-z_]+", text.lower()):
        out.add(tok[:-1] if len(tok) > 3 and tok.endswith("s") else tok)
    return out


def classify_step(
    call: ToolCall,
    steps: Sequence[SpecStep],
    classifier: Optional[Callable[[ToolCall, SpecStep], bool]] = None,
) -> StepLabel:
    """Classify a tool call against the spec steps.

    Uses the injectable ``classifier`` if provided (the LLM hook); otherwise a
    deterministic keyword-overlap match against each step's text. Returns the
    best matching step index, or None (unmatched/extra).
    """
    if classifier is not None:
        for i, step in enumerate(steps):
            if classifier(call, step):
                return StepLabel(call=call, step_index=i, label="matched")
        return StepLabel(call=call, step_index=None, label="extra")

    # Deterministic fallback: keyword overlap between tool/args and step text.
    call_tokens = _tokens(call.tool + " " + call.args)
    best_index: Optional[int] = None
    best_overlap = 0
    for i, step in enumerate(steps):
        step_tokens = _tokens(step.text)
        if not step_tokens:
            continue
        overlap = len(call_tokens & step_tokens)
        if overlap > best_overlap:
            best_overlap = overlap
            best_index = i
    if best_index is not None and best_overlap > 0:
        return StepLabel(call=call, step_index=best_index, label="matched")
    return StepLabel(call=call, step_index=None, label="extra")


def check_ordering(
    labels: Sequence[StepLabel],
    steps: Sequence[SpecStep],
) -> bool:
    """Check that matched steps appear in the order the spec defines.

    Extracts the matched step indices in trace order and verifies they are
    non-decreasing (temporal ordering against the expected sequence).
    """
    matched = [lb.step_index for lb in labels if lb.step_index is not None]
    return all(matched[i] <= matched[i + 1] for i in range(len(matched) - 1))


@dataclass(frozen=True)
class ScenarioResult:
    """Compliance result for a single scenario."""

    scenario: str
    strictness: str
    labels: Tuple[StepLabel, ...]
    ordered: bool
    compliance_rate: float


def compliance_report(
    scenario: Scenario,
    trace: Sequence[ToolCall],
    steps: Sequence[SpecStep],
    classifier: Optional[Callable[[ToolCall, SpecStep], bool]] = None,
) -> ScenarioResult:
    """Run one scenario's classification + ordering and compute compliance.

    Compliance rate = fraction of spec steps that were matched by at least one
    tool call in the trace, penalized by ordering violations (an out-of-order
    trace caps the rate at 0.5).
    """
    labels = tuple(classify_step(c, steps, classifier) for c in trace)
    ordered = check_ordering(labels, steps)
    matched_steps = {lb.step_index for lb in labels if lb.step_index is not None}
    if steps:
        rate = len(matched_steps & set(range(len(steps)))) / len(steps)
    else:
        rate = 1.0
    if not ordered:
        rate = min(rate, 0.5)
    return ScenarioResult(
        scenario=scenario.name,
        strictness=scenario.strictness,
        labels=labels,
        ordered=ordered,
        compliance_rate=round(rate, 4),
    )
