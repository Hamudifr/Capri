"""Tests for recursive_decision_ledger_patterns."""

import contextlib
import unittest


class _Mark:
    @staticmethod
    def parametrize(argnames, argvalues):
        def deco(fn):
            fn._params = (argnames, argvalues)
            return fn
        return deco


class _PytestShim:
    mark = _Mark()

    @staticmethod
    @contextlib.contextmanager
    def raises(exc):
        try:
            yield
        except exc:
            return
        raise AssertionError(f"expected {exc}")


pytest = _PytestShim()  # harness shim only: CI runs unittest, no pytest; assertions unchanged

from capri_runtime import recursive_decision_ledger_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_LEDGER, m.AREA_ROLLOUT, m.AREA_MARKS,
        m.AREA_COHERENCE, m.AREA_PROMOTION, m.AREA_SUMMARY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_LEDGER", "AREA_ROLLOUT", "AREA_MARKS",
        "AREA_COHERENCE", "AREA_PROMOTION", "AREA_SUMMARY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Ledger contract keeps an append-only decision ledger of rollouts.') == m.AREA_LEDGER
    assert m.classify_pattern_area('Rollout loop runs a bounded search over rollout steps.') == m.AREA_ROLLOUT
    assert m.classify_pattern_area('Decision marks record candidate marks of accept, watch, and reject.') == m.AREA_MARKS
    assert m.classify_pattern_area('Coherence marks compare ensemble match results to the prior winner.') == m.AREA_COHERENCE
    assert m.classify_pattern_area('Promotion gates apply promotion rules before live promotion.') == m.AREA_PROMOTION
    assert m.classify_pattern_area('Summary shape leads with the decision summary and the next gate.') == m.AREA_SUMMARY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_LEDGER) == m.IDIOMS[m.AREA_LEDGER]
    assert m.select_idiom(m.AREA_ROLLOUT) == m.IDIOMS[m.AREA_ROLLOUT]
    assert m.select_idiom(m.AREA_MARKS) == m.IDIOMS[m.AREA_MARKS]
    assert m.select_idiom(m.AREA_COHERENCE) == m.IDIOMS[m.AREA_COHERENCE]
    assert m.select_idiom(m.AREA_PROMOTION) == m.IDIOMS[m.AREA_PROMOTION]
    assert m.select_idiom(m.AREA_SUMMARY) == m.IDIOMS[m.AREA_SUMMARY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('rollouts executed without an append-only decision ledger', ['no_ledger'])),
        (('recursive loop claimed to prove certainty or auto-approve', ['certainty_claim'])),
        (('candidates promoted without decision marks recorded', ['unmarked_candidates'])),
        (('prior winner kept without replay or freshness checks', ['stale_prior'])),
        (('live action auto-promoted by recursive confidence alone', ['live_auto_promote'])),
        (('summary leading with drama instead of the decision and next gate', ['drama_summary'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Keep an append-only ledger with rollout ids prior winners and fresh information; Run the bounded rollout loop and append artifacts before summarizing; Mark every candidate accept watch reject decay or needs replay; Record coherence marks comparing ensemble and recursive results to the prior winner; Default to paper or dry run and promote only when gates and approval pass; Lead the summary with the decision and the next gate') == []


def test_review_is_frozen_dataclass():
    review = m.review_recursive_decision_ledger_code('Keep an append-only ledger with rollout ids prior winners and fresh information; Run the bounded rollout loop and append artifacts before summarizing; Mark every candidate accept watch reject decay or needs replay; Record coherence marks comparing ensemble and recursive results to the prior winner; Default to paper or dry run and promote only when gates and approval pass; Lead the summary with the decision and the next gate')
    assert review.area == m.classify_pattern_area('Keep an append-only ledger with rollout ids prior winners and fresh information; Run the bounded rollout loop and append artifacts before summarizing; Mark every candidate accept watch reject decay or needs replay; Record coherence marks comparing ensemble and recursive results to the prior winner; Default to paper or dry run and promote only when gates and approval pass; Lead the summary with the decision and the next gate')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_recursive_decision_ledger_code('Keep an append-only ledger with rollout ids prior winners and fresh information; Run the bounded rollout loop and append artifacts before summarizing; Mark every candidate accept watch reject decay or needs replay; Record coherence marks comparing ensemble and recursive results to the prior winner; Default to paper or dry run and promote only when gates and approval pass; Lead the summary with the decision and the next gate')
    out = m.format_review(review)
    assert "# Recursive Decision Ledger Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['rollouts executed without an append-only decision ledger', 'recursive loop claimed to prove certainty or auto-approve', 'candidates promoted without decision marks recorded', 'prior winner kept without replay or freshness checks', 'live action auto-promoted by recursive confidence alone', 'summary leading with drama instead of the decision and next gate'])
    review = m.review_recursive_decision_ledger_code(code)
    assert set(review.anti_patterns) == {'unmarked_candidates', 'certainty_claim', 'drama_summary', 'live_auto_promote', 'no_ledger', 'stale_prior'}


def test_recursive_decision_ledger_patterns_ledger_contract_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_ledger_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_ledger_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recursive_decision_ledger_patterns_rollout_loop_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_rollout_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_rollout_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recursive_decision_ledger_patterns_decision_marks_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_decision_marks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_decision_marks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recursive_decision_ledger_patterns_coherence_marks_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_coherence_marks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_coherence_marks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recursive_decision_ledger_patterns_promotion_gates_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_promotion_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_promotion_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recursive_decision_ledger_patterns_summary_shape_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_summary_shape_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_summary_shape_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recursive_decision_ledger_patterns_anti_no_ledger_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_anti_no_ledger_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_anti_no_ledger_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recursive_decision_ledger_patterns_anti_certainty_claim_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_anti_certainty_claim_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_anti_certainty_claim_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recursive_decision_ledger_patterns_anti_unmarked_candidates_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_anti_unmarked_candidates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_anti_unmarked_candidates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recursive_decision_ledger_patterns_anti_stale_prior_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_anti_stale_prior_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_anti_stale_prior_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recursive_decision_ledger_patterns_anti_live_auto_promote_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_anti_live_auto_promote_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_anti_live_auto_promote_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_recursive_decision_ledger_patterns_anti_drama_summary_decision():
    import capri_runtime.recursive_decision_ledger_patterns as m
    r1 = m.recursive_decision_ledger_patterns_anti_drama_summary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recursive_decision_ledger_patterns_anti_drama_summary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            if hasattr(fn, "_params"):
                argnames, argvalues = fn._params
                names = [a.strip() for a in argnames.split(",")] if isinstance(argnames, str) else list(argnames)
                for i, values in enumerate(argvalues):
                    kwargs = dict(zip(names, values if isinstance(values, tuple) else (values,)))
                    suite.addTest(unittest.FunctionTestCase(
                        lambda fn=fn, kwargs=kwargs: fn(**kwargs),
                        description=f"{name}[{i}]"))
            else:
                suite.addTest(unittest.FunctionTestCase(fn))
    return suite
