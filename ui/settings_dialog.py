"""Settings dialog for theme, default map view, and autosave."""

import tkinter as tk

from ui import theme
from ui.widgets import FlatButton


class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.title("Settings")
        self.configure(bg=theme.COLORS["bg"])
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        c = theme.COLORS
        settings = app.settings
        body = tk.Frame(self, bg=c["bg"])
        body.pack(fill="both", expand=True, padx=theme.PAD, pady=theme.PAD)

        self.theme_choice = tk.StringVar(value=settings["theme"])
        self.map_view_choice = tk.StringVar(value=settings["default_map_view"])
        self.autosave_choice = tk.BooleanVar(value=settings["autosave_enabled"])

        self._section(body, "Theme")
        self._radio(body, "Dark", self.theme_choice, "dark")
        self._radio(body, "Light", self.theme_choice, "light")

        self._section(body, "Default map view")
        self._radio(body, "2D", self.map_view_choice, "2d")
        self._radio(body, "3D", self.map_view_choice, "3d")
        tk.Label(
            body, text="3D view will be available in a later phase.",
            font=theme.font(10), bg=c["bg"], fg=c["text_muted"], anchor="w",
        ).pack(fill="x", pady=(0, theme.PAD_SMALL))

        tk.Checkbutton(
            body, text="Autosave every 12 months and when quitting to title",
            variable=self.autosave_choice, font=theme.font(11),
            bg=c["bg"], fg=c["text"], activebackground=c["bg"],
            activeforeground=c["text"], selectcolor=c["panel_alt"],
            highlightthickness=0,
        ).pack(anchor="w", pady=theme.PAD_SMALL)

        buttons = tk.Frame(body, bg=c["bg"])
        buttons.pack(fill="x", pady=(theme.PAD, 0))
        FlatButton(
            buttons, "Save Settings", command=self._save,
            primary=True, size=11,
        ).pack(side="left", expand=True, fill="x", padx=(0, 4))
        FlatButton(
            buttons, "Cancel", command=self.destroy,
            primary=False, size=11,
        ).pack(side="left", expand=True, fill="x", padx=(4, 0))

    def _section(self, parent, text):
        tk.Label(
            parent, text=text, font=theme.font(12, "bold"),
            bg=theme.COLORS["bg"], fg=theme.COLORS["text"], anchor="w",
        ).pack(fill="x", pady=(theme.PAD_SMALL, 4))

    def _radio(self, parent, text, variable, value):
        c = theme.COLORS
        tk.Radiobutton(
            parent, text=text, variable=variable, value=value,
            font=theme.font(11), bg=c["bg"], fg=c["text"],
            activebackground=c["bg"], activeforeground=c["text"],
            selectcolor=c["panel_alt"], highlightthickness=0,
        ).pack(anchor="w")

    def _save(self):
        settings = {
            "theme": self.theme_choice.get(),
            "default_map_view": self.map_view_choice.get(),
            "autosave_enabled": self.autosave_choice.get(),
        }
        if self.app.update_settings(settings):
            self.destroy()
