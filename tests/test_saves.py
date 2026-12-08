"""Persistence checks for saving, opening, and damaged city saves."""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from game import catalog, construction
from game.saves import (
    DEFAULT_SETTINGS, latest_save_slot, list_saves, load_game, load_settings,
    save_game, save_settings,
)
from game.state import new_game


class SaveGameTests(unittest.TestCase):
    def test_round_trip_preserves_city_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = new_game(population=1_234, budget=987_654)
            state.month_index = 14
            state.happiness = 82.5
            state.staff = 3
            state.city_map.zones[0].x += 5
            state.infrastructure.append(SimpleNamespace(build_cost=25_000, in_disrepair=True))

            save_game(state, "slot1", tmp)
            loaded = load_game("slot1", tmp)

            self.assertEqual(loaded.city_name, state.city_name)
            self.assertEqual(loaded.month_index, state.month_index)
            self.assertEqual(loaded.population, state.population)
            self.assertEqual(loaded.happiness, state.happiness)
            self.assertEqual(loaded.budget, state.budget)
            self.assertEqual(loaded.staff, state.staff)
            self.assertEqual(loaded.city_map, state.city_map)
            self.assertEqual(loaded.infrastructure[-1].build_cost, 25_000)
            self.assertTrue(loaded.infrastructure[-1].in_disrepair)
            self.assertEqual(latest_save_slot(tmp), "slot1")

    def test_round_trip_preserves_zone_development_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = new_game(population=300_000)
            zone = state.city_map.zones[0]
            zone.development_level = 3
            zone.growth_months = 4
            zone.neglect_months = 2

            save_game(state, "slot1", tmp)
            loaded = load_game("slot1", tmp)
            loaded_zone = loaded.city_map.zones[0]

            self.assertEqual(loaded_zone.development_level, 3)
            self.assertEqual(loaded_zone.growth_months, 4)
            self.assertEqual(loaded_zone.neglect_months, 2)

    def test_older_saves_default_zone_development_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = new_game()
            save_path = save_game(state, "slot1", tmp)
            payload = json.loads(save_path.read_text(encoding="utf-8"))
            for zone in payload["state"]["city_map"]["zones"]:
                zone.pop("development_level")
                zone.pop("growth_months")
                zone.pop("neglect_months")
            save_path.write_text(json.dumps(payload), encoding="utf-8")

            loaded = load_game("slot1", tmp)

            self.assertTrue(all(zone.development_level == 1 for zone in loaded.city_map.zones))
            self.assertTrue(all(zone.growth_months == 0 for zone in loaded.city_map.zones))
            self.assertTrue(all(zone.neglect_months == 0 for zone in loaded.city_map.zones))

    def test_damaged_json_save_is_reported_as_unreadable(self):
        with tempfile.TemporaryDirectory() as tmp:
            save_path = Path(tmp) / "slot1.json"
            save_path.write_text("{", encoding="utf-8")

            with self.assertRaises(json.JSONDecodeError):
                load_game("slot1", tmp)
            self.assertIn("error", list_saves(tmp)[0])

    def test_invalid_city_data_is_reported_as_unreadable(self):
        with tempfile.TemporaryDirectory() as tmp:
            save_path = Path(tmp) / "slot1.json"
            save_path.write_text(json.dumps({
                "state": {"city_map": {}, "population": "not a number"}
            }), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "population"):
                load_game("slot1", tmp)
            self.assertIn("error", list_saves(tmp)[0])

    def test_unknown_slot_is_rejected(self):
        with self.assertRaises(ValueError):
            load_game("other", tempfile.gettempdir())

    def test_round_trip_preserves_active_construction(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = new_game(population=1_000)
            zone = state.city_map.add_zone("residential", (10, 10, 4, 6))
            option = catalog.zone_option("residential", zone.acres)
            construction.start_project(
                state, option, "zone", zone.id, zone.x, zone.y)

            save_game(state, "slot1", tmp)
            loaded = load_game("slot1", tmp)

            self.assertEqual(loaded.projects, state.projects)
            self.assertTrue(loaded.city_map.zones[-1].under_construction)
            self.assertEqual(loaded.budget, state.budget)

    def test_settings_default_and_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_settings(tmp), DEFAULT_SETTINGS)
            settings = {
                "theme": "light",
                "default_map_view": "3d",
                "autosave_enabled": False,
            }

            path = save_settings(settings, tmp)

            self.assertEqual(path.name, "settings.json")
            self.assertEqual(load_settings(tmp), settings)

    def test_invalid_settings_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings_path = Path(tmp) / "settings.json"
            settings_path.write_text(json.dumps({"theme": "blue"}), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "theme"):
                load_settings(tmp)


if __name__ == "__main__":
    unittest.main()
