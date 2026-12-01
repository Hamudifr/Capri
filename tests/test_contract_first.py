"""Tests for capri_runtime.contract_first (S323)."""
import pytest

from capri_runtime.contract_first import (
    Contract, ContractFirstError, FieldSpec, FieldType, validate_payload,
)


def enum(*vs):
    return frozenset(vs)


ORDER = Contract("OrderSummary", (
    FieldSpec("id", FieldType.STRING, required=True),
    FieldSpec("status", FieldType.STRING, required=True,
              enum=enum("pending", "paid", "cancelled")),
    FieldSpec("total", FieldType.NUMBER, required=True, minimum=0),
    FieldSpec("cancellationReason", FieldType.STRING, nullable=True),
))


# --- valid / invalid ---------------------------------------------------

def test_valid_payload():
    r = validate_payload(
        {"id": "abc", "status": "paid", "total": 49.9,
         "cancellationReason": None}, ORDER)
    assert r.valid
    assert r.violations == ()


def test_missing_required():
    r = validate_payload({"status": "paid", "total": 1.0}, ORDER)
    assert not r.valid
    assert any(v.field == "id" and v.code == "missing" for v in r.violations)


def test_optional_missing_is_ok():
    r = validate_payload({"id": "abc", "status": "paid", "total": 1.0}, ORDER)
    assert r.valid


def test_wrong_type():
    r = validate_payload({"id": 123, "status": "paid", "total": 1.0}, ORDER)
    assert any(v.field == "id" and v.code == "type" for v in r.violations)


def test_null_not_allowed():
    r = validate_payload({"id": "abc", "status": None, "total": 1.0}, ORDER)
    assert any(v.field == "status" and v.code == "null_not_allowed" for v in r.violations)


def test_nullable_accepts_none():
    r = validate_payload(
        {"id": "abc", "status": "paid", "total": 1.0,
         "cancellationReason": None}, ORDER)
    assert r.valid


def test_enum_violation():
    r = validate_payload({"id": "abc", "status": "shipped", "total": 1.0}, ORDER)
    assert any(v.field == "status" and v.code == "enum" for v in r.violations)


def test_below_minimum():
    r = validate_payload({"id": "abc", "status": "paid", "total": -1.0}, ORDER)
    assert any(v.field == "total" and v.code == "minimum" for v in r.violations)


def test_above_maximum():
    c = Contract("T", (FieldSpec("n", FieldType.NUMBER, maximum=100.0),))
    r = validate_payload({"n": 150.0}, c)
    assert any(v.field == "n" and v.code == "maximum" for v in r.violations)


def test_multiple_violations_collected():
    r = validate_payload({"status": "shipped", "total": -5.0}, ORDER)
    codes = {(v.field, v.code) for v in r.violations}
    assert ("id", "missing") in codes
    assert ("status", "enum") in codes
    assert ("total", "minimum") in codes


def test_extra_fields_ignored():
    r = validate_payload(
        {"id": "abc", "status": "paid", "total": 1.0, "extra": 99}, ORDER)
    assert r.valid


# --- type strictness --------------------------------------------------

def test_bool_not_integer():
    c = Contract("BI", (FieldSpec("flag", FieldType.INTEGER),))
    r = validate_payload({"flag": True}, c)
    assert any(v.code == "type" for v in r.violations)


def test_bool_not_number():
    c = Contract("BN", (FieldSpec("n", FieldType.NUMBER),))
    assert validate_payload({"n": True}, c).valid is False


def test_int_is_number():
    c = Contract("BN", (FieldSpec("n", FieldType.NUMBER),))
    assert validate_payload({"n": 5}, c).valid


def test_string_is_not_number():
    c = Contract("BN", (FieldSpec("n", FieldType.NUMBER),))
    assert validate_payload({"n": "5"}, c).valid is False


# --- report / errors --------------------------------------------------

def test_by_field_grouping():
    r = validate_payload({"status": "shipped", "total": -1.0}, ORDER)
    assert r.by_field["status"] == ["enum"]
    assert r.by_field["total"] == ["minimum"]
    assert "id" in r.by_field


def test_required_names():
    assert ORDER.required_names == ("id", "status", "total")


def test_bad_payload_type():
    with pytest.raises(ContractFirstError):
        validate_payload("not-a-dict", ORDER)


def test_bad_contract_type():
    with pytest.raises(ContractFirstError):
        validate_payload({}, "not-a-contract")


def test_bad_contract():
    with pytest.raises(ContractFirstError):
        Contract("", (FieldSpec("a", FieldType.STRING),))
    with pytest.raises(ContractFirstError):
        Contract("c", ())
    with pytest.raises(ContractFirstError):
        Contract("c", (FieldSpec("a", FieldType.STRING),
                       FieldSpec("a", FieldType.STRING)))


def test_bad_field():
    with pytest.raises(ContractFirstError):
        FieldSpec("a", "nope")
    with pytest.raises(ContractFirstError):
        FieldSpec("", FieldType.STRING)
    with pytest.raises(ContractFirstError):
        FieldSpec("a", FieldType.NUMBER, minimum="high")
    with pytest.raises(ContractFirstError):
        FieldSpec("a", FieldType.STRING, enum=("x", "y"))  # not a frozenset
