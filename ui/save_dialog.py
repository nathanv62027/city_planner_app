"""Save-slot picker shared by the pause menu and title screen."""

import tkinter as tk
from tkinter import messagebox
from pathlib import Path

from game import units
from game.saves import list_saves
from ui import theme
from ui.widgets import FlatButton, center_window


class SaveSlotDialog(tk.Toplevel):
    def __init__(self, parent, app, mode, on_loaded=None, on_saved=None):
        super().__init__(parent)
        self.app = app
        self.mode = mode
        self.on_loaded = on_loaded
        self.on_saved = on_saved
        self.title("Save Game" if mode == "save" else "Open City")
        self.configure(bg=theme.COLORS["bg"])
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        center_window(self)
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        c = theme.COLORS
        tk.Label(self, text=self.title(), font=theme.font(18, "bold"),
                 bg=c["bg"], fg=c["text"]).pack(anchor="w", padx=theme.PAD, pady=theme.PAD)

        for details in list_saves(app.saves_dir):
            slot = details["slot"]
            card = tk.Frame(self, bg=c["panel"], highlightthickness=1,
                            highlightbackground=c["border"])
            card.pack(fill="x", padx=theme.PAD, pady=4)
            info = tk.Frame(card, bg=c["panel"])
            info.pack(side="left", fill="both", expand=True, padx=theme.PAD_SMALL, pady=theme.PAD_SMALL)
            tk.Label(info, text=details["label"], font=theme.font(13, "bold"),
                     bg=c["panel"], fg=c["text"], anchor="w").pack(fill="x")
            if details.get("error"):
                summary = details["error"]
            elif details["exists"]:
                summary = (
                    f'{details["city_name"]}  •  {details["date"]}\n'
                    f'{units.people(details["population"])}  •  {units.money(details["budget"])}\n'
                    f'Saved: {details["saved_at"]}'
                )
            else:
                summary = "Empty slot"
            tk.Label(info, text=summary, font=theme.font(10), bg=c["panel"],
                     fg=c["text_muted"], anchor="w", justify="left").pack(fill="x", pady=(3, 0))

            if mode == "save":
                command = lambda selected=slot: self._save(selected)
                enabled = True
            else:
                command = lambda selected=slot: self._load(selected)
                enabled = details["exists"]
            button = FlatButton(card, "Save" if mode == "save" else "Open",
                                command=command, primary=mode == "save", size=11)
            button.pack(side="right", padx=theme.PAD_SMALL)
            button.set_enabled(enabled)

        FlatButton(self, "Cancel", command=self.destroy, primary=False).pack(
            anchor="e", padx=theme.PAD, pady=theme.PAD)

    def _save(self, slot):
        path = Path(self.app.saves_dir) / f"{slot}.json"
        if path.is_file() and not messagebox.askyesno(
                "Overwrite save?", "This slot already has a city. Replace it?",
                parent=self):
            return
        if self.app.save_slot(slot):
            self.destroy()
            if self.on_saved is not None:
                self.on_saved()

    def _load(self, slot):
        try:
            state = self.app.load_slot(slot)
        except (OSError, ValueError, TypeError, KeyError) as error:
            messagebox.showerror("Could not open city", str(error), parent=self)
            return
        self.destroy()
        if self.on_loaded is not None:
            self.on_loaded(state)
        else:
            self.app.open_saved_game(state)
