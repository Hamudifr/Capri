"""Tests for capri_runtime.deep_research_synthesis (S335)."""
import contextlib
class _PytestShim:
    @staticmethod
    @contextlib.contextmanager
    def raises(exc):
        try:
            yield
        except exc:
            return
        raise AssertionError(f"expected {exc.__name__}")
pytest = _PytestShim()

from capri_runtime.deep_research_synthesis import (
    Claim, ResearchSynthesisError, Source, claim_credibility, claim_state,
    synthesize,
)


def src(cid, kind="academic", months=0):
    return Source(cid, f"T-{cid}", f"u-{cid}", kind, months)


ACAD = src("s1")
BLOG = src("s3", "blog")
NEWS = src("s4", "news")
OFFICIAL = src("s5", "official")


# --- source credibility ----------------------------------------------

def test_source_kinds_and_credibility():
    assert ACAD.effective_credibility == 90
    assert NEWS.effective_credibility == 70
    assert BLOG.effective_credibility == 45


def test_staleness_reduces_credibility():
    # 24 months old -> 12 months stale -> 12 * 3 = 36 penalty
    old = src("s2", "news", months=24)
    assert old.effective_credibility == 70 - 36


def test_fresh_source_keeps_base():
    assert src("x", "forum", months=12).effective_credibility == 25


def test_source_empty_id():
    with pytest.raises(ResearchSynthesisError):
        Source("", "t", "u", "academic")


def test_source_bad_kind():
    with pytest.raises(ResearchSynthesisError):
        Source("s", "t", "u", "tabloid")


def test_source_bad_months():
    with pytest.raises(ResearchSynthesisError):
        Source("s", "t", "u", "news", months_old=-1)
    with pytest.raises(ResearchSynthesisError):
        Source("s", "t", "u", "news", months_old="x")


# --- claim construction ---------------------------------------------

def test_claim_fields():
    c = Claim("X is true", ("s1", "s3"), inference=True)
    assert c.inference is True


def test_claim_empty_statement():
    with pytest.raises(ResearchSynthesisError):
        Claim("", ("s1",))


def test_claim_bad_source_ids():
    with pytest.raises(ResearchSynthesisError):
        Claim("x", "not-a-tuple")


def test_claim_bad_inference():
    with pytest.raises(ResearchSynthesisError):
        Claim("x", ("s1",), inference="yes")


# --- corroboration & credibility ------------------------------------

def test_single_source_unverified():
    assert claim_state(Claim("X", ("s1",)), [ACAD, BLOG]) == "unverified"


def test_two_sources_verified():
    c = Claim("X", ("s1", "s3"))
    assert claim_state(c, [ACAD, BLOG]) == "verified"


def test_unknown_source_id_unverified():
    c = Claim("X", ("s1", "ghost"))
    assert claim_state(c, [ACAD]) == "unverified"


def test_no_sources_unverified():
    assert claim_state(Claim("X", ()), [ACAD]) == "unverified"


def test_duplicate_source_counts_once():
    # two entries but one distinct known source -> unverified
    c = Claim("X", ("s1", "s1"))
    assert claim_state(c, [ACAD]) == "unverified"


def test_weakest_link_credibility():
    c = Claim("X", ("s1", "s3"))
    assert claim_credibility(c, [ACAD, BLOG]) == 45


def test_no_support_credibility_zero():
    assert claim_credibility(Claim("X", ("ghost",)), [ACAD]) == 0


def test_claim_state_bad_claim():
    with pytest.raises(ResearchSynthesisError):
        claim_state("not-a-claim", [ACAD])


# --- synthesis --------------------------------------------------------

def test_high_confidence():
    c = Claim("A", ("s1", "s5"))
    rep = synthesize("topic", (c,), [ACAD, OFFICIAL])
    assert rep.confidence == "High"
    assert rep.total_claims == 1


def test_low_confidence_unverified():
    rep = synthesize("topic", (Claim("A", ("s1",)),), [ACAD, BLOG])
    assert rep.confidence == "Low"


def test_medium_confidence_mid_credibility():
    c = Claim("B", ("s4", "s5"))
    rep = synthesize("topic", (c,), [NEWS, OFFICIAL])
    assert rep.confidence == "Medium"


def test_empty_claims_low():
    rep = synthesize("topic", (), [ACAD])
    assert rep.confidence == "Low"


def test_report_counts():
    c1 = Claim("A", ("s1", "s3"))
    c2 = Claim("B", ("s1",))
    rep = synthesize("topic", (c1, c2), [ACAD, BLOG])
    assert rep.total_claims == 2
    assert rep.verified_count == 1


def test_synthesize_bad_claims():
    with pytest.raises(ResearchSynthesisError):
        synthesize("topic", "not-claims", [ACAD])


def test_synthesize_bad_sources():
    with pytest.raises(ResearchSynthesisError):
        synthesize("topic", (Claim("A", ("s1",)),), "not-sources")


def test_synthesize_empty_topic():
    with pytest.raises(ResearchSynthesisError):
        synthesize("", (Claim("A", ("s1",)),), [ACAD])

import unittest as _ut
class _ArenaTests(_ut.TestCase):
    pass
for _n,_f in list(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(_ArenaTests,_n,lambda self,_f=_f:_f())
del _ut,_n,_f
