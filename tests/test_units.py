"""Verify that each number formatter appends the value's unit."""

import unittest

from game import units


class UnitFormattingTests(unittest.TestCase):
    def test_money_uses_dollar_sign(self):
        self.assertEqual(units.money(1_250), "$1,250")

    def test_monthly_money_names_the_period(self):
        self.assertEqual(units.money_per_month(1_250), "$1,250 per month")

    def test_people_names_person_count(self):
        self.assertEqual(units.people(2), "2 people")

    def test_generic_counts_include_the_unit(self):
        self.assertEqual(units.count(1, "task", "tasks"), "1 task")
        self.assertEqual(
            units.count(2, "staff member", "staff members"), "2 staff members")

    def test_calendar_year_is_labeled(self):
        self.assertEqual(units.year(3), "Year 3")

    def test_ordinals_are_formatted(self):
        self.assertEqual(units.ordinal(3), "3rd")
        self.assertEqual(units.ordinal(11), "11th")

    def test_development_levels_are_labeled(self):
        self.assertEqual(units.development_level(2), "Development level 2")

    def test_percent_uses_percent_sign(self):
        self.assertEqual(units.percent(72), "72%")

    def test_rate_names_monthly_period(self):
        self.assertEqual(units.rate_per_month(0.025), "+2.5% per month")

    def test_seconds_are_labeled(self):
        self.assertEqual(units.seconds(1), "1 second")
        self.assertEqual(units.seconds(2), "2 seconds")

    def test_months_are_labeled(self):
        self.assertEqual(units.months(1), "1 month")
        self.assertEqual(units.months(3), "3 months")

    def test_duration_years_are_labeled(self):
        self.assertEqual(units.years(1), "1 year")
        self.assertEqual(units.years(2.5), "2.5 years")

    def test_acres_are_labeled(self):
        self.assertEqual(units.acres(1), "1.0 acre")
        self.assertEqual(units.acres(2.5), "2.5 acres")

    def test_miles_are_labeled(self):
        self.assertEqual(units.miles(1), "1.00 miles")


if __name__ == "__main__":
    unittest.main()
