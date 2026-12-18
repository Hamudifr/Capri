"""Tests for capri_runtime.i18n_sync (S342)."""
import pytest

from capri_runtime.i18n_sync import (
    I18nSyncError, sync_locales, sync_report,
)

REF = {"home.title": "Home", "home.cta": "Get started", "nav.about": "About"}


# --- sync_locales ----------------------------------------------------

def test_missing_extra_stale():
    target = {"home.title": "Home", "nav.about": "Über uns", "extra.key": "x"}
    d = sync_locales(REF, target, "de")
    assert d.missing == ("home.cta",)
    assert d.extra == ("extra.key",)
    assert d.stale == ("nav.about",)
    assert d.unchanged_count == 1
    assert not d.is_clean


def test_clean_locale():
    d = sync_locales(REF, dict(REF), "fr")
    assert d.is_clean
    assert d.missing == () and d.extra == () and d.stale == ()


def test_only_missing():
    d = sync_locales(REF, {"home.title": "Home"}, "es")
    assert d.missing == ("home.cta", "nav.about")
    assert d.extra == () and d.stale == ()


def test_only_extra():
    d = sync_locales(REF, {"orphan": "x"}, "it")
    assert d.extra == ("orphan",)
    assert d.missing == ("home.title", "home.cta", "nav.about")


def test_stale_preserves_reference_order():
    ref = {"a": "1", "b": "2", "c": "3"}
    tgt = {"a": "1", "b": "changed", "c": "3"}
    d = sync_locales(ref, tgt, "x")
    assert d.stale == ("b",)


def test_unchanged_count():
    d = sync_locales(REF, {"home.title": "Home"}, "x")
    assert d.unchanged_count == 1


def test_bad_reference():
    with pytest.raises(I18nSyncError):
        sync_locales("not-a-dict", {})


def test_bad_target_value():
    with pytest.raises(I18nSyncError):
        sync_locales({"a": "1"}, {"a": 2})


def test_bad_target_key():
    with pytest.raises(I18nSyncError):
        sync_locales({"a": "1"}, {1: "x"})


def test_bad_locale_name():
    with pytest.raises(I18nSyncError):
        sync_locales({"a": "1"}, {}, "")


# --- sync_report ----------------------------------------------------

def test_report_mixed():
    target = {"home.title": "Home", "nav.about": "Über uns", "extra.key": "x"}
    rep = sync_report(REF, {"de": target, "fr": dict(REF)})
    assert rep.in_sync is False
    assert rep.locales_drifted == ("de",)
    assert rep.locales_in_sync == ("fr",)


def test_report_all_in_sync():
    rep = sync_report(REF, {"fr": dict(REF), "es": dict(REF)})
    assert rep.in_sync is True
    assert rep.locales_drifted == ()


def test_report_all_drifted():
    rep = sync_report(REF, {"de": {}, "fr": {}})
    assert rep.in_sync is False
    assert rep.locales_drifted == ("de", "fr")


def test_report_empty_targets():
    rep = sync_report(REF, {})
    assert rep.in_sync is True
    assert rep.diffs == ()


def test_report_bad_targets():
    with pytest.raises(I18nSyncError):
        sync_report({"a": "1"}, "not-targets")


def test_report_bad_locale_name():
    with pytest.raises(I18nSyncError):
        sync_report({"a": "1"}, {"": {}})


def test_report_bad_reference():
    with pytest.raises(I18nSyncError):
        sync_report("not-a-dict", {})
