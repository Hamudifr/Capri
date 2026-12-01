"""Tests for capri_runtime.architecture_decision_records (S324)."""
import pytest

from capri_runtime.architecture_decision_records import (
    ADR, ADRStore, AdrStoreError, AdrStatus,
)


def adr(n, title, status=AdrStatus.PROPOSED):
    return ADR(n, title, status=status)


# --- lifecycle ---------------------------------------------------------

def test_add_and_accept_current():
    s = ADRStore()
    s.add(adr(1, "Use PostgreSQL"))
    s.accept(1)
    assert [a.number for a in s.current()] == [1]
    assert s.current_decision().number == 1


def test_supersede_moves_current():
    s = ADRStore()
    s.add(adr(1, "Use PostgreSQL"))
    s.accept(1)
    s.add(adr(2, "Use PostgreSQL with read replicas"))
    s.accept(2)
    s.supersede(1, 2)
    assert s.get(1).status == AdrStatus.SUPERSEDED
    assert s.get(1).superseded_by == 2
    assert [a.number for a in s.current()] == [2]
    assert s.current_decision().number == 2


def test_deprecate_removes_from_current():
    s = ADRStore()
    s.add(adr(3, "Use MongoDB"))
    s.accept(3)
    s.deprecate(3)
    assert 3 not in [a.number for a in s.current()]


def test_no_accepted_current_decision_none():
    s = ADRStore()
    s.add(adr(1, "Proposed only"))
    assert s.current() == ()
    assert s.current_decision() is None


def test_current_ordered_by_number():
    s = ADRStore()
    for n in (5, 2, 9):
        s.add(adr(n, f"ADR-{n}"))
        s.accept(n)
    assert [a.number for a in s.current()] == [2, 5, 9]
    assert s.current_decision().number == 9


# --- store bookkeeping -------------------------------------------------

def test_get_and_count():
    s = ADRStore()
    s.add(adr(1, "A"))
    assert s.count == 1
    assert s.get(1).title == "A"
    assert s.get(99) is None


def test_adrs_view():
    s = ADRStore()
    s.add(adr(1, "A"))
    s.add(adr(2, "B"))
    assert [a.number for a in s.adrs] == [1, 2]


def test_bounded_fifo_eviction():
    s = ADRStore(max_adrs=2)
    for n in range(1, 5):
        s.add(adr(n, f"ADR-{n}"))
    assert s.count == 2
    assert [a.number for a in s.adrs] == [3, 4]


def test_supersede_keeps_ordering():
    s = ADRStore()
    s.add(adr(1, "A"))
    s.add(adr(2, "B"))
    s.accept(2)
    s.supersede(1, 2)
    assert s.get(1).status == AdrStatus.SUPERSEDED
    # ordering list still holds both
    assert [a.number for a in s.adrs] == [1, 2]


# --- errors ------------------------------------------------------------

def test_duplicate_number():
    s = ADRStore()
    s.add(adr(1, "A"))
    with pytest.raises(AdrStoreError):
        s.add(adr(1, "B"))


def test_accept_non_proposed():
    s = ADRStore()
    s.add(adr(1, "A"))
    s.accept(1)
    with pytest.raises(AdrStoreError):
        s.accept(1)  # already accepted


def test_supersede_requires_existing():
    s = ADRStore()
    s.add(adr(1, "A"))
    with pytest.raises(AdrStoreError):
        s.supersede(9, 1)   # old missing
    with pytest.raises(AdrStoreError):
        s.supersede(1, 99)  # new missing


def test_supersede_self_and_repeat():
    s = ADRStore()
    s.add(adr(1, "A"))
    s.add(adr(2, "B"))
    with pytest.raises(AdrStoreError):
        s.supersede(1, 1)
    s.supersede(1, 2)
    with pytest.raises(AdrStoreError):
        s.supersede(1, 2)  # already superseded


def test_bad_adr():
    with pytest.raises(AdrStoreError):
        ADR(0, "bad")
    with pytest.raises(AdrStoreError):
        ADR(1, "")
    with pytest.raises(AdrStoreError):
        ADR(1, "x", status="bogus")
    with pytest.raises(AdrStoreError):
        ADR(1, "x", status=AdrStatus.SUPERSEDED)  # no superseded_by link


def test_bad_store():
    with pytest.raises(AdrStoreError):
        ADRStore(max_adrs=0)
    with pytest.raises(AdrStoreError):
        ADRStore(max_adrs=600)


def test_add_wrong_type():
    s = ADRStore()
    with pytest.raises(AdrStoreError):
        s.add("not-an-adr")
