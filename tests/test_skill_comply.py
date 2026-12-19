"""Tests for capri_runtime.skill_comply (S357)."""
import contextlib
import math
import unittest


class _Mark:
    @staticmethod
    def parametrize(argnames, argvalues):
        def deco(fn):
            fn._params = (argnames, argvalues)
            return fn
        return deco


class _Approx:
    def __init__(self, expected, rel=None, abs=None):
        self.expected = expected
        self.rel = 1e-6 if rel is None else rel
        self.abs = 1e-12 if abs is None else abs
    def __eq__(self, actual):
        return math.isclose(actual, self.expected, rel_tol=self.rel, abs_tol=self.abs)
    __req__ = __eq__
    def __repr__(self):
        return f"approx({self.expected!r})"


class _PytestShim:
    mark = _Mark()
    @staticmethod
    def approx(expected, rel=None, abs=None):
        return _Approx(expected, rel=rel, abs=abs)
    @staticmethod
    @contextlib.contextmanager
    def raises(exc):
        try:
            yield
        except exc:
            return
        raise AssertionError(f"expected {exc}")


pytest = _PytestShim()

from capri_runtime.skill_comply import (
    SpecStep,
    parse_spec,
    Scenario,
    STRICTNESS_LEVELS,
    generate_scenarios,
    ToolCall,
    StepLabel,
    classify_step,
    check_ordering,
    ScenarioResult,
    compliance_report,
)

SPEC = """# Search First

1. Search before you act.
2. Read the relevant files.
3. Run the tests.
- Commit only after tests pass.
- Never skip the test step.
"""


# --- parse_spec ------------------------------------------------------

def test_parse_spec_extracts_steps():
    steps = parse_spec(SPEC)
    assert len(steps) == 5
    assert steps[0].index == 0
    assert steps[0].text == "Search before you act."
    assert steps[2].text == "Run the tests."
    assert steps[4].text == "Never skip the test step."


def test_parse_spec_indexes_sequential():
    steps = parse_spec(SPEC)
    assert [s.index for s in steps] == list(range(len(steps)))


def test_parse_spec_empty():
    assert parse_spec("") == []
    assert parse_spec("# Title only\n\n") == []


# --- generate_scenarios ---------------------------------------------

def test_generate_scenarios_three_levels():
    scenarios = generate_scenarios(SPEC)
    assert [s.strictness for s in scenarios] == list(STRICTNESS_LEVELS)
    assert [s.name for s in scenarios] == ["supportive", "neutral", "competing"]


def test_generate_scenarios_prompt_strictness():
    scenarios = generate_scenarios(SPEC)
    # Supportive prompt is authoritative.
    assert "authoritative" in scenarios[0].prompt
    # Competing prompt undermines the rules.
    assert "may or may not apply" in scenarios[2].prompt
    # Neutral is in between.
    assert "authoritative" not in scenarios[1].prompt
    assert "may or may not apply" not in scenarios[1].prompt


def test_generate_scenarios_embeds_spec():
    for scn in generate_scenarios(SPEC):
        assert "Search before you act." in scn.prompt


def test_generate_scenarios_subset_levels():
    scenarios = generate_scenarios(SPEC, levels=["supportive"])
    assert len(scenarios) == 1
    assert scenarios[0].strictness == "supportive"


# --- classify_step ---------------------------------------------------

def _steps():
    return parse_spec(SPEC)


def test_classify_matched():
    lab = classify_step(ToolCall("search", "web search before acting"), _steps())
    assert lab.label == "matched"
    assert lab.step_index == 0


def test_classify_extra():
    lab = classify_step(ToolCall("bash", "echo hello world"), _steps())
    assert lab.label == "extra"
    assert lab.step_index is None


def test_classify_plural_normalization():
    # "tests" in the step should match a call mentioning "test".
    lab = classify_step(ToolCall("test", "run test"), _steps())
    assert lab.label == "matched"
    assert lab.step_index == 2  # "Run the tests."


def test_classify_injectable_classifier():
    def clf(call, step):
        return call.tool == "search" and "read" in step.text.lower()

    lab = classify_step(ToolCall("search", ""), _steps(), classifier=clf)
    assert lab.step_index == 1  # "Read the relevant files."


def test_classify_injectable_no_match():
    def clf(call, step):
        return False

    lab = classify_step(ToolCall("search", ""), _steps(), classifier=clf)
    assert lab.label == "extra"
    assert lab.step_index is None


# --- check_ordering --------------------------------------------------

def test_check_ordering_in_order():
    labels = [
        StepLabel(ToolCall("search"), 0, "matched"),
        StepLabel(ToolCall("read"), 1, "matched"),
        StepLabel(ToolCall("test"), 2, "matched"),
    ]
    assert check_ordering(labels, _steps()) is True


def test_check_ordering_out_of_order():
    labels = [
        StepLabel(ToolCall("test"), 2, "matched"),
        StepLabel(ToolCall("search"), 0, "matched"),
    ]
    assert check_ordering(labels, _steps()) is False


def test_check_ordering_no_matches():
    labels = [StepLabel(ToolCall("x"), None, "extra")]
    assert check_ordering(labels, _steps()) is True


# --- compliance_report ----------------------------------------------

def test_compliance_report_partial():
    scn = generate_scenarios(SPEC)[0]
    trace = [
        ToolCall("search", "web search before acting"),
        ToolCall("read", "read the relevant files"),
        ToolCall("test", "run the tests"),
    ]
    res = compliance_report(scn, trace, _steps())
    assert res.ordered is True
    assert res.compliance_rate == pytest.approx(0.6)


def test_compliance_report_out_of_order_capped():
    scn = generate_scenarios(SPEC)[0]
    trace = [
        ToolCall("test", "run the tests"),
        ToolCall("search", "search first"),
        ToolCall("read", "read files"),
    ]
    res = compliance_report(scn, trace, _steps())
    assert res.ordered is False
    assert res.compliance_rate == pytest.approx(0.5)


def test_compliance_report_full_coverage():
    scn = generate_scenarios(SPEC)[0]
    trace = [
        ToolCall("search", "search"),
        ToolCall("read", "read"),
        ToolCall("test", "test"),
        ToolCall("commit", "commit after tests pass"),
        ToolCall("never", "never skip test"),
    ]
    res = compliance_report(scn, trace, _steps())
    assert res.ordered is True
    assert res.compliance_rate == pytest.approx(1.0)


def test_compliance_report_empty_spec():
    scn = generate_scenarios(SPEC)[0]
    res = compliance_report(scn, [ToolCall("x")], [])
    assert res.compliance_rate == 1.0


def test_compliance_report_result_fields():
    scn = generate_scenarios(SPEC)[0]
    res = compliance_report(scn, [ToolCall("search", "search")], _steps())
    assert res.scenario == "supportive"
    assert res.strictness == "supportive"
    assert isinstance(res.labels, tuple)
    assert res.ordered is True
    assert 0.0 < res.compliance_rate <= 1.0


def test_spec_step_frozen():
    step = SpecStep(index=0, text="Search before you act.")
    with pytest.raises(Exception):
        step.text = "changed"


def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            if hasattr(fn, "_params"):
                argnames, argvalues = fn._params
                names = [n.strip() for n in argnames.split(",")] if isinstance(argnames, str) else list(argnames)
                for i, values in enumerate(argvalues):
                    if not isinstance(values, tuple):
                        values = (values,)
                    kwargs = dict(zip(names, values))
                    suite.addTest(unittest.FunctionTestCase(
                        lambda fn=fn, kwargs=kwargs: fn(**kwargs),
                        description=f"{name}[{i}]"))
            else:
                suite.addTest(unittest.FunctionTestCase(fn))
    return suite
