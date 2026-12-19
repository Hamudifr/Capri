"""Tests for skill_comply_patterns."""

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

from capri_runtime import skill_comply_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SPEC, m.AREA_SCENARIOS, m.AREA_SCORES,
        m.AREA_TRACES, m.AREA_INDEPENDENCE, m.AREA_PROMOTION,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SPEC", "AREA_SCENARIOS", "AREA_SCORES",
        "AREA_TRACES", "AREA_INDEPENDENCE", "AREA_PROMOTION",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Spec sequence generates the expected behavioral sequence for the skill or rule.') == m.AREA_SPEC
    assert m.classify_pattern_area('Scenario prompts issue prompts at each strictness level during measurement.') == m.AREA_SCENARIOS
    assert m.classify_pattern_area('Compliance scores record the measured score for each measured run.') == m.AREA_SCORES
    assert m.classify_pattern_area('Tool traces capture tool-call timelines with LLM classification labels.') == m.AREA_TRACES
    assert m.classify_pattern_area('Prompt independence measures compliance even when the prompt omits support.') == m.AREA_INDEPENDENCE
    assert m.classify_pattern_area('Hook promotion recommends hooks for steps with weak adherence.') == m.AREA_PROMOTION


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SPEC) == m.IDIOMS[m.AREA_SPEC]
    assert m.select_idiom(m.AREA_SCENARIOS) == m.IDIOMS[m.AREA_SCENARIOS]
    assert m.select_idiom(m.AREA_SCORES) == m.IDIOMS[m.AREA_SCORES]
    assert m.select_idiom(m.AREA_TRACES) == m.IDIOMS[m.AREA_TRACES]
    assert m.select_idiom(m.AREA_INDEPENDENCE) == m.IDIOMS[m.AREA_INDEPENDENCE]
    assert m.select_idiom(m.AREA_PROMOTION) == m.IDIOMS[m.AREA_PROMOTION]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('compliance measured without an auto-generated expected behavioral sequence', ['no_spec'])),
        (('compliance tested at only one strictness level', ['single_scenario'])),
        (('compliance run without reporting a score per scenario', ['score_omitted'])),
        (('tool trace captured without LLM classification labels', ['trace_missing'])),
        (('compliance assumed only when the prompt explicitly supports the rule', ['prompt_dependent'])),
        (('low-compliance step with no hook promotion recommendation', ['promotion_missed'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Generate the expected behavioral sequence as a spec before running any scenario; Run scenario prompts at each strictness level to test compliance; Record the compliance score for every scenario separately; Capture tool-call timelines and label each step with an LLM classification; Measure whether the rule is followed even when the prompt omits support; Suggest hook promotion for steps whose compliance score is low') == []


def test_review_is_frozen_dataclass():
    review = m.review_skill_comply_code('Generate the expected behavioral sequence as a spec before running any scenario; Run scenario prompts at each strictness level to test compliance; Record the compliance score for every scenario separately; Capture tool-call timelines and label each step with an LLM classification; Measure whether the rule is followed even when the prompt omits support; Suggest hook promotion for steps whose compliance score is low')
    assert review.area == m.classify_pattern_area('Generate the expected behavioral sequence as a spec before running any scenario; Run scenario prompts at each strictness level to test compliance; Record the compliance score for every scenario separately; Capture tool-call timelines and label each step with an LLM classification; Measure whether the rule is followed even when the prompt omits support; Suggest hook promotion for steps whose compliance score is low')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_skill_comply_code('Generate the expected behavioral sequence as a spec before running any scenario; Run scenario prompts at each strictness level to test compliance; Record the compliance score for every scenario separately; Capture tool-call timelines and label each step with an LLM classification; Measure whether the rule is followed even when the prompt omits support; Suggest hook promotion for steps whose compliance score is low')
    out = m.format_review(review)
    assert "# Skill Comply Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['compliance measured without an auto-generated expected behavioral sequence', 'compliance tested at only one strictness level', 'compliance run without reporting a score per scenario', 'tool trace captured without LLM classification labels', 'compliance assumed only when the prompt explicitly supports the rule', 'low-compliance step with no hook promotion recommendation'])
    review = m.review_skill_comply_code(code)
    assert set(review.anti_patterns) == {'no_spec', 'single_scenario', 'prompt_dependent', 'score_omitted', 'trace_missing', 'promotion_missed'}


def test_skill_comply_patterns_spec_sequence_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_spec_sequence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_spec_sequence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_comply_patterns_scenario_prompts_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_scenario_prompts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_scenario_prompts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_comply_patterns_compliance_scores_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_compliance_scores_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_compliance_scores_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_comply_patterns_tool_traces_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_tool_traces_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_tool_traces_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_comply_patterns_prompt_independence_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_prompt_independence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_prompt_independence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_comply_patterns_hook_promotion_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_hook_promotion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_hook_promotion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_comply_patterns_anti_no_spec_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_anti_no_spec_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_anti_no_spec_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_comply_patterns_anti_single_scenario_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_anti_single_scenario_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_anti_single_scenario_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_comply_patterns_anti_score_omitted_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_anti_score_omitted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_anti_score_omitted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_comply_patterns_anti_trace_missing_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_anti_trace_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_anti_trace_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_comply_patterns_anti_prompt_dependent_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_anti_prompt_dependent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_anti_prompt_dependent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_comply_patterns_anti_promotion_missed_decision():
    import capri_runtime.skill_comply_patterns as m
    r1 = m.skill_comply_patterns_anti_promotion_missed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_comply_patterns_anti_promotion_missed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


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
