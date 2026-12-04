import dataclasses

import pytest

from capri_runtime.kotlin_testing_patterns import (
    AREA_TDD, AREA_SPECS, AREA_MOCKK, AREA_COROUTINE_TEST, AREA_PROPERTY,
    AREA_DATA_DRIVEN, AREA_COVERAGE, AREA_KTOR_TEST,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    KotlinTestingReview, review_kotlin_testing_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_TDD, AREA_SPECS, AREA_MOCKK, AREA_COROUTINE_TEST,
            AREA_PROPERTY, AREA_DATA_DRIVEN, AREA_COVERAGE, AREA_KTOR_TEST,
        }

    def test_tdd(self):
        assert classify_pattern_area("tdd red-green-refactor red phase write failing test first") == AREA_TDD

    def test_specs(self):
        assert classify_pattern_area("kotest spec stringspec funspec behaviorspec describespec spec style") == AREA_SPECS

    def test_mockk(self):
        assert classify_pattern_area("mockk mocking coevery coverify argument capture spyk") == AREA_MOCKK

    def test_coroutine_testing(self):
        assert classify_pattern_area("coroutine testing runtest testdispatcher flow testing advancetimeby") == AREA_COROUTINE_TEST

    def test_property(self):
        assert classify_pattern_area("property-based property testing forall checkall arb generator") == AREA_PROPERTY

    def test_data_driven(self):
        assert classify_pattern_area("data-driven withdata data driven test table") == AREA_DATA_DRIVEN

    def test_coverage(self):
        assert classify_pattern_area("coverage kover koververify coverage threshold koverhtmlreport") == AREA_COVERAGE

    def test_ktor_testing(self):
        assert classify_pattern_area("ktor testing testapplication ktor test integration test") == AREA_KTOR_TEST

    def test_default_specs(self):
        assert classify_pattern_area("some unrelated topic") == AREA_SPECS


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_tdd_idiom(self):
        assert "RED-GREEN-REFACTOR" in select_idiom(AREA_TDD)

    def test_coverage_idiom(self):
        assert "Kover" in select_idiom(AREA_COVERAGE)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_SPECS]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "mixing_frameworks", "mocking_data_classes",
            "thread_sleep_in_coroutine_tests", "skipping_red_phase",
            "testing_private_functions", "ignoring_flaky_tests",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            'class UserServiceTest : FunSpec({\n'
            '  val repo = mockk<Repository>()\n'
            '  test("getUser") {\n'
            '    coEvery { repo.findById("1") } returns User("1", "Alice")\n'
            '    val user = UserService(repo).getUser("1")\n'
            '    user.name shouldBe "Alice"\n'
            '  }\n'
            '})\n'
        )
        assert detect_anti_pattern(code) == []

    def test_mixing_frameworks(self):
        code = 'import io.mockk.*\nimport org.mockito.Mockito\nval repo = mockk<Repo>()'
        assert "mixing_frameworks" in detect_anti_pattern(code)

    def test_only_mockk_not_flagged(self):
        code = 'import io.mockk.*\nval repo = mockk<Repo>()\ncoEvery { repo.get() } returns "x"'
        assert "mixing_frameworks" not in detect_anti_pattern(code)

    def test_mocking_data_classes(self):
        code = 'data class User(val id: String)\nval user = mockk<User>()'
        assert "mocking_data_classes" in detect_anti_pattern(code)

    def test_mocking_other_type_not_flagged(self):
        code = 'data class User(val id: String)\nval repo = mockk<Repository>()'
        assert "mocking_data_classes" not in detect_anti_pattern(code)

    def test_thread_sleep_in_coroutine_tests(self):
        code = 'runTest {\n  Thread.sleep(100)\n}'
        assert "thread_sleep_in_coroutine_tests" in detect_anti_pattern(code)

    def test_advancetimeby_not_flagged(self):
        code = 'runTest {\n  advanceTimeBy(100)\n}'
        assert "thread_sleep_in_coroutine_tests" not in detect_anti_pattern(code)

    def test_skipping_red_phase(self):
        code = 'fun validate(e: String) { TODO("not implemented") }\ntest("valid") { shouldBe(validate("a")) }'
        assert "skipping_red_phase" in detect_anti_pattern(code)

    def test_with_red_phase_not_flagged(self):
        code = 'fun validate(e: String) = e\ntest("valid") { shouldBe(validate("a")) }\n// RED phase'
        assert "skipping_red_phase" not in detect_anti_pattern(code)

    def test_testing_private_functions(self):
        code = 'private fun helper() = 1\ntest("helper") { shouldBe(helper()) }'
        assert "testing_private_functions" in detect_anti_pattern(code)

    def test_public_function_not_flagged(self):
        code = 'fun helper() = 1\ntest("helper") { shouldBe(helper()) }'
        assert "testing_private_functions" not in detect_anti_pattern(code)

    def test_ignoring_flaky_tests(self):
        code = '@Ignore\ntest("flaky") { shouldBe(1) }'
        assert "ignoring_flaky_tests" in detect_anti_pattern(code)

    def test_stable_test_not_flagged(self):
        code = 'test("stable") { shouldBe(1) }'
        assert "ignoring_flaky_tests" not in detect_anti_pattern(code)


class TestReview:
    def test_review_detects(self):
        code = (
            'data class User(val id: String)\n'
            'runTest {\n'
            '  Thread.sleep(100)\n'
            '  mockk<User>()\n'
            '}\n'
        )
        review = review_kotlin_testing_code(code)
        assert "thread_sleep_in_coroutine_tests" in review.anti_patterns
        assert "mocking_data_classes" in review.anti_patterns
        assert review.area == AREA_MOCKK
        assert review.idiom

    def test_review_clean(self):
        code = (
            'class UserServiceTest : FunSpec({\n'
            '  val repo = mockk<Repository>()\n'
            '  test("getUser") {\n'
            '    coEvery { repo.findById("1") } returns User("1", "Alice")\n'
            '    user.name shouldBe "Alice"\n'
            '  }\n'
            '})\n'
        )
        review = review_kotlin_testing_code(code)
        assert review.area == AREA_SPECS
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_kotlin_testing_code("tdd red-green-refactor red phase")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_classifies_tdd(self):
        review = review_kotlin_testing_code("tdd red-green-refactor red phase write failing test first")
        assert review.area == AREA_TDD
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = KotlinTestingReview(
            area=AREA_PROPERTY,
            anti_patterns=("skipping_red_phase",),
            idiom="Use property-based testing with forAll/checkAll and Arb generators for pure functions",
        )
        text = format_review(review)
        assert "Kotlin Testing Pattern Review" in text
        assert "property_based_testing" in text
        assert "skipping_red_phase" in text
        assert "forAll" in text

    def test_format_review_no_anti_patterns(self):
        review = KotlinTestingReview(
            area=AREA_KTOR_TEST,
            anti_patterns=(),
            idiom="Test Ktor routes with testApplication and an HTTP client",
        )
        text = format_review(review)
        assert "anti-patterns: none" in text
        assert "testApplication" in text


def test_kotlin_testing_patterns_tdd_workflow_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_tdd_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_tdd_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_kotest_specs_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_kotest_specs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_kotest_specs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_mockk_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_mockk_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_mockk_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_coroutine_testing_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_coroutine_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_coroutine_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_property_based_testing_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_property_based_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_property_based_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_data_driven_testing_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_data_driven_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_data_driven_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_coverage_kover_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_coverage_kover_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_coverage_kover_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_ktor_testing_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_ktor_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_ktor_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_anti_mixing_frameworks_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_anti_mixing_frameworks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_anti_mixing_frameworks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_anti_mocking_data_classes_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_anti_mocking_data_classes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_anti_mocking_data_classes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_anti_thread_sleep_in_coroutine_tests_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_anti_thread_sleep_in_coroutine_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_anti_thread_sleep_in_coroutine_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_anti_skipping_red_phase_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_anti_skipping_red_phase_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_anti_skipping_red_phase_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_anti_testing_private_functions_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_anti_testing_private_functions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_anti_testing_private_functions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_testing_patterns_anti_ignoring_flaky_tests_decision():
    import capri_runtime.kotlin_testing_patterns as m
    r1 = m.kotlin_testing_patterns_anti_ignoring_flaky_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_testing_patterns_anti_ignoring_flaky_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
