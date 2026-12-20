"""Tests for capri_runtime.weighted_scorecard (S330)."""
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

from capri_runtime.weighted_scorecard import (
    ASSERTED_CAP, Dimension, DimensionScore, Scorecard, TensionScore,
    WeightedScorecardError, evaluate,
)

DIMS = (
    Dimension("positioning", 20),
    Dimension("voice", 15),
    Dimension("visual", 15),
    Dimension("offer", 12),
    Dimension("evidence", 12),
    Dimension("enterprise", 10),
    Dimension("thought", 10),
    Dimension("pricing", 6),
)
SC = Scorecard(DIMS)


# --- scorecard construction --------------------------------------------

def test_weight_total():
    assert SC.weight_total == 100


def test_weights_must_sum_to_100():
    with pytest.raises(WeightedScorecardError):
        Scorecard((Dimension("a", 50),))


def test_duplicate_dimension_names():
    with pytest.raises(WeightedScorecardError):
        Scorecard((Dimension("a", 50), Dimension("a", 50)))


def test_empty_dimensions():
    with pytest.raises(WeightedScorecardError):
        Scorecard(())


def test_bad_weight():
    with pytest.raises(WeightedScorecardError):
        Dimension("a", 150)
    with pytest.raises(WeightedScorecardError):
        Dimension("a", -1)


def test_bad_dimension_name():
    with pytest.raises(WeightedScorecardError):
        Dimension("", 50)


# --- evaluation --------------------------------------------------------

def test_uniform_scores_give_uniform_total():
    scores = tuple(DimensionScore(d.name, 3) for d in DIMS)
    rep = evaluate(SC, scores)
    assert abs(rep.weighted_total - 3.0) < 1e-9


def test_varied_scores_weighted_total():
    scores = (
        DimensionScore("positioning", 5),
        DimensionScore("voice", 4),
        DimensionScore("visual", 3),
        DimensionScore("offer", 2),
        DimensionScore("evidence", 4),
        DimensionScore("enterprise", 3),
        DimensionScore("thought", 4),
        DimensionScore("pricing", 2),
    )
    rep = evaluate(SC, scores)
    expected = (5*20 + 4*15 + 3*15 + 2*12 + 4*12 + 3*10 + 4*10 + 2*6) / 100
    assert abs(rep.weighted_total - expected) < 1e-9


def test_asserted_score_capped():
    scores = tuple(DimensionScore(d.name, 5, proven=(d.name != "positioning"))
                   for d in DIMS)
    rep = evaluate(SC, scores)
    pos = [v for (s, v) in rep.scores if s.dimension == "positioning"][0]
    assert pos == ASSERTED_CAP


def test_proven_score_not_capped():
    scores = tuple(DimensionScore(d.name, 5, proven=True) for d in DIMS)
    rep = evaluate(SC, scores)
    assert all(v == 5 for (_, v) in rep.scores)


def test_asserted_low_score_unchanged():
    # a 2 that is asserted stays 2 (cap only applies above the cap).
    scores = tuple(DimensionScore(d.name, 2, proven=False) for d in DIMS)
    rep = evaluate(SC, scores)
    assert all(v == 2 for (_, v) in rep.scores)


def test_tension_reported_separately():
    tension = (TensionScore("memorability", 4), TensionScore("credibility", 2))
    scores = tuple(DimensionScore(d.name, 3) for d in DIMS)
    rep = evaluate(SC, scores, tension=tension)
    assert [(t.pole, t.value) for t in rep.tension] == [
        ("memorability", 4), ("credibility", 2)]
    # tension not folded into the total
    assert abs(rep.weighted_total - 3.0) < 1e-9


def test_empty_tension_ok():
    scores = tuple(DimensionScore(d.name, 3) for d in DIMS)
    rep = evaluate(SC, scores, tension=())
    assert rep.tension == ()


def test_dimension_scores_accessible():
    scores = tuple(DimensionScore(d.name, 4) for d in DIMS)
    rep = evaluate(SC, scores)
    assert len(rep.dimension_scores) == 8


# --- errors ------------------------------------------------------------

def test_unknown_dimension():
    with pytest.raises(WeightedScorecardError):
        evaluate(SC, (DimensionScore("nope", 3),))


def test_bad_score_value():
    with pytest.raises(WeightedScorecardError):
        DimensionScore("positioning", 6)
    with pytest.raises(WeightedScorecardError):
        DimensionScore("positioning", 0)


def test_bad_tension_value():
    with pytest.raises(WeightedScorecardError):
        TensionScore("x", 9)


def test_empty_scores():
    with pytest.raises(WeightedScorecardError):
        evaluate(SC, ())


def test_bad_scorecard_type():
    with pytest.raises(WeightedScorecardError):
        evaluate("not-a-scorecard", (DimensionScore("positioning", 3),))

import unittest as _ut
class _ArenaTests(_ut.TestCase):
    pass
for _n,_f in list(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(_ArenaTests,_n,lambda self,_f=_f:_f())
del _ut,_n,_f
