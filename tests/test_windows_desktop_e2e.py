"""Tests for capri_runtime.windows_desktop_e2e (S367: windows-desktop-e2e)."""

import dataclasses

import pytest

from capri_runtime.windows_desktop_e2e import (
    FLAKY_CAUSES,
    ISOLATION_TIERS,
    LOCATOR_PRIORITY,
    UIA_QUALITY,
    FrameworkQuality,
    TestCase,
    TestStep,
    TestabilityReport,
    TraceRecord,
    classify_framework,
    evaluate_testability,
    format_plan,
    make_trace_record,
    plan_test_case,
    recommend_locator,
)


class TestUiaQuality:
    def test_table_populated(self):
        assert len(UIA_QUALITY) >= 8

    def test_wpf_excellent(self):
        wpf = UIA_QUALITY["wpf"]
        assert wpf.automation_id_support == 5
        assert wpf.reliability == "Excellent"

    def test_qt5_fair(self):
        qt5 = UIA_QUALITY["qt5"]
        assert qt5.automation_id_support == 3
        assert qt5.reliability == "Fair"


class TestClassifyFramework:
    def test_wpf(self):
        assert classify_framework("WPF").framework == "WPF"

    def test_winui_alias(self):
        assert classify_framework("winui3").framework == "UWP / WinUI 3"

    def test_qt6(self):
        assert classify_framework("Qt 6.x").framework == "Qt 6.x"

    def test_qt5_alias(self):
        assert classify_framework("qt5").framework == "Qt 5.7-5.14"

    def test_winforms(self):
        assert classify_framework("WinForms").framework == "WinForms"

    def test_mfc(self):
        assert classify_framework("MFC").framework == "Win32 / MFC"

    def test_unknown(self):
        assert classify_framework("unknown-framework") is None

    def test_case_insensitive(self):
        assert classify_framework("wpf") is not None


class TestRecommendLocator:
    def test_automation_id_first(self):
        assert recommend_locator(True, True, True) == "AutomationId"

    def test_name_second(self):
        assert recommend_locator(False, True, True) == "Name"

    def test_class_third(self):
        assert recommend_locator(False, False, True) == "ClassName+index"

    def test_xpath_last(self):
        assert recommend_locator(False, False, False) == "XPath"

    def test_priority_order(self):
        assert LOCATOR_PRIORITY == ("AutomationId", "Name", "ClassName+index", "XPath")


class TestEvaluateTestability:
    def test_split_stable_unstable(self):
        rep = evaluate_testability(["usernameInput", "btnLogin", "bad name!", ""])
        assert rep.stable == ("usernameInput", "btnLogin")
        assert rep.unstable == ("bad name!", "")

    def test_not_testable(self):
        rep = evaluate_testability(["bad name!"])
        assert rep.is_testable is False

    def test_all_stable(self):
        rep = evaluate_testability(["usernameInput", "btnLogin"])
        assert rep.is_testable is True

    def test_preserves_order(self):
        rep = evaluate_testability(["a", "b", "c"])
        assert rep.controls == ("a", "b", "c")


class TestTables:
    def test_flaky_causes(self):
        assert "control_not_ready" in FLAKY_CAUSES
        assert "wait_visible" in FLAKY_CAUSES["control_not_ready"]

    def test_isolation_tiers(self):
        assert set(ISOLATION_TIERS) == {"tier1", "tier2", "tier3"}


class TestPlanTestCase:
    def test_basic(self):
        tc = plan_test_case(
            "login_ok",
            [TestStep("type_text", "usernameInput"), TestStep("click", "btnLogin")],
            markers=["smoke"],
            isolation="tier1",
        )
        assert tc.name == "login_ok"
        assert len(tc.steps) == 2
        assert tc.markers == ("smoke",)
        assert tc.isolation == "tier1"

    def test_invalid_marker_dropped(self):
        tc = plan_test_case("x", [TestStep("click", "btn")], markers=["bogus"])
        assert tc.markers == ()

    def test_invalid_isolation_fallback(self):
        tc = plan_test_case("x", [TestStep("click", "btn")], isolation="bogus")
        assert tc.isolation == "tier1"

    def test_flaky_marker(self):
        tc = plan_test_case("x", [TestStep("click", "btn")], markers=["flaky"])
        assert tc.markers == ("flaky",)


class TestTraceRedaction:
    def test_redacted_by_default(self):
        rec = make_trace_record(1, "type_before", "usernameInput", "secret123")
        assert rec.text == "<redacted>"

    def test_include_text(self):
        rec = make_trace_record(2, "type_before", "usernameInput", "secret123", include_text=True)
        assert rec.text == "secret123"

    def test_no_text(self):
        rec = make_trace_record(3, "click_after", "btnLogin")
        assert rec.text is None


class TestFormatPlan:
    def test_structure(self):
        tc = plan_test_case(
            "login_ok",
            [TestStep("type_text", "usernameInput", "enter user"), TestStep("click", "btnLogin")],
            markers=["smoke"],
            isolation="tier1",
        )
        text = format_plan([tc])
        assert "Windows Desktop E2E Test Plan" in text
        assert "login_ok" in text
        assert "smoke" in text
        assert "tier1" in text
        assert "type_text -> usernameInput" in text

    def test_empty_steps(self):
        tc = plan_test_case("empty", [])
        text = format_plan([tc])
        assert "(none)" in text

    def test_multiple_cases(self):
        tc1 = plan_test_case("a", [TestStep("click", "btn")])
        tc2 = plan_test_case("b", [TestStep("click", "btn2")])
        text = format_plan([tc1, tc2])
        assert text.index("## a") < text.index("## b")


class TestFrozen:
    def test_framework_quality_frozen(self):
        wpf = UIA_QUALITY["wpf"]
        with pytest.raises(dataclasses.FrozenInstanceError):
            wpf.reliability = "changed"

    def test_testability_frozen(self):
        rep = evaluate_testability(["a"])
        with pytest.raises(dataclasses.FrozenInstanceError):
            rep.controls = ("b",)

    def test_testcase_frozen(self):
        tc = plan_test_case("x", [TestStep("click", "btn")])
        with pytest.raises(dataclasses.FrozenInstanceError):
            tc.name = "changed"

    def test_trace_frozen(self):
        rec = make_trace_record(1, "click", "btn")
        with pytest.raises(dataclasses.FrozenInstanceError):
            rec.text = "changed"
