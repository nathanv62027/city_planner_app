"""City growth (spec.md: CITY GROWTH VISUALS).

Phase 2 only needs the city tier for the statistics panel. Per-zone
development levels are added in Phase 6.
"""

# (tier name, lowest population in people), smallest first
TIERS = [
    ("Village", 0),
    ("Town", 2_500),
    ("City", 25_000),
    ("Metropolis", 250_001),  # "over 250,000 people"
]


def city_tier(population):
    """Village under 2,500 people; Town 2,500-25,000; City 25,000-250,000; Metropolis over 250,000."""
    name = TIERS[0][0]
    for tier_name, minimum in TIERS:
        if population >= minimum:
            name = tier_name
    return name
