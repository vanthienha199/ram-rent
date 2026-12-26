"""The price list: data/prices.csv, one row per price, each with a date and a link. Nothing is looked up online."""
import csv
import datetime
import os

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
SIGNS = {"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥", "INR": "₹"}
OLD = 60  # days after which a price is called old


def rows():
    with open(os.path.join(DATA, "prices.csv"), encoding="utf-8", newline="") as f:
        return [dict(r, price=float(r["price"]), gigabytes=float(r["gigabytes"]), each=float(r["price"]) / float(r["gigabytes"])) for r in csv.DictReader(f)]


def choose(word=None):
    """The price for a name in the list, or for a number per GB you type yourself. None when it is neither."""
    every = rows()
    if word is None:
        return every[0]
    for r in every:
        if r["name"] == word.lower():
            return r
    try:
        each = float(word.lstrip("$"))
    except ValueError:
        return None
    if not 0 < each < 1e6:
        return None
    return {"name": "yours", "currency": "USD", "price": each, "gigabytes": 1.0, "each": each, "date": "", "what": "the price you typed", "source": ""}


def age(price, today=None):
    """Days since the price was read, or None for a price you typed."""
    if not price["date"]:
        return None
    return ((today or datetime.date.today()) - datetime.date.fromisoformat(price["date"])).days


def money(value, currency="USD", fancy=True):
    sign = SIGNS.get(currency)
    if sign is None or not (fancy or sign == "$"):
        return "%.2f %s" % (value, currency)
    return "%s%s" % (sign, "{:,.2f}".format(value))
