"""Build/Cancel interaction for the construction proposal dialog."""

import tkinter as tk
import unittest

from game.catalog import ProjectOption
from ui.project_dialog import choose_project
from ui.widgets import FlatButton


class ProjectDialogTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        self.root.withdraw()

    def tearDown(self):
        self.root.destroy()

    def test_build_returns_selected_option(self):
        option = ProjectOption(
            "asphalt", "Asphalt road", 100, 100, 3, 180, "asphalt_road")

        def find_build_button(widget):
            for child in widget.winfo_children():
                if isinstance(child, FlatButton) and child["text"] == "Build":
                    return child
                found = find_build_button(child)
                if found is not None:
                    return found
            return None

        def click_build():
            for child in self.root.winfo_children():
                if isinstance(child, tk.Toplevel):
                    button = find_build_button(child)
                    if button is not None:
                        button._on_click(None)
                        return
            self.fail("Build button was not created")

        self.root.after(100, click_build)
        selected = choose_project(
            self.root, "Project proposal", "Build the road?", [option], 1_000, 0)
        self.assertIs(selected, option)

    def test_build_is_disabled_when_project_exceeds_budget(self):
        option = ProjectOption(
            "asphalt", "Asphalt road", 100, 100, 3, 180, "asphalt_road")

        def find_widget(widget, widget_type, text):
            for child in widget.winfo_children():
                if isinstance(child, widget_type) and child["text"] == text:
                    return child
                found = find_widget(child, widget_type, text)
                if found is not None:
                    return found
            return None

        def inspect_and_cancel():
            dialog = next(
                child for child in self.root.winfo_children()
                if isinstance(child, tk.Toplevel)
            )
            build = find_widget(dialog, FlatButton, "Build")
            def find_status(widget):
                for child in widget.winfo_children():
                    if isinstance(child, tk.Label) and "$100" in child["text"]:
                        return child
                    found = find_status(child)
                    if found is not None:
                        return found
                return None

            status = find_status(dialog)
            self.assertFalse(build.enabled)
            self.assertIn("$100", status["text"])
            cancel = find_widget(dialog, FlatButton, "Cancel")
            cancel._on_click(None)

        self.root.after(100, inspect_and_cancel)
        selected = choose_project(
            self.root, "Project proposal", "Build the road?", [option], 50, 0)
        self.assertIsNone(selected)


if __name__ == "__main__":
    unittest.main()
