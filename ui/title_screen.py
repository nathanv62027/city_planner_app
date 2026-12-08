"""Title screen (spec.md: SCREENS): City Planner, with New City, Continue, Load.

The background is a city skyline image drawn on a Canvas, so the title text
sits on the image without a box behind it.
"""

import tkinter as tk
from pathlib import Path

from game.saves import has_any_save
from ui import theme
from ui.widgets import FlatButton

BACKGROUND_FILE = Path(__file__).resolve().parent.parent / "assets" / "title_background.png"
SKY_COLOR = "#181c27"  # color at the top of the image; fills any gap around it

# Vertical positions in pixels from the top, chosen to sit in the image's dark sky.
TITLE_Y = 110
SUBTITLE_Y = 168
BUTTONS_Y = 215
BUTTON_GAP = 8  # pixels between buttons


class TitleScreen(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=SKY_COLOR)
        self.app = app
        c = theme.COLORS

        self.canvas = tk.Canvas(self, bg=SKY_COLOR, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self._base_image = self._load_background()
        self._big_image = None  # 2x copy, made only for very large windows
        self._image_item = None
        if self._base_image is not None:
            self._image_item = self.canvas.create_image(0, 0, image=self._base_image, anchor="n")

        self._title_item = self.canvas.create_text(
            0, TITLE_Y, text="City Planner", font=theme.font(48, "bold"),
            fill=theme.DARK["text"])
        self._subtitle_item = self.canvas.create_text(
            0, SUBTITLE_Y, text="Plan, build, and grow your city",
            font=theme.font(16), fill=theme.DARK["text_muted"])

        # Each button is its own canvas item, so the image shows in the gaps between them.
        self.new_button = FlatButton(self.canvas, "New City", command=app.show_game, width=16)
        self.continue_button = FlatButton(self.canvas, "Continue", command=app.continue_game,
                                          primary=False, width=16)
        self.load_button = FlatButton(
            self.canvas, "Load", command=lambda: app.open_save_dialog("load"),
            primary=False, width=16)
        self._buttons = [self.new_button, self.continue_button, self.load_button]
        self._button_items = [self.canvas.create_window(0, BUTTONS_Y, window=b, anchor="n")
                              for b in self._buttons]

        # Continue and Load stay greyed out until a save exists.
        saves_exist = has_any_save(app.saves_dir)
        self.continue_button.set_enabled(saves_exist)
        self.load_button.set_enabled(saves_exist)

        self.canvas.bind("<Configure>", self._layout)

    def _load_background(self):
        """Load the skyline image. If it is missing, show the plain sky color instead."""
        try:
            return tk.PhotoImage(master=self, file=str(BACKGROUND_FILE))
        except tk.TclError:
            return None

    def _layout(self, event):
        """Keep everything centered and the image covering the window as it resizes."""
        center_x = event.width / 2
        for item in (self._title_item, self._subtitle_item):
            self.canvas.coords(item, center_x, self.canvas.coords(item)[1])
        y = BUTTONS_Y
        for button, item in zip(self._buttons, self._button_items):
            self.canvas.coords(item, center_x, y)
            y += button.winfo_reqheight() + BUTTON_GAP

        if self._image_item is None:
            return
        image = self._base_image
        # Only for windows larger than the image (about 2064 x 1152 pixels): use a 2x copy.
        if event.width > image.width() or event.height > image.height():
            if self._big_image is None:
                self._big_image = self._base_image.zoom(2)
            image = self._big_image
        self.canvas.itemconfigure(self._image_item, image=image)
        # Anchored at the top center: the dark sky stays behind the title.
        self.canvas.coords(self._image_item, center_x, 0)
