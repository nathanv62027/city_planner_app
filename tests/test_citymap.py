"""Phase 3 checks: map scale, zone and road placement rules, editing."""

import unittest

from game.citymap import (CELL_ACRES, CELL_MILES, CityMap, normalize_rect, ordinal,
                          starter_map, straight_segment)
from game import units


class ScaleTests(unittest.TestCase):
    def test_map_is_40_miles_across(self):
        self.assertEqual(CityMap().width * CELL_MILES, 40)

    def test_cell_size(self):
        self.assertAlmostEqual(CELL_MILES, 1 / 16)   # 330 feet
        self.assertAlmostEqual(CELL_ACRES, 2.5)      # 330 ft x 330 ft = 108,900 sq ft

    def test_16_cell_road_is_one_mile(self):
        city = CityMap()
        road = city.add_road(0, 5, 15, 5)
        self.assertEqual(road.length_cells, 16)
        self.assertEqual(units.miles(road.miles), "1.00 miles")

    def test_zone_acres(self):
        city = CityMap()
        zone = city.add_zone("residential", (0, 0, 4, 2))
        self.assertEqual(units.acres(zone.acres), "20.0 acres")


class ZoneRuleTests(unittest.TestCase):
    def setUp(self):
        self.city = CityMap()
        self.home = self.city.add_zone("residential", (10, 10, 4, 4))

    def test_zones_cannot_overlap(self):
        self.assertIsNone(self.city.add_zone("commercial", (12, 12, 4, 4)))
        self.assertIsNotNone(self.city.add_zone("commercial", (14, 10, 2, 2)))  # touching is fine

    def test_zone_must_be_on_map(self):
        self.assertIsNone(self.city.add_zone("park", (638, 638, 4, 4)))  # map is 640 x 640
        self.assertIsNone(self.city.add_zone("park", (-1, 0, 2, 2)))

    def test_unknown_kind_rejected(self):
        self.assertIsNone(self.city.add_zone("airport", (0, 0, 2, 2)))

    def test_zone_cannot_cover_road(self):
        self.city.add_road(0, 20, 30, 20)
        self.assertIsNone(self.city.add_zone("industrial", (5, 19, 3, 3)))

    def test_move_and_resize(self):
        self.assertTrue(self.city.move_zone(self.home, 20, 20))
        self.assertEqual(self.home.rect, (20, 20, 4, 4))
        self.assertTrue(self.city.resize_zone(self.home, (20, 20, 6, 2)))
        self.assertEqual(self.home.acres, 30.0)

    def test_blocked_move_changes_nothing(self):
        other = self.city.add_zone("commercial", (30, 30, 2, 2))
        self.assertFalse(self.city.move_zone(self.home, 29, 29))
        self.assertEqual(self.home.rect, (10, 10, 4, 4))
        self.assertTrue(self.city.zone_fits(other.rect, ignore=other))

    def test_remove_zone(self):
        self.city.remove_zone(self.home)
        self.assertIsNone(self.city.zone_at(11, 11))


class RoadRuleTests(unittest.TestCase):
    def setUp(self):
        self.city = CityMap()
        self.main = self.city.add_road(5, 10, 25, 10, name="Main St")

    def test_road_cannot_go_through_zone(self):
        self.city.add_zone("park", (30, 5, 3, 3))
        self.assertIsNone(self.city.add_road(31, 0, 31, 20))

    def test_roads_can_cross(self):
        self.assertIsNotNone(self.city.add_road(15, 0, 15, 20))

    def test_roads_cannot_run_along_each_other(self):
        self.assertIsNone(self.city.add_road(20, 10, 30, 10))

    def test_road_must_be_straight_and_2_cells(self):
        self.assertFalse(self.city.road_fits(0, 0, 3, 3))
        self.assertIsNone(self.city.add_road(40, 40, 40, 40))   # 1 cell
        self.assertIsNotNone(self.city.add_road(40, 40, 41, 40))  # 2 cells

    def test_auto_names(self):
        a = self.city.add_road(0, 30, 10, 30)
        b = self.city.add_road(50, 0, 50, 10)
        c = self.city.add_road(0, 40, 10, 40)
        self.assertEqual((a.name, b.name, c.name), ("1st St", "1st Ave", "2nd St"))

    def test_lengthen_shorten_move(self):
        self.assertTrue(self.city.set_road_ends(self.main, 5, 10, 35, 10))
        self.assertEqual(self.main.length_cells, 31)
        self.assertTrue(self.city.move_road(self.main, 0, 5))
        self.assertEqual((self.main.y1, self.main.y2), (15, 15))

    def test_total_miles(self):
        self.city.add_road(30, 0, 30, 15)  # 16 cells
        self.assertAlmostEqual(self.city.total_road_miles, (21 + 16) / 16)


class HelperTests(unittest.TestCase):
    def test_straight_segment_snaps(self):
        self.assertEqual(straight_segment((5, 5), (9, 6)), (5, 5, 9, 5))   # mostly sideways
        self.assertEqual(straight_segment((5, 5), (6, 1)), (5, 1, 5, 5))   # mostly up

    def test_normalize_rect(self):
        self.assertEqual(normalize_rect((5, 5), (2, 8)), (2, 5, 4, 4))

    def test_ordinal(self):
        self.assertEqual([ordinal(n) for n in (1, 2, 3, 4, 11, 12, 21, 22)],
                         ["1st", "2nd", "3rd", "4th", "11th", "12th", "21st", "22nd"])

    def test_starter_map_is_valid(self):
        city = starter_map()
        self.assertEqual(len(city.zones), 5)
        self.assertEqual(len(city.roads), 2)
        for zone in city.zones:
            self.assertTrue(city.zone_fits(zone.rect, ignore=zone), zone)
        for road in city.roads:
            self.assertTrue(city.road_fits(road.x1, road.y1, road.x2, road.y2, ignore=road), road)


if __name__ == "__main__":
    unittest.main()
