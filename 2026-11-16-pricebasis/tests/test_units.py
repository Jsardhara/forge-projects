"""Unit normalization: the reason a price is not a number."""

from __future__ import annotations

import unittest

from pricebasis.units import Basis, format_per_1m, to_per_1m


class TestToPerOneMillion(unittest.TestCase):
    def test_per_token_scales_by_a_million(self):
        self.assertAlmostEqual(to_per_1m(3e-06, "per_token"), 3.0)

    def test_per_1k_tokens_scales_by_a_thousand(self):
        self.assertAlmostEqual(to_per_1m(0.003, "per_1k_tokens"), 3.0)

    def test_per_1m_tokens_is_identity(self):
        self.assertAlmostEqual(to_per_1m(3.0, "per_1m_tokens"), 3.0)

    def test_zero_is_a_measurement_not_a_missing_value(self):
        self.assertEqual(to_per_1m(0.0, "per_token"), 0.0)

    def test_per_character_needs_a_declared_chars_per_token(self):
        self.assertAlmostEqual(to_per_1m(1.5e-05, "per_character", chars_per_token=4.0), 60.0)

    def test_per_character_without_a_ratio_is_unmeasurable(self):
        self.assertIsNone(to_per_1m(1.5e-05, "per_character"))

    def test_a_ratio_of_zero_is_not_a_measurement(self):
        self.assertIsNone(to_per_1m(1.5e-05, "per_character", chars_per_token=0.0))

    def test_unknown_unit_is_unmeasurable(self):
        self.assertIsNone(to_per_1m(1.0, "per_furlong"))

    def test_missing_unit_is_unmeasurable(self):
        self.assertIsNone(to_per_1m(1.0, None))

    def test_non_numeric_value_is_unmeasurable(self):
        self.assertIsNone(to_per_1m("3.00", "per_token"))

    def test_the_phantom_thousandfold_cut(self):
        """A unit switch is not a price change."""
        old = to_per_1m(0.015, "per_1k_tokens")
        new = to_per_1m(15.0, "per_1m_tokens")
        self.assertAlmostEqual(old, new)
        self.assertAlmostEqual((new - old) / old, 0.0)

    def test_the_phantom_hundredfold_cut_in_the_other_direction(self):
        old = to_per_1m(0.015, "per_1k_tokens")
        new = to_per_1m(1.5e-05, "per_token")
        self.assertAlmostEqual(old, new)


class TestBasis(unittest.TestCase):
    def test_defaults_are_standard_and_base(self):
        basis = Basis(unit="per_token", currency="USD")
        self.assertEqual(basis.serving, "standard")
        self.assertEqual(basis.tier, "base")

    def test_basis_is_hashable_and_frozen(self):
        basis = Basis(unit="per_token", currency="USD")
        self.assertEqual(hash(basis), hash(Basis(unit="per_token", currency="USD")))
        with self.assertRaises(Exception):
            basis.unit = "per_1k_tokens"

    def test_describe_names_every_component(self):
        basis = Basis(unit="per_1k_tokens", currency="USD",
                      serving="batch", tier="above:200000")
        described = basis.describe()
        for fragment in ("per_1k_tokens", "USD", "batch", "above:200000"):
            self.assertIn(fragment, described)


class TestFormat(unittest.TestCase):
    def test_sub_dollar_prices_keep_four_decimals(self):
        self.assertEqual(format_per_1m(0.075), "0.0750")

    def test_dollar_prices_keep_two(self):
        self.assertEqual(format_per_1m(15.0), "15.00")

    def test_unmeasurable_renders_as_a_word_not_a_zero(self):
        self.assertEqual(format_per_1m(None), "UNMEASURED")


if __name__ == "__main__":
    unittest.main()
