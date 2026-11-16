"""The diff: what counts as a price change, and what must not."""

from __future__ import annotations

import unittest

import fixtures
from pricebasis.diff import compare
from pricebasis.model import SheetError
from pricebasis.sheet import load_native

WORK = {"input": 20000, "cached_input": 80000, "output": 8000}


def snap(rows, **kw):
    return load_native(fixtures.sheet(rows, **kw))


def kinds(result):
    return sorted(row.kind for row in result.rows)


class TestNoChange(unittest.TestCase):
    def test_identical_sheets_have_no_changes(self):
        rows = [fixtures.row("m1", input=3e-06, output=1.5e-05)]
        result = compare(snap(rows), snap(rows))
        self.assertEqual(kinds(result), ["UNCHANGED"])
        self.assertEqual(result.compared, 1)

    def test_a_sub_nano_relative_jitter_is_not_a_change(self):
        old = snap([fixtures.row("m1", input=3.0)])
        new = snap([fixtures.row("m1", input=3.000000000001)])
        result = compare(old, new, tolerance=1e-9)
        self.assertEqual(kinds(result), ["UNCHANGED"])

    def test_a_one_percent_change_survives_the_default_tolerance(self):
        old = snap([fixtures.row("m1", input=3.0)])
        new = snap([fixtures.row("m1", input=3.03)])
        self.assertEqual(kinds(compare(old, new)), ["CHANGED"])


class TestUnitIsNotAPriceChange(unittest.TestCase):
    def test_switching_the_published_unit_is_not_a_cut(self):
        """per-1K 0.015 and per-1M 15.0 are the same price."""
        old = snap([fixtures.row("m1", input=0.015)], unit="per_1k_tokens")
        new = snap([fixtures.row("m1", input=15.0)], unit="per_1m_tokens")
        result = compare(old, new)
        self.assertEqual(kinds(result), ["UNCHANGED"])

    def test_a_real_change_behind_a_unit_switch_is_measured_on_normalized_values(self):
        old = snap([fixtures.row("m1", input=0.015)], unit="per_1k_tokens")
        new = snap([fixtures.row("m1", input=30.0)], unit="per_1m_tokens")
        result = compare(old, new)
        change = result.rows[0]
        self.assertEqual(change.kind, "CHANGED")
        self.assertAlmostEqual(change.classes[0].old_usd, 15.0)
        self.assertAlmostEqual(change.classes[0].new_usd, 30.0)
        self.assertAlmostEqual(change.classes[0].pct, 100.0)

    def test_per_character_compares_once_a_ratio_is_declared(self):
        old = snap([fixtures.row("m1", input=1.5e-05)], unit="per_character")
        new = snap([fixtures.row("m1", input=3.0e-05)], unit="per_character")
        result = compare(old, new, chars_per_token=4.0)
        self.assertAlmostEqual(result.rows[0].classes[0].old_usd, 60.0)
        self.assertAlmostEqual(result.rows[0].classes[0].pct, 100.0)

    def test_per_character_without_a_ratio_is_unmeasured_not_zero(self):
        old = snap([fixtures.row("m1", input=1.5e-05)], unit="per_character")
        new = snap([fixtures.row("m1", input=1.5e-05)], unit="per_character")
        result = compare(old, new)
        self.assertEqual(result.compared, 0)
        self.assertEqual(len(result.unmeasured), 2)
        self.assertIn("per_character", result.unmeasured[0].unmeasured)


class TestServingAndTier(unittest.TestCase):
    def test_a_standard_row_replaced_by_a_batch_row_is_rebased_not_a_cut(self):
        old = snap([fixtures.row("m1", input=3.0, output=15.0)])
        new = snap([fixtures.row("m1", input=1.5, output=7.5, serving="batch")])
        result = compare(old, new)
        self.assertEqual(kinds(result), ["REBASED"])
        change = result.rows[0]
        self.assertIsNone(change.classes[0].pct)
        self.assertIn("serving", change.note)

    def test_a_base_row_replaced_by_a_long_context_tier_is_rebased(self):
        old = snap([fixtures.row("m1", input=3.0)])
        new = snap([fixtures.row("m1", input=6.0, tier="above:200000")])
        result = compare(old, new)
        self.assertEqual(kinds(result), ["REBASED"])
        self.assertIn("tier", result.rows[0].note)

    def test_a_rebase_never_carries_a_percentage(self):
        old = snap([fixtures.row("m1", input=3.0)])
        new = snap([fixtures.row("m1", input=6.0, tier="above:200000")])
        self.assertIsNone(compare(old, new).rows[0].classes[0].pct)

    def test_both_servings_present_on_both_sides_compare_independently(self):
        old = snap([
            fixtures.row("m1", input=3.0),
            fixtures.row("m1", input=1.5, serving="batch"),
        ])
        new = snap([
            fixtures.row("m1", input=3.0),
            fixtures.row("m1", input=1.2, serving="batch"),
        ])
        result = compare(old, new)
        self.assertEqual(kinds(result), ["CHANGED", "UNCHANGED"])
        changed = [r for r in result.rows if r.kind == "CHANGED"][0]
        self.assertEqual(changed.serving, "batch")


class TestLifecycle(unittest.TestCase):
    def test_a_model_that_disappears_is_retired(self):
        old = snap([fixtures.row("m1", input=3.0), fixtures.row("m2", input=1.0)])
        new = snap([fixtures.row("m1", input=3.0)])
        result = compare(old, new)
        self.assertIn("RETIRED", kinds(result))
        retired = [r for r in result.rows if r.kind == "RETIRED"][0]
        self.assertEqual(retired.model, "m2")
        self.assertEqual(result.compared, 1)

    def test_a_model_that_appears_is_added_and_not_a_price_change(self):
        old = snap([fixtures.row("m1", input=3.0)])
        new = snap([fixtures.row("m1", input=3.0), fixtures.row("m2", input=1.0)])
        result = compare(old, new)
        added = [r for r in result.rows if r.kind == "ADDED"][0]
        self.assertEqual(added.model, "m2")
        self.assertIsNone(added.classes[0].pct)

    def test_an_explicit_alias_makes_a_rename_continuous(self):
        old = snap([fixtures.row("fable-5", input=3.0, output=15.0)])
        new = snap([fixtures.row("gpt-5.6-sol", input=1.5, output=7.5)])
        result = compare(old, new, aliases={"fable-5": "gpt-5.6-sol"})
        self.assertEqual(kinds(result), ["RENAMED"])
        change = result.rows[0]
        self.assertEqual(change.model, "gpt-5.6-sol")
        self.assertEqual(change.old_model, "fable-5")
        self.assertAlmostEqual(change.classes[0].pct, -50.0)

    def test_a_rename_is_detected_from_the_display_name(self):
        old = snap([fixtures.row("acme/opus-5.5", input=3.0, display_name="Opus 5.5")])
        new = snap([fixtures.row("acme/opus-5-5", input=3.0, display_name="Opus 5.5")])
        result = compare(old, new)
        self.assertEqual(kinds(result), ["RENAMED"])

    def test_an_ambiguous_display_name_is_not_treated_as_a_rename(self):
        old = snap([
            fixtures.row("a/opus", input=3.0, display_name="Opus"),
            fixtures.row("b/opus", input=3.0, display_name="Opus"),
        ])
        new = snap([
            fixtures.row("a/opus-v2", input=3.0, display_name="Opus"),
            fixtures.row("b/opus-v2", input=3.0, display_name="Opus"),
        ])
        result = compare(old, new)
        self.assertNotIn("RENAMED", kinds(result))
        self.assertEqual(kinds(result), ["ADDED", "ADDED", "RETIRED", "RETIRED"])

    def test_an_alias_pointing_at_nothing_falls_back_to_added_and_retired(self):
        old = snap([fixtures.row("m1", input=3.0)])
        new = snap([fixtures.row("m2", input=3.0)])
        result = compare(old, new, aliases={"m1": "does-not-exist"})
        self.assertEqual(kinds(result), ["ADDED", "RETIRED"])


class TestWorkCost(unittest.TestCase):
    def test_a_cached_input_cut_is_measured_against_the_declared_mix(self):
        old = snap([fixtures.row("m1", input=3.0, cached_input=0.3, output=15.0)])
        new = snap([fixtures.row("m1", input=3.0, cached_input=0.15, output=15.0)])
        result = compare(old, new, workload=WORK)
        change = result.rows[0]
        self.assertEqual(change.classes[0].token_class, "cached_input")
        self.assertAlmostEqual(change.classes[0].pct, -50.0)
        self.assertAlmostEqual(change.work_old, 0.204)
        self.assertAlmostEqual(change.work_new, 0.192)
        self.assertAlmostEqual(change.work_pct, -5.882352941176471)

    def test_an_input_cut_on_an_output_heavy_workload_moves_the_bill_less(self):
        old = snap([fixtures.row("m1", input=3.0, cached_input=0.3, output=15.0)])
        new = snap([fixtures.row("m1", input=1.5, cached_input=0.3, output=15.0)])
        change = compare(old, new, workload=WORK).rows[0]
        self.assertAlmostEqual(change.classes[0].pct, -50.0)
        self.assertGreater(change.work_pct, -25.0)

    def test_a_workload_needing_a_class_the_row_does_not_price_is_unmeasurable(self):
        old = snap([fixtures.row("m1", input=3.0, cached_input=0.3, output=15.0)])
        new = snap([fixtures.row("m1", input=3.0, output=15.0)])
        change = compare(old, new, workload=WORK).rows[0]
        self.assertAlmostEqual(change.work_old, 0.204)
        self.assertIsNone(change.work_new)
        self.assertIsNone(change.work_pct)

    def test_a_rebase_withholds_the_work_cost_percentage_too(self):
        """A batch row is cheaper by construction; that is not a saving."""
        old = snap([fixtures.row("m1", input=3.0, cached_input=0.3, output=15.0)])
        new = snap([fixtures.row("m1", input=1.5, cached_input=0.15, output=7.5,
                                 serving="batch")])
        change = compare(old, new, workload=WORK).rows[0]
        self.assertEqual(change.kind, "REBASED")
        self.assertAlmostEqual(change.work_old, 0.204)
        self.assertAlmostEqual(change.work_new, 0.102)
        self.assertIsNone(change.work_pct)

    def test_no_workload_means_no_work_cost_rather_than_a_guess(self):
        old = snap([fixtures.row("m1", input=3.0)])
        new = snap([fixtures.row("m1", input=1.5)])
        change = compare(old, new).rows[0]
        self.assertIsNone(change.work_old)
        self.assertIsNone(change.work_pct)

    def test_a_zero_token_class_is_not_a_missing_price(self):
        old = snap([fixtures.row("m1", input=3.0, output=15.0)])
        new = snap([fixtures.row("m1", input=1.5, output=15.0)])
        change = compare(old, new, workload={"input": 1000}).rows[0]
        self.assertIsNotNone(change.work_pct)


class TestRefusals(unittest.TestCase):
    def test_two_different_sheets_are_not_compared(self):
        old = snap([fixtures.row("m1", input=3.0)], name="sheet-a")
        new = snap([fixtures.row("m1", input=3.0)], name="sheet-b")
        with self.assertRaises(SheetError) as caught:
            compare(old, new)
        self.assertIn("sheet-name", str(caught.exception))

    def test_currency_change_is_rebased_not_a_conversion(self):
        old = snap([fixtures.row("m1", input=3.0)])
        new = snap([fixtures.row("m1", input=3.0, currency="EUR")])
        result = compare(old, new)
        self.assertEqual(kinds(result), ["REBASED"])
        self.assertIn("currency", result.rows[0].note)

    def test_a_row_with_no_unit_is_counted_as_unmeasured(self):
        old = snap([fixtures.row("m1", input=3.0)], unit=None)
        new = snap([fixtures.row("m1", input=1.5)], unit=None)
        result = compare(old, new)
        self.assertEqual(result.compared, 0)
        self.assertEqual(len(result.unmeasured), 2)
        self.assertEqual(kinds(result), [])


class TestOrdering(unittest.TestCase):
    def test_class_changes_are_emitted_in_a_fixed_order(self):
        old = snap([fixtures.row("m1", input=3.0, cached_input=0.3, output=15.0)])
        new = snap([fixtures.row("m1", input=1.5, cached_input=0.15, output=7.5)])
        change = compare(old, new).rows[0]
        self.assertEqual([c.token_class for c in change.classes],
                         ["input", "cached_input", "output"])

    def test_rows_are_ordered_by_model_then_serving_then_tier(self):
        old = snap([
            fixtures.row("b", input=3.0),
            fixtures.row("a", input=3.0, serving="batch"),
            fixtures.row("a", input=3.0),
        ])
        new = snap([
            fixtures.row("b", input=3.0),
            fixtures.row("a", input=3.0, serving="batch"),
            fixtures.row("a", input=3.0),
        ])
        keys = [(r.model, r.serving, r.tier) for r in compare(old, new).rows]
        self.assertEqual(keys, [("a", "batch", "base"), ("a", "standard", "base"),
                                ("b", "standard", "base")])


if __name__ == "__main__":
    unittest.main()
