"""Tests for capri_runtime.research_ops (S366: research-ops)."""

import pytest

from capri_runtime.research_ops import (
    EVIDENCE_FACT,
    EVIDENCE_INFERENCE,
    EVIDENCE_RECOMMENDATION,
    EVIDENCE_TYPES,
    EVIDENCE_USER,
    LANE_COMPARISON,
    LANE_ENRICHMENT,
    LANE_FACTUAL,
    LANE_MONITORING,
    LANES,
    MaterialItem,
    QuestionType,
    ResearchReport,
    classify_question,
    format_report,
    label_claim,
    normalize_material,
    research_report,
    select_lane,
    should_monitor,
    verify_report,
)


class TestClassifyQuestion:
    def test_factual(self):
        assert classify_question("What is the latest version?").lane == LANE_FACTUAL

    def test_comparison(self):
        assert classify_question("Compare React and Vue.").lane == LANE_COMPARISON

    def test_comparison_vs(self):
        assert classify_question("X vs Y").lane == LANE_COMPARISON

    def test_enrichment(self):
        assert classify_question("Who should I talk to for this?").lane == LANE_ENRICHMENT

    def test_monitoring(self):
        assert classify_question("Monitor this topic ongoing.").lane == LANE_MONITORING

    def test_returns_rationale(self):
        qt = classify_question("Compare A and B")
        assert isinstance(qt, QuestionType)
        assert qt.rationale

    def test_default_factual(self):
        assert classify_question("Some neutral ask").lane == LANE_FACTUAL


class TestNormalizeMaterial:
    def test_three_categories(self):
        items = normalize_material([
            "The server is nginx.",
            "The release date is unknown?",
            "A plain observation without a verb of being.",
        ])
        cats = [i.category for i in items]
        assert cats == ["needs_verification", "open_question", "already_evidenced"]

    def test_question_is_open(self):
        items = normalize_material(["What is the release date?"])
        assert items[0].category == "open_question"

    def test_citation_is_needs_verification(self):
        items = normalize_material(["According to the report, X is Y."])
        assert items[0].category == "needs_verification"

    def test_empty_skipped(self):
        items = normalize_material(["", "The server is nginx."])
        assert len(items) == 1

    def test_returns_material_items(self):
        items = normalize_material(["The server is nginx."])
        assert isinstance(items[0], MaterialItem)


class TestLabelClaim:
    def test_fact(self):
        assert label_claim("X is Y", "fact") == EVIDENCE_FACT

    def test_user(self):
        assert label_claim("X is Y", "user") == EVIDENCE_USER

    def test_inference(self):
        assert label_claim("X might be Y", "inference") == EVIDENCE_INFERENCE

    def test_recommendation(self):
        assert label_claim("Do X next", "recommendation") == EVIDENCE_RECOMMENDATION

    def test_unlabeled_claim_defaults_fact(self):
        assert label_claim("X is Y", "unknown") == EVIDENCE_FACT

    def test_unlabeled_nonclaim_defaults_inference(self):
        assert label_claim("maybe something", "unknown") == EVIDENCE_INFERENCE

    def test_evidence_types(self):
        assert set(EVIDENCE_TYPES) == {
            EVIDENCE_FACT, EVIDENCE_USER, EVIDENCE_INFERENCE, EVIDENCE_RECOMMENDATION
        }


class TestSelectLane:
    def test_factual(self):
        assert select_lane(LANE_FACTUAL) == "exa-search"

    def test_comparison(self):
        assert select_lane(LANE_COMPARISON) == "deep-research"

    def test_enrichment(self):
        assert select_lane(LANE_ENRICHMENT) == "lead-intelligence"

    def test_monitoring(self):
        assert select_lane(LANE_MONITORING) == "deep-research"


class TestShouldMonitor:
    def test_keyword(self):
        assert should_monitor("Monitor this topic") is True

    def test_recurrence_flag(self):
        assert should_monitor("Plain question", recurrence=True) is True

    def test_plain_question(self):
        assert should_monitor("What is X") is False


class TestReport:
    def test_research_report(self):
        report = research_report(
            "Compare option A and B",
            evidence=["A is fast", "B is slow"],
            inference=["A wins on speed"],
            recommendation="Choose A",
        )
        assert report.question_type == LANE_COMPARISON
        assert report.evidence == ("A is fast", "B is slow")
        assert report.inference == ("A wins on speed",)

    def test_format_report_structure(self):
        report = research_report("What is X", evidence=["fact"], inference=[], recommendation="see X")
        text = format_report(report)
        assert "QUESTION TYPE" in text
        assert "EVIDENCE" in text
        assert "INFERENCE" in text
        assert "RECOMMENDATION" in text
        assert "see X" in text

    def test_format_report_monitor_note(self):
        report = research_report("Monitor X", evidence=[], inference=[], recommendation="watch", monitor=True)
        assert "should become a monitor" in format_report(report)

    def test_format_report_empty_sections(self):
        report = research_report("What is X", evidence=[], inference=[], recommendation="x")
        text = format_report(report)
        assert "(none)" in text


class TestVerifyReport:
    def test_clean_report(self):
        report = research_report("Compare A and B", ["a"], [], "Choose A")
        assert verify_report(report, "Compare A and B") == []

    def test_freshness_missing_dates(self):
        report = research_report("What is the latest news", ["fact"], [], "see news")
        probs = verify_report(report, "What is the latest news")
        assert any("dates" in p for p in probs)

    def test_freshness_with_dates_passes(self):
        report = research_report(
            "What is the latest news", ["fact"], [], "see news", dates=["2026-11-26"]
        )
        assert verify_report(report, "What is the latest news") == []

    def test_monitor_mismatch(self):
        report = research_report("What is X", ["fact"], [], "answer", monitor=True)
        probs = verify_report(report, "What is X")
        assert any("monitor" in p for p in probs)

    def test_comparison_missing_recommendation(self):
        report = research_report("Compare A and B", ["a"], [], "")
        probs = verify_report(report, "Compare A and B")
        assert any("recommendation" in p for p in probs)

    def test_invalid_question_type(self):
        report = ResearchReport(
            question_type="bogus", evidence=(), inference=(), recommendation="x"
        )
        probs = verify_report(report)
        assert any("invalid question type" in p for p in probs)


class TestConstants:
    def test_lanes(self):
        assert set(LANES) == {
            LANE_FACTUAL, LANE_COMPARISON, LANE_ENRICHMENT, LANE_MONITORING
        }


class TestFrozen:
    def test_report_frozen(self):
        report = research_report("What is X", ["a"], [], "b")
        with pytest.raises(Exception):
            report.recommendation = "changed"
