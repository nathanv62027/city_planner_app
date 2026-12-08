"""Infrastructure and construction options for the city simulation."""

from dataclasses import dataclass
from math import ceil

from game.citymap import ZONE_NAMES
LIFETIME_MONTHS = {
    "asphalt_road": 15 * 12,
    "concrete_road": 30 * 12,
    "bridge": 50 * 12,
    "water_main_cast_iron": 50 * 12,
    "water_main_pvc": 75 * 12,
    "sewer_pipe": 50 * 12,
    "streetlight": 20 * 12,
    "zone": 50 * 12,
}

ROAD_COST_PER_MILE = {
    "asphalt": 3_000_000,
    "concrete": 5_000_000,
}

ZONE_COST_PER_ACRE = {
    "residential": 40_000,
    "commercial": 60_000,
    "industrial": 50_000,
    "park": 25_000,
}
RESIDENTIAL_SHRINK_COST_PER_CELL = 25_000


@dataclass(frozen=True)
class ProjectOption:
    key: str
    label: str
    cost: float
    asset_value: float
    months: int
    lifetime_months: int
    asset_kind: str
    staff_required: int = 0


def _cost(rate, quantity):
    return round(rate * quantity)


def road_options(miles, staff):
    options = [
        ProjectOption(
            "asphalt", "Two-lane asphalt road", _cost(ROAD_COST_PER_MILE["asphalt"], miles),
            _cost(ROAD_COST_PER_MILE["asphalt"], miles), 2 + ceil(6 * miles),
            LIFETIME_MONTHS["asphalt_road"], "asphalt_road",
        )
    ]
    if staff >= 2:
        value = _cost(ROAD_COST_PER_MILE["concrete"], miles)
        options.append(ProjectOption(
            "concrete", "Two-lane concrete road", value, value, 3 + ceil(8 * miles),
            LIFETIME_MONTHS["concrete_road"], "concrete_road", staff_required=2,
        ))
    return options


def zone_option(kind, acres):
    rate = ZONE_COST_PER_ACRE[kind]
    duration = {
        "residential": 4 + ceil(acres / 7),
        "commercial": 6 + ceil(acres / 5),
        "industrial": 6 + ceil(acres / 6),
        "park": 3 + ceil(acres / 10),
    }[kind]
    value = _cost(rate, acres)
    return ProjectOption(
        f"zone_{kind}", f"{ZONE_NAMES[kind]} zone", value, value, duration,
        LIFETIME_MONTHS["zone"], f"zone_{kind}",
    )


def residential_shrink_cost(cells):
    return _cost(RESIDENTIAL_SHRINK_COST_PER_CELL, cells)


def initial_zone_assets(zone):
    """Split a finished zone's upkeep across its utility and streetlight assets."""
    total = zone_option(zone.kind, zone.acres).asset_value
    return zone_assets_for_value(zone.kind, total)


def zone_assets_for_value(kind, total):
    if kind == "park":
        return [("streetlight", total, LIFETIME_MONTHS["streetlight"])]
    return [
        ("water_main_cast_iron", _cost(total * 0.35, 1), LIFETIME_MONTHS["water_main_cast_iron"]),
        ("sewer_pipe", _cost(total * 0.35, 1), LIFETIME_MONTHS["sewer_pipe"]),
        ("streetlight", total - _cost(total * 0.70, 1), LIFETIME_MONTHS["streetlight"]),
    ]


def repair_options(asset, size, staff):
    """Return available repair choices for an infrastructure asset.

    size is road length in miles for roads, or affected zone size in acres
    for zone services.
    """
    if asset.kind in ("asphalt_road", "concrete_road"):
        asphalt_value = _cost(ROAD_COST_PER_MILE["asphalt"], size)
        options = [ProjectOption(
            "asphalt_overlay", "Asphalt resurfacing", _cost(900_000, size), asphalt_value,
            max(1, 1 + ceil(4 * size)), LIFETIME_MONTHS["asphalt_road"], "asphalt_road",
        )]
        if staff >= 2:
            value = _cost(ROAD_COST_PER_MILE["concrete"], size)
            options.append(ProjectOption(
                "concrete_rebuild", "Concrete road replacement", value, value,
                3 + ceil(8 * size), LIFETIME_MONTHS["concrete_road"], "concrete_road",
                staff_required=2,
            ))
        return options

    if asset.kind.startswith("water_main"):
        cast_value = max(1, _cost(asset.build_cost, 1))
        options = [ProjectOption(
            "cast_iron_main", "Cast-iron water main", _cost(cast_value * 0.6, 1), cast_value,
            2 + ceil(size / 10), LIFETIME_MONTHS["water_main_cast_iron"],
            "water_main_cast_iron",
        )]
        if staff >= 1:
            pvc_value = _cost(cast_value * 1.25, 1)
            options.append(ProjectOption(
                "pvc_main", "PVC water main", pvc_value, pvc_value, 3 + ceil(size / 10),
                LIFETIME_MONTHS["water_main_pvc"], "water_main_pvc", staff_required=1,
            ))
        return options

    if asset.kind == "sewer_pipe":
        value = _cost(asset.build_cost, 1)
        return [ProjectOption(
            "sewer_replacement", "Sewer pipe replacement", _cost(value * 0.75, 1), value,
            2 + ceil(size / 10), LIFETIME_MONTHS["sewer_pipe"], "sewer_pipe",
        )]

    value = _cost(asset.build_cost, 1)
    return [ProjectOption(
        "streetlight_replacement", "Streetlight replacement", _cost(value * 0.75, 1), value,
        1 + ceil(size / 20), LIFETIME_MONTHS["streetlight"], "streetlight",
    )]


def asset_label(kind):
    labels = {
        "asphalt_road": "Asphalt road",
        "concrete_road": "Concrete road",
        "bridge": "Bridge",
        "water_main_cast_iron": "Cast-iron water main",
        "water_main_pvc": "PVC water main",
        "sewer_pipe": "Sewer pipe",
        "streetlight": "Streetlights",
    }
    if kind.startswith("zone_"):
        return f"{ZONE_NAMES[kind[5:]]} zone services"
    return labels.get(kind, kind.replace("_", " ").capitalize())


