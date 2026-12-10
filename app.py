#!/usr/bin/env python3
"""City Planner: an educational city-building sim (see spec.md).

Start it with:
    python3 app.py    (Mac)
    python app.py     (Windows)

Testing options (not part of normal play):
    --fast            1 month passes every 2 seconds instead of every 30 seconds
    --population N    start the new city with N people
    --budget N        start the new city with N US dollars
    --skip-tutorial   start new cities as the full starter town, without the tutorial
"""

import argparse
import copy
import sys
import tkinter as tk
from tkinter import messagebox

from game.saves import (
    DEFAULT_SETTINGS, SAVE_SLOTS, SAVES_DIR, has_any_save, latest_save_slot,
    load_game, load_settings, save_game, save_settings,
)
from game.state import new_game
from ui import theme
from ui.game_screen import GameScreen
from ui.save_dialog import SaveSlotDialog
from ui.title_screen import TitleScreen

MIN_PYTHON = (3, 10)
WINDOW_SIZE = "1280x800"   # pixels
MIN_WINDOW = (960, 600)    # pixels
SECONDS_PER_MONTH = 30     # spec.md: 1 month passes every 30 seconds
FAST_SECONDS_PER_MONTH = 2  # with --fast


class App:
    """Owns the main window and switches between screens."""

    def __init__(self, root, saves_dir=SAVES_DIR, options=None):
        self.root = root
        self.saves_dir = saves_dir
        self.options = options or parse_args([])
        self.seconds_per_month = FAST_SECONDS_PER_MONTH if self.options.fast else SECONDS_PER_MONTH
        self.state = None
        self.screen = None
        self.game_speed = 1       # 0.5, 1, 2, or 3 (top-bar speed buttons)
        self._saved_snapshot = None
        try:
            self.settings = load_settings(saves_dir)
        except (OSError, ValueError, TypeError) as error:
            messagebox.showerror("Could not load settings", str(error), parent=root)
            self.settings = DEFAULT_SETTINGS.copy()
        theme.apply_theme(self.settings["theme"])

        root.title("City Planner")
        root.geometry(WINDOW_SIZE)
        root.minsize(*MIN_WINDOW)
        root.configure(bg=theme.COLORS["bg"])
        theme.setup_fonts(root)

        self.show_title()

    def _switch(self, screen_class):
        if self.screen is not None:
            self.screen.destroy()
        self.screen = screen_class(self.root, self)
        self.screen.pack(fill="both", expand=True)

    def show_title(self):
        self._switch(TitleScreen)

    def show_game(self):
        """Start a new city and open the game screen. New cities start with the
        tutorial unless --skip-tutorial was given."""
        self.state = new_game(population=self.options.population, budget=self.options.budget,
                              tutorial=not self.options.skip_tutorial)
        self.game_speed = 1   # new cities start at 1× speed
        self._saved_snapshot = None
        self._switch(GameScreen)

    def open_saved_game(self, state):
        """Open an already loaded city."""
        self.state = state
        self.game_speed = 1
        self._saved_snapshot = copy.deepcopy(state)
        self._switch(GameScreen)

    def continue_game(self):
        slot = latest_save_slot(self.saves_dir)
        if slot is None:
            if has_any_save(self.saves_dir):
                messagebox.showerror("Could not open city", "No readable city save was found.",
                                     parent=self.root)
            return
        try:
            self.open_saved_game(load_game(slot, self.saves_dir))
        except (OSError, ValueError, TypeError, KeyError) as error:
            messagebox.showerror("Could not open city", str(error), parent=self.root)

    def open_save_dialog(self, mode, parent=None, on_loaded=None, on_saved=None):
        return SaveSlotDialog(parent or self.root, self, mode, on_loaded, on_saved)

    def open_settings_dialog(self, parent=None):
        from ui.settings_dialog import SettingsDialog
        return SettingsDialog(parent or self.root, self)

    def load_slot(self, slot):
        return load_game(slot, self.saves_dir)

    def save_slot(self, slot, notify=True):
        try:
            save_game(self.state, slot, self.saves_dir)
        except (OSError, ValueError, TypeError) as error:
            messagebox.showerror("Could not save city", str(error), parent=self.root)
            return False
        self._saved_snapshot = copy.deepcopy(self.state)
        if notify:
            messagebox.showinfo("City saved", f"Saved to {SAVE_SLOTS[slot]}.", parent=self.root)
        return True

    def return_to_title(self):
        if self.state is not None and self.has_unsaved_changes():
            prompt = (
                "Save a manual slot before returning? Autosave is enabled, so "
                "your city will be saved either way."
                if self.settings["autosave_enabled"]
                else "Save a manual slot before returning? Otherwise, your unsaved "
                     "city changes will be lost."
            )
            answer = messagebox.askyesnocancel(
                "Unsaved changes", prompt,
                parent=self.root,
            )
            if answer is None:
                return False
            if answer:
                self.open_save_dialog(
                    "save", parent=getattr(self.screen, "_pause_window", None),
                    on_saved=self._finish_return_to_title,
                )
                return False
        return self._finish_return_to_title()

    def has_unsaved_changes(self):
        return self.state is not None and (
            self._saved_snapshot is None or self.state != self._saved_snapshot
        )

    def _finish_return_to_title(self):
        if (self.settings["autosave_enabled"]
                and not self.save_slot("autosave", notify=False)):
            return False
        self.show_title()
        return True

    def update_settings(self, settings):
        """Persist settings and refresh the active screen using the new theme."""
        try:
            save_settings(settings, self.saves_dir)
        except (OSError, ValueError, TypeError) as error:
            messagebox.showerror("Could not save settings", str(error), parent=self.root)
            return False

        screen = self.screen
        was_game = isinstance(screen, GameScreen)
        was_paused = isinstance(screen, GameScreen) and screen.paused
        paused_remaining = (
            screen._paused_remaining
            if isinstance(screen, GameScreen) and was_paused else None
        )
        self.settings = settings.copy()
        theme.apply_theme(self.settings["theme"])
        self.root.configure(bg=theme.COLORS["bg"])
        self.root.after_idle(
            lambda: self._refresh_after_settings(was_game, was_paused, paused_remaining))
        return True

    def _refresh_after_settings(self, was_game, was_paused, paused_remaining):
        if not was_game:
            self.show_title()
            return
        self._switch(GameScreen)
        screen = self.screen
        if was_paused and isinstance(screen, GameScreen):
            screen.pause()
            screen._paused_remaining = paused_remaining
            screen.open_pause_menu()


def non_negative_int(text):
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("must be 0 or more")
    return value


def parse_args(argv):
    parser = argparse.ArgumentParser(description="City Planner")
    parser.add_argument("--fast", action="store_true",
                        help="testing: 1 month every 2 seconds instead of every 30 seconds")
    parser.add_argument("--population", type=non_negative_int, metavar="N",
                        help="testing: start the new city with N people")
    parser.add_argument("--budget", type=int, metavar="N",
                        help="testing: start the new city with N US dollars")
    parser.add_argument("--skip-tutorial", action="store_true",
                        help="testing: start new cities as the full starter town, "
                             "without the tutorial")
    return parser.parse_args(argv)


def main():
    if sys.version_info < MIN_PYTHON:
        sys.exit("City Planner needs Python 3.10 or newer.")
    options = parse_args(sys.argv[1:])
    root = tk.Tk()
    App(root, options=options)
    root.mainloop()


if __name__ == "__main__":
    main()
