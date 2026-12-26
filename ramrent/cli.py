"""The commands. Everything only reads, except: `card` saves a picture where you say, `evict` asks one app to quit after your yes."""
import argparse
import json
import os
import shutil
import sys
import time

from . import __version__, bill, card, evict, prices
from .bill import size
from .prices import money
from .ui import Screen, clean, cut

ABOUT = "Every app pays rent for the memory it holds. See the bill."
SHOWN = 10


def day(seconds, clock=True):
    t = time.localtime(seconds)
    return time.strftime("%b ", t) + "%d" % t.tm_mday + time.strftime(", %Y" + (", %H:%M" if clock else ""), t)


def plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def table(s, r, limit):
    cur, wide = r["price"]["currency"], s.room >= 52
    room = s.room - (29 if wide else 20)

    def row(name, held, away, rent, *tone):
        tail = "%9s" % held + ("%9s" % away if wide else "") + "%11s" % rent
        s.line(s.paint(cut(name, room), *tone) + s.paint(tail, *tone))

    row("TENANT", "IN RAM", "STORED", "RENT", "dim")
    rows = r["tenants"]
    top = rows if limit is None or len(rows) <= limit + 1 else rows[:limit]
    for t in top:
        row(clean(t["name"]), size(t["held"]), size(t["away"]), money(t["rent"], cur, s.fancy), *(("agent",) if t["kind"] == "agent" else ()))
    small = rows[len(top):]
    if small:
        row("%d smaller tenants" % len(small), size(sum(t["held"] for t in small)), size(sum(t["away"] for t in small)), money(sum(t["rent"] for t in small), cur, s.fancy), "dim")
    s.rule()
    row("TOTAL", size(r["held"]), size(r["away"]), money(r["rent"], cur, s.fancy), "bold")


def price_words(r):
    p, days = r["price"], prices.age(r["price"])
    text = "%s per GB: %s." % (money(p["each"], p["currency"], False if p["currency"] != "USD" else True), p["what"])
    if days is not None:
        d = time.strptime(p["date"], "%Y-%m-%d")
        text += " Read on %s %d, %d." % (time.strftime("%b", d), d.tm_mday, d.tm_year)
        if days > prices.OLD:
            text += " That is %d days ago. For a newer price: ram-rent --price 9.50" % days
    return text


def show(s, r, limit=SHOWN):
    cur = r["price"]["currency"]

    def cash(v):
        return money(v, cur, s.fancy)

    s.line()
    with s.paper():
        left, right = "RENT DUE", day(r["taken"])
        s.line(s.paint(left, "bold") + " " * (s.room - len(left) - len(right)) + s.paint(right, "dim"))
        s.para("%s%.0f GB of RAM at %s per GB" % (r["chip"] + ", " if r["chip"] else "", r["ram"] / bill.GB, cash(r["price"]["each"])), names=("dim",))
        s.line()
        table(s, r, limit)
    s.line()
    n = sum(c for _, c, _ in r["copies"])
    if n:
        s.para("%s of the Chromium browser engine %s running" % (plural(n, "copy") if n == 1 else "%d copies" % n, "is" if n == 1 else "are"), names=("bold", "rent"))
        s.para(", ".join("%s %d" % (clean(name), c) for name, c, _ in r["copies"]) + ". Each copy brings its own memory.", 4)
    a = r["agents"]
    if a["count"]:
        s.para("Coding agents hold %s in RAM and %s stored" % (size(a["held"]), size(a["away"])), names=("bold", "agent"))
        text = "%s: the agents, their MCP helpers and what they started. Rent: %s." % (plural(a["count"], "program"), cash(a["rent"]))
        if a["left"]:
            text += " %s no living agent or app above, so nobody may need %s." % ("%d MCP helpers have" % a["left"] if a["left"] > 1 else "1 MCP helper has", "them" if a["left"] > 1 else "it")
        s.para(text, 4)
    s.para("STORED did not fit in RAM and pays no rent", names=("bold",))
    tail = {"macOS": "macOS squeezed it or moved it to the disk.", "Linux": "It was moved to swap.",
            "Windows": "Reserved but not in RAM: squeezed, on the disk, or never used. An upper limit."}.get(r["system"], "")
    s.para(tail + " RAM for all of it would cost %s more." % cash(r["wish"]), 4)
    s.para("The whole building: %.0f GB, worth %s" % (r["ram"] / bill.GB, cash(r["worth"])), names=("bold",))
    parts = ["Your apps %s" % size(r["held"]), "programs of %s %s" % (r["system"], ("up to " if r["system"] == "macOS" else "") + size(r["own"]))]
    if r["squeezed"]:
        parts.append("the squeezed part of STORED %s" % size(r["squeezed"]))
    s.para(", ".join(parts) + (", kernel, open files and free space %s." % size(r["rest"]) if not r["over"] else ". That is %s more than there is, so some memory was counted twice." % size(r["over"])), 4)
    s.line()
    s.para(price_words(r), names=("dim",))
    if r["system"] == "macOS" and not r["checked"]:
        s.para("Apple's footprint tool did not answer this time, so graphics memory may be counted too high.", names=("dim",))
    s.para("Rent here means: what that much RAM costs in a shop today. Once, not per month.", names=("dim",))
    s.line()
    s.line("  " + s.paint("ram-rent evict   ask an app to leave", "dim"))
    s.line("  " + s.paint("ram-rent card    a picture to share", "dim"))
    s.line()


def row_line(r):
    """One line for the table in the README. Numbers only, plus the name of a tenant if it is on our public list."""
    top = r["tenants"][0] if r["tenants"] else None
    n = sum(c for _, c, _ in r["copies"])
    chip = r["chip"].replace("|", " ")
    return "| %s, %s | %.0f GB | %s | %s | %d | %s | %s |  |" % (
        chip or "?", r["system"], r["ram"] / bill.GB, size(r["held"]), size(r["away"]), n, size(r["agents"]["held"] + r["agents"]["away"]) if r["agents"]["count"] else "none",
        "%s %s" % (top["name"] if top["known"] else "an app", size(top["held"])) if top else "none")


def do_card(s, r, a):
    folder = os.path.expanduser(a.out or ".")
    if not os.path.isdir(folder):
        s.para("There is no folder %s" % clean(folder))
        return 1
    try:
        path = card.save(card.numbers(r, names=not a.no_names), os.path.join(folder, "ram-rent-bill.png"))
    except OSError as e:
        s.para("The picture could not be saved: %s" % e.strerror)
        return 1
    s.line()
    s.para("Saved %s" % clean(path))
    s.para("It holds numbers%s. Look at it before you share it." % (" only" if a.no_names else " and names from the public list in apps.csv. Any other app is called \"an app\". Without names: ram-rent card --no-names"), names=("dim",))
    if path.endswith(".svg"):
        s.para("No tool to draw a PNG was found here, so it is an SVG. A browser opens it.", names=("dim",))
    s.line()
    return 0


def do_evict(s, r, programs, word, ask=input, typing=None, quit_them=evict.ask_to_quit, wait=evict.wait):
    rows = evict.candidates(r, programs)
    if word:
        rows = evict.pick(rows, word)
    s.line()
    if not rows:
        s.para("No app of that name may be asked to leave. The system, coding agents and the terminal you type in are never evicted." if word else "There is no app here that could be asked to leave.")
        s.line()
        return 1
    if word and len(rows) > 1:
        s.para("More than one app fits: " + ", ".join(clean(t["name"]) for t in rows[:8]))
        s.line()
        return 1
    t = rows[0]
    name = clean(t["name"])
    s.para("%s holds %s in RAM and %s stored. Rent: %s." % (name, size(t["held"]), size(t["away"]), money(t["rent"], r["price"]["currency"], s.fancy)), names=("bold",))
    if t["copies"] > 1:
        s.para("%d separate copies of it run. All of them would be asked." % t["copies"])
    how = {"Linux": "This sends the normal request to end (SIGTERM). Save your work in it first.", "Windows": "This asks its windows to close, like the X in the corner. It may ask you to save, and it may stay."}
    s.para(how.get(r["system"], "This sends the same request as Quit in its menu. It may ask you to save, and it may stay."), names=("dim",))
    if not (sys.stdin.isatty() if typing is None else typing):
        s.para("Nothing was done. Evicting needs a person at the keyboard.")
        s.line()
        return 1
    try:
        s.out.flush()
        yes = ask("  Ask %s to leave? [y/N] " % name).strip().lower() in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        yes = False
        s.line()
    if not yes:
        s.para("Kept. %s stays." % name)
        s.line()
        return 0
    if not quit_them(t["mains"]):
        s.para("%s did not take the request. Close it yourself if you want it gone." % name)
        code = 1
    elif wait(t["pids"]):
        s.para("%s has left. It held %s in RAM and %s stored." % (name, size(t["held"]), size(t["away"])), names=("good",))
        code = 0
    else:
        s.para("%s got the request but some of it is still running. It may be waiting for you to save. Nothing was forced." % name)
        code = 1
    s.line()
    return code


def do_prices(s):
    s.line()
    for r in prices.rows():
        s.para("%s   %s per GB" % (r["name"], money(r["each"], r["currency"], s.fancy)), names=("bold",))
        s.para("%s for %.0f GB, %s. Read on %s." % (money(r["price"], r["currency"], s.fancy), r["gigabytes"], r["what"], r["date"]), 4)
        s.line("    " + s.paint(r["source"], "dim"))
    s.line()
    s.para("Use one with --price ddr4, or type your own price per GB: --price 9.50", names=("dim",))
    s.line()
    return 0


def do_uninstall(s, home, yes, ask=input):
    """Remove what install.sh wrote, and nothing else."""
    root, start = os.path.join(home, ".ram-rent"), os.path.join(home, ".local", "bin", "ram-rent")
    try:
        with open(start, encoding="utf-8", errors="replace") as f:
            ours = "# ram-rent launcher" in f.read(200)
    except OSError:
        ours = False
    found = [p for p, ok in ((root, os.path.isdir(root) and not os.path.islink(root)), (start, ours)) if ok]
    if not found:
        s.para("Nothing to remove. install.sh was not used here.")
        return 0
    s.para("This removes: " + ", ".join(p.replace(home, "~", 1) for p in found))
    if not yes:
        try:
            s.out.flush()
            if ask("  Remove? [y/N] ").strip().lower() not in ("y", "yes"):
                s.para("Nothing was removed.")
                return 1
        except (EOFError, KeyboardInterrupt):
            s.line()
            s.para("Nothing was removed.")
            return 1
    for p in found:
        if os.path.isdir(p):
            shutil.rmtree(p)
        else:
            os.remove(p)
    s.para("Removed.")
    return 0


def parser():
    p = argparse.ArgumentParser(prog="ram-rent", description=ABOUT, epilog="No admin rights, no network. evict asks you first and never forces.", allow_abbrev=False)
    p.add_argument("--version", action="version", version="ram-rent " + __version__)
    p.add_argument("--price", metavar="P", help="a name from `ram-rent prices`, or your own price for 1 GB, for example 9.50")
    p.add_argument("--all", action="store_true", help="show every tenant")
    p.add_argument("--json", action="store_true", help="the bill for scripts, in bytes")
    sub = p.add_subparsers(dest="command", metavar="command")
    c = sub.add_parser("card", help="save the bill as a picture")
    c.add_argument("--no-names", action="store_true", help="leave out the names of all apps")
    c.add_argument("--out", metavar="FOLDER", help="where to save it. Without this: the folder you are in")
    e = sub.add_parser("evict", help="ask one app to quit, after your yes")
    e.add_argument("app", nargs="?", help="its name. Without a name: the app with the highest rent")
    sub.add_parser("prices", help="the price list with dates and links")
    sub.add_parser("row", help="one line for the table in the README")
    u = sub.add_parser("uninstall", help="remove what install.sh wrote")
    u.add_argument("--yes", action="store_true", help="do not ask")
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    s = Screen()
    try:
        if a.command == "uninstall":
            return do_uninstall(s, os.path.expanduser("~"), a.yes)
        if a.command == "prices":
            return do_prices(s)
        price = prices.choose(a.price)
        if price is None:
            s.para("--price takes a number, for example 9.50, or one of: " + ", ".join(r["name"] for r in prices.rows()))
            return 2
        s.status("" if a.json else "Asking every program what it holds. This takes a few seconds.")
        r, programs = bill.gather(price)
        s.status("")
        if r is None:
            s.para("ram-rent could not read the list of programs here. It knows macOS, Linux and Windows.")
            return 1
        if a.json:
            s.out.write(json.dumps(bill.public(r), indent=2) + "\n")
            return 0
        if a.command == "card":
            return do_card(s, r, a)
        if a.command == "evict":
            return do_evict(s, r, programs, a.app)
        if a.command == "row":
            s.line(row_line(r))
            return 0
        show(s, r, None if a.all else SHOWN)
        return 0
    except BrokenPipeError:  # the reader, for example `head`, has closed early
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
        return 0
    except KeyboardInterrupt:
        s.line()
        return 130
