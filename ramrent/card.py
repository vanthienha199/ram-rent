"""Draw the share picture with tools the computer already has.

The picture gets numbers and fixed words. The name of an app gets in only when it is on the public list in
data/apps.csv, so the name of a private project can never slip into a picture.
"""
import math
import os
import shutil
import sys
import tempfile
import time
from html import escape

from .bill import GB, size
from .prices import money
from .run import run

BRICK, DEEP, PAPER, INK, SOFT, PALE = "#C2452D", "#A5371F", "#FBF6EA", "#1F1A17", "#6F6459", "#FFD9CC"
FONT = "-apple-system, 'SF Pro Display', 'Helvetica Neue', 'Segoe UI', sans-serif"
MONO = "'SF Mono', Menlo, Consolas, 'DejaVu Sans Mono', monospace"
W, H = 1600, 900
SITE = "github.com/vanthienha199/ram-rent"


def text(x, y, s, px, fill=INK, weight=600, anchor="start", family=FONT, spacing=0):
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-family="{family}" font-size="{px:.1f}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{spacing}">{escape(str(s))}</text>')


def numbers(r, names=True):
    """The only things of a report that may reach a picture."""
    rows, hidden = [], 0
    for t in r["tenants"][:7]:
        if names and t["known"]:
            word = t["name"]
        elif t["kind"] == "agent":
            word = "Coding agents"
        else:
            hidden += 1
            word = "App %d" % hidden if not names else "An app"
        rows.append((word, t["held"], t["rent"], t["kind"] == "agent"))
    if not names:  # one line for all agents, so their names do not show either
        agents = [x for x in rows if x[3]]
        if agents:
            rows = [x for x in rows if not x[3]] + [("Coding agents", sum(x[1] for x in agents), sum(x[2] for x in agents), True)]
            rows.sort(key=lambda x: -x[1])
    chip = r["chip"] if r["chip"].startswith(("Apple M", "Intel", "AMD", "12th", "13th", "14th", "11th")) else ""
    return {"rows": rows, "more": len(r["tenants"]) - len(r["tenants"][:7]), "held": r["held"], "rent": r["rent"], "away": r["away"], "wish": r["wish"], "copies": sum(c for _, c, _ in r["copies"]),
            "apps": len(r["copies"]), "agents": r["agents"]["count"], "each": r["price"]["each"], "currency": r["price"]["currency"], "price_date": r["price"]["date"],
            "ram": r["ram"], "chip": chip, "system": r["system"], "taken": r["taken"]}


def date(t):
    return time.strftime("%b ", t) + "%d, %d" % (t.tm_mday, t.tm_year)


def receipt(n, x, y, w):
    """The paper bill, with a torn lower edge. Returns (svg, height)."""
    cur, m, line = n["currency"], 40, 43
    rows = n["rows"] + ([("%d smaller tenants" % n["more"], n["held"] - sum(a[1] for a in n["rows"]), n["rent"] - sum(a[2] for a in n["rows"]), False)] if n["more"] > 0 else [])
    h = 188 + line * len(rows) + 140
    teeth, step = [], 22
    count = int(w / step)
    for i in range(count + 1):
        teeth.append("L%.1f %.1f" % (x + w - i * w / count, y + h - (0 if i % 2 else 13)))
    path = f'M{x} {y} H{x+w} {" ".join(teeth)} Z'
    out = f'<path d="{path}" fill="{DEEP}" transform="translate(16 18)"/><path d="{path}" fill="{PAPER}"/>'
    left, right, mid = x + m, x + w - m, x + w - m - 150
    out += text(left, y + 74, "RENT DUE", 42, INK, 800, family=MONO, spacing=1)
    out += text(right, y + 70, date(time.localtime(n["taken"])), 21, SOFT, 500, "end", MONO)
    out += text(left, y + 114, "1 GB of RAM = %s" % money(n["each"], cur), 22, SOFT, 500, family=MONO)
    dash = f'<line x1="{left}" x2="{right}" y1="{{0}}" y2="{{0}}" stroke="{INK}" stroke-width="2" stroke-dasharray="7 7"/>'
    out += dash.format(y + 140)
    at = y + 188
    for name, held, rent, agent in rows:
        name = name if len(name) <= 20 else name[:19].rstrip() + "."
        out += text(left, at, name, 25, INK, 600, family=MONO) + text(mid, at, size(held), 22, SOFT, 500, "end", MONO) + text(right, at, money(rent, cur), 25, INK, 600, "end", MONO)
        at += line
    out += dash.format(at - 16)
    out += text(left, at + 42, "TOTAL", 36, INK, 800, family=MONO) + text(right, at + 42, money(n["rent"], cur), 40, BRICK, 800, "end", MONO)
    out += text(left, at + 84, "Stored, not in RAM: %s. No rent." % size(n["away"]), 20, SOFT, 500, family=MONO)
    return out, h


def build(n):
    """Return (svg text, width, height). `n` comes from numbers()."""
    w, h, m, cur = W, H, 84, n["currency"]
    out = [f'<rect width="{w}" height="{h}" fill="{BRICK}"/>']
    for r in range(15):  # a brick wall, quiet
        for c in range(-1, 9):
            out.append(f'<rect x="{c*200+(100 if r % 2 else 0)+4}" y="{r*62+4}" width="192" height="54" rx="4" fill="{DEEP}" opacity="{.16 if (r*7+c*3) % 5 else .34}"/>')
    paper, tall = receipt(n, 0, 0, 640)
    top = max(26, (h - tall) / 2)
    out.append(f'<g transform="translate(876 {top:.0f}) rotate(1.6 320 {tall/2:.0f})">{paper}</g>')
    out.append(text(m, 112, "ram-rent", 36, PALE, 700, family=MONO))
    y = 232
    for t in ("My apps owe", money(n["rent"], cur), "for the RAM", "they sit in."):
        big = t == money(n["rent"], cur)
        px = min(150, 700 / max(1, len(t)) / .56) if big else 88
        y += 62 if big else 0
        out.append(text(m, y, t, px, PAPER, 850, spacing=-3))
        y += 96
    if n["copies"]:
        c = "%d" % n["copies"]
        out.append(text(m, 724, c, 108, PAPER, 850, spacing=-4))
        lead = m + 62 * len(c) + 26
        out.append(text(lead, 678, "cop%s of the Chromium browser" % ("y" if c == "1" else "ies"), 34, PAPER, 700))
        out.append(text(lead, 720, "engine running, in %d app%s" % (n["apps"], "" if n["apps"] == 1 else "s"), 34, PAPER, 700))
    facts = [t for t in (n["chip"], "%.0f GB of RAM" % (n["ram"] / GB)) if t]
    out.append(text(m, h - 92, ", ".join(facts) + ". One moment on one computer.", 24, PALE, 600))
    words = "Rent = shop price of that much RAM" + (", read %s" % date(time.strptime(n["price_date"], "%Y-%m-%d")) if n["price_date"] else ", my own price")
    out.append(text(m, h - 58, words, 24, PALE, 600))
    out.append(text(m, h - 24, SITE, 22, PALE, 600, family=MONO))
    return "".join(out), w, h


def strip(path):
    """Remove everything from a PNG that is not the picture itself, so no hidden text travels with it."""
    with open(path, "rb") as f:
        data = f.read()
    out, i = [data[:8]], 8
    while data[:8] == b"\x89PNG\r\n\x1a\n" and i + 12 <= len(data):
        n = int.from_bytes(data[i:i + 4], "big")
        if data[i + 4:i + 8] in (b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND", b"sRGB"):
            out.append(data[i:i + 12 + n])
        i += 12 + n
    if len(out) > 3:
        with open(path, "wb") as f:
            f.write(b"".join(out))


def draw(tmp, body, w, h, ground):
    """Make a PNG in the folder tmp and return its path, or None."""
    src, png = os.path.join(tmp, "card.svg"), os.path.join(tmp, "card.svg.png")
    head = '<svg xmlns="http://www.w3.org/2000/svg" width="{0}" height="{1}" viewBox="0 0 {0} {1}">'
    if sys.platform == "darwin":  # Quick Look draws squares, so draw on a square and crop
        side = max(w, h)
        dx, dy = math.floor((side - w) / 2), math.floor((side - h) / 2)
        with open(src, "w", encoding="utf-8") as f:
            f.write(head.format(side, side) + f'<rect width="{side}" height="{side}" fill="{ground}"/><g transform="translate({dx} {dy})">{body}</g></svg>')
        run(["/usr/bin/qlmanage", "-t", "-s", str(side), "-o", tmp, src], 40)
        if os.path.exists(png):
            run(["/usr/bin/sips", "--cropToHeightWidth", str(h), str(w), png], 20)
    else:
        with open(src, "w", encoding="utf-8") as f:
            f.write(head.format(w, h) + body + "</svg>")
        for tool in (["rsvg-convert", "-o", png, src], ["inkscape", src, "--export-filename=" + png], ["magick", src, png]):
            if run(tool, 60)[0] == 0 and os.path.exists(png):
                break
    return png if os.path.exists(png) and os.path.getsize(png) > 2000 else None


def render(body, w, h, path, ground=BRICK):
    """Save as PNG, or as SVG next to it when no tool here can draw. Returns the path that was written."""
    tmp = tempfile.mkdtemp(prefix="ram-rent-")
    try:
        png = draw(tmp, body, w, h, ground)
        if png:
            strip(png)
            shutil.copyfile(png, path)
            return path
        alt = os.path.splitext(path)[0] + ".svg"
        with open(alt, "w", encoding="utf-8") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>' % (w, h, w, h, body))
        return alt
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def save(n, path):
    return render(*build(n), path)
