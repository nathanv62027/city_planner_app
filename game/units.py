"""Number formatting with unit labels (spec.md / AGENTS.md: label every number).

Every number shown on screen should go through one of these helpers.
"""

MINUS = "−"  # true minus sign, easier to read than a hyphen


def money(amount):
    """$1,000,000 or −$5,000 (US dollars, rounded to whole dollars)."""
    dollars = round(amount)
    sign = MINUS if dollars < 0 else ""
    return f"{sign}${abs(dollars):,}"


def money_per_month(amount):
    """$30,000 per month"""
    return f"{money(amount)} per month"


def people(count):
    """1 person / 1,234 people"""
    count = round(count)
    return f"{count:,} {'person' if count == 1 else 'people'}"


def count(count, singular, plural):
    """Format a count with its unit, e.g. 2 staff members or 1 task."""
    count = round(count)
    return f"{count:,} {singular if count == 1 else plural}"


def year(year):
    """Year 1"""
    return f"Year {round(year):,}"


def ordinal(number):
    """1st, 2nd, 3rd, 4th, 11th, 21st ..."""
    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def development_level(level):
    """Development level 1"""
    return f"Development level {round(level):,}"


def percent(value):
    """100% (value is already 0-100). One decimal place only when needed."""
    rounded = round(value, 1)
    if rounded == int(rounded):
        return f"{int(rounded)}%"
    return f"{rounded:.1f}%"


def rate_per_month(rate):
    """+5.0% per month / −2.5% per month / 0.0% per month (rate is a decimal, 0.05 = 5%)."""
    pct = round(rate * 100, 1)
    if pct > 0:
        sign = "+"
    elif pct < 0:
        sign = MINUS
    else:
        sign = ""
    return f"{sign}{abs(pct):.1f}% per month"


def seconds(count):
    """1 second / 42 seconds"""
    count = round(count)
    return f"{count} {'second' if count == 1 else 'seconds'}"


def months(count):
    count = round(count)
    return f"{count} {'month' if count == 1 else 'months'}"


def years(count):
    count = round(count, 1)
    if count == int(count):
        count = int(count)
    return f"{count} {'year' if count == 1 else 'years'}"


def acres(value):
    """2.5 acres / 1 acre (one decimal place)."""
    value = round(value, 1)
    return f"{value:,.1f} {'acre' if value == 1 else 'acres'}"


def miles(value):
    """1.00 miles / 0.06 miles (two decimal places)."""
    return f"{value:,.2f} miles"
