"""Colors and fonts for the app (spec.md: VISUAL STYLE).

Dark theme is the default. A light theme is added in a later phase.
"""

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

# The theme in use. Later phases switch this when the user picks light mode.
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


def font(size=12, weight="normal"):
    """Font tuple for a widget, e.g. font(28, "bold")."""
    return (FONT_FAMILY, size, weight)


def blend(color, other, amount):
    """Mix two "#rrggbb" colors. amount 0 = color, 1 = other."""
    a = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    mixed = [round(x + (y - x) * amount) for x, y in zip(a, b)]
    return "#" + "".join(f"{v:02x}" for v in mixed)
