"""Residential capacity and overcrowding behavior."""

import unittest

from game import economy, sim, todo
from game.citymap import CELL_ACRES, CityMap, RESIDENTS_PER_CELL
from game.state import new_game


class ResidentialCapacityTests(unittest.TestCase):
    def test_starter_city_capacity(self):
        state = new_game(population=1_000)
        residential_cells = sum(
            zone.w * zone.h
            for zone in state.city_map.zones
            if zone.kind == "residential"
        )
        residential_acres = sum(
            zone.acres
            for zone in state.city_map.zones
            if zone.kind == "residential"
        )

        self.assertEqual(CELL_ACRES, 2.5)
        self.assertEqual(RESIDENTS_PER_CELL, 25)
        self.assertEqual(residential_cells, 48)
        self.assertEqual(residential_acres, 120)
        self.assertEqual(state.city_map.residential_capacity, 1_200)

    def test_capacity_counts_only_completed_residential_cells(self):
        city = CityMap()
        residential = city.add_zone("residential", (10, 10, 2, 3))
        city.add_zone("commercial", (20, 10, 2, 3))

        self.assertEqual(city.residential_capacity, 150)
        residential.under_construction = True
        self.assertEqual(city.residential_capacity, 0)

    def test_housing_need_reports_over_capacity_people_and_share(self):
        state = new_game(population=1_500)

        need = todo.housing_need(state)

        self.assertEqual((need.affected_people, need.percent_affected), (300, 20.0))
        self.assertIn("300 people", need.title)
        self.assertIn("20%", need.title)
        # 20 points for the housing shortage, plus unemployment (750 workers,
        # 504 jobs); the park adds its green bonus.
        green_bonus = sim.city_conditions(state)[2]
        self.assertAlmostEqual(
            state.happiness, 80.0 + green_bonus - economy.unemployment_penalty(state))

    def test_no_housing_need_when_population_fits(self):
        state = new_game(population=1_200)

        self.assertIsNone(todo.housing_need(state))
        self.assertEqual(sim.housing_shortage(state), (0, 0.0))

    def test_completed_residential_capacity_clears_housing_need(self):
        state = new_game(population=1_500)
        zone = state.city_map.add_zone("residential", (100, 100, 12, 1))
        zone.under_construction = True

        self.assertIsNotNone(todo.housing_need(state))
        zone.under_construction = False
        self.assertIsNone(todo.housing_need(state))

    def test_population_can_exceed_capacity_and_happiness_uses_overflow_share(self):
        state = new_game(population=1_200)
        expected = sim.next_population(1_200, state.population_rate)

        sim.advance_month(state)

        self.assertEqual(state.population, expected)
        self.assertGreater(state.population, state.city_map.residential_capacity)
        over = state.population - 1_200
        self.assertAlmostEqual(
            state.happiness,
            100 + sim.city_conditions(state)[2] - 100 * over / state.population
            - economy.unemployment_penalty(state),
        )


if __name__ == "__main__":
    unittest.main()
