"""The city map: a grid of cells holding zones and roads (spec.md: City Map).

Scale: each cell is 330 feet (1/16 mile) on a side, so one cell is 2.5 acres.
The map is 640 x 640 cells (40 miles x 40 miles).

- A zone is a rectangle of cells with one kind: residential, commercial,
  industrial, or park. Zones never overlap each other or a road.
- A road is a straight line of at least 2 cells (horizontal or vertical) with
  a street name. Roads may cross each other, but may not run along the same cells as
  another road or go through a zone.

Plain dataclasses, no tkinter, so it can be tested and saved to JSON.
"""

from dataclasses import dataclass, field

from game import units

CELL_FEET = 330                 # feet per cell side
FEET_PER_MILE = 5_280
SQUARE_FEET_PER_ACRE = 43_560
CELL_MILES = CELL_FEET / FEET_PER_MILE                    # 0.0625 miles
CELL_ACRES = CELL_FEET * CELL_FEET / SQUARE_FEET_PER_ACRE  # 2.5 acres
RESIDENTS_PER_CELL = 25
MAP_CELLS = 640                 # map is 640 x 640 cells (40 miles x 40 miles)
MIN_ROAD_CELLS = 2              # shortest road: 2 cells (660 feet)

ZONE_KINDS = ("residential", "commercial", "industrial", "park")
ZONE_INITIALS = {
    "residential": "R",
    "commercial": "C",
    "industrial": "I",
    "park": "P",
}
ZONE_NAMES = {
    "residential": "Residential",
    "commercial": "Commercial",
    "industrial": "Industrial",
    "park": "Park",
}


def ordinal(n):
    return units.ordinal(n)


def rects_overlap(a, b):
    """a and b are (x, y, w, h) in cells."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


@dataclass
class Zone:
    id: int
    kind: str
    x: int
    y: int
    w: int
    h: int
    water_served: bool = True
    sewer_served: bool = True
    power_served: bool = True
    under_construction: bool = False
    months_remaining: int = 0
    development_level: int = 1
    growth_months: int = 0
    neglect_months: int = 0

    @property
    def rect(self):
        return (self.x, self.y, self.w, self.h)

    @property
    def acres(self):
        return self.w * self.h * CELL_ACRES

    def contains(self, cx, cy):
        return self.x <= cx < self.x + self.w and self.y <= cy < self.y + self.h


@dataclass
class Road:
    """A straight road from (x1, y1) to (x2, y2), both cells included.

    Stored with x1 <= x2 and y1 <= y2. Horizontal when y1 == y2.
    """
    id: int
    name: str
    x1: int
    y1: int
    x2: int
    y2: int
    under_construction: bool = False
    months_remaining: int = 0

    @property
    def horizontal(self):
        return self.y1 == self.y2

    @property
    def length_cells(self):
        return (self.x2 - self.x1) + (self.y2 - self.y1) + 1

    @property
    def miles(self):
        return self.length_cells * CELL_MILES

    @property
    def rect(self):
        return (self.x1, self.y1, self.x2 - self.x1 + 1, self.y2 - self.y1 + 1)

    def contains(self, cx, cy):
        return self.x1 <= cx <= self.x2 and self.y1 <= cy <= self.y2


def straight_segment(start, end):
    """Snap a drag from start cell to end cell into a straight road.

    Goes along whichever direction moved more. Returns (x1, y1, x2, y2) with
    x1 <= x2 and y1 <= y2.
    """
    (sx, sy), (ex, ey) = start, end
    if abs(ex - sx) >= abs(ey - sy):
        return (min(sx, ex), sy, max(sx, ex), sy)
    return (sx, min(sy, ey), sx, max(sy, ey))


def normalize_rect(a, b):
    """Rectangle (x, y, w, h) covering cells a and b, both included."""
    (ax, ay), (bx, by) = a, b
    x, y = min(ax, bx), min(ay, by)
    return (x, y, abs(bx - ax) + 1, abs(by - ay) + 1)


@dataclass
class CityMap:
    width: int = MAP_CELLS
    height: int = MAP_CELLS
    zones: list = field(default_factory=list)
    roads: list = field(default_factory=list)
    next_id: int = 1
    streets_named: int = 0   # how many "Nth St" names have been used
    avenues_named: int = 0   # how many "Nth Ave" names have been used

    # Lookups -----------------------------------------------------------------
    def zone_at(self, cx, cy):
        for zone in reversed(self.zones):
            if zone.contains(cx, cy):
                return zone
        return None

    def road_at(self, cx, cy):
        for road in reversed(self.roads):
            if road.contains(cx, cy):
                return road
        return None

    def in_bounds(self, rect):
        x, y, w, h = rect
        return w >= 1 and h >= 1 and x >= 0 and y >= 0 and x + w <= self.width and y + h <= self.height

    @property
    def total_road_miles(self):
        return sum(road.miles for road in self.roads)

    @property
    def total_zoned_acres(self):
        return sum(zone.acres for zone in self.zones)

    @property
    def residential_capacity(self):
        """People supported by completed residential grid cells."""
        return RESIDENTS_PER_CELL * sum(
            zone.w * zone.h
            for zone in self.zones
            if zone.kind == "residential" and not zone.under_construction
        )

    # Placement rules -----------------------------------------------------------
    def zone_fits(self, rect, ignore=None):
        """True if a zone can cover rect: on the map, no other zone, no road."""
        if not self.in_bounds(rect):
            return False
        if any(z is not ignore and rects_overlap(rect, z.rect) for z in self.zones):
            return False
        return not any(rects_overlap(rect, r.rect) for r in self.roads)

    def road_fits(self, x1, y1, x2, y2, ignore=None):
        """True if a straight road fits: on the map, not through a zone, and not
        running along another road (crossing a road is fine)."""
        if x1 != x2 and y1 != y2:
            return False                      # not straight
        if (x2 - x1) + (y2 - y1) + 1 < MIN_ROAD_CELLS:
            return False                      # too short
        rect = (x1, y1, x2 - x1 + 1, y2 - y1 + 1)
        if not self.in_bounds(rect):
            return False
        if any(rects_overlap(rect, z.rect) for z in self.zones):
            return False
        horizontal = y1 == y2
        for road in self.roads:
            if road is ignore or not rects_overlap(rect, road.rect):
                continue
            # Sharing cells is only allowed where two roads cross at right angles.
            if road.horizontal == horizontal:
                return False
        return True

    # Zones -------------------------------------------------------------------
    def _new_id(self):
        new_id = self.next_id
        self.next_id += 1
        return new_id

    def add_zone(self, kind, rect):
        """Add a zone; returns it, or None if it does not fit."""
        if kind not in ZONE_KINDS or not self.zone_fits(rect):
            return None
        zone = Zone(self._new_id(), kind, *rect)
        self.zones.append(zone)
        return zone

    def move_zone(self, zone, x, y):
        return self.resize_zone(zone, (x, y, zone.w, zone.h))

    def resize_zone(self, zone, rect):
        """Move and/or resize a zone; returns False (and changes nothing) if it does not fit."""
        if not self.zone_fits(rect, ignore=zone):
            return False
        zone.x, zone.y, zone.w, zone.h = rect
        return True

    def remove_zone(self, zone):
        self.zones.remove(zone)

    # Roads -------------------------------------------------------------------
    def next_road_name(self, horizontal):
        if horizontal:
            self.streets_named += 1
            return f"{ordinal(self.streets_named)} St"
        self.avenues_named += 1
        return f"{ordinal(self.avenues_named)} Ave"

    def add_road(self, x1, y1, x2, y2, name=None):
        """Add a straight road; returns it, or None if it does not fit."""
        x1, x2 = sorted((x1, x2))
        y1, y2 = sorted((y1, y2))
        if not self.road_fits(x1, y1, x2, y2):
            return None
        name = name or self.next_road_name(horizontal=(y1 == y2))
        road = Road(self._new_id(), name, x1, y1, x2, y2)
        self.roads.append(road)
        return road

    def set_road_ends(self, road, x1, y1, x2, y2):
        """Move, shorten, or lengthen a road; returns False if it does not fit."""
        x1, x2 = sorted((x1, x2))
        y1, y2 = sorted((y1, y2))
        if not self.road_fits(x1, y1, x2, y2, ignore=road):
            return False
        road.x1, road.y1, road.x2, road.y2 = x1, y1, x2, y2
        return True

    def move_road(self, road, dx, dy):
        return self.set_road_ends(road, road.x1 + dx, road.y1 + dy, road.x2 + dx, road.y2 + dy)

    def remove_road(self, road):
        self.roads.remove(road)


# The starter town is laid out around cell (32, 32), then shifted so it sits
# in the middle of the map.
STARTER_OFFSET = MAP_CELLS // 2 - 32


def starter_map():
    """A small town to start from, in the middle of the map: two crossing
    roads and a few zones."""
    city = CityMap()
    o = STARTER_OFFSET
    city.add_road(20 + o, 32 + o, 44 + o, 32 + o, name="Main St")
    city.add_road(32 + o, 24 + o, 32 + o, 40 + o, name="Center Ave")
    city.add_zone("residential", (25 + o, 28 + o, 6, 4))
    city.add_zone("residential", (33 + o, 28 + o, 6, 4))
    city.add_zone("commercial", (27 + o, 33 + o, 4, 3))
    city.add_zone("park", (33 + o, 33 + o, 3, 3))
    city.add_zone("industrial", (40 + o, 33 + o, 4, 4))
    return city


def tutorial_map():
    """The starting town for the new-city tutorial: Main St with the commercial,
    park, and industrial zones of the starter town, but no homes and no second
    road. The player builds those in the tutorial."""
    city = CityMap()
    o = STARTER_OFFSET
    city.add_road(20 + o, 32 + o, 44 + o, 32 + o, name="Main St")
    city.add_zone("commercial", (27 + o, 33 + o, 4, 3))
    city.add_zone("park", (33 + o, 33 + o, 3, 3))
    city.add_zone("industrial", (40 + o, 33 + o, 4, 4))
    return city
