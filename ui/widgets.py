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


def dark_scrollbar(parent, command):
    """A vertical scrollbar in the app's colors. (tk.Scrollbar is always light
    gray on macOS, so this uses a ttk scrollbar with the 'clam' look.)"""
    from tkinter import ttk
    c = theme.COLORS
    style = ttk.Style(parent)
    if style.theme_use() != "clam":
        style.theme_use("clam")
    style.layout("City.Vertical.TScrollbar", [
        ("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
    style.configure("City.Vertical.TScrollbar", troughcolor=c["panel"],
                    background=c["border"], bordercolor=c["panel"],
                    lightcolor=c["border"], darkcolor=c["border"], gripcount=0,
                    arrowsize=8)
    style.map("City.Vertical.TScrollbar",
              background=[("active", c["text_muted"])])
    return ttk.Scrollbar(parent, orient="vertical", command=command,
                         style="City.Vertical.TScrollbar")


def center_window(window):
    """Place a dialog in the middle of the main game window (a little above
    center), once its contents are built, instead of the screen's corner."""
    def place():
        try:
            window.update_idletasks()
            root = window.nametowidget(".")
            width, height = window.winfo_reqwidth(), window.winfo_reqheight()
            x = root.winfo_rootx() + max(0, (root.winfo_width() - width) // 2)
            y = root.winfo_rooty() + max(0, (root.winfo_height() - height) // 3)
            window.geometry(f"+{x}+{y}")
        except tk.TclError:
            pass   # the dialog was closed before it was placed
    window.after_idle(place)


class ScrollArea(tk.Frame):
    """A frame whose contents (self.inner) scroll vertically with the mouse
    wheel, trackpad, or the scrollbar. The scrollbar hides when everything fits."""

    def __init__(self, parent, bg, **kwargs):
        super().__init__(parent, bg=bg, **kwargs)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.scrollbar = dark_scrollbar(self, self.canvas.yview)
        self.canvas.configure(yscrollcommand=self._on_scroll_set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self._window, width=e.width))
        # The wheel and trackpad scroll this area only while the pointer is over it.
        self._wheel_ids = []
        self._bind_wheel()

    def _on_scroll_set(self, first, last):
        if float(first) <= 0.0 and float(last) >= 1.0:
            self.scrollbar.pack_forget()
        elif not self.scrollbar.winfo_manager():
            self.scrollbar.pack(side="right", fill="y", before=self.canvas)
        self.scrollbar.set(first, last)

    def _bind_wheel(self, _event=None):
        root = self.winfo_toplevel()
        self._wheel_ids = [
            ("<MouseWheel>", root.bind("<MouseWheel>", self._on_wheel, add="+")),
        ]
        try:
            self._wheel_ids.append(
                ("<TouchpadScroll>", root.bind("<TouchpadScroll>", self._on_touchpad, add="+")))
        except tk.TclError:
            pass   # Tk 8.6 has no <TouchpadScroll>; trackpads send <MouseWheel> there

    def _unbind_wheel(self, _event=None):
        root = self.winfo_toplevel()
        for sequence, func_id in self._wheel_ids:
            try:
                root.unbind(sequence, func_id)
            except tk.TclError:
                pass
        self._wheel_ids = []

    def _pointer_inside(self, event):
        x, y = event.x_root - self.winfo_rootx(), event.y_root - self.winfo_rooty()
        return 0 <= x < self.winfo_width() and 0 <= y < self.winfo_height()

    def _on_wheel(self, event):
        if not self._pointer_inside(event):
            return
        step = -1 if event.delta > 0 else 1
        if abs(event.delta) >= 120:          # Windows: multiples of 120
            step = int(-event.delta / 120)
        self.canvas.yview_scroll(step, "units")

    def _on_touchpad(self, event):
        if not self._pointer_inside(event):
            return
        dy = event.delta & 0xFFFF
        if dy >= 0x8000:
            dy -= 0x10000
        if dy:
            self.canvas.yview_scroll(-1 if dy > 0 else 1, "units")

    def destroy(self):
        self._unbind_wheel()
        super().destroy()
