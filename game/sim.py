"""Monthly simulation (spec.md: CALCULATIONS).

All formulas are plain functions so they can be unit tested. advance_month()
runs one month of the game: budget, then population, then happiness.
"""

from dataclasses import dataclass

# Values from spec.md (starting values, to be tuned during playtesting)
TAX_PER_RESIDENT = 30            # $ per resident per month
STAFF_SALARY = 7_000             # $ per staff member per month (about $84,000 per year)
UPKEEP_RATE = 0.005              # 0.5% of build cost per month
DISREPAIR_UPKEEP_MULTIPLIER = 2  # upkeep doubles for items in disrepair
GREEN_BONUS_MAX = 10.0           # % happiness
NEGATIVE_BUDGET_PENALTY = 5.0    # happiness points lost each month the budget is below $0


def clamp(value, low, high):
    return max(low, min(high, value))


def happiness(pct_disrepair=0.0, pct_unserved=0.0, green_bonus=0.0, budget_penalty=0.0):
    """Happiness (%) = 100 − % in disrepair − % of zones without full utilities
    + green bonus (up to +10%) − negative-budget penalty, kept between 0% and 100%."""
    bonus = clamp(green_bonus, 0.0, GREEN_BONUS_MAX)
    return clamp(100.0 - pct_disrepair - pct_unserved + bonus - budget_penalty, 0.0, 100.0)


def population_rate(happiness_pct):
    """(Happiness − 50) ÷ 1,000 per month: +5% at 100%, 0% at 50%, −5% at 0%."""
    return (happiness_pct - 50.0) / 1000.0


def next_population(population, rate):
    """New Population = Population × (1 + rate), rounded to whole people, never below 0."""
    return max(0, round(population * (1 + rate)))


def monthly_income(population, happiness_pct):
    """Population × $30 × (0.5 + 0.5 × Happiness)."""
    return population * TAX_PER_RESIDENT * (0.5 + 0.5 * happiness_pct / 100.0)


def item_upkeep(build_cost, in_disrepair):
    """0.5% of build cost per month, doubled for items in disrepair."""
    upkeep = build_cost * UPKEEP_RATE
    return upkeep * DISREPAIR_UPKEEP_MULTIPLIER if in_disrepair else upkeep


def monthly_expenses(infrastructure, staff):
    """Upkeep for every infrastructure item + staff salaries."""
    upkeep = sum(item_upkeep(item.build_cost, item.in_disrepair) for item in infrastructure)
    return upkeep + staff * STAFF_SALARY


@dataclass
class MonthReport:
    """What changed in one month, for messages and tests."""
    income: float
    expenses: float
    population_change: int
    happiness_change: float


def city_conditions(state):
    """(pct_disrepair, pct_unserved, green_bonus) for the happiness formula.

    Phase 4 computes these from infrastructure, utilities, and parks.
    Until then the city has no problems and no bonuses.
    """
    return 0.0, 0.0, 0.0


def advance_month(state):
    """Run one month. Changes state in place and returns a MonthReport.

    Order:
    1. Budget: income (from the population and happiness at the start of the
       month) minus expenses. Project costs are paid when a project starts.
    2. Population grows or shrinks by the rate set by happiness.
    3. A budget below $0 costs 5 more happiness points each month; the
       penalty clears once the budget is back to $0 or more.
    4. Happiness and next month's population rate are recalculated.
    """
    old_population = state.population
    old_happiness = state.happiness

    income = monthly_income(state.population, state.happiness)
    expenses = monthly_expenses(state.infrastructure, state.staff)
    state.budget += income - expenses
    state.last_income = income
    state.last_expenses = expenses

    state.population = next_population(state.population, population_rate(state.happiness))

    if state.budget < 0:
        state.budget_penalty += NEGATIVE_BUDGET_PENALTY
    else:
        state.budget_penalty = 0.0

    pct_disrepair, pct_unserved, green_bonus = city_conditions(state)
    state.happiness = happiness(pct_disrepair, pct_unserved, green_bonus, state.budget_penalty)
    state.population_rate = population_rate(state.happiness)
    state.month_index += 1

    return MonthReport(
        income=income,
        expenses=expenses,
        population_change=state.population - old_population,
        happiness_change=state.happiness - old_happiness,
    )
