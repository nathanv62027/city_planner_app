"""2D top-down city map (spec.md: MAP VIEWS, City Map).

This is the editing view. Tools in the bottom-left corner of the map:
- Select: click and drag anywhere to pan the map. Click a zone or road to
  select it; once it is selected, drag it to move it, or drag its corner
  or end handles to resize or lengthen it. Delete removes it. Dragging a
  zone or road that isn't selected pans, so nothing moves by accident.
- Residential / Commercial / Industrial / Park: drag to draw a zone.
- Road: drag to draw a straight road.
- Bulldoze: click (or drag over) zones and roads to remove them.

Moving around (works with a trackpad or a mouse):
- Zoom: two-finger scroll on a trackpad (like Apple or Google Maps), the
  mouse wheel, the + / − buttons, or the + and − keys.
- Pan: click and drag (Select tool), right-drag with any tool, or the
  arrow keys.
Tk 9 (newer Python on Mac) reports trackpad scrolling as <TouchpadScroll>,
separately from the mouse wheel, so both are handled.

Zones are labeled with their initial (R, C, I, P) in their outline color.
Selecting a zone or road shows a card above it with its full label: type
and size in acres, or street name and length in miles.
"""

import math
import tkinter as tk

from game import units
from game.citymap import (CELL_ACRES, CELL_MILES, ZONE_INITIALS, ZONE_KINDS, ZONE_NAMES, Road, Zone,
                          normalize_rect, straight_segment)
from ui import theme
from ui.tooltips import bind_term_tooltip
from ui.widgets import FlatButton

DEFAULT_SCALE = 16      # pixels per cell when the map opens
MIN_SCALE = 1.5         # most zoomed out (pixels per cell): the whole map fits on screen
MAX_SCALE = 48          # most zoomed in (pixels per cell)
ZOOM_STEP = 1.2         # each scroll step or button press zooms by 20%
GRID_MIN_SCALE = 10     # grid lines are hidden when zoomed out past this
INITIAL_MIN_PX = 12     # zone initials are hidden when the zone is smaller than this on screen
INITIAL_MAX_PX = 30     # largest zone initial (pixels tall)
CARD_PAD_X = 10         # pixels of padding inside the selection info card
CARD_PAD_Y = 6
CARD_GAP = 10           # pixels between the card and the selected item
CONSTRUCTION_DASH = (5, 3)  # dashed outline for zones and roads under construction
HANDLE_SIZE = 8         # pixels, corner/end handles on the selection
HANDLE_HIT = 10         # pixels, how close a click must be to grab a handle
MARGIN = 12             # pixels between overlays and the map edge
COMPASS_RADIUS = 18     # pixels
KEY_PAN_STEP = 80       # pixels moved per arrow-key press
TOUCHPAD_ZOOM_RATE = 0.004  # zoom change per pixel of two-finger scroll (0.4%); larger = more sensitive
CLICK_SLOP = 4         # pixels the pointer may move and still count as a click, not a drag

TOOLS = [
    ("select", "Select"),
    ("residential", "Residential"),
    ("commercial", "Commercial"),
    ("industrial", "Industrial"),
    ("park", "Park"),
    ("road", "Road"),
    ("bulldoze", "Bulldoze"),
]
TOOL_CURSORS = {"select": "arrow", "road": "crosshair", "bulldoze": "X_cursor"}


def construction_status(item, projects):
    """Info-card line for a zone or road that is being built, e.g.
    "Under construction  •  5 months left". Empty when nothing is being built."""
    extension = next((
        project for project in projects
        if isinstance(item, Zone) and project.target_type == "zone"
        and project.target_id == item.id and project.is_extension
    ), None)
    if extension is not None:
        return f"Expanding  •  {units.months(extension.months_remaining)} left"
    if item.under_construction:
        return f"Under construction  •  {units.months(item.months_remaining)} left"
    return ""


def added_rectangles(old_rect, new_rect):
    """Return the parts of a resized rectangle not covered by its old footprint."""
    old_x, old_y, old_w, old_h = old_rect
    new_x, new_y, new_w, new_h = new_rect
    x0, y0 = max(old_x, new_x), max(old_y, new_y)
    x1 = min(old_x + old_w, new_x + new_w)
    y1 = min(old_y + old_h, new_y + new_h)
    if x0 >= x1 or y0 >= y1:
        return [new_rect]

    additions = []
    if new_y < y0:
        additions.append((new_x, new_y, new_w, y0 - new_y))
    if y1 < new_y + new_h:
        additions.append((new_x, y1, new_w, new_y + new_h - y1))
    if new_x < x0:
        additions.append((new_x, y0, x0 - new_x, y1 - y0))
    if x1 < new_x + new_w:
        additions.append((x1, y0, new_x + new_w - x1, y1 - y0))
    return additions


class MapView2D:
    def __init__(self, canvas, city_map, on_change=None, on_project=None, on_need_select=None,
                 camera=None, projects_provider=None):
        self.canvas = canvas
        self.city = city_map
        self.on_change = on_change or (lambda: None)
        self.on_project = on_project
        self.on_need_select = on_need_select or (lambda _need: None)
        self.projects_provider = projects_provider or (lambda: ())
        self.needs = []
        self.scale = camera["scale"] if camera is not None else DEFAULT_SCALE
        self.origin_x = 0.0   # screen x of the map's top-left corner (pixels)
        self.origin_y = 0.0
        self._pending_center = camera["center"] if camera is not None else None
        self.top_right_inset = 0  # pixels kept free at the top right (stats preview card)
        self.tool = "select"
        self.selected = None      # the selected Zone or Road
        self._drag = None         # what the current mouse drag is doing
        self._centered = camera is not None
        self._last_size = None
        self._pan_last = None
        if self._pending_center is not None:
            self.center_on(*self._pending_center)

        canvas.configure(bg=theme.COLORS["void"], cursor="arrow")
        self._build_toolbar()
        self._build_zoom_buttons()

        canvas.bind("<Configure>", self._on_configure)
        canvas.bind("<ButtonPress-1>", self._on_press)
        canvas.bind("<B1-Motion>", self._on_motion)
        canvas.bind("<ButtonRelease-1>", self._on_release)
        # Right button is Button-2 on Mac and Button-3 on Windows; middle is the other.
        for button in ("2", "3"):
            canvas.bind(f"<ButtonPress-{button}>", self._on_pan_start)
            canvas.bind(f"<B{button}-Motion>", self._on_pan_move)
        canvas.bind("<MouseWheel>", self._on_wheel)                       # mouse wheel (Mac, Windows)
        canvas.bind("<Button-4>", lambda e: self.zoom_at(e.x, e.y, ZOOM_STEP))      # Linux
        canvas.bind("<Button-5>", lambda e: self.zoom_at(e.x, e.y, 1 / ZOOM_STEP))  # Linux
        try:
            canvas.bind("<TouchpadScroll>", self._on_touchpad)            # trackpad, Tk 9 only
        except tk.TclError:
            pass  # Tk 8.6 sends trackpad scrolling as <MouseWheel>, handled above

        root = canvas.winfo_toplevel()
        keys = {"<Delete>": self._on_delete_key, "<BackSpace>": self._on_delete_key}
        for seq in ("<plus>", "<equal>", "<KP_Add>"):
            keys[seq] = lambda _e: self.zoom_center(ZOOM_STEP)
        for seq in ("<minus>", "<KP_Subtract>"):
            keys[seq] = lambda _e: self.zoom_center(1 / ZOOM_STEP)
        for seq, (dx, dy) in {"<Left>": (1, 0), "<Right>": (-1, 0),
                              "<Up>": (0, 1), "<Down>": (0, -1)}.items():
            keys[seq] = lambda _e, dx=dx, dy=dy: self.pan_by(dx * KEY_PAN_STEP, dy * KEY_PAN_STEP)
        self._key_bindings = [(seq, root.bind(seq, fn, add="+")) for seq, fn in keys.items()]

    # Overlays --------------------------------------------------------------------
    def _build_toolbar(self):
        c = theme.COLORS
        bar = tk.Frame(self.canvas, bg=c["panel"], highlightthickness=1,
                       highlightbackground=c["border"], padx=6, pady=6)
        self.tool_buttons = {}
        for name, label in TOOLS:
            button = FlatButton(bar, label, command=lambda n=name: self.set_tool(n),
                                primary=(name == self.tool), size=11, width=10)
            button.configure(padx=6, pady=5)
            button.pack(fill="x", pady=2)
            bind_term_tooltip(button, label)
            self.tool_buttons[name] = button
        bar.place(x=MARGIN, rely=1.0, y=-MARGIN, anchor="sw")
        self.toolbar = bar

    def _build_zoom_buttons(self):
        c = theme.COLORS
        box = tk.Frame(self.canvas, bg=c["panel"], highlightthickness=1,
                       highlightbackground=c["border"], padx=4, pady=4)
        self.zoom_in_button = FlatButton(box, "+", primary=False, size=15,
                                         command=lambda: self.zoom_center(ZOOM_STEP))
        self.zoom_out_button = FlatButton(box, "−", primary=False, size=15,
                                          command=lambda: self.zoom_center(1 / ZOOM_STEP))
        for button in (self.zoom_in_button, self.zoom_out_button):
            button.configure(padx=10, pady=2)
            button.pack(fill="x", pady=2)
        box.place(relx=1.0, rely=1.0, x=-MARGIN, y=-MARGIN, anchor="se")
        self.zoom_box = box

    def set_tool(self, name):
        self.tool = name
        for tool_name, button in self.tool_buttons.items():
            button.set_primary(tool_name == name)
        if name != "select":
            self.selected = None
        self.canvas.configure(cursor=TOOL_CURSORS.get(name, "crosshair"))
        self.redraw()

    def set_top_right_inset(self, pixels):
        """Keep the compass below the statistics preview card when it is showing."""
        self.top_right_inset = pixels
        self.redraw()

    def set_needs(self, needs):
        self.needs = list(needs)
        self.redraw()

    def focus_need(self, need):
        self.set_tool("select")
        self._selected_need_id = need.infrastructure_id
        if need.target_type == "road":
            self.selected = next(
                (road for road in self.city.roads if road.id == need.target_id), None)
        else:
            self.selected = next(
                (zone for zone in self.city.zones if zone.id == need.target_id), None)
        self.center_on(need.x + 0.5, need.y + 0.5)
        self._clamp_camera()
        self.redraw()
        self.on_need_select(need)

    # Camera ------------------------------------------------------------------------
    def cell_to_screen(self, cx, cy):
        return self.origin_x + cx * self.scale, self.origin_y + cy * self.scale

    def screen_to_cell(self, px, py):
        """Exact (fractional) cell position under a screen point."""
        return (px - self.origin_x) / self.scale, (py - self.origin_y) / self.scale

    def cell_at(self, px, py):
        """The whole cell (column, row) under a screen point."""
        fx, fy = self.screen_to_cell(px, py)
        return math.floor(fx), math.floor(fy)

    def center_on(self, cx, cy):
        w, h = self._canvas_size()
        self.origin_x = w / 2 - cx * self.scale
        self.origin_y = h / 2 - cy * self.scale

    def get_camera_state(self):
        w, h = self._canvas_size()
        return {
            "scale": self.scale,
            "center": self.screen_to_cell(w / 2, h / 2),
        }

    def zoom_at(self, px, py, factor):
        """Zoom in or out keeping the point under the mouse in place."""
        new_scale = max(MIN_SCALE, min(MAX_SCALE, self.scale * factor))
        if new_scale == self.scale:
            return
        fx, fy = self.screen_to_cell(px, py)
        self.scale = new_scale
        self.origin_x = px - fx * self.scale
        self.origin_y = py - fy * self.scale
        self._clamp_camera()
        self.redraw()

    def zoom_center(self, factor):
        w, h = self._canvas_size()
        self.zoom_at(w / 2, h / 2, factor)

    def pan_by(self, dx, dy):
        self.origin_x += dx
        self.origin_y += dy
        self._clamp_camera()
        self.redraw()

    def _clamp_camera(self):
        """Keep part of the map under the middle of the view so it can't get lost."""
        w, h = self._canvas_size()
        map_w, map_h = self.city.width * self.scale, self.city.height * self.scale
        self.origin_x = min(w / 2, max(w / 2 - map_w, self.origin_x))
        self.origin_y = min(h / 2, max(h / 2 - map_h, self.origin_y))

    def _canvas_size(self):
        return max(self.canvas.winfo_width(), 1), max(self.canvas.winfo_height(), 1)

    # Drawing -----------------------------------------------------------------------
    def redraw(self):
        canvas, c = self.canvas, theme.COLORS
        canvas.delete("map")
        w, h = self._canvas_size()
        s = self.scale
        x0, y0 = self.cell_to_screen(0, 0)
        x1, y1 = self.cell_to_screen(self.city.width, self.city.height)
        canvas.create_rectangle(x0, y0, x1, y1, fill=c["land"], outline=c["border"], tags="map")

        if s >= GRID_MIN_SCALE:
            first_col = max(0, math.floor(-self.origin_x / s))
            last_col = min(self.city.width, math.ceil((w - self.origin_x) / s))
            for col in range(first_col, last_col + 1):
                x = self.origin_x + col * s
                canvas.create_line(x, max(y0, 0), x, min(y1, h), fill=c["grid"], tags="map")
            first_row = max(0, math.floor(-self.origin_y / s))
            last_row = min(self.city.height, math.ceil((h - self.origin_y) / s))
            for row in range(first_row, last_row + 1):
                y = self.origin_y + row * s
                canvas.create_line(max(x0, 0), y, min(x1, w), y, fill=c["grid"], tags="map")

        # Roads go underneath, so zone outlines are never covered.
        for road in self.city.roads:
            self._draw_road_surface(road)
        for zone in self.city.zones:
            self._draw_zone(zone)
        if self.selected is not None:
            self._draw_selection(self.selected)
        self._draw_hud()

    def _rect_on_screen(self, rect):
        x, y, w, h = rect
        sx, sy = self.cell_to_screen(x, y)
        return sx, sy, sx + w * self.scale, sy + h * self.scale

    def _draw_zone(self, zone):
        c = theme.COLORS
        color = c[zone.kind]
        sx0, sy0, sx1, sy1 = self._rect_on_screen(zone.rect)
        outline = c["bad"] if self._has_need("zone", zone.id) else color
        development_color = theme.blend(
            color, "#000000", min(max(zone.development_level - 1, 0) * 0.12, 0.36))
        extension = next((
            project for project in self.projects_provider()
            if project.target_type == "zone" and project.target_id == zone.id
            and project.is_extension and project.geometry is not None
        ), None)
        building = zone.under_construction and extension is None
        # Under construction: a faint fill and a dashed outline (no label; the
        # months left show in the info card when the zone is selected).
        fill = (
            theme.blend(color, c["land"], 0.85) if building
            else theme.blend(development_color, c["land"], 0.55)
        )
        # Outline drawn 1 pixel inside the zone's edge so it stays fully visible.
        zone_tag = f"zone_{zone.id}"
        self.canvas.create_rectangle(
            sx0 + 1, sy0 + 1, sx1 - 1, sy1 - 1,
            fill=fill, outline=outline, width=2, dash=CONSTRUCTION_DASH if building else (),
            tags=("map", zone_tag) + (("under_construction",) if building else ()))
        if extension is not None:
            self._draw_zone_extension(zone, extension)
        # Initial (R, C, I, P) in the zone's outline color, sized to the zone.
        smaller_side = min(sx1 - sx0, sy1 - sy0)
        if smaller_side >= INITIAL_MIN_PX:
            size_px = int(max(9, min(INITIAL_MAX_PX, smaller_side * 0.45)))
            self.canvas.create_text((sx0 + sx1) / 2, (sy0 + sy1) / 2, text=ZONE_INITIALS[zone.kind],
                                    fill=color, font=theme.font(-size_px, "bold"), tags="map")
        if smaller_side >= 14:
            self._draw_development_icon(zone, (sx0, sy0, sx1, sy1), color)

    def _draw_zone_extension(self, zone, project):
        """The planned added area: a dashed outline in the zone's color, no fill."""
        color = theme.COLORS[zone.kind]
        for rect in added_rectangles(zone.rect, project.geometry):
            sx0, sy0, sx1, sy1 = self._rect_on_screen(rect)
            self.canvas.create_rectangle(
                sx0 + 1, sy0 + 1, sx1 - 1, sy1 - 1, fill="", outline=color, width=2,
                dash=CONSTRUCTION_DASH, tags=("map", f"planned_extension_{zone.id}"),
            )

    def _draw_development_icon(self, zone, screen_rect, color):
        sx0, sy0, sx1, sy1 = screen_rect
        width, height = sx1 - sx0, sy1 - sy0
        count = max(1, min(zone.development_level, 4))
        icon_width = min(16, width * 0.3)
        icon_height = min(12, height * 0.3)
        gap = min(1, icon_width / (count * 2))
        bar_width = (icon_width - gap * (count - 1)) / count
        left = sx1 - icon_width - 3
        base = sy0 + 3 + icon_height
        for index in range(count):
            bar_height = icon_height * (index + 1) / count
            x0 = left + index * (bar_width + gap)
            self.canvas.create_rectangle(
                x0, base - bar_height, x0 + bar_width, base,
                fill=color, outline=color,
                tags=("map", "development_icon", f"development_icon_{zone.id}"),
            )

    def _draw_road_surface(self, road):
        c = theme.COLORS
        sx0, sy0, sx1, sy1 = self._rect_on_screen(road.rect)
        color = c["bad"] if self._has_need("road", road.id) else c["road"]
        if road.under_construction:
            # Under construction: a dashed outline of the road (no label; the
            # months left show in the info card when the road is selected).
            self.canvas.create_rectangle(
                sx0 + 1, sy0 + 1, sx1 - 1, sy1 - 1, fill=theme.blend(color, c["land"], 0.8),
                outline=color, width=2, dash=CONSTRUCTION_DASH,
                tags=("map", "under_construction"))
            return
        self.canvas.create_rectangle(sx0, sy0, sx1, sy1, fill=color, outline="", tags="map")

    def _draw_selection(self, item):
        c = theme.COLORS
        sx0, sy0, sx1, sy1 = self._rect_on_screen(item.rect)
        self.canvas.create_rectangle(sx0 - 2, sy0 - 2, sx1 + 2, sy1 + 2, outline=c["accent"],
                                     width=3, tags="map")
        for hx, hy in self._handle_points(item).values():
            half = HANDLE_SIZE / 2
            self.canvas.create_rectangle(hx - half, hy - half, hx + half, hy + half,
                                         fill="#ffffff", outline=c["accent"], width=2, tags="map")
        self._draw_info_card(item, (sx0, sy0, sx1, sy1))

    def _draw_info_card(self, item, screen_rect):
        """A small card just above the selected zone or road with its full label.
        Goes below it instead when there's no room above."""
        c, canvas = theme.COLORS, self.canvas
        sx0, sy0, sx1, sy1 = screen_rect
        w, h = self._canvas_size()
        if isinstance(item, Zone):
            text = f"{ZONE_NAMES[item.kind]}  •  {units.acres(item.acres)}"
        else:
            text = f"{item.name}  •  {units.miles(item.miles)}"
        status = self.construction_status(item)
        if status:
            text += f"\n{status}"
        text_item = canvas.create_text(0, 0, text=text, fill=c["text"], font=theme.font(11, "bold"),
                                       anchor="center", justify="center",
                                       tags=("map", "info_card"))
        bx0, by0, bx1, by1 = canvas.bbox(text_item)
        card_w, card_h = bx1 - bx0 + 2 * CARD_PAD_X, by1 - by0 + 2 * CARD_PAD_Y
        above = sy0 - CARD_GAP - card_h >= MARGIN
        top = sy0 - CARD_GAP - card_h if above else sy1 + CARD_GAP
        # Keep the card clear of the tool palette (bottom-left) and the zoom
        # buttons (bottom-right), which sit on top of the canvas.
        # Both are pinned MARGIN pixels from the bottom corners, so their boxes
        # follow from the canvas size and their requested sizes.
        left, right = MARGIN, w - MARGIN
        for widget, side in ((self.toolbar, "left"), (getattr(self, "zoom_box", None), "right")):
            if widget is None:
                continue
            widget_w, widget_h = widget.winfo_reqwidth(), widget.winfo_reqheight()
            if top + card_h > h - MARGIN - widget_h and top < h - MARGIN:
                if side == "left":
                    left = max(left, MARGIN + widget_w + MARGIN)
                else:
                    right = min(right, w - MARGIN - widget_w - MARGIN)
        center_x = (sx0 + sx1) / 2
        cx = min(max(center_x, left + card_w / 2), right - card_w / 2)
        if right - left < card_w:
            cx = (left + right) / 2 if right > left else center_x
        # The pointer stays over the item, inside the card's width.
        tip_x = min(max(center_x, cx - card_w / 2 + 10), cx + card_w / 2 - 10)
        if above:
            tip = (tip_x, sy0 - 4)
            base_y = top + card_h
        else:
            tip = (tip_x, sy1 + 4)
            base_y = top
        canvas.create_polygon(tip[0], tip[1], tip[0] - 6, base_y, tip[0] + 6, base_y,
                              fill=c["panel"], outline=c["border"], tags=("map", "info_card"))
        box = canvas.create_rectangle(cx - card_w / 2, top, cx + card_w / 2, top + card_h,
                                      fill=c["panel"], outline=c["border"], tags=("map", "info_card"))
        canvas.coords(text_item, cx, top + card_h / 2)
        canvas.tag_raise(box)
        canvas.tag_raise(text_item)

    def construction_status(self, item):
        """e.g. "Under construction  •  5 months left", or "" when finished."""
        return construction_status(item, self.projects_provider())

    def _handle_points(self, item):
        """Screen points of the drag handles: zone corners, or road ends."""
        sx0, sy0, sx1, sy1 = self._rect_on_screen(item.rect)
        if isinstance(item, Zone):
            return {"nw": (sx0, sy0), "ne": (sx1, sy0), "sw": (sx0, sy1), "se": (sx1, sy1)}
        if item.horizontal:
            mid = (sy0 + sy1) / 2
            return {"start": (sx0, mid), "end": (sx1, mid)}
        mid = (sx0 + sx1) / 2
        return {"start": (mid, sy0), "end": (mid, sy1)}

    def _draw_hud(self):
        canvas, c = self.canvas, theme.COLORS
        w, h = self._canvas_size()
        # Compass (north is up), top right.
        r = COMPASS_RADIUS
        cx, cy = w - MARGIN - r, MARGIN + r + self.top_right_inset
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=c["panel"], outline=c["border"],
                           width=1, tags="map")
        canvas.create_polygon(cx, cy - r + 5, cx - 5, cy + 2, cx + 5, cy + 2, fill=c["bad"],
                              outline="", tags="map")
        canvas.create_polygon(cx, cy + r - 5, cx - 5, cy + 2, cx + 5, cy + 2, fill=c["text_muted"],
                              outline="", tags="map")
        canvas.create_text(cx, cy + r + 9,
                           text="N", fill=c["text"], font=theme.font(10, "bold"), tags="map")
        # City totals, top center.
        totals = (f"Roads: {units.miles(self.city.total_road_miles)}   •   "
                  f"Zoned land: {units.acres(self.city.total_zoned_acres)}")
        canvas.create_text(w / 2, MARGIN + 8, text=totals, fill=c["text_muted"],
                           font=theme.font(11), tags="map")
        self._draw_need_pins()

    def _has_need(self, target_type, target_id):
        return any(
            need.target_type == target_type and need.target_id == target_id
            for need in self.needs
        )

    def _draw_need_pins(self):
        c = theme.COLORS
        selected_id = getattr(self, "_selected_need_id", None)
        for need in self.needs:
            x, y = self.cell_to_screen(need.x + 0.5, need.y + 0.5)
            radius = 8
            fill = c["accent"] if need.infrastructure_id == selected_id else c["bad"]
            self.canvas.create_oval(
                x - radius, y - radius, x + radius, y + radius,
                fill=fill, outline="#ffffff", width=1, tags=("map", "need_pin"),
            )
            self.canvas.create_text(
                x, y, text="!", fill="#ffffff", font=theme.font(10, "bold"),
                tags=("map", "need_pin"),
            )

    def _draw_preview(self, rect, valid, label, pointer):
        """Outline where the drag would put a zone or road, and its size."""
        c = theme.COLORS
        canvas = self.canvas
        canvas.delete("preview")
        color = c["accent"] if valid else c["bad"]
        sx0, sy0, sx1, sy1 = self._rect_on_screen(rect)
        canvas.create_rectangle(sx0, sy0, sx1, sy1, outline=color, width=2, dash=(6, 3),
                                tags=("map", "preview"))
        px, py = pointer
        text = label if valid else f"{label}  •  doesn't fit here"
        item = canvas.create_text(px + 16, py + 18, text=text, anchor="nw", fill="#ffffff",
                                  font=theme.font(11, "bold"), tags=("map", "preview"))
        bx0, by0, bx1, by1 = canvas.bbox(item)
        box = canvas.create_rectangle(bx0 - 6, by0 - 3, bx1 + 6, by1 + 3, fill=color, outline="",
                                      tags=("map", "preview"))
        canvas.tag_lower(box, item)

    # Mouse -------------------------------------------------------------------------
    def _on_configure(self, event):
        if self._pending_center is not None:
            self.center_on(*self._pending_center)
            self._pending_center = None
        elif not self._centered:
            self.center_on(self.city.width / 2, self.city.height / 2)
            self._centered = True
        elif self._last_size is not None:
            # Keep the same spot in the middle of the view as the map grows or shrinks.
            old_w, old_h = self._last_size
            self.origin_x += (event.width - old_w) / 2
            self.origin_y += (event.height - old_h) / 2
        self._last_size = (event.width, event.height)
        self._clamp_camera()
        self.redraw()

    def _on_wheel(self, event):
        """Mouse wheel zooms around the pointer."""
        if event.delta == 0:
            return
        self.zoom_at(event.x, event.y, ZOOM_STEP if event.delta > 0 else 1 / ZOOM_STEP)

    def _on_touchpad(self, event):
        """Trackpad two-finger scroll zooms smoothly around the pointer (up = in)."""
        _dx, dy = touchpad_deltas(event.delta)
        if dy:
            dy = max(-50, min(50, dy))   # ignore huge jumps from a fast flick
            self.zoom_at(event.x, event.y, math.exp(dy * TOUCHPAD_ZOOM_RATE))

    def _on_pan_start(self, event):
        self._pan_last = (event.x, event.y)

    def _on_pan_move(self, event):
        if self._pan_last is None:
            self._pan_last = (event.x, event.y)
        lx, ly = self._pan_last
        self._pan_last = (event.x, event.y)
        self.pan_by(event.x - lx, event.y - ly)

    def _on_press(self, event):
        for need in self.needs:
            px, py = self.cell_to_screen(need.x + 0.5, need.y + 0.5)
            if math.hypot(event.x - px, event.y - py) <= 10:
                self.focus_need(need)
                self._drag = None
                return
        cell = self.cell_at(event.x, event.y)
        self._drag = None
        if self.tool == "select":
            self._drag = self._start_select_drag(event, cell)
        elif self.tool in ZONE_KINDS:
            self._drag = {"mode": "new_zone", "start": cell}
        elif self.tool == "road":
            self._drag = {"mode": "new_road", "start": cell}
        elif self.tool == "bulldoze":
            self._bulldoze(cell)
            self._drag = {"mode": "bulldoze"}
        if self._drag and self._drag["mode"] not in ("pan", "bulldoze"):
            self._on_motion(event)  # show the preview straight away

    def _start_select_drag(self, event, cell):
        """Only the selected zone or road can be dragged. Anything else pans,
        or selects what's under the pointer if the mouse didn't move (a click)."""
        item = self.selected
        if item is not None:
            for name, (hx, hy) in self._handle_points(item).items():
                if abs(event.x - hx) <= HANDLE_HIT and abs(event.y - hy) <= HANDLE_HIT:
                    if isinstance(item, Zone):
                        return {"mode": "resize_zone", "corner": name, "rect": item.rect}
                    return {"mode": "road_end", "end": name}
            if item.contains(*cell):
                if isinstance(item, Zone):
                    return {"mode": "move_zone", "grab": cell, "rect": item.rect}
                return {"mode": "move_road", "grab": cell, "ends": (item.x1, item.y1, item.x2, item.y2)}
        return {"mode": "pan", "start": (event.x, event.y), "last": (event.x, event.y),
                "moved": False, "cell": cell}

    def _click_select(self, cell):
        """A click (no drag) selects the road or zone under the pointer, or clears the selection."""
        self.selected = self.city.road_at(*cell) or self.city.zone_at(*cell)  # roads sit on top
        self.redraw()

    def _on_motion(self, event):
        drag = self._drag
        if drag is None:
            return
        if drag["mode"] == "pan":
            if not drag["moved"]:
                sx, sy = drag["start"]
                if abs(event.x - sx) <= CLICK_SLOP and abs(event.y - sy) <= CLICK_SLOP:
                    return  # still just a click
                drag["moved"] = True
            lx, ly = drag["last"]
            drag["last"] = (event.x, event.y)
            self.pan_by(event.x - lx, event.y - ly)
            return
        if drag["mode"] == "bulldoze":
            self._bulldoze(self.cell_at(event.x, event.y))
            return
        candidate = self._candidate(self.cell_at(event.x, event.y))
        if candidate is not None:
            rect, valid, label, _apply, _metadata = candidate
            self._draw_preview(rect, valid, label, (event.x, event.y))

    def _on_release(self, event):
        drag, self._drag = self._drag, None
        self.canvas.delete("preview")
        if drag is None or drag["mode"] == "bulldoze":
            return
        if drag["mode"] == "pan":
            if not drag["moved"]:
                self._click_select(drag["cell"])
            return
        candidate = self._candidate(self.cell_at(event.x, event.y), drag)
        if candidate is not None:
            rect, valid, _label, apply, metadata = candidate
            editing = drag["mode"] in ("move_zone", "resize_zone", "move_road", "road_end")
            unchanged = editing and rect == self.selected.rect
            if valid and not unchanged:
                if self.on_project is not None:
                    if self.on_project(drag["mode"], rect, apply, metadata):
                        self.on_change()
                elif apply():
                    self.on_change()
        self.redraw()

    def _candidate(self, cell, drag=None):
        """For the current drag ending at cell: (rect, fits?, label, apply function)."""
        drag = drag or self._drag
        city = self.city
        mode = drag["mode"]

        if mode == "new_zone":
            kind = self.tool
            rect = normalize_rect(drag["start"], cell)
            label = f"{ZONE_NAMES[kind]}  •  {units.acres(rect[2] * rect[3] * CELL_ACRES)}"
            return (rect, city.zone_fits(rect), label,
                    lambda: city.add_zone(kind, rect),
                    {"target_type": "zone", "zone_kind": kind})

        if mode == "move_zone":
            zone = self.selected
            x, y, w, h = drag["rect"]
            rect = (x + cell[0] - drag["grab"][0], y + cell[1] - drag["grab"][1], w, h)
            label = f"{ZONE_NAMES[zone.kind]}  •  {units.acres(zone.acres)}"
            return (rect, city.zone_fits(rect, ignore=zone), label,
                    lambda: city.resize_zone(zone, rect),
                    {"target_type": "zone", "target_id": zone.id,
                     "zone_kind": zone.kind, "old_geometry": zone.rect})

        if mode == "resize_zone":
            zone = self.selected
            x, y, w, h = drag["rect"]
            # The corner opposite the one being dragged stays put.
            opposite = {"nw": (x + w - 1, y + h - 1), "ne": (x, y + h - 1),
                        "sw": (x + w - 1, y), "se": (x, y)}[drag["corner"]]
            rect = normalize_rect(opposite, cell)
            label = f"{ZONE_NAMES[zone.kind]}  •  {units.acres(rect[2] * rect[3] * CELL_ACRES)}"
            return (rect, city.zone_fits(rect, ignore=zone), label,
                    lambda: city.resize_zone(zone, rect),
                    {"target_type": "zone", "target_id": zone.id,
                     "zone_kind": zone.kind, "old_geometry": zone.rect})

        if mode == "new_road":
            ends = straight_segment(drag["start"], cell)
            return self._road_candidate(ends, None, "New road")

        if mode == "move_road":
            road = self.selected
            dx, dy = cell[0] - drag["grab"][0], cell[1] - drag["grab"][1]
            x1, y1, x2, y2 = drag["ends"]
            return self._road_candidate((x1 + dx, y1 + dy, x2 + dx, y2 + dy), road, road.name)

        if mode == "road_end":
            road = self.selected
            fixed = (road.x2, road.y2) if drag["end"] == "start" else (road.x1, road.y1)
            ends = straight_segment(fixed, cell)
            return self._road_candidate(ends, road, road.name)
        return None

    def _road_candidate(self, ends, road, name):
        city = self.city
        x1, y1, x2, y2 = ends
        rect = (x1, y1, x2 - x1 + 1, y2 - y1 + 1)
        length_cells = (x2 - x1) + (y2 - y1) + 1
        label = f"{name}  •  {units.miles(length_cells * CELL_MILES)}"
        valid = city.road_fits(x1, y1, x2, y2, ignore=road)
        if road is None:
            apply = lambda: city.add_road(x1, y1, x2, y2)
        else:
            apply = lambda: city.set_road_ends(road, x1, y1, x2, y2)
        metadata = {"target_type": "road", "ends": (x1, y1, x2, y2)}
        if road is not None:
            metadata.update({"target_id": road.id, "old_geometry": (
                road.x1, road.y1, road.x2, road.y2)})
        return rect, valid, label, apply, metadata

    def _bulldoze(self, cell):
        target = self.city.road_at(*cell) or self.city.zone_at(*cell)
        if target is None:
            return
        if isinstance(target, Road):
            self.city.remove_road(target)
        else:
            self.city.remove_zone(target)
        if self.selected is target:
            self.selected = None
        self.on_change()
        self.redraw()

    def _on_delete_key(self, _event):
        if self.selected is None:
            return
        if isinstance(self.selected, Road):
            self.city.remove_road(self.selected)
        else:
            self.city.remove_zone(self.selected)
        self.selected = None
        self.on_change()
        self.redraw()

    def destroy(self):
        """Release the keyboard bindings when the game screen closes."""
        root = self.canvas.winfo_toplevel()
        for seq, funcid in self._key_bindings:
            root.unbind(seq, funcid)
        self._key_bindings = []
        self.toolbar.destroy()
        self.zoom_box.destroy()


def touchpad_deltas(delta):
    """Split a <TouchpadScroll> delta into (dx, dy) pixels.

    Tk 9 packs both into one number: dx in the high 16 bits and dy in the low
    16 bits (signed). Same as Tk's own tk::PreciseScrollDeltas.
    """
    dx = delta >> 16
    dy = delta & 0xFFFF
    if dy >= 0x8000:
        dy -= 0x10000
    return dx, dy
