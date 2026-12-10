"""The whole game state in one object (spec.md: CALCULATIONS).

Holds the city-wide numbers and the city map (zones and roads).
Infrastructure is added in Phase 4. Everything here is plain data so Phase 5 can save it
to JSON.
"""

import random
from dataclasses import dataclass, field

from game import catalog, sim, units
from game import tutorial as tutorial_steps
from game.bonds import Bond
from game.citymap import CityMap, starter_map, tutorial_map

# Starting values from spec.md
START_POPULATION_MIN = 100        # people
START_POPULATION_MAX = 1_000      # people
START_HAPPINESS = 100.0           # %
START_BUDGET = 8_000_000          # US dollars

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


@dataclass
class Infrastructure:
    id: int
    kind: str
    build_cost: float
    lifetime_months: int
    target_type: str
    target_id: int
    x: int
    y: int
    age_months: int = 0

    @property
    def in_disrepair(self):
        return self.age_months >= self.lifetime_months


@dataclass
class ConstructionProject:
    target_type: str
    target_id: int
    option_key: str
    label: str
    cost: float
    asset_value: float
    months_total: int
    months_remaining: int
    lifetime_months: int
    asset_kind: str
    x: int
    y: int
    geometry: list | None = None
    is_extension: bool = False


@dataclass
class GameState:
    city_name: str = "New City"
    month_index: int = 0                   # months since the game started (0 = January, Year 1)
    population: int = START_POPULATION_MIN  # people
    happiness: float = START_HAPPINESS     # % (0-100)
    population_rate: float = 0.05          # change per month as a decimal (0.05 = +5%)
    budget: float = START_BUDGET           # US dollars
    staff: int = 0                         # city engineers / public works staff
    budget_penalty: float = 0.0            # happiness points lost to a negative budget (%)
    last_income: float = 0.0               # $ per month, from the last month that ran
    last_expenses: float = 0.0             # $ per month, from the last month that ran
    infrastructure: list[Infrastructure] = field(default_factory=list)
    projects: list[ConstructionProject] = field(default_factory=list)
    next_asset_id: int = 1
    city_map: CityMap = field(default_factory=CityMap)
    tax_rate: int = 100                    # % of the standard tax rate (50-150)
    bonds: list[Bond] = field(default_factory=list)   # municipal bonds being repaid
    # New-city tutorial (game/tutorial.py): the clock waits until both steps are done.
    tutorial_active: bool = False
    tutorial_residential_done: bool = False
    tutorial_road_done: bool = False

    @property
    def date_text(self):
        """e.g. "January, Year 1" """
        return format_date(self.month_index)


def format_date(month_index):
    year = month_index // 12 + 1
    return f"{MONTH_NAMES[month_index % 12]}, {units.year(year)}"


def new_game(rng=None, population=None, budget=None, tutorial=False):
    """Start a new city.

    tutorial=True starts the new-city tutorial: Main St with the commercial,
    park, and industrial zones, and no homes yet (see game/tutorial.py).
    Otherwise the city starts as the full starter town.

    population and budget override the starting values (used by the
    --population and --budget testing options).
    """
    rng = rng or random.Random()
    if population is None:
        population = rng.randint(START_POPULATION_MIN, START_POPULATION_MAX)
    city_map = tutorial_map() if tutorial else starter_map()
    state = GameState(
        population=int(population),
        budget=float(START_BUDGET if budget is None else budget),
        city_map=city_map,
    )
    for road in city_map.roads:
        _add_starting_asset(
            state, "asphalt_road", round(catalog.ROAD_COST_PER_MILE["asphalt"] * road.miles),
            catalog.LIFETIME_MONTHS["asphalt_road"], "road", road.id,
            (road.x1 + road.x2) // 2, (road.y1 + road.y2) // 2,
        )
    for zone in city_map.zones:
        for kind, build_cost, lifetime in catalog.initial_zone_assets(zone):
            _add_starting_asset(
                state, kind, build_cost, lifetime, "zone", zone.id,
                zone.x + zone.w // 2, zone.y + zone.h // 2,
            )
    if tutorial:
        # Happiness stays at 100% until the tutorial ends (there are no homes
        # yet); tutorial.finish() then recalculates it.
        tutorial_steps.start(state)
    else:
        state.happiness = sim.current_happiness(state)
    state.population_rate = sim.population_rate(state.happiness)
    return state


def _add_starting_asset(state, kind, build_cost, lifetime_months, target_type, target_id, x, y):
    state.infrastructure.append(Infrastructure(
        id=state.next_asset_id,
        kind=kind,
        build_cost=build_cost,
        lifetime_months=lifetime_months,
        target_type=target_type,
        target_id=target_id,
        x=x,
        y=y,
    ))
    state.next_asset_id += 1
