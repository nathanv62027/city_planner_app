"""Game screen checks: collapsible side panels and their preview cards."""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from game import catalog, construction
from ui import theme


class GameScreenTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()
        from app import App, parse_args
        self._tmp = tempfile.TemporaryDirectory()
        # These tests use the full starter town; the tutorial has its own tests.
        self.app = App(self.root, saves_dir=Path(self._tmp.name),
                       options=parse_args(["--skip-tutorial"]))
        self.app.show_game()
        self.screen = self.app.screen

    def tearDown(self):
        self.root.destroy()
        self._tmp.cleanup()

    def test_side_panels_use_rounded_surfaces(self):
        from ui.widgets import RoundedPanel

        self.root.update_idletasks()

        for panel in (self.screen.todo_panel, self.screen.stats_panel):
            with self.subTest(panel=panel):
                self.assertIsInstance(panel, RoundedPanel)
                panel._draw_surface(SimpleNamespace(width=300, height=400))
                self.assertTrue(
                    self.root.tk.getboolean(
                        panel.canvas.itemcget(
                            panel.canvas.find_withtag("rounded_panel")[0], "smooth")),
                )

    def test_left_panel_is_titled_city_actions(self):
        def texts(widget):
            found = [widget.cget("text")] if isinstance(widget, tk.Label) else []
            for child in widget.winfo_children():
                found += texts(child)
            return found
        self.assertIn("City Actions", texts(self.screen.todo_panel))
        self.assertIn("City Actions", texts(self.screen.todo_preview))
        self.assertNotIn("City To-do List", texts(self.screen))

    def test_task_list_scrollbar_hides_when_tasks_fit(self):
        s = self.screen
        s._on_todo_scroll_set("0.0", "1.0")
        self.assertFalse(s.todo_scrollbar.winfo_manager())
        s._on_todo_scroll_set("0.0", "0.5")
        self.assertEqual(s.todo_scrollbar.winfo_manager(), "pack")
        s._on_todo_scroll_set("0.0", "1.0")
        self.assertFalse(s.todo_scrollbar.winfo_manager())

    def map_weight(self):
        return int(self.screen.body.columnconfigure(1)["weight"])

    def test_starts_with_both_panels_open(self):
        s = self.screen
        self.assertTrue(s.todo_panel.grid_info())
        self.assertTrue(s.stats_panel.grid_info())
        self.assertFalse(s.todo_preview.place_info())
        self.assertFalse(s.stats_preview.place_info())
        self.assertEqual(self.map_weight(), 2)

    def test_collapse_todo_shows_preview(self):
        s = self.screen
        s.todo_collapse_button._on_click(None)
        self.assertFalse(s.todo_panel.grid_info())
        self.assertTrue(s.todo_preview.place_info())
        self.assertEqual(self.map_weight(), 3)
        s.expand_todo()
        self.assertTrue(s.todo_panel.grid_info())
        self.assertFalse(s.todo_preview.place_info())
        self.assertEqual(self.map_weight(), 2)

    def test_both_collapsed_gives_full_width_map(self):
        s = self.screen
        s.collapse_todo()
        s.stats_collapse_button._on_click(None)
        self.assertFalse(s.stats_panel.grid_info())
        self.assertTrue(s.stats_preview.place_info())
        self.assertEqual(self.map_weight(), 4)
        self.assertEqual(int(s.body.columnconfigure(0)["weight"]), 0)
        self.assertEqual(int(s.body.columnconfigure(2)["weight"]), 0)

    def test_whole_preview_card_is_clickable(self):
        # A click anywhere on the card, even on a label inside it, should open the panel.
        # (Tk ignores simulated clicks on hidden test windows, so check the bindings.)
        def all_widgets(widget):
            yield widget
            for child in widget.winfo_children():
                yield from all_widgets(child)

        for card in (self.screen.todo_preview, self.screen.stats_preview):
            for widget in all_widgets(card):
                self.assertTrue(widget.bind("<Button-1>"), f"{widget} is not clickable")

    def test_expand_stats_reopens_panel(self):
        s = self.screen
        s.collapse_stats()
        s.expand_stats()
        self.assertFalse(s.stats_collapsed)
        self.assertTrue(s.stats_panel.grid_info())

    def test_stat_updates_panel_and_preview(self):
        s = self.screen
        s.set_stat("budget", "$5")
        self.assertEqual(s.stat_values["budget"]["text"], "$5")
        self.assertEqual(s.stat_preview_values["budget"]["text"], "$5")
        s.set_stat("tier", "Town")  # not on the preview card
        self.assertEqual(s.stat_values["tier"]["text"], "Town")

    def test_todo_preview_shows_main_task(self):
        s = self.screen
        self.assertEqual(s.todo_preview_task["text"], "No tasks yet")
        self.assertEqual(s.todo_preview_count["text"], "0 tasks waiting")
        s.set_todo_summary("Fix water main on W 3rd St", 3)
        self.assertEqual(s.todo_preview_task["text"], "Fix water main on W 3rd St")
        self.assertEqual(s.todo_preview_count["text"], "3 tasks waiting")
        s.set_todo_summary("Repave Main St", 1)
        self.assertEqual(s.todo_preview_count["text"], "1 task waiting")

    def test_infrastructure_need_updates_panel_and_map_pin(self):
        state = self.app.state
        asset = next(item for item in state.infrastructure if item.kind == "asphalt_road")
        asset.age_months = asset.lifetime_months
        self.screen.refresh_todos()

        self.assertIn("Main St", self.screen.todo_preview_task["text"])
        self.assertEqual(self.screen.todo_preview_count["text"], "1 task waiting")
        need = next(item for item in self.screen.map_view.needs
                    if item.infrastructure_id == asset.id)
        self.assertTrue(self.screen.map_canvas.find_withtag("need_pin"))
        self.screen.map_view.focus_need(need)
        self.assertEqual(self.screen.map_view.selected.id, asset.target_id)
        self.assertEqual(
            self.screen._need_cards[asset.id]["highlightbackground"],
            theme.COLORS["accent"],
        )

    def test_housing_need_offers_residential_drawing_tool(self):
        self.app.state.population = 1_500
        self.screen.refresh_todos()

        self.assertIn("300 people", self.screen.todo_preview_task["text"])
        self.assertIn("20%", self.screen.todo_preview_task["text"])
        self.assertEqual(self.screen.todo_preview_count["text"], "1 task waiting")
        self.assertIsNotNone(self.screen._housing_need_card)

        if self.screen.map_view_mode == "2d":
            self.screen.toggle_map_view()
        self.screen._start_residential_zone()

        self.assertEqual(self.screen.map_view_mode, "2d")
        self.assertEqual(self.screen.map_view.tool, "residential")

    def test_residential_shrink_charges_upfront_per_removed_cell(self):
        state = self.app.state
        zone = state.city_map.add_zone("residential", (50, 50, 2, 2))
        old_rect = zone.rect
        new_rect = (old_rect[0], old_rect[1], 3, 1)
        budget_before = state.budget
        metadata = {
            "target_type": "zone",
            "target_id": zone.id,
            "zone_kind": zone.kind,
            "old_geometry": old_rect,
        }

        with patch("ui.game_screen.messagebox.askyesno", return_value=True) as confirm:
            result = self.screen._on_map_project(
                "resize_zone", new_rect,
                lambda: state.city_map.resize_zone(zone, new_rect), metadata,
            )

        self.assertTrue(result)
        self.assertEqual(zone.rect, new_rect)
        self.assertEqual(state.budget, budget_before - 25_000)
        self.assertIn("$25,000", confirm.call_args[0][1])
        self.assertIn("1 grid cell", confirm.call_args[0][1])

    def test_residential_expansion_proposal_prices_each_added_cell(self):
        state = self.app.state
        zone = next(zone for zone in state.city_map.zones
                    if zone.kind == "residential")
        old_rect = zone.rect
        new_rect = (old_rect[0], old_rect[1], old_rect[2] - 1, old_rect[3] + 1)
        metadata = {
            "target_type": "zone",
            "target_id": zone.id,
            "zone_kind": zone.kind,
            "old_geometry": old_rect,
        }

        with patch.object(self.screen, "select_project", return_value=None) as proposal:
            result = self.screen._on_map_project(
                "resize_zone", new_rect,
                lambda: state.city_map.resize_zone(zone, new_rect), metadata,
            )

        self.assertFalse(result)
        self.assertEqual(proposal.call_args[0][2][0].cost, 100_000)
        self.assertIn("$100,000 per grid cell", proposal.call_args[0][1])
        self.assertIn("2.5 acres each", proposal.call_args[0][1])

    def test_cancelled_residential_shrink_leaves_zone_and_budget_unchanged(self):
        state = self.app.state
        zone = next(zone for zone in state.city_map.zones
                    if zone.kind == "residential")
        old_rect = zone.rect
        new_rect = (old_rect[0], old_rect[1], old_rect[2] - 1, old_rect[3])
        budget_before = state.budget
        metadata = {
            "target_type": "zone",
            "target_id": zone.id,
            "zone_kind": zone.kind,
            "old_geometry": old_rect,
        }

        with patch("ui.game_screen.messagebox.askyesno", return_value=False):
            result = self.screen._on_map_project(
                "resize_zone", new_rect,
                lambda: state.city_map.resize_zone(zone, new_rect), metadata,
            )

        self.assertFalse(result)
        self.assertEqual(zone.rect, old_rect)
        self.assertEqual(state.budget, budget_before)

    def test_unaffordable_residential_shrink_is_rejected(self):
        state = self.app.state
        zone = next(zone for zone in state.city_map.zones
                    if zone.kind == "residential")
        old_rect = zone.rect
        new_rect = (old_rect[0], old_rect[1], old_rect[2] - 1, old_rect[3])
        state.budget = 99_999
        metadata = {
            "target_type": "zone",
            "target_id": zone.id,
            "zone_kind": zone.kind,
            "old_geometry": old_rect,
        }

        with patch("ui.game_screen.messagebox.askyesno") as confirm, \
                patch("ui.game_screen.messagebox.showwarning") as warning:
            result = self.screen._on_map_project(
                "resize_zone", new_rect,
                lambda: state.city_map.resize_zone(zone, new_rect), metadata,
            )

        self.assertFalse(result)
        self.assertEqual(zone.rect, old_rect)
        self.assertEqual(state.budget, 99_999)
        confirm.assert_not_called()
        warning.assert_called_once()

    def test_expanding_zone_during_construction_reports_project_conflict(self):
        state = self.app.state
        zone = next(zone for zone in state.city_map.zones
                    if zone.kind == "residential")
        initial_build = catalog.zone_option(zone.kind, 2.5)
        self.assertTrue(construction.start_project(
            state, initial_build, "zone", zone.id, zone.x, zone.y))
        old_rect = zone.rect
        new_rect = (old_rect[0], old_rect[1], old_rect[2] + 1, old_rect[3])
        metadata = {
            "target_type": "zone",
            "target_id": zone.id,
            "zone_kind": zone.kind,
            "old_geometry": old_rect,
        }

        with patch.object(self.screen, "select_project") as proposal, \
                patch("ui.game_screen.messagebox.showwarning") as warning:
            result = self.screen._on_map_project(
                "resize_zone", new_rect,
                lambda: state.city_map.resize_zone(zone, new_rect), metadata,
            )

        self.assertFalse(result)
        self.assertEqual(zone.rect, old_rect)
        self.assertEqual(state.budget, 8_000_000 - initial_build.cost)
        proposal.assert_not_called()
        warning.assert_called_once()
        self.assertIn("already has a project under construction",
                      warning.call_args.args[1])

    def test_staff_actions_update_stats_and_salary(self):
        self.screen.hire_staff()
        self.assertEqual(self.screen.stat_values["staff"]["text"], "1 staff member")
        self.assertIn("$7,000", self.screen.staff_summary["text"])
        self.assertEqual(self.screen.stat_values["expenses"]["text"], "$92,188 per month")
        self.screen.fire_staff()
        self.assertEqual(self.screen.stat_values["staff"]["text"], "0 staff members")


class TitleBackgroundTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()

    def tearDown(self):
        self.root.destroy()

    def test_background_image_loads(self):
        from app import App, parse_args
        with tempfile.TemporaryDirectory() as tmp:
            app = App(self.root, saves_dir=Path(tmp))
            self.assertIsNotNone(app.screen._base_image)
            self.assertGreater(app.screen._base_image.width(), 1000)

    def test_light_theme_persists_and_title_text_stays_readable(self):
        from app import App, parse_args
        from game.saves import DEFAULT_SETTINGS, save_settings

        with tempfile.TemporaryDirectory() as tmp:
            settings = DEFAULT_SETTINGS.copy()
            settings["theme"] = "light"
            save_settings(settings, tmp)
            app = App(self.root, saves_dir=Path(tmp))

            self.assertEqual(app.settings["theme"], "light")
            self.assertEqual(theme.COLORS, theme.LIGHT)
            self.assertEqual(
                app.screen.canvas.itemcget(app.screen._title_item, "fill"),
                theme.DARK["text"],
            )
            self.assertEqual(
                app.screen.canvas.itemcget(app.screen._subtitle_item, "fill"),
                theme.DARK["text_muted"],
            )



class ClockAndStatsTests(unittest.TestCase):
    """Phase 2: live stats, the monthly clock, and Esc pause (validation cases 2-4)."""

    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()
        from app import App, parse_args
        self._tmp = tempfile.TemporaryDirectory()
        self.app = App(self.root, saves_dir=Path(self._tmp.name),
                       options=parse_args(["--population", "1000", "--skip-tutorial"]))
        self.app.show_game()
        self.screen = self.app.screen

    def tearDown(self):
        self.root.destroy()
        self._tmp.cleanup()

    def test_new_city_stats_have_units(self):
        s = self.screen
        self.assertEqual(s.stat_values["budget"]["text"], "$8,000,000")
        self.assertEqual(s.stat_values["happiness"]["text"], "100%")
        self.assertEqual(s.stat_values["population"]["text"], "1,000 people")
        self.assertEqual(s.stat_values["rate"]["text"], "+5.0% per month")
        self.assertEqual(s.stat_values["income"]["text"], "$83,000 per month")
        self.assertEqual(s.stat_values["jobs"]["text"], "500 of 504 jobs filled")
        self.assertEqual(s.stat_values["debt"]["text"], "$0")
        self.assertEqual(s.stat_values["expenses"]["text"], "$85,188 per month")
        self.assertEqual(s.stat_values["tier"]["text"], "Village")
        self.assertEqual(s.stat_values["staff"]["text"], "0 staff members")
        self.assertEqual(s.stat_preview_values["population"]["text"], "1,000 people")
        self.assertEqual(s.date_label["text"], "January, Year 1")

    def test_map_view_toggle_preserves_camera(self):
        from ui.map_iso import MapViewIso
        self.root.update_idletasks()
        original_view = self.screen.map_view
        original_view.scale = 18
        original_view.center_on(320, 320)
        camera = original_view.get_camera_state()

        self.screen.toggle_map_view()

        self.assertIsInstance(self.screen.map_view, MapViewIso)
        self.assertEqual(self.screen.map_view.get_camera_state(), camera)
        self.assertEqual(self.screen.map_view_toggle["text"], "2D View")

        self.screen.toggle_map_view()

        self.assertEqual(self.screen.map_view.get_camera_state(), camera)
        self.assertEqual(self.screen.map_view_toggle["text"], "3D View")

    def test_month_updates_screen(self):
        s = self.screen
        s.run_month()
        self.assertEqual(s.date_label["text"], "February, Year 1")
        self.assertEqual(s.stat_values["budget"]["text"], "$7,997,812")
        self.assertEqual(s.stat_values["population"]["text"], "1,050 people")

    def test_autosaves_every_twelve_months(self):
        self.screen.state.month_index = 11
        self.screen.run_month()
        self.assertTrue((Path(self._tmp.name) / "autosave.json").is_file())

    def test_autosave_setting_disables_monthly_autosave(self):
        self.app.settings["autosave_enabled"] = False
        self.screen.state.month_index = 11
        self.screen.run_month()
        self.assertFalse((Path(self._tmp.name) / "autosave.json").exists())

    def test_normal_speed_is_30_seconds(self):
        self.assertEqual(self.screen.seconds_per_month, 30)

    def test_clock_runs_month_when_due(self):
        s = self.screen
        s._month_deadline = 0  # pretend the month is over
        s._clock_tick()
        self.assertEqual(s.state.month_index, 1)

    def test_paused_clock_does_not_run_month(self):  # validation case 4
        s = self.screen
        s.toggle_pause()
        self.assertTrue(s.paused)
        self.assertTrue(s.paused_label.winfo_manager())
        s._month_deadline = 0
        s._clock_tick()
        self.assertEqual(s.state.month_index, 0)
        self.assertEqual(s.stat_values["budget"]["text"], "$8,000,000")

    def test_resume_keeps_time_left(self):
        s = self.screen
        s.pause()
        s._paused_remaining = 12.0  # 12 seconds were left when paused
        s.resume()
        import time
        left = s._month_deadline - time.monotonic()
        self.assertAlmostEqual(left, 12.0, delta=0.5)
        self.assertFalse(s.paused_label.winfo_manager())

    def test_menu_pauses_and_title_exit_autosaves(self):
        s = self.screen
        s.menu_button._on_click(None)
        self.assertTrue(s.paused)
        self.assertTrue(s._pause_window.winfo_exists())
        with patch("app.messagebox.askyesnocancel", return_value=False):
            self.app.return_to_title()
        self.assertIsNone(s._clock_job)
        self.assertTrue((Path(self._tmp.name) / "autosave.json").is_file())

    def test_quit_to_title_can_cancel_unsaved_changes_prompt(self):
        with patch("app.messagebox.askyesnocancel", return_value=None):
            self.assertFalse(self.app.return_to_title())
        self.assertIs(self.app.screen, self.screen)

    def test_quit_to_title_manual_save_completes_return(self):
        from ui.save_dialog import SaveSlotDialog
        from ui.title_screen import TitleScreen

        self.screen.menu_button._on_click(None)
        dialogs = []
        open_dialog = self.app.open_save_dialog

        def capture_dialog(*args, **kwargs):
            dialog = open_dialog(*args, **kwargs)
            dialogs.append(dialog)
            return dialog

        with patch("app.messagebox.askyesnocancel", return_value=True):
            with patch.object(self.app, "open_save_dialog", side_effect=capture_dialog):
                self.assertFalse(self.app.return_to_title())
        self.assertIsInstance(dialogs[0], SaveSlotDialog)

        with patch("ui.save_dialog.messagebox.showinfo"):
            dialogs[0]._save("slot1")

        self.assertIsInstance(self.app.screen, TitleScreen)
        self.assertTrue((Path(self._tmp.name) / "slot1.json").is_file())
        self.assertTrue((Path(self._tmp.name) / "autosave.json").is_file())

    def test_quit_to_title_respects_disabled_autosave(self):
        self.app.settings["autosave_enabled"] = False
        with patch("app.messagebox.askyesnocancel", return_value=False):
            self.app.return_to_title()
        self.assertFalse((Path(self._tmp.name) / "autosave.json").exists())

    def test_settings_apply_theme_and_keep_game_paused(self):
        from ui.map_iso import MapViewIso
        from ui.settings_dialog import SettingsDialog

        self.screen.menu_button._on_click(None)
        dialog = SettingsDialog(self.screen._pause_window, self.app)
        dialog.theme_choice.set("light")
        dialog.map_view_choice.set("3d")
        dialog.autosave_choice.set(False)
        dialog._save()
        self.root.update_idletasks()

        self.assertEqual(self.app.settings["theme"], "light")
        self.assertEqual(self.app.settings["default_map_view"], "3d")
        self.assertFalse(self.app.settings["autosave_enabled"])
        self.assertEqual(theme.COLORS, theme.LIGHT)
        self.assertTrue(self.app.screen.paused)
        self.assertIsInstance(self.app.screen.map_view, MapViewIso)
        self.assertTrue((Path(self._tmp.name) / "settings.json").is_file())


class FastOptionTests(unittest.TestCase):
    def test_fast_is_2_seconds(self):
        from app import parse_args, FAST_SECONDS_PER_MONTH
        self.assertTrue(parse_args(["--fast"]).fast)
        self.assertEqual(FAST_SECONDS_PER_MONTH, 2)

    def test_negative_population_rejected(self):
        from app import parse_args
        import contextlib, io
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            parse_args(["--population", "-5"])


if __name__ == "__main__":
    unittest.main()
