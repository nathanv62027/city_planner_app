"""City tiers and per-zone development (spec.md: CITY GROWTH VISUALS)."""

GROWTH_INTERVAL_MONTHS = 6

# (tier name, lowest population in people), smallest first
TIERS = [
    ("Village", 0),
    ("Town", 2_500),
    ("City", 25_000),
    ("Metropolis", 250_001),  # "over 250,000 people"
]

TIER_DEVELOPMENT_LEVELS = {
    "Village": 1,
    "Town": 2,
    "City": 3,
    "Metropolis": 4,
}


def city_tier(population):
    """Village under 2,500 people; Town 2,500-25,000; City 25,000-250,000; Metropolis over 250,000."""
    name = TIERS[0][0]
    for tier_name, minimum in TIERS:
        if population >= minimum:
            name = tier_name
    return name


def maximum_development_level(population):
    """Return the highest zone level allowed by the city's population tier."""
    return TIER_DEVELOPMENT_LEVELS[city_tier(population)]


def _adjacent_roads(zone, roads):
    """Completed roads touching one of the zone's four edges."""
    adjacent = []
    for road in roads:
        if road.under_construction:
            continue
        if road.horizontal:
            touches_edge = (
                road.y1 in (zone.y - 1, zone.y + zone.h)
                and road.x1 < zone.x + zone.w
                and road.x2 >= zone.x
            )
        else:
            touches_edge = (
                road.x1 in (zone.x - 1, zone.x + zone.w)
                and road.y1 < zone.y + zone.h
                and road.y2 >= zone.y
            )
        if touches_edge:
            adjacent.append(road)
    return adjacent


def zone_is_well_served(state, zone):
    """A zone needs road access, all utilities, and repaired nearby assets."""
    if zone.under_construction:
        return False
    if not (zone.water_served and zone.power_served and zone.sewer_served):
        return False

    adjacent_roads = _adjacent_roads(zone, state.city_map.roads)
    if not adjacent_roads:
        return False

    adjacent_road_ids = {road.id for road in adjacent_roads}
    for asset in state.infrastructure:
        supports_zone = asset.target_type == "zone" and asset.target_id == zone.id
        supports_adjacent_road = (
            asset.target_type == "road" and asset.target_id in adjacent_road_ids
        )
        if (supports_zone or supports_adjacent_road) and asset.in_disrepair:
            return False
    return True


def advance_growth(state):
    """Advance or decline zone development by one monthly simulation step."""
    maximum_level = maximum_development_level(state.population)
    for zone in state.city_map.zones:
        if zone.under_construction:
            zone.growth_months = 0
            zone.neglect_months = 0
            continue

        zone.development_level = min(zone.development_level, maximum_level)
        if not zone_is_well_served(state, zone):
            zone.growth_months = 0
            zone.neglect_months += 1
            if zone.neglect_months >= GROWTH_INTERVAL_MONTHS:
                zone.development_level = max(1, zone.development_level - 1)
                zone.neglect_months = 0
            continue

        zone.neglect_months = 0
        if zone.development_level < maximum_level:
            zone.growth_months += 1
            if zone.growth_months >= GROWTH_INTERVAL_MONTHS:
                zone.development_level += 1
                zone.growth_months = 0
        else:
            zone.growth_months = 0
