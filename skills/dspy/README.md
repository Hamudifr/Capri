# DSPy Source Preservation (S762)

Verbatim preservation of stanfordnlp/dspy (MIT) for the **S762 DSPy pattern
deep dive**. Source cloned shallow from `https://github.com/stanfordnlp/dspy`.

**Upstream:** DSPy (Declarative Self-improving Python) — the framework for
*programming—rather than prompting—language models*. The reusable substance is
**declarative LLM programming + optimization**: signatures declare the
input/output interface, predictors are composable modules, teleprompters
optimize a student program against a metric, and evaluate closes the loop.

## Files

| File | Upstream source | What it shows |
|------|-----------------|---------------|
| `signature.py` | `dspy/signatures/signature.py` | `Signature`: the input/output interface contract; subclass or `Signature("a, b -> c")`; `_default_instructions` derives instructions from fields. |
| `field.py` | `dspy/signatures/field.py` | `InputField`/`OutputField`: the field type + `desc`/constraints contract; how pydantic constraints translate to human-readable descriptions. |
| `predict.py` | `dspy/predict/predict.py` | `Predict`: the basic Module+Parameter that maps inputs to outputs via a signature; `reset()`, `dump_state()`, demos/traces/train. |
| `evaluate.py` | `dspy/evaluate/evaluate.py` | `Evaluate`: runs a program over a devset with a metric, producing an `EvaluationResult` (score + per-example results). |
| `metrics.py` | `dspy/evaluate/metrics.py` | Metric functions: `EM`, `F1`, `HotPotF1` (normalization + token-level scoring). |
| `teleprompt.py` | `dspy/teleprompt/teleprompt.py` | `Teleprompter`: the optimizer base — `compile(student, trainset, ...)` optimizes a student program against a metric. |
| `README-UPSTREAM.md` | `README.md` | Framework overview and the research lineage (DSPy, GEPA, Bootstrap, DSP). |

## Not reproduced

The LM client layer, the full teleprompter set (Bootstrap, MIPRO, GEPA, etc.
are in `teleprompt/`), the adapters, and the retrievers. The deterministic
declarative-programming disciplines above are what S762 adapts; the engine is
not reproduced.

## License

MIT. Preserved for reference; not redistributed as a running system.
