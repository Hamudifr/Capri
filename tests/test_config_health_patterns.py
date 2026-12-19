"""Tests for config_health_patterns.

Arena blob 81b57b30; test-harness shim only (CI runs unittest, no pytest):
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

from capri_runtime import config_health_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_HOOKS, m.AREA_RULES, m.AREA_STALENESS,
        m.AREA_PATHS, m.AREA_AUDIT, m.AREA_DRIFT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_HOOKS", "AREA_RULES", "AREA_STALENESS",
        "AREA_PATHS", "AREA_AUDIT", "AREA_DRIFT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('audit hook references against files on disk') == m.AREA_HOOKS
    assert m.classify_pattern_area('check that every referenced rule file exists') == m.AREA_RULES
    assert m.classify_pattern_area('detect stale guards from the health log') == m.AREA_STALENESS
    assert m.classify_pattern_area('resolve hook paths across the audited roots') == m.AREA_PATHS
    assert m.classify_pattern_area('surface unaudited paths in the check output') == m.AREA_AUDIT
    assert m.classify_pattern_area('warn on config drift without blocking') == m.AREA_DRIFT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_HOOKS) == m.IDIOMS[m.AREA_HOOKS]
    assert m.select_idiom(m.AREA_RULES) == m.IDIOMS[m.AREA_RULES]
    assert m.select_idiom(m.AREA_STALENESS) == m.IDIOMS[m.AREA_STALENESS]
    assert m.select_idiom(m.AREA_PATHS) == m.IDIOMS[m.AREA_PATHS]
    assert m.select_idiom(m.AREA_AUDIT) == m.IDIOMS[m.AREA_AUDIT]
    assert m.select_idiom(m.AREA_DRIFT) == m.IDIOMS[m.AREA_DRIFT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('unaudited hook paths hidden without reporting', ['blind_spot_hidden'])),
        (('per-tool monitoring wired as the default instead of opt-in', ['pretool_default'])),
        (('hook commands with unclosed quotes ignored', ['unclosed_quote_ignored'])),
        (('unresolvable placeholders silently skipped without count', ['placeholder_silent'])),
        (('a malformed settings file treated as healthy', ['settings_unreadable'])),
        (('the monitor blocking instead of warning on config drift', ['block_on_monitor'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The monitor audits hook wiring against disk, reports unaudited paths, and warns on drift without blocking.') == []


def test_review_is_frozen_dataclass():
    review = m.review_config_health_code('The monitor audits hook wiring against disk, reports unaudited paths, and warns on drift without blocking.')
    assert review.area == m.classify_pattern_area('The monitor audits hook wiring against disk, reports unaudited paths, and warns on drift without blocking.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_config_health_code('The monitor audits hook wiring against disk, reports unaudited paths, and warns on drift without blocking.')
    out = m.format_review(review)
    assert "# Config Health Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['unaudited hook paths hidden without reporting', 'per-tool monitoring wired as the default instead of opt-in', 'hook commands with unclosed quotes ignored', 'unresolvable placeholders silently skipped without count', 'a malformed settings file treated as healthy', 'the monitor blocking instead of warning on config drift'])
    review = m.review_config_health_code(code)
    assert set(review.anti_patterns) == {'placeholder_silent', 'settings_unreadable', 'pretool_default', 'block_on_monitor', 'blind_spot_hidden', 'unclosed_quote_ignored'}


def test_config_health_patterns_hook_wiring_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_hook_wiring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_hook_wiring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_health_patterns_rule_references_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_rule_references_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_rule_references_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_health_patterns_guard_staleness_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_guard_staleness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_guard_staleness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_health_patterns_path_resolution_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_path_resolution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_path_resolution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_health_patterns_audit_output_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_audit_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_audit_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_health_patterns_drift_warning_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_drift_warning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_drift_warning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_health_patterns_anti_blind_spot_hidden_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_anti_blind_spot_hidden_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_anti_blind_spot_hidden_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_health_patterns_anti_pretool_default_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_anti_pretool_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_anti_pretool_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_health_patterns_anti_unclosed_quote_ignored_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_anti_unclosed_quote_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_anti_unclosed_quote_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_health_patterns_anti_placeholder_silent_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_anti_placeholder_silent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_anti_placeholder_silent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_health_patterns_anti_settings_unreadable_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_anti_settings_unreadable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_anti_settings_unreadable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_health_patterns_anti_block_on_monitor_decision():
    import capri_runtime.config_health_patterns as m
    r1 = m.config_health_patterns_anti_block_on_monitor_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_health_patterns_anti_block_on_monitor_decision(False)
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
