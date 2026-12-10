"""Modal dialog for borrowing money with a municipal bond (spec.md: Bonds)."""

import tkinter as tk

from game import bonds, units
from ui import theme
from ui.widgets import FlatButton, center_window

WRAP = 420  # pixels


def bond_summary(state, amount, years):
    """Text describing a bond's cost, and whether it fits under the debt limit."""
    rate = bonds.BOND_TERMS[years]
    payment = bonds.monthly_payment(amount, rate, years)
    interest = bonds.total_interest(amount, rate, years)
    owed, limit = bonds.debt_owed(state), bonds.debt_limit(state)
    lines = [
        f"You get {units.money(amount)} now and repay {units.money_per_month(payment)} "
        f"for {units.years(years)}.",
        f"Total interest: {units.money(interest)}.",
        f"Debt limit: {units.money(limit)} (10 years of tax income). "
        f"You owe {units.money(owed)}.",
    ]
    return "\n".join(lines), bonds.can_issue(state, amount)


def choose_bond(parent, state):
    """Return (amount, years) for the chosen bond, or None when canceled."""
    c = theme.COLORS
    window = tk.Toplevel(parent)
    window.title("Borrow with a bond")
    window.configure(bg=c["bg"])
    window.resizable(False, False)
    window.transient(parent.winfo_toplevel())
    window.grab_set()
    center_window(window)

    def text(widget_text, size=12, fg=None, weight="normal"):
        label = tk.Label(window, text=widget_text, font=theme.font(size, weight), bg=c["bg"],
                         fg=fg or c["text"], justify="left", anchor="w", wraplength=WRAP)
        label.pack(fill="x", padx=theme.PAD, pady=(theme.PAD_SMALL, 0))
        return label

    text("Borrow with a municipal bond", 15, weight="bold")
    text("Cities pay for big projects by borrowing now and repaying with interest "
         "over many years. Bond payments are added to monthly expenses.", 11, c["text_muted"])

    amount = tk.IntVar(value=bonds.BOND_AMOUNTS[0])
    years = tk.IntVar(value=min(bonds.BOND_TERMS))

    def radio_group(title, variable, choices):
        text(title, 11, c["text_muted"], "bold")
        row = tk.Frame(window, bg=c["bg"])
        row.pack(fill="x", padx=theme.PAD)
        for value, label in choices:
            tk.Radiobutton(
                row, text=label, variable=variable, value=value, command=update,
                bg=c["bg"], fg=c["text"], selectcolor=c["panel_alt"],
                activebackground=c["bg"], activeforeground=c["text"], font=theme.font(11),
            ).pack(side="left", padx=(0, theme.PAD_SMALL))

    summary = None
    result = {"choice": None}

    def update(*_args):
        summary_text, allowed = bond_summary(state, amount.get(), years.get())
        summary.configure(text=summary_text)
        warning.configure(text="" if allowed else "This would go over the debt limit.")
        borrow_button.set_enabled(allowed)

    radio_group("Amount", amount, [(value, units.money(value)) for value in bonds.BOND_AMOUNTS])
    radio_group("Repay over", years, [
        (term, f"{units.years(term)} at {rate * 100:.1f}% per year")
        for term, rate in sorted(bonds.BOND_TERMS.items())])
    summary = text("", 11)
    warning = text("", 10, c["bad"])

    actions = tk.Frame(window, bg=c["bg"])
    actions.pack(fill="x", padx=theme.PAD, pady=theme.PAD)

    def accept():
        result["choice"] = (amount.get(), years.get())
        window.destroy()

    borrow_button = FlatButton(actions, "Borrow", command=accept, primary=True, width=14)
    borrow_button.pack(side="left", expand=True, fill="x", padx=(0, 4))
    FlatButton(actions, "Cancel", command=window.destroy, primary=False, width=14).pack(
        side="left", expand=True, fill="x", padx=(4, 0))
    window.protocol("WM_DELETE_WINDOW", window.destroy)
    window.bind("<Escape>", lambda _event: window.destroy())
    update()
    window.wait_window()
    return result["choice"]
