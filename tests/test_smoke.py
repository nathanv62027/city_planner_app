"""Phase 1 checks: modules import, save detection, title screen buttons.

Run all tests with:
    python3 -m unittest -v    (Mac)
    python -m unittest -v     (Windows)
"""

import importlib
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from game import saves

MODULES = ["app", "game.saves", "game.state", "game.sim", "game.units", "game.growth", "game.citymap", "ui.theme", "ui.widgets", "ui.tooltips", "ui.title_screen", "ui.game_screen", "ui.map_2d", "ui.map_iso"]


class ImportTests(unittest.TestCase):
    def test_modules_import(self):
        for name in MODULES:
            with self.subTest(module=name):
                importlib.import_module(name)


class SaveDetectionTests(unittest.TestCase):
    def test_missing_folder_means_no_saves(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(saves.has_any_save(Path(tmp) / "saves"))

    def test_settings_file_is_not_a_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "settings.json").write_text("{}")
            self.assertFalse(saves.has_any_save(tmp))

    def test_save_file_is_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "slot1.json").write_text("{}")
            self.assertTrue(saves.has_any_save(tmp))


class TitleScreenTests(unittest.TestCase):
    """Builds the real window (hidden) to check the buttons. Skipped with no display."""

    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()

    def tearDown(self):
        self.root.destroy()

    def make_app(self, saves_dir):
        from app import App
        return App(self.root, saves_dir=saves_dir)

    def test_no_saves_disables_continue_and_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = self.make_app(Path(tmp))
            self.assertTrue(app.screen.new_button.enabled)
            self.assertFalse(app.screen.continue_button.enabled)
            self.assertFalse(app.screen.load_button.enabled)

    def test_saves_enable_continue_and_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "slot1.json").write_text("{}")
            app = self.make_app(Path(tmp))
            self.assertTrue(app.screen.continue_button.enabled)
            self.assertTrue(app.screen.load_button.enabled)

    def test_continue_opens_the_saved_city(self):
        from game.saves import save_game
        from game.state import new_game
        from ui.game_screen import GameScreen
        with tempfile.TemporaryDirectory() as tmp:
            save_game(new_game(population=1_234), "slot1", tmp)
            app = self.make_app(Path(tmp))
            app.screen.continue_button._on_click(None)
            self.assertIsInstance(app.screen, GameScreen)
            self.assertEqual(app.state.population, 1_234)

    def test_load_opens_selected_city(self):
        from game.saves import save_game
        from game.state import new_game
        from ui.game_screen import GameScreen
        from ui.widgets import FlatButton
        with tempfile.TemporaryDirectory() as tmp:
            save_game(new_game(population=567), "slot1", tmp)
            app = self.make_app(Path(tmp))
            dialog = app.screen.load_button._command()
            open_button = next(
                child
                for card in dialog.winfo_children()
                for child in card.winfo_children()
                if isinstance(child, FlatButton) and child["text"] == "Open"
            )
            open_button._on_click(None)
            self.assertIsInstance(app.screen, GameScreen)
            self.assertEqual(app.state.population, 567)

    def test_menu_pauses_and_return_to_title_saves_city(self):
        from ui.game_screen import GameScreen
        from ui.title_screen import TitleScreen
        with tempfile.TemporaryDirectory() as tmp:
            app = self.make_app(Path(tmp))
            app.screen.new_button._on_click(None)
            self.assertIsInstance(app.screen, GameScreen)
            screen = app.screen
            screen.menu_button._on_click(None)
            self.assertTrue(screen.paused)
            self.assertTrue(screen._pause_window.winfo_exists())
            with patch("app.messagebox.askyesnocancel", return_value=False):
                app.return_to_title()
            self.assertIsInstance(app.screen, TitleScreen)
            self.assertTrue((Path(tmp) / "autosave.json").is_file())


if __name__ == "__main__":
    unittest.main()
