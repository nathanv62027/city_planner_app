"""Phase 2 checks: starting values, formulas, one month of simulation, units.

These cover spec.md validation cases 2, 8, and 9.
"""

import random
import unittest
from dataclasses import dataclass

from game import growth, sim, units
from game.citymap import CityMap
from game.state import GameState, format_date, new_game


def city_map_with_housing():
    """Homes for 40,000 people and 550 commercial jobs (enough for 1,000 people's
    500 workers), so no one is over capacity or unemployed."""
    city = CityMap()
    city.add_zone("residential", (10, 10, 40, 40))
    city.add_zone("commercial", (60, 10, 5, 5))
    return city


@dataclass
class FakeItem:
    """Stand-in for Phase 4 infrastructure: just what upkeep needs."""
    build_cost: float
    in_disrepair: bool = False


class NewGameTests(unittest.TestCase):
    def test_starting_values(self):  # validation case 2
        for seed in range(200):
            state = new_game(random.Random(seed))
            self.assertGreaterEqual(state.population, 100)
            self.assertLessEqual(state.population, 1_000)
            self.assertEqual(state.happiness, 100.0)
            self.assertEqual(state.budget, 8_000_000)
            self.assertEqual(state.month_index, 0)
            self.assertAlmostEqual(state.population_rate, 0.05)

    def test_testing_overrides(self):
        state = new_game(population=300_000, budget=1_000)
        self.assertEqual(state.population, 300_000)
        self.assertEqual(state.budget, 1_000)


class FormulaTests(unittest.TestCase):
    def test_population_rate(self):  # validation case 8
        self.assertAlmostEqual(sim.population_rate(100), 0.05)
        self.assertAlmostEqual(sim.population_rate(50), 0.0)
        self.assertAlmostEqual(sim.population_rate(0), -0.05)

    def test_happiness_formula(self):
        self.assertEqual(sim.happiness(), 100.0)
        self.assertEqual(sim.happiness(pct_disrepair=10, pct_unserved=20, green_bonus=5), 75.0)

    def test_happiness_limits(self):
        self.assertEqual(sim.happiness(green_bonus=10), 100.0)        # never above 100%
        self.assertEqual(sim.happiness(pct_disrepair=80, pct_unserved=50), 0.0)  # never below 0%
        # Green bonus is capped at +10%
        self.assertEqual(sim.happiness(pct_disrepair=30, green_bonus=25), 80.0)

    def test_population_rounding(self):
        self.assertEqual(sim.next_population(1_001, 0.05), 1_051)   # 1,051.05 -> 1,051
        self.assertEqual(sim.next_population(1_000, -0.05), 950)
        self.assertEqual(sim.next_population(0, 0.05), 0)

    def test_income_examples_from_spec(self):
        # 1,000 housed people ($18 each) + 500 filled jobs ($130 each).
        state = GameState(population=1_000, city_map=city_map_with_housing())
        self.assertAlmostEqual(sim.monthly_income(state), 83_000)
        # Happiness no longer changes income directly (no 50% floor).
        state.happiness = 0.0
        self.assertAlmostEqual(sim.monthly_income(state), 83_000)
        state.tax_rate = 150
        self.assertAlmostEqual(sim.monthly_income(state), 124_500)

    def test_expenses(self):
        self.assertEqual(sim.monthly_expenses([], staff=2), 14_000)
        items = [FakeItem(100_000), FakeItem(100_000, in_disrepair=True)]
        # $500 normal upkeep + $1,000 doubled upkeep
        self.assertAlmostEqual(sim.monthly_expenses(items, staff=0), 1_500)


class AdvanceMonthTests(unittest.TestCase):
    def test_starter_city_stays_solvent_while_population_grows_for_twenty_months(self):
        state = new_game(population=100)

        for _ in range(20):
            sim.advance_month(state)

        self.assertGreater(state.population, 100)
        self.assertGreater(state.budget, 0)

    def test_budget_rises_83000(self):  # validation case 9
        state = GameState(
            population=1_000, happiness=100.0, budget=1_000_000,
            city_map=city_map_with_housing(),
        )
        report = sim.advance_month(state)
        self.assertAlmostEqual(state.budget, 1_083_000)
        self.assertAlmostEqual(report.income, 83_000)
        self.assertEqual(report.expenses, 0)

    def test_population_grows_and_date_moves(self):
        state = GameState(
            population=1_000, happiness=100.0, city_map=city_map_with_housing())
        sim.advance_month(state)
        self.assertEqual(state.population, 1_050)
        self.assertEqual(state.month_index, 1)
        self.assertEqual(state.date_text, "February, Year 1")

    def test_expenses_reduce_budget(self):
        state = GameState(
            population=1_000, happiness=100.0, budget=100_000, staff=1,
            city_map=city_map_with_housing(),
        )
        sim.advance_month(state)
        self.assertAlmostEqual(state.budget, 100_000 + 83_000 - 7_000)

    def test_negative_budget_costs_5_points_per_month(self):
        state = GameState(
            population=100, happiness=100.0, budget=-1_000_000,
            city_map=city_map_with_housing(),
        )
        sim.advance_month(state)
        self.assertEqual(state.happiness, 95.0)
        sim.advance_month(state)
        self.assertEqual(state.happiness, 90.0)
        self.assertAlmostEqual(state.population_rate, 0.04)

    def test_penalty_clears_when_budget_recovers(self):
        state = GameState(
            population=1_000, happiness=100.0, budget=-10_000,
            city_map=city_map_with_housing(),
        )
        sim.advance_month(state)   # $83,000 income: budget back above $0
        self.assertGreater(state.budget, 0)
        self.assertEqual(state.happiness, 100.0)


class DateTests(unittest.TestCase):
    def test_format_date(self):
        self.assertEqual(format_date(0), "January, Year 1")
        self.assertEqual(format_date(11), "December, Year 1")
        self.assertEqual(format_date(12), "January, Year 2")


class TierTests(unittest.TestCase):
    def test_tier_boundaries(self):
        self.assertEqual(growth.city_tier(100), "Village")
        self.assertEqual(growth.city_tier(2_499), "Village")
        self.assertEqual(growth.city_tier(2_500), "Town")
        self.assertEqual(growth.city_tier(25_000), "City")
        self.assertEqual(growth.city_tier(250_000), "City")
        self.assertEqual(growth.city_tier(250_001), "Metropolis")


class UnitTests(unittest.TestCase):
    def test_money(self):
        self.assertEqual(units.money(1_000_000), "$1,000,000")
        self.assertEqual(units.money(-5_000), "−$5,000")
        self.assertEqual(units.money_per_month(30_000), "$30,000 per month")

    def test_people(self):
        self.assertEqual(units.people(1), "1 person")
        self.assertEqual(units.people(1_234), "1,234 people")

    def test_percent_and_rate(self):
        self.assertEqual(units.percent(100), "100%")
        self.assertEqual(units.percent(72.25), "72.2%")
        self.assertEqual(units.rate_per_month(0.05), "+5.0% per month")
        self.assertEqual(units.rate_per_month(-0.025), "−2.5% per month")
        self.assertEqual(units.rate_per_month(0), "0.0% per month")

    def test_seconds(self):
        self.assertEqual(units.seconds(1), "1 second")
        self.assertEqual(units.seconds(42), "42 seconds")


if __name__ == "__main__":
    unittest.main()
