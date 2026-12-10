"""Jobs, taxes, and demand (spec.md: CALCULATIONS, Jobs and Taxes).

A city's tax base depends on its mix of land uses:
- Homes pay property tax for each resident who has a home (up to capacity).
- Commercial and industrial zones provide jobs; each job filled by a resident
  pays business tax. Jobs with no worker sit empty and pay nothing.
- Residents without a job lower happiness (unemployment).

The tax rate (50% to 150% of the standard rate) scales both taxes. Higher taxes
lower happiness and so slow growth; lower taxes raise it.

Plain functions, no tkinter, so everything here can be unit tested.
"""

from dataclasses import dataclass

from game.citymap import RESIDENTS_PER_CELL

# Starting values (spec.md), tuned with simulated playtests.
WORKFORCE_SHARE = 0.5                 # half of residents work (the rest: children, retirees)
JOBS_PER_CELL = {                     # jobs in one finished 2.5-acre cell
    "commercial": 22,                 # shops and offices
    "industrial": 15,                 # factories and warehouses
}
# Like real "cost of community services" studies: homes pay less in taxes than
# their upkeep, while businesses pay more than theirs.
PROPERTY_TAX_PER_RESIDENT = 18        # $ per housed resident per month at the standard rate
BUSINESS_TAX_PER_JOB = 130            # $ per filled job per month at the standard rate
UNEMPLOYMENT_HAPPINESS_FACTOR = 0.5   # happiness points lost per 1% of workers unemployed

STANDARD_TAX_RATE = 100               # % of the standard rate
TAX_RATE_MIN = 50                     # %
TAX_RATE_MAX = 150                    # %
TAX_RATE_STEP = 5                     # %
TAX_HAPPINESS_PER_POINT = 0.3         # happiness points per 1% above (−) or below (+) standard

# Demand: how many jobs of each kind a city needs, per resident.
COMMERCIAL_JOBS_PER_RESIDENT = 0.25
INDUSTRIAL_JOBS_PER_RESIDENT = 0.25
HOUSING_HEADROOM = 1.1                # demand homes for 10% more people than now


def finished_cells(city_map, kind):
    """Number of finished (not under construction) grid cells of one zone kind."""
    return sum(zone.w * zone.h for zone in city_map.zones
               if zone.kind == kind and not zone.under_construction)


def job_capacity(city_map, kind=None):
    """Jobs provided by finished commercial and industrial zones (or one kind)."""
    kinds = [kind] if kind else list(JOBS_PER_CELL)
    return sum(finished_cells(city_map, k) * JOBS_PER_CELL[k] for k in kinds)


@dataclass(frozen=True)
class Employment:
    workers: int          # residents who want a job
    jobs: int             # jobs in finished commercial and industrial zones
    filled: int           # jobs with a worker
    unemployed: int       # workers without a job
    empty: int            # jobs without a worker

    @property
    def pct_unemployed(self):
        """Unemployment rate: % of workers without a job."""
        return 100.0 * self.unemployed / self.workers if self.workers else 0.0


def employment(state):
    workers = round(state.population * WORKFORCE_SHARE)
    jobs = job_capacity(state.city_map)
    filled = min(workers, jobs)
    return Employment(workers, jobs, filled, workers - filled, jobs - filled)


@dataclass(frozen=True)
class TaxIncome:
    property_tax: float   # $ per month from residents
    business_tax: float   # $ per month from filled jobs

    @property
    def total(self):
        return self.property_tax + self.business_tax


def tax_income(state):
    """Monthly tax income at the city's tax rate. Happiness does not change it
    directly; it changes how many people live and work in the city."""
    rate = state.tax_rate / 100.0
    filled = employment(state).filled
    housed = min(state.population, finished_cells(state.city_map, "residential") * RESIDENTS_PER_CELL)
    return TaxIncome(
        property_tax=housed * PROPERTY_TAX_PER_RESIDENT * rate,
        business_tax=filled * BUSINESS_TAX_PER_JOB * rate,
    )


def unemployment_penalty(state):
    """Happiness points lost to unemployment."""
    return employment(state).pct_unemployed * UNEMPLOYMENT_HAPPINESS_FACTOR


def tax_happiness_effect(tax_rate):
    """Happiness points lost (positive) or gained (negative) from the tax rate."""
    return (tax_rate - STANDARD_TAX_RATE) * TAX_HAPPINESS_PER_POINT


def clamp_tax_rate(rate):
    stepped = round(rate / TAX_RATE_STEP) * TAX_RATE_STEP
    return max(TAX_RATE_MIN, min(TAX_RATE_MAX, stepped))


def _demand(needed, have):
    """−1 (far too much) to +1 (badly needed)."""
    if needed <= 0 and have <= 0:
        return 0.0
    return max(-1.0, min(1.0, (needed - have) / max(needed, have)))


def demand(state):
    """Residential, commercial, and industrial demand, each from −1 to +1
    (the RCI meter). Positive means the city needs more of that zone."""
    city = state.city_map
    housing = finished_cells(city, "residential") * RESIDENTS_PER_CELL
    jobs = job_capacity(city)
    # Homes: enough for everyone now (plus headroom), and for the workers that
    # all the jobs could employ.
    people_needed = max(state.population, jobs / WORKFORCE_SHARE) * HOUSING_HEADROOM
    # Jobs: residents (or homes about to fill) need shops and workplaces.
    residents = max(state.population, housing)
    return {
        "residential": _demand(people_needed, housing),
        "commercial": _demand(residents * COMMERCIAL_JOBS_PER_RESIDENT,
                              job_capacity(city, "commercial")),
        "industrial": _demand(residents * INDUSTRIAL_JOBS_PER_RESIDENT,
                              job_capacity(city, "industrial")),
    }
