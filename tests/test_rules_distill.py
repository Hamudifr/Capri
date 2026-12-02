"""Tests for capri_runtime.rules_distill (S364: rules-distill)."""

import pytest

from capri_runtime.rules_distill import (
    VERDICT_ALREADY_COVERED,
    VERDICT_APPEND,
    VERDICT_NEW_FILE,
    VERDICT_NEW_SECTION,
    VERDICT_REVISE,
    VERDICT_TOO_SPECIFIC,
    VERDICTS,
    Candidate,
    DistillationReport,
    assign_verdict,
    candidate_id,
    dedupe_candidates,
    distillation_report,
    extraction_criteria,
    merge_batches,
    validate_candidate,
)


def _candidate(principle="Do X.", evidence=("skill-a", "skill-b"), verdict=VERDICT_APPEND, **kw):
    return Candidate(
        principle=principle, evidence=evidence, violation_risk="risk", verdict=verdict, **kw
    )


class TestExtractionCriteria:
    def test_returns_four_criteria(self):
        crit = extraction_criteria()
        assert len(crit) == 4
        assert "appears_in_2plus_skills" in crit

    def test_includes_actionable_and_violation(self):
        crit = extraction_criteria()
        assert "actionable_behavior_change" in crit
        assert "clear_violation_risk" in crit
        assert "not_already_in_rules" in crit


class TestValidateCandidate:
    def test_all_pass(self):
        v = validate_candidate(
            "Always sanitize LLM output before storing it.",
            ["skill-a", "skill-b"],
            "Injection accumulates.",
        )
        assert v == {
            "appears_in_2plus_skills": True,
            "actionable_behavior_change": True,
            "clear_violation_risk": True,
            "not_already_in_rules": True,
        }

    def test_single_skill_fails_2plus(self):
        v = validate_candidate("Do X.", ["skill-a"], "risk")
        assert v["appears_in_2plus_skills"] is False

    def test_no_evidence_fails_2plus(self):
        v = validate_candidate("Do X.", [], "risk")
        assert v["appears_in_2plus_skills"] is False

    def test_not_actionable_fails(self):
        v = validate_candidate("X is important.", ["a", "b"], "risk")
        assert v["actionable_behavior_change"] is False

    def test_actionable_verbs(self):
        for phrasing in ("Do X", "Don't do Y", "Never store Z", "Always check"):
            v = validate_candidate(phrasing, ["a", "b"], "risk")
            assert v["actionable_behavior_change"] is True, phrasing

    def test_empty_violation_risk_fails(self):
        v = validate_candidate("Do X.", ["a", "b"], "   ")
        assert v["clear_violation_risk"] is False

    def test_already_in_rules_flag(self):
        v = validate_candidate("Do X.", ["a", "b"], "risk", already_in_rules=True)
        assert v["not_already_in_rules"] is False


class TestAssignVerdict:
    def test_all_criteria_pass_returns_append(self):
        v = {k: True for k in extraction_criteria()}
        assert assign_verdict(v) == VERDICT_APPEND

    def test_too_specific_short_circuits(self):
        v = {k: True for k in extraction_criteria()}
        assert assign_verdict(v, too_specific=True) == VERDICT_TOO_SPECIFIC

    def test_already_covered_short_circuits(self):
        v = {k: True for k in extraction_criteria()}
        assert assign_verdict(v, already_covered=True) == VERDICT_ALREADY_COVERED

    def test_failing_criterion_returns_too_specific(self):
        v = dict.fromkeys(extraction_criteria(), True)
        v["appears_in_2plus_skills"] = False
        assert assign_verdict(v) == VERDICT_TOO_SPECIFIC

    def test_all_verdicts_defined(self):
        assert set(VERDICTS) == {
            VERDICT_APPEND, VERDICT_REVISE, VERDICT_NEW_SECTION, VERDICT_NEW_FILE,
            VERDICT_ALREADY_COVERED, VERDICT_TOO_SPECIFIC,
        }


class TestCandidateId:
    def test_kebab_case(self):
        assert candidate_id("Treat LLM output as untrusted") == (
            "treat-llm-output-as-untrusted"
        )

    def test_collapses_repeated_separators(self):
        assert candidate_id("Define  explicit  stop conditions!!") == (
            "define-explicit-stop-conditions"
        )

    def test_empty_falls_back(self):
        assert candidate_id("!!!") == "unnamed"


class TestDedupeCandidates:
    def test_same_principle_merged(self):
        c1 = _candidate("Do X.", ("skill-a",))
        c2 = _candidate("do x.", ("skill-b",))  # same ID, case-insensitive
        deduped = dedupe_candidates([c1, c2])
        assert len(deduped) == 1
        assert set(deduped[0].evidence) == {"skill-a", "skill-b"}

    def test_distinct_principles_kept(self):
        c1 = _candidate("Do X.")
        c2 = _candidate("Do Y.")
        assert len(dedupe_candidates([c1, c2])) == 2

    def test_three_duplicates_merged(self):
        c1 = _candidate("Do X.", ("a",))
        c2 = _candidate("Do X.", ("b",))
        c3 = _candidate("Do X.", ("c",))
        deduped = dedupe_candidates([c1, c2, c3])
        assert len(deduped) == 1
        assert set(deduped[0].evidence) == {"a", "b", "c"}

    def test_preserves_order(self):
        c1 = _candidate("Do A.")
        c2 = _candidate("Do B.")
        c3 = _candidate("Do A.")  # dup of c1
        deduped = dedupe_candidates([c1, c2, c3])
        assert [c.principle for c in deduped] == ["Do A.", "Do B."]


class TestMergeBatches:
    def test_cross_batch_promoted(self):
        b1 = [_candidate("Do Y.", ("skill-a",))]
        b2 = [_candidate("Do Y.", ("skill-b",))]
        merged = merge_batches([b1, b2])
        assert len(merged) == 1
        assert set(merged[0].evidence) == {"skill-a", "skill-b"}

    def test_single_skill_total_dropped(self):
        b3 = [_candidate("Do Z.", ("skill-a",))]
        assert merge_batches([b3]) == []

    def test_empty_batches(self):
        assert merge_batches([]) == []

    def test_all_batches_empty(self):
        assert merge_batches([[], []]) == []


class TestDistillationReport:
    def test_summary_table(self):
        report = distillation_report(
            56,
            22,
            [
                _candidate("Do X.", target="security.md", verdict=VERDICT_APPEND),
                _candidate("Do Y.", verdict=VERDICT_TOO_SPECIFIC),
            ],
        )
        text = report.summary_table()
        assert "Rules Distillation Report" in text
        assert "Skills scanned: 56" in text
        assert "Rules: 22 files" in text
        assert "Candidates: 2" in text
        assert "security.md" in text
        assert "Too Specific" in text

    def test_table_has_header(self):
        report = distillation_report(1, 1, [_candidate()])
        text = report.summary_table()
        assert "| # | Principle | Verdict | Target | Confidence |" in text

    def test_empty_candidates(self):
        report = distillation_report(0, 0, [])
        text = report.summary_table()
        assert "Candidates: 0" in text

    def test_report_is_frozen_dataclass(self):
        report = distillation_report(1, 1, [_candidate()])
        assert isinstance(report, DistillationReport)


class TestCandidateFrozen:
    def test_cannot_mutate(self):
        c = _candidate()
        with pytest.raises(Exception):
            c.verdict = VERDICT_REVISE
