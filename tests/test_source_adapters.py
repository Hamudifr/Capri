"""Tests for domain source adapters (capri_runtime/source_adapters.py)."""
from __future__ import annotations

import unittest

from capri_runtime.source_adapters import (
    SOURCE_ADAPTERS,
    BeaAdapter,
    BlsAdapter,
    CftcAdapter,
    CmeAdapter,
    EdgarAdapter,
    EcbAdapter,
    FredAdapter,
    FinraAdapter,
    SourceAdapterError,
    SourceSpec,
    all_source_specs,
    get_adapter,
)


def _payload_edgar() -> dict:
    return {
        "cik": 320193,
        "entityName": "Apple Inc.",
        "facts": {
            "us-gaap": {
                "Revenues": {"units": {"USD": [{"val": 394328, "fy": 2023, "fp": "FY",
                                                "form": "10-K", "end": "2023-09-30"}]}},
                "Assets": {"units": {"USD": [{"val": 352583, "fy": 2023, "fp": "FY",
                                              "form": "10-K", "end": "2023-09-30"}]}},
            }
        },
    }


def _payload_fred() -> dict:
    return {"observations": [
        {"date": "2024-01-01", "value": "3.4"},
        {"date": "2024-02-01", "value": "3.5"},
    ]}


def _payload_bls() -> dict:
    return {
        "status": "REQUEST_SUCCESSFUL",
        "Results": {"series": [
            {"seriesID": "LNS14000000", "data": [
                {"year": "2024", "period": "M01", "value": "3.9"},
                {"year": "2024", "period": "M02", "value": "3.7"},
            ]},
        ]},
    }


def _payload_bea() -> dict:
    return {"Results": {"Data": [
        {"LineCode": 1, "Data": [{"Year": "2023", "Value": "27360.9"}]},
    ]}}


def _payload_cftc() -> dict:
    return {"data": [
        {"report_date": "2024-01-08", "market": "COMEX_GOLD",
         "open_interest": 400000, "noncomm_long": 250000, "noncomm_short": 120000},
    ]}


def _payload_finra() -> dict:
    return {"issues": [
        {"symbol": "AAPL", "shortInterest": 12000000, "date": "2024-01-31"},
        {"symbol": "MSFT", "shortInterest": 4500000, "date": "2024-01-31"},
    ]}


def _payload_cme() -> dict:
    return {"contracts": [
        {"symbol": "ES1!", "volume": 2500000, "open_interest": 1800000, "date": "2024-01-31"},
    ]}


def _payload_ecb() -> dict:
    return {"series": [
        {"series_key": "EXR.D.USD.EUR.SP00.A",
         "observations": {"2024-01-02": "1.08", "2024-01-03": "1.09"}},
    ]}


class SourceSpecTests(unittest.TestCase):
    def test_spec_requires_fields(self) -> None:
        with self.assertRaises(SourceAdapterError):
            SourceSpec("", "n", "u", "a", "c", "r")

    def test_spec_surrogate_rejected(self) -> None:
        with self.assertRaises(SourceAdapterError):
            SourceSpec("x\ud800", "n", "u", "a", "c", "r")


class EdgarTests(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = EdgarAdapter()

    def test_extracts_headline_facts(self) -> None:
        res = self.adapter.extract(_payload_edgar())
        facts = {f.predicate: f for f in res.facts}
        self.assertEqual(facts["reports_Revenues"].value, "394328")
        self.assertEqual(facts["reports_Assets"].value, "352583")
        self.assertEqual(facts["reports_Revenues"].source, "sec-edgar")
        self.assertEqual(facts["reports_Revenues"].provenance, "Verified")

    def test_missing_entity_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract({"facts": {"us-gaap": {}}})

    def test_missing_facts_node_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract({"entityName": "X"})

    def test_no_facts_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract({"entityName": "X", "facts": {"us-gaap": {}}})

    def test_non_mapping_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract([1, 2, 3])


class FredTests(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = FredAdapter()

    def test_extracts_latest(self) -> None:
        res = self.adapter.extract(_payload_fred(), series_id="DGS10")
        self.assertEqual(len(res.facts), 1)
        self.assertEqual(res.facts[0].value, "3.5")
        self.assertEqual(res.facts[0].tags, ("DGS10",))

    def test_empty_observations_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract({"observations": []})

    def test_missing_observations_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract({})


class BlsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = BlsAdapter()

    def test_extracts_series_values(self) -> None:
        res = self.adapter.extract(_payload_bls())
        self.assertEqual(len(res.facts), 1)
        self.assertEqual(res.facts[0].subject, "LNS14000000")
        self.assertEqual(res.facts[0].value, "3.7")

    def test_missing_results_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract({})


class BeaTests(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = BeaAdapter()

    def test_extracts_line_values(self) -> None:
        res = self.adapter.extract(_payload_bea())
        self.assertEqual(len(res.facts), 1)
        self.assertEqual(res.facts[0].subject, "bea-line-1")
        self.assertEqual(res.facts[0].value, "27360.9")

    def test_empty_data_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract({"Results": {"Data": []}})


class CftcTests(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = CftcAdapter()

    def test_extracts_positioning(self) -> None:
        res = self.adapter.extract(_payload_cftc())
        preds = {f.predicate for f in res.facts}
        self.assertEqual(preds, {"open_interest", "noncommercial_long", "noncommercial_short"})
        long_fact = next(f for f in res.facts if f.predicate == "noncommercial_long")
        self.assertEqual(long_fact.value, "250000")

    def test_missing_data_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract({})


class FinraTests(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = FinraAdapter()

    def test_extracts_short_interest(self) -> None:
        res = self.adapter.extract(_payload_finra())
        self.assertEqual(len(res.facts), 2)
        subjects = {f.subject for f in res.facts}
        self.assertEqual(subjects, {"AAPL", "MSFT"})

    def test_no_issues_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract({"issues": []})


class CmeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = CmeAdapter()

    def test_extracts_volume_and_oi(self) -> None:
        res = self.adapter.extract(_payload_cme())
        preds = {f.predicate for f in res.facts}
        self.assertEqual(preds, {"volume", "open_interest"})

    def test_missing_contracts_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract({})


class EcbTests(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = EcbAdapter()

    def test_extracts_latest_observation(self) -> None:
        res = self.adapter.extract(_payload_ecb())
        self.assertEqual(len(res.facts), 1)
        self.assertEqual(res.facts[0].value, "1.09")
        self.assertEqual(res.facts[0].tags, ("2024-01-03",))

    def test_empty_series_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            self.adapter.extract({"series": []})


class RegistryTests(unittest.TestCase):
    def test_eight_adapters_registered(self) -> None:
        self.assertEqual(len(SOURCE_ADAPTERS), 8)

    def test_expected_source_ids(self) -> None:
        self.assertEqual(set(SOURCE_ADAPTERS), {
            "sec-edgar", "fred", "bls", "bea", "cftc", "finra", "cme", "ecb",
        })

    def test_get_adapter(self) -> None:
        self.assertIsInstance(get_adapter("sec-edgar"), EdgarAdapter)
        self.assertIsInstance(get_adapter("ecb"), EcbAdapter)

    def test_get_unknown_raises(self) -> None:
        with self.assertRaises(SourceAdapterError):
            get_adapter("nope")

    def test_all_source_specs(self) -> None:
        specs = all_source_specs()
        self.assertEqual(len(specs), 8)
        for spec in specs:
            self.assertTrue(spec.access_method)
            self.assertTrue(spec.cost)
            self.assertTrue(spec.rate_limit)


class FailClosedTests(unittest.TestCase):
    def test_each_adapter_rejects_non_mapping(self) -> None:
        for adapter in SOURCE_ADAPTERS.values():
            with self.assertRaises(SourceAdapterError):
                adapter.extract("not a mapping")

    def test_empty_value_raises(self) -> None:
        # EDGAR: a tag present but with an empty val should be quarantined/raised
        payload = {
            "entityName": "X",
            "facts": {"us-gaap": {"Revenues": {"units": {"USD": [{"val": ""}]}}}},
        }
        with self.assertRaises(SourceAdapterError):
            EdgarAdapter().extract(payload)


if __name__ == "__main__":
    unittest.main()
