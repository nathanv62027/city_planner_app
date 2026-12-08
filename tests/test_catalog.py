"""Phase 4 construction prices, lifetimes, and workforce unlocks."""

import unittest

from game import catalog
from game.citymap import CELL_ACRES


class CatalogTests(unittest.TestCase):
    def test_infrastructure_lifetimes_match_spec(self):
        self.assertEqual(catalog.LIFETIME_MONTHS["asphalt_road"], 15 * 12)
        self.assertEqual(catalog.LIFETIME_MONTHS["concrete_road"], 30 * 12)
        self.assertEqual(catalog.LIFETIME_MONTHS["bridge"], 50 * 12)
        self.assertEqual(catalog.LIFETIME_MONTHS["water_main_cast_iron"], 50 * 12)
        self.assertEqual(catalog.LIFETIME_MONTHS["water_main_pvc"], 75 * 12)
        self.assertEqual(catalog.LIFETIME_MONTHS["sewer_pipe"], 50 * 12)
        self.assertEqual(catalog.LIFETIME_MONTHS["streetlight"], 20 * 12)

    def test_one_mile_road_options_and_staff_unlock(self):
        asphalt_only = catalog.road_options(1, staff=0)
        self.assertEqual(len(asphalt_only), 1)
        self.assertEqual(asphalt_only[0].cost, 3_000_000)
        self.assertEqual(asphalt_only[0].months, 8)

        with_staff = catalog.road_options(1, staff=2)
        self.assertEqual(with_staff[1].cost, 5_000_000)
        self.assertEqual(with_staff[1].months, 11)
        self.assertEqual(with_staff[1].lifetime_months, 30 * 12)

    def test_sixty_acre_residential_project_estimate(self):
        option = catalog.zone_option("residential", 60)
        self.assertEqual(option.cost, 2_400_000)
        self.assertEqual(option.months, 13)

    def test_residential_grid_cell_expansion_cost(self):
        option = catalog.zone_option("residential", CELL_ACRES)
        self.assertEqual(option.cost, 100_000)

    def test_residential_shrink_cost_is_per_removed_grid_cell(self):
        self.assertEqual(catalog.residential_shrink_cost(1), 25_000)
        self.assertEqual(catalog.residential_shrink_cost(4), 100_000)

    def test_sixty_acre_costs_and_times_for_each_zone_type(self):
        estimates = {
            "residential": (2_400_000, 13),
            "commercial": (3_600_000, 18),
            "industrial": (3_000_000, 16),
            "park": (1_500_000, 9),
        }
        for kind, expected in estimates.items():
            with self.subTest(kind=kind):
                option = catalog.zone_option(kind, 60)
                self.assertEqual((option.cost, option.months), expected)

    def test_two_cell_road_has_cost_and_minimum_duration(self):
        option = catalog.road_options(0.125, staff=0)[0]
        self.assertEqual(option.cost, 375_000)
        self.assertEqual(option.months, 3)


if __name__ == "__main__":
    unittest.main()
