"""Phase 4 aging, upkeep, happiness, and repair-need generation."""

import unittest

from game import sim, todo
from game.state import new_game


class DisrepairTests(unittest.TestCase):
    def test_assets_age_into_disrepair_and_create_needs(self):
        state = new_game(population=1_000)
        asset = next(item for item in state.infrastructure if item.kind == "asphalt_road")
        asset.age_months = asset.lifetime_months - 1
        original_upkeep = sim.item_upkeep(asset.build_cost, False)

        sim.advance_month(state)

        self.assertTrue(asset.in_disrepair)
        self.assertLess(state.happiness, 100)
        self.assertAlmostEqual(sim.item_upkeep(asset.build_cost, True), original_upkeep * 2)
        need = next(item for item in todo.generate_needs(state)
                    if item.infrastructure_id == asset.id)
        road = next(item for item in state.city_map.roads if item.id == asset.target_id)
        self.assertIn(road.name, need.title)
        self.assertEqual((need.x, need.y), (asset.x, asset.y))

    def test_unserved_zone_reduces_happiness(self):
        state = new_game(population=1_000)
        zone = state.city_map.zones[0]
        water_main = next(
            asset for asset in state.infrastructure
            if asset.target_type == "zone" and asset.target_id == zone.id
            and asset.kind.startswith("water_main")
        )
        water_main.age_months = water_main.lifetime_months
        sim.refresh_utility_service(state)
        self.assertFalse(zone.water_served)
        self.assertLess(sim.city_conditions(state)[1], 100)
        self.assertLess(sim.happiness(*sim.city_conditions(state)), 100)

    def test_zone_under_construction_is_not_served(self):
        state = new_game(population=1_000)
        zone = state.city_map.add_zone("residential", (10, 10, 4, 6))
        zone.under_construction = True
        self.assertEqual(sim.city_conditions(state)[1], 100.0 / len(state.city_map.zones))


if __name__ == "__main__":
    unittest.main()
