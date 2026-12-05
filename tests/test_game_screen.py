"""Game screen checks: collapsible side panels and their preview cards."""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path


class GameScreenTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()
        from app import App
        self._tmp = tempfile.TemporaryDirectory()
        self.app = App(self.root, saves_dir=Path(self._tmp.name))
        self.app.show_game()
        self.screen = self.app.screen

    def tearDown(self):
        self.root.destroy()
        self._tmp.cleanup()

    def map_weight(self):
        return int(self.screen.body.columnconfigure(1)["weight"])

    def test_starts_with_both_panels_open(self):
        s = self.screen
        self.assertTrue(s.todo_panel.grid_info())
        self.assertTrue(s.stats_panel.grid_info())
        self.assertFalse(s.todo_preview.place_info())
        self.assertFalse(s.stats_preview.place_info())
        self.assertEqual(self.map_weight(), 2)

    def test_collapse_todo_shows_preview(self):
        s = self.screen
        s.todo_collapse_button._on_click(None)
        self.assertFalse(s.todo_panel.grid_info())
        self.assertTrue(s.todo_preview.place_info())
        self.assertEqual(self.map_weight(), 3)
        s.expand_todo()
        self.assertTrue(s.todo_panel.grid_info())
        self.assertFalse(s.todo_preview.place_info())
        self.assertEqual(self.map_weight(), 2)

    def test_both_collapsed_gives_full_width_map(self):
        s = self.screen
        s.collapse_todo()
        s.stats_collapse_button._on_click(None)
        self.assertFalse(s.stats_panel.grid_info())
        self.assertTrue(s.stats_preview.place_info())
        self.assertEqual(self.map_weight(), 4)
        self.assertEqual(int(s.body.columnconfigure(0)["weight"]), 0)
        self.assertEqual(int(s.body.columnconfigure(2)["weight"]), 0)

    def test_whole_preview_card_is_clickable(self):
        # A click anywhere on the card, even on a label inside it, should open the panel.
        # (Tk ignores simulated clicks on hidden test windows, so check the bindings.)
        def all_widgets(widget):
            yield widget
            for child in widget.winfo_children():
                yield from all_widgets(child)

        for card in (self.screen.todo_preview, self.screen.stats_preview):
            for widget in all_widgets(card):
                self.assertTrue(widget.bind("<Button-1>"), f"{widget} is not clickable")

    def test_expand_stats_reopens_panel(self):
        s = self.screen
        s.collapse_stats()
        s.expand_stats()
        self.assertFalse(s.stats_collapsed)
        self.assertTrue(s.stats_panel.grid_info())

    def test_stat_updates_panel_and_preview(self):
        s = self.screen
        s.set_stat("Budget remaining ($)", "$1,000,000")
        self.assertEqual(s.stat_values["Budget remaining ($)"]["text"], "$1,000,000")
        self.assertEqual(s.stat_preview_values["Budget remaining ($)"]["text"], "$1,000,000")
        s.set_stat("City tier", "Village")  # not on the preview card
        self.assertEqual(s.stat_values["City tier"]["text"], "Village")

    def test_todo_preview_shows_main_task(self):
        s = self.screen
        self.assertEqual(s.todo_preview_task["text"], "No tasks yet")
        self.assertEqual(s.todo_preview_count["text"], "0 tasks waiting")
        s.set_todo_summary("Fix water main on W 3rd St", 3)
        self.assertEqual(s.todo_preview_task["text"], "Fix water main on W 3rd St")
        self.assertEqual(s.todo_preview_count["text"], "3 tasks waiting")
        s.set_todo_summary("Repave Main St", 1)
        self.assertEqual(s.todo_preview_count["text"], "1 task waiting")


class TitleBackgroundTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()

    def tearDown(self):
        self.root.destroy()

    def test_background_image_loads(self):
        from app import App
        with tempfile.TemporaryDirectory() as tmp:
            app = App(self.root, saves_dir=Path(tmp))
            self.assertIsNotNone(app.screen._base_image)
            self.assertGreater(app.screen._base_image.width(), 1000)


if __name__ == "__main__":
    unittest.main()
