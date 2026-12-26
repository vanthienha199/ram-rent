#!/usr/bin/env python3
"""Draw assets/social-preview.png from the saved reading, and terminal pictures for demo.py.

    python3 scripts/art.py
"""
import os
import re
import sys
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from ramrent import card  # noqa: E402
from ramrent.card import BRICK, DEEP, MONO, PALE, PAPER, text  # noqa: E402
import openfont  # noqa: E402

ASSETS = os.path.join(ROOT, "assets")
TONES = {"38;5;209": "#FF8A5C", "38;5;221": "#FFD166", "38;5;78": "#5BD19A", "38;5;203": "#FF6B6B", "2": "#A0958A"}
GROUND, BAR, WORDS = "#1D1816", "#2C2421", "#F1E9DD"


def social(n):
    """1280 x 640. The receipt is the real one of the saved reading."""
    w, h, m = 1280, 640, 72
    out = f'<rect width="{w}" height="{h}" fill="{BRICK}"/>'
    for r in range(11):
        for c in range(-1, 8):
            out += f'<rect x="{c*200+(100 if r % 2 else 0)+4}" y="{r*62+4}" width="192" height="54" rx="4" fill="{DEEP}" opacity="{.16 if (r*7+c*3) % 5 else .34}"/>'
    paper, tall = card.receipt(n, 0, 0, 640)
    k = 590 / tall
    out += f'<g transform="translate(730 40) rotate(2) scale({min(k, .78):.3f})">{paper}</g>'
    out += text(m, 104, "ram-rent", 34, PALE, 700, family=MONO)
    for i, t in enumerate(("What do", "your apps", "owe you?")):
        out += text(m, 232 + i * 104, t, 108, PAPER, 850, spacing=-4)
    out += text(m, 528, "A rent bill for the RAM each app holds.", 27, PAPER, 700) + text(m, 570, "One command. Real numbers.", 27, PALE, 600)
    return out, w, h


def terminal(lines, w, h, size, note, cut=None):
    """Draw terminal lines with colour codes. Every piece gets its own place, so the columns stay straight."""
    cell, row, top = size * .602, size * 1.4, 78
    out = f'<rect width="{w}" height="{h}" fill="{GROUND}"/><rect width="{w}" height="46" fill="{BAR}"/>'
    out += text(20, 31, "github.com/vanthienha199/ram-rent", 18, "#FFB59F", 700, family=MONO) + text(w - 20, 31, note, 17, "#A0958A", 600, "end")
    for i, line in enumerate(lines[:cut]):
        col, tone, bold = 0, WORDS, False
        for part in re.split(r"(\033\[[0-9;]*m)", line):
            code = re.fullmatch(r"\033\[([0-9;]*)m", part)
            if code:
                names = code[1]
                tone, bold = WORDS, names == "1" or names.startswith("1;")
                key = names[2:] if names.startswith("1;") else names
                tone = TONES.get(key, tone)
            elif part:
                out += (f'<text xml:space="preserve" x="{20+col*cell:.1f}" y="{top+row*i:.1f}" font-family="Menlo, monospace" font-size="{size}" font-weight="{700 if bold else 400}" '
                        f'fill="{tone}" textLength="{len(part)*cell:.1f}" lengthAdjust="spacingAndGlyphs">{escape(part)}</text>')
                col += len(part)
    return out


def main():
    import snapshot
    body, w, h = social(card.numbers(snapshot.load()))
    path = card.render(openfont.use(body), w, h, os.path.join(ASSETS, "social-preview.png"))
    print(path, os.path.getsize(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
