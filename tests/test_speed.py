"""Game speed buttons (spec.md: validation case 26)."""

import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path

from ui.game_screen import GAME_SPEEDS


class GameSpeedTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()
        from app import App, parse_args
        self._tmp = tempfile.TemporaryDirectory()
        self.app = App(self.root, saves_dir=Path(self._tmp.name),
                       options=parse_args(["--skip-tutorial"]))
        self.app.show_game()
        self.screen = self.app.screen

    def tearDown(self):
        self.root.destroy()
        self._tmp.cleanup()

    def test_buttons_next_to_countdown(self):
        s = self.screen
        self.assertEqual([label for _speed, label in GAME_SPEEDS], ["½×", "1×", "2×", "3×"])
        self.assertEqual(s.speed_frame.master, s.countdown_label.master)
        packed = s.countdown_label.master.pack_slaves()
        self.assertEqual(packed.index(s.speed_frame), packed.index(s.countdown_label) + 1)
        self.assertTrue(s.speed_buttons[1]._primary)       # 1× selected to start
        self.assertFalse(s.speed_buttons[2]._primary)

    def test_month_length_at_each_speed(self):
        s = self.screen
        for speed, seconds in ((0.5, 60), (1, 30), (2, 15), (3, 10)):
            s.set_speed(speed)
            self.assertEqual(s.seconds_per_month, seconds)
            self.assertTrue(s.speed_buttons[speed]._primary)

    def test_speed_rescales_time_left_in_month(self):
        s = self.screen
        s._month_deadline = time.monotonic() + 20      # 20 seconds left at 1×
        s.set_speed(2)
        self.assertAlmostEqual(s._month_deadline - time.monotonic(), 10, delta=0.5)
        s.set_speed(0.5)
        self.assertAlmostEqual(s._month_deadline - time.monotonic(), 40, delta=0.5)

    def test_speed_change_while_paused_keeps_clock_stopped(self):
        s = self.screen
        s._month_deadline = time.monotonic() + 20
        s.pause()
        s.set_speed(2)
        self.assertTrue(s.paused)
        self.assertAlmostEqual(s._paused_remaining, 10, delta=0.5)
        s.resume()
        packed = s.countdown_label.master.pack_slaves()
        self.assertEqual(packed.index(s.speed_frame), packed.index(s.countdown_label) + 1)

    def test_faster_speed_runs_month_sooner(self):
        s = self.screen
        s.set_speed(3)
        s._month_deadline = time.monotonic() - 0.1    # this month is due
        s._clock_tick()
        self.assertEqual(s.state.month_index, 1)
        self.assertAlmostEqual(s._month_deadline - time.monotonic(), 10, delta=0.5)

    def test_speed_kept_after_theme_change_and_reset_for_new_city(self):
        self.screen.set_speed(2)
        self.app.update_settings({**self.app.settings, "theme": "light"})
        self.root.update()
        self.assertEqual(self.app.screen.speed, 2)
        self.assertTrue(self.app.screen.speed_buttons[2]._primary)
        self.app.show_game()
        self.assertEqual(self.app.screen.speed, 1)


if __name__ == "__main__":
    unittest.main()
