"""Tests for change_impact_patterns.

Arena blob 8c3da492; test-harness shim only (CI runs unittest, no pytest):
assertions unchanged, parametrize expanded by load_tests.
"""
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


pytest = _PytestShim()

from capri_runtime import change_impact_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_CODE, m.AREA_DATA, m.AREA_INTERFACE,
        m.AREA_ROUTING, m.AREA_DIFF, m.AREA_RISK,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_CODE", "AREA_DATA", "AREA_INTERFACE",
        "AREA_ROUTING", "AREA_DIFF", "AREA_RISK",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('prove call paths from real imports before a change') == m.AREA_CODE
    assert m.classify_pattern_area('map schema, migration, and serialization impact') == m.AREA_DATA
    assert m.classify_pattern_area('identify every consumer and provider of the interface') == m.AREA_INTERFACE
    assert m.classify_pattern_area('route durable decisions to the adr and contract set') == m.AREA_ROUTING
    assert m.classify_pattern_area('compare the actual diff against the planned impact') == m.AREA_DIFF
    assert m.classify_pattern_area('report scope drift and remaining risk after implementation') == m.AREA_RISK


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_CODE) == m.IDIOMS[m.AREA_CODE]
    assert m.select_idiom(m.AREA_DATA) == m.IDIOMS[m.AREA_DATA]
    assert m.select_idiom(m.AREA_INTERFACE) == m.IDIOMS[m.AREA_INTERFACE]
    assert m.select_idiom(m.AREA_ROUTING) == m.IDIOMS[m.AREA_ROUTING]
    assert m.select_idiom(m.AREA_DIFF) == m.IDIOMS[m.AREA_DIFF]
    assert m.select_idiom(m.AREA_RISK) == m.IDIOMS[m.AREA_RISK]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('call relationships guessed from directory names', ['guess_dependencies'])),
        (('the impact report becomes a drifting requirements document', ['impact_report_drift'])),
        (('a high-risk change delivered without rollback steps', ['high_risk_no_rollback'])),
        (('consumers declared unverified after implementation', ['unverified_consumers'])),
        (('scope drift between planned and actual diff ignored', ['scope_drift_ignored'])),
        (('destructive actions taken without explicit approval', ['destructive_without_approval'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The impact analysis proves call paths from real imports, maps data and interfaces, and reconciles the actual diff with the plan.') == []


def test_review_is_frozen_dataclass():
    review = m.review_change_impact_code('The impact analysis proves call paths from real imports, maps data and interfaces, and reconciles the actual diff with the plan.')
    assert review.area == m.classify_pattern_area('The impact analysis proves call paths from real imports, maps data and interfaces, and reconciles the actual diff with the plan.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_change_impact_code('The impact analysis proves call paths from real imports, maps data and interfaces, and reconciles the actual diff with the plan.')
    out = m.format_review(review)
    assert "# Change Impact Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['call relationships guessed from directory names', 'the impact report becomes a drifting requirements document', 'a high-risk change delivered without rollback steps', 'consumers declared unverified after implementation', 'scope drift between planned and actual diff ignored', 'destructive actions taken without explicit approval'])
    review = m.review_change_impact_code(code)
    assert set(review.anti_patterns) == {'guess_dependencies', 'unverified_consumers', 'high_risk_no_rollback', 'impact_report_drift', 'scope_drift_ignored', 'destructive_without_approval'}


def test_change_impact_patterns_code_paths_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_code_paths_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_code_paths_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_change_impact_patterns_data_schema_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_data_schema_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_data_schema_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_change_impact_patterns_interfaces_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_interfaces_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_interfaces_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_change_impact_patterns_routing_rules_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_routing_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_routing_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_change_impact_patterns_diff_alignment_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_diff_alignment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_diff_alignment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_change_impact_patterns_risk_report_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_risk_report_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_risk_report_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_change_impact_patterns_anti_guess_dependencies_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_anti_guess_dependencies_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_anti_guess_dependencies_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_change_impact_patterns_anti_impact_report_drift_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_anti_impact_report_drift_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_anti_impact_report_drift_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_change_impact_patterns_anti_high_risk_no_rollback_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_anti_high_risk_no_rollback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_anti_high_risk_no_rollback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_change_impact_patterns_anti_unverified_consumers_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_anti_unverified_consumers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_anti_unverified_consumers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_change_impact_patterns_anti_scope_drift_ignored_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_anti_scope_drift_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_anti_scope_drift_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_change_impact_patterns_anti_destructive_without_approval_decision():
    import capri_runtime.change_impact_patterns as m
    r1 = m.change_impact_patterns_anti_destructive_without_approval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.change_impact_patterns_anti_destructive_without_approval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            if hasattr(fn, "_params"):
                argnames, argvalues = fn._params
                names = list(argnames)
                for i, values in enumerate(argvalues):
                    kwargs = dict(zip(names, values))
                    suite.addTest(unittest.FunctionTestCase(
                        lambda fn=fn, kwargs=kwargs: fn(**kwargs),
                        description=f"{name}[{i}]"))
            else:
                suite.addTest(unittest.FunctionTestCase(fn))
    return suite
