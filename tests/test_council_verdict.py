"""Tests for capri_runtime.council_verdict (S340)."""
import pytest

from capri_runtime.council_verdict import (
    VOICE_NAMES, CouncilError, VoicePosition, council_verdict,
)


def vp(role, stance, position="p"):
    return VoicePosition(role, position, stance, reasoning=("r",), risk="rk",
                         surprise="sp")


# --- voice positions -------------------------------------------------

def test_voice_names():
    assert set(VOICE_NAMES) == {"architect", "skeptic", "pragmatist", "critic"}


def test_position_fields():
    p = vp("architect", "for")
    assert p.stance == "for"
    assert p.reasoning == ("r",)


def test_position_bad_role():
    with pytest.raises(CouncilError):
        vp("boss", "for")


def test_position_bad_stance():
    with pytest.raises(CouncilError):
        vp("architect", "maybe")


def test_position_empty():
    with pytest.raises(CouncilError):
        VoicePosition("architect", "", "for")


def test_position_bad_reasoning():
    with pytest.raises(CouncilError):
        VoicePosition("architect", "p", "for", reasoning="not-a-tuple")


def test_position_bad_risk():
    with pytest.raises(CouncilError):
        VoicePosition("architect", "p", "for", risk=5)


# --- verdict ---------------------------------------------------------

def test_majority_for():
    verdict = council_verdict([
        vp("architect", "for"), vp("pragmatist", "for"), vp("critic", "for"),
        vp("skeptic", "against"),
    ])
    assert verdict.recommendation == "for"
    assert verdict.consensus_count == 3
    assert [d.role for d in verdict.strongest_dissent] == ["skeptic"]
    assert verdict.premise_challenged is True


def test_premise_not_challenged_when_skeptic_aligns():
    verdict = council_verdict([
        vp("architect", "for"), vp("pragmatist", "for"), vp("skeptic", "for"),
        vp("critic", "against"),
    ])
    assert verdict.premise_challenged is False
    assert [d.role for d in verdict.strongest_dissent] == ["critic"]


def test_tie_breaks_to_for():
    verdict = council_verdict([
        vp("architect", "for"), vp("pragmatist", "for"),
        vp("skeptic", "against"), vp("critic", "against"),
    ])
    assert verdict.recommendation == "for"
    assert verdict.consensus_count == 2


def test_conditional_majority():
    verdict = council_verdict([
        vp("architect", "conditional"), vp("pragmatist", "conditional"),
        vp("skeptic", "conditional"), vp("critic", "for"),
    ])
    assert verdict.recommendation == "conditional"
    assert verdict.consensus_count == 3


def test_against_majority():
    verdict = council_verdict([
        vp("architect", "against"), vp("pragmatist", "against"),
        vp("critic", "against"), vp("skeptic", "for"),
    ])
    assert verdict.recommendation == "against"
    assert verdict.premise_challenged is True


def test_unanimous_no_dissent():
    verdict = council_verdict([vp(r, "for") for r in VOICE_NAMES])
    assert verdict.recommendation == "for"
    assert verdict.consensus_count == 4
    assert verdict.strongest_dissent == ()
    assert verdict.premise_challenged is False


def test_incomplete_panel():
    with pytest.raises(CouncilError):
        council_verdict([vp("architect", "for"), vp("pragmatist", "for")])


def test_bad_positions_type():
    with pytest.raises(CouncilError):
        council_verdict("not-positions")


def test_bad_position_element():
    with pytest.raises(CouncilError):
        council_verdict([vp("architect", "for"), "x", vp("pragmatist", "for"),
                         vp("skeptic", "for"), vp("critic", "for")])
