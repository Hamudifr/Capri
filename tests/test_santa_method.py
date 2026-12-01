"""Tests for capri_runtime.santa_method (S341)."""
import pytest

from capri_runtime.santa_method import (
    NICE, NAUGHTY, Review, SantaMethodError, santa_verdict,
    resolve_convergence,
)


def rev(verdict, issues=(), suggestions=(), checks=()):
    return Review(verdict, checks, tuple(issues), tuple(suggestions))


# --- review construction --------------------------------------------

def test_review_pass():
    r = rev("PASS")
    assert r.verdict == "PASS"


def test_review_bad_verdict():
    with pytest.raises(SantaMethodError):
        rev("MAYBE")


def test_review_bad_checks():
    with pytest.raises(SantaMethodError):
        Review("PASS", "not-a-tuple", (), ())


def test_review_bad_check_element():
    with pytest.raises(SantaMethodError):
        Review("PASS", (("c", "PASS"), "bad"), (), ())


def test_review_bad_issues():
    with pytest.raises(SantaMethodError):
        Review("PASS", (), "not-a-tuple", ())


# --- verdict gate ---------------------------------------------------

def test_both_pass_is_nice():
    r = santa_verdict(rev("PASS"), rev("PASS"))
    assert r.verdict == NICE
    assert r.is_nice
    assert r.issues == ()


def test_one_fail_is_naughty():
    r = santa_verdict(rev("PASS"), rev("FAIL", ["x"]))
    assert r.verdict == NAUGHTY
    assert not r.is_nice
    assert r.issues == ("x",)


def test_both_fail_merges_and_dedupes():
    r = santa_verdict(
        rev("FAIL", ["typo", "missing"]),
        rev("FAIL", ["typo", "version"]),
    )
    assert r.verdict == NAUGHTY
    assert r.issues == ("typo", "missing", "version")


def test_suggestions_merged():
    r = santa_verdict(
        rev("FAIL", ["x"], suggestions=["s1"]),
        rev("FAIL", ["y"], suggestions=["s1", "s2"]),
    )
    assert r.suggestions == ("s1", "s2")


def test_single_reviewer_issue_surfaced():
    r = santa_verdict(rev("PASS"), rev("FAIL", ["hallucinated"]))
    assert r.verdict == NAUGHTY
    assert r.issues == ("hallucinated",)


def test_santa_verdict_bad_input():
    with pytest.raises(SantaMethodError):
        santa_verdict("not-a-review", rev("PASS"))


# --- convergence ----------------------------------------------------

def test_shipped_first_round():
    out = resolve_convergence([santa_verdict(rev("PASS"), rev("PASS"))])
    assert out.status == "shipped"
    assert out.iterations == 1


def test_shipped_after_fix():
    rounds = [
        santa_verdict(rev("FAIL", ["x"]), rev("PASS")),
        santa_verdict(rev("PASS"), rev("PASS")),
    ]
    out = resolve_convergence(rounds)
    assert out.status == "shipped"
    assert out.iterations == 2


def test_escalated_when_never_nice():
    rounds = [santa_verdict(rev("FAIL", ["x"]), rev("FAIL", ["y"]))
              for _ in range(5)]
    out = resolve_convergence(rounds, max_iterations=3)
    assert out.status == "escalated"
    assert out.iterations == 3
    assert out.final_issues == ("x", "y")


def test_escalated_final_issues_from_last_round():
    rounds = [
        santa_verdict(rev("FAIL", ["first"]), rev("FAIL")),
        santa_verdict(rev("FAIL", ["second"]), rev("FAIL")),
    ]
    out = resolve_convergence(rounds)
    assert out.status == "escalated"
    assert out.final_issues == ("second",)


def test_max_iterations_cap():
    rounds = [santa_verdict(rev("FAIL"), rev("FAIL")) for _ in range(10)]
    out = resolve_convergence(rounds, max_iterations=2)
    assert out.iterations == 2


def test_convergence_bad_rounds():
    with pytest.raises(SantaMethodError):
        resolve_convergence("not-rounds")


def test_convergence_bad_max_iterations():
    with pytest.raises(SantaMethodError):
        resolve_convergence([santa_verdict(rev("PASS"), rev("PASS"))], 0)


def test_convergence_bad_element():
    with pytest.raises(SantaMethodError):
        resolve_convergence([rev("PASS")])
