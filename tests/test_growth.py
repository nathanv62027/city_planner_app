"""City-tier and zone-development checks from spec.md."""

import unittest

from game import growth, sim
from game.citymap import CityMap
from game.state import GameState, Infrastructure, new_game


class GrowthTests(unittest.TestCase):
    def setUp(self):
        city_map = CityMap()
        self.zone = city_map.add_zone("commercial", (10, 10, 4, 4))
        self.road = city_map.add_road(10, 9, 13, 9)
        city_map.add_zone("residential", (100, 100, 120, 100))
        self.state = GameState(population=300_000, city_map=city_map)

    def advance(self, months):
        for _ in range(months):
            sim.advance_month(self.state)

    def test_tier_boundaries_set_development_cap(self):
        cases = (
            (2_499, "Village", 1),
            (2_500, "Town", 2),
            (25_000, "City", 3),
            (250_001, "Metropolis", 4),
        )
        for population, tier, cap in cases:
            with self.subTest(population=population):
                self.assertEqual(growth.city_tier(population), tier)
                self.assertEqual(growth.maximum_development_level(population), cap)

    def test_well_served_zone_advances_one_level_every_six_months(self):
        self.advance(5)
        self.assertEqual(self.zone.development_level, 1)
        self.advance(1)
        self.assertEqual(self.zone.development_level, 2)
        self.advance(5)
        self.assertEqual(self.zone.development_level, 2)
        self.advance(1)
        self.assertEqual(self.zone.development_level, 3)
        self.advance(6)
        self.assertEqual(self.zone.development_level, 4)
        self.advance(6)
        self.assertEqual(self.zone.development_level, 4)

    def test_small_city_caps_zones_at_level_one(self):
        self.state.population = 1_000
        self.advance(12)
        self.assertEqual(self.zone.development_level, 1)

    def test_well_served_starter_zone_reaches_metropolis_level(self):
        state = new_game(population=300_000)
        state.city_map.add_zone("residential", (100, 100, 120, 100))
        state.happiness = sim.current_happiness(state)
        state.population_rate = sim.population_rate(state.happiness)
        commercial_zone = next(
            zone for zone in state.city_map.zones if zone.kind == "commercial")
        for _ in range(18):
            sim.advance_month(state)
        self.assertEqual(commercial_zone.development_level, 4)

    def test_growth_requires_adjacent_completed_road(self):
        self.state.city_map.roads.remove(self.road)
        self.advance(6)
        self.assertEqual(self.zone.development_level, 1)

    def test_unserved_zone_drops_one_level_after_six_months(self):
        self.zone.development_level = 3
        self.zone.water_served = False
        self.advance(5)
        self.assertEqual(self.zone.development_level, 3)
        self.advance(1)
        self.assertEqual(self.zone.development_level, 2)

    def test_disrepair_on_adjacent_road_causes_neglect(self):
        self.zone.development_level = 3
        self.state.infrastructure.append(Infrastructure(
            id=1, kind="asphalt_road", build_cost=100_000, lifetime_months=12,
            target_type="road", target_id=self.road.id, x=11, y=9, age_months=12,
        ))
        self.advance(6)
        self.assertEqual(self.zone.development_level, 2)

    def test_construction_pauses_zone_development(self):
        self.zone.development_level = 2
        self.zone.under_construction = True
        self.zone.growth_months = 4
        self.advance(6)
        self.assertEqual(self.zone.development_level, 2)
        self.assertEqual(self.zone.growth_months, 0)
        self.assertEqual(self.zone.neglect_months, 0)

    def test_population_tier_caps_existing_development(self):
        self.zone.development_level = 4
        self.state.population = 1_000
        self.advance(1)
        self.assertEqual(self.zone.development_level, 1)


if __name__ == "__main__":
    unittest.main()
