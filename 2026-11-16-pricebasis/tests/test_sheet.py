"""Sheet loading: inherit, override, and refuse to guess."""

from __future__ import annotations

import json
import os
import tempfile
import unittest

import fixtures
from pricebasis.model import SheetError
from pricebasis.sheet import detect_format, load_litellm, load_native, load_snapshot


class TestNative(unittest.TestCase):
    def test_reads_sheet_metadata_and_rows(self):
        payload = fixtures.sheet([fixtures.row("m1", input=3e-06, output=1.5e-05)])
        snap = load_native(payload)
        self.assertEqual(snap.sheet, fixtures.DEFAULT_SHEET)
        self.assertEqual(snap.fetched_at, fixtures.DEFAULT_FETCHED)
        self.assertEqual(len(snap.rows), 1)
        self.assertEqual(snap.rows[0].model, "m1")
        self.assertEqual(snap.rows[0].vendor, "acme")

    def test_rows_inherit_the_sheet_unit_and_currency(self):
        payload = fixtures.sheet([fixtures.row("m1", input=3.0)],
                                 unit="per_1m_tokens", currency="USD")
        row = load_native(payload).rows[0]
        self.assertEqual(row.basis.unit, "per_1m_tokens")
        self.assertEqual(row.basis.currency, "USD")

    def test_a_row_override_wins_over_the_sheet(self):
        payload = fixtures.sheet([fixtures.row("m1", input=3e-06, unit="per_token")],
                                 unit="per_1m_tokens")
        row = load_native(payload).rows[0]
        self.assertEqual(row.basis.unit, "per_token")

    def test_an_unstated_unit_stays_unstated(self):
        payload = fixtures.sheet([fixtures.row("m1", input=3.0)], unit=None)
        row = load_native(payload).rows[0]
        self.assertIsNone(row.basis.unit)

    def test_an_unstated_currency_stays_unstated(self):
        payload = fixtures.sheet([fixtures.row("m1", input=3.0)], currency=None)
        row = load_native(payload).rows[0]
        self.assertIsNone(row.basis.currency)

    def test_serving_and_tier_are_carried_per_row(self):
        payload = fixtures.sheet([
            fixtures.row("m1", input=3.0, serving="batch", tier="above:200000"),
        ])
        row = load_native(payload).rows[0]
        self.assertEqual(row.basis.serving, "batch")
        self.assertEqual(row.basis.tier, "above:200000")

    def test_unknown_extra_fields_are_ignored_not_fatal(self):
        payload = fixtures.sheet([fixtures.row("m1", input=3.0, notes="hand edited")])
        self.assertEqual(len(load_native(payload).rows), 1)

    def test_vendor_claimed_task_cost_is_carried(self):
        payload = fixtures.sheet([
            fixtures.row("m1", input=3.0, vendor_claimed_task_cost=1.67),
        ])
        row = load_native(payload).rows[0]
        self.assertAlmostEqual(row.vendor_claimed_task_cost, 1.67)

    def test_a_row_without_a_model_names_its_index(self):
        payload = fixtures.sheet([fixtures.row("m1", input=3.0), {"input": 1.0}])
        with self.assertRaises(SheetError) as caught:
            load_native(payload)
        self.assertIn("index 1", str(caught.exception))

    def test_a_non_dict_row_is_refused(self):
        payload = fixtures.sheet(["m1"])
        with self.assertRaises(SheetError):
            load_native(payload)

    def test_missing_rows_is_refused(self):
        with self.assertRaises(SheetError) as caught:
            load_native({"sheet": "x", "fetched_at": fixtures.DEFAULT_FETCHED})
        self.assertIn("rows", str(caught.exception))

    def test_missing_sheet_name_is_refused(self):
        with self.assertRaises(SheetError) as caught:
            load_native({"fetched_at": fixtures.DEFAULT_FETCHED, "rows": []})
        self.assertIn("sheet", str(caught.exception))

    def test_missing_fetched_at_is_refused(self):
        with self.assertRaises(SheetError) as caught:
            load_native({"sheet": "x", "rows": []})
        self.assertIn("fetched_at", str(caught.exception))

    def test_duplicate_keys_are_refused_because_one_would_shadow_the_other(self):
        payload = fixtures.sheet([
            fixtures.row("m1", input=3.0),
            fixtures.row("m1", input=4.0),
        ])
        with self.assertRaises(SheetError) as caught:
            load_native(payload)
        self.assertIn("duplicate", str(caught.exception).lower())


class TestLitellm(unittest.TestCase):
    def test_maps_per_token_fields_to_the_canonical_classes(self):
        payload = {"openai/gpt-x": fixtures.litellm_entry(
            provider="openai", input=2.5e-06, output=1e-05,
            cache_read=2.5e-07, cache_write=3.125e-06)}
        row = load_litellm(payload).rows[0]
        self.assertEqual(row.model, "openai/gpt-x")
        self.assertEqual(row.vendor, "openai")
        self.assertEqual(row.basis.unit, "per_token")
        self.assertEqual(row.basis.serving, "standard")
        self.assertAlmostEqual(row.prices["input"], 2.5e-06)
        self.assertAlmostEqual(row.prices["cached_input"], 2.5e-07)
        self.assertAlmostEqual(row.prices["cache_write"], 3.125e-06)
        self.assertAlmostEqual(row.prices["output"], 1e-05)

    def test_an_entry_with_only_batch_fields_is_a_batch_row(self):
        payload = {"m": fixtures.litellm_entry(
            provider="openai", input_cost_per_token_batches=1.25e-06)}
        row = load_litellm(payload).rows[0]
        self.assertEqual(row.basis.serving, "batch")
        self.assertAlmostEqual(row.prices["input"], 1.25e-06)

    def test_an_entry_with_no_token_price_at_all_is_kept_and_flagged(self):
        payload = {"m": {"litellm_provider": "fal_ai", "mode": "image_generation"}}
        snap = load_litellm(payload)
        self.assertEqual(len(snap.rows), 1)
        self.assertIsNone(snap.rows[0].prices["input"])
        self.assertIn("no token price", snap.rows[0].note)

    def test_the_litellm_file_has_no_sheet_name_so_the_basename_is_used(self):
        payload = {"m": fixtures.litellm_entry(provider="openai", input=1e-06)}
        snap = load_litellm(payload, name="prices.json")
        self.assertEqual(snap.sheet, "prices.json")

    def test_an_empty_payload_is_refused(self):
        with self.assertRaises(SheetError):
            load_litellm({})


class TestDetection(unittest.TestCase):
    def test_rows_key_means_native(self):
        self.assertEqual(detect_format({"sheet": "x", "rows": []}), "native")

    def test_litellm_provider_means_litellm(self):
        self.assertEqual(detect_format({"m": {"litellm_provider": "openai"}}), "litellm")

    def test_an_unrecognised_shape_is_refused(self):
        with self.assertRaises(SheetError):
            detect_format({"hello": "world"})


class TestLoadSnapshot(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="pb-sheet-")

    def test_loads_native_from_disk(self):
        path = fixtures.write_json(self.dir, "s.json",
                                   fixtures.sheet([fixtures.row("m1", input=3.0)]))
        snap = load_snapshot(path)
        self.assertEqual(len(snap.rows), 1)
        self.assertEqual(snap.source_path, path)

    def test_a_missing_file_names_the_path(self):
        missing = os.path.join(self.dir, "nope.json")
        with self.assertRaises(SheetError) as caught:
            load_snapshot(missing)
        self.assertIn(missing, str(caught.exception))

    def test_malformed_json_names_the_path(self):
        path = fixtures.write_text(self.dir, "bad.json", "{not json")
        with self.assertRaises(SheetError) as caught:
            load_snapshot(path)
        self.assertIn(path, str(caught.exception))

    def test_a_json_array_at_the_top_level_is_refused(self):
        path = fixtures.write_text(self.dir, "arr.json", json.dumps([1, 2, 3]))
        with self.assertRaises(SheetError):
            load_snapshot(path)

    def test_an_explicit_format_overrides_detection(self):
        path = fixtures.write_json(self.dir, "l.json",
                                   {"m": fixtures.litellm_entry(provider="openai", input=1e-06)})
        snap = load_snapshot(path, fmt="litellm")
        self.assertEqual(snap.rows[0].vendor, "openai")


if __name__ == "__main__":
    unittest.main()
