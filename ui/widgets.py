"""Small reusable widgets.

tk.Button ignores background colors on macOS, so buttons are built from a
Label instead. This keeps the flat, modern look the same on Mac and Windows.
"""

import tkinter as tk

from ui import theme


class RoundedPanel(tk.Frame):
    """A frame with a rounded canvas surface and an inset content frame."""

    def __init__(self, parent, bg, border=None, radius=10, **kwargs):
        surface = parent.cget("bg")
        super().__init__(parent, bg=surface, **kwargs)
        self.radius = radius
        self._fill = bg
        self._border = border or theme.COLORS["border"]
        self.canvas = tk.Canvas(
            self, bg=surface, bd=0, highlightthickness=0, takefocus=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.content = tk.Frame(self, bg=bg)
        self.content.place(
            x=radius, y=radius, relwidth=1, width=-2 * radius,
            relheight=1, height=-2 * radius,
        )
        self.bind("<Configure>", self._draw_surface, add="+")

    def _draw_surface(self, event):
        width, height = event.width, event.height
        if width < 2 or height < 2:
            return
        radius = min(self.radius, width / 2, height / 2)
        points = (
            radius, 0, width - radius, 0, width, 0, width, radius,
            width, height - radius, width, height, width - radius, height,
            radius, height, 0, height, 0, height - radius, 0, radius, 0, 0,
        )
        self.canvas.delete("rounded_panel")
        self.canvas.create_polygon(
            *points, fill=self._fill, outline=self._border, width=1,
            smooth=True, splinesteps=12, tags="rounded_panel",
        )


class FlatButton(tk.Label):
    """A flat button with hover and disabled states."""

    def __init__(self, parent, text, command=None, primary=True, size=13, width=None, **kwargs):
        self._command = command
        self._primary = primary
        self._enabled = True
        self._size = size
        super().__init__(
            parent,
            text=text,
            font=theme.font(size, "bold" if primary else "normal"),
            padx=theme.PAD,
            pady=theme.PAD_SMALL,
            cursor="hand2",
            width=width,
            **kwargs,
        )
        self._paint()
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    # Colors -----------------------------------------------------------
    def _colors(self, hover=False):
        c = theme.COLORS
        if not self._enabled:
            return c["disabled_bg"], c["disabled_text"]
        if self._primary:
            return (c["accent_hover"] if hover else c["accent"]), "#ffffff"
        return (c["border"] if hover else c["panel_alt"]), c["text"]

    def _paint(self, hover=False):
        bg, fg = self._colors(hover)
        self.configure(bg=bg, fg=fg)

    # Events -----------------------------------------------------------
    def _on_enter(self, _event):
        self._paint(hover=True)

    def _on_leave(self, _event):
        self._paint(hover=False)

    def _on_click(self, _event):
        if self._enabled and self._command is not None:
            self._command()

    # Public -----------------------------------------------------------
    def set_enabled(self, enabled):
        self._enabled = bool(enabled)
        self.configure(cursor="hand2" if self._enabled else "arrow")
        self._paint()

    def set_primary(self, primary):
        """Switch between the blue (primary) and grey look, e.g. for the selected tool."""
        self._primary = bool(primary)
        self.configure(font=theme.font(self._size, "bold" if self._primary else "normal"))
        self._paint()

    @property
    def enabled(self):
        return self._enabled
