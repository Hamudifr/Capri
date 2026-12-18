"""Tests for capri_runtime.yoruba_localization (S369: yoruba-localization-testing)."""

import dataclasses

import pytest

from capri_runtime.yoruba_localization import (
    LOCALE_EN,
    LOCALE_YO,
    YORUBA_CHARS,
    LocalizationFinding,
    audit_localization,
    check_fallback,
    classify_text,
    format_report,
    has_yoruba_diacritics,
    normalize_text,
    same_normalized_text,
    translate,
    validate_placeholders,
)

DICTS = {
    "yo": {"welcome": "Ẹ káàbọ̀"},
    "en": {"welcome": "Welcome", "logout": "Log out"},
}


class TestNormalize:
    def test_nfc_equivalence(self):
        assert same_normalized_text("ẹ́", "ẹ́") is True

    def test_distinct_letters(self):
        assert same_normalized_text("ẹ", "e") is False

    def test_normalize_text(self):
        assert normalize_text("ẹ́") == normalize_text("ẹ́")


class TestDiacritics:
    def test_detects_yoruba(self):
        assert has_yoruba_diacritics("Ẹ káàbọ̀") is True

    def test_no_yoruba(self):
        assert has_yoruba_diacritics("hello world") is False

    def test_single_char(self):
        assert has_yoruba_diacritics("ẹ") is True

    def test_char_set(self):
        assert "ẹ" in YORUBA_CHARS and "ọ" in YORUBA_CHARS and "ṣ" in YORUBA_CHARS


class TestClassify:
    def test_yoruba(self):
        assert classify_text("Ẹ káàbọ̀") == LOCALE_YO

    def test_english(self):
        assert classify_text("hello world") == LOCALE_EN

    def test_mixed(self):
        assert classify_text("Ẹ káàbọ̀ app") == "mixed"

    def test_yoruba_with_short_ascii_not_mixed(self):
        # Yoruba uses Latin letters; short ASCII tokens do not imply mixed.
        assert classify_text("Ẹ káàbọ̀") == LOCALE_YO


class TestTranslate:
    def test_yoruba_lookup(self):
        assert translate("yo", "welcome", DICTS) == "Ẹ káàbọ̀"

    def test_english_fallback(self):
        assert translate("yo", "logout", DICTS) == "Log out"

    def test_english_locale(self):
        assert translate("en", "welcome", DICTS) == "Welcome"

    def test_missing_returns_key(self):
        assert translate("yo", "missing", DICTS) == "missing"


class TestFallback:
    def test_no_fallback(self):
        assert check_fallback("welcome", DICTS) is False

    def test_fallback(self):
        assert check_fallback("logout", DICTS) is True


class TestPlaceholders:
    def test_present(self):
        assert validate_placeholders("Hello {name}", ["name"]) == []

    def test_missing(self):
        assert validate_placeholders("Hello {name}", ["name", "age"]) == ["age"]

    def test_none(self):
        assert validate_placeholders("No placeholders", ["name"]) == ["name"]


class TestAudit:
    def test_missing_translation_and_placeholder(self):
        findings = audit_localization(
            ["welcome", "logout"], DICTS, expected_fields={"welcome": ["name"]}
        )
        checks = [(f.key, f.check) for f in findings]
        assert ("logout", "missing_translation") in checks
        assert ("welcome", "placeholder_missing") in checks

    def test_tone_stripped(self):
        dicts = {"yo": {"greet": "e ni"}, "en": {"greet": "ẹ́ ni"}}
        findings = audit_localization(["greet"], dicts)
        assert any(f.check == "tone_stripped" and f.severity == "HIGH" for f in findings)

    def test_clean_no_findings(self):
        dicts = {
            "yo": {"welcome": "Ẹ káàbọ̀ {name}"},
            "en": {"welcome": "Welcome {name}"},
        }
        findings = audit_localization(["welcome"], dicts, expected_fields={"welcome": ["name"]})
        assert findings == []


class TestFormatReport:
    def test_structure(self):
        findings = audit_localization(["logout"], DICTS)
        text = format_report(findings)
        assert "Yoruba Localization Audit" in text
        assert "Findings" in text
        assert "logout" in text
        assert "fluent Yoruba review" in text

    def test_empty(self):
        text = format_report([])
        assert "No localization findings" in text


class TestFrozen:
    def test_finding_frozen(self):
        f = LocalizationFinding("k", "check", "detail")
        with pytest.raises(dataclasses.FrozenInstanceError):
            f.severity = "HIGH"
