"""Tests for capri_runtime.nodejs_keccak256_patterns (S559)."""

import dataclasses

import pytest

from capri_runtime.nodejs_keccak256_patterns import (
    AREA_HASH, AREA_ADDRESS, AREA_SIGN, AREA_SLOT, AREA_LIB, AREA_VALIDATE,
    ANTI_PATTERNS, PATTERN_AREAS, NodejsKeccak256Review, classify_pattern_area,
    detect_anti_pattern, format_review, review_nodejs_keccak256_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("keccak hashing hash", AREA_HASH),
    ("address derivation pubkey", AREA_ADDRESS),
    ("message signing eip-712", AREA_SIGN),
    ("storage slots mapping", AREA_SLOT),
    ("library selection ethers", AREA_LIB),
    ("input validation checksum", AREA_VALIDATE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_hash():
    assert classify_pattern_area("unrelated") == AREA_HASH


@pytest.mark.parametrize("area", [AREA_HASH, AREA_ADDRESS, AREA_SIGN, AREA_SLOT, AREA_LIB, AREA_VALIDATE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_HASH)


@pytest.mark.parametrize("anti,code", [
    ("sha3_instead", "use sha3-256 instead of keccak"),
    ("wrong_library", "use node crypto sha3 for ethereum crypto"),
    ("hardcoded_secret", "hardcode the private key in the code"),
    ("unverified_pubkey", "pubkey unverified"),
    ("pubkey_no_validation", "use an address without checksum validation"),
    ("no_selector_check", "skip the function selector check"),
    ("keccak_no_padding", "keccak without padding awareness"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "sha3_instead": "use keccak256, not sha3-256",
        "wrong_library": "choose ethers or viem for ethereum crypto",
        "hardcoded_secret": "read the private key from the environment",
        "unverified_pubkey": "verify the pubkey before deriving",
        "pubkey_no_validation": "validate the checksum address before use",
        "no_selector_check": "check the function selector before encoding",
        "keccak_no_padding": "pad the input before hashing with keccak",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_nodejs_keccak256_code("keccak hashing hash")
    assert isinstance(review, NodejsKeccak256Review)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_VALIDATE


def test_review_clean_code_no_anti_patterns():
    review = review_nodejs_keccak256_code("use keccak256, not sha3-256")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_nodejs_keccak256_code("use sha3-256 instead of keccak")
    text = format_review(review)
    assert "Node.js Keccak256 Review" in text
    assert review.area in text
    assert "sha3_instead" in text


def test_nodejs_keccak256_patterns_keccak_hashing_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_keccak_hashing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_keccak_hashing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_address_derivation_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_address_derivation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_address_derivation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_message_signing_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_message_signing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_message_signing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_storage_slots_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_storage_slots_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_storage_slots_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_library_selection_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_library_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_library_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_input_validation_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_input_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_input_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_anti_sha3_instead_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_anti_sha3_instead_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_anti_sha3_instead_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_anti_wrong_library_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_anti_wrong_library_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_anti_wrong_library_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_anti_hardcoded_secret_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_anti_hardcoded_secret_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_anti_hardcoded_secret_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_anti_unverified_pubkey_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_anti_unverified_pubkey_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_anti_unverified_pubkey_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_anti_pubkey_no_validation_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_anti_pubkey_no_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_anti_pubkey_no_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_anti_no_selector_check_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_anti_no_selector_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_anti_no_selector_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nodejs_keccak256_patterns_anti_keccak_no_padding_decision():
    import capri_runtime.nodejs_keccak256_patterns as m
    r1 = m.nodejs_keccak256_patterns_anti_keccak_no_padding_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nodejs_keccak256_patterns_anti_keccak_no_padding_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
