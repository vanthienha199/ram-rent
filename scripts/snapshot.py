#!/usr/bin/env python3
"""Take one real reading of this computer and make the public files from it.

    python3 scripts/snapshot.py          measure, then write docs/data/this_mac.json, assets/hero.png and docs/index.html
    python3 scripts/snapshot.py --draw   draw again from the saved reading, without measuring

Only app names from the public list in ramrent/data/apps.csv are kept. Any other app becomes "An app".
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ramrent import bill, card, prices  # noqa: E402

SAVED = os.path.join(ROOT, "docs", "data", "this_mac.json")


def load():
    """The saved reading in the form the program uses."""
    with open(SAVED, encoding="utf-8") as f:
        r = json.load(f)
    r["copies"] = [(c["name"], c["copies"], True) for c in r["copies"]]
    r["tenants"] = [dict(t, pids=[-1], mains=[-1]) for t in r["tenants"]]
    return r


def take():
    r, _ = bill.gather(prices.choose())
    out = bill.public(r)
    out["tenants"] = [dict(t, name=t["name"] if t["known"] else "An app") for t in out["tenants"]]
    out["copies"] = [{"name": n if known else "An app", "copies": c} for n, c, known in r["copies"]]
    with open(SAVED, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")


def main():
    os.makedirs(os.path.dirname(SAVED), exist_ok=True)
    if "--draw" not in sys.argv:
        take()
    r = load()
    import openfont
    import page
    body, w, h = card.build(card.numbers(r))
    print(card.render(openfont.use(body), w, h, os.path.join(ROOT, "assets", "hero.png")))
    print(page.write(r))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    sys.exit(main())
