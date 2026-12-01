"""i18n-sync locale key drift detection - deterministic.

ECC's ``i18n-sync`` skill translates and synchronizes application JSON locale
files, using source-key usage to identify **missing and stale translations**
before reviewing or applying a patch. Its buildable core is the **locale key
drift detection**: compare a reference (source) locale's keys and values against
a target locale to find keys that are **missing** (in the reference but not the
target), **extra** (in the target but not the reference - orphans), and
**stale** (present in both but with a changed source value, needing review).

This module turns that into a deterministic model. `sync_locales` takes a
reference locale (a mapping of key -> source value) and a target locale (a
mapping of key -> translated value) and returns a `LocaleDiff` with the missing
keys (reference keys absent from the target, in reference order), the extra keys
(target keys absent from the reference, in target order), the stale keys (present
in both but with differing values, in reference order), and the unchanged count.
`sync_report` takes the reference and a mapping of locale -> locale dict and
returns a `SyncReport` with the per-locale diffs and an overall `in_sync` flag
(True only when every locale has no missing, no extra, and no stale keys).

The point is that "which translations are missing, orphaned, or stale?" becomes
a computed drift report rather than a manual diff. Deterministic, offline,
stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class I18nSyncError(ValueError):
    """i18n-sync input violates the contract."""


def _locale(value, label):
    if type(value) is not dict:
        raise I18nSyncError(f"{label} must be a dict of key -> value")
    for k, v in value.items():
        if type(k) is not str:
            raise I18nSyncError(f"{label} keys must be strings")
        if contains_surrogate(k):
            raise I18nSyncError(f"{label} key contains invalid Unicode")
        if type(v) is not str:
            raise I18nSyncError(f"{label} values must be strings")


@dataclass(frozen=True, slots=True)
class LocaleDiff:
    """The drift between a reference locale and one target locale."""

    locale: str
    missing: tuple
    extra: tuple
    stale: tuple
    unchanged_count: int

    @property
    def is_clean(self) -> bool:
        return not self.missing and not self.extra and not self.stale


@dataclass(frozen=True, slots=True)
class SyncReport:
    """The drift report across all target locales."""

    diffs: tuple
    in_sync: bool

    @property
    def locales_in_sync(self) -> tuple:
        return tuple(d.locale for d in self.diffs if d.is_clean)

    @property
    def locales_drifted(self) -> tuple:
        return tuple(d.locale for d in self.diffs if not d.is_clean)


def sync_locales(reference, target, locale="target") -> LocaleDiff:
    """Diff a target locale against a reference locale."""
    if type(reference) is not dict:
        raise I18nSyncError("reference must be a dict of key -> value")
    _locale(reference, "reference")
    _locale(target, "target")
    if type(locale) is not str or not locale:
        raise I18nSyncError("locale must be a non-empty string")

    ref_keys = set(reference)
    tgt_keys = set(target)
    missing = tuple(k for k in reference if k not in tgt_keys)
    extra = tuple(k for k in target if k not in ref_keys)
    stale = tuple(k for k in reference
                  if k in tgt_keys and target[k] != reference[k])
    unchanged_count = sum(
        1 for k in reference if k in tgt_keys and target[k] == reference[k])
    return LocaleDiff(locale, missing, extra, stale, unchanged_count)


def sync_report(reference, targets) -> SyncReport:
    """Diff every target locale against the reference."""
    if type(reference) is not dict:
        raise I18nSyncError("reference must be a dict of key -> value")
    _locale(reference, "reference")
    if type(targets) is not dict:
        raise I18nSyncError("targets must be a dict of locale -> dict")
    diffs = []
    for locale, locale_dict in targets.items():
        if type(locale) is not str or not locale:
            raise I18nSyncError("locale names must be non-empty strings")
        diffs.append(sync_locales(reference, locale_dict, locale))
    in_sync = all(d.is_clean for d in diffs)
    return SyncReport(tuple(diffs), in_sync)
