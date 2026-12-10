"""Isometric, read-only view of the city map (spec.md: MAP VIEWS)."""

import math
import tkinter as tk

from game import units
from game.citymap import ZONE_NAMES, Road, Zone
from ui import theme
from ui.map_2d import (
    COMPASS_RADIUS, DEFAULT_SCALE, KEY_PAN_STEP, MARGIN, MAX_SCALE, MIN_SCALE,
    CONSTRUCTION_DASH, TOUCHPAD_ZOOM_RATE, ZOOM_STEP, added_rectangles,
    construction_status, touchpad_deltas,
)
from ui.widgets import FlatButton

STORIES_BY_LEVEL = {1: 1, 2: 4, 3: 10, 4: 20}
BUILDINGS_BY_LEVEL = {1: 2, 2: 4, 3: 6, 4: 9}
RESIDENTS_PER_HOME = 50
GRID_SPACING = 16
CLICK_SLOP = 4


def iso_cell_to_screen(cx, cy, width, height, scale, center_x, center_y):
    """Project map coordinates to screen coordinates around a shared map center."""
    dx, dy = cx - center_x, cy - center_y
    return width / 2 + (dx - dy) * scale / 2, height / 2 + (dx + dy) * scale / 4


def iso_screen_to_cell(px, py, width, height, scale, center_x, center_y):
    """Invert the isometric projection."""
    dx = (px - width / 2) / scale
    dy = (py - height / 2) / scale
    return center_x + dx + 2 * dy, center_y - dx + 2 * dy


def zone_draw_order(zones):
    """Sort zones from the far side of the map toward the viewer."""
    return sorted(
        zones,
        key=lambda zone: (
            zone.x + zone.y + (zone.w + zone.h) / 2,
            zone.id,
        ),
    )


def residential_building_counts(zones, population):
    """Allocate one residential building per 50 people across completed zones."""
    residential_zones = [
        zone for zone in zones
        if zone.kind == "residential" and not zone.under_construction
    ]
    total_buildings = max(0, population) // RESIDENTS_PER_HOME
    total_area = sum(zone.w * zone.h for zone in residential_zones)
    if not total_buildings or not total_area:
        return {zone.id: 0 for zone in residential_zones}

    counts = {}
    remainders = []
    for zone in residential_zones:
        count, remainder = divmod(
            total_buildings * zone.w * zone.h, total_area)
        counts[zone.id] = count
        remainders.append((remainder, zone.id))

    unassigned = total_buildings - sum(counts.values())
    for _remainder, zone_id in sorted(
            remainders, key=lambda item: (-item[0], item[1]))[:unassigned]:
        counts[zone_id] += 1
    return counts


def building_layout(zone, building_count=None):
    """Return a building count and aspect-preserving placement grid."""
    if building_count is None:
        level = max(1, min(zone.development_level, 4))
        count = min(zone.w * zone.h, BUILDINGS_BY_LEVEL[level])
        if zone.kind == "commercial" and level == 1:
            count = min(count, 2)
    else:
        count = max(0, building_count)

    columns = max(1, math.ceil(math.sqrt(count * zone.w / zone.h)))
    rows = math.ceil(count / columns)
    return count, columns, rows


def building_positions(zone, building_count=None):
    """Return deterministic building centers inside a zone."""
    count, columns, rows = building_layout(zone, building_count)
    positions = []
    for row in range(rows):
        for column in range(columns):
            if len(positions) == count:
                return positions
            positions.append((
                zone.x + (column + 0.5) * zone.w / columns,
                zone.y + (row + 0.5) * zone.h / rows,
            ))
    return positions


def building_stories(zone, index):
    if zone.kind == "residential":
        return 1 + (zone.id + index) % 2
    level = max(1, min(zone.development_level, 4))
    return STORIES_BY_LEVEL[level]


class MapViewIso:
    """A read-only isometric map that shares the 2D map's camera state."""

    def __init__(self, canvas, city_map, on_need_select=None, camera=None,
                 population=0, projects_provider=None):
        self.canvas = canvas
        self.city = city_map
        self.population = max(0, population)
        self.projects_provider = projects_provider or (lambda: ())
        self.on_need_select = on_need_select or (lambda _need: None)
        self.needs = []
        self.scale = camera["scale"] if camera is not None else DEFAULT_SCALE
        if camera is None:
            self.center_x = city_map.width / 2
            self.center_y = city_map.height / 2
        else:
            self.center_x, self.center_y = camera["center"]
        self.top_right_inset = 0
        self.selected = None
        self._selected_need_id = None
        self._drag_origin = None
        self._drag_last = None
        self._drag_moved = False

        canvas.configure(bg=theme.COLORS["void"], cursor="arrow")
        self._build_zoom_buttons()
        canvas.bind("<Configure>", lambda _event: self.redraw())
        canvas.bind("<ButtonPress-1>", self._on_press)
        canvas.bind("<B1-Motion>", self._on_motion)
        canvas.bind("<ButtonRelease-1>", self._on_release)
        for button in ("2", "3"):
            canvas.bind(f"<ButtonPress-{button}>", self._on_pan_start)
            canvas.bind(f"<B{button}-Motion>", self._on_pan_move)
        canvas.bind("<MouseWheel>", self._on_wheel)
        canvas.bind("<Button-4>", lambda event: self.zoom_at(event.x, event.y, ZOOM_STEP))
        canvas.bind("<Button-5>", lambda event: self.zoom_at(event.x, event.y, 1 / ZOOM_STEP))
        try:
            canvas.bind("<TouchpadScroll>", self._on_touchpad)
        except tk.TclError:
            pass

        root = canvas.winfo_toplevel()
        keys = {}
        for sequence in ("<plus>", "<equal>", "<KP_Add>"):
            keys[sequence] = lambda _event: self.zoom_center(ZOOM_STEP)
        for sequence in ("<minus>", "<KP_Subtract>"):
            keys[sequence] = lambda _event: self.zoom_center(1 / ZOOM_STEP)
        for sequence, (dx, dy) in {
            "<Left>": (KEY_PAN_STEP, 0),
            "<Right>": (-KEY_PAN_STEP, 0),
            "<Up>": (0, KEY_PAN_STEP),
            "<Down>": (0, -KEY_PAN_STEP),
        }.items():
            keys[sequence] = lambda _event, dx=dx, dy=dy: self.pan_by(dx, dy)
        self._key_bindings = [
            (sequence, root.bind(sequence, callback, add="+"))
            for sequence, callback in keys.items()
        ]
        self.redraw()

    def _build_zoom_buttons(self):
        c = theme.COLORS
        box = tk.Frame(
            self.canvas, bg=c["panel"], highlightthickness=1,
            highlightbackground=c["border"], padx=4, pady=4,
        )
        self.zoom_in_button = FlatButton(
            box, "+", primary=False, size=15,
            command=lambda: self.zoom_center(ZOOM_STEP),
        )
        self.zoom_out_button = FlatButton(
            box, "−", primary=False, size=15,
            command=lambda: self.zoom_center(1 / ZOOM_STEP),
        )
        for button in (self.zoom_in_button, self.zoom_out_button):
            button.configure(padx=10, pady=2)
            button.pack(fill="x", pady=2)
        box.place(relx=1.0, rely=1.0, x=-MARGIN, y=-MARGIN, anchor="se")
        self.zoom_box = box

    def _canvas_size(self):
        return max(self.canvas.winfo_width(), 1), max(self.canvas.winfo_height(), 1)

    def cell_to_screen(self, cx, cy):
        width, height = self._canvas_size()
        return iso_cell_to_screen(
            cx, cy, width, height, self.scale, self.center_x, self.center_y)

    def screen_to_cell(self, px, py):
        width, height = self._canvas_size()
        return iso_screen_to_cell(
            px, py, width, height, self.scale, self.center_x, self.center_y)

    def get_camera_state(self):
        return {"scale": self.scale, "center": (self.center_x, self.center_y)}

    def center_on(self, cx, cy):
        self.center_x, self.center_y = cx, cy

    def _clamp_camera(self):
        self.center_x = min(max(self.center_x, 0), self.city.width)
        self.center_y = min(max(self.center_y, 0), self.city.height)

    def set_top_right_inset(self, pixels):
        self.top_right_inset = pixels
        self.redraw()

    def set_needs(self, needs):
        self.needs = list(needs)
        self.redraw()

    def set_population(self, population, redraw=True):
        population = max(0, population)
        if population == self.population:
            return
        self.population = population
        if redraw:
            self.redraw()

    def focus_need(self, need):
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

    def zoom_at(self, px, py, factor):
        new_scale = max(MIN_SCALE, min(MAX_SCALE, self.scale * factor))
        if new_scale == self.scale:
            return
        world_x, world_y = self.screen_to_cell(px, py)
        self.scale = new_scale
        width, height = self._canvas_size()
        dx = (px - width / 2) / self.scale
        dy = (py - height / 2) / self.scale
        self.center_x = world_x - dx - 2 * dy
        self.center_y = world_y + dx - 2 * dy
        self._clamp_camera()
        self.redraw()

    def zoom_center(self, factor):
        width, height = self._canvas_size()
        self.zoom_at(width / 2, height / 2, factor)

    def pan_by(self, dx, dy):
        self.center_x -= dx / self.scale + 2 * dy / self.scale
        self.center_y += dx / self.scale - 2 * dy / self.scale
        self._clamp_camera()
        self.redraw()

    def redraw(self):
        canvas, c = self.canvas, theme.COLORS
        canvas.delete("map")
        corners = [
            self.cell_to_screen(0, 0),
            self.cell_to_screen(self.city.width, 0),
            self.cell_to_screen(self.city.width, self.city.height),
            self.cell_to_screen(0, self.city.height),
        ]
        canvas.create_polygon(
            *[coordinate for point in corners for coordinate in point],
            fill=c["land"], outline=c["border"], tags=("map", "map_edge"),
        )
        self._draw_grid()

        for road in self.city.roads:
            self._draw_road(road)

        ordered_zones = zone_draw_order(self.city.zones)
        for zone in ordered_zones:
            self._draw_zone_ground(zone)

        residential_counts = residential_building_counts(
            ordered_zones, self.population)
        buildings = []
        for zone in ordered_zones:
            if zone.under_construction:
                continue
            count = (
                residential_counts.get(zone.id, 0)
                if zone.kind == "residential"
                else building_layout(zone)[0]
            )
            buildings.extend(
                (x + y, zone.id, zone, x, y, count, index)
                for index, (x, y) in enumerate(building_positions(zone, count))
            )
        for _depth, _zone_id, zone, x, y, count, index in sorted(
                buildings,
                key=lambda item: (item[0], item[1], item[3], item[4])):
            self._draw_building(zone, x, y, count, index)

        if self.selected is not None:
            self._draw_selection()
        self._draw_hud()

    def _draw_grid(self):
        c = theme.COLORS
        for cell_x in range(0, self.city.width + 1, GRID_SPACING):
            start = self.cell_to_screen(cell_x, 0)
            end = self.cell_to_screen(cell_x, self.city.height)
            self.canvas.create_line(*start, *end, fill=c["grid"], tags="map")
        for cell_y in range(0, self.city.height + 1, GRID_SPACING):
            start = self.cell_to_screen(0, cell_y)
            end = self.cell_to_screen(self.city.width, cell_y)
            self.canvas.create_line(*start, *end, fill=c["grid"], tags="map")

    def _zone_corners(self, zone):
        return [
            self.cell_to_screen(zone.x, zone.y),
            self.cell_to_screen(zone.x + zone.w, zone.y),
            self.cell_to_screen(zone.x + zone.w, zone.y + zone.h),
            self.cell_to_screen(zone.x, zone.y + zone.h),
        ]

    def _draw_zone_ground(self, zone):
        c = theme.COLORS
        points = self._zone_corners(zone)
        color = c[zone.kind]
        extension = self._zone_extension_project(zone)
        building = zone.under_construction and extension is None
        # Under construction: a faint fill and a dashed outline, no buildings or
        # label (the months left show in the info card when selected).
        fill = (
            theme.blend(color, c["land"], 0.85) if building
            else theme.blend(color, c["land"], 0.35)
        )
        self.canvas.create_polygon(
            *[coordinate for point in points for coordinate in point],
            fill=fill, outline=color, width=2, dash=CONSTRUCTION_DASH if building else (),
            tags=("map", f"zone:{zone.id}", "zone_ground")
            + (("under_construction",) if building else ()),
        )
        if extension is not None:
            self._draw_zone_extension(zone, extension)

    def _zone_extension_project(self, zone):
        return next((
            project for project in self.projects_provider()
            if project.target_type == "zone" and project.target_id == zone.id
            and project.is_extension and project.geometry is not None
        ), None)

    def _rect_points(self, rect):
        """Screen points of a grid rectangle (x, y, w, h), flattened for a polygon."""
        x, y, width, height = rect
        corners = (
            self.cell_to_screen(x, y),
            self.cell_to_screen(x + width, y),
            self.cell_to_screen(x + width, y + height),
            self.cell_to_screen(x, y + height),
        )
        return [coordinate for point in corners for coordinate in point]

    def _draw_zone_extension(self, zone, project):
        """The planned added area: a dashed outline in the zone's color, no fill."""
        color = theme.COLORS[zone.kind]
        for rect in added_rectangles(zone.rect, project.geometry):
            self.canvas.create_polygon(
                *self._rect_points(rect), fill="", outline=color,
                dash=CONSTRUCTION_DASH, width=2,
                tags=("map", f"zone:{zone.id}", f"planned_extension_{zone.id}"),
            )

    def _draw_building(self, zone, x, y, building_count, index):
        c = theme.COLORS
        if zone.kind == "park":
            self._draw_tree(zone, x, y)
            return
        stories = building_stories(zone, index)
        _count, columns, rows = building_layout(zone, building_count)
        cell_width = zone.w / columns
        cell_height = zone.h / rows
        half_x = min(0.35, cell_width * 0.32)
        half_y = min(0.35, cell_height * 0.32)
        base = [
            self.cell_to_screen(x - half_x, y - half_y),
            self.cell_to_screen(x + half_x, y - half_y),
            self.cell_to_screen(x + half_x, y + half_y),
            self.cell_to_screen(x - half_x, y + half_y),
        ]
        height = stories * self.scale * 0.12
        top = [(px, py - height) for px, py in base]
        color = c[zone.kind]
        left_face = [top[2], top[3], base[3], base[2]]
        right_face = [top[1], top[2], base[2], base[1]]
        self.canvas.create_polygon(
            *[coordinate for point in left_face for coordinate in point],
            fill=theme.blend(color, "#000000", 0.48), outline=c["border"],
            tags=("map", f"zone:{zone.id}", "building"),
        )
        self.canvas.create_polygon(
            *[coordinate for point in right_face for coordinate in point],
            fill=theme.blend(color, "#000000", 0.3), outline=c["border"],
            tags=("map", f"zone:{zone.id}", "building"),
        )
        self.canvas.create_polygon(
            *[coordinate for point in top for coordinate in point],
            fill=color, outline=c["border"],
            tags=("map", f"zone:{zone.id}", "building"),
        )

    def _draw_tree(self, zone, x, y):
        """A simple park tree: a short trunk under a round canopy."""
        c = theme.COLORS
        base_x, base_y = self.cell_to_screen(x, y)
        radius = max(2.0, self.scale * 0.22)
        trunk = radius * 1.1
        self.canvas.create_line(
            base_x, base_y, base_x, base_y - trunk, fill=theme.blend("#8b6b4a", c["land"], 0.2),
            width=max(1, radius * 0.35), tags=("map", f"zone:{zone.id}", "building", "tree"),
        )
        canopy = theme.blend(c["park"], "#ffffff", 0.18)
        self.canvas.create_oval(
            base_x - radius, base_y - trunk - radius * 1.6,
            base_x + radius, base_y - trunk + radius * 0.4,
            fill=canopy, outline=theme.blend(canopy, "#000000", 0.35),
            tags=("map", f"zone:{zone.id}", "building", "tree"),
        )

    def _draw_road(self, road):
        """Roads fill their whole cells (like the 2D view), so crossings and
        roads that meet end to end join with no gaps."""
        c = theme.COLORS
        color = c["road"]
        if any(need.target_type == "road" and need.target_id == road.id for need in self.needs):
            color = c["bad"]
        if road.under_construction:
            self.canvas.create_polygon(
                *self._rect_points(road.rect), fill=theme.blend(color, c["land"], 0.8),
                outline=color, width=2, dash=CONSTRUCTION_DASH,
                tags=("map", f"road:{road.id}", "road_surface", "under_construction"),
            )
            return
        self.canvas.create_polygon(
            *self._rect_points(road.rect), fill=color, outline=color, width=1,
            tags=("map", f"road:{road.id}", "road_surface"),
        )

    def _draw_selection(self):
        c = theme.COLORS
        if isinstance(self.selected, Zone):
            corners = self._zone_corners(self.selected)
            self.canvas.create_polygon(
                *[coordinate for point in corners for coordinate in point],
                fill="", outline=c["accent"], width=3, tags=("map", "selection"),
            )
            level = max(1, min(self.selected.development_level, 4))
            story_label = (
                "1-2 stories" if self.selected.kind == "residential"
                else f"{STORIES_BY_LEVEL[level]} stories"
            )
            label = (
                f"{ZONE_NAMES[self.selected.kind]} · {units.acres(self.selected.acres)}\n"
                f"{units.development_level(level)} · {story_label}"
            )
            status = construction_status(self.selected, self.projects_provider())
            if self.selected.kind == "park" or (
                    self.selected.under_construction and not status.startswith("Expanding")):
                label = f"{ZONE_NAMES[self.selected.kind]} · {units.acres(self.selected.acres)}"
            if status:
                label += f"\n{status}"
            anchor = self.cell_to_screen(
                self.selected.x + self.selected.w / 2,
                self.selected.y + self.selected.h / 2,
            )
            anchor = (anchor[0], anchor[1] - STORIES_BY_LEVEL[level] * self.scale * 0.12 - 12)
        else:
            self.canvas.create_polygon(
                *self._rect_points(self.selected.rect), fill="", outline=c["accent"],
                width=3, tags=("map", "selection"),
            )
            label = f"{self.selected.name} · {units.miles(self.selected.miles)}"
            status = construction_status(self.selected, self.projects_provider())
            if status:
                label += f"\n{status}"
            anchor = self.cell_to_screen(
                (self.selected.x1 + self.selected.x2 + 1) / 2,
                (self.selected.y1 + self.selected.y2 + 1) / 2,
            )
        self._draw_info_card(label, anchor)

    def _draw_info_card(self, label, anchor):
        c, canvas = theme.COLORS, self.canvas
        width, height = self._canvas_size()
        text = canvas.create_text(
            0, 0, text=label, fill=c["text"], font=theme.font(10, "bold"),
            justify="center", tags=("map", "iso_info_card"),
        )
        bounds = canvas.bbox(text)
        if bounds is None:
            return
        card_width = bounds[2] - bounds[0] + 20
        card_height = bounds[3] - bounds[1] + 12
        x = min(max(anchor[0], card_width / 2 + 8), width - card_width / 2 - 8)
        y = min(max(anchor[1] - card_height / 2, card_height / 2 + 8),
                height - card_height / 2 - 8)
        box = canvas.create_rectangle(
            x - card_width / 2, y - card_height / 2,
            x + card_width / 2, y + card_height / 2,
            fill=c["panel"], outline=c["border"], tags=("map", "iso_info_card"),
        )
        canvas.coords(text, x, y)
        canvas.tag_raise(box)
        canvas.tag_raise(text)

    def _draw_hud(self):
        canvas, c = self.canvas, theme.COLORS
        width, _height = self._canvas_size()
        radius = COMPASS_RADIUS
        cx, cy = width - MARGIN - radius, MARGIN + radius + self.top_right_inset
        canvas.create_oval(
            cx - radius, cy - radius, cx + radius, cy + radius,
            fill=c["panel"], outline=c["border"], tags="map",
        )
        canvas.create_polygon(
            cx, cy - radius + 5, cx - 5, cy + 2, cx + 5, cy + 2,
            fill=c["bad"], outline="", tags="map",
        )
        canvas.create_polygon(
            cx, cy + radius - 5, cx - 5, cy + 2, cx + 5, cy + 2,
            fill=c["text_muted"], outline="", tags="map",
        )
        canvas.create_text(
            cx, cy + radius + 9, text="N", fill=c["text"],
            font=theme.font(10, "bold"), tags="map",
        )
        totals = (
            f"Roads: {units.miles(self.city.total_road_miles)}   ·   "
            f"Zoned land: {units.acres(self.city.total_zoned_acres)}"
        )
        canvas.create_text(
            width / 2, MARGIN + 8, text=totals, fill=c["text_muted"],
            font=theme.font(11), tags="map",
        )
        self._draw_need_pins()

    def _draw_need_pins(self):
        c = theme.COLORS
        for need in self.needs:
            x, y = self.cell_to_screen(need.x + 0.5, need.y + 0.5)
            selected = need.infrastructure_id == self._selected_need_id
            canvas_radius = 8
            self.canvas.create_oval(
                x - canvas_radius, y - canvas_radius,
                x + canvas_radius, y + canvas_radius,
                fill=c["accent"] if selected else c["bad"],
                outline="#ffffff", width=1, tags=("map", "need_pin"),
            )
            self.canvas.create_text(
                x, y, text="!", fill="#ffffff", font=theme.font(10, "bold"),
                tags=("map", "need_pin"),
            )

    def _hit_test(self, x, y):
        for item in reversed(self.canvas.find_overlapping(x, y, x, y)):
            for tag in self.canvas.gettags(item):
                if tag.startswith("zone:"):
                    zone_id = int(tag.split(":", 1)[1])
                    return next((zone for zone in self.city.zones if zone.id == zone_id), None)
                if tag.startswith("road:"):
                    road_id = int(tag.split(":", 1)[1])
                    return next((road for road in self.city.roads if road.id == road_id), None)
        return None

    def _on_press(self, event):
        for need in self.needs:
            px, py = self.cell_to_screen(need.x + 0.5, need.y + 0.5)
            if math.hypot(event.x - px, event.y - py) <= 10:
                self.focus_need(need)
                return
        self._selected_need_id = None
        self.selected = self._hit_test(event.x, event.y)
        self._drag_origin = (event.x, event.y)
        self._drag_last = (event.x, event.y)
        self._drag_moved = False
        self.redraw()

    def _on_motion(self, event):
        if self._drag_last is None or self._drag_origin is None:
            return
        last_x, last_y = self._drag_last
        if not self._drag_moved:
            origin_x, origin_y = self._drag_origin
            if math.hypot(event.x - origin_x, event.y - origin_y) > CLICK_SLOP:
                self._drag_moved = True
                self.pan_by(event.x - origin_x, event.y - origin_y)
        else:
            self.pan_by(event.x - last_x, event.y - last_y)
        self._drag_last = (event.x, event.y)

    def _on_release(self, _event):
        self._drag_origin = None
        self._drag_last = None

    def _on_pan_start(self, event):
        self._drag_origin = (event.x, event.y)
        self._drag_last = (event.x, event.y)
        self._drag_moved = True

    def _on_pan_move(self, event):
        if self._drag_last is None:
            self._on_pan_start(event)
            return
        last_x, last_y = self._drag_last
        self.pan_by(event.x - last_x, event.y - last_y)
        self._drag_last = (event.x, event.y)

    def _on_wheel(self, event):
        if event.delta:
            self.zoom_at(
                event.x, event.y,
                ZOOM_STEP if event.delta > 0 else 1 / ZOOM_STEP,
            )

    def _on_touchpad(self, event):
        _dx, dy = touchpad_deltas(event.delta)
        if dy:
            dy = max(-50, min(50, dy))
            self.zoom_at(event.x, event.y, math.exp(dy * TOUCHPAD_ZOOM_RATE))

    def destroy(self):
        root = self.canvas.winfo_toplevel()
        for sequence, function_id in self._key_bindings:
            root.unbind(sequence, function_id)
        self._key_bindings = []
        self.zoom_box.destroy()
