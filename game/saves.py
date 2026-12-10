"""Save and load complete city states as JSON files."""

import json
import math
from dataclasses import asdict, fields, is_dataclass
from datetime import datetime
from pathlib import Path
from game.bonds import Bond
from game.catalog import LIFETIME_MONTHS
from game.citymap import CityMap, Road, Zone
from game.state import ConstructionProject, GameState, Infrastructure, format_date

SAVES_DIR = Path(__file__).resolve().parent.parent / "saves"
SAVE_SLOTS = {
    "slot1": "Slot 1",
    "slot2": "Slot 2",
    "slot3": "Slot 3",
    "autosave": "Autosave",
}
SETTINGS_FILE = "settings.json"
DEFAULT_SETTINGS = {
    "theme": "dark",
    "default_map_view": "2d",
    "autosave_enabled": True,
}


def load_settings(saves_dir=SAVES_DIR):
    """Load user settings, using defaults when no settings file exists."""
    path = Path(saves_dir) / SETTINGS_FILE
    if not path.is_file():
        return DEFAULT_SETTINGS.copy()
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError("The settings file is not valid JSON.") from error
    return _validate_settings(settings)


def save_settings(settings, saves_dir=SAVES_DIR):
    """Validate and atomically save user settings."""
    validated = _validate_settings(settings)
    path = Path(saves_dir) / SETTINGS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(".tmp")
    temporary_path.write_text(json.dumps(validated, indent=2), encoding="utf-8")
    temporary_path.replace(path)
    return path


def _validate_settings(settings):
    if not isinstance(settings, dict):
        raise ValueError("The settings file must contain an object.")
    validated = DEFAULT_SETTINGS.copy()
    for key in validated:
        if key in settings:
            validated[key] = settings[key]
    if validated["theme"] not in ("dark", "light"):
        raise ValueError("The theme setting must be dark or light.")
    if validated["default_map_view"] not in ("2d", "3d"):
        raise ValueError("The default map view must be 2D or 3D.")
    if not isinstance(validated["autosave_enabled"], bool):
        raise ValueError("The autosave setting must be true or false.")
    return validated


def _slot_path(slot, saves_dir):
    if slot not in SAVE_SLOTS:
        raise ValueError(f"Unknown save slot: {slot}")
    return Path(saves_dir) / f"{slot}.json"


def _item_data(item):
    if is_dataclass(item):
        return asdict(item)
    if hasattr(item, "__dict__"):
        return vars(item)
    raise TypeError(f"Cannot save infrastructure item: {item!r}")


def save_game(state, slot, saves_dir=SAVES_DIR):
    """Write a complete game state to a named slot and return its path."""
    data = asdict(state)
    data["infrastructure"] = [_item_data(item) for item in state.infrastructure]
    payload = {
        "version": 1,
        "saved_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "state": data,
    }
    path = _slot_path(slot, saves_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(".tmp")
    temporary_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    temporary_path.replace(path)
    return path


def load_game(slot, saves_dir=SAVES_DIR):
    """Load a game state from a named slot."""
    path = _slot_path(slot, saves_dir)
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("state"), dict):
        raise ValueError("The save file does not contain a valid city.")

    data = payload["state"]
    map_data = data.get("city_map")
    if not isinstance(map_data, dict):
        raise ValueError("The save file is missing the city map.")
    if (not isinstance(map_data.get("zones", []), list)
            or not isinstance(map_data.get("roads", []), list)):
        raise ValueError("The save file contains an invalid city map.")
    if not isinstance(data.get("infrastructure", []), list):
        raise ValueError("The save file contains invalid infrastructure.")

    integer_fields = ("month_index", "population", "staff")
    numeric_fields = ("happiness", "population_rate", "budget", "budget_penalty",
                      "last_income", "last_expenses")
    for key in integer_fields:
        value = data.get(key)
        if key in data and (
                not isinstance(value, int) or isinstance(value, bool) or value < 0):
            raise ValueError(f"The save file contains an invalid {key.replace('_', ' ')}.")
    for key in numeric_fields:
        value = data.get(key)
        if key in data and (
                not isinstance(value, (int, float)) or isinstance(value, bool)
                or (isinstance(value, float) and not math.isfinite(value))):
            raise ValueError(f"The save file contains an invalid {key.replace('_', ' ')}.")

    map_fields = {item.name for item in fields(CityMap)}
    city_map = CityMap(**{key: value for key, value in map_data.items() if key in map_fields})
    city_map.zones = [Zone(**zone) for zone in map_data.get("zones", [])]
    city_map.roads = [Road(**road) for road in map_data.get("roads", [])]

    state_fields = {item.name for item in fields(GameState)}
    state_data = {key: value for key, value in data.items() if key in state_fields}
    state_data["city_map"] = city_map
    state_data["infrastructure"] = [
        _load_infrastructure(item, index)
        for index, item in enumerate(data.get("infrastructure", []), start=1)
    ]
    project_data = data.get("projects", [])
    if not isinstance(project_data, list) or not all(isinstance(item, dict) for item in project_data):
        raise ValueError("The save file contains invalid construction projects.")
    project_fields = {item.name for item in fields(ConstructionProject)}
    state_data["projects"] = [
        ConstructionProject(**{key: value for key, value in item.items() if key in project_fields})
        for item in project_data
    ]
    bond_data = data.get("bonds", [])
    if not isinstance(bond_data, list) or not all(isinstance(item, dict) for item in bond_data):
        raise ValueError("The save file contains invalid bonds.")
    bond_fields = {item.name for item in fields(Bond)}
    state_data["bonds"] = [
        Bond(**{key: value for key, value in item.items() if key in bond_fields})
        for item in bond_data
    ]
    if not isinstance(state_data.get("tax_rate", 100), (int, float)):
        raise ValueError("The save file contains an invalid tax rate.")
    state_data["next_asset_id"] = max(
        state_data.get("next_asset_id", 1),
        max((asset.id for asset in state_data["infrastructure"]), default=0) + 1,
    )
    return GameState(**state_data)


def _load_infrastructure(item, index):
    if not isinstance(item, dict):
        raise ValueError("The save file contains invalid infrastructure.")
    kind = item.get("kind", "asphalt_road")
    lifetime = item.get("lifetime_months", LIFETIME_MONTHS.get(kind, 15 * 12))
    age = item.get("age_months", lifetime if item.get("in_disrepair") else 0)
    values = {
        "id": item.get("id", index),
        "kind": kind,
        "build_cost": item.get("build_cost", 0),
        "lifetime_months": lifetime,
        "target_type": item.get("target_type", "road"),
        "target_id": item.get("target_id", 0),
        "x": item.get("x", 0),
        "y": item.get("y", 0),
        "age_months": age,
    }
    for key in ("id", "lifetime_months", "target_id", "x", "y", "age_months"):
        value = values[key]
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"The save file contains invalid infrastructure {key.replace('_', ' ')}.")
    if (not isinstance(values["build_cost"], (int, float))
            or isinstance(values["build_cost"], bool)
            or not math.isfinite(values["build_cost"])):
        raise ValueError("The save file contains invalid infrastructure build cost.")
    if not isinstance(values["target_type"], str) or not isinstance(kind, str):
        raise ValueError("The save file contains invalid infrastructure.")
    return Infrastructure(**values)


def list_saves(saves_dir=SAVES_DIR):
    """Return display details for each save slot."""
    slots = []
    for slot, label in SAVE_SLOTS.items():
        path = _slot_path(slot, saves_dir)
        details = {"slot": slot, "label": label, "exists": path.is_file()}
        if details["exists"]:
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(payload, dict) or not isinstance(payload.get("state"), dict):
                    raise ValueError("Invalid save structure")
                state = payload["state"]
                saved_at = payload.get("saved_at", "")
                population = state.get("population", 0)
                budget = state.get("budget", 0)
                if not isinstance(saved_at, str):
                    saved_at = ""
                if not isinstance(population, int) or isinstance(population, bool):
                    raise ValueError("Invalid population")
                if (not isinstance(budget, (int, float)) or isinstance(budget, bool)
                        or (isinstance(budget, float) and not math.isfinite(budget))):
                    raise ValueError("Invalid budget")
                details.update({
                    "saved_at": saved_at or "Unknown",
                    "sort_time": (saved_at, path.stat().st_mtime_ns),
                    "city_name": state.get("city_name", "Unknown city"),
                    "date": _date_text(state.get("month_index", 0)),
                    "population": population,
                    "budget": budget,
                })
            except (OSError, ValueError, KeyError, TypeError):
                details["error"] = "Save file could not be read"
        slots.append(details)
    return slots


def latest_save_slot(saves_dir=SAVES_DIR):
    """Return the most recently saved slot, or None when no saves exist."""
    saves = [item for item in list_saves(saves_dir) if item["exists"] and "error" not in item]
    if not saves:
        return None
    return max(saves, key=lambda item: item.get("sort_time", ("", 0)))["slot"]


def _date_text(month_index):
    return format_date(int(month_index))


def has_any_save(saves_dir=SAVES_DIR):
    """True if any supported game save exists."""
    return any(item["exists"] for item in list_saves(saves_dir))
