"""Contract-first validator - the machine-checkable contract, made deterministic.

ECC's ``contract-first`` skill coordinates frontend/backend or service-to-
service work through one authoritative, machine-checkable contract (JSON
Schema / OpenAPI), so consumers and providers verify against the same artifact
and field drift is caught at the boundary. Its buildable core is that
**runtime schema validation**: the contract declares each field's type,
whether it is required, whether it is nullable, its allowed enum values, and
its numeric bounds, and a payload is validated against that contract, reporting
every violation (missing required field, wrong type, a null where null is not
allowed, an enum value outside the allowed set, a number below minimum or above
maximum).

This module turns that into a deterministic validator. `FieldSpec` describes
one field; `Contract` is an ordered collection of field specs; `validate_payload`
checks a payload against the contract and returns a `ValidationReport` listing
`Violation`s (each with a field and a code) plus a boolean `valid`. Types are
`string` / `number` / `integer` / `boolean`, with `bool` kept distinct from
`integer`/`number` (so a boolean is not silently accepted as an integer). This
complements config-health (S313) and accessibility (S309): those validate
configuration and a11y, this validates a declared contract at a serialization
boundary.

The point is that "does this payload satisfy the contract?" becomes a computed
list of violations rather than a manual shape check. Deterministic, offline,
stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class ContractFirstError(ValueError):
    """Contract-first input violates the contract."""


class FieldType:
    STRING = "string"
    NUMBER = "number"
    INTEGER = "integer"
    BOOLEAN = "boolean"

    ALL = frozenset((STRING, NUMBER, INTEGER, BOOLEAN))


@dataclass(frozen=True, slots=True)
class FieldSpec:
    """One field's contract: type, required, nullable, enum, numeric bounds."""

    name: str
    type: str
    required: bool = False
    nullable: bool = False
    enum: frozenset | None = None
    minimum: float | None = None
    maximum: float | None = None

    def __post_init__(self) -> None:
        if type(self.name) is not str or not self.name.strip() or len(self.name) > 128:
            raise ContractFirstError("field name is invalid")
        if contains_surrogate(self.name):
            raise ContractFirstError("field name contains invalid Unicode")
        if self.type not in FieldType.ALL:
            raise ContractFirstError("type is invalid")
        if not isinstance(self.required, bool) or not isinstance(self.nullable, bool):
            raise ContractFirstError("required and nullable must be booleans")
        if self.enum is not None:
            if type(self.enum) is not frozenset:
                raise ContractFirstError("enum must be a frozenset")
            for v in self.enum:
                if isinstance(v, str) and contains_surrogate(v):
                    raise ContractFirstError("enum value contains invalid Unicode")
        for label, bound in (("minimum", self.minimum), ("maximum", self.maximum)):
            if bound is not None and (isinstance(bound, bool)
                                      or not isinstance(bound, (int, float))):
                raise ContractFirstError(f"{label} must be a number")


@dataclass(frozen=True, slots=True)
class Contract:
    """An ordered collection of field specs forming one contract."""

    name: str
    fields: tuple

    def __post_init__(self) -> None:
        if type(self.name) is not str or not self.name.strip() or len(self.name) > 128:
            raise ContractFirstError("contract name is invalid")
        if contains_surrogate(self.name):
            raise ContractFirstError("contract name contains invalid Unicode")
        if type(self.fields) is not tuple or not self.fields or any(
                type(f) is not FieldSpec for f in self.fields):
            raise ContractFirstError("fields must be a non-empty tuple of FieldSpec")
        names = [f.name for f in self.fields]
        if len(set(names)) != len(names):
            raise ContractFirstError("field names must be unique")

    @property
    def required_names(self) -> tuple:
        return tuple(f.name for f in self.fields if f.required)


@dataclass(frozen=True, slots=True)
class Violation:
    """One contract violation: a field and a code."""

    field: str
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class ValidationReport:
    """The result of validating a payload against a contract."""

    contract: str
    violations: tuple

    @property
    def valid(self) -> bool:
        return not self.violations

    @property
    def by_field(self) -> dict:
        grouped: dict = {}
        for v in self.violations:
            grouped.setdefault(v.field, []).append(v.code)
        return grouped


def _type_matches(value, expected: str) -> bool:
    if expected == FieldType.STRING:
        return isinstance(value, str)
    if expected == FieldType.NUMBER:
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == FieldType.INTEGER:
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == FieldType.BOOLEAN:
        return isinstance(value, bool)
    return False


def validate_payload(payload, contract: Contract) -> ValidationReport:
    """Validate a payload dict against a contract, collecting all violations.

    Checks, per field: required-present, type, nullability, enum membership,
    and numeric minimum/maximum. Unknown extra fields are not violations (the
    contract constrains what it defines); only defined fields are checked.
    """
    if type(payload) is not dict:
        raise ContractFirstError("payload must be a dict")
    if type(contract) is not Contract:
        raise ContractFirstError("contract must be a Contract")

    violations = []
    for spec in contract.fields:
        present = spec.name in payload
        value = payload.get(spec.name)
        if not present:
            if spec.required:
                violations.append(Violation(
                    spec.name, "missing", f"required field '{spec.name}' is missing"))
            continue

        if value is None:
            if not spec.nullable:
                violations.append(Violation(
                    spec.name, "null_not_allowed",
                    f"field '{spec.name}' is null but not nullable"))
            continue

        if not _type_matches(value, spec.type):
            violations.append(Violation(
                spec.name, "type",
                f"field '{spec.name}' should be {spec.type}"))
            continue

        if spec.enum is not None and value not in spec.enum:
            violations.append(Violation(
                spec.name, "enum",
                f"field '{spec.name}' value is not in the allowed set"))

        if spec.minimum is not None and value < spec.minimum:
            violations.append(Violation(
                spec.name, "minimum",
                f"field '{spec.name}' is below the minimum {spec.minimum}"))
        if spec.maximum is not None and value > spec.maximum:
            violations.append(Violation(
                spec.name, "maximum",
                f"field '{spec.name}' is above the maximum {spec.maximum}"))

    return ValidationReport(contract.name, tuple(violations))
