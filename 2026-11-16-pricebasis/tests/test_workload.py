"""Workload parsing and cost per task."""

from __future__ import annotations

import unittest

from pricebasis.workload import WorkloadError, cost_per_task, parse_workload


class TestParse(unittest.TestCase):
    def test_parses_named_token_counts(self):
        self.assertEqual(parse_workload("input=20000,cached_input=80000,output=8000"),
                         {"input": 20000, "cached_input": 80000, "output": 8000})

    def test_whitespace_and_trailing_commas_are_tolerated(self):
        self.assertEqual(parse_workload(" input = 10 , output=2 , "),
                         {"input": 10, "output": 2})

    def test_a_zero_count_is_kept_because_zero_is_a_measurement(self):
        self.assertEqual(parse_workload("input=0"), {"input": 0})

    def test_a_missing_equals_is_refused(self):
        with self.assertRaises(WorkloadError) as caught:
            parse_workload("input 10")
        self.assertIn("class=count", str(caught.exception))

    def test_an_unknown_class_is_refused(self):
        with self.assertRaises(WorkloadError) as caught:
            parse_workload("images=10")
        self.assertIn("images", str(caught.exception))

    def test_a_non_integer_count_is_refused(self):
        with self.assertRaises(WorkloadError) as caught:
            parse_workload("input=lots")
        self.assertIn("whole number", str(caught.exception))

    def test_a_negative_count_is_refused(self):
        with self.assertRaises(WorkloadError) as caught:
            parse_workload("input=-5")
        self.assertIn("negative", str(caught.exception))

    def test_an_empty_spec_is_refused(self):
        with self.assertRaises(WorkloadError):
            parse_workload("")

    def test_none_is_refused(self):
        with self.assertRaises(WorkloadError):
            parse_workload(None)


class TestCost(unittest.TestCase):
    def test_sums_each_class_at_its_own_price(self):
        prices = {"input": 3.0, "cached_input": 0.3, "output": 15.0}
        cost = cost_per_task(prices, {"input": 20000, "cached_input": 80000, "output": 8000})
        self.assertAlmostEqual(cost, 0.204)

    def test_an_unpriced_class_makes_the_whole_cost_unmeasurable(self):
        prices = {"input": 3.0, "output": None}
        self.assertIsNone(cost_per_task(prices, {"input": 1000, "output": 100}))

    def test_a_zero_token_class_is_not_looked_up(self):
        prices = {"input": 3.0}
        self.assertAlmostEqual(cost_per_task(prices, {"input": 1000, "output": 0}), 0.003)

    def test_no_workload_means_no_cost(self):
        self.assertIsNone(cost_per_task({"input": 3.0}, None))

    def test_a_free_class_costs_nothing_and_is_not_missing(self):
        prices = {"input": 0.0}
        self.assertEqual(cost_per_task(prices, {"input": 5000}), 0.0)


if __name__ == "__main__":
    unittest.main()
