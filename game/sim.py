"""Monthly simulation (spec.md: CALCULATIONS).

All formulas are plain functions so they can be unit tested. advance_month()
runs one month of the game: budget, then population, then happiness.
Taxes, jobs, and demand are in economy.py; borrowing is in bonds.py.
"""

from dataclasses import dataclass

from game import bonds, construction, economy, growth

# Values from spec.md (starting values, to be tuned during playtesting)
STAFF_SALARY = 7_000             # $ per staff member per month (about $84,000 per year)
UPKEEP_RATE = 0.005              # 0.5% of build cost per month
DISREPAIR_UPKEEP_MULTIPLIER = 2  # upkeep doubles for items in disrepair
GREEN_BONUS_MAX = 10.0           # % happiness
NEGATIVE_BUDGET_PENALTY = 5.0    # happiness points lost each month the budget is below $0


def clamp(value, low, high):
    return max(low, min(high, value))


def happiness(pct_disrepair=0.0, pct_unserved=0.0, green_bonus=0.0,
              budget_penalty=0.0, pct_over_capacity=0.0, unemployment_penalty=0.0,
              tax_effect=0.0):
    """Happiness (%) = 100 − % in disrepair − % of zones without full utilities
    + green bonus (up to +10%) − negative-budget penalty − unemployment penalty
    − tax-rate effect (negative below the standard rate), then subtract the
    percent of residents over housing capacity. The result stays between 0% and 100%.
    """
    bonus = clamp(green_bonus, 0.0, GREEN_BONUS_MAX)
    base_happiness = clamp(
        100.0 - pct_disrepair - pct_unserved + bonus - budget_penalty
        - unemployment_penalty - tax_effect,
        0.0, 100.0,
    )
    return clamp(base_happiness - pct_over_capacity, 0.0, 100.0)


def population_rate(happiness_pct):
    """(Happiness − 50) ÷ 1,000 per month: +5% at 100%, 0% at 50%, −5% at 0%."""
    return (happiness_pct - 50.0) / 1000.0


def next_population(population, rate):
    """New Population = Population × (1 + rate), rounded to whole people, never below 0."""
    return max(0, round(population * (1 + rate)))


def monthly_income(state):
    """Property tax on residents + business tax on filled jobs, at the tax rate
    (economy.tax_income). There is no floor: an emptying city earns less."""
    return economy.tax_income(state).total


def item_upkeep(build_cost, in_disrepair):
    """0.5% of build cost per month, doubled for items in disrepair."""
    upkeep = build_cost * UPKEEP_RATE
    return upkeep * DISREPAIR_UPKEEP_MULTIPLIER if in_disrepair else upkeep


def monthly_expenses(infrastructure, staff):
    """Upkeep for every infrastructure item + staff salaries."""
    upkeep = sum(item_upkeep(item.build_cost, item.in_disrepair) for item in infrastructure)
    return upkeep + staff * STAFF_SALARY


def city_expenses(state):
    """All monthly spending: upkeep + staff salaries + bond payments."""
    return monthly_expenses(state.infrastructure, state.staff) + bonds.monthly_payments(state)


@dataclass
class MonthReport:
    """What changed in one month, for messages and tests."""
    income: float
    expenses: float
    population_change: int
    happiness_change: float


def city_conditions(state):
    """(pct_disrepair, pct_unserved, green_bonus) for the happiness formula.

    Infrastructure disrepair is measured by asset count. A zone is unserved
    when water, power, or sewer service is missing.
    """
    assets = state.infrastructure
    pct_disrepair = (
        100.0 * sum(item.in_disrepair for item in assets) / len(assets)
        if assets else 0.0
    )
    zones = state.city_map.zones
    unserved = sum(
        zone.under_construction
        or not (zone.water_served and zone.power_served and zone.sewer_served)
        for zone in zones
    )
    pct_unserved = 100.0 * unserved / len(zones) if zones else 0.0
    green_bonus = min(
        10.0, sum(zone.kind == "park" and not zone.under_construction for zone in zones) * 2.0)
    return pct_disrepair, pct_unserved, green_bonus


def housing_shortage(state):
    """Return (people over capacity, percent of population over capacity)."""
    affected_people = max(0, state.population - state.city_map.residential_capacity)
    pct_affected = (
        100.0 * affected_people / state.population if state.population else 0.0
    )
    return affected_people, pct_affected


def current_happiness(state):
    """Calculate happiness from current conditions without advancing a month."""
    pct_disrepair, pct_unserved, green_bonus = city_conditions(state)
    _, pct_over_capacity = housing_shortage(state)
    return happiness(
        pct_disrepair=pct_disrepair,
        pct_unserved=pct_unserved,
        green_bonus=green_bonus,
        budget_penalty=state.budget_penalty,
        pct_over_capacity=pct_over_capacity,
        unemployment_penalty=economy.unemployment_penalty(state),
        tax_effect=economy.tax_happiness_effect(state.tax_rate),
    )


def refresh_utility_service(state):
    """Derive zone water and sewer coverage from their supporting assets."""
    for zone in state.city_map.zones:
        water_assets = [
            item for item in state.infrastructure
            if item.target_type == "zone" and item.target_id == zone.id
            and item.kind.startswith("water_main")
        ]
        sewer_assets = [
            item for item in state.infrastructure
            if item.target_type == "zone" and item.target_id == zone.id
            and item.kind == "sewer_pipe"
        ]
        if water_assets:
            zone.water_served = not any(item.in_disrepair for item in water_assets)
        if sewer_assets:
            zone.sewer_served = not any(item.in_disrepair for item in sewer_assets)


def advance_month(state):
    """Run one month. Changes state in place and returns a MonthReport.

    Order:
    1. Budget: tax income (from the population and jobs at the start of the
       month) minus expenses (upkeep, staff, bond payments). Project costs are
       paid when a project starts.
    2. Population grows or shrinks by the rate set by happiness.
    3. A budget below $0 costs 5 more happiness points each month; the
       penalty clears once the budget is back to $0 or more.
    4. Happiness and next month's population rate are recalculated.
    """
    old_population = state.population
    old_happiness = state.happiness

    income = monthly_income(state)
    expenses = city_expenses(state)
    state.budget += income - expenses
    bonds.make_payments(state)
    state.last_income = income
    state.last_expenses = expenses

    state.population = next_population(state.population, population_rate(state.happiness))

    if state.budget < 0:
        state.budget_penalty += NEGATIVE_BUDGET_PENALTY
    else:
        state.budget_penalty = 0.0

    for item in state.infrastructure:
        item.age_months += 1
    construction.advance_projects(state)
    refresh_utility_service(state)
    growth.advance_growth(state)

    state.happiness = current_happiness(state)
    state.population_rate = population_rate(state.happiness)
    state.month_index += 1

    return MonthReport(
        income=income,
        expenses=expenses,
        population_change=state.population - old_population,
        happiness_change=state.happiness - old_happiness,
    )
