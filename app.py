#!/usr/bin/env python3
"""City Planner: an educational city-building sim (see spec.md).

Start it with:
    python3 app.py    (Mac)
    python app.py     (Windows)

Testing options (not part of normal play):
    --fast            1 month passes every 2 seconds instead of every 60 seconds
    --population N    start the new city with N people
    --budget N        start the new city with N US dollars
"""

import argparse
import sys
import tkinter as tk

from game.saves import SAVES_DIR
from game.state import new_game
from ui import theme
from ui.game_screen import GameScreen
from ui.title_screen import TitleScreen

MIN_PYTHON = (3, 10)
WINDOW_SIZE = "1280x800"   # pixels
MIN_WINDOW = (960, 600)    # pixels
SECONDS_PER_MONTH = 60     # spec.md: 1 month passes every minute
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
        """Start a new city and open the game screen."""
        self.state = new_game(population=self.options.population, budget=self.options.budget)
        self._switch(GameScreen)


def non_negative_int(text):
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("must be 0 or more")
    return value


def parse_args(argv):
    parser = argparse.ArgumentParser(description="City Planner")
    parser.add_argument("--fast", action="store_true",
                        help="testing: 1 month every 2 seconds instead of every 60 seconds")
    parser.add_argument("--population", type=non_negative_int, metavar="N",
                        help="testing: start the new city with N people")
    parser.add_argument("--budget", type=int, metavar="N",
                        help="testing: start the new city with N US dollars")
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
