"""Colors and fonts for the app (spec.md: VISUAL STYLE)."""

import tkinter.font as tkfont

DARK = {
    "bg": "#161a22",          # window background (dark navy/charcoal)
    "panel": "#1e2430",       # side panels and top bar
    "panel_alt": "#252c3a",   # cards inside panels
    "map_bg": "#1b2029",      # map canvas background
    "block": "#2a3140",       # city blocks
    "road": "#4a5263",        # roads
    "road_major": "#6b7385",  # major roads
    "text": "#e8ecf2",        # main text
    "text_muted": "#9aa3b2",  # secondary text
    "accent": "#3d8bfd",      # buttons, selection, highlights
    "accent_hover": "#5a9dff",
    "disabled_bg": "#2a303c",
    "disabled_text": "#5f6878",
    "border": "#2e3646",
    "good": "#5fbf7a",        # rising numbers (growth)
    "bad": "#f06a6a",         # falling numbers, negative budget
    # Map
    "land": "#1f2532",        # map area
    "void": "#12151b",        # outside the map's edge
    "grid": "#272e3b",        # grid lines
    # Zone colors (muted)
    "residential": "#5fa36a",
    "commercial": "#4c8df6",
    "industrial": "#e0a13a",
    "park": "#2f6b4f",
    "water": "#2b4c6f",
}

LIGHT = {
    "bg": "#f2f4f8",
    "panel": "#ffffff",
    "panel_alt": "#edf1f7",
    "map_bg": "#e9edf3",
    "block": "#d8dee8",
    "road": "#9aa4b4",
    "road_major": "#7d889a",
    "text": "#202938",
    "text_muted": "#5d6878",
    "accent": "#1769d2",
    "accent_hover": "#0f5bbd",
    "disabled_bg": "#e1e5eb",
    "disabled_text": "#8a93a0",
    "border": "#cbd2dc",
    "good": "#267a3e",
    "bad": "#bd3434",
    "land": "#e4e9f0",
    "void": "#d5dce6",
    "grid": "#d0d7e1",
    "residential": "#4d925b",
    "commercial": "#286cc5",
    "industrial": "#a66a0a",
    "park": "#276544",
    "water": "#2b6f9e",
}

COLORS = DARK

# Spacing in pixels
PAD = 16
PAD_SMALL = 8

# Preferred fonts, first one installed wins (Mac, Windows, then fallbacks).
_FONT_CHOICES = ["SF Pro Text", "Segoe UI", "Helvetica Neue", "Helvetica", "Arial"]
FONT_FAMILY = "TkDefaultFont"


def setup_fonts(root):
    """Pick the font family once the Tk root window exists."""
    global FONT_FAMILY
    installed = set(tkfont.families(root))
    for name in _FONT_CHOICES:
        if name in installed:
            FONT_FAMILY = name
            return FONT_FAMILY
    FONT_FAMILY = "TkDefaultFont"
    return FONT_FAMILY


def apply_theme(name):
    """Select the app-wide color palette."""
    global COLORS
    if name not in ("dark", "light"):
        raise ValueError(f"Unknown theme: {name}")
    COLORS = LIGHT if name == "light" else DARK


def font(size=12, weight="normal"):
    """Font tuple for a widget, e.g. font(28, "bold")."""
    return (FONT_FAMILY, size, weight)


def blend(color, other, amount):
    """Mix two "#rrggbb" colors. amount 0 = color, 1 = other."""
    a = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    mixed = [round(x + (y - x) * amount) for x, y in zip(a, b)]
    return "#" + "".join(f"{v:02x}" for v in mixed)
