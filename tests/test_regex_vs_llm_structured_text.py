"""Tests for capri_runtime.regex_vs_llm_structured_text (S355)."""
import pytest

from capri_runtime.regex_vs_llm_structured_text import (
    ParsedItem,
    ConfidenceFlag,
    parse_structured_text,
    score_confidence,
    identify_low_confidence,
    choose_approach,
    clean_text,
    process_document,
    pipeline_metrics,
)

SAMPLE = """1. What is 2 plus 2?
A. 3
B. 4
C. 5
D. 6
Answer: B
2. Capital of France?
A. London
B. Paris
C. Berlin
D. Madrid
Answer: B
"""


# --- regex parsing --------------------------------------------------

def test_parse_extracts_items():
    items = parse_structured_text(SAMPLE)
    assert len(items) == 2
    assert items[0].id == "1"
    assert items[0].text == "What is 2 plus 2?"
    assert items[0].choices == ("3", "4", "5", "6")
    assert items[0].answer == "B"
    assert items[1].answer == "B"


def test_parse_empty():
    assert parse_structured_text("no items here") == []


def test_parsed_item_default_confidence():
    items = parse_structured_text(SAMPLE)
    assert items[0].confidence == 1.0


# --- confidence scoring --------------------------------------------

def test_score_confidence_clean():
    items = parse_structured_text(SAMPLE)
    flag = score_confidence(items[0])
    assert flag.item_id == "1"
    assert flag.score == 1.0
    assert flag.reasons == ()


def test_score_confidence_few_choices():
    item = ParsedItem(id="1", text="a sufficiently long question text",
                      choices=("x", "y"), answer="A")
    flag = score_confidence(item)
    assert flag.score == pytest.approx(0.7)
    assert flag.reasons == ("few_choices",)


def test_score_confidence_missing_answer():
    item = ParsedItem(id="1", text="a sufficiently long question text",
                      choices=("x", "y", "z"), answer="")
    flag = score_confidence(item)
    assert flag.score == pytest.approx(0.5)
    assert flag.reasons == ("missing_answer",)


def test_score_confidence_short_text():
    item = ParsedItem(id="1", text="tiny", choices=("x", "y", "z"), answer="A")
    flag = score_confidence(item)
    assert flag.score == pytest.approx(0.8)
    assert flag.reasons == ("short_text",)


def test_score_confidence_all_penalties_clamped():
    item = ParsedItem(id="1", text="tiny", choices=("x", "y"), answer="")
    flag = score_confidence(item)
    assert flag.score == 0.0
    assert flag.reasons == ("few_choices", "missing_answer", "short_text")


def test_identify_low_confidence():
    items = parse_structured_text(SAMPLE)
    assert identify_low_confidence(items, 0.95) == []
    bad = ParsedItem(id="3", text="tiny", choices=("x", "y"), answer="")
    low = identify_low_confidence([items[0], bad], 0.95)
    assert [f.item_id for f in low] == ["3"]


def test_identify_low_confidence_threshold():
    item = ParsedItem(id="1", text="a sufficiently long question text",
                      choices=("x", "y"), answer="A")
    # score 0.7: below 0.95, above 0.5
    assert len(identify_low_confidence([item], 0.95)) == 1
    assert identify_low_confidence([item], 0.5) == []


# --- decision framework --------------------------------------------

def test_choose_approach_regex_first():
    assert choose_approach(True, True, 0.95) == "regex_first"
    assert choose_approach(True, True, 0.91) == "regex_first"


def test_choose_approach_llm_direct():
    assert choose_approach(True, True, 0.5) == "llm_direct"
    assert choose_approach(False, True, 0.95) == "llm_direct"
    assert choose_approach(True, False, 0.95) == "llm_direct"


# --- text cleaning --------------------------------------------------

def test_clean_text_removes_page_numbers():
    dirty = "Page 1\n1. What is 2 plus 2?\n\n42\nA. 3\nB. 4\nC. 5\nD. 6\nAnswer: B\nPage 2\n"
    cleaned = clean_text(dirty)
    assert "Page 1" not in cleaned
    assert "Page 2" not in cleaned
    assert "42" not in cleaned.splitlines()
    assert "1. What is 2 plus 2?" in cleaned


def test_clean_text_keeps_content():
    content = "1. Question\nA. a\nB. b\nAnswer: A\n"
    # clean_text re-joins the kept lines, so a trailing newline is normalized.
    assert clean_text(content) == content.rstrip("\n")


# --- hybrid pipeline ------------------------------------------------

def test_process_document_no_validator():
    out = process_document(SAMPLE)
    assert len(out) == 2
    assert out[0].answer == "B"


def test_process_document_validates_only_low_confidence():
    content = """1. hi
A. a
B. b
Answer: A
2. What is a long enough question text here?
A. x
B. y
C. z
Answer: A
"""
    calls = []

    def validator(item, content):
        calls.append(item.id)
        return ParsedItem(item.id, item.text, item.choices, "Z", 1.0)

    out = process_document(content, llm_validator=validator, confidence_threshold=0.95)
    assert calls == ["1"]
    assert out[0].answer == "Z"
    assert out[1].answer == "A"


def test_process_document_no_flagged_skips_validator():
    calls = []

    def validator(item, content):
        calls.append(item.id)
        return item

    out = process_document(SAMPLE, llm_validator=validator)
    assert calls == []
    assert len(out) == 2


# --- metrics / immutability ----------------------------------------

def test_pipeline_metrics():
    items = parse_structured_text(SAMPLE)
    m = pipeline_metrics(items, identify_low_confidence(items, 0.95))
    assert m["total_items"] == 2
    assert m["low_confidence_count"] == 0
    assert m["regex_success_rate"] == 1.0
    assert m["llm_calls"] == 0


def test_pipeline_metrics_with_low_confidence():
    items = parse_structured_text(SAMPLE)
    bad = ParsedItem(id="3", text="tiny", choices=("x", "y"), answer="")
    low = identify_low_confidence([items[0], bad], 0.95)
    m = pipeline_metrics([items[0], bad], low)
    assert m["total_items"] == 2
    assert m["low_confidence_count"] == 1
    assert m["regex_success_rate"] == pytest.approx(0.5)
    assert m["llm_calls"] == 1


def test_parsed_item_is_frozen():
    item = ParsedItem(id="1", text="text", choices=("a",), answer="A")
    with pytest.raises(Exception):
        item.answer = "B"
