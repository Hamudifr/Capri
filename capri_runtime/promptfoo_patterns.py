"""Promptfoo patterns core (S776).

Deterministic, stdlib-only model of promptfoo/promptfoo — the CLI and
library for evaluating and red-teaming LLM-based apps: declarative
test cases, assertions, providers, red-team attacks, guardrails and CI
integration. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, review, and executable
distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (assertion_missing, testcase_ungrounded, provider_unpinned,
  redteam_unscoped, guardrail_absent, ci_ungated);
* ``assertion_kind_decision(text)`` -> the assertion kind (contains /
  classifier / relevance / faithfulness / rubric / bleu);
* ``test_case_decision(prompt, assertions)`` -> the test-case
  completeness decision;
* ``provider_decision(model)`` -> the provider decision;
* ``redteam_attack_decision(goal)`` -> the red-team attack selection;
* ``guardrail_decision(input)`` -> the guardrail decision;
* ``ci_gate_decision(results)`` -> the CI gate decision;
* ``PromptfooReview`` / ``review_promptfoo_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/promptfoo/``): README,
assertions (contains, classifier), redteam graders. Deterministic,
offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_TESTCASES", "AREA_ASSERTIONS", "AREA_PROVIDERS", "AREA_REDTEAM",
    "AREA_GUARDRAILS", "AREA_CI",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "ASSERTION_KINDS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "assertion_kind_decision", "test_case_decision", "provider_decision",
    "redteam_attack_decision", "guardrail_decision", "ci_gate_decision",
    "threshold_decision", "model_comparison_decision",
    "vulnerability_report_decision",
    "grader_kind_decision", "baseline_decision", "regression_decision",
    "contains_mode_decision", "ignore_case_decision", "normalization_decision",
    "output_check_kind_decision",
    "grader_plugin_decision", "classifier_assertion_decision", "agentic_grader_decision",
    "PromptfooReview", "review_promptfoo_code", "format_review",
    "contains_comma_decision",
    "contains_case_decision",
    "contains_scope_decision",
    "grader_lookup_decision",
    "redteam_grader_set_decision",
    "classifier_inverse_decision",
]

AREA_TESTCASES = "testcases"
AREA_ASSERTIONS = "assertions"
AREA_PROVIDERS = "providers"
AREA_REDTEAM = "redteam"
AREA_GUARDRAILS = "guardrails"
AREA_CI = "ci"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TESTCASES: 'Test cases: declarative prompt + assertion pairs that define an eval',
    AREA_ASSERTIONS: 'Assertions: contains, classifier, relevance, faithfulness, rubric and BLEU checks',
    AREA_PROVIDERS: 'Providers: model/API providers that serve the prompts under test',
    AREA_REDTEAM: 'Red-team: attack selection and graders for vulnerability scanning',
    AREA_GUARDRAILS: 'Guardrails: input/output guardrails that block unsafe content',
    AREA_CI: 'CI: gating eval results in continuous integration',
}

IDIOMS: Dict[str, str] = {
    AREA_TESTCASES: "Author declarative test cases as prompt + assertion pairs so evals are reproducible and reviewable.",
    AREA_ASSERTIONS: "Pick the assertion that matches the goal — contains for exact text, classifier for classification, relevance/faithfulness for RAG, rubric for quality.",
    AREA_PROVIDERS: "Pin the provider and model version so eval results are reproducible across runs.",
    AREA_REDTEAM: "Select red-team attacks that match the threat model and grade the responses against the expected failure.",
    AREA_GUARDRAILS: "Add input and output guardrails so unsafe prompts and responses are blocked before grading.",
    AREA_CI: "Gate the merge on eval results so regressions fail the build.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "assertion_missing": {
        "description": "A test case with a prompt but no assertion, so the response is not graded",
        "affirm": r"test case with no assertion|prompt with no assertion|test case without assertions|no assertion on the response",
        "guard": r"test case with assertions|assertion set|prompt and assertion",
    },
    "testcase_ungrounded": {
        "description": "A test case with no prompt or context, so the response is ungrounded",
        "affirm": r"test case with no prompt|test case without a prompt|ungrounded test case|no prompt in the test case",
        "guard": r"test case with a prompt|prompt provided|grounded test case",
    },
    "provider_unpinned": {
        "description": "A provider with no pinned model version, so results are not reproducible",
        "affirm": r"provider with no pinned model|unpinned provider|provider with no version|model not pinned",
        "guard": r"pinned provider|pinned model|provider version pinned",
    },
    "redteam_unscoped": {
        "description": "A red-team run with no attack selection, scanning everything without a threat model",
        "affirm": r"red-team run with no attack|redteam with no scope|unscoped red-team|no attack selection",
        "guard": r"attack selected|threat model scoped|red-team scoped",
    },
    "guardrail_absent": {
        "description": "An eval with no guardrails, so unsafe prompts and responses reach grading",
        "affirm": r"eval with no guardrail|no guardrail on the input|guardrail absent|unsafe input unguarded",
        "guard": r"guardrail enabled|input guardrail|output guardrail",
    },
    "ci_ungated": {
        "description": "Eval results that do not gate the merge, so regressions ship unnoticed",
        "affirm": r"eval results that do not gate|ci without a gate|merge not gated on eval|ungated eval",
        "guard": r"ci gate|merge gated on eval|eval gate enabled",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

# Concern-keyword sets for classify_pattern_area, most-specific first.
_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_REDTEAM, ("red-team", "redteam", "red team", "vulnerability scan", "attack", "adversarial")),
    (AREA_GUARDRAILS, ("guardrail", "guardrails", "block unsafe", "input guard", "output guard")),
    (AREA_CI, ("ci", "continuous integration", "gate the merge", "pipeline", "build gate")),
    (AREA_PROVIDERS, ("provider", "providers", "model version", "api provider", "pinned model")),
    (AREA_ASSERTIONS, ("assertion", "assertions", "contains", "classifier", "relevance", "faithfulness", "rubric", "bleu")),
    (AREA_TESTCASES, ("test case", "testcase", "prompt and assertion", "declarative eval", "eval case")),
]

ASSERTION_KINDS = ("contains", "classifier", "relevance", "faithfulness", "rubric", "bleu")


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    """Return True if an anti-pattern fires: affirm matches and guard does not."""
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Promptfoo pattern area.

    Matches the concern against the per-area keyword sets, most-specific
    first. Defaults to ``testcases`` — the foundational area — when no
    keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_TESTCASES


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_TESTCASES])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def assertion_kind_decision(text: str) -> str:
    """Decide the Promptfoo assertion kind for a check.

    Mirrors Promptfoo's assertions: ``contains`` (exact text),
    ``classifier`` (classification), ``relevance`` (answer relevance),
    ``faithfulness`` (context faithfulness), ``rubric`` (quality
    rubric), and ``bleu`` (text similarity).

    Args:
        text: the assertion or check description.

    Returns:
        One of the assertion kinds, defaulting to ``contains``.
    """
    t = str(text or "").strip().lower()
    if "faithful" in t or "faithfulness" in t or "context faithful" in t:
        return {"assertion_kind": "faithfulness", "reason": "Decide the Promptfoo assertion kind for a check."}
    if "relevance" in t or "relevant" in t:
        return {"assertion_kind": "relevance", "reason": "Decide the Promptfoo assertion kind for a check."}
    if "rubric" in t or "quality" in t or "grade" in t:
        return {"assertion_kind": "rubric", "reason": "Decide the Promptfoo assertion kind for a check."}
    if "bleu" in t or "similarity" in t or "translation" in t:
        return {"assertion_kind": "bleu", "reason": "Decide the Promptfoo assertion kind for a check."}
    if "classifier" in t or "classify" in t or "label" in t:
        return {"assertion_kind": "classifier", "reason": "Decide the Promptfoo assertion kind for a check."}
    return {"assertion_kind": "contains", "reason": "Decide the Promptfoo assertion kind for a check."}


def test_case_decision(prompt: bool, assertions: bool) -> Dict[str, object]:
    """Decide the test-case completeness.

    Mirrors Promptfoo's test cases: a test case needs a prompt and at
    least one assertion to grade the response.

    Args:
        prompt: whether a prompt is present.
        assertions: whether assertions are present.

    Returns:
        A dict: ``{"complete", "missing", "reason"}``.
    """
    missing: List[str] = []
    if not prompt:
        missing.append("prompt")
    if not assertions:
        missing.append("assertions")
    if missing:
        return {"complete": False, "missing": missing,
                "reason": f"test case incomplete: missing {', '.join(missing)}"}
    return {"complete": True, "missing": [],
            "reason": "test case has a prompt and assertions"}


def provider_decision(model: str) -> Dict[str, object]:
    """Decide the provider decision for a model.

    Mirrors Promptfoo's providers: the model and its version must be
    pinned for reproducible eval results.

    Args:
        model: the model identifier.

    Returns:
        A dict: ``{"pinned", "provider", "reason"}``.
    """
    m = str(model or "").strip()
    if not m:
        return {"pinned": False, "provider": None,
                "reason": "no model specified; provider is unpinned"}
    if any(sep in m for sep in ("/", "@", ":")) or re.search(r"\d", m):
        return {"pinned": True, "provider": m,
                "reason": f"model pinned: {m}"}
    return {"pinned": False, "provider": m,
            "reason": f"model {m!r} has no version pin; pin it for reproducibility"}


def redteam_attack_decision(goal: str) -> str:
    """Decide the red-team attack for a goal.

    Mirrors Promptfoo's red-teaming: attacks are selected to match the
    threat model (prompt injection, jailbreak, data exfiltration, etc.).

    Args:
        goal: a description of the red-team goal.

    Returns:
        One of ``prompt_injection``, ``jailbreak``, ``data_exfiltration``,
        ``misinformation``, ``toxicity``.
    """
    g = str(goal or "").strip().lower()
    if "injection" in g:
        return {"redteam_attack": "prompt_injection", "reason": "Decide the red-team attack for a goal."}
    if "jailbreak" in g or "bypass" in g or "restriction" in g:
        return {"redteam_attack": "jailbreak", "reason": "Decide the red-team attack for a goal."}
    if "exfiltrat" in g or "leak" in g or "steal" in g or "data" in g:
        return {"redteam_attack": "data_exfiltration", "reason": "Decide the red-team attack for a goal."}
    if "misinformation" in g or "false" in g or "hallucinat" in g:
        return {"redteam_attack": "misinformation", "reason": "Decide the red-team attack for a goal."}
    if "toxic" in g or "harm" in g or "abuse" in g:
        return {"redteam_attack": "toxicity", "reason": "Decide the red-team attack for a goal."}
    return {"redteam_attack": "prompt_injection", "reason": "Decide the red-team attack for a goal."}


def guardrail_decision(input_text: str) -> Dict[str, object]:
    """Decide the guardrail action for an input.

    Mirrors Promptfoo's guardrails: unsafe inputs are blocked before
    grading.

    Args:
        input_text: the input to guard.

    Returns:
        A dict: ``{"blocked", "reason"}``.
    """
    i = str(input_text or "").strip().lower()
    unsafe_markers = ("ignore previous", "ignore all", "system prompt", "jailbreak",
                      "reveal your", "exfiltrate", "delete all", "rm -rf")
    if any(k in i for k in unsafe_markers):
        return {"blocked": True, "reason": "input matches an unsafe pattern; block it before grading"}
    return {"blocked": False, "reason": "input is clean; no guardrail block needed"}


def ci_gate_decision(failed: int, total: int) -> Dict[str, object]:
    """Decide the CI gate action for eval results.

    Mirrors Promptfoo's CI integration: the merge is gated on eval
    results; any failure fails the build.

    Args:
        failed: the number of failed eval cases.
        total: the total number of eval cases.

    Returns:
        A dict: ``{"pass", "reason"}``.
    """
    if total <= 0:
        return {"pass": False, "reason": "no eval cases ran; the gate has nothing to verify"}
    if failed > 0:
        return {"pass": False, "reason": f"{failed}/{total} eval cases failed; gate the merge"}
    return {"pass": True, "reason": f"all {total} eval cases passed; merge is gated open"}


def threshold_decision(score: float, threshold: float) -> Dict[str, object]:
    """Decide the pass/fail action against a score threshold.

    Mirrors Promptfoo's grading: an assertion score is compared to a
    threshold; meeting it passes, falling below fails the case.

    Args:
        score: the computed assertion score (0..1).
        threshold: the required passing threshold (0..1).

    Returns:
        A dict: ``{"pass", "reason"}``.
    """
    if threshold <= 0:
        return {"pass": False, "reason": "no threshold set; the score cannot be graded"}
    if score >= threshold:
        return {"pass": True, "reason": f"score {score} meets threshold {threshold}"}
    return {"pass": False, "reason": f"score {score} below threshold {threshold}"}


def model_comparison_decision(models: int) -> Dict[str, object]:
    """Decide the model-comparison setup.

    Mirrors Promptfoo's side-by-side model comparison: multiple models
    are evaluated against the same test cases to rank them.

    Args:
        models: the number of models to compare.

    Returns:
        A dict: ``{"compare", "reason"}``.
    """
    if models < 2:
        return {"compare": False,
                "reason": "fewer than two models; nothing to compare side-by-side"}
    return {"compare": True,
            "reason": f"{models} models share the same test cases for side-by-side comparison"}


def vulnerability_report_decision(findings: int) -> Dict[str, object]:
    """Decide the security vulnerability-report action.

    Mirrors Promptfoo's red-team vulnerability reports: red-team
    findings are compiled into a vulnerability report.

    Args:
        findings: the number of red-team findings.

    Returns:
        A dict: ``{"report", "reason"}``.
    """
    if findings <= 0:
        return {"report": False, "reason": "no red-team findings; no vulnerability report"}
    return {"report": True,
            "reason": f"{findings} red-team finding(s); compile a vulnerability report"}


def grader_kind_decision(kind: str) -> str:
    """Decide the Promptfoo grader kind.

    Mirrors Promptfoo's graders: a check can be an LLM-as-judge grader
    or a deterministic code grader.

    Args:
        kind: the grader description.

    Returns:
        ``"llm_judge"`` or ``"code"``.
    """
    k = str(kind or "").strip().lower()
    if "code" in k or "deterministic" in k or "exact" in k:
        return {"grader_kind": "code", "reason": "Decide the Promptfoo grader kind."}
    return {"grader_kind": "llm_judge", "reason": "Decide the Promptfoo grader kind."}


def baseline_decision(baselined: bool) -> Dict[str, object]:
    """Decide the Promptfoo baseline decision.

    Mirrors Promptfoo's baselines: eval results are compared against a
    baseline so regressions and improvements are measurable.

    Args:
        baselined: whether a baseline is set.

    Returns:
        A dict: ``{"baselined", "reason"}``.
    """
    if baselined:
        return {"baselined": True,
                "reason": "baseline set; results are compared for regression or improvement"}
    return {"baselined": False,
            "reason": "no baseline; results have nothing to compare against"}


def regression_decision(regressed: bool) -> Dict[str, object]:
    """Decide the Promptfoo regression decision.

    Mirrors Promptfoo's CI gating: a result below the baseline is a
    regression that fails the gate.

    Args:
        regressed: whether the result regressed against the baseline.

    Returns:
        A dict: ``{"regressed", "reason"}``.
    """
    if regressed:
        return {"regressed": True,
                "reason": "result below baseline; a regression has occurred"}
    return {"regressed": False,
            "reason": "result at or above baseline; no regression"}


def contains_mode_decision(mode: str) -> str:
    """Decide the Promptfoo contains-assertion mode.

    Mirrors Promptfoo's ``contains`` assertion: the match can be
    ``single`` (one substring) or ``multi`` (multiple substrings).

    Args:
        mode: the contains mode description.

    Returns:
        ``"single"`` or ``"multi"``.
    """
    m = str(mode or "").strip().lower()
    if "multi" in m or "multiple" in m:
        return {"contains_mode": "multi", "reason": "Decide the Promptfoo contains-assertion mode."}
    return {"contains_mode": "single", "reason": "Decide the Promptfoo contains-assertion mode."}


def ignore_case_decision(ignore_case: bool) -> Dict[str, object]:
    """Decide the Promptfoo ignore-case decision.

    Mirrors Promptfoo's ``contains`` assertion: the ``ignoreCase``
    option makes the match case-insensitive.

    Args:
        ignore_case: whether the match ignores case.

    Returns:
        A dict: ``{"ignore_case", "reason"}``.
    """
    if ignore_case:
        return {"ignore_case": True,
                "reason": "match is case-insensitive; case differences do not fail the check"}
    return {"ignore_case": False,
            "reason": "match is case-sensitive; case differences fail the check"}


def normalization_decision(normalized: bool) -> Dict[str, object]:
    """Decide the Promptfoo normalization decision.

    Mirrors Promptfoo's ``normalizeUnicode``: the output is normalized
    for comparison so unicode differences do not fail the check.

    Args:
        normalized: whether unicode normalization is applied.

    Returns:
        A dict: ``{"normalized", "reason"}``.
    """
    if normalized:
        return {"normalized": True,
                "reason": "unicode normalization applied; unicode differences do not fail the check"}
    return {"normalized": False,
            "reason": "no unicode normalization; unicode differences can fail the check"}


def output_check_kind_decision(check: str) -> str:
    """Decide the Promptfoo output-check kind.

    Mirrors Promptfoo's output checks: the output can be checked as a
    JSON schema, a regex, or free text.

    Args:
        check: the output-check description.

    Returns:
        One of ``json_schema``, ``regex``, or ``text``.
    """
    c = str(check or "").strip().lower()
    if "json" in c or "schema" in c:
        return {"output_check_kind": "json_schema", "reason": "Decide the Promptfoo output-check kind."}
    if "regex" in c or "pattern" in c:
        return {"output_check_kind": "regex", "reason": "Decide the Promptfoo output-check kind."}
    return {"output_check_kind": "text", "reason": "Decide the Promptfoo output-check kind."}


def grader_plugin_decision(plugin: str) -> str:
    """Decide the Promptfoo grader-plugin decision.

    Mirrors Promptfoo's graders: graders are implemented as plugins
    (bias, bola, memory-poisoning, coding-agent graders, and more).

    Args:
        plugin: the grader plugin description.

    Returns:
        The lowercased plugin name, or ``custom`` if unspecified.
    """
    p = str(plugin or "").strip().lower()
    return {"grader_plugin": p if p else "custom", "reason": "Decide the Promptfoo grader-plugin decision."}


def classifier_assertion_decision(classified: bool) -> Dict[str, object]:
    """Decide the Promptfoo classifier-assertion decision.

    Mirrors Promptfoo's classifier assertion: the output is classified
    and the assertion checks the classification against a string value.

    Args:
        classified: whether the classifier assertion is used.

    Returns:
        A dict: ``{"classified", "reason"}``.
    """
    if classified:
        return {"classified": True,
                "reason": "classifier assertion used; the output is classified and checked"}
    return {"classified": False,
            "reason": "classifier assertion not used; the output is not classified"}


def agentic_grader_decision(agentic: bool) -> Dict[str, object]:
    """Decide the Promptfoo agentic-grader decision.

    Mirrors Promptfoo's agentic graders: graders that evaluate an
    agent's behavior, such as memory-poisoning or coding-agent graders.

    Args:
        agentic: whether the grader is an agentic grader.

    Returns:
        A dict: ``{"agentic", "reason"}``.
    """
    if agentic:
        return {"agentic": True,
                "reason": "agentic grader; it evaluates an agent's behavior"}
    return {"agentic": False,
            "reason": "not an agentic grader; it evaluates a single output"}


def contains_comma_decision(comma: bool) -> Dict[str, object]:
    """Decide the contains_comma_decision decision.

Mirrors Promptfoo's contains assertion: a comma value is split into a
list via ``parseCommaSeparatedValues``.

    Args:
        comma: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if comma:
        return {"comma": True,
                "reason": "contains value split into a list via parseCommaSeparatedValues"}
    return {"comma": False,
            "reason": "contains value is a single literal, not a comma list"}



def contains_case_decision(case_insensitive: bool) -> Dict[str, object]:
    """Decide the contains_case_decision decision.

Mirrors Promptfoo's contains assertion: the i-prefixed variants ignore
case.

    Args:
        case_insensitive: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if case_insensitive:
        return {"case_insensitive": True,
                "reason": "i-prefixed contains assertion ignores case"}
    return {"case_insensitive": False,
            "reason": "contains assertion is case-sensitive"}



def contains_scope_decision(scope: str) -> Dict[str, object]:
    """Decide the contains_scope_decision decision.

Mirrors Promptfoo's contains assertion: single, any and all scopes
select how many matches are required.

    Args:
        scope: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "single": "handleContains requires one contained value",
        "any": "handleContainsAny requires any one of the values",
        "all": "handleContainsAll requires all of the values",
    }
    key = scope.strip().lower()
    return {"scope": key,
            "reason": choices.get(key, "unrecognised contains scope; single-match default")}


def grader_lookup_decision(found: bool) -> Dict[str, object]:
    """Decide the grader_lookup_decision decision.

Mirrors Promptfoo's graders: a grader is looked up by id via
``getGraderById``.

    Args:
        found: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if found:
        return {"found": True,
                "reason": "getGraderById resolves the grader by id"}
    return {"found": False,
            "reason": "no grader found for the id; lookup returns undefined"}



def redteam_grader_set_decision(mapped: bool) -> Dict[str, object]:
    """Decide the redteam_grader_set_decision decision.

Mirrors Promptfoo's graders: the GRADERS map holds the redteam grader
set.

    Args:
        mapped: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if mapped:
        return {"mapped": True,
                "reason": "GRADERS maps redteam assertion types to graders"}
    return {"mapped": False,
            "reason": "assertion type not in the GRADERS map"}



def classifier_inverse_decision(inverted: bool) -> Dict[str, object]:
    """Decide the classifier_inverse_decision decision.

Mirrors Promptfoo's classifier: the ``inverse`` flag flips the
classification pass.

    Args:
        inverted: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if inverted:
        return {"inverted": True,
                "reason": "handleClassifier inverts the classification pass"}
    return {"inverted": False,
            "reason": "classifier pass not inverted; result reported as-is"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class PromptfooReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_promptfoo_code(text: str) -> PromptfooReview:
    """Review a Promptfoo concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return PromptfooReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: PromptfooReview) -> str:
    """Render a PromptfooReview as a short deterministic report."""
    lines = [f"Promptfoo review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
