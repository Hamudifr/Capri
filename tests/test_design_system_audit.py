"""Tests for capri_runtime.design_system_audit (S337)."""
import pytest

from capri_runtime.design_system_audit import (
    DIMENSIONS, SLOP_PATTERNS, DesignAuditError, DimensionScore,
    audit_ui, check_slop,
)


def ds(name, score, examples=(), fix=""):
    return DimensionScore(name, score, examples, fix)


# --- dimension scores ------------------------------------------------

def test_dimension_valid():
    d = ds("color_consistency", 8)
    assert d.score == 8


def test_dimension_bad_name():
    with pytest.raises(DesignAuditError):
        DimensionScore("not_a_dim", 5)


def test_dimension_score_out_of_range():
    with pytest.raises(DesignAuditError):
        DimensionScore("color_consistency", 11)
    with pytest.raises(DesignAuditError):
        DimensionScore("color_consistency", -1)


def test_dimension_score_not_int():
    with pytest.raises(DesignAuditError):
        DimensionScore("color_consistency", "x")
    with pytest.raises(DesignAuditError):
        DimensionScore("color_consistency", True)


def test_dimension_bad_examples():
    with pytest.raises(DesignAuditError):
        DimensionScore("color_consistency", 5, "not-a-tuple")


def test_dimension_bad_fix():
    with pytest.raises(DesignAuditError):
        DimensionScore("color_consistency", 5, fix=5)


# --- audit ------------------------------------------------------------

def test_strong_audit():
    rep = audit_ui([ds(d, 8) for d in DIMENSIONS])
    assert rep.total == 80
    assert rep.average == 8.0
    assert rep.verdict == "strong"
    assert rep.dimension_count == 10


def test_needs_work_audit():
    rep = audit_ui([ds(d, 3) for d in DIMENSIONS])
    assert rep.verdict == "needs-work"


def test_adequate_boundary():
    rep = audit_ui([ds(d, 6) for d in DIMENSIONS])
    assert rep.verdict == "adequate"


def test_high_boundary_is_strong():
    rep = audit_ui([ds("color_consistency", 10), ds("accessibility", 6)])
    # average 8.0 -> strong
    assert rep.verdict == "strong"


def test_partial_subset():
    rep = audit_ui([ds("color_consistency", 9), ds("accessibility", 5)])
    assert rep.total == 14
    assert rep.average == 7.0
    assert rep.verdict == "adequate"


def test_empty_audit():
    with pytest.raises(DesignAuditError):
        audit_ui([])


def test_duplicate_dimension():
    with pytest.raises(DesignAuditError):
        audit_ui([ds("color_consistency", 5), ds("color_consistency", 6)])


def test_bad_scores_type():
    with pytest.raises(DesignAuditError):
        audit_ui("not-scores")


def test_bad_score_element():
    with pytest.raises(DesignAuditError):
        audit_ui([ds("color_consistency", 5), "x"])


# --- slop detection --------------------------------------------------

def test_slop_detected():
    rep = check_slop(["gratuitous_gradients", "purple_blue_defaults"])
    assert rep.has_slop
    assert rep.detected == ("gratuitous_gradients", "purple_blue_defaults")


def test_slop_clean():
    rep = check_slop(["custom_pattern"])
    assert not rep.has_slop
    assert rep.detected == ()


def test_slop_order_follows_canonical():
    rep = check_slop(["generic_font_stack", "gratuitous_gradients"])
    assert rep.detected == ("gratuitous_gradients", "generic_font_stack")


def test_slop_all_detected():
    rep = check_slop(list(SLOP_PATTERNS))
    assert rep.has_slop
    assert rep.detected == SLOP_PATTERNS


def test_slop_bad_input():
    with pytest.raises(DesignAuditError):
        check_slop("not-observed")
    with pytest.raises(DesignAuditError):
        check_slop([1, 2])


def test_dimensions_have_ten():
    assert len(DIMENSIONS) == 10
