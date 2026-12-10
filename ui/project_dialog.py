"""Modal Build/Cancel dialog for construction and repair options."""

import tkinter as tk

from game import units
from ui import theme
from ui.tooltips import bind_term_tooltip
from ui.widgets import FlatButton, center_window


def choose_project(parent, title, prompt, options, budget, staff):
    """Return the chosen ProjectOption, or None when the user cancels."""
    c = theme.COLORS
    window = tk.Toplevel(parent)
    window.title(title)
    window.configure(bg=c["bg"])
    window.resizable(False, False)
    window.transient(parent.winfo_toplevel())
    window.grab_set()
    center_window(window)
    tk.Label(window, text=prompt, font=theme.font(12), bg=c["bg"], fg=c["text"],
             justify="left", wraplength=420).pack(
                 fill="x", padx=theme.PAD, pady=(theme.PAD, theme.PAD_SMALL))

    choice = tk.StringVar(value=options[0].key if options else "")
    status = tk.Label(window, text="", font=theme.font(10), bg=c["bg"],
                      fg=c["bad"], wraplength=420, justify="left")
    status.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD_SMALL))
    actions = tk.Frame(window, bg=c["bg"])
    result = {"option": None}

    def accept():
        result["option"] = next(
            (item for item in options if item.key == choice.get()), None)
        window.destroy()

    build_button = FlatButton(actions, "Build", command=accept, primary=True, width=14)

    def update_status(*_args):
        option = next((item for item in options if item.key == choice.get()), None)
        if option is None:
            build_button.set_enabled(False)
            status.configure(text="")
            return
        affordable = budget >= 0 and option.cost <= budget and staff >= option.staff_required
        if budget < 0 or option.cost > budget:
            text = f"Requires {units.money(option.cost)}; budget available: {units.money(budget)}."
        elif staff < option.staff_required:
            text = f"Requires {units.count(option.staff_required, 'staff member', 'staff members')}."
        else:
            text = ""
        status.configure(text=text)
        build_button.set_enabled(affordable)

    for option in options:
        years = units.years(option.lifetime_months / 12)
        details = (
            f"{option.label}  •  {units.money(option.cost)}  •  "
            f"{units.months(option.months)}  •  lasts {years}"
        )
        if option.staff_required:
            details += (
                f"  •  requires "
                f"{units.count(option.staff_required, 'staff member', 'staff members')}"
            )
        row = tk.Radiobutton(
            window, text=details, variable=choice, value=option.key,
            command=update_status, anchor="w", justify="left", wraplength=420,
            bg=c["bg"], fg=c["text"], selectcolor=c["panel_alt"],
            activebackground=c["bg"], activeforeground=c["text"],
            font=theme.font(11),
        )
        row.pack(fill="x", padx=theme.PAD, pady=3)
        bind_term_tooltip(row, details)

    actions.pack(fill="x", padx=theme.PAD, pady=theme.PAD)

    build_button.pack(side="left", expand=True, fill="x", padx=(0, 4))
    FlatButton(actions, "Cancel", command=window.destroy, primary=False, width=14).pack(
        side="left", expand=True, fill="x", padx=(4, 0))
    window.protocol("WM_DELETE_WINDOW", window.destroy)
    choice.trace_add("write", update_status)
    update_status()
    window.bind("<Escape>", lambda _event: window.destroy())
    window.wait_window()
    return result["option"]
