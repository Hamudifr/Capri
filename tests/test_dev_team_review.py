"""Tests for capri_runtime.dev_team_review (S339)."""
import pytest

from capri_runtime.dev_team_review import (
    ROLE_NAMES, Persona, RoleReview, TeamReviewError, synthesize_review,
)


def rev(role, concerns, reaction="r", action="a", question="q"):
    return RoleReview(role, reaction, tuple(concerns), action, question)


# --- roles / persona ------------------------------------------------

def test_role_names():
    assert set(ROLE_NAMES) == {"pm", "architect", "developer", "qa"}


def test_persona_canonicalizes_lens():
    p = Persona("qa", "overridden")
    assert p.lens.startswith("testability")


def test_persona_bad_role():
    with pytest.raises(TeamReviewError):
        Persona("boss", "x")


# --- role review ----------------------------------------------------

def test_review_fields():
    r = rev("pm", ["auth flow"])
    assert r.role == "pm"
    assert r.concerns == ("auth flow",)


def test_review_bad_role():
    with pytest.raises(TeamReviewError):
        RoleReview("boss", "r", (), "a", "q")


def test_review_bad_concerns():
    with pytest.raises(TeamReviewError):
        RoleReview("pm", "r", "not-a-tuple", "a", "q")


def test_review_bad_reaction():
    with pytest.raises(TeamReviewError):
        RoleReview("pm", 5, (), "a", "q")


def test_review_bad_question():
    with pytest.raises(TeamReviewError):
        RoleReview("pm", "r", (), "a", 5)


# --- synthesis -------------------------------------------------------

def test_consensus_blocking():
    reviews = (
        rev("pm", ["auth flow", "scope"]),
        rev("architect", ["auth flow", "scalability"]),
        rev("developer", ["auth flow", "effort"]),
        rev("qa", ["testability"]),
    )
    rep = synthesize_review(reviews)
    assert rep.complete is True
    assert rep.has_blocking
    assert rep.blocking_count == 1
    key, roles = rep.consensus_concerns[0]
    assert key == "auth flow"
    assert roles == ["architect", "developer", "pm"]


def test_two_roles_not_blocking():
    reviews = (
        rev("pm", ["auth flow"]),
        rev("architect", ["auth flow"]),
        rev("developer", ["effort"]),
        rev("qa", ["testability"]),
    )
    rep = synthesize_review(reviews)
    assert not rep.has_blocking
    assert rep.blocking_count == 0


def test_normalization():
    reviews = (
        rev("pm", ["Auth  Flow"]),
        rev("architect", ["auth flow"]),
        rev("developer", ["AUTH FLOW"]),
        rev("qa", ["x"]),
    )
    rep = synthesize_review(reviews)
    assert rep.blocking_count == 1


def test_incomplete_panel():
    reviews = (rev("pm", ["a"]), rev("architect", ["a"]), rev("developer", ["a"]))
    rep = synthesize_review(reviews)
    assert rep.complete is False


def test_all_four_roles_present_complete():
    reviews = (rev(r, []) for r in ROLE_NAMES)
    rep = synthesize_review(list(reviews))
    assert rep.complete is True


def test_duplicate_role_still_counts_distinct():
    # same concern from 2 entries of the same role counts once per role
    reviews = (
        rev("pm", ["a", "a"]),
        rev("architect", ["a"]),
        rev("developer", ["a"]),
        rev("qa", ["b"]),
    )
    rep = synthesize_review(reviews)
    assert rep.blocking_count == 1


def test_roles_reviewed_order():
    reviews = (rev("qa", []), rev("pm", []))
    rep = synthesize_review(reviews)
    assert rep.roles_reviewed == ("qa", "pm")


def test_synthesize_bad_type():
    with pytest.raises(TeamReviewError):
        synthesize_review("not-reviews")


def test_synthesize_bad_element():
    with pytest.raises(TeamReviewError):
        synthesize_review([rev("pm", ["a"]), "x"])
