#!/usr/bin/env python3
"""City Planner: an educational city-building sim (see spec.md).

Start it with:
    python3 app.py    (Mac)
    python app.py     (Windows)
"""

import sys
import tkinter as tk

from game.saves import SAVES_DIR
from ui import theme
from ui.game_screen import GameScreen
from ui.title_screen import TitleScreen

MIN_PYTHON = (3, 10)
WINDOW_SIZE = "1280x800"   # pixels
MIN_WINDOW = (960, 600)    # pixels


class App:
    """Owns the main window and switches between screens."""

    def __init__(self, root, saves_dir=SAVES_DIR):
        self.root = root
        self.saves_dir = saves_dir
        self.screen = None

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
        self._switch(GameScreen)


def main():
    if sys.version_info < MIN_PYTHON:
        sys.exit("City Planner needs Python 3.10 or newer.")
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
