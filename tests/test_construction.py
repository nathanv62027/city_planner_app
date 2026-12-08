"""Phase 4 budget enforcement and monthly construction progress."""

import unittest

from game import catalog, construction, sim
from game.state import new_game


class ConstructionTests(unittest.TestCase):
    def test_spending_limit_leaves_state_unchanged(self):
        state = new_game(population=1_000, budget=1_000)
        road = state.city_map.roads[0]
        option = catalog.road_options(1, staff=0)[0]
        before = state.budget

        self.assertFalse(construction.start_project(
            state, option, "road", road.id, road.x1, road.y1))
        self.assertEqual(state.budget, before)
        self.assertEqual(state.projects, [])

    def test_zone_is_paid_up_front_and_finishes_after_its_months(self):
        state = new_game(population=1_000)
        zone = state.city_map.add_zone("residential", (10, 10, 4, 6))
        option = catalog.zone_option("residential", zone.acres)
        budget_before = state.budget

        self.assertTrue(construction.start_project(
            state, option, "zone", zone.id, zone.x, zone.y))
        self.assertEqual(state.budget, budget_before - option.cost)
        self.assertTrue(zone.under_construction)
        self.assertEqual(zone.months_remaining, option.months)
        for _ in range(option.months - 1):
            sim.advance_month(state)
            self.assertTrue(zone.under_construction)
        sim.advance_month(state)
        self.assertFalse(zone.under_construction)
        self.assertEqual(zone.months_remaining, 0)
        self.assertFalse(state.projects)
        self.assertTrue(any(
            asset.target_type == "zone" and asset.target_id == zone.id
            for asset in state.infrastructure
        ))

    def test_extension_geometry_applies_only_when_construction_finishes(self):
        state = new_game(population=1_000)
        road = state.city_map.roads[0]
        option = catalog.road_options(0.125, staff=0)[0]
        new_ends = [road.x1, road.y1, road.x2 + 2, road.y2]

        self.assertTrue(construction.start_project(
            state, option, "road", road.id, road.x2 + 1, road.y2,
            geometry=new_ends, is_extension=True))
        self.assertNotEqual((road.x1, road.y1, road.x2, road.y2), tuple(new_ends))
        for _ in range(option.months):
            sim.advance_month(state)
        self.assertEqual((road.x1, road.y1, road.x2, road.y2), tuple(new_ends))
        self.assertFalse(road.under_construction)

    def test_zone_extension_keeps_existing_zone_in_service(self):
        state = new_game(population=1_000)
        zone = next(zone for zone in state.city_map.zones
                    if zone.kind == "residential")
        old_rect = zone.rect
        new_geometry = [zone.x, zone.y, zone.w + 1, zone.h]
        option = catalog.zone_option(zone.kind, zone.h * 2.5)
        added_cells = zone.h

        self.assertTrue(construction.start_project(
            state, option, "zone", zone.id, zone.x, zone.y,
            geometry=new_geometry, is_extension=True))
        self.assertFalse(zone.under_construction)
        self.assertEqual(zone.rect, old_rect)
        self.assertEqual(state.city_map.residential_capacity, 1_200)

        for _ in range(option.months):
            sim.advance_month(state)

        self.assertEqual(zone.rect, tuple(new_geometry))
        self.assertFalse(zone.under_construction)
        self.assertEqual(
            state.city_map.residential_capacity, 1_200 + 25 * added_cells)

    def test_hiring_unlocks_concrete_and_salary_is_counted(self):
        state = new_game(population=1_000)
        self.assertEqual(len(catalog.road_options(1, state.staff)), 1)
        construction.hire_staff(state)
        construction.hire_staff(state)
        self.assertEqual(len(catalog.road_options(1, state.staff)), 2)
        self.assertEqual(sim.monthly_expenses([], state.staff), 14_000)
        self.assertTrue(construction.fire_staff(state))
        self.assertEqual(state.staff, 1)

    def test_repair_replaces_disrepaired_asset_and_resets_its_age(self):
        state = new_game(population=1_000)
        asset = next(item for item in state.infrastructure if item.kind == "asphalt_road")
        asset.age_months = asset.lifetime_months
        construction.hire_staff(state)
        construction.hire_staff(state)
        option = catalog.repair_options(asset, 1, state.staff)[1]
        self.assertTrue(construction.start_project(
            state, option, "infrastructure", asset.id, asset.x, asset.y))
        for _ in range(option.months):
            sim.advance_month(state)
        self.assertEqual(asset.kind, "concrete_road")
        self.assertEqual(asset.age_months, 0)
        self.assertFalse(asset.in_disrepair)


if __name__ == "__main__":
    unittest.main()
