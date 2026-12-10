"""Phase 3 checks: the 2D map view's camera and mouse editing.

Mouse events are passed straight to the handlers, because Tk ignores
simulated clicks on the hidden test window.
"""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace

from game.citymap import STARTER_OFFSET as O


def ev(x, y, delta=0, state=0):
    return SimpleNamespace(x=x, y=y, delta=delta, state=state)


class MapViewTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()
        from app import App, parse_args
        self._tmp = tempfile.TemporaryDirectory()
        # These tests use the full starter town; the tutorial has its own tests.
        self.app = App(self.root, saves_dir=Path(self._tmp.name),
                       options=parse_args(["--skip-tutorial"]))
        self.app.show_game()
        self.view = self.app.screen.map_view
        self.city = self.view.city
        self.app.screen.select_project = lambda _title, _prompt, options: options[0]
        # Known camera: 20 pixels per cell, map corner at the screen corner.
        self.view.scale = 20
        self.view.origin_x = self.view.origin_y = 0

    def tearDown(self):
        self.root.destroy()
        self._tmp.cleanup()

    def px(self, cx, cy):
        """Screen point in the middle of a cell."""
        return (cx + 0.5) * 20, (cy + 0.5) * 20

    def drag(self, start, end):
        self.view._on_press(ev(*self.px(*start)))
        self.view._on_motion(ev(*self.px(*end)))
        self.view._on_release(ev(*self.px(*end)))

    def test_screen_cell_round_trip(self):
        v = self.view
        v.origin_x, v.origin_y, v.scale = 37, -12, 13
        sx, sy = v.cell_to_screen(10, 20)
        self.assertEqual(v.cell_at(sx + 1, sy + 1), (10, 20))

    def test_zoom_keeps_point_under_mouse(self):
        v = self.view
        v.canvas.configure(width=800, height=600)
        before = v.screen_to_cell(300, 200)
        v.zoom_at(300, 200, 1.2)
        after = v.screen_to_cell(300, 200)
        self.assertAlmostEqual(before[0], after[0], places=6)
        self.assertAlmostEqual(before[1], after[1], places=6)

    def test_zoom_limits(self):
        v = self.view
        for _ in range(30):
            v.zoom_at(0, 0, 1.2)
        self.assertLessEqual(v.scale, 48)
        for _ in range(30):
            v.zoom_at(0, 0, 1 / 1.2)
        self.assertGreaterEqual(v.scale, 1.5)

    def test_draw_zone(self):
        self.view.set_tool("commercial")
        self.drag((2, 2), (5, 3))
        zone = self.city.zone_at(3, 3)
        self.assertIsNotNone(zone)
        self.assertEqual((zone.kind, zone.rect), ("commercial", (2, 2, 4, 2)))

    def test_cancelled_project_adds_no_asset_or_cost(self):
        before_budget = self.app.state.budget
        before_zones = len(self.city.zones)
        self.app.screen.select_project = lambda _title, _prompt, _options: None
        self.view.set_tool("commercial")
        self.drag((2, 2), (5, 3))
        self.assertEqual(len(self.city.zones), before_zones)
        self.assertEqual(self.app.state.budget, before_budget)

    def test_overlapping_zone_not_added(self):
        before = len(self.city.zones)
        self.view.set_tool("park")
        self.drag((24 + O, 27 + O), (27 + O, 30 + O))   # overlaps the starter residential zone
        self.assertEqual(len(self.city.zones), before)

    def test_draw_road_16_cells(self):
        self.view.set_tool("road")
        self.drag((2, 50), (17, 50))
        road = self.city.road_at(10, 50)
        self.assertIsNotNone(road)
        self.assertAlmostEqual(road.miles, 1.0)

    def click(self, cell):
        self.view._on_press(ev(*self.px(*cell)))
        self.view._on_release(ev(*self.px(*cell)))

    def test_click_selects_then_drag_moves(self):
        zone = self.city.zone_at(40 + O, 33 + O)   # starter industrial zone, 4 x 4 cells
        self.view.set_tool("select")
        self.click((41 + O, 34 + O))
        self.assertIs(self.view.selected, zone)
        self.drag((41 + O, 34 + O), (46 + O, 40 + O))
        self.assertEqual((zone.x, zone.y), (45 + O, 39 + O))

    def test_dragging_unselected_zone_pans_instead(self):
        zone = self.city.zone_at(40 + O, 33 + O)
        self.view.set_tool("select")
        x0 = self.view.origin_x
        self.drag((41 + O, 34 + O), (46 + O, 40 + O))
        self.assertEqual(zone.rect, (40 + O, 33 + O, 4, 4))   # didn't move
        self.assertNotEqual(self.view.origin_x, x0)           # the map panned
        self.assertIsNone(self.view.selected)

    def test_click_empty_space_deselects(self):
        self.view.set_tool("select")
        self.click((41 + O, 34 + O))
        self.assertIsNotNone(self.view.selected)
        self.click((5, 5))
        self.assertIsNone(self.view.selected)

    def test_click_selected_zone_without_moving_changes_nothing(self):
        changes = []
        self.view.on_change = lambda: changes.append(1)
        self.view.set_tool("select")
        self.click((41 + O, 34 + O))
        self.click((41 + O, 34 + O))
        self.assertEqual(changes, [])

    def test_resize_zone_by_corner(self):
        zone = self.city.zone_at(40 + O, 33 + O)
        self.view.set_tool("select")
        self.view._on_press(ev(*self.px(41 + O, 34 + O)))   # select it
        self.view._on_release(ev(*self.px(41 + O, 34 + O)))
        corner = ((44 + O) * 20, (37 + O) * 20)             # bottom-right corner on screen
        self.view._on_press(ev(*corner))
        self.view._on_motion(ev(*self.px(46 + O, 38 + O)))
        self.view._on_release(ev(*self.px(46 + O, 38 + O)))
        self.assertFalse(zone.under_construction)
        project = next(project for project in self.app.state.projects
                       if project.target_id == zone.id)
        self.assertTrue(project.is_extension)
        self.assertTrue(self.view.canvas.find_withtag(
            f"planned_extension_{zone.id}"))
        # Only a dashed outline (no fill) marks the added area.
        for item in self.view.canvas.find_withtag(f"planned_extension_{zone.id}"):
            self.assertEqual(self.view.canvas.itemcget(item, "fill"), "")
            self.assertTrue(self.view.canvas.itemcget(item, "dash"))
        # No label on the map; selecting the zone shows the months left.
        self.assertFalse(self.view.canvas.find_withtag("planned_extension_label"))
        self.view.selected = zone
        self.view.redraw()
        card_text = [self.view.canvas.itemcget(i, "text")
                     for i in self.view.canvas.find_withtag("info_card")
                     if self.view.canvas.type(i) == "text"]
        self.assertIn(f"Expanding  •  {project.months_remaining} months left", card_text[0])
        for _ in range(project.months_total):
            from game import sim
            sim.advance_month(self.app.state)
        self.assertEqual(zone.rect, (40 + O, 33 + O, 7, 6))

    def test_lengthen_road_by_end(self):
        main = next(r for r in self.city.roads if r.name == "Main St")   # 25 cells long
        self.view.set_tool("select")
        self.view._on_press(ev(*self.px(22 + O, 32 + O)))
        self.view._on_release(ev(*self.px(22 + O, 32 + O)))
        end = ((45 + O) * 20, (32.5 + O) * 20)              # right end handle
        self.view._on_press(ev(*end))
        self.view._on_release(ev(*self.px(50 + O, 32 + O)))
        self.assertTrue(main.under_construction)
        project = next(project for project in self.app.state.projects
                       if project.target_id == main.id)
        for _ in range(project.months_total):
            from game import sim
            sim.advance_month(self.app.state)
        self.assertEqual((main.x1, main.x2), (20 + O, 50 + O))

    def test_delete_key_removes_selection(self):
        zone = self.city.zone_at(40 + O, 33 + O)
        self.view.selected = zone
        self.view._on_delete_key(None)
        self.assertNotIn(zone, self.city.zones)

    def test_bulldoze(self):
        self.view.set_tool("bulldoze")
        self.view._on_press(ev(*self.px(41 + O, 34 + O)))
        self.view._on_release(ev(*self.px(41 + O, 34 + O)))
        self.assertIsNone(self.city.zone_at(41 + O, 34 + O))

    def test_pan_by_dragging_empty_space(self):
        self.view.canvas.configure(width=800, height=600)
        self.root.update_idletasks()
        self.view.set_tool("select")
        x0 = self.view.origin_x
        self.view._on_press(ev(5, 5))      # empty land in the corner
        self.view._on_motion(ev(25, 5))
        self.assertNotEqual(self.view.origin_x, x0)


    # Trackpad, mouse wheel, and keys (fix: zoom and pan didn't work on a Mac trackpad)
    def size_canvas(self):
        self.view.canvas.configure(width=800, height=600)
        self.root.update_idletasks()
        self.view.origin_x, self.view.origin_y = -O * 20, -O * 20   # town in view

    def test_touchpad_deltas_unpacked(self):
        from ui.map_2d import touchpad_deltas
        pack = lambda dx, dy: (dx << 16) | (dy & 0xFFFF)
        self.assertEqual(touchpad_deltas(pack(5, -7)), (5, -7))
        self.assertEqual(touchpad_deltas(pack(-3, 12)), (-3, 12))
        self.assertEqual(touchpad_deltas(pack(0, 0)), (0, 0))

    def test_two_finger_scroll_zooms(self):
        self.size_canvas()
        scale = self.view.scale
        self.view._on_touchpad(ev(400, 300, delta=10))            # scroll up: zoom in
        self.assertGreater(self.view.scale, scale)
        self.view._on_touchpad(ev(400, 300, delta=(-20) & 0xFFFF))  # scroll down: zoom out
        self.assertLess(self.view.scale, scale)

    def test_two_finger_scroll_is_gentle(self):
        self.size_canvas()
        scale = self.view.scale
        self.view._on_touchpad(ev(400, 300, delta=10))   # one 10-pixel scroll step
        self.assertLess(self.view.scale / scale, 1.05)   # under 5% zoom

    def test_sideways_scroll_does_nothing(self):
        self.size_canvas()
        before = (self.view.scale, self.view.origin_x, self.view.origin_y)
        self.view._on_touchpad(ev(400, 300, delta=(15 << 16)))
        self.assertEqual((self.view.scale, self.view.origin_x, self.view.origin_y), before)

    def test_mouse_wheel_zooms(self):
        self.size_canvas()
        scale = self.view.scale
        self.view._on_wheel(ev(400, 300, delta=-120))
        self.assertLess(self.view.scale, scale)

    def test_zoom_buttons(self):
        self.size_canvas()
        scale = self.view.scale
        self.view.zoom_in_button._on_click(None)
        self.assertGreater(self.view.scale, scale)
        self.view.zoom_out_button._on_click(None)
        self.view.zoom_out_button._on_click(None)
        self.assertLess(self.view.scale, scale)

    def test_arrow_keys_pan_and_plus_minus_zoom(self):
        self.size_canvas()
        root_bindings = dict(self.view._key_bindings)
        self.assertIn("<Left>", root_bindings)
        self.assertIn("<plus>", root_bindings)
        x0 = self.view.origin_x
        self.view.pan_by(80, 0)
        self.assertEqual(self.view.origin_x, x0 + 80)

    def test_toolbar_is_bottom_left(self):
        info = self.view.toolbar.place_info()
        self.assertEqual((info["anchor"], info["rely"]), ("sw", "1"))


    # Labels: zone initials, no road labels, info card on selection
    def texts(self):
        c = self.view.canvas
        return [(c.itemcget(i, "text"), c.itemcget(i, "fill"), c.gettags(i))
                for i in c.find_all() if c.type(i) == "text"]

    def test_zone_initials_in_zone_color(self):
        from ui import theme
        self.view.redraw()
        texts = self.texts()
        for letter, kind in (("R", "residential"), ("C", "commercial"), ("I", "industrial"), ("P", "park")):
            with self.subTest(kind=kind):
                self.assertIn((letter, theme.COLORS[kind]), [(t, f) for t, f, _ in texts])
        # No zone sizes on the map until a zone is selected (the totals line at the top is separate).
        self.assertFalse(any("acres" in t and not t.startswith("Roads:") for t, _, _ in texts))

    def test_development_level_changes_zone_fill_and_building_icon(self):
        from ui import theme
        zone = self.city.zone_at(40 + O, 33 + O)
        canvas = self.view.canvas
        zone.development_level = 1
        self.view.redraw()
        level_one_fill = canvas.itemcget(canvas.find_withtag(f"zone_{zone.id}")[0], "fill")

        zone.development_level = 3
        self.view.redraw()
        level_three_fill = canvas.itemcget(canvas.find_withtag(f"zone_{zone.id}")[0], "fill")
        icon_items = canvas.find_withtag(f"development_icon_{zone.id}")

        self.assertNotEqual(level_one_fill, level_three_fill)
        self.assertNotEqual(level_three_fill, theme.COLORS["panel_alt"])
        self.assertEqual(len(icon_items), 3)
        self.assertTrue(all(canvas.type(item) == "rectangle" for item in icon_items))

    def test_no_road_labels(self):
        self.view.redraw()
        self.assertFalse(any("Main St" in t or "Center Ave" in t for t, _, _ in self.texts()))

    def test_selected_zone_shows_info_card(self):
        self.view.set_tool("select")
        self.click((41 + O, 34 + O))
        cards = [t for t, _, tags in self.texts() if "info_card" in tags]
        self.assertEqual(cards, ["Industrial  \u2022  40.0 acres"])

    def test_selected_road_shows_info_card(self):
        self.view.set_tool("select")
        self.click((22 + O, 32 + O))   # on Main St
        cards = [t for t, _, tags in self.texts() if "info_card" in tags]
        self.assertEqual(cards, ["Main St  \u2022  1.56 miles"])

    def test_card_disappears_when_deselected(self):
        self.view.set_tool("select")
        self.click((41 + O, 34 + O))
        self.click((5, 5))
        self.assertFalse(self.view.canvas.find_withtag("info_card"))

    def test_roads_drawn_under_zones(self):
        from ui import theme
        self.view.redraw()
        c = self.view.canvas
        items = c.find_all()   # bottom to top
        road_items = [i for i in items if c.type(i) == "rectangle" and c.itemcget(i, "fill") == theme.COLORS["road"]]
        zone_outline = theme.COLORS["residential"]
        zone_items = [i for i in items if c.type(i) == "rectangle" and c.itemcget(i, "outline") == zone_outline]
        self.assertLess(max(items.index(i) for i in road_items), min(items.index(i) for i in zone_items))


if __name__ == "__main__":
    unittest.main()
