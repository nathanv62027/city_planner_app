"""Project spending, construction progress, and staff actions."""

from game.catalog import initial_zone_assets, zone_assets_for_value


def start_project(state, option, target_type, target_id, x, y, geometry=None,
                  is_extension=False):
    if option.cost > state.budget or state.budget < 0:
        return False
    if any(project.target_type == target_type and project.target_id == target_id
           for project in state.projects):
        return False

    state.budget -= option.cost
    from game.state import ConstructionProject
    project = ConstructionProject(
        target_type=target_type,
        target_id=target_id,
        option_key=option.key,
        label=option.label,
        cost=option.cost,
        asset_value=option.asset_value,
        months_total=option.months,
        months_remaining=option.months,
        lifetime_months=option.lifetime_months,
        asset_kind=option.asset_kind,
        x=x,
        y=y,
        geometry=geometry,
        is_extension=is_extension,
    )
    state.projects.append(project)
    target = _project_map_target(state, project)
    if target is not None:
        if not (project.target_type == "zone" and project.is_extension):
            target.under_construction = True
        target.months_remaining = option.months
    return True


def hire_staff(state):
    state.staff += 1
    return state.staff


def fire_staff(state):
    if state.staff == 0:
        return False
    state.staff -= 1
    return True


def advance_projects(state):
    """Advance active work by one month and install completed assets."""
    completed = []
    for project in list(state.projects):
        project.months_remaining -= 1
        target = _project_map_target(state, project)
        if target is not None:
            target.months_remaining = project.months_remaining
        if project.months_remaining <= 0:
            _complete_project(state, project, target)
            completed.append(project)
    for project in completed:
        state.projects.remove(project)


def finish_now(state, target_type, target_id):
    """Complete a started project right away (used for the tutorial's first zone
    and road). Its cost was already paid by start_project. Returns True if a
    project was found and completed."""
    project = next((
        item for item in state.projects
        if item.target_type == target_type and item.target_id == target_id
    ), None)
    if project is None:
        return False
    _complete_project(state, project, _project_map_target(state, project))
    state.projects.remove(project)
    return True


def _complete_project(state, project, target):
    if project.target_type == "infrastructure":
        asset = next((item for item in state.infrastructure if item.id == project.target_id), None)
        if asset is not None:
            asset.kind = project.asset_kind
            asset.build_cost = project.asset_value
            asset.lifetime_months = project.lifetime_months
            asset.age_months = 0
            _clear_construction_flag(
                state, asset.target_type, asset.target_id, excluding=project)
        return

    if target is None:
        return
    if project.geometry is not None:
        _apply_geometry(target, project.geometry, project.target_type)
    target.under_construction = False
    target.months_remaining = 0

    if project.is_extension:
        if project.target_type == "zone":
            for kind, build_cost, lifetime in zone_assets_for_value(
                    target.kind, project.asset_value):
                _add_infrastructure(
                    state, kind, build_cost, lifetime, "zone", target.id,
                    project.x, project.y,
                )
        else:
            _add_infrastructure(
                state, project.asset_kind, project.asset_value, project.lifetime_months,
                project.target_type, project.target_id, project.x, project.y,
            )
    elif project.target_type == "road":
        _add_infrastructure(
            state, project.asset_kind, project.asset_value, project.lifetime_months,
            "road", target.id, project.x, project.y,
        )
    elif project.target_type == "zone":
        for kind, build_cost, lifetime in initial_zone_assets(target):
            _add_infrastructure(
                state, kind, build_cost, lifetime, "zone", target.id,
                target.x + target.w // 2, target.y + target.h // 2,
            )
        target.water_served = True
        target.sewer_served = True
        target.power_served = True


def _add_infrastructure(state, kind, build_cost, lifetime_months, target_type, target_id, x, y):
    from game.state import Infrastructure
    asset = Infrastructure(
        id=state.next_asset_id,
        kind=kind,
        build_cost=build_cost,
        lifetime_months=lifetime_months,
        target_type=target_type,
        target_id=target_id,
        x=x,
        y=y,
    )
    state.next_asset_id += 1
    state.infrastructure.append(asset)
    return asset


def _map_target(state, target_type, target_id):
    if target_type == "road":
        return next((road for road in state.city_map.roads if road.id == target_id), None)
    if target_type == "zone":
        return next((zone for zone in state.city_map.zones if zone.id == target_id), None)
    return None


def _infrastructure_map_target(state, asset_id):
    asset = next((item for item in state.infrastructure if item.id == asset_id), None)
    return (asset.target_type, asset.target_id) if asset is not None else None


def _project_map_target(state, project):
    if project.target_type == "infrastructure":
        asset = next(
            (item for item in state.infrastructure if item.id == project.target_id), None)
        if asset is not None:
            return _map_target(state, asset.target_type, asset.target_id)
        return None
    return _map_target(state, project.target_type, project.target_id)


def _clear_construction_flag(state, target_type, target_id, excluding=None):
    still_building = any(
        project is not excluding
        and (project.target_type == target_type and project.target_id == target_id
             or project.target_type == "infrastructure"
             and _infrastructure_map_target(state, project.target_id)
             == (target_type, target_id))
        for project in state.projects
    )
    target = _map_target(state, target_type, target_id)
    if target is not None and not still_building:
        target.under_construction = False
        target.months_remaining = 0


def _apply_geometry(target, geometry, target_type):
    if target_type == "road":
        target.x1, target.y1, target.x2, target.y2 = geometry
    else:
        target.x, target.y, target.w, target.h = geometry


def sync_asset_locations(state):
    for asset in state.infrastructure:
        target = _map_target(state, asset.target_type, asset.target_id)
        if target is None:
            continue
        if asset.target_type == "road":
            asset.x = (target.x1 + target.x2) // 2
            asset.y = (target.y1 + target.y2) // 2
        else:
            asset.x = target.x + target.w // 2
            asset.y = target.y + target.h // 2
