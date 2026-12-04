"""DSPy patterns core (S762).

Deterministic, stdlib-only model of stanfordnlp/dspy's declarative LLM
programming discipline: signatures declare the input/output interface,
predictors are composable modules, teleprompters optimize a student program
against a metric, and evaluate closes the loop. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (signature_untyped, prompt_hardcoded, metric_mismatched,
  program_uncompiled, demos_missing, field_ambiguous);
* ``PREDICTORS`` / ``predictor_kind(semantics)`` -> the predictor module a
  pattern implies (predict, chain_of_thought, react, refine, best_of_n,
  multi_chain_comparison, parallel);
* ``OPTIMIZERS`` / ``optimizer_kind(semantics)`` -> the teleprompter a
  strategy implies (bootstrap, mipro, gepa, random_search, ensemble,
  vanilla);
* ``signature_fields(text)`` -> parse the input/output fields from a
  signature string;
* ``field_direction(name, signature)`` -> whether a field is an input or
  an output;
* ``metric_kind(semantics)`` -> the metric a scoring need implies (EM, F1,
  HotPotF1, exact_match, passage_match);
* ``optimize_decision(student, trainset, metric)`` -> the compile decision;
* ``DSPyReview`` / ``review_dspy_code(text)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_SIGNATURE", "AREA_PREDICT", "AREA_TELEPROMPT", "AREA_METRIC",
    "AREA_EXAMPLE", "AREA_PROGRAM",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "PREDICTORS", "OPTIMIZERS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "predictor_kind", "optimizer_kind", "signature_fields",
    "field_direction", "metric_kind", "optimize_decision",
    "metric_score", "field_kind", "validation_split_decision",
    "em_metric_decision", "f1_metric_decision", "signature_instruction_decision",
    "input_field_decision", "output_field_decision", "lm_state_sanitize_decision",
    "adapter_resolve_decision", "compile_optimizer_decision", "predict_caching_decision",
    "evaluate_parallel_decision",
    "signature_string_decision", "demo_decision", "teleprompt_decision",
    "DSPyReview", "review_dspy_code", "format_review",
    "field_kind_decision",
    "metric_function_decision",
    "type_compat_decision",
    "signature_ensure_decision",
    "signature_build_decision",
    "prefix_inference_decision",
]

AREA_SIGNATURE = "signature"
AREA_PREDICT = "predict"
AREA_TELEPROMPT = "teleprompt"
AREA_METRIC = "metric"
AREA_EXAMPLE = "example"
AREA_PROGRAM = "program"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SIGNATURE: 'Signature: declare the typed input/output interface and instructions for a task',
    AREA_PREDICT: 'Predict: choose the composable predictor module that maps inputs to outputs',
    AREA_TELEPROMPT: 'Teleprompt: optimize a student program against a metric to compile better prompts',
    AREA_METRIC: 'Metric: pick the metric that measures whether the output is correct',
    AREA_EXAMPLE: 'Example: define typed task examples with inputs and reference outputs',
    AREA_PROGRAM: 'Program: compose predictors into a module and run it over a dataset',
}

IDIOMS: Dict[str, str] = {
    AREA_SIGNATURE: 'Declare typed input/output fields with a signature, not a hand-written prompt',
    AREA_PREDICT: 'Pick the predictor module that matches the reasoning shape (predict, cot, react, refine)',
    AREA_TELEPROMPT: 'Compile the student against a metric with a teleprompter instead of hand-tuning',
    AREA_METRIC: 'Score with the metric that matches the output (EM for exact, F1 for partial)',
    AREA_EXAMPLE: 'Build examples with explicit inputs and reference outputs for the metric',
    AREA_PROGRAM: 'Compose predictors into a program and evaluate it over a devset',
}

PREDICTORS: Dict[str, str] = {
    "predict": 'The basic Predict module: map inputs to outputs via the signature',
    "chain_of_thought": 'ChainOfThought: reason step-by-step before producing the output',
    "react": 'ReAct: interleave reasoning and tool/action steps to reach the answer',
    "refine": 'Refine: iteratively improve an output by refining a draft',
    "best_of_n": 'BestOfN: sample n candidates and keep the best by a scorer',
    "multi_chain_comparison": 'MultiChainComparison: compare multiple reasoning chains',
    "parallel": 'Parallel: run several predictors and aggregate their outputs',
}

OPTIMIZERS: Dict[str, str] = {
    "bootstrap": 'BootstrapOptimizer: generate labeled traces to teach the student (few-shot demos)',
    "mipro": 'MIPRO: metric-guided instruction/demo optimization with a search over prompts',
    "gepa": 'GEPA: reflective prompt evolution that improves instructions from feedback',
    "random_search": 'RandomSearch: search over a space of candidate instructions/demos',
    "ensemble": 'Ensemble: combine multiple compiled programs for robustness',
    "vanilla": 'Vanilla: no optimization, use the program as-is (baseline)',
}

# The anti-patterns: name -> (affirmation that fires it, guard that suppresses it).
_ANTI_DEFS: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "signature_untyped": (
        ("a signature with untyped or ambiguous fields",
         "signature without typed fields",
         "untyped signature",
         "fields without types"),
        ("typed input/output fields",
         "signature declares typed fields",
         "fields with explicit types"),
    ),
    "prompt_hardcoded": (
        ("hardcoding a brittle prompt instead of a signature",
         "a hand-written brittle prompt",
         "prompting instead of programming",
         "hardcoded prompt text"),
        ("a declared signature",
         "programming with a signature",
         "signature-based interface"),
    ),
    "metric_mismatched": (
        ("scoring with a metric that does not match the output",
         "a metric that does not measure the output",
         "wrong metric for the task",
         "metric mismatched to the output"),
        ("the metric matches the output",
         "metric chosen for the output",
         "correct metric for the task"),
    ),
    "program_uncompiled": (
        ("shipping a program without compiling it against a metric",
         "running a program without optimization",
         "no teleprompt compilation step",
         "uncompiled program"),
        ("the program is compiled",
         "compiled against a metric",
         "optimized with a teleprompter"),
    ),
    "demos_missing": (
        ("a predictor with no demonstrations",
         "no few-shot demos provided",
         "missing demonstrations",
         "predictor without demos"),
        ("demonstrations provided",
         "few-shot demos included",
         "demos supplied to the predictor"),
    ),
    "field_ambiguous": (
        ("a field whose direction is ambiguous",
         "a field that is neither clearly input nor output",
         "ambiguous field direction",
         "unclear whether a field is input or output"),
        ("field direction is explicit",
         "input and output fields are distinct",
         "clear field direction"),
    ),
}

ANTI_PATTERNS: Dict[str, str] = {
    "signature_untyped": 'A signature with untyped or ambiguous fields instead of explicit types',
    "prompt_hardcoded": 'Hardcoding a brittle prompt instead of declaring a signature',
    "metric_mismatched": 'Scoring with a metric that does not match the output being produced',
    "program_uncompiled": 'Shipping a program without compiling it against a metric',
    "demos_missing": 'A predictor with no demonstrations to guide the model',
    "field_ambiguous": 'A field whose input/output direction is ambiguous',
}


def classify_pattern_area(text: str) -> str:
    """Classify a concern into one of the six DSPy disciplines."""
    t = text.lower()
    if any(k in t for k in ("signature", "input field", "output field", "declare the interface", "typed interface")):
        return AREA_SIGNATURE
    # Check program before predict: "compose predictors into a program" is a
    # program concern even though it mentions "predictors".
    if any(k in t for k in ("program", "compose predictors", "module composition", "run the program", "evaluate it")):
        return AREA_PROGRAM
    if any(k in t for k in ("predictor", "chain of thought", "chain-of-thought", "react", "refine", "best of n", "predictor module")):
        return AREA_PREDICT
    if any(k in t for k in ("teleprompt", "optimize the student", "compile the program", "optimizer", "bootstrap", "mipro", "gepa")):
        return AREA_TELEPROMPT
    if any(k in t for k in ("metric", "scoring", "em score", "f1 score", "measure the output")):
        return AREA_METRIC
    if any(k in t for k in ("example", "task example", "devset", "dataset example", "reference output")):
        return AREA_EXAMPLE
    return AREA_PROGRAM


def select_idiom(area: str) -> str:
    """Return the recommended technique idiom for an area."""
    return IDIOMS.get(area, IDIOMS[AREA_PROGRAM])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, (fires, guards) in _ANTI_DEFS.items():
        fires_l = [f.lower() for f in fires]
        guards_l = [g.lower() for g in guards]
        if any(f in t for f in fires_l) and not any(g in t for g in guards_l):
            found.append(name)
    return found


def predictor_kind(semantics: str) -> str:
    """Return the predictor module a reasoning-shape description implies."""
    t = semantics.lower()
    if any(k in t for k in ("chain of thought", "chain-of-thought", "reason step by step", "think step by step", "reasoning before")):
        return "chain_of_thought"
    if any(k in t for k in ("react", "reason and act", "interleave reasoning and action", "interleave reasoning and tool", "tool use with reasoning", "thought and action", "tool actions")):
        return "react"
    if any(k in t for k in ("refine", "iteratively improve", "revise a draft", "refine a draft")):
        return "refine"
    if any(k in t for k in ("best of n", "best-of-n", "sample n candidates", "sample multiple and keep best")):
        return "best_of_n"
    if any(k in t for k in ("compare multiple chains", "multiple reasoning chains", "compare chains")):
        return "multi_chain_comparison"
    if any(k in t for k in ("parallel", "run several predictors", "aggregate multiple outputs")):
        return "parallel"
    return "predict"


def optimizer_kind(semantics: str) -> str:
    """Return the teleprompter an optimization strategy implies."""
    t = semantics.lower()
    if any(k in t for k in ("bootstrap", "generate labeled traces", "teach with traces", "few-shot demos from traces")):
        return "bootstrap"
    if any(k in t for k in ("mipro", "metric-guided instruction", "search over prompts", "instruction and demo optimization")):
        return "mipro"
    if any(k in t for k in ("gepa", "reflective prompt evolution", "reflective evolution", "prompt evolution")):
        return "gepa"
    if any(k in t for k in ("random search", "search a space of candidates", "search a space of candidate", "random candidate search")):
        return "random_search"
    if any(k in t for k in ("ensemble", "combine multiple programs", "combine compiled programs", "combine multiple compiled")):
        return "ensemble"
    if any(k in t for k in ("no optimization", "baseline", "as-is", "without compiling")):
        return "vanilla"
    return "bootstrap"


def signature_fields(text: str) -> Dict[str, object]:
    """Parse the input/output fields from a signature string.

    Mirrors DSPy's ``Signature("a, b -> c, d")``: the fields left of ``->``
    are inputs, the fields right of ``->`` are outputs.

    Args:
        text: the signature string, e.g. ``"question, context -> answer"``.

    Returns:
        A dict: ``{"inputs", "outputs", "instructions"}`` where inputs and
        outputs are lists of field names and instructions is the parsed
        instruction (if a quoted instruction was supplied).
    """
    t = text.strip()
    instructions = ""
    # An optional quoted instruction after the arrow or at the end.
    m_instr = re.search(r'"([^"]*)"', t)
    if m_instr:
        instructions = m_instr.group(1)
        t = t.replace(m_instr.group(0), "")
    # Split on the arrow; support "->" and "→".
    parts = re.split(r"->|→", t)
    if len(parts) == 1:
        # No arrow: treat everything as inputs.
        return {"inputs": _split_fields(parts[0]), "outputs": [], "instructions": instructions}
    inputs = _split_fields(parts[0])
    outputs = _split_fields(parts[1])
    return {"inputs": inputs, "outputs": outputs, "instructions": instructions}


def _split_fields(segment: str) -> List[str]:
    """Split a signature segment into field names, stripping commas/spaces."""
    seg = segment.strip()
    if not seg:
        return []
    # Handle a trailing comma and split on commas.
    seg = seg.rstrip(",")
    fields = [f.strip() for f in seg.split(",") if f.strip()]
    # Each field may carry a type annotation "name: Type" — keep the name.
    return [f.split(":", 1)[0].strip() for f in fields]


def field_direction(name: str, signature: str) -> str:
    """Return whether a field is an input or an output in a signature.

    Args:
        name: the field name.
        signature: the signature string, e.g. ``"question, context -> answer"``.

    Returns:
        ``"input"``, ``"output"``, or ``"unknown"``.
    """
    parsed = signature_fields(signature)
    inputs = set(parsed["inputs"])
    outputs = set(parsed["outputs"])
    if name in inputs:
        return "input"
    if name in outputs:
        return "output"
    return "unknown"


def metric_kind(semantics: str) -> str:
    """Return the metric a scoring need implies."""
    t = semantics.lower()
    if any(k in t for k in ("hotpot", "hotpotqa")):
        return "HotPotF1"
    if any(k in t for k in ("exact match", "exact-match", "exact equality", "string exact")):
        return "EM"
    if any(k in t for k in ("f1", "token-level", "partial match", "overlap")):
        return "F1"
    if any(k in t for k in ("answer exact", "answer passage", "passage match")):
        return "answer_match"
    return "EM"


def optimize_decision(
    student: bool,
    trainset: bool,
    metric: bool,
) -> Dict[str, object]:
    """Return the compile decision for optimizing a student program.

    Mirrors DSPy's ``Teleprompter.compile(student, trainset, metric)``:
    optimization needs a student, a training set, and a metric.

    Args:
        student: whether a student program is present.
        trainset: whether a training set is present.
        metric: whether a metric is present.

    Returns:
        A dict: ``{"should_compile", "missing", "decision"}``.
    """
    missing: List[str] = []
    if not student:
        missing.append("student")
    if not trainset:
        missing.append("trainset")
    if not metric:
        missing.append("metric")
    if missing:
        decision = f"cannot compile: missing {', '.join(missing)}"
        return {"should_compile": False, "missing": missing, "decision": decision}
    return {"should_compile": True, "missing": [], "decision": "compile the student against the metric"}


# --- S766 deepening: scoring, field & validation-split distillations ------
# Deterministic decision functions grounded in DSPy's metric/field/optimizer
# source: the EM/F1 scoring discipline (metrics.py), the InputField/
# OutputField declaration contract (field.py), and the compile-time
# validation-split decision (teleprompt.py compile(trainset, valset)).


def metric_score(metric, prediction, answers):
    """Compute a DSPy metric score between a prediction and reference answers.

    Mirrors DSPy's ``metrics.py``: text is normalized (Unicode NFD,
    lowercasing, punctuation and article removal, whitespace collapse) and
    ``EM`` returns a boolean exact match while ``F1`` returns token-level
    F1. As in DSPy, the score is the maximum over all provided references.

    Args:
        metric: ``"EM"`` or ``"F1"`` (case-insensitive).
        prediction: the predicted answer string.
        answers: a list of reference answer strings.

    Returns:
        A float score in [0.0, 1.0] (EM is cast to 0.0/1.0).

    Raises:
        ValueError: if the metric is not ``EM`` or ``F1``.
    """
    import re as _re
    import string as _string
    import unicodedata as _unicodedata
    from collections import Counter as _Counter

    def _normalize(s):
        s = _unicodedata.normalize("NFD", str(s))
        def remove_articles(text):
            return _re.sub(r"\b(a|an|the)\b", " ", text)
        def white_space_fix(text):
            return " ".join(text.split())
        def remove_punc(text):
            exclude = set(_string.punctuation)
            return "".join(ch for ch in text if ch not in exclude)
        def lower(text):
            return text.lower()
        return white_space_fix(remove_articles(remove_punc(lower(s))))

    def _em(pred, ref):
        return _normalize(pred) == _normalize(ref)

    def _f1(pred, ref):
        pt = _normalize(pred).split()
        gt = _normalize(ref).split()
        common = _Counter(pt) & _Counter(gt)
        num_same = sum(common.values())
        if num_same == 0:
            return 0.0
        precision = 1.0 * num_same / len(pt)
        recall = 1.0 * num_same / len(gt)
        return (2 * precision * recall) / (precision + recall)

    kind = str(metric).strip().upper()
    if kind not in ("EM", "F1"):
        raise ValueError(f"unknown metric: {metric!r}")
    answers = list(answers)
    if kind == "EM":
        return float(any(_em(prediction, a) for a in answers))
    return max(_f1(prediction, a) for a in answers)


def field_kind(text):
    """Classify a DSPy field declaration and flag deprecated arguments.

    Mirrors DSPy's ``field.py``: fields are ``InputField`` or ``OutputField``
    and carry a ``__dspy_field_type`` marker; the ``prefix``, ``format`` and
    ``parser`` arguments are deprecated and have no effect.

    Args:
        text: the field declaration text.

    Returns:
        A dict: ``{"kind", "deprecated", "reason"}`` where ``kind`` is
        ``"input"``/``"output"``/``"unknown"`` and ``deprecated`` lists the
        deprecated argument names present.
    """
    t = str(text)
    deprecated: List[str] = []
    for arg in ("prefix", "format", "parser"):
        if re.search(r"\b" + arg + r"\b", t):
            deprecated.append(arg)
    lowered = t.lower()
    if "inputfield" in lowered or "__dspy_field_type\"input\"" in t or "input" in lowered and "output" not in lowered:
        kind = "input"
    elif "outputfield" in lowered or "__dspy_field_type\"output\"" in t or "output" in lowered:
        kind = "output"
    else:
        kind = "unknown"
    if deprecated:
        reason = "deprecated field args present: " + ", ".join(deprecated)
    else:
        reason = f"{kind} field declaration" if kind != "unknown" else "field declaration not classified"
    return {"kind": kind, "deprecated": deprecated, "reason": reason}


def validation_split_decision(trainset_size, has_valset, selects_on_validation):
    """Decide whether a validation split is required at compile time.

    Mirrors DSPy's ``Teleprompter.compile(student, trainset, valset)``: a
    validation set is required when the optimizer selects the best program on
    validation performance (model selection / early stopping) and a
    validation set is not already supplied.

    Args:
        trainset_size: number of training examples available.
        has_valset: whether a validation set is already supplied.
        selects_on_validation: whether the optimizer selects on validation
            performance.

    Returns:
        A dict: ``{"needs_valset", "reason"}``.
    """
    if has_valset:
        return {"needs_valset": False,
                "reason": "a validation set is already supplied"}
    if selects_on_validation:
        return {"needs_valset": True,
                "reason": ("optimizer selects on validation performance but no valset is "
                           "supplied; reserve a split before compiling")}
    return {"needs_valset": False,
            "reason": ("optimizer does not select on validation performance; no valset required")}


def em_metric_decision(match: bool) -> Dict[str, object]:
    """Decide the DSPy EM-metric decision.

    Mirrors DSPy's ``EM`` metric: it computes Exact Match between a
    prediction and reference answers, returning True if any reference
    exactly matches after normalization.

    Args:
        match: whether the prediction exactly matches a reference.

    Returns:
        A dict: ``{"em", "reason"}``.
    """
    if match:
        return {"em": True,
                "reason": "prediction exactly matches a reference after normalization"}
    return {"em": False,
            "reason": "prediction does not exactly match any reference"}


def f1_metric_decision(score: float) -> Dict[str, object]:
    """Decide the DSPy F1-metric decision.

    Mirrors DSPy's ``F1`` metric: it computes the maximum token-level
    F1 score against reference answers, in [0.0, 1.0].

    Args:
        score: the token-level F1 score.

    Returns:
        A dict: ``{"f1", "reason"}``.
    """
    if score >= 1.0:
        return {"f1": score,
                "reason": "token-level F1 is perfect; the prediction matches a reference fully"}
    if score <= 0.0:
        return {"f1": score,
                "reason": "token-level F1 is zero; the prediction shares no tokens with references"}
    return {"f1": score,
            "reason": f"token-level F1 is {score!r}; partial token overlap with references"}


def signature_instruction_decision(has_instruction: bool) -> Dict[str, object]:
    """Decide the DSPy signature-instruction decision.

    Mirrors DSPy's Signature: a signature can carry instructions that
    guide how the inputs map to outputs.

    Args:
        has_instruction: whether the signature carries instructions.

    Returns:
        A dict: ``{"instruction", "reason"}``.
    """
    if has_instruction:
        return {"instruction": True,
                "reason": "signature carries instructions; they guide the input-to-output mapping"}
    return {"instruction": False,
            "reason": "signature has no instructions; the mapping relies on field descriptions"}


def input_field_decision(has_desc: bool) -> Dict[str, object]:
    """Decide the DSPy input-field decision.

    Mirrors DSPy's InputField: an input field carries a description
    that tells the model what the input means.

    Args:
        has_desc: whether the input field has a description.

    Returns:
        A dict: ``{"input_desc", "reason"}``.
    """
    if has_desc:
        return {"input_desc": True,
                "reason": "input field has a description; the model knows what the input means"}
    return {"input_desc": False,
            "reason": "input field lacks a description; the model must infer its meaning"}


def output_field_decision(has_desc: bool) -> Dict[str, object]:
    """Decide the DSPy output-field decision.

    Mirrors DSPy's OutputField: an output field carries a description
    that tells the model what to produce.

    Args:
        has_desc: whether the output field has a description.

    Returns:
        A dict: ``{"output_desc", "reason"}``.
    """
    if has_desc:
        return {"output_desc": True,
                "reason": "output field has a description; the model knows what to produce"}
    return {"output_desc": False,
            "reason": "output field lacks a description; the model must infer the output"}


def lm_state_sanitize_decision(sanitize: bool) -> Dict[str, object]:
    """Decide the DSPy LM-state sanitization decision.

    Mirrors DSPy's ``_sanitize_lm_state``: unsafe LM state keys
    (api_base, base_url, model_list) are stripped unless explicitly
    allowed.

    Args:
        sanitize: whether unsafe LM state keys are stripped.

    Returns:
        A dict: ``{"sanitized", "reason"}``.
    """
    if sanitize:
        return {"sanitized": True,
                "reason": "unsafe LM state keys stripped; api_base/base_url/model_list removed"}
    return {"sanitized": False,
            "reason": "LM state kept as-is; unsafe keys are not stripped"}


def adapter_resolve_decision(resolved: bool) -> Dict[str, object]:
    """Decide the DSPy adapter-resolve decision.

    Mirrors DSPy's ``resolve_adapter``: the program's adapter is resolved
    from the signature so the LM output is parsed correctly.

    Args:
        resolved: whether the adapter is resolved.

    Returns:
        A dict: ``{"adapter", "reason"}``.
    """
    if resolved:
        return {"adapter": True,
                "reason": "adapter resolved from the signature; LM output is parsed correctly"}
    return {"adapter": False,
            "reason": "adapter not resolved; LM output parsing is not configured"}


def compile_optimizer_decision(compiled: bool) -> Dict[str, object]:
    """Decide the DSPy compile-optimizer decision.

    Mirrors DSPy's ``compile``: a program is compiled with an optimizer
    that tunes its few-shot examples and prompts against a metric.

    Args:
        compiled: whether the program is compiled with an optimizer.

    Returns:
        A dict: ``{"compiled", "reason"}``.
    """
    if compiled:
        return {"compiled": True,
                "reason": "program compiled with an optimizer; prompts and demos are tuned"}
    return {"compiled": False,
            "reason": "program not compiled; prompts and demos are fixed"}


def predict_caching_decision(cached: bool) -> Dict[str, object]:
    """Decide the DSPy predict-caching decision.

    Mirrors DSPy's Predict: predictions can be cached so repeated
    calls with the same signature and LM state do not re-run the LM.

    Args:
        cached: whether predictions are cached.

    Returns:
        A dict: ``{"cached", "reason"}``.
    """
    if cached:
        return {"cached": True,
                "reason": "predictions cached; repeated calls skip the LM"}
    return {"cached": False,
            "reason": "predictions not cached; every call runs the LM"}


def evaluate_parallel_decision(parallel: bool) -> Dict[str, object]:
    """Decide the DSPy evaluate-parallel decision.

    Mirrors DSPy's ``evaluate``: evaluation supports parallel execution
    over the devset using a metric function.

    Args:
        parallel: whether evaluation runs in parallel.

    Returns:
        A dict: ``{"parallel", "reason"}``.
    """
    if parallel:
        return {"parallel": True,
                "reason": "evaluation runs in parallel; the devset is scored concurrently"}
    return {"parallel": False,
            "reason": "evaluation runs serially; the devset is scored one example at a time"}


def signature_string_decision(string_form: bool) -> Dict[str, object]:
    """Decide the DSPy signature-string decision.

    Mirrors DSPy's Signature: a signature can be created from a string
    (``Signature(\"input -> output\")``) as well as by subclassing.

    Args:
        string_form: whether the signature uses the string form.

    Returns:
        A dict: ``{"string_form", "reason"}``.
    """
    if string_form:
        return {"string_form": True,
                "reason": "signature uses the string form; it is created from a signature string"}
    return {"string_form": False,
            "reason": "signature is not in string form; it is subclassed"}


def demo_decision(has_demos: bool) -> Dict[str, object]:
    """Decide the DSPy demo decision.

    Mirrors DSPy's Predict: a program carries demos (few-shot examples)
    that guide the LM's output format and quality.

    Args:
        has_demos: whether the program carries demos.

    Returns:
        A dict: ``{"demos", "reason"}``.
    """
    if has_demos:
        return {"demos": True,
                "reason": "program carries demos; they guide the LM's output"}
    return {"demos": False,
            "reason": "program carries no demos; the LM has no few-shot guidance"}


def teleprompt_decision(teleprompted: bool) -> Dict[str, object]:
    """Decide the DSPy teleprompt decision.

    Mirrors DSPy's teleprompters: a teleprompter (optimizer) compiles
    a program by tuning its prompts and demos against a metric.

    Args:
        teleprompted: whether a teleprompter compiles the program.

    Returns:
        A dict: ``{"teleprompted", "reason"}``.
    """
    if teleprompted:
        return {"teleprompted": True,
                "reason": "teleprompter used; prompts and demos are tuned against a metric"}
    return {"teleprompted": False,
            "reason": "no teleprompter; prompts and demos are not tuned"}


def field_kind_decision(kind: str) -> Dict[str, object]:
    """Decide the field_kind_decision decision.

Mirrors DSPy's fields: an InputField or OutputField declares a
signature field.

    Args:
        kind: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "input": "InputField declares an input field",
        "output": "OutputField declares an output field",
    }
    key = kind.strip().lower()
    return {"kind": key,
            "reason": choices.get(key, "unrecognised field kind; no field declared")}



def metric_function_decision(metric: str) -> Dict[str, object]:
    """Decide the metric_function_decision decision.

Mirrors DSPy's metrics: EM, F1, HotPotF1 and precision are provided.

    Args:
        metric: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "em": "EM exact-match metric",
        "f1": "F1 metric",
        "hotpot_f1": "HotPotF1 metric",
        "precision": "precision metric",
    }
    key = metric.strip().lower()
    return {"metric": key,
            "reason": choices.get(key, "unrecognised metric; no built-in matched")}



def type_compat_decision(compatible: bool) -> Dict[str, object]:
    """Decide the type_compat_decision decision.

Mirrors DSPy's Predict: ``_check_type`` validates a value against the
annotated type.

    Args:
        compatible: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if compatible:
        return {"compatible": True,
                "reason": "_check_type validates the value against the annotated type"}
    return {"compatible": False,
            "reason": "value incompatible with the annotated type"}



def signature_ensure_decision(ensured: bool) -> Dict[str, object]:
    """Decide the signature_ensure_decision decision.

Mirrors DSPy's signatures: ``ensure_signature`` validates a signature
or builds one from a string.

    Args:
        ensured: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if ensured:
        return {"ensured": True,
                "reason": "ensure_signature validates or builds the signature"}
    return {"ensured": False,
            "reason": "signature not ensured; may be invalid"}



def signature_build_decision(built: bool) -> Dict[str, object]:
    """Decide the signature_build_decision decision.

Mirrors DSPy's signatures: ``make_signature`` builds a Signature from
fields.

    Args:
        built: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if built:
        return {"built": True,
                "reason": "make_signature builds a Signature from fields"}
    return {"built": False,
            "reason": "signature not built from fields"}



def prefix_inference_decision(inferred: bool) -> Dict[str, object]:
    """Decide the prefix_inference_decision decision.

Mirrors DSPy's signatures: ``infer_prefix`` infers a field's prompt
prefix.

    Args:
        inferred: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if inferred:
        return {"inferred": True,
                "reason": "infer_prefix infers the field prompt prefix"}
    return {"inferred": False,
            "reason": "prefix not inferred; explicit prefix required"}



@dataclass(frozen=True)
class DSPyReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_dspy_code(text: str) -> DSPyReview:
    """Produce a deterministic review of a DSPy concern."""
    return DSPyReview(
        area=classify_pattern_area(text),
        anti_patterns=tuple(detect_anti_pattern(text)),
        idiom=select_idiom(classify_pattern_area(text)),
    )


def format_review(review: DSPyReview) -> str:
    """Render a DSPy review as a human-readable string."""
    lines = [
        "DSPy Review",
        f"  area: {review.area}",
        f"  idiom: {review.idiom}",
    ]
    if review.anti_patterns:
        lines.append(f"  anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("  anti-patterns: none")
    return "\n".join(lines)
