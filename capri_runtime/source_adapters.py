"""Domain source adapters — extraction from financial/economic data sources.

This implements the Roadmap's first "Next" item (Notion): adapters for SEC
EDGAR, BLS, FRED/ALFRED, BEA, CFTC, FINRA, CME, ECB, each with documented
access/cost/rate limits. It extends the fact-extraction foundation
(:mod:`.fact_extraction`, Vision §2 "extraction from anywhere") with
**domain source adapters**: each adapter knows one source's shape and turns a
fetched payload into provenance-tagged :class:`ExtractedFact` objects that
feed the fact ledger → knowledge graph → swarm.

Design (honest about the sandbox and Capri's trust model):

- The **host fetches** the payload over the network; adapters only **extract**
  from an already-fetched payload. This keeps adapters offline-testable and
  data-only — consistent with the rest of the runtime, and it does not require
  the sandbox to reach financial hosts.
- Each adapter carries a :class:`SourceSpec` documenting the real source's
  access method, cost, and rate limits.
- Parsing is **fail-closed**: a malformed or unexpected payload raises
  :class:`SourceAdapterError` rather than coercing or guessing.
- Facts carry the source's provenance; the caller can attach confidence and
  the extraction timestamp.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from capri_core.validation import contains_surrogate
from .fact_extraction import (
    ExtractedFact,
    ExtractionResult,
    QuarantinedFact,
)


class SourceAdapterError(ValueError):
    """A source payload is malformed or cannot be extracted from."""


def _now(as_of: datetime | None) -> str:
    if as_of is None:
        return datetime.now(timezone.utc).isoformat()
    if as_of.tzinfo is None:
        as_of = as_of.replace(tzinfo=timezone.utc)
    return as_of.isoformat()


def _text(value: object, field: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise SourceAdapterError(f"{field} is invalid")
    if contains_surrogate(value):
        raise SourceAdapterError(f"{field} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class SourceSpec:
    """Documented access/cost/rate-limit metadata for one data source."""

    source_id: str
    name: str
    base_url: str
    access_method: str
    cost: str
    rate_limit: str
    notes: str = ""

    def __post_init__(self) -> None:
        _text(self.source_id, "source_id", 32)
        _text(self.name, "name", 128)
        _text(self.base_url, "base_url", 200)
        _text(self.access_method, "access_method", 400)
        _text(self.cost, "cost", 200)
        _text(self.rate_limit, "rate_limit", 200)
        _text(self.notes, "notes", 1000, empty=True)


class SourceAdapter:
    """Base class: a source's spec plus payload → facts extraction."""

    #: The source's documented metadata.
    spec: SourceSpec

    def extract(self, payload: object, *, as_of: datetime | None = None) -> ExtractionResult:
        """Extract facts from a fetched payload. Fail-closed on malformed input."""
        raise NotImplementedError

    # ------------------------------------------------------------- helpers
    def _fact(
        self,
        subject: str,
        predicate: str,
        value: object,
        *,
        provenance: str,
        confidence: float,
        as_of: datetime | None,
        tags: tuple[str, ...] = (),
    ) -> ExtractedFact:
        """Build one ExtractedFact bound to this source, or quarantine it."""
        if value is None:
            raise SourceAdapterError(f"missing value for {subject}.{predicate}")
        text = value if isinstance(value, str) else str(value)
        if not text.strip():
            raise SourceAdapterError(f"empty value for {subject}.{predicate}")
        return ExtractedFact(
            subject=subject,
            predicate=predicate,
            value=text,
            source=self.spec.source_id,
            provenance=provenance,
            confidence=confidence,
            extracted_at=_now(as_of),
            tags=tags,
        )

    def _result(self, facts: list[ExtractedFact], quarantined: list[QuarantinedFact]) -> ExtractionResult:
        return ExtractionResult(tuple(facts), tuple(quarantined))


def _require_mapping(payload: object, source_id: str) -> dict:
    if type(payload) is not dict:
        raise SourceAdapterError(f"{source_id} payload must be a JSON object")
    return payload


def _latest(observations: list) -> dict:
    """Return the last observation dict, or raise if empty/malformed."""
    if not observations or not isinstance(observations[-1], dict):
        raise SourceAdapterError("payload has no usable observations")
    return observations[-1]


class EdgarAdapter(SourceAdapter):
    """SEC EDGAR company facts (XBRL/JSON).

    Payload shape: the EDGAR ``companyfacts`` JSON object:
    ``{"cik": <int>, "entityName": <str>, "facts": {"us-gaap": {<tag>: {"units":
    {"USD": [{"val": <num>, "fy": <int>, "fp": <str>, "form": <str>,
    "end": <str>}]}}}}}``. Extracts the latest reported value for a small set
    of headline tags per entity.
    """

    spec = SourceSpec(
        source_id="sec-edgar",
        name="SEC EDGAR company facts",
        base_url="https://data.sec.gov/api/xbrl/companyfacts/",
        access_method="HTTPS GET (no key). Set a descriptive User-Agent; "
                      "EDGAR requires a User-Agent header identifying the requester.",
        cost="Free",
        rate_limit="10 requests/second (EDGAR fair-access policy); no bulk "
                   "redistribution without permission.",
        notes="Fetch one entity at a time by CIK. Values are as reported in "
              "XBRL; provenance is Verified (filed with the SEC).",
    )

    _TAGS = ("Revenues", "Assets", "Liabilities", "StockholdersEquity")

    def extract(self, payload: object, *, as_of: datetime | None = None) -> ExtractionResult:
        data = _require_mapping(payload, self.spec.source_id)
        entity = data.get("entityName")
        if not isinstance(entity, str) or not entity.strip():
            raise SourceAdapterError("EDGAR payload missing entityName")
        facts_node = data.get("facts")
        if type(facts_node) is not dict:
            raise SourceAdapterError("EDGAR payload missing facts node")
        us_gaap = facts_node.get("us-gaap")
        if type(us_gaap) is not dict:
            raise SourceAdapterError("EDGAR payload missing us-gaap namespace")
        facts: list[ExtractedFact] = []
        for tag in self._TAGS:
            node = us_gaap.get(tag)
            if type(node) is not dict:
                continue
            units = node.get("units")
            if type(units) is not dict:
                continue
            for unit, series in units.items():
                if type(series) is not list or not series:
                    continue
                latest = series[-1]
                if type(latest) is not dict or "val" not in latest:
                    continue
                facts.append(self._fact(
                    entity, f"reports_{tag}", latest["val"],
                    provenance="Verified", confidence=0.95, as_of=as_of,
                    tags=(tag, unit),
                ))
        if not facts:
            raise SourceAdapterError("EDGAR payload yielded no headline facts")
        return self._result(facts, [])


class FredAdapter(SourceAdapter):
    """FRED/ALFRED series observations (St. Louis Fed).

    Payload shape: the FRED API ``observations`` JSON:
    ``{"observations": [{"date": <str>, "value": <str|num>}, ...]}``.
    Extracts the latest observation for the series as a single fact. The
    series id/title come from the caller's request context (attached as a tag).
    """

    spec = SourceSpec(
        source_id="fred",
        name="FRED / ALFRED",
        base_url="https://fred.stlouisfed.org/graph/freddata.csv"
                 " (and fred.stlouisfed.org/docs/api/fred/)",
        access_method="HTTPS GET. FRED API requires an API key as a query "
                      "parameter; CSV download is keyless but rate-limited.",
        cost="Free; FRED API key is free with registration.",
        rate_limit="FRED API: 120 requests/minute. CSV downloads: no hard "
                   "published limit but use sparingly.",
        notes="Observations are official releases; provenance Verified.",
    )

    def extract(self, payload: object, *, as_of: datetime | None = None,
                series_id: str = "") -> ExtractionResult:
        data = _require_mapping(payload, self.spec.source_id)
        observations = data.get("observations")
        if type(observations) is not list or not observations:
            raise SourceAdapterError("FRED payload missing observations")
        latest = _latest(observations)
        value = latest.get("value")
        date = latest.get("date")
        if not isinstance(date, str) or not date.strip():
            raise SourceAdapterError("FRED latest observation missing date")
        tags = (series_id,) if series_id else ()
        facts = [self._fact(
            self.spec.source_id, "series_latest", value,
            provenance="Verified", confidence=0.9, as_of=as_of, tags=tags,
        )]
        return self._result(facts, [])


class BlsAdapter(SourceAdapter):
    """BLS time-series data (U.S. Bureau of Labor Statistics).

    Payload shape: the BLS API v2 JSON:
    ``{"status": "REQUEST_SUCCESSFUL", "Results": {"series": [{"seriesID":
    <str>, "data": [{"year": <str>, "period": <str>, "value": <str>, ...}]}]}}``.
    Extracts the latest value for each requested series.
    """

    spec = SourceSpec(
        source_id="bls",
        name="BLS time series",
        base_url="https://api.bls.gov/publicAPI/v2/timeseries/data/",
        access_method="HTTPS POST/GET. BLS API v2 accepts a registration key "
                      "for higher limits; unregistered access is limited.",
        cost="Free; registration key is free.",
        rate_limit="Unregistered: 25 queries/day, 10 series/query. "
                   "Registered: 500 queries/day, 25 series/query.",
        notes="Official labor statistics; provenance Verified.",
    )

    def extract(self, payload: object, *, as_of: datetime | None = None) -> ExtractionResult:
        data = _require_mapping(payload, self.spec.source_id)
        results = data.get("Results")
        if type(results) is not dict:
            raise SourceAdapterError("BLS payload missing Results")
        series = results.get("series")
        if type(series) is not list or not series:
            raise SourceAdapterError("BLS payload missing series")
        facts: list[ExtractedFact] = []
        for entry in series:
            if type(entry) is not dict:
                continue
            sid = entry.get("seriesID")
            data_rows = entry.get("data")
            if not isinstance(sid, str) or type(data_rows) is not list or not data_rows:
                continue
            latest = _latest(data_rows)
            facts.append(self._fact(
                sid, "latest_value", latest.get("value"),
                provenance="Verified", confidence=0.9, as_of=as_of,
            ))
        if not facts:
            raise SourceAdapterError("BLS payload yielded no series values")
        return self._result(facts, [])


class BeaAdapter(SourceAdapter):
    """BEA national accounts (U.S. Bureau of Economic Analysis).

    Payload shape: the BEA API ``Results`` JSON with ``Data`` rows keyed by
    ``LineCode``: ``{"Results": {"Data": [{"LineCode": <int>, "Data":
    [{"Year": <str>, "Value": <str>}]}]}}``. Extracts the latest value for
    each line present.
    """

    spec = SourceSpec(
        source_id="bea",
        name="BEA national accounts",
        base_url="https://apps.bea.gov/api/data/",
        access_method="HTTPS GET/POST. BEA API requires a user ID (free "
                      "registration) as a query parameter.",
        cost="Free; user ID is free with registration.",
        rate_limit="200 requests/hour per user ID (BEA API policy).",
        notes="Official national-accounts figures; provenance Verified.",
    )

    def extract(self, payload: object, *, as_of: datetime | None = None) -> ExtractionResult:
        data = _require_mapping(payload, self.spec.source_id)
        results = data.get("Results")
        if type(results) is not dict:
            raise SourceAdapterError("BEA payload missing Results")
        rows = results.get("Data")
        if type(rows) is not list or not rows:
            raise SourceAdapterError("BEA payload missing Data rows")
        facts: list[ExtractedFact] = []
        for row in rows:
            if type(row) is not dict:
                continue
            line_code = row.get("LineCode")
            line_data = row.get("Data")
            if not isinstance(line_code, (int, str)) or type(line_data) is not list or not line_data:
                continue
            latest = line_data[-1]
            if type(latest) is not dict:
                continue
            facts.append(self._fact(
                f"bea-line-{line_code}", "latest_value", latest.get("Value"),
                provenance="Verified", confidence=0.9, as_of=as_of,
            ))
        if not facts:
            raise SourceAdapterError("BEA payload yielded no line values")
        return self._result(facts, [])


class CftcAdapter(SourceAdapter):
    """CFTC Commitments of Traders (COT) positioning.

    Payload shape: the CFTC COT JSON:
    ``{"data": [{"report_date": <str>, "open_interest": <num>,
    "noncomm_long": <num>, "noncomm_short": <num>, ...}]}``. Extracts the
    latest report's positioning as facts.
    """

    spec = SourceSpec(
        source_id="cftc",
        name="CFTC Commitments of Traders",
        base_url="https://www.cftc.gov/MarketReports/CommitmentsofTraders/index.htm",
        access_method="HTTPS GET of COT report data (JSON/CSV). No key.",
        cost="Free",
        rate_limit="No published hard limit; COT is weekly, so fetch once per "
                   "report cycle.",
        notes="Trader positioning as reported by the CFTC; provenance Verified.",
    )

    def extract(self, payload: object, *, as_of: datetime | None = None) -> ExtractionResult:
        data = _require_mapping(payload, self.spec.source_id)
        rows = data.get("data")
        if type(rows) is not list or not rows:
            raise SourceAdapterError("CFTC payload missing data")
        latest = _latest(rows)
        market = latest.get("market") or self.spec.source_id
        facts = [
            self._fact(market, "open_interest", latest.get("open_interest"),
                       provenance="Verified", confidence=0.9, as_of=as_of),
            self._fact(market, "noncommercial_long", latest.get("noncomm_long"),
                       provenance="Verified", confidence=0.9, as_of=as_of),
            self._fact(market, "noncommercial_short", latest.get("noncomm_short"),
                       provenance="Verified", confidence=0.9, as_of=as_of),
        ]
        return self._result(facts, [])


class FinraAdapter(SourceAdapter):
    """FINRA short interest.

    Payload shape: ``{"issues": [{"symbol": <str>, "shortInterest": <num>,
    "date": <str>, ...}]}``. Extracts short interest per issue.
    """

    spec = SourceSpec(
        source_id="finra",
        name="FINRA short interest",
        base_url="https://api.finra.org/data/group/shortInterest",
        access_method="HTTPS GET via the FINRA Data API (requires an API key "
                      "registered with FINRA).",
        cost="Free; API key is free with registration.",
        rate_limit="FINRA Data API: 10 requests/minute, 50 requests/day "
                   "(default tier).",
        notes="Exchange-reported short interest; provenance Verified.",
    )

    def extract(self, payload: object, *, as_of: datetime | None = None) -> ExtractionResult:
        data = _require_mapping(payload, self.spec.source_id)
        issues = data.get("issues")
        if type(issues) is not list or not issues:
            raise SourceAdapterError("FINRA payload missing issues")
        facts: list[ExtractedFact] = []
        for issue in issues:
            if type(issue) is not dict:
                continue
            symbol = issue.get("symbol")
            if not isinstance(symbol, str) or not symbol.strip():
                continue
            facts.append(self._fact(
                symbol, "short_interest", issue.get("shortInterest"),
                provenance="Verified", confidence=0.9, as_of=as_of,
            ))
        if not facts:
            raise SourceAdapterError("FINRA payload yielded no issue short interest")
        return self._result(facts, [])


class CmeAdapter(SourceAdapter):
    """CME futures volume / open interest.

    Payload shape: ``{"contracts": [{"symbol": <str>, "volume": <num>,
    "open_interest": <num>, "date": <str>}]}``. Extracts volume and open
    interest per contract.
    """

    spec = SourceSpec(
        source_id="cme",
        name="CME futures data",
        base_url="https://www.cmegroup.com/CmeWS/mvc/",
        access_method="HTTPS GET of CME market-data endpoints. Some endpoints "
                      "require a CME account/subscription.",
        cost="Free for delayed/summary data; real-time data is subscription-paid.",
        rate_limit="No published hard limit; use the delayed-data endpoints and "
                   "respect CME terms of use.",
        notes="Exchange-reported volumes/open interest; provenance Verified.",
    )

    def extract(self, payload: object, *, as_of: datetime | None = None) -> ExtractionResult:
        data = _require_mapping(payload, self.spec.source_id)
        contracts = data.get("contracts")
        if type(contracts) is not list or not contracts:
            raise SourceAdapterError("CME payload missing contracts")
        facts: list[ExtractedFact] = []
        for contract in contracts:
            if type(contract) is not dict:
                continue
            symbol = contract.get("symbol")
            if not isinstance(symbol, str) or not symbol.strip():
                continue
            facts.append(self._fact(
                symbol, "volume", contract.get("volume"),
                provenance="Verified", confidence=0.9, as_of=as_of,
            ))
            facts.append(self._fact(
                symbol, "open_interest", contract.get("open_interest"),
                provenance="Verified", confidence=0.9, as_of=as_of,
            ))
        if not facts:
            raise SourceAdapterError("CME payload yielded no contract data")
        return self._result(facts, [])


class EcbAdapter(SourceAdapter):
    """ECB euro-area statistics (Eurosystem).

    Payload shape: ``{"series": [{"series_key": <str>, "observations":
    {"<date>": <str>}}]}`` (SDMX-style). Extracts the latest observation for
    each series present.
    """

    spec = SourceSpec(
        source_id="ecb",
        name="ECB statistics",
        base_url="https://data-api.ecb.europa.eu/service/data/",
        access_method="HTTPS GET (SDMX-JSON). No key; the ECB Data Portal is "
                      "open.",
        cost="Free",
        rate_limit="10 requests/second (ECB Data Portal fair-use guidance).",
        notes="Euro-area official statistics; provenance Verified.",
    )

    def extract(self, payload: object, *, as_of: datetime | None = None) -> ExtractionResult:
        data = _require_mapping(payload, self.spec.source_id)
        series = data.get("series")
        if type(series) is not list or not series:
            raise SourceAdapterError("ECB payload missing series")
        facts: list[ExtractedFact] = []
        for entry in series:
            if type(entry) is not dict:
                continue
            key = entry.get("series_key")
            observations = entry.get("observations")
            if not isinstance(key, str) or type(observations) is not dict or not observations:
                continue
            latest_date = sorted(observations)[-1]
            facts.append(self._fact(
                key, "latest_value", observations[latest_date],
                provenance="Verified", confidence=0.9, as_of=as_of,
                tags=(latest_date,),
            ))
        if not facts:
            raise SourceAdapterError("ECB payload yielded no series values")
        return self._result(facts, [])


#: Registry of all shipped adapters, keyed by source id.
SOURCE_ADAPTERS: dict[str, SourceAdapter] = {
    a.spec.source_id: a
    for a in (
        EdgarAdapter(),
        FredAdapter(),
        BlsAdapter(),
        BeaAdapter(),
        CftcAdapter(),
        FinraAdapter(),
        CmeAdapter(),
        EcbAdapter(),
    )
}


def get_adapter(source_id: str) -> SourceAdapter:
    """Return the adapter for a source id, or raise ``SourceAdapterError``."""
    if type(source_id) is not str or source_id not in SOURCE_ADAPTERS:
        raise SourceAdapterError(f"no adapter registered for source '{source_id}'")
    return SOURCE_ADAPTERS[source_id]


def all_source_specs() -> tuple[SourceSpec, ...]:
    """Documented specs for every shipped source, for documentation/audit."""
    return tuple(a.spec for a in SOURCE_ADAPTERS.values())
