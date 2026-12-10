"""New-city tutorial, housing capacity display, and construction drawing.

Covers spec.md validation cases 3 (30 seconds per month), 23 (tutorial),
24 (housing capacity shown), and 25 (construction shown as a dashed outline).
"""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace

from game import catalog, construction, sim, tutorial
from game.citymap import STARTER_OFFSET as O
from game.saves import load_game, save_game
from game.state import new_game


def ev(x, y):
    return SimpleNamespace(x=x, y=y, delta=0, state=0)


class TutorialLogicTests(unittest.TestCase):
    def test_tutorial_city_has_c_p_i_and_one_road(self):
        state = new_game(population=500, tutorial=True)
        self.assertEqual([road.name for road in state.city_map.roads], ["Main St"])
        self.assertEqual(sorted(zone.kind for zone in state.city_map.zones),
                         ["commercial", "industrial", "park"])
        self.assertEqual(state.city_map.residential_capacity, 0)
        self.assertTrue(state.tutorial_active)
        # No homes yet, but happiness still starts at 100% (validation case 2).
        self.assertEqual(state.happiness, 100.0)

    def test_normal_new_game_has_no_tutorial(self):
        state = new_game(population=500)
        self.assertFalse(state.tutorial_active)
        self.assertEqual(len(state.city_map.roads), 2)

    def test_first_residential_zone_and_road_build_instantly(self):
        state = new_game(population=500, tutorial=True)
        self.assertTrue(tutorial.builds_instantly(state, "zone", "residential"))
        self.assertTrue(tutorial.builds_instantly(state, "road"))
        self.assertFalse(tutorial.builds_instantly(state, "zone", "commercial"))

        zone = state.city_map.add_zone("residential", (25 + O, 26 + O, 5, 4))
        option = catalog.zone_option("residential", 20 * 2.5)
        budget = state.budget
        self.assertTrue(construction.start_project(
            state, option, "zone", zone.id, zone.x, zone.y))
        self.assertTrue(construction.finish_now(state, "zone", zone.id))
        tutorial.record_build(state, "zone", "residential")

        self.assertFalse(zone.under_construction)
        self.assertEqual(state.projects, [])
        self.assertEqual(state.budget, budget - option.cost)   # still paid for
        self.assertEqual(state.city_map.residential_capacity, 500)   # 20 cells x 25 people
        self.assertFalse(tutorial.builds_instantly(state, "zone", "residential"))
        self.assertFalse(tutorial.is_ready_to_finish(state))

        tutorial.record_build(state, "road")
        self.assertTrue(tutorial.is_ready_to_finish(state))
        self.assertFalse(tutorial.builds_instantly(state, "road"))

    def test_finish_recalculates_happiness(self):
        state = new_game(population=1_000, tutorial=True)
        zone = state.city_map.add_zone("residential", (25 + O, 26 + O, 5, 4))  # 500 people
        construction.start_project(
            state, catalog.zone_option("residential", 50), "zone", zone.id, zone.x, zone.y)
        construction.finish_now(state, "zone", zone.id)
        tutorial.record_build(state, "zone", "residential")
        tutorial.record_build(state, "road")
        tutorial.finish(state)
        self.assertFalse(state.tutorial_active)
        # Half the residents have no homes: happiness drops 50 percentage points.
        self.assertAlmostEqual(state.happiness, 50.0)
        self.assertEqual(state.population_rate, sim.population_rate(50.0))

    def test_space_needed_for_everyone(self):
        self.assertEqual(tutorial.cells_needed(500), 20)
        self.assertEqual(tutorial.cells_needed(501), 21)
        self.assertEqual(tutorial.acres_needed(500), 50.0)

    def test_save_keeps_tutorial_progress(self):
        state = new_game(population=500, tutorial=True)
        tutorial.record_build(state, "road")
        with tempfile.TemporaryDirectory() as tmp:
            save_game(state, "slot1", Path(tmp))
            loaded = load_game("slot1", Path(tmp))
        self.assertTrue(loaded.tutorial_active)
        self.assertTrue(loaded.tutorial_road_done)
        self.assertFalse(loaded.tutorial_residential_done)


class TutorialScreenTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()
        from app import App, parse_args
        self._tmp = tempfile.TemporaryDirectory()
        self.app = App(self.root, saves_dir=Path(self._tmp.name),
                       options=parse_args(["--population", "500"]))
        self.app.show_game()      # New City starts with the tutorial
        self.screen = self.app.screen
        self.view = self.screen.map_view
        self.screen.select_project = lambda _title, _prompt, options: options[0]
        self.view.scale = 20
        self.view.origin_x = self.view.origin_y = 0
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()
        self._tmp.cleanup()

    def drag(self, start, end):
        to_px = lambda cell: ((cell[0] + 0.5) * 20, (cell[1] + 0.5) * 20)
        self.view._on_press(ev(*to_px(start)))
        self.view._on_motion(ev(*to_px(end)))
        self.view._on_release(ev(*to_px(end)))

    def build_tutorial(self):
        self.view.set_tool("residential")
        self.drag((25 + O, 26 + O), (29 + O, 29 + O))      # 5 x 4 cells = 500 people
        self.view.set_tool("road")
        self.drag((24 + O, 25 + O), (24 + O, 31 + O))      # down to Main St

    def test_new_city_shows_tutorial_and_holds_clock(self):
        s = self.screen
        self.assertTrue(s.state.tutorial_active)
        self.assertTrue(s.tutorial_card.winfo_manager())
        self.assertFalse(s.tutorial_button.enabled)
        self.assertIn("500 people", s.tutorial_intro["text"])
        self.assertIn("50.0 acres", s.tutorial_steps["residential"]["text"])
        # The collapsed to-do card shows the current step.
        self.assertEqual(s.todo_preview_task["text"], "Tutorial: build a residential zone")
        s._month_deadline = 0          # pretend a month is due
        s._clock_tick()
        self.assertEqual(s.state.month_index, 0)
        self.assertEqual(s.countdown_label["text"], "Clock starts after the tutorial")

    def test_building_both_steps_then_starting_the_clock(self):
        s = self.screen
        budget = s.state.budget
        self.build_tutorial()
        zone = next(z for z in s.state.city_map.zones if z.kind == "residential")
        road = next(r for r in s.state.city_map.roads if r.name != "Main St")
        self.assertFalse(zone.under_construction)       # built right away
        self.assertFalse(road.under_construction)
        self.assertLess(s.state.budget, budget)         # but still paid for
        self.assertTrue(s.state.tutorial_residential_done)
        self.assertTrue(s.state.tutorial_road_done)
        self.assertTrue(s.tutorial_steps["road"]["text"].startswith("✓"))
        self.assertTrue(s.tutorial_button.enabled)
        self.assertEqual(s.stat_values["capacity"]["text"], "500 of 500 people")
        self.assertEqual(s.todo_preview_task["text"], "Tutorial: start the clock")

        self.assertTrue(s.finish_tutorial())
        self.assertFalse(s.state.tutorial_active)
        self.assertFalse(s.tutorial_card.winfo_manager())
        s._month_deadline = 0
        s._clock_tick()
        self.assertEqual(s.state.month_index, 1)

    def test_later_projects_take_normal_time(self):
        self.build_tutorial()
        self.screen.finish_tutorial()
        self.view.set_tool("residential")
        self.drag((35 + O, 26 + O), (38 + O, 29 + O))
        zone = self.view.city.zone_at(35 + O, 26 + O)
        self.assertTrue(zone.under_construction)

    def test_capacity_stat_shows_population_vs_capacity(self):
        s = self.screen
        self.assertEqual(s.stat_values["capacity"]["text"], "500 of 0 people")
        self.assertIn("No homes yet", s.capacity_note["text"])
        self.build_tutorial()
        self.assertIn("100% full", s.capacity_note["text"])
        s.state.population = 400
        s.refresh_stats()
        self.assertEqual(s.stat_values["capacity"]["text"], "400 of 500 people")
        self.assertIn("room for 100 people", s.capacity_note["text"])
        s.state.population = 600
        s.refresh_stats()
        self.assertIn("100 people without homes", s.capacity_note["text"])
        self.assertIn("capacity", s.stat_preview_values)


class ConstructionDrawingTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()
        from app import App, parse_args
        self._tmp = tempfile.TemporaryDirectory()
        self.app = App(self.root, saves_dir=Path(self._tmp.name),
                       options=parse_args(["--skip-tutorial"]))
        self.app.show_game()
        self.view = self.app.screen.map_view
        self.state = self.app.state
        zone = self.state.city_map.add_zone("residential", (25 + O, 20 + O, 4, 4))
        option = catalog.zone_option("residential", 40)
        construction.start_project(self.state, option, "zone", zone.id, zone.x, zone.y)
        self.zone, self.months = zone, option.months
        self.view.redraw()

    def tearDown(self):
        self.root.destroy()
        self._tmp.cleanup()

    def canvas_texts(self):
        canvas = self.view.canvas
        return [canvas.itemcget(i, "text") for i in canvas.find_all() if canvas.type(i) == "text"]

    def test_zone_under_construction_is_dashed_with_no_label(self):
        canvas = self.view.canvas
        dashed = canvas.find_withtag(f"zone_{self.zone.id}")
        self.assertTrue(dashed)
        self.assertTrue(canvas.itemcget(dashed[0], "dash"))
        self.assertIn(dashed[0], canvas.find_withtag("under_construction"))
        self.assertFalse(any("Building" in text for text in self.canvas_texts()))

    def test_info_card_shows_months_left(self):
        self.view.selected = self.zone
        self.view.redraw()
        card = [self.view.canvas.itemcget(i, "text")
                for i in self.view.canvas.find_withtag("info_card")
                if self.view.canvas.type(i) == "text"][0]
        self.assertIn("Residential", card)
        self.assertIn(f"Under construction  •  {self.months} months left", card)

    def test_finished_zone_card_has_no_construction_line(self):
        finished = next(z for z in self.state.city_map.zones if z.kind == "commercial")
        self.view.selected = finished
        self.view.redraw()
        card = [self.view.canvas.itemcget(i, "text")
                for i in self.view.canvas.find_withtag("info_card")
                if self.view.canvas.type(i) == "text"][0]
        self.assertNotIn("construction", card)

    def test_road_under_construction_is_dashed(self):
        road = self.state.city_map.add_road(24 + O, 18 + O, 24 + O, 26 + O)
        option = catalog.road_options(road.miles, self.state.staff)[0]
        construction.start_project(self.state, option, "road", road.id, road.x1, road.y1)
        self.view.redraw()
        dashed = [i for i in self.view.canvas.find_withtag("under_construction")
                  if self.view.canvas.itemcget(i, "dash")]
        self.assertGreaterEqual(len(dashed), 2)          # the zone and the road
        self.assertFalse(any("Building" in text for text in self.canvas_texts()))
        self.view.selected = road
        self.view.redraw()
        card = " ".join(self.view.canvas.itemcget(i, "text")
                        for i in self.view.canvas.find_withtag("info_card")
                        if self.view.canvas.type(i) == "text")
        self.assertIn("Under construction", card)
        self.assertIn("months left", card)

    def test_3d_view_shows_construction_in_info_only(self):
        self.app.screen.toggle_map_view()
        view = self.app.screen.map_view
        texts = [view.canvas.itemcget(i, "text") for i in view.canvas.find_all()
                 if view.canvas.type(i) == "text"]
        self.assertFalse(any("Building" in text for text in texts))
        view.selected = self.zone
        view.redraw()
        card = " ".join(view.canvas.itemcget(i, "text")
                        for i in view.canvas.find_withtag("iso_info_card")
                        if view.canvas.type(i) == "text")
        self.assertIn("Under construction", card)


if __name__ == "__main__":
    unittest.main()
