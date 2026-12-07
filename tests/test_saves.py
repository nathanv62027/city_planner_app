"""Persistence checks for saving, opening, and damaged city saves."""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from game import catalog, construction
from game.saves import latest_save_slot, list_saves, load_game, save_game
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


if __name__ == "__main__":
    unittest.main()
