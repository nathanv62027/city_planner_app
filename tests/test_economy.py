"""Jobs, taxes, demand, bonds, and budget pressure.

Covers spec.md validation cases 9 (income), 27 (jobs and taxes), 28 (RCI
demand), 29 (tax rate), 30 (bonds), and 31 (budget pressure).
"""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path

from game import bonds, catalog, construction, economy, sim
from game.citymap import CELL_ACRES, CityMap
from game.saves import load_game, save_game
from game.state import GameState, new_game


def city(residential=0, commercial=0, industrial=0):
    """A city map with finished zones of the given number of cells (1 row each)."""
    city_map = CityMap()
    for row, (kind, cells) in enumerate(
            (("residential", residential), ("commercial", commercial),
             ("industrial", industrial))):
        if cells:
            city_map.add_zone(kind, (10, 10 + row * 3, cells, 1))
    return city_map


class JobsAndTaxesTests(unittest.TestCase):
    def test_jobs_come_from_finished_commercial_and_industrial_cells(self):
        city_map = city(commercial=10, industrial=10)
        self.assertEqual(economy.job_capacity(city_map), 10 * 22 + 10 * 15)
        city_map.zones[0].under_construction = True
        self.assertEqual(economy.job_capacity(city_map), 10 * 15)

    def test_half_of_residents_work(self):
        state = GameState(population=1_000, city_map=city(residential=40, commercial=10))
        work = economy.employment(state)
        self.assertEqual((work.workers, work.jobs, work.filled), (500, 220, 220))
        self.assertEqual(work.unemployed, 280)
        self.assertAlmostEqual(work.pct_unemployed, 56.0)

    def test_empty_jobs_pay_no_business_tax(self):
        state = GameState(population=100, city_map=city(residential=4, commercial=10))
        work = economy.employment(state)
        self.assertEqual((work.filled, work.empty), (50, 170))
        taxes = economy.tax_income(state)
        self.assertEqual(taxes.property_tax, 100 * 18)
        self.assertEqual(taxes.business_tax, 50 * 130)

    def test_only_housed_residents_pay_property_tax(self):
        state = GameState(population=1_000, city_map=city(residential=20))   # homes for 500
        self.assertEqual(economy.tax_income(state).property_tax, 500 * 18)

    def test_homes_pay_less_than_their_upkeep_and_jobs_pay_more(self):
        # One residential cell: 25 residents' property tax vs. its upkeep.
        home_upkeep = catalog.zone_option("residential", CELL_ACRES).cost * sim.UPKEEP_RATE
        self.assertLess(25 * economy.PROPERTY_TAX_PER_RESIDENT, home_upkeep)
        shop_upkeep = catalog.zone_option("commercial", CELL_ACRES).cost * sim.UPKEEP_RATE
        self.assertGreater(22 * economy.BUSINESS_TAX_PER_JOB, shop_upkeep)

    def test_unemployment_lowers_happiness(self):
        state = GameState(population=1_000, city_map=city(residential=40))   # no jobs
        self.assertEqual(economy.unemployment_penalty(state), 50.0)
        self.assertAlmostEqual(sim.current_happiness(state), 50.0)

    def test_tax_rate_scales_income_and_happiness(self):
        state = GameState(population=1_000, city_map=city(residential=40, commercial=25))
        standard = economy.tax_income(state).total
        state.tax_rate = 150
        self.assertAlmostEqual(economy.tax_income(state).total, standard * 1.5)
        self.assertAlmostEqual(sim.current_happiness(state), 100 - 15)
        state.tax_rate = 80
        self.assertAlmostEqual(economy.tax_income(state).total, standard * 0.8)
        self.assertEqual(economy.tax_happiness_effect(80), -6)
        self.assertEqual(economy.clamp_tax_rate(200), 150)
        self.assertEqual(economy.clamp_tax_rate(12), 50)
        self.assertEqual(economy.clamp_tax_rate(103), 105)

    def test_starter_town_employs_everyone_up_to_1000_people(self):
        state = new_game(population=1_000)
        self.assertEqual(economy.employment(state).unemployed, 0)
        self.assertEqual(state.happiness, 100.0)


class DemandTests(unittest.TestCase):
    def test_jobless_city_demands_jobs_not_homes(self):
        state = GameState(population=1_000, city_map=city(residential=60))
        demand = economy.demand(state)
        self.assertGreater(demand["commercial"], 0.9)
        self.assertGreater(demand["industrial"], 0.9)
        self.assertLess(demand["residential"], 0)

    def test_empty_jobs_demand_homes(self):
        state = GameState(population=200, city_map=city(residential=8, commercial=20, industrial=20))
        demand = economy.demand(state)
        self.assertGreater(demand["residential"], 0.5)
        self.assertLess(demand["commercial"], 0)
        self.assertLess(demand["industrial"], 0)

    def test_values_stay_between_minus_one_and_one(self):
        for state in (GameState(population=0, city_map=CityMap()),
                      GameState(population=50_000, city_map=city(residential=1))):
            for value in economy.demand(state).values():
                self.assertGreaterEqual(value, -1)
                self.assertLessEqual(value, 1)


class BondTests(unittest.TestCase):
    def test_monthly_payment_math(self):
        # $1,000,000 over 10 years at 4% per year: about $10,125 per month.
        self.assertAlmostEqual(bonds.monthly_payment(1_000_000, 0.04, 10), 10_124.5, delta=1)
        self.assertAlmostEqual(bonds.total_interest(1_000_000, 0.04, 10), 214_942, delta=10)

    def test_issue_adds_money_and_payments_repay_it(self):
        state = new_game(population=1_000)
        budget = state.budget
        bond = bonds.issue_bond(state, 2_000_000, 10)
        self.assertIsNotNone(bond)
        self.assertEqual(state.budget, budget + 2_000_000)
        self.assertEqual(bonds.debt_owed(state), 2_000_000)
        expenses = sim.city_expenses(state)
        self.assertAlmostEqual(
            expenses - sim.monthly_expenses(state.infrastructure, state.staff),
            bond.monthly_payment)
        sim.advance_month(state)
        self.assertLess(bond.balance, 2_000_000)
        self.assertEqual(bond.months_remaining, 119)
        for _ in range(119):
            bonds.make_payments(state)
        self.assertEqual(state.bonds, [])

    def test_debt_limit_is_ten_years_of_tax_income(self):
        state = new_game(population=1_000)
        self.assertAlmostEqual(bonds.debt_limit(state), 83_000 * 120)
        self.assertTrue(bonds.can_issue(state, 5_000_000))
        self.assertIsNotNone(bonds.issue_bond(state, 5_000_000, 20))
        self.assertFalse(bonds.can_issue(state, 5_000_000))   # $10M owed > $9.96M limit
        self.assertIsNone(bonds.issue_bond(state, 5_000_000, 10))
        self.assertIsNone(bonds.issue_bond(state, 1_000_000, 15))   # not an offered term

    def test_bonds_and_tax_rate_are_saved(self):
        state = new_game(population=1_000)
        state.tax_rate = 120
        bonds.issue_bond(state, 1_000_000, 20)
        with tempfile.TemporaryDirectory() as tmp:
            save_game(state, "slot1", Path(tmp))
            loaded = load_game("slot1", Path(tmp))
        self.assertEqual(loaded.tax_rate, 120)
        self.assertEqual(loaded.bonds, state.bonds)
        self.assertIsInstance(loaded.bonds[0], bonds.Bond)


class BudgetPressureTests(unittest.TestCase):
    """The playtest found the budget could not run out; these keep it honest."""

    def test_starting_budget_is_8_million(self):
        self.assertEqual(new_game(population=500).budget, 8_000_000)

    def test_idle_starter_town_does_not_get_rich(self):
        state = new_game(population=550)
        for _ in range(15 * 12):
            sim.advance_month(state)
        # Roughly break-even for 15 years (before things wear out).
        self.assertLess(state.budget, 8_000_000 * 1.2)

    def test_building_only_homes_loses_money(self):
        state = new_game(population=550)
        slot = 0
        for month in range(10 * 12):
            if month % 12 == 0:
                zone = state.city_map.add_zone("residential", (20 + slot * 8, 20, 6, 4))
                slot += 1
                construction.start_project(
                    state, catalog.zone_option("residential", 24 * CELL_ACRES),
                    "zone", zone.id, zone.x, zone.y)
            sim.advance_month(state)
        self.assertLess(state.budget, 0)


class EconomyScreenTests(unittest.TestCase):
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

    def test_stats_show_jobs_demand_income_split_and_debt(self):
        s = self.screen
        self.assertEqual(s.stat_values["jobs"]["text"], "500 of 504 jobs filled")
        self.assertIn("4 jobs empty", s.stat_notes["jobs"]["text"])
        self.assertIn("Homes (property tax): $18,000", s.stat_notes["income"]["text"])
        self.assertIn("Jobs (business tax): $65,000", s.stat_notes["income"]["text"])
        self.assertEqual(s.stat_values["debt"]["text"], "$0")
        self.assertIn("No bonds", s.stat_notes["debt"]["text"])
        self.assertEqual(set(s.demand_levels), {"residential", "commercial", "industrial"})
        self.assertTrue(all(label["text"] for label in s.demand_levels.values()))

    def test_tax_buttons_change_rate_income_and_note(self):
        s = self.screen
        s.change_tax_rate(+1)
        self.assertEqual(s.state.tax_rate, 105)
        self.assertEqual(s.tax_value["text"], "105%")
        self.assertIn("happiness −1.5 points", s.tax_note["text"])
        self.assertEqual(s.stat_values["income"]["text"], "$87,150 per month")
        s.set_tax_rate(50)
        self.assertFalse(s.tax_down_button.enabled)
        self.assertIn("happiness +15 points", s.tax_note["text"])
        s.set_tax_rate(150)
        self.assertFalse(s.tax_up_button.enabled)

    def test_borrowing_a_bond_from_the_panel(self):
        s = self.screen
        s.select_bond = lambda: (2_000_000, 10)
        bond = s.open_bond_dialog()
        self.assertIsNotNone(bond)
        self.assertEqual(s.stat_values["budget"]["text"], "$10,000,000")
        self.assertEqual(s.stat_values["debt"]["text"], "$2,000,000")
        self.assertIn("Bond payments", s.stat_notes["expenses"]["text"])
        s.select_bond = lambda: None          # Cancel changes nothing
        self.assertIsNone(s.open_bond_dialog())
        self.assertEqual(len(s.state.bonds), 1)

    def test_bond_dialog_summary_text(self):
        from ui.bond_dialog import bond_summary
        text, allowed = bond_summary(self.screen.state, 1_000_000, 10)
        self.assertTrue(allowed)
        self.assertIn("$10,125 per month for 10 years", text)
        self.assertIn("Total interest:", text)
        _text, allowed = bond_summary(self.screen.state, 10_000_000, 20)
        self.assertFalse(allowed)       # $10M > $9.96M debt limit

    def test_stats_panel_scrolls(self):
        self.assertIs(self.screen.stat_values["staff"].master.master, self.screen.stats_scroll.inner)


if __name__ == "__main__":
    unittest.main()
