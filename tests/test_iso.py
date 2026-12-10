"""Isometric projection, depth ordering, and read-only map interaction tests."""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace

from game.citymap import CityMap
from ui.map_iso import (
    MapViewIso, STORIES_BY_LEVEL, building_layout, building_positions,
    building_stories, iso_cell_to_screen, iso_screen_to_cell,
    residential_building_counts, zone_draw_order,
)


class IsoGeometryTests(unittest.TestCase):
    def test_grid_screen_projection_round_trip(self):
        parameters = (900, 600, 16, 320.5, 314.25)
        screen = iso_cell_to_screen(37.25, 82.75, *parameters)
        cell = iso_screen_to_cell(*screen, *parameters)
        self.assertAlmostEqual(cell[0], 37.25)
        self.assertAlmostEqual(cell[1], 82.75)

    def test_zones_draw_from_back_to_front(self):
        city = CityMap()
        far = city.add_zone("residential", (30, 30, 4, 4))
        near = city.add_zone("commercial", (10, 10, 4, 4))
        middle = city.add_zone("industrial", (20, 20, 4, 4))

        self.assertEqual(zone_draw_order([near, far, middle]), [near, middle, far])

    def test_zoom_keeps_the_world_point_under_the_cursor(self):
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        root.withdraw()
        canvas = tk.Canvas(root, width=900, height=600)
        canvas.pack()
        city = CityMap()
        view = MapViewIso(canvas, city)
        canvas.configure(width=900, height=600)
        root.update_idletasks()
        view.center_on(320, 320)

        before = view.screen_to_cell(275, 240)
        view.zoom_at(275, 240, 1.2)
        after = view.screen_to_cell(275, 240)

        self.assertAlmostEqual(before[0], after[0], places=6)
        self.assertAlmostEqual(before[1], after[1], places=6)
        view.destroy()
        root.destroy()

    def test_building_density_increases_with_development(self):
        city = CityMap()
        zone = city.add_zone("commercial", (10, 10, 4, 4))
        zone.development_level = 1
        small_city_buildings = building_positions(zone)
        zone.development_level = 4
        metropolis_buildings = building_positions(zone)

        self.assertLessEqual(len(small_city_buildings), 2)
        self.assertGreater(len(metropolis_buildings), len(small_city_buildings))
        self.assertEqual(STORIES_BY_LEVEL[4], 20)

    def test_residential_buildings_match_population_and_zone_area(self):
        city = CityMap()
        large_zone = city.add_zone("residential", (10, 10, 6, 4))
        small_zone = city.add_zone("residential", (20, 10, 3, 4))

        counts = residential_building_counts(city.zones, 1_000)

        self.assertEqual(sum(counts.values()), 20)
        self.assertEqual(counts[large_zone.id], 13)
        self.assertEqual(counts[small_zone.id], 7)
        self.assertEqual(sum(residential_building_counts(city.zones, 49).values()), 0)
        self.assertEqual(sum(residential_building_counts(city.zones, 50).values()), 1)
        self.assertEqual(
            sum(residential_building_counts(city.zones, 300_000).values()), 6_000)

        large_zone.under_construction = True
        completed_counts = residential_building_counts(city.zones, 1_000)
        self.assertEqual(completed_counts, {small_zone.id: 20})

    def test_residential_buildings_vary_between_one_and_two_stories(self):
        zone = CityMap().add_zone("residential", (10, 10, 6, 4))

        stories = {building_stories(zone, index) for index in range(10)}

        self.assertEqual(stories, {1, 2})


def event(x, y):
    return SimpleNamespace(x=x, y=y)


class IsoMapViewTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()
        from app import App, parse_args
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = App(
            self.root, saves_dir=Path(self.temp_dir.name),
            options=parse_args(["--population", "1000", "--skip-tutorial"]),
        )
        self.app.settings["default_map_view"] = "3d"
        self.app.show_game()
        self.root.update_idletasks()
        self.view = self.app.screen.map_view
        self.view.canvas.configure(width=800, height=600)
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()
        self.temp_dir.cleanup()

    def test_3d_default_setting_opens_isometric_map(self):
        self.assertIsInstance(self.view, MapViewIso)

    def test_incomplete_zone_is_not_drawn_as_finished_buildings(self):
        zone = next(zone for zone in self.view.city.zones if zone.kind == "commercial")
        zone.under_construction = True
        self.view.redraw()
        zone_items = set(self.view.canvas.find_withtag(f"zone:{zone.id}"))
        building_items = set(self.view.canvas.find_withtag("building"))
        self.assertFalse(zone_items & building_items)

    def test_zone_extension_preview_keeps_existing_homes_visible(self):
        from game import catalog, construction

        zone = next(zone for zone in self.view.city.zones
                    if zone.kind == "residential")
        geometry = [zone.x, zone.y, zone.w + 1, zone.h]
        option = catalog.zone_option(zone.kind, 2.5)
        self.assertTrue(construction.start_project(
            self.app.state, option, "zone", zone.id, zone.x, zone.y,
            geometry=geometry, is_extension=True))

        self.view.redraw()

        zone_items = set(self.view.canvas.find_withtag(f"zone:{zone.id}"))
        building_items = set(self.view.canvas.find_withtag("building"))
        labels = self.view.canvas.find_withtag("planned_extension_label")
        self.assertFalse(zone.under_construction)
        self.assertTrue(zone_items & building_items)
        self.assertTrue(self.view.canvas.find_withtag(
            f"planned_extension_{zone.id}"))
        self.assertFalse(labels)   # no label on the map; the info card shows it
        self.view.selected = zone
        self.view.redraw()
        card_text = " ".join(self.view.canvas.itemcget(i, "text")
                             for i in self.view.canvas.find_withtag("iso_info_card")
                             if self.view.canvas.type(i) == "text")
        self.assertIn("Expanding", card_text)
        self.assertIn("months left", card_text)
        self.assertEqual(
            sum(residential_building_counts(self.view.city.zones, 1_000).values()), 20)

    def test_population_changes_residential_building_count(self):
        def residential_count():
            return sum(
                len(set(self.view.canvas.find_withtag(f"zone:{zone.id}"))
                    & set(self.view.canvas.find_withtag("building"))) // 3
                for zone in self.view.city.zones
                if zone.kind == "residential"
            )

        self.assertEqual(residential_count(), 20)
        self.app.state.population = 1_200
        self.app.screen.refresh_todos()

        self.assertEqual(self.view.population, 1_200)
        self.assertEqual(residential_count(), 24)

    def test_residential_label_stays_above_buildings(self):
        zone = next(zone for zone in self.view.city.zones if zone.kind == "residential")
        zone_items = self.view.canvas.find_withtag(f"zone:{zone.id}")
        label = next(
            item for item in zone_items
            if self.view.canvas.type(item) == "text"
            and self.view.canvas.itemcget(item, "text") == "R"
        )
        building_items = set(self.view.canvas.find_withtag("building"))
        zone_buildings = building_items & set(zone_items)

        self.assertTrue(zone_buildings)
        self.assertGreater(label, max(zone_buildings))

    def test_redraw_renders_many_zones(self):
        zones = []
        for row in range(5):
            for column in range(10):
                zone = self.view.city.add_zone(
                    "commercial", (10 + column * 5, 10 + row * 5, 4, 4))
                zone.development_level = 4
                zones.append(zone)

        self.view.redraw()

        expected_buildings = sum(building_layout(zone)[0] for zone in zones)
        self.assertGreaterEqual(
            len(self.view.canvas.find_withtag("building")), expected_buildings * 3)

    def test_click_shows_zone_info_and_drag_only_pans(self):
        zone = next(zone for zone in self.view.city.zones if zone.kind == "commercial")
        zone.development_level = 4
        self.view.scale = 20
        self.view.center_on(zone.x + zone.w / 2, zone.y + zone.h / 2)
        self.view.redraw()
        self.root.update_idletasks()

        building_x, building_y = building_positions(zone)[0]
        px, py = self.view.cell_to_screen(building_x, building_y)
        py -= STORIES_BY_LEVEL[zone.development_level] * self.view.scale * 0.12
        overlapping = self.view.canvas.find_overlapping(px, py, px, py)
        self.assertTrue(any(
            f"zone:{zone.id}" in self.view.canvas.gettags(item)
            for item in overlapping
        ))

        before_rect = zone.rect
        before_camera = self.view.get_camera_state()
        self.view._on_press(event(px, py))
        self.assertIs(self.view.selected, zone)
        self.assertTrue(self.view.canvas.find_withtag("iso_info_card"))
        info_text = self.view.canvas.itemcget(
            self.view.canvas.find_withtag("iso_info_card")[-1], "text")
        self.assertIn("20 stories", info_text)
        self.view._on_motion(event(px + 60, py + 40))
        self.view._on_release(event(px + 60, py + 40))

        self.assertEqual(zone.rect, before_rect)
        self.assertNotEqual(self.view.get_camera_state()["center"], before_camera["center"])
