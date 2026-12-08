"""Tests for civil-term glossary matching and hover tooltip lifecycle."""

import tkinter as tk
import unittest

from ui.tooltips import bind_term_tooltip, tooltip_text


class TooltipTests(unittest.TestCase):
    def test_glossary_matches_terms_without_case_sensitivity(self):
        storm_tip = tooltip_text("Repair the STORM SEWER")
        sewer_tip = tooltip_text("Sewer pipe replacement")

        self.assertIn("rainwater", storm_tip)
        self.assertIn("wastewater", sewer_tip)
        self.assertIsNone(tooltip_text("A generic map label"))

    def test_hover_tooltip_can_be_shown_and_dismissed(self):
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        root.withdraw()
        label = tk.Label(root, text="Asphalt resurfacing")
        label.pack()
        root.update_idletasks()
        tooltip = bind_term_tooltip(label, label["text"])

        self.assertIsNotNone(tooltip)
        tooltip.show()
        root.update_idletasks()
        self.assertTrue(tooltip.window.winfo_exists())
        tooltip.hide()
        self.assertIsNone(tooltip.window)
        root.destroy()


if __name__ == "__main__":
    unittest.main()
