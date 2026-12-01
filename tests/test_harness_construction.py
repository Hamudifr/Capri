"""Tests for capri_runtime.harness_construction (S332)."""
import pytest

from capri_runtime.harness_construction import (
    ErrorRecovery, HarnessContractError, Observation, ToolSpec,
    build_observation, select_granularity,
)


# --- observation contract ---------------------------------------------

def test_success_observation():
    obs = build_observation("success", "Export wrote 12 rows",
                            ("open-csv",), ("out/a.csv",))
    assert obs.status == "success"
    assert not obs.is_error
    assert obs.next_actions == ("open-csv",)
    assert obs.artifacts == ("out/a.csv",)


def test_warning_observation():
    obs = Observation("warning", "partial export", (), ("out/a.csv",))
    assert obs.status == "warning"
    assert not obs.is_error


def test_error_observation_is_error():
    obs = Observation("error", "auth failed", ("retry-auth",), ())
    assert obs.is_error


def test_list_inputs_accepted():
    obs = build_observation("success", "ok", ["a", "b"], ["p"])
    assert obs.next_actions == ("a", "b")
    assert obs.artifacts == ("p",)


def test_bad_status():
    with pytest.raises(HarnessContractError):
        Observation("bogus", "s", (), ())


def test_empty_summary():
    with pytest.raises(HarnessContractError):
        Observation("error", "", (), ())
    with pytest.raises(HarnessContractError):
        Observation("error", "   ", (), ())


def test_multiline_summary_rejected():
    with pytest.raises(HarnessContractError):
        Observation("error", "two\nlines", (), ())


def test_trailing_newline_summary_ok():
    obs = Observation("success", "fine\n", (), ())
    assert obs.summary == "fine\n"


def test_bad_next_actions():
    with pytest.raises(HarnessContractError):
        Observation("error", "s", ("a", 1), ())


def test_bad_artifacts():
    with pytest.raises(HarnessContractError):
        Observation("error", "s", (), ("p", 2))


def test_build_observation_string_rejected():
    # tuple(str) would char-split; must reject a raw string
    with pytest.raises(HarnessContractError):
        build_observation("error", "ok", "not-a-tuple")


def test_build_observation_bad_element():
    with pytest.raises(HarnessContractError):
        build_observation("error", "ok", [1, 2])


def test_build_observation_bad_status():
    with pytest.raises(HarnessContractError):
        build_observation("maybe", "ok")


# --- tool spec ---------------------------------------------------------

def test_tool_spec():
    t = ToolSpec("deploy", "micro", "structured")
    assert t.name == "deploy"
    assert t.granularity == "micro"


def test_tool_spec_empty_name():
    with pytest.raises(HarnessContractError):
        ToolSpec("", "micro")


def test_tool_spec_bad_granularity():
    with pytest.raises(HarnessContractError):
        ToolSpec("t", "giant")


def test_tool_spec_default_input_shape():
    assert ToolSpec("t", "medium").input_shape == "structured"


# --- error recovery ---------------------------------------------------

def test_error_recovery_fields():
    rec = ErrorRecovery("token expired", "refresh and retry once", "stop after 3")
    assert rec.root_cause_hint == "token expired"
    assert rec.safe_retry == "refresh and retry once"
    assert rec.stop_condition == "stop after 3"


def test_error_recovery_empty_field():
    with pytest.raises(HarnessContractError):
        ErrorRecovery("", "retry", "stop")
    with pytest.raises(HarnessContractError):
        ErrorRecovery("cause", "", "stop")
    with pytest.raises(HarnessContractError):
        ErrorRecovery("cause", "retry", "")


# --- granularity selection --------------------------------------------

def test_granularity_high_is_micro():
    assert select_granularity("high") == "micro"


def test_granularity_low_is_medium():
    assert select_granularity("low") == "medium"


def test_granularity_overhead_is_macro():
    assert select_granularity("overhead") == "macro"


def test_granularity_bad_risk():
    with pytest.raises(HarnessContractError):
        select_granularity("weird")
