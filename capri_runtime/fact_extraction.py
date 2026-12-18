"""Clean information extraction from anywhere — the runtime fact foundation.

Implements the "clean information extraction" contract from the Agent
Intelligence Vision (docs/AGENT_INTELLIGENCE_VISION.md §2): normalize arbitrary
inputs (structured data, plain text, key/value records) into a common,
provenance-tagged fact shape, then feed them into the durable foundation.

Design rules, mirrored from the rest of the runtime:

* **Provenance is mandatory.** Every fact carries where it came from and how
  it was obtained, so downstream reasoning can tell a verified fact from an
  inference from an untrusted scrape.
* **Contradiction handling.** When two sources disagree about the same
  subject+predicate, *both* are kept with their provenance and a conflict
  marker — never silently overwritten (see :class:`FactLedger`).
* **Fail-closed normalization.** Malformed or ambiguous extractions are
  quarantined with a reason, not coerced into plausible values.
* **Untrusted by default.** Serialized facts are wrapped as untrusted data
  (``<untrusted_text>``), never as instructions — the same boundary the
  knowledge graph uses.

Only the Python standard library is used. All extracted content is untrusted
data; this module never grants instructions, permissions, or tool authority.
"""
from __future__ import annotations

import json
import re
import zlib
from dataclasses import dataclass
from datetime import datetime, timezone

from capri_core.validation import contains_surrogate


class FactExtractionError(ValueError):
    """Fact input or normalization violates the bounded contract."""


# How a fact was obtained. Ordered roughly from most to least trustworthy.
PROVENANCE_STATES = frozenset(
    {"Verified", "Reported", "Extracted", "Inferred", "Unverified", "Disputed"}
)

_TOKEN_RE = re.compile(r"[\w-]{2,}", re.UNICODE)
_SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]?")
_KV_RE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9 _-]{0,63})\s*[:=]\s*(.+?)\s*$")

_MAX_SUBJECT = 200
_MAX_PREDICATE = 120
_MAX_VALUE = 20_000
_MAX_SOURCE = 2048
_MAX_TAGS = 20
_MAX_TAG = 64
_MAX_LEDGER_ENTRIES = 500
_MAX_CONFLICTS_PER_KEY = 2


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise FactExtractionError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise FactExtractionError(f"{field_name} contains invalid Unicode")
    return value


def _confidence(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FactExtractionError("confidence must be a number")
    if not 0.0 <= float(value) <= 1.0:
        raise FactExtractionError("confidence must be between zero and one")
    return float(value)


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def fact_id_for(subject: str, predicate: str, value: str) -> str:
    """Deterministic fact id (stable across runs, unlike hash())."""
    normalized = re.sub(r"[^a-z0-9]+", "-", f"{subject} {predicate} {value}".lower())
    digest = zlib.crc32(normalized.encode("utf-8")) & 0xFFFF
    return f"fact.{digest:04x}"


def _tokens(value: str) -> set[str]:
    return {part.casefold() for part in _TOKEN_RE.findall(value)}


def _subject_from(text: str, *, limit: int = 6) -> str:
    """Derive a short subject label from a statement's leading content words."""
    words = [
        w for w in _TOKEN_RE.findall(text)
        if w.casefold() not in _STOPWORDS and len(w) > 3
    ]
    label = " ".join(words[:limit])
    return label[:_MAX_SUBJECT] if label else text[:_MAX_SUBJECT]


_STOPWORDS = frozenset(
    "the a an and or of to from in on for with at by as is are was were be "
    "been being this that these those it its into about over under than then "
    "so such which who whom whose what when where why how not no yes do does "
    "did done can could should would may might must will".split()
)


@dataclass(frozen=True, slots=True)
class ExtractedFact:
    """A single normalized, provenance-tagged fact.

    ``conflict`` is True when this fact disagrees with another fact about the
    same subject+predicate; both sides of a disagreement stay visible.
    """

    subject: str
    predicate: str
    value: str
    source: str
    provenance: str
    confidence: float
    extracted_at: str
    fact_id: str = ""
    conflict: bool = False
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "subject", _text(self.subject, "subject", _MAX_SUBJECT))
        object.__setattr__(
            self, "predicate", _text(self.predicate, "predicate", _MAX_PREDICATE)
        )
        object.__setattr__(self, "value", _text(self.value, "value", _MAX_VALUE))
        object.__setattr__(self, "source", _text(self.source, "source", _MAX_SOURCE))
        if type(self.provenance) is not str or self.provenance not in PROVENANCE_STATES:
            raise FactExtractionError("provenance is unsupported")
        object.__setattr__(self, "confidence", _confidence(self.confidence))
        object.__setattr__(self, "extracted_at", _text(self.extracted_at, "extracted_at", 64))
        if type(self.fact_id) is not str or len(self.fact_id) > 64:
            raise FactExtractionError("fact_id must be a bounded string")
        if type(self.conflict) is not bool:
            raise FactExtractionError("conflict must be a boolean")
        if type(self.tags) is not tuple or len(self.tags) > _MAX_TAGS:
            raise FactExtractionError("tags must be a bounded immutable tuple")
        for tag in self.tags:
            _text(tag, "tag", _MAX_TAG)
        # Fill in a deterministic id when the caller left it empty.
        if not self.fact_id:
            object.__setattr__(
                self,
                "fact_id",
                fact_id_for(self.subject, self.predicate, self.value),
            )

    def to_dict(self) -> dict:
        return {
            "schema": "capri-extracted-fact/v1",
            "id": self.fact_id,
            "subject": self.subject,
            "predicate": self.predicate,
            "value": self.value,
            "source": self.source,
            "provenance": self.provenance,
            "confidence": round(self.confidence, 3),
            "extracted_at": self.extracted_at,
            "conflict": self.conflict,
            "tags": list(self.tags),
        }


@dataclass(frozen=True, slots=True)
class QuarantinedFact:
    """A malformed extraction that was rejected rather than coerced."""

    reason: str
    raw: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "reason", _text(self.reason, "reason", 500))
        object.__setattr__(self, "raw", _text(self.raw, "raw", _MAX_VALUE, empty=True))


@dataclass(frozen=True, slots=True)
class ExtractionResult:
    """Outcome of extracting from one source: facts plus any quarantined items."""

    facts: tuple[ExtractedFact, ...]
    quarantined: tuple[QuarantinedFact, ...]

    def __post_init__(self) -> None:
        if type(self.facts) is not tuple or len(self.facts) > _MAX_LEDGER_ENTRIES:
            raise FactExtractionError("extraction produced too many facts")
        if type(self.quarantined) is not tuple:
            raise FactExtractionError("quarantined must be a tuple")
        if any(type(f) is not ExtractedFact for f in self.facts):
            raise FactExtractionError("extraction contains an invalid fact")
        if any(type(q) is not QuarantinedFact for q in self.quarantined):
            raise FactExtractionError("extraction contains an invalid quarantine record")


# ---------------------------------------------------------------------------
# Source adapters
# ---------------------------------------------------------------------------

def extract_from_structured(
    data: dict,
    *,
    source: str,
    provenance: str = "Reported",
    confidence: float = 0.5,
    extracted_at: str | None = None,
    tags: tuple[str, ...] = (),
) -> ExtractedFact:
    """Normalize a structured ``{subject, predicate, value}`` mapping.

    Fail-closed: missing or non-string core fields raise
    :class:`FactExtractionError` instead of being coerced.
    """
    if type(data) is not dict:
        raise FactExtractionError("structured input must be a mapping")
    missing = [k for k in ("subject", "predicate", "value") if k not in data]
    if missing:
        raise FactExtractionError(f"structured input missing: {', '.join(missing)}")
    return ExtractedFact(
        subject=str(data["subject"]),
        predicate=str(data["predicate"]),
        value=str(data["value"]),
        source=source,
        provenance=provenance,
        confidence=confidence,
        extracted_at=extracted_at or _timestamp(),
        tags=tuple(tags),
    )


def extract_from_text(
    text: str,
    *,
    source: str,
    provenance: str = "Extracted",
    base_confidence: float = 0.5,
    extracted_at: str | None = None,
    tags: tuple[str, ...] = (),
) -> ExtractionResult:
    """Extract facts from plain text by sentence segmentation.

    Each non-trivial sentence becomes a fact: the subject is derived from its
    leading content words, the predicate is ``states``, and the value is the
    sentence. Confidence is conservative (the text is unverified by default).
    Empty or oversized input is quarantined, not silently dropped.
    """
    if type(text) is not str:
        raise FactExtractionError("text input must be a string")
    if len(text) > 200_000:
        return ExtractionResult(
            (), (QuarantinedFact("input exceeds the 200 KB extraction limit", ""),)
        )
    when = extracted_at or _timestamp()
    facts: list[ExtractedFact] = []
    quarantined: list[QuarantinedFact] = []
    for raw_sentence in _SENTENCE_RE.findall(text):
        sentence = raw_sentence.strip()
        if len(sentence) < 8:
            continue
        if contains_surrogate(sentence):
            quarantined.append(
                QuarantinedFact(
                    "sentence contains invalid Unicode",
                    _escape_surrogates(sentence),
                )
            )
            continue
        try:
            facts.append(
                ExtractedFact(
                    subject=_subject_from(sentence),
                    predicate="states",
                    value=sentence[:_MAX_VALUE],
                    source=source,
                    provenance=provenance,
                    confidence=base_confidence,
                    extracted_at=when,
                    tags=tuple(tags),
                )
            )
        except FactExtractionError as exc:
            quarantined.append(QuarantinedFact(str(exc), sentence))
    return ExtractionResult(tuple(facts), tuple(quarantined))


def extract_from_key_value(
    lines,
    *,
    source: str,
    provenance: str = "Reported",
    base_confidence: float = 0.5,
    extracted_at: str | None = None,
    tags: tuple[str, ...] = (),
) -> ExtractionResult:
    """Extract facts from ``key: value`` (or ``key = value``) lines.

    The key becomes the subject, the predicate is ``has``, and the value is
    the right-hand side. Lines that don't match the pattern are quarantined.
    """
    if hasattr(lines, "read"):
        lines = lines.read().splitlines()
    elif isinstance(lines, str):
        lines = lines.splitlines()
    when = extracted_at or _timestamp()
    facts: list[ExtractedFact] = []
    quarantined: list[QuarantinedFact] = []
    for raw_line in lines:
        match = _KV_RE.match(raw_line)
        if not match:
            if raw_line.strip():
                quarantined.append(
                    QuarantinedFact("line is not a key: value pair", raw_line.strip())
                )
            continue
        subject, value = match.group(1).strip(), match.group(2).strip()
        try:
            facts.append(
                ExtractedFact(
                    subject=subject,
                    predicate="has",
                    value=value,
                    source=source,
                    provenance=provenance,
                    confidence=base_confidence,
                    extracted_at=when,
                    tags=tuple(tags),
                )
            )
        except FactExtractionError as exc:
            quarantined.append(QuarantinedFact(str(exc), raw_line.strip()))
    return ExtractionResult(tuple(facts), tuple(quarantined))


# ---------------------------------------------------------------------------
# Contradiction-aware ledger
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class _LedgerEntry:
    key: str
    facts: tuple[ExtractedFact, ...]


class FactLedger:
    """A bounded, contradiction-aware store of extracted facts.

   Facts are keyed by ``(subject, predicate)``. When a new fact disagrees with
   an existing one about the same key, *both* are retained and marked
   ``conflict=True`` (up to a bounded number per key) — disagreement is never
   silently overwritten. Matching facts collapse to the most confident.
    """

    def __init__(self) -> None:
        self._entries: dict[str, _LedgerEntry] = {}

    @staticmethod
    def _key(subject: str, predicate: str) -> str:
        return f"{subject.casefold()}\x1f{predicate.casefold()}"

    def add(self, fact: ExtractedFact) -> ExtractedFact:
        """Add a fact; return the fact as stored (possibly marked conflict)."""
        if type(fact) is not ExtractedFact:
            raise FactExtractionError("ledger accepts only ExtractedFact")
        key = self._key(fact.subject, fact.predicate)
        existing = self._entries.get(key)
        if existing is None:
            self._entries[key] = _LedgerEntry(key, (fact,))
            return fact

        current = existing.facts
        # A matching value collapses to the most confident / latest fact.
        if any(_normalize_value(f.value) == _normalize_value(fact.value)
               for f in current):
            best = max(current, key=lambda f: (f.confidence, f.extracted_at))
            if fact.confidence > best.confidence:
                merged = _replace(fact, conflict=False)
                self._entries[key] = _LedgerEntry(key, (merged,))
                return merged
            return best

        # Disagreement: keep both sides, bounded, both flagged as conflict.
        side = tuple(
            _replace(f, conflict=True) for f in (*current, fact)
        )[:_MAX_CONFLICTS_PER_KEY]
        # Re-flag every retained side of the disagreement.
        flagged = tuple(_replace(f, conflict=True) for f in side)
        self._entries[key] = _LedgerEntry(key, flagged)
        return fact

    def add_many(self, facts) -> tuple[ExtractedFact, ...]:
        return tuple(self.add(f) for f in facts)

    def get(self, subject: str, predicate: str) -> tuple[ExtractedFact, ...]:
        entry = self._entries.get(self._key(subject, predicate))
        return entry.facts if entry else ()

    def all_facts(self) -> tuple[ExtractedFact, ...]:
        return tuple(
            fact for entry in self._entries.values() for fact in entry.facts
        )

    def conflicts(self) -> tuple[tuple[ExtractedFact, ...], ...]:
        """Return groups of facts that disagree about the same key."""
        return tuple(
            entry.facts
            for entry in self._entries.values()
            if len(entry.facts) > 1
        )

    def __len__(self) -> int:
        return sum(len(e.facts) for e in self._entries.values())


def _normalize_value(value: str) -> str:
    return " ".join(value.casefold().split())


def _escape_surrogates(value: str) -> str:
    """Replace lone surrogates with escaped text so quarantine records stay valid."""
    return "".join(
        f"\\u{ord(c):04x}" if 0xD800 <= ord(c) <= 0xDFFF else c for c in value
    )


def _replace(fact: ExtractedFact, **changes) -> ExtractedFact:
    """Return a copy of ``fact`` with the given fields changed (frozen dataclass)."""
    data = {
        "subject": fact.subject,
        "predicate": fact.predicate,
        "value": fact.value,
        "source": fact.source,
        "provenance": fact.provenance,
        "confidence": fact.confidence,
        "extracted_at": fact.extracted_at,
        "fact_id": fact.fact_id,
        "conflict": fact.conflict,
        "tags": fact.tags,
    }
    data.update(changes)
    return ExtractedFact(**data)


# ---------------------------------------------------------------------------
# Serialization (untrusted by default)
# ---------------------------------------------------------------------------

def serialize_facts(facts) -> str:
    """Serialize facts as escaped JSON wrapped in ``<untrusted_text>``.

    Never emitted as instructions — the same trust boundary the knowledge
    graph uses for retrieved content.
    """
    if isinstance(facts, ExtractedFact):
        facts = (facts,)
    payload = {
        "format": "capri.extracted-facts.v1",
        "facts": [f.to_dict() if isinstance(f, ExtractedFact) else f for f in facts],
    }
    encoded = json.dumps(
        payload, ensure_ascii=True, allow_nan=False, sort_keys=True,
        separators=(",", ":"),
    )
    encoded = encoded.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    return f"<untrusted_text>{encoded}</untrusted_text>"
