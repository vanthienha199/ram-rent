"""Who is who: turns a list of programs into a list of tenants.

The order of the rules, first match wins:
  1. a known coding agent                                 -> the agent
  2. a program inside an app                              -> the app, with all its helpers
  3. an MCP server, or a helper of one                    -> "MCP helpers"
  4. a program that an agent has started                  -> "Started by agents"
  5. a known program (data/apps.csv)                      -> its name
  6. a part of the system, or a program of another user   -> the system
  7. anything else                                        -> "Other programs"

Start arguments can hold private things such as passwords. They are compared with the fixed patterns in this file and
in data/apps.csv, and never leave it.
"""
import csv
import os
import re

from .prices import DATA

MCP = re.compile(r"(^|[^a-z])mcp([^a-z]|$)")
RUNNERS = ("node", "npm", "npx", "bun", "bunx", "deno", "python", "uv", "docker", "pnpm")
ENGINE = re.compile(r"--type=(renderer|gpu-process|utility|zygote)$")  # only programs built on Chromium start helpers like this
HELPERS, STARTED, OTHERS = "MCP helpers", "Started by agents", "Other programs"
SYSTEM_NAMES = {"macOS": "macOS itself", "Linux": "Linux itself", "Windows": "Windows itself"}
SYSTEM_PLACES = ("/system/", "/usr/libexec/", "/usr/sbin/", "/sbin/", "/library/apple/", "/library/privilegedhelpertools/", "/usr/lib/systemd/", "/lib/systemd/", "c:\\windows\\")


class Book:
    """The list of known programs, data/apps.csv."""

    def __init__(self, rows=None):
        if rows is None:
            with open(os.path.join(DATA, "apps.csv"), encoding="utf-8", newline="") as f:
                rows = [(r["kind"], r["name"], r["match"]) for r in csv.DictReader(f)]
        self.names, self.places, self.kinds = {}, [], {}
        for kind, name, match in rows:
            self.kinds[name] = kind
            for m in match.lower().split("|"):
                if "/" in m:
                    self.places.append((m, kind, name))
                else:
                    self.names.setdefault(m, []).append((kind, name))

    def named(self, word, kinds=None):
        """(kind, name) for the name of a program, else None."""
        return next(((k, n) for k, n in self.names.get(word.lower(), ()) if not kinds or k in kinds), None)

    def placed(self, path, kinds=None):
        """(kind, name) for a program that is known by a part of its path, else None."""
        low = path.lower().replace("\\", "/")
        return next(((k, n) for m, k, n in self.places if m in low and (not kinds or k in kinds)), None)


def base(path):
    word = re.split(r"[\\/]", path)[-1]
    return word[:-4] if word.lower().endswith(".exe") else word


def bundle(path):
    """'Slack' for /Applications/Slack.app/Contents/Frameworks/Slack Helper.app/..., else ''. The outermost app counts."""
    m = re.search(r"/([^/]+)\.app/", path)
    return m[1] if m and not path.startswith(("/System/Library/", "/usr/")) and "/Python.framework/" not in path else ""


def agent_of(p, book):
    """The name of the coding agent this program is, else ''."""
    word, only = base(p["path"]), ("agent",)
    found = book.placed(p["path"], only)
    if not found and not bundle(p["path"]):
        found = book.named(word, only)
        if not found and word.lower().startswith(RUNNERS):
            for w in p["words"][:4]:
                if not w.startswith("-") and (" " not in w or w.startswith("/")):
                    found = found or book.named(base(w), only) or book.placed(w, only)
    return found[1] if found else ""


def is_mcp(p):
    word = base(p["path"]).lower()
    return bool(MCP.search(word) or word.startswith(RUNNERS) and any(MCP.search(w.lower()) for w in p["words"][:8]))


def is_engine(p):
    """Is this a helper of a Chromium engine? Chromium on Linux joins its arguments into one, so split that one."""
    words = p["words"][0].split() if len(p["words"]) == 1 else p["words"]
    return any(ENGINE.match(w) for w in words)


def is_system(p, me):
    return p["path"].lower().startswith(SYSTEM_PLACES) or "/" not in p["path"].replace("\\", "/") or p["user"] != me


def sort_out(programs, me, system="macOS", book=None):
    """[tenant] from [program]. A tenant is {name, kind, known, held, away, count, copies, left, pids, mains}.

    copies   how many separate copies of the Chromium engine run inside it
    left     MCP helpers whose agent or app is gone, so nobody seems to need them
    """
    book = book or Book()
    by_pid = {p["pid"]: p for p in programs}
    agents = {p["pid"]: agent_of(p, book) for p in programs}
    apps = {p["pid"]: bundle(p["path"]) for p in programs}
    mcps = {p["pid"] for p in programs if not agents[p["pid"]] and not apps[p["pid"]] and is_mcp(p)}

    def above(p):
        """All programs above this one, nearest first."""
        seen = {p["pid"]}
        while p["parent"] in by_pid and p["parent"] not in seen:
            p = by_pid[p["parent"]]
            seen.add(p["pid"])
            yield p

    def place(p):
        """(name, kind, known) of the tenant this program belongs to."""
        pid = p["pid"]
        if agents[pid]:
            return agents[pid], "agent", True
        boss = by_pid.get(p["boss"])
        app = apps[pid] or (apps[boss["pid"]] if boss else "")
        if app:
            found = book.named(app, ("app", "terminal")) or book.placed(p["path"], ("app",))
            if found or (p["user"] == me or not is_system(p, me)):
                return (found[1], found[0], True) if found else (app, "app", False)
        found = book.placed(p["path"], ("app",))
        if found:
            return found[1], "app", True
        higher = list(above(p))
        if pid in mcps or any(q["pid"] in mcps for q in higher):
            return HELPERS, "agent", True
        if any(agents[q["pid"]] for q in higher):
            return STARTED, "agent", True
        found = book.named(base(p["path"])) or book.placed(p["path"])
        if found and p["user"] == me:
            return found[1], found[0], True
        if is_system(p, me):
            return SYSTEM_NAMES.get(system, "The system"), "system", True
        return OTHERS, "cli", True

    out = {}
    homes = {}
    for p in programs:
        name, kind, known = place(p)
        homes[p["pid"]] = name
        t = out.setdefault(name, {"name": name, "kind": kind, "known": known, "held": 0, "away": 0, "count": 0, "copies": 0, "left": 0, "pids": [], "mains": []})
        t["held"], t["away"], t["count"] = t["held"] + p["held"], t["away"] + p["away"], t["count"] + 1
        t["pids"].append(p["pid"])
    copies = {}
    for p in programs:
        if is_engine(p):  # climb to the program that started the engine
            top = next((q for q in above(p) if not is_engine(q)), None)
            same = top is not None and homes[top["pid"]] == homes[p["pid"]]
            copies.setdefault(homes[p["pid"]], set()).add(top["pid"] if same else -1)
    for name, tops in copies.items():
        out[name]["copies"] = len(tops - {-1}) or 1
    for p in programs:
        higher = list(above(p))
        if homes[p["pid"]] == HELPERS and not any(agents[q["pid"]] or apps[q["pid"]] or book.named(base(q["path"]), ("app", "terminal")) for q in higher):
            out[HELPERS]["left"] += 1
        t = out[homes[p["pid"]]]
        if not higher or homes[higher[0]["pid"]] != t["name"]:
            t["mains"].append(p["pid"])
    return sorted(out.values(), key=lambda t: (-t["held"], -t["away"], t["name"]))


def family(programs, pid):
    """This program and everything above it. Used to keep the terminal you type in off the list for `evict`."""
    by_pid, out = {p["pid"]: p for p in programs}, {pid}
    while pid in by_pid and by_pid[pid]["parent"] not in out:
        pid = by_pid[pid]["parent"]
        out.add(pid)
    return out
