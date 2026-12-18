"""Tests for capri_runtime.production_audit (S381)."""

import dataclasses

import pytest

from capri_runtime.production_audit import (
    HARD_CAP_69_FLAGS,
    HARD_CAP_84_FLAGS,
    RISK_LENSES,
    SCORING_BANDS,
    apply_caps,
    audit_production,
    classify_lens,
    format_report,
    score_band,
)


class TestClassifyLens:
    def test_security_auth(self):
        assert classify_lens("are secrets kept out of the client bundle") == "security_auth"

    def test_data_integrity(self):
        assert classify_lens("do migrations run forward cleanly") == "data_integrity"

    def test_payments_webhooks(self):
        assert classify_lens("are webhook signatures verified") == "payments_webhooks"

    def test_operations(self):
        assert classify_lens("can the app start from a clean checkout") == "operations"

    def test_user_experience(self):
        assert classify_lens("are forms usable on mobile") == "user_experience"

    def test_default_operations(self):
        assert classify_lens("something unrelated") == "operations"


class TestScoreBand:
    def test_strong(self):
        assert score_band(90) == "Strong"
        assert score_band(85) == "Strong"

    def test_launchable(self):
        assert score_band(80) == "Launchable With Caveats"
        assert score_band(70) == "Launchable With Caveats"

    def test_risky(self):
        assert score_band(60) == "Risky"
        assert score_band(50) == "Risky"

    def test_blocked(self):
        assert score_band(30) == "Blocked"
        assert score_band(0) == "Blocked"


class TestApplyCaps:
    def test_no_caps(self):
        assert apply_caps(95, [], []) == 95

    def test_cap69(self):
        assert apply_caps(95, ["auth_missing"], []) == 69

    def test_cap84(self):
        assert apply_caps(95, [], ["ci_not_green"]) == 84

    def test_below_cap(self):
        assert apply_caps(50, ["secrets_exposed"], []) == 50

    def test_cap69_wins_over_84(self):
        assert apply_caps(90, ["no_rollback_path"], ["ci_not_green"]) == 69


class TestAudit:
    def test_capped_audit(self):
        audit = audit_production(
            base_score=76,
            cap69_flags=["webhooks_not_idempotent"],
            blockers=["Add idempotency for checkout.session.completed"],
            high_value_fixes=["Add a health check"],
        )
        assert audit.score == 69
        assert audit.band == "Risky"
        text = format_report(audit)
        assert "Production audit: 69/100, Risky." in text
        assert "Blockers:" in text
        assert "Add idempotency" in text

    def test_strong_audit(self):
        audit = audit_production(base_score=92)
        assert audit.score == 92
        assert audit.band == "Strong"
        assert "Production audit: 92/100, Strong." in format_report(audit)


class TestConstants:
    def test_tables_populated(self):
        assert len(RISK_LENSES) == 5
        assert len(SCORING_BANDS) == 4
        assert len(HARD_CAP_69_FLAGS) == 5
        assert len(HARD_CAP_84_FLAGS) == 2


class TestFrozen:
    def test_audit_frozen(self):
        audit = audit_production(base_score=80)
        with pytest.raises(dataclasses.FrozenInstanceError):
            audit.score = 50
