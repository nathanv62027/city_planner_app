"""Plain-English hover tips for civil and city-planning terms."""

import tkinter as tk

from ui import theme

TOOLTIP_TEXT = {
    "storm sewer": "Underground drains that carry rainwater away from streets to help prevent flooding.",
    "sanitary sewer": "Underground pipes that carry wastewater from homes and businesses to treatment.",
    "water main": "A large underground pipe that distributes drinking water through the city.",
    "sewer pipe": "An underground pipe that carries wastewater away from buildings.",
    "public works": "The city team responsible for maintaining public roads and utilities.",
    "streetlight": "A light beside a road that helps people see after dark.",
    "in disrepair": "This infrastructure needs repair because it has reached the end of its service life.",
    "infrastructure": "The roads and utility systems a city relies on every day.",
    "asphalt": "A flexible paving material commonly used to build roads.",
    "concrete": "A durable paving material often used for roads that need to last longer.",
    "bulldoze": "Remove the selected road or zone from the city map.",
    "bridge": "A structure that carries a road over a river, valley, or another route.",
    "residential": "Land set aside for homes and other places where people live.",
    "commercial": "Land used for businesses, shops, and offices.",
    "industrial": "Land used for factories, warehouses, and other production.",
    "utility": "A service such as water, power, or sewer that supports buildings.",
    "road": "A paved route that lets people and goods travel through the city.",
    "park": "Public green space for recreation and plants.",
    "disrepair": "A damaged or worn condition that means infrastructure needs repair.",
    "municipal bond": "Money a city borrows now and repays in monthly payments with interest over 10 or 20 years.",
    "tax rate": "How much the city collects compared with the standard rate. Higher taxes bring in more money but make residents less happy, so the city grows more slowly.",
    "unemployment": "Residents who want a job but cannot find one. Commercial and industrial zones provide jobs; unemployment lowers happiness.",
    "demand": "What the city needs more of: homes (R), shops and offices (C), or industry (I). A bar to the right means build more of that zone.",
}


def tooltip_text(text):
    """Return the most specific glossary tip matching visible text."""
    normalized = text.casefold()
    for term in sorted(TOOLTIP_TEXT, key=len, reverse=True):
        if term in normalized:
            return TOOLTIP_TEXT[term]
    return None


def bind_term_tooltip(widget, text, delay_ms=500):
    """Attach the matching glossary tip to a Tk widget, if one exists."""
    description = tooltip_text(text)
    if description is None:
        return None
    tooltip = Tooltip(widget, description, delay_ms)
    widget._term_tooltip = tooltip
    return tooltip


class Tooltip:
    def __init__(self, widget, text, delay_ms=500):
        self.widget = widget
        self.text = text
        self.delay_ms = delay_ms
        self._after_id = None
        self._window = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<ButtonPress>", self.hide, add="+")
        widget.bind("<Destroy>", self._on_destroy, add="+")

    @property
    def window(self):
        return self._window

    def _schedule(self, _event=None):
        self.hide()
        self._after_id = self.widget.after(self.delay_ms, self.show)

    def show(self):
        self._after_id = None
        self._destroy_window()
        if not self.widget.winfo_exists():
            return

        colors = theme.COLORS
        window = tk.Toplevel(self.widget.winfo_toplevel())
        window.wm_overrideredirect(True)
        window.configure(bg=colors["border"])
        label = tk.Label(
            window, text=self.text, font=theme.font(10),
            bg=colors["panel_alt"], fg=colors["text"],
            justify="left", wraplength=280, padx=9, pady=6,
        )
        label.pack(padx=1, pady=1)
        window.update_idletasks()

        x = self.widget.winfo_rootx() + 10
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        width, height = window.winfo_width(), window.winfo_height()
        x = min(max(8, x), screen_width - width - 8)
        if y + height > screen_height:
            y = self.widget.winfo_rooty() - height - 6
        y = max(8, y)
        window.geometry(f"+{x}+{y}")
        self._window = window

    def hide(self, _event=None):
        if self._after_id is not None:
            self.widget.after_cancel(self._after_id)
            self._after_id = None
        self._destroy_window()

    def _destroy_window(self):
        if self._window is not None:
            if self._window.winfo_exists():
                self._window.destroy()
            self._window = None

    def _on_destroy(self, event):
        if event.widget is self.widget:
            self.hide()
