"""Municipal bonds (spec.md: CALCULATIONS, Bonds).

Cities pay for big infrastructure by borrowing: they sell bonds, get the money
now, and pay it back in equal monthly payments with interest over 10 or 20
years. The city can only owe up to its debt limit (10 years of tax income).
"""

from dataclasses import dataclass

from game import economy

BOND_AMOUNTS = [1_000_000, 2_000_000, 5_000_000, 10_000_000]   # US dollars
BOND_TERMS = {          # years: interest rate per year
    10: 0.040,          # 4.0% per year
    20: 0.045,          # 4.5% per year
}
DEBT_LIMIT_MONTHS = 120  # may owe up to 10 years (120 months) of tax income


@dataclass
class Bond:
    principal: float           # US dollars borrowed
    annual_rate: float         # interest per year as a decimal (0.04 = 4%)
    years: int                 # repayment term
    monthly_payment: float     # US dollars per month
    balance: float             # US dollars still owed
    months_remaining: int


def monthly_payment(principal, annual_rate, years):
    """Equal monthly payment that repays principal plus interest over the term."""
    months = years * 12
    r = annual_rate / 12
    if r == 0:
        return principal / months
    return principal * r / (1 - (1 + r) ** -months)


def total_interest(principal, annual_rate, years):
    return monthly_payment(principal, annual_rate, years) * years * 12 - principal


def debt_owed(state):
    return sum(bond.balance for bond in state.bonds)


def monthly_payments(state):
    return sum(bond.monthly_payment for bond in state.bonds)


def debt_limit(state):
    """How much the city may owe in total: 10 years of its current tax income."""
    return economy.tax_income(state).total * DEBT_LIMIT_MONTHS


def can_issue(state, amount):
    return amount > 0 and debt_owed(state) + amount <= debt_limit(state)


def issue_bond(state, amount, years):
    """Borrow amount (US dollars) over years. Adds the money to the budget and
    returns the Bond, or None if it would pass the debt limit."""
    if years not in BOND_TERMS or not can_issue(state, amount):
        return None
    rate = BOND_TERMS[years]
    payment = monthly_payment(amount, rate, years)
    bond = Bond(principal=amount, annual_rate=rate, years=years,
                monthly_payment=payment, balance=amount, months_remaining=years * 12)
    state.bonds.append(bond)
    state.budget += amount
    return bond


def make_payments(state):
    """Pay one month on every bond (the payment is part of monthly expenses).
    Each payment covers that month's interest first; the rest lowers the balance."""
    for bond in list(state.bonds):
        interest = bond.balance * bond.annual_rate / 12
        bond.balance = max(0.0, bond.balance - (bond.monthly_payment - interest))
        bond.months_remaining -= 1
        if bond.months_remaining <= 0 or bond.balance < 0.01:
            state.bonds.remove(bond)
