"""Tests for safety_guard_patterns. Arena blob 0c0ea730; harness shim only, assertions unchanged."""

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


from capri_runtime import safety_guard_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_CAREFUL, m.AREA_FREEZE, m.AREA_GUARD,
        m.AREA_WATCH, m.AREA_ENFORCE, m.AREA_UNLOCK,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_CAREFUL", "AREA_FREEZE", "AREA_GUARD",
        "AREA_WATCH", "AREA_ENFORCE", "AREA_UNLOCK",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Careful mode intercepts destructive commands with a confirmation gate.') == m.AREA_CAREFUL
    assert m.classify_pattern_area('Freeze mode applies a write lock with a directory freeze.') == m.AREA_FREEZE
    assert m.classify_pattern_area('Guard mode combines careful and freeze with read anything.') == m.AREA_GUARD
    assert m.classify_pattern_area('Watched patterns list dangerous commands as destructive patterns.') == m.AREA_WATCH
    assert m.classify_pattern_area('Enforcement model treats advisory rules with permission deny.') == m.AREA_ENFORCE
    assert m.classify_pattern_area('Unlock control stops applying unlock rules on request.') == m.AREA_UNLOCK


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_CAREFUL) == m.IDIOMS[m.AREA_CAREFUL]
    assert m.select_idiom(m.AREA_FREEZE) == m.IDIOMS[m.AREA_FREEZE]
    assert m.select_idiom(m.AREA_GUARD) == m.IDIOMS[m.AREA_GUARD]
    assert m.select_idiom(m.AREA_WATCH) == m.IDIOMS[m.AREA_WATCH]
    assert m.select_idiom(m.AREA_ENFORCE) == m.IDIOMS[m.AREA_ENFORCE]
    assert m.select_idiom(m.AREA_UNLOCK) == m.IDIOMS[m.AREA_UNLOCK]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('destructive command run without confirmation in careful mode', ['unconfirmed_destructive'])),
        (('edits written outside the frozen directory tree', ['freeze_ignored'])),
        (('guard mode active with writes allowed anywhere', ['guard_write_anywhere'])),
        (('destructive pattern left out of the watched pattern list', ['pattern_gap'])),
        (('advisory guard rules assumed to be enforced blocking', ['blocking_assumed'])),
        (('guard applied with no way to stop applying the rules', ['no_unlock_path'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Stop and confirm before running destructive commands in careful mode; Freeze edits to the designated directory tree and explain out-of-scope changes; Use guard mode to read anything but write only to the frozen directory; Watch the destructive pattern list including force pushes and drop statements; Treat the guard as advisory rules the agent applies itself; Unlock by telling the agent to stop applying the guard rules') == []


def test_review_is_frozen_dataclass():
    review = m.review_safety_guard_code('Stop and confirm before running destructive commands in careful mode; Freeze edits to the designated directory tree and explain out-of-scope changes; Use guard mode to read anything but write only to the frozen directory; Watch the destructive pattern list including force pushes and drop statements; Treat the guard as advisory rules the agent applies itself; Unlock by telling the agent to stop applying the guard rules')
    assert review.area == m.classify_pattern_area('Stop and confirm before running destructive commands in careful mode; Freeze edits to the designated directory tree and explain out-of-scope changes; Use guard mode to read anything but write only to the frozen directory; Watch the destructive pattern list including force pushes and drop statements; Treat the guard as advisory rules the agent applies itself; Unlock by telling the agent to stop applying the guard rules')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_safety_guard_code('Stop and confirm before running destructive commands in careful mode; Freeze edits to the designated directory tree and explain out-of-scope changes; Use guard mode to read anything but write only to the frozen directory; Watch the destructive pattern list including force pushes and drop statements; Treat the guard as advisory rules the agent applies itself; Unlock by telling the agent to stop applying the guard rules')
    out = m.format_review(review)
    assert "# Safety Guard Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['destructive command run without confirmation in careful mode', 'edits written outside the frozen directory tree', 'guard mode active with writes allowed anywhere', 'destructive pattern left out of the watched pattern list', 'advisory guard rules assumed to be enforced blocking', 'guard applied with no way to stop applying the rules'])
    review = m.review_safety_guard_code(code)
    assert set(review.anti_patterns) == {'guard_write_anywhere', 'pattern_gap', 'blocking_assumed', 'no_unlock_path', 'freeze_ignored', 'unconfirmed_destructive'}


def test_safety_guard_patterns_careful_mode_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_careful_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_careful_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_safety_guard_patterns_freeze_mode_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_freeze_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_freeze_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_safety_guard_patterns_guard_mode_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_guard_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_guard_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_safety_guard_patterns_watched_patterns_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_watched_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_watched_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_safety_guard_patterns_enforcement_model_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_enforcement_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_enforcement_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_safety_guard_patterns_unlock_control_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_unlock_control_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_unlock_control_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_safety_guard_patterns_anti_unconfirmed_destructive_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_anti_unconfirmed_destructive_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_anti_unconfirmed_destructive_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_safety_guard_patterns_anti_freeze_ignored_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_anti_freeze_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_anti_freeze_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_safety_guard_patterns_anti_guard_write_anywhere_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_anti_guard_write_anywhere_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_anti_guard_write_anywhere_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_safety_guard_patterns_anti_pattern_gap_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_anti_pattern_gap_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_anti_pattern_gap_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_safety_guard_patterns_anti_blocking_assumed_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_anti_blocking_assumed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_anti_blocking_assumed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_safety_guard_patterns_anti_no_unlock_path_decision():
    import capri_runtime.safety_guard_patterns as m
    r1 = m.safety_guard_patterns_anti_no_unlock_path_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.safety_guard_patterns_anti_no_unlock_path_decision(False)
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
