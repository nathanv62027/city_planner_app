"""New-city tutorial (spec.md: TUTORIAL).

Every new city starts as a small town with Main St and a commercial, park, and
industrial zone, but no homes. The player must build a residential zone and a
road before the clock starts. Those first two projects are paid for as usual
but finish right away, so the city starts with housing.

This module is plain game logic; ui/game_screen.py shows the tutorial card.
"""

import math

from game import sim
from game.citymap import CELL_ACRES, RESIDENTS_PER_CELL


def start(state):
    """Turn the tutorial on for a new city."""
    state.tutorial_active = True
    state.tutorial_residential_done = False
    state.tutorial_road_done = False


def is_ready_to_finish(state):
    """True once both required projects are built."""
    return state.tutorial_residential_done and state.tutorial_road_done


def finish(state):
    """End the tutorial so the clock can start, and work out happiness now
    that the city has homes (a zone too small for everyone lowers it)."""
    state.tutorial_active = False
    state.happiness = sim.current_happiness(state)
    state.population_rate = sim.population_rate(state.happiness)


def current_step(state):
    """Short name of the next tutorial step, for the to-do preview card."""
    if not state.tutorial_residential_done:
        return "Tutorial: build a residential zone"
    if not state.tutorial_road_done:
        return "Tutorial: build a road"
    return "Tutorial: start the clock"


def builds_instantly(state, target_type, zone_kind=None):
    """True if a new project of this kind is the tutorial's first residential
    zone or first road, which finish right away."""
    if not state.tutorial_active:
        return False
    if target_type == "zone":
        return zone_kind == "residential" and not state.tutorial_residential_done
    if target_type == "road":
        return not state.tutorial_road_done
    return False


def record_build(state, target_type, zone_kind=None):
    """Mark a tutorial step done after its project is built."""
    if target_type == "zone" and zone_kind == "residential":
        state.tutorial_residential_done = True
    elif target_type == "road":
        state.tutorial_road_done = True


def cells_needed(population):
    """Residential grid cells needed to house everyone (25 people per cell)."""
    return max(1, math.ceil(population / RESIDENTS_PER_CELL))


def acres_needed(population):
    """Residential acres needed to house everyone (2.5 acres per cell)."""
    return cells_needed(population) * CELL_ACRES
