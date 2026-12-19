"""Tests for workspace_surface_audit_patterns."""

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

from capri_runtime import workspace_surface_audit_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_INVENTORY, m.AREA_BENCHMARK, m.AREA_GAPS,
        m.AREA_RECOMMEND, m.AREA_OUTPUT, m.AREA_RULES,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_INVENTORY", "AREA_BENCHMARK", "AREA_GAPS",
        "AREA_RECOMMEND", "AREA_OUTPUT", "AREA_RULES",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Surface inventory inventories harness targets, plugins, MCP, LSP, and env services.') == m.AREA_INVENTORY
    assert m.classify_pattern_area('Surface benchmark compares the workspace against official and installed surfaces.') == m.AREA_BENCHMARK
    assert m.classify_pattern_area('Gap analysis classifies each gap as parity, primitive-only, or missing workflow.') == m.AREA_GAPS
    assert m.classify_pattern_area('ECC recommendation matches the ECC-native shape to each gap type.') == m.AREA_RECOMMEND
    assert m.classify_pattern_area('Output format returns the five audit sections with prioritized next moves.') == m.AREA_OUTPUT
    assert m.classify_pattern_area('Recommendation rules favor the highest-value ideas and wrappers over new subsystems.') == m.AREA_RULES


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_INVENTORY) == m.IDIOMS[m.AREA_INVENTORY]
    assert m.select_idiom(m.AREA_BENCHMARK) == m.IDIOMS[m.AREA_BENCHMARK]
    assert m.select_idiom(m.AREA_GAPS) == m.IDIOMS[m.AREA_GAPS]
    assert m.select_idiom(m.AREA_RECOMMEND) == m.IDIOMS[m.AREA_RECOMMEND]
    assert m.select_idiom(m.AREA_OUTPUT) == m.IDIOMS[m.AREA_OUTPUT]
    assert m.select_idiom(m.AREA_RULES) == m.IDIOMS[m.AREA_RULES]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('audit run without inventorying the harness targets and tools', ['inventory_missing'])),
        (('benchmark that lists surface names without answering what they do', ['name_only_benchmark'])),
        (('gaps listed without a parity, primitive, or missing classification', ['gap_unclassified'])),
        (('recommendation that ignores the preferred ECC shape for the gap', ['wrong_shape'])),
        (('audit report with no prioritized top next moves', ['unordered_output'])),
        (('company-specific connector recommended without availability', ['invented_connector'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Inventory every surface: harness targets, plugins, MCP, LSP, and env services; Benchmark the workspace against official and installed surfaces; Classify each gap as parity, primitive-only, or missing workflow; Recommend the ECC-native shape for each gap type; Return the five audit sections with the top next moves ordered by impact; Recommend at most a couple of highest-value ideas per category') == []


def test_review_is_frozen_dataclass():
    review = m.review_workspace_surface_audit_code('Inventory every surface: harness targets, plugins, MCP, LSP, and env services; Benchmark the workspace against official and installed surfaces; Classify each gap as parity, primitive-only, or missing workflow; Recommend the ECC-native shape for each gap type; Return the five audit sections with the top next moves ordered by impact; Recommend at most a couple of highest-value ideas per category')
    assert review.area == m.classify_pattern_area('Inventory every surface: harness targets, plugins, MCP, LSP, and env services; Benchmark the workspace against official and installed surfaces; Classify each gap as parity, primitive-only, or missing workflow; Recommend the ECC-native shape for each gap type; Return the five audit sections with the top next moves ordered by impact; Recommend at most a couple of highest-value ideas per category')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_workspace_surface_audit_code('Inventory every surface: harness targets, plugins, MCP, LSP, and env services; Benchmark the workspace against official and installed surfaces; Classify each gap as parity, primitive-only, or missing workflow; Recommend the ECC-native shape for each gap type; Return the five audit sections with the top next moves ordered by impact; Recommend at most a couple of highest-value ideas per category')
    out = m.format_review(review)
    assert "# Workspace Surface Audit Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['audit run without inventorying the harness targets and tools', 'benchmark that lists surface names without answering what they do', 'gaps listed without a parity, primitive, or missing classification', 'recommendation that ignores the preferred ECC shape for the gap', 'audit report with no prioritized top next moves', 'company-specific connector recommended without availability'])
    review = m.review_workspace_surface_audit_code(code)
    assert set(review.anti_patterns) == {'wrong_shape', 'unordered_output', 'inventory_missing', 'gap_unclassified', 'name_only_benchmark', 'invented_connector'}


def test_workspace_surface_audit_patterns_surface_inventory_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_surface_inventory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_surface_inventory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workspace_surface_audit_patterns_surface_benchmark_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_surface_benchmark_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_surface_benchmark_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workspace_surface_audit_patterns_gap_analysis_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_gap_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_gap_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workspace_surface_audit_patterns_ecc_recommendation_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_ecc_recommendation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_ecc_recommendation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workspace_surface_audit_patterns_output_format_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_output_format_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_output_format_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workspace_surface_audit_patterns_recommendation_rules_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_recommendation_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_recommendation_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workspace_surface_audit_patterns_anti_inventory_missing_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_anti_inventory_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_anti_inventory_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workspace_surface_audit_patterns_anti_name_only_benchmark_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_anti_name_only_benchmark_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_anti_name_only_benchmark_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workspace_surface_audit_patterns_anti_gap_unclassified_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_anti_gap_unclassified_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_anti_gap_unclassified_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workspace_surface_audit_patterns_anti_wrong_shape_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_anti_wrong_shape_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_anti_wrong_shape_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workspace_surface_audit_patterns_anti_unordered_output_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_anti_unordered_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_anti_unordered_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workspace_surface_audit_patterns_anti_invented_connector_decision():
    import capri_runtime.workspace_surface_audit_patterns as m
    r1 = m.workspace_surface_audit_patterns_anti_invented_connector_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workspace_surface_audit_patterns_anti_invented_connector_decision(False)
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
