import dataclasses

import pytest

from capri_runtime.python_testing_patterns import (
    AREA_TDD, AREA_FIXTURES, AREA_PARAMETRIZATION, AREA_MOCKING, AREA_MARKERS, AREA_COVERAGE,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    PythonTestingReview, review_python_testing_code, format_review,
)


class TestClassify:
    def test_areas(self):
        assert len(PATTERN_AREAS) == 6
        assert classify_pattern_area("tdd red-green-refactor red phase green phase") == AREA_TDD
        assert classify_pattern_area("fixture conftest setup/teardown fixture scope") == AREA_FIXTURES
        assert classify_pattern_area("parametrization parametrize parametrized") == AREA_PARAMETRIZATION
        assert classify_pattern_area("mock patch unittest.mock mocking") == AREA_MOCKING
        assert classify_pattern_area("marker pytest.mark mark slow test selection") == AREA_MARKERS
        assert classify_pattern_area("coverage pytest-cov cov coverage requirement") == AREA_COVERAGE

    def test_default(self):
        assert classify_pattern_area("unrelated") == AREA_TDD


class TestIdioms:
    def test_all_have_idioms(self):
        for a in PATTERN_AREAS:
            assert IDIOMS[a]

    def test_default(self):
        assert select_idiom("bogus") == IDIOMS[AREA_TDD]


class TestAntiPatterns:
    def test_registered(self):
        assert set(ANTI_PATTERNS) == {
            "testing_implementation_details", "shared_mutable_state", "sleeps_for_sync",
            "real_time_or_network_dependency", "over_mocking", "brittle_assertions",
        }

    def test_clean(self):
        code = "def test_add():\n    assert add(2, 3) == 5\n"
        assert detect_anti_pattern(code) == []

    def test_each(self):
        assert "testing_implementation_details" in detect_anti_pattern("def test_x():\n    assert obj._field == 1\n")
        assert "shared_mutable_state" in detect_anti_pattern("global cache = {}\ndef test_x():\n    assert cache\n")
        assert "sleeps_for_sync" in detect_anti_pattern("def test_x():\n    time.sleep(0.1)\n")
        assert "real_time_or_network_dependency" in detect_anti_pattern("def test_x():\n    requests.get('http://x')\n")
        assert "over_mocking" in detect_anti_pattern("def test_x():\n    m = Mock(int)\n    assert m == 1\n")
        assert "brittle_assertions" in detect_anti_pattern("def test_x():\n    assert log == 'done'\n")

    def test_negatives(self):
        assert "sleeps_for_sync" not in detect_anti_pattern("def test_x():\n    assert add(2, 3) == 5\n")


class TestReview:
    def test_review_detects(self):
        r = review_python_testing_code("def test_x():\n    time.sleep(0.1)\n")
        assert "sleeps_for_sync" in r.anti_patterns

    def test_review_clean(self):
        r = review_python_testing_code("def test_add():\n    assert add(2, 3) == 5\n")
        assert r.anti_patterns == ()

    def test_frozen(self):
        r = review_python_testing_code("fixture conftest")
        with pytest.raises(dataclasses.FrozenInstanceError):
            r.area = "x"


class TestFormat:
    def test_format(self):
        r = PythonTestingReview(AREA_COVERAGE, ("sleeps_for_sync",), IDIOMS[AREA_COVERAGE])
        t = format_review(r)
        assert "Python Testing Pattern Review" in t
        assert "coverage" in t
        assert "sleeps_for_sync" in t

    def test_format_none(self):
        r = PythonTestingReview(AREA_TDD, (), IDIOMS[AREA_TDD])
        assert "anti-patterns: none" in format_review(r)
