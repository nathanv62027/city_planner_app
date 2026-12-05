"""The whole game state in one object (spec.md: CALCULATIONS).

Holds the city-wide numbers and the city map (zones and roads).
Infrastructure is added in Phase 4. Everything here is plain data so Phase 5 can save it
to JSON.
"""

import random
from dataclasses import dataclass, field

from game import sim
from game.citymap import CityMap, starter_map

# Starting values from spec.md
START_POPULATION_MIN = 100        # people
START_POPULATION_MAX = 1_000      # people
START_HAPPINESS = 100.0           # %
START_BUDGET = 1_000_000          # US dollars

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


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
    # Phase 4 fills this with built infrastructure. Each item needs
    # build_cost ($) and in_disrepair (bool).
    infrastructure: list = field(default_factory=list)
    city_map: CityMap = field(default_factory=CityMap)

    @property
    def date_text(self):
        """e.g. "January, Year 1" """
        return format_date(self.month_index)


def format_date(month_index):
    year = month_index // 12 + 1
    return f"{MONTH_NAMES[month_index % 12]}, Year {year}"


def new_game(rng=None, population=None, budget=None):
    """Start a new city.

    population and budget override the starting values (used by the
    --population and --budget testing options).
    """
    rng = rng or random.Random()
    if population is None:
        population = rng.randint(START_POPULATION_MIN, START_POPULATION_MAX)
    state = GameState(
        population=int(population),
        budget=float(START_BUDGET if budget is None else budget),
        city_map=starter_map(),
    )
    state.population_rate = sim.population_rate(state.happiness)
    return state
