"""In-game screen (spec.md: SCREENS).

Layout: a top bar, then three columns: city actions (1/4 width), city map
(1/2 width), and city statistics (1/4 width).

Either side panel can be collapsed to give the map more room. A collapsed
panel becomes a small preview card floating on the map: the to-do card shows
the main task, the statistics card shows budget, happiness, and population.
Clicking a preview card opens the panel again.

The game clock (spec.md: Time) runs here: one month passes every 30 seconds
(2 seconds with --fast).
"""

import math
import time
import tkinter as tk
from tkinter import messagebox

from game import bonds, catalog, construction, economy, growth, sim, todo, tutorial, units
from game.citymap import RESIDENTS_PER_CELL
from game.citymap import CELL_ACRES, CELL_MILES
from ui import theme
from ui.map_2d import MapView2D
from ui.map_iso import MapViewIso
from ui.bond_dialog import choose_bond
from ui.project_dialog import choose_project
from ui.tooltips import bind_term_tooltip
from ui.widgets import FlatButton, RoundedPanel, ScrollArea, center_window, dark_scrollbar

TOP_BAR_HEIGHT = 52     # pixels
CAPACITY_BAR_HEIGHT = 6  # pixels
# Game speed buttons in the top bar: (speed multiplier, label). At 2x a month
# takes half as long (15 seconds instead of 30).
GAME_SPEEDS = [(0.5, "½×"), (1, "1×"), (2, "2×"), (3, "3×")]
# Stats with a small explanation line under the value.
STAT_NOTES = ("jobs", "income", "expenses", "debt")
# RCI demand meter rows: (zone kind, label).
DEMAND_ROWS = [("residential", "Homes (R)"), ("commercial", "Shops (C)"),
               ("industrial", "Industry (I)")]
DEMAND_BAR_HEIGHT = 8   # pixels
PREVIEW_MARGIN = 12     # pixels between a preview card and the map edge
PREVIEW_WIDTH = 240     # pixels
CLOCK_TICK_MS = 200     # milliseconds between clock checks

# Statistics panel rows: (key, label). Each value is shown with its unit.
STAT_ROWS = [
    ("budget", "Budget remaining"),
    ("happiness", "Happiness"),
    ("population", "Population"),
    ("capacity", "Housing capacity"),
    ("jobs", "Jobs"),
    ("demand", "Demand"),
    ("rate", "Population growth rate"),
    ("income", "Monthly income"),
    ("expenses", "Monthly expenses"),
    ("debt", "Debt"),
    ("tier", "City tier"),
    ("staff", "Public works staff"),
]
# The main statistics shown on the collapsed preview card: (key, short label).
PREVIEW_STATS = [
    ("budget", "Budget"),
    ("happiness", "Happiness"),
    ("population", "Population"),
    ("capacity", "Housing"),
]
NO_VALUE = "—"  # em dash shown until a value exists
ARROW_LEFT = "❮"   # collapse toward the left / open to the left
ARROW_RIGHT = "❯"  # collapse toward the right / open to the right


class GameScreen(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=theme.COLORS["bg"])
        self.app = app
        self.state = app.state
        self.todo_collapsed = False
        self.stats_collapsed = False
        # Game speed is kept on the app so it survives screen rebuilds (e.g. a
        # theme change); it is not part of the saved city.
        self.base_seconds_per_month = app.seconds_per_month
        self.speed = getattr(app, "game_speed", 1)
        self._build_top_bar()
        self._build_body()
        self._build_previews()
        self._build_tutorial_card()
        self.set_todo_summary(None, 0)
        self._apply_layout()
        self.refresh_stats()
        self.refresh_todos()

        # Game clock
        self.paused = False
        self._month_deadline = time.monotonic() + self.seconds_per_month
        self._paused_remaining = None
        self._clock_job = None
        self._pause_window = None
        self._pause_overlay = None
        self._esc_binding = app.root.bind("<Escape>", lambda _e: self.open_pause_menu(), add="+")
        self._view_key_bindings = [
            (sequence, app.root.bind(sequence, lambda _e: self.toggle_map_view(), add="+"))
            for sequence in ("<KeyPress-v>", "<KeyPress-V>")
        ]
        self._clock_tick()

    # Top bar ------------------------------------------------------------
    def _build_top_bar(self):
        c = theme.COLORS
        bar = tk.Frame(self, bg=c["panel"], height=TOP_BAR_HEIGHT,
                       highlightthickness=1, highlightbackground=c["border"])
        bar.pack(side="top", fill="x")
        bar.pack_propagate(False)

        self.menu_button = FlatButton(bar, "☰  Menu", command=self.open_pause_menu,
                                      primary=False, size=12)
        self.menu_button.pack(side="left", padx=theme.PAD_SMALL, pady=theme.PAD_SMALL)

        self.date_label = tk.Label(bar, text=self.state.date_text, font=theme.font(14, "bold"),
                                   bg=c["panel"], fg=c["text"])
        self.date_label.pack(side="left", padx=theme.PAD)

        # "Next month in 42 seconds", or the paused notice.
        # Fixed width so the speed buttons beside it don't shift as digits change.
        self.countdown_label = tk.Label(bar, text="", font=theme.font(12), width=28,
                                        anchor="w", bg=c["panel"], fg=c["text_muted"])
        self.countdown_label.pack(side="left")
        self.paused_label = tk.Label(bar, text="Paused  •  resume from Menu",
                                     font=theme.font(12, "bold"), bg=c["accent"], fg="#ffffff",
                                     padx=theme.PAD_SMALL, pady=2)

        # Game speed: ½×, 1×, 2×, 3× (right of the countdown).
        self.speed_frame = tk.Frame(bar, bg=c["panel"])
        self.speed_frame.pack(side="left", padx=(theme.PAD, 0))
        tk.Label(self.speed_frame, text="Speed", font=theme.font(11), bg=c["panel"],
                 fg=c["text_muted"]).pack(side="left", padx=(0, 6))
        self.speed_buttons = {}
        for speed, label in GAME_SPEEDS:
            button = FlatButton(self.speed_frame, label,
                                command=lambda value=speed: self.set_speed(value),
                                primary=speed == self.speed, size=11)
            button.configure(padx=10, pady=2)
            button.pack(side="left", padx=1)
            self.speed_buttons[speed] = button

    # Three columns --------------------------------------------------------
    def _build_body(self):
        c = theme.COLORS
        self.body = tk.Frame(self, bg=c["bg"])
        self.body.pack(side="top", fill="both", expand=True)
        self.body.rowconfigure(0, weight=1)

        # To-do list (left). The arrow collapses it toward the left edge.
        self.todo_panel, self.todo_collapse_button = self._panel(
            "City Actions", ARROW_LEFT, self.collapse_todo, button_side="right")
        todo_content = self.todo_panel.content
        self.todo_actions = tk.Frame(todo_content, bg=theme.COLORS["panel"])
        self.todo_actions.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD_SMALL))
        self.hire_staff_button = FlatButton(
            self.todo_actions, "Hire staff", command=self.hire_staff, primary=True, size=10)
        self.hire_staff_button.pack(side="left", expand=True, fill="x", padx=(0, 3))
        bind_term_tooltip(self.hire_staff_button, "public works staff")
        self.fire_staff_button = FlatButton(
            self.todo_actions, "Fire staff", command=self.fire_staff, primary=False, size=10)
        self.fire_staff_button.pack(side="left", expand=True, fill="x", padx=(3, 0))
        bind_term_tooltip(self.fire_staff_button, "public works staff")
        self.staff_summary = tk.Label(
            todo_content, text="", font=theme.font(10), bg=theme.COLORS["panel"],
            fg=theme.COLORS["text_muted"], anchor="w",
        )
        self.staff_summary.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD_SMALL))
        self.staff_summary.configure(justify="left")
        todo_content.bind("<Configure>", lambda e: self.staff_summary.configure(
            wraplength=max(e.width - 2 * theme.PAD - 4, 80)), add="+")
        self._build_budget_tools(todo_content)
        self.todo_canvas = tk.Canvas(
            todo_content, bg=theme.COLORS["panel"], highlightthickness=0)
        self.todo_scrollbar = dark_scrollbar(todo_content, self.todo_canvas.yview)
        self.todo_canvas.configure(yscrollcommand=self._on_todo_scroll_set)
        self.todo_canvas.pack(side="left", fill="both", expand=True)
        self.todo_items = tk.Frame(self.todo_canvas, bg=theme.COLORS["panel"])
        self.todo_window = self.todo_canvas.create_window(
            (0, 0), window=self.todo_items, anchor="nw")
        self.todo_items.bind(
            "<Configure>",
            lambda _event: self.todo_canvas.configure(
                scrollregion=self.todo_canvas.bbox("all")),
        )
        self.todo_canvas.bind(
            "<Configure>",
            lambda event: self.todo_canvas.itemconfigure(self.todo_window, width=event.width),
        )
        self.todo_placeholder = self._muted_text(
            self.todo_items, "No infrastructure needs right now.")

        # Map (center): the 2D editing view (spec.md: MAP VIEWS)
        self.map_canvas = tk.Canvas(self.body, bg=c["map_bg"], highlightthickness=0)
        self.map_canvas.grid(row=0, column=1, sticky="nsew")
        self.map_view_mode = self.app.settings["default_map_view"]
        self.map_view = self._create_map_view(self.map_view_mode)
        self.map_view_toggle = FlatButton(
            self.map_canvas, "3D View" if self.map_view_mode == "2d" else "2D View",
            command=self.toggle_map_view, primary=False, size=10,
        )
        self.map_view_toggle.place(relx=0.5, rely=1.0, y=-theme.PAD_SMALL, anchor="s")

        # Statistics (right). The arrow collapses it toward the right edge.
        self.stats_panel, self.stats_collapse_button = self._panel(
            "City Statistics", ARROW_RIGHT, self.collapse_stats, button_side="left")
        # The list of stats scrolls when it is taller than the window.
        self.stats_scroll = ScrollArea(self.stats_panel.content, bg=c["panel"])
        self.stats_scroll.pack(fill="both", expand=True, pady=(0, theme.PAD_SMALL))
        stats_content = self.stats_scroll.inner
        self.stat_values = {}
        self.stat_notes = {}
        for key, label in STAT_ROWS:
            row = tk.Frame(stats_content, bg=c["panel_alt"])
            row.pack(fill="x", padx=theme.PAD, pady=3)
            title = tk.Label(row, text=label, font=theme.font(11), bg=c["panel_alt"],
                             fg=c["text_muted"], anchor="w")
            title.pack(fill="x", padx=theme.PAD_SMALL, pady=(6, 0))
            if key == "demand":
                bind_term_tooltip(title, "demand")
                self._build_demand_meter(row)
                continue
            value = tk.Label(row, text=NO_VALUE, font=theme.font(15, "bold"), bg=c["panel_alt"],
                             fg=c["text"], anchor="w")
            value.pack(fill="x", padx=theme.PAD_SMALL, pady=(0, 6))
            self.stat_values[key] = value
            if key == "capacity":
                self._build_capacity_bar(row)
            elif key in STAT_NOTES:
                self.stat_notes[key] = self._wrapping_note(row)
            if key in ("jobs", "debt"):
                bind_term_tooltip(title, {"jobs": "unemployment", "debt": "municipal bond"}[key])

    def _on_todo_scroll_set(self, first, last):
        """Show the task list's scrollbar only when the tasks don't all fit."""
        if float(first) <= 0.0 and float(last) >= 1.0:
            self.todo_scrollbar.pack_forget()
        elif not self.todo_scrollbar.winfo_manager():
            self.todo_scrollbar.pack(side="right", fill="y", before=self.todo_canvas)
        self.todo_scrollbar.set(first, last)

    def _build_budget_tools(self, parent):
        """Tax rate (− / +) and borrowing with a bond, under the staff buttons."""
        c = theme.COLORS
        tools = tk.Frame(parent, bg=c["panel"])
        tools.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD_SMALL))
        tax_row = tk.Frame(tools, bg=c["panel"])
        tax_row.pack(fill="x")
        tax_title = tk.Label(tax_row, text="Tax rate", font=theme.font(11, "bold"),
                             bg=c["panel"], fg=c["text"])
        tax_title.pack(side="left")
        bind_term_tooltip(tax_title, "tax rate")
        self.tax_up_button = FlatButton(tax_row, "+", command=lambda: self.change_tax_rate(1),
                                        primary=False, size=11)
        self.tax_up_button.configure(padx=8, pady=0)
        self.tax_up_button.pack(side="right")
        self.tax_value = tk.Label(tax_row, text="", font=theme.font(11, "bold"), width=5,
                                  bg=c["panel"], fg=c["text"])
        self.tax_value.pack(side="right")
        self.tax_down_button = FlatButton(tax_row, "−", command=lambda: self.change_tax_rate(-1),
                                          primary=False, size=11)
        self.tax_down_button.configure(padx=8, pady=0)
        self.tax_down_button.pack(side="right")
        self.tax_note = tk.Label(tools, text="", font=theme.font(10), bg=c["panel"],
                                 fg=c["text_muted"], anchor="w", justify="left")
        self.tax_note.pack(fill="x", pady=(2, 4))
        tools.bind("<Configure>", lambda e: self.tax_note.configure(
            wraplength=max(e.width - 4, 80)), add="+")
        self.bond_button = FlatButton(tools, "Borrow with a bond…", command=self.open_bond_dialog,
                                      primary=False, size=10)
        self.bond_button.pack(fill="x")
        bind_term_tooltip(self.bond_button, "municipal bond")

    def _refresh_budget_tools(self):
        s = self.state
        self.tax_value.configure(text=units.percent(s.tax_rate))
        effect = economy.tax_happiness_effect(s.tax_rate)
        if effect > 0:
            note = f"Above standard: happiness −{effect:g} points (slower growth)"
        elif effect < 0:
            note = f"Below standard: happiness +{-effect:g} points (faster growth)"
        else:
            note = "Standard rate: no effect on happiness"
        self.tax_note.configure(text=note)
        self.tax_down_button.set_enabled(s.tax_rate > economy.TAX_RATE_MIN)
        self.tax_up_button.set_enabled(s.tax_rate < economy.TAX_RATE_MAX)

    def change_tax_rate(self, steps):
        """Raise (+1) or lower (−1) the tax rate by one step (5%)."""
        self.set_tax_rate(self.state.tax_rate + steps * economy.TAX_RATE_STEP)

    def set_tax_rate(self, rate):
        self.state.tax_rate = economy.clamp_tax_rate(rate)
        self.refresh_stats()

    def select_bond(self):
        return choose_bond(self, self.state)

    def open_bond_dialog(self):
        """Ask which bond to take; borrowing adds the money to the budget now."""
        choice = self.select_bond()
        if choice is None:
            return None
        bond = bonds.issue_bond(self.state, *choice)
        if bond is None:
            messagebox.showwarning("Bond not issued",
                                   "That bond would go over the city's debt limit.", parent=self)
        self.refresh_stats()
        return bond

    def _wrapping_note(self, row):
        """A small muted line under a stat value that wraps to the row's width."""
        c = theme.COLORS
        note = tk.Label(row, text="", font=theme.font(10), bg=c["panel_alt"],
                        fg=c["text_muted"], anchor="w", justify="left")
        note.pack(fill="x", padx=theme.PAD_SMALL, pady=(0, 6))
        row.bind("<Configure>", lambda e: note.configure(
            wraplength=max(e.width - 2 * theme.PAD_SMALL - 4, 80)), add="+")
        return note

    def _build_demand_meter(self, row):
        """The RCI meter: what the city needs more of (bar to the right) or has
        too much of (bar to the left)."""
        c = theme.COLORS
        self.demand_bars = {}
        self.demand_levels = {}
        self._demand_values = {kind: 0.0 for kind, _label in DEMAND_ROWS}
        for kind, label in DEMAND_ROWS:
            line = tk.Frame(row, bg=c["panel_alt"])
            line.pack(fill="x", padx=theme.PAD_SMALL, pady=1)
            tk.Label(line, text=label, font=theme.font(10, "bold"), bg=c["panel_alt"],
                     fg=c[kind] if kind != "park" else c["text"], width=10,
                     anchor="w").pack(side="left")
            level = tk.Label(line, text="", font=theme.font(10), bg=c["panel_alt"],
                             fg=c["text_muted"], width=9, anchor="e")
            level.pack(side="right")
            bar = tk.Canvas(line, height=DEMAND_BAR_HEIGHT, bg=c["land"], highlightthickness=0)
            bar.pack(side="left", fill="x", expand=True, padx=4)
            bar.bind("<Configure>", lambda _e, k=kind: self._draw_demand_bar(k))
            self.demand_bars[kind] = bar
            self.demand_levels[kind] = level
        tk.Frame(row, bg=c["panel_alt"], height=6).pack()

    def _draw_demand_bar(self, kind):
        c = theme.COLORS
        bar = self.demand_bars[kind]
        bar.delete("all")
        width = bar.winfo_width()
        if width <= 1:
            return
        middle = width / 2
        value = self._demand_values[kind]
        end = middle + value * middle
        color = c["good"] if value > 0 else c["text_muted"]
        if abs(value) > 0.01:
            bar.create_rectangle(min(middle, end), 0, max(middle, end), DEMAND_BAR_HEIGHT,
                                 fill=color, outline="")
        bar.create_line(middle, 0, middle, DEMAND_BAR_HEIGHT, fill=c["text_muted"])

    def _build_capacity_bar(self, row):
        """A thin bar under the housing capacity: how full the city's homes are."""
        c = theme.COLORS
        self.capacity_bar = tk.Canvas(row, height=CAPACITY_BAR_HEIGHT, bg=c["land"],
                                      highlightthickness=0)
        self.capacity_bar.pack(fill="x", padx=theme.PAD_SMALL, pady=(0, 4))
        self.capacity_bar.bind("<Configure>", lambda _e: self._draw_capacity_bar())
        self.capacity_note = tk.Label(row, text="", font=theme.font(10), bg=c["panel_alt"],
                                      fg=c["text_muted"], anchor="w", justify="left")
        self.capacity_note.pack(fill="x", padx=theme.PAD_SMALL, pady=(0, 6))
        row.bind("<Configure>", lambda e: self.capacity_note.configure(
            wraplength=max(e.width - 2 * theme.PAD_SMALL - 4, 80)), add="+")
        self._capacity_fill = 0.0
        self._capacity_color = c["accent"]

    def _draw_capacity_bar(self):
        bar = self.capacity_bar
        bar.delete("all")
        width = bar.winfo_width()
        if width > 1 and self._capacity_fill > 0:
            bar.create_rectangle(0, 0, width * min(1.0, self._capacity_fill),
                                 CAPACITY_BAR_HEIGHT, fill=self._capacity_color, outline="")

    def _create_map_view(self, mode, camera=None):
        if mode == "3d":
            return MapViewIso(
                self.map_canvas, self.state.city_map,
                on_need_select=self._select_need, camera=camera,
                population=self.state.population,
                projects_provider=lambda: self.state.projects,
            )
        return MapView2D(
            self.map_canvas, self.state.city_map, on_change=self.on_map_change,
            on_project=self._on_map_project, on_need_select=self._select_need,
            camera=camera, projects_provider=lambda: self.state.projects,
        )

    def toggle_map_view(self):
        """Switch map renderers while keeping the same world center and zoom."""
        previous = self.map_view
        camera = previous.get_camera_state()
        needs = previous.needs
        selected = previous.selected
        selected_need_id = getattr(previous, "_selected_need_id", None)
        top_right_inset = previous.top_right_inset
        previous.destroy()

        self.map_view_mode = "3d" if self.map_view_mode == "2d" else "2d"
        self.map_view = self._create_map_view(self.map_view_mode, camera)
        self.map_view.selected = selected
        self.map_view._selected_need_id = selected_need_id
        self.map_view.set_needs(needs)
        self.map_view.set_top_right_inset(top_right_inset)
        self.map_view_toggle.configure(
            text="3D View" if self.map_view_mode == "2d" else "2D View")

    def _panel(self, title, arrow, command, button_side):
        """A side panel with a title and a collapse arrow button."""
        c = theme.COLORS
        panel = RoundedPanel(self.body, bg=c["panel"], border=c["border"])
        header = tk.Frame(panel.content, bg=c["panel"])
        header.pack(fill="x", padx=theme.PAD, pady=(theme.PAD, theme.PAD_SMALL))
        button = FlatButton(header, arrow, command=command, primary=False, size=13)
        button.configure(padx=10, pady=2)
        button.pack(side=button_side)
        tk.Label(header, text=title, font=theme.font(15, "bold"), bg=c["panel"],
                 fg=c["text"], anchor="w").pack(side="left", fill="x", expand=True,
                                                padx=(theme.PAD_SMALL if button_side == "left" else 0, 0))
        return panel, button

    def _muted_text(self, parent, text):
        c = theme.COLORS
        label = tk.Label(parent, text=text, font=theme.font(12), bg=c["panel"],
                         fg=c["text_muted"], anchor="w", justify="left")
        label.pack(fill="x", padx=theme.PAD)
        # Wrap the text to the panel's width as it resizes.
        parent.bind("<Configure>", lambda e: label.configure(wraplength=max(e.width - 2 * theme.PAD - 8, 50)),
                    add="+")
        return label

    # Preview cards (shown on the map when a panel is collapsed) ---------------
    def _build_previews(self):
        c = theme.COLORS
        card_bg = c["panel_alt"]

        # To-do preview: the main task and how many tasks are waiting.
        self.todo_preview = self._preview_card("City Actions", ARROW_RIGHT)
        self.todo_preview_task = tk.Label(self.todo_preview, font=theme.font(12, "bold"), bg=card_bg,
                                          fg=c["text"], anchor="w", justify="left",
                                          wraplength=PREVIEW_WIDTH - 2 * theme.PAD)
        self.todo_preview_task.pack(fill="x", padx=theme.PAD, pady=(0, 2))
        self.todo_preview_count = tk.Label(self.todo_preview, font=theme.font(11), bg=card_bg,
                                           fg=c["text_muted"], anchor="w")
        self.todo_preview_count.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD_SMALL + 4))
        self._make_clickable(self.todo_preview, self.expand_todo)

        # Statistics preview: budget, happiness, population.
        self.stats_preview = self._preview_card("City Statistics", ARROW_LEFT)
        self.stat_preview_values = {}
        for key, short in PREVIEW_STATS:
            row = tk.Frame(self.stats_preview, bg=card_bg)
            row.pack(fill="x", padx=theme.PAD, pady=1)
            tk.Label(row, text=short, font=theme.font(11), bg=card_bg,
                     fg=c["text_muted"], anchor="w").pack(side="left")
            value = tk.Label(row, text=NO_VALUE, font=theme.font(12, "bold"), bg=card_bg,
                             fg=c["text"], anchor="e")
            value.pack(side="right")
            self.stat_preview_values[key] = value
        tk.Frame(self.stats_preview, bg=card_bg, height=theme.PAD_SMALL).pack()
        self._make_clickable(self.stats_preview, self.expand_stats)

    def _preview_card(self, title, arrow):
        """An empty card on the map with a title and an expand arrow."""
        c = theme.COLORS
        card = tk.Frame(self.map_canvas, bg=c["panel_alt"],
                        highlightthickness=1, highlightbackground=c["border"])
        header = tk.Frame(card, bg=c["panel_alt"])
        header.pack(fill="x", padx=theme.PAD, pady=(theme.PAD_SMALL + 2, 4))
        tk.Label(header, text=title, font=theme.font(12, "bold"), bg=c["panel_alt"],
                 fg=c["accent"], anchor="w").pack(side="left")
        tk.Label(header, text=arrow, font=theme.font(13, "bold"), bg=c["panel_alt"],
                 fg=c["accent"]).pack(side="right")
        return card

    def _make_clickable(self, widget, command):
        """Clicking the card, or anything on it, runs command."""
        widget.configure(cursor="hand2")
        widget.bind("<Button-1>", lambda _e: command())
        for child in widget.winfo_children():
            self._make_clickable(child, command)

    # New-city tutorial (spec.md: TUTORIAL) ------------------------------------
    def _build_tutorial_card(self):
        """A card at the top of the City Actions panel with the tutorial steps.
        (When the panel is collapsed, its preview card shows the current step.)"""
        c = theme.COLORS
        bg = c["panel_alt"]
        card = tk.Frame(self.todo_panel.content, bg=bg, highlightthickness=1,
                        highlightbackground=c["accent"])
        self.tutorial_card = card
        self._tutorial_labels = []

        def label(text="", size=11, weight="normal", fg=None, pady=0):
            widget = tk.Label(card, text=text, font=theme.font(size, weight), bg=bg,
                              fg=fg or c["text"], anchor="w", justify="left")
            widget.pack(fill="x", padx=theme.PAD_SMALL + 4, pady=pady)
            self._tutorial_labels.append(widget)
            return widget

        label("Tutorial", 10, "bold", c["accent"], (theme.PAD_SMALL, 0))
        label("Build your first homes", 13, "bold")
        self.tutorial_intro = label(size=11, fg=c["text_muted"], pady=(2, 4))
        self.tutorial_steps = {key: label(pady=2) for key in ("residential", "road")}
        self.tutorial_note = label(
            "These first two are built right away. Later projects take months.",
            10, fg=c["text_muted"], pady=(4, 0))
        self.tutorial_button = FlatButton(card, "Start the clock", command=self.finish_tutorial,
                                          primary=True, size=11)
        self.tutorial_button.pack(fill="x", padx=theme.PAD_SMALL + 4, pady=theme.PAD_SMALL)
        # Wrap the text to the card's width as the panel resizes.
        card.bind("<Configure>", lambda e: [
            item.configure(wraplength=max(e.width - 2 * (theme.PAD_SMALL + 4) - 6, 80))
            for item in self._tutorial_labels])
        if self.state.tutorial_active:
            card.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD_SMALL),
                      before=self.todo_actions)
        self._update_tutorial_card()

    def _update_tutorial_card(self):
        s, c = self.state, theme.COLORS
        if not s.tutorial_active:
            return
        self.tutorial_intro.configure(
            text=f"Your town has shops (C), a park (P), and factories (I), but no homes "
                 f"for its {units.people(s.population)}. Finish both steps to start "
                 f"the clock.")
        acres = units.acres(tutorial.acres_needed(s.population))
        cells = units.count(tutorial.cells_needed(s.population),
                            "grid cell", "grid cells")
        steps = {
            "residential": (
                s.tutorial_residential_done,
                "Residential zone: pick Residential (bottom-left of the map) and drag "
                f"a rectangle. Housing everyone takes {acres} ({cells})."),
            "road": (
                s.tutorial_road_done,
                "Road: pick Road and drag a straight line, for example from Main St "
                "to your new homes."),
        }
        for key, (done, text) in steps.items():
            self.tutorial_steps[key].configure(
                text=f"{'✓' if done else '○'}  {text}",
                fg=c["good"] if done else c["text"])
        ready = tutorial.is_ready_to_finish(s)
        self.tutorial_button.set_enabled(ready)
        self.tutorial_button.configure(
            text="Start the clock" if ready else "Finish both steps to start")

    def finish_tutorial(self):
        """End the tutorial once both steps are done; the clock starts now."""
        if not tutorial.is_ready_to_finish(self.state):
            return False
        tutorial.finish(self.state)
        self.tutorial_card.pack_forget()
        self._month_deadline = time.monotonic() + self.seconds_per_month
        self.refresh_stats()
        self.refresh_todos()
        return True

    # Collapse / expand ------------------------------------------------------
    def collapse_todo(self):
        self.todo_collapsed = True
        self._apply_layout()

    def expand_todo(self):
        self.todo_collapsed = False
        self._apply_layout()

    def collapse_stats(self):
        self.stats_collapsed = True
        self._apply_layout()

    def expand_stats(self):
        self.stats_collapsed = False
        self._apply_layout()

    def _apply_layout(self):
        """Show or hide each side panel and give the map the leftover width.

        Open panels are 1 share each and the map is 2 shares, plus 1 share for
        each collapsed panel (so both collapsed = full-width map).
        """
        body = self.body
        if self.todo_collapsed:
            self.todo_panel.grid_forget()
            body.columnconfigure(0, weight=0, uniform="")
            self.todo_preview.place(x=PREVIEW_MARGIN, y=PREVIEW_MARGIN, anchor="nw", width=PREVIEW_WIDTH)
        else:
            self.todo_panel.grid(row=0, column=0, sticky="nsew")
            body.columnconfigure(0, weight=1, uniform="cols")
            self.todo_preview.place_forget()

        if self.stats_collapsed:
            self.stats_panel.grid_forget()
            body.columnconfigure(2, weight=0, uniform="")
            self.stats_preview.place(relx=1.0, x=-PREVIEW_MARGIN, y=PREVIEW_MARGIN, anchor="ne", width=PREVIEW_WIDTH)
            self.map_view.set_top_right_inset(self.stats_preview.winfo_reqheight() + PREVIEW_MARGIN)
        else:
            self.stats_panel.grid(row=0, column=2, sticky="nsew")
            body.columnconfigure(2, weight=1, uniform="cols")
            self.stats_preview.place_forget()
            self.map_view.set_top_right_inset(0)

        map_weight = 2 + int(self.todo_collapsed) + int(self.stats_collapsed)
        body.columnconfigure(1, weight=map_weight, uniform="cols")

    # Statistics ----------------------------------------------------------------
    def set_stat(self, key, text, color=None):
        """Show a stat value (text already includes its unit) in the panel and preview."""
        color = color or theme.COLORS["text"]
        self.stat_values[key].configure(text=text, fg=color)
        if key in self.stat_preview_values:
            self.stat_preview_values[key].configure(text=text, fg=color)

    def refresh_stats(self):
        """Copy the game state into the statistics panel, preview card, and date."""
        s, c = self.state, theme.COLORS
        self.date_label.configure(text=s.date_text)
        self.set_stat("budget", units.money(s.budget), c["bad"] if s.budget < 0 else None)
        self.set_stat("happiness", units.percent(s.happiness),
                      c["bad"] if s.happiness <= 50 else None)
        self.set_stat("population", units.people(s.population))
        self._refresh_capacity()
        rate_color = c["good"] if s.population_rate > 0 else c["bad"] if s.population_rate < 0 else None
        self.set_stat("rate", units.rate_per_month(s.population_rate), rate_color)
        self._refresh_jobs_and_demand()
        # Income and expenses: what next month will bring at today's numbers.
        taxes = economy.tax_income(s)
        upkeep = sim.monthly_expenses(s.infrastructure, 0)
        salaries = s.staff * sim.STAFF_SALARY
        payments = bonds.monthly_payments(s)
        self.set_stat("income", units.money_per_month(taxes.total))
        self.stat_notes["income"].configure(
            text=f"Homes (property tax): {units.money(taxes.property_tax)}\n"
                 f"Jobs (business tax): {units.money(taxes.business_tax)}\n"
                 f"Tax rate: {units.percent(s.tax_rate)} of standard")
        expenses = upkeep + salaries + payments
        self.set_stat("expenses", units.money_per_month(expenses),
                      c["bad"] if expenses > taxes.total else None)
        expense_lines = [f"Upkeep: {units.money(upkeep)}", f"Staff: {units.money(salaries)}"]
        if payments:
            expense_lines.append(f"Bond payments: {units.money(payments)}")
        self.stat_notes["expenses"].configure(text="\n".join(expense_lines))
        owed = bonds.debt_owed(s)
        self.set_stat("debt", units.money(owed))
        self.stat_notes["debt"].configure(
            text=(f"{units.count(len(s.bonds), 'bond', 'bonds')}  •  "
                  f"{units.money_per_month(payments)}\n" if s.bonds else "No bonds\n")
                 + f"Debt limit: {units.money(bonds.debt_limit(s))}")
        self._refresh_budget_tools()
        self.set_stat("tier", growth.city_tier(s.population))
        self.set_stat("staff", units.count(s.staff, "staff member", "staff members"))
        self.staff_summary.configure(
            text=f"{units.count(s.staff, 'staff member', 'staff members')}"
                 f"  •  {units.money(sim.STAFF_SALARY)} per staff member per month")
        self.fire_staff_button.set_enabled(s.staff > 0)

    def _refresh_capacity(self):
        """Housing capacity vs. current population (spec.md: Residential Capacity)."""
        s, c = self.state, theme.COLORS
        capacity = s.city_map.residential_capacity
        over = s.population > capacity
        self.set_stat("capacity", f"{s.population:,} of {units.people(capacity)}",
                      c["bad"] if over else None)
        if capacity > 0:
            self._capacity_fill = s.population / capacity
            share = units.percent(100 * s.population / capacity)
            if over:
                note = (f"{share} full  •  {units.people(s.population - capacity)} "
                        "without homes")
            else:
                note = f"{share} full  •  room for {units.people(capacity - s.population)}"
        else:
            self._capacity_fill = 1.0 if s.population else 0.0
            note = "No homes yet  •  build a residential zone"
        note += f"\n{units.people(RESIDENTS_PER_CELL)} per 2.5-acre residential cell"
        self._capacity_color = c["bad"] if over else c["accent"]
        self.capacity_note.configure(text=note, fg=c["bad"] if over else c["text_muted"])
        self._draw_capacity_bar()

    def _refresh_jobs_and_demand(self):
        """Jobs filled vs. jobs available, unemployment, and the RCI meter."""
        s, c = self.state, theme.COLORS
        work = economy.employment(s)
        self.set_stat("jobs", f"{work.filled:,} of {units.count(work.jobs, 'job', 'jobs')} filled",
                      c["bad"] if work.unemployed else None)
        if work.unemployed:
            note = (f"{units.percent(work.pct_unemployed)} unemployment  •  "
                    f"{units.people(work.unemployed)} looking for work")
        elif work.empty:
            note = f"{units.count(work.empty, 'job', 'jobs')} empty (no workers)"
        else:
            note = "Every worker has a job"
        note += f"\nHalf of residents work ({units.people(work.workers)})"
        self.stat_notes["jobs"].configure(text=note, fg=c["bad"] if work.unemployed else c["text_muted"])
        for kind, value in economy.demand(s).items():
            self._demand_values[kind] = value
            if value >= 0.5:
                level = "High"
            elif value >= 0.15:
                level = "Some"
            elif value > -0.15:
                level = "Balanced"
            else:
                level = "Too much"
            self.demand_levels[kind].configure(text=level)
            self._draw_demand_bar(kind)

    # Game clock ---------------------------------------------------------------
    def _clock_tick(self):
        """Checks the clock 5 times a second: runs a month when it is due and
        updates the countdown."""
        if not self.paused and self.state.tutorial_active:
            # The clock waits until the tutorial is finished.
            self._month_deadline = time.monotonic() + self.seconds_per_month
            self.countdown_label.configure(text="Clock starts after the tutorial")
        elif not self.paused:
            now = time.monotonic()
            if now >= self._month_deadline:
                self.run_month()
                self._month_deadline = now + self.seconds_per_month
            remaining = max(0, math.ceil(self._month_deadline - now))
            self.countdown_label.configure(text=f"Next month in {units.seconds(remaining)}")
        self._clock_job = self.after(CLOCK_TICK_MS, self._clock_tick)

    def run_month(self):
        """Advance the simulation by one month and show the new numbers."""
        sim.advance_month(self.state)
        self.refresh_stats()
        self.refresh_todos()
        if (self.state.month_index % 12 == 0
                and self.app.settings["autosave_enabled"]):
            if not self.app.save_slot("autosave", notify=False):
                return

    def open_pause_menu(self):
        """Pause the clock and show save, open, resume, and title actions."""
        if self._pause_window is not None and self._pause_window.winfo_exists():
            return
        self.pause()
        c = theme.COLORS
        window = tk.Toplevel(self)
        self._pause_window = window
        window.title("Menu")
        window.configure(bg=c["bg"])
        window.resizable(False, False)
        window.transient(self.app.root)
        window.grab_set()
        window.protocol("WM_DELETE_WINDOW", self._resume_from_menu)

        tk.Label(window, text="Paused", font=theme.font(20, "bold"),
                 bg=c["bg"], fg=c["text"]).pack(padx=theme.PAD * 2, pady=(theme.PAD, 4))

        def menu_button(text, command, primary=False):
            button = FlatButton(window, text, command=command, primary=primary, width=22)
            button.pack(fill="x", padx=theme.PAD, pady=4)
            return button

        menu_button("Resume", self._resume_from_menu)
        menu_button("Save Game", lambda: self.app.open_save_dialog("save", parent=window))
        menu_button(
            "Load Game",
            lambda: self.app.open_save_dialog(
                "load", parent=window, on_loaded=self._open_loaded_state))
        menu_button(
            "Settings",
            lambda: self.app.open_settings_dialog(parent=window))
        menu_button("Quit to Title", self.app.return_to_title)
        center_window(window)

    def _resume_from_menu(self):
        if self._pause_window is not None and self._pause_window.winfo_exists():
            self._pause_window.destroy()
        self._pause_window = None
        self.app.root.attributes("-alpha", 1.0)
        self.resume()

    def _open_loaded_state(self, state):
        if self._pause_window is not None and self._pause_window.winfo_exists():
            self._pause_window.destroy()
        self._pause_window = None
        self.app.open_saved_game(state)

    def toggle_pause(self):
        if self.paused:
            self.resume()
        else:
            self.pause()

    @property
    def seconds_per_month(self):
        """Real seconds per in-game month at the current speed (30 seconds at 1×)."""
        return self.base_seconds_per_month / self.speed

    def set_speed(self, speed):
        """Change the game speed. The time left in this month is rescaled, so
        switching from 1× to 2× with 20 seconds left leaves 10 seconds."""
        if speed == self.speed:
            return
        factor = self.speed / speed
        if self.paused:
            if self._paused_remaining is not None:
                self._paused_remaining *= factor
        else:
            now = time.monotonic()
            self._month_deadline = now + max(0.0, self._month_deadline - now) * factor
        self.speed = speed
        self.app.game_speed = speed
        for value, button in self.speed_buttons.items():
            button.set_primary(value == speed)

    def pause(self):
        """Stop the clock. The time left in the current month is kept."""
        if self.paused:
            return
        self.paused = True
        self._paused_remaining = max(0.0, self._month_deadline - time.monotonic())
        self.app.root.attributes("-alpha", 0.62)
        self.countdown_label.pack_forget()
        self.paused_label.pack(side="left", padx=theme.PAD_SMALL, before=self.speed_frame)

    def resume(self):
        """Restart the clock with the time that was left in the month."""
        if not self.paused:
            return
        self.paused = False
        self._month_deadline = time.monotonic() + self._paused_remaining
        self._paused_remaining = None
        self.app.root.attributes("-alpha", 1.0)
        self.paused_label.pack_forget()
        self.countdown_label.pack(side="left", before=self.speed_frame)

    def destroy(self):
        """Stop the clock and the Esc key when leaving this screen."""
        if self._clock_job is not None:
            self.after_cancel(self._clock_job)
            self._clock_job = None
        if self.paused:
            self.app.root.attributes("-alpha", 1.0)
        self.app.root.unbind("<Escape>", self._esc_binding)
        for sequence, function_id in self._view_key_bindings:
            self.app.root.unbind(sequence, function_id)
        self.map_view.destroy()
        super().destroy()

    def on_map_change(self):
        """Refresh references after a zone or road was moved or bulldozed."""
        zone_ids = {zone.id for zone in self.state.city_map.zones}
        road_ids = {road.id for road in self.state.city_map.roads}
        asset_ids = {asset.id for asset in self.state.infrastructure
                     if (asset.target_type == "zone" and asset.target_id in zone_ids)
                     or (asset.target_type == "road" and asset.target_id in road_ids)}
        self.state.infrastructure = [
            asset for asset in self.state.infrastructure
            if (asset.target_type == "zone" and asset.target_id in zone_ids)
            or (asset.target_type == "road" and asset.target_id in road_ids)
        ]
        self.state.projects = [
            project for project in self.state.projects
            if project.target_type == "infrastructure" and project.target_id in asset_ids
            or (project.target_type == "zone" and project.target_id in zone_ids)
            or (project.target_type == "road" and project.target_id in road_ids)
        ]
        construction.sync_asset_locations(self.state)
        self.refresh_stats()
        self.refresh_todos()

    # To-do preview -------------------------------------------------------------

    def set_todo_summary(self, main_task, task_count):
        """Update the to-do preview card with the most important task."""
        self.todo_preview_task.configure(text=main_task or "No tasks yet")
        self.todo_preview_count.configure(
            text=f"{units.count(task_count, 'task', 'tasks')} waiting")

    def select_project(self, title, prompt, options):
        return choose_project(
            self, title, prompt, options, self.state.budget, self.state.staff)

    def _on_map_project(self, mode, rect, apply, metadata):
        is_new = mode in ("new_zone", "new_road")
        is_extension = False
        geometry = None
        if mode == "new_zone":
            kind = metadata["zone_kind"]
            acres = rect[2] * rect[3] * CELL_ACRES
            options = [catalog.zone_option(kind, acres)]
            prompt = f"Build this {kind} zone?"
            target_type = "zone"
            x, y = rect[0] + rect[2] // 2, rect[1] + rect[3] // 2
        elif mode == "new_road":
            x1, y1, x2, y2 = metadata["ends"]
            miles = ((x2 - x1) + (y2 - y1) + 1) * CELL_MILES
            options = catalog.road_options(miles, self.state.staff)
            prompt = "Choose a road surface and construction budget."
            target_type = "road"
            x, y = (x1 + x2) // 2, (y1 + y2) // 2
        else:
            target_type = metadata["target_type"]
            target_id = metadata["target_id"]
            if target_type == "zone":
                kind = metadata["zone_kind"]
                old_rect = metadata["old_geometry"]
                old_area_cells = old_rect[2] * old_rect[3]
                new_area_cells = rect[2] * rect[3]
                additional_acres = max(
                    0, (new_area_cells - old_area_cells) * CELL_ACRES)
                if additional_acres == 0:
                    removed_cells = old_area_cells - new_area_cells
                    if kind == "residential" and removed_cells > 0:
                        return self._shrink_residential_zone(removed_cells, apply)
                    return bool(apply())
                options = [catalog.zone_option(kind, additional_acres)]
                geometry = list(rect)
                x, y = rect[0] + rect[2] // 2, rect[1] + rect[3] // 2
                if kind == "residential":
                    cell_cost = catalog.ZONE_COST_PER_ACRE[kind] * CELL_ACRES
                    prompt = (
                        f"Expand this residential zone by {units.acres(additional_acres)}? "
                        f"Added area costs {units.money(cell_cost)} per grid cell "
                        f"({units.acres(CELL_ACRES)} each)."
                    )
                else:
                    prompt = f"Expand this {kind} zone by {units.acres(additional_acres)}?"
            else:
                ends = metadata["ends"]
                old_ends = metadata["old_geometry"]
                old_cells = (old_ends[2] - old_ends[0]) + (old_ends[3] - old_ends[1]) + 1
                new_cells = (ends[2] - ends[0]) + (ends[3] - ends[1]) + 1
                additional_miles = max(0, new_cells - old_cells) * CELL_MILES
                if additional_miles == 0:
                    return bool(apply())
                options = catalog.road_options(additional_miles, self.state.staff)
                geometry = list(ends)
                x, y = (ends[0] + ends[2]) // 2, (ends[1] + ends[3]) // 2
                prompt = f"Extend this road by {units.miles(additional_miles)}?"
            if any(
                    project.target_type == target_type
                    and project.target_id == target_id
                    for project in self.state.projects):
                target_label = (
                    f"{metadata['zone_kind']} zone" if target_type == "zone" else "road")
                messagebox.showwarning(
                    "Construction in progress",
                    f"This {target_label} already has a project under construction. "
                    "Let it finish before starting another project.",
                    parent=self,
                )
                return False
            is_extension = True

        zone_kind = metadata.get("zone_kind") if target_type == "zone" else None
        instant = is_new and tutorial.builds_instantly(self.state, target_type, zone_kind)
        if instant:
            prompt += ("\n\nTutorial: this first one is built right away. "
                       "You still pay its cost.")
        option = self.select_project("Project proposal", prompt, options)
        if option is None:
            return False
        if is_new:
            target = apply()
            if target is None:
                return False
            target_id = target.id
        else:
            target_id = metadata["target_id"]
        if not construction.start_project(
                self.state, option, target_type, target_id, x, y,
                geometry=geometry, is_extension=is_extension):
            if is_new and target_type == "zone":
                self.state.city_map.remove_zone(target)
            elif is_new:
                self.state.city_map.remove_road(target)
            messagebox.showwarning(
                "Project not started", "The project could not be funded.", parent=self)
            return False
        if instant:
            construction.finish_now(self.state, target_type, target_id)
            tutorial.record_build(self.state, target_type, zone_kind)
            self._update_tutorial_card()
            self.refresh_stats()
            self.refresh_todos()
        return True

    def _shrink_residential_zone(self, cells, apply):
        cost = catalog.residential_shrink_cost(cells)
        area = units.acres(cells * CELL_ACRES)
        cell_count = units.count(cells, "grid cell", "grid cells")
        if self.state.budget < 0 or self.state.budget < cost:
            messagebox.showwarning(
                "Project not started",
                f"Shrinking by {area} costs {units.money(cost)}; "
                f"available budget: {units.money(self.state.budget)}.",
                parent=self,
            )
            return False
        if not messagebox.askyesno(
                "Shrink residential zone",
                f"Shrink by {area} ({cell_count}) for {units.money(cost)}? "
                f"The fee is {units.money(catalog.RESIDENTIAL_SHRINK_COST_PER_CELL)} "
                f"per grid cell ({units.acres(CELL_ACRES)} each). "
                "This change is immediate.",
                parent=self,
        ):
            return False
        if not apply():
            return False
        self.state.budget -= cost
        return True

    def refresh_todos(self):
        needs = todo.generate_needs(self.state)
        housing_need = todo.housing_need(self.state)
        if isinstance(self.map_view, MapViewIso):
            self.map_view.set_population(self.state.population, redraw=False)
        self.map_view.set_needs(needs)
        self._need_cards = {}
        self._housing_need_card = None
        for child in self.todo_items.winfo_children():
            if child is not self.todo_placeholder:
                child.destroy()

        if needs or housing_need is not None:
            self.todo_placeholder.pack_forget()
            if housing_need is not None:
                self._build_housing_need_card(housing_need)
            for need in needs:
                self._build_need_card(need)
        else:
            self.todo_placeholder.configure(text="No city needs right now.")
            if not self.todo_placeholder.winfo_manager():
                self.todo_placeholder.pack(fill="x", padx=theme.PAD, pady=theme.PAD_SMALL)

        active = self.state.projects
        if active:
            project = min(active, key=lambda item: item.months_remaining)
            summary = f"{project.label} · {units.months(project.months_remaining)} left"
        elif housing_need is not None:
            summary = housing_need.title
        else:
            summary = needs[0].title if needs else None
        if self.state.tutorial_active:
            summary = tutorial.current_step(self.state)
        self.set_todo_summary(summary, len(needs) + int(housing_need is not None))

    def _build_housing_need_card(self, need):
        c = theme.COLORS
        card = tk.Frame(
            self.todo_items, bg=c["panel_alt"], highlightthickness=1,
            highlightbackground=c["border"],
        )
        card.pack(fill="x", padx=theme.PAD, pady=4)
        self._housing_need_card = card
        label = tk.Label(
            card, text=need.title, font=theme.font(10, "bold"), bg=c["panel_alt"],
            fg=c["text"], anchor="w", justify="left", wraplength=220,
        )
        label.pack(fill="x", padx=theme.PAD_SMALL, pady=(theme.PAD_SMALL, 4))
        action = FlatButton(
            card, "Add residential space", primary=False, size=10,
            command=self._start_residential_zone,
        )
        action.pack(fill="x", padx=theme.PAD_SMALL, pady=(0, theme.PAD_SMALL))

    def _start_residential_zone(self):
        if not isinstance(self.map_view, MapView2D):
            self.toggle_map_view()
        self.map_view.set_tool("residential")

    def _build_need_card(self, need):
        c = theme.COLORS
        card = tk.Frame(
            self.todo_items, bg=c["panel_alt"], highlightthickness=1,
            highlightbackground=(
                c["accent"] if getattr(self.map_view, "_selected_need_id", None)
                == need.infrastructure_id else c["border"]
            ),
        )
        card.pack(fill="x", padx=theme.PAD, pady=4)
        self._need_cards[need.infrastructure_id] = card
        label = tk.Label(
            card, text=need.title, font=theme.font(10, "bold"), bg=c["panel_alt"],
            fg=c["text"], anchor="w", justify="left", wraplength=220,
        )
        label.pack(fill="x", padx=theme.PAD_SMALL, pady=(theme.PAD_SMALL, 4))
        label.bind("<Button-1>", lambda _event, item=need: self.map_view.focus_need(item))
        bind_term_tooltip(label, need.title)
        action = FlatButton(
            card, "Review repair options", primary=False, size=10,
            command=lambda item=need: self._review_need(item),
        )
        action.pack(fill="x", padx=theme.PAD_SMALL, pady=(0, theme.PAD_SMALL))

    def _select_need(self, need):
        for asset_id, card in self._need_cards.items():
            border = theme.COLORS["accent"] if asset_id == need.infrastructure_id else theme.COLORS["border"]
            card.configure(highlightbackground=border)

    def _review_need(self, need):
        self.map_view.focus_need(need)
        self._repair_need(need)

    def _repair_need(self, need):
        asset = next(
            (item for item in self.state.infrastructure
             if item.id == need.infrastructure_id),
            None,
        )
        if asset is None:
            return
        if asset.target_type == "road":
            target = next(
                (road for road in self.state.city_map.roads if road.id == asset.target_id),
                None,
            )
            size = target.miles if target is not None else 0
        else:
            target = next(
                (zone for zone in self.state.city_map.zones if zone.id == asset.target_id),
                None,
            )
            size = target.acres if target is not None else 0
        options = catalog.repair_options(asset, size, self.state.staff)
        option = self.select_project("Repair proposal", need.title, options)
        if option is None:
            return
        if not construction.start_project(
                self.state, option, "infrastructure", asset.id, asset.x, asset.y):
            messagebox.showwarning(
                "Repair not started", "The repair could not be funded.", parent=self)
            return
        self.refresh_stats()
        self.refresh_todos()

    def hire_staff(self):
        construction.hire_staff(self.state)
        self.refresh_stats()

    def fire_staff(self):
        if construction.fire_staff(self.state):
            self.refresh_stats()
