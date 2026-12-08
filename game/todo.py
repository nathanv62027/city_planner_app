"""Generate repair needs from aging city infrastructure."""

from dataclasses import dataclass

from game import sim, units
from game.catalog import asset_label


@dataclass(frozen=True)
class Need:
    infrastructure_id: int
    title: str
    x: int
    y: int
    target_type: str
    target_id: int


@dataclass(frozen=True)
class HousingNeed:
    affected_people: int
    percent_affected: float

    @property
    def title(self):
        return (
            f"Residential space is short by {units.people(self.affected_people)} "
            f"({units.percent(self.percent_affected)} of population)"
        )


def generate_needs(state):
    in_progress = {
        project.target_id for project in state.projects
        if project.target_type == "infrastructure"
    }
    needs = []
    for asset in state.infrastructure:
        if not asset.in_disrepair or asset.id in in_progress:
            continue
        location = _location_name(state, asset)
        title = f"Repair {asset_label(asset.kind)}"
        if location:
            title += f" near {location}"
        needs.append(Need(
            asset.id, title, asset.x, asset.y, asset.target_type, asset.target_id,
        ))
    return needs


def housing_need(state):
    affected_people, percent_affected = sim.housing_shortage(state)
    if not affected_people:
        return None
    return HousingNeed(affected_people, percent_affected)


def _location_name(state, asset):
    if asset.target_type == "road":
        road = next((item for item in state.city_map.roads if item.id == asset.target_id), None)
        return road.name if road is not None else None
    if asset.target_type == "zone":
        zone = next((item for item in state.city_map.zones if item.id == asset.target_id), None)
        if zone is not None:
            return f"{zone.kind.capitalize()} zone"
    return None
