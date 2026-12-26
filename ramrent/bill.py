"""Everything the bill says, as plain numbers. The screen, the picture and --json all read from here."""
import sys
import time

from . import tenants

GB = 2.0 ** 30  # memory is sold in units of 1024 x 1024 x 1024 bytes, and called GB on the box


def source():
    if sys.platform == "darwin":
        from . import mac as m
    elif sys.platform == "win32":
        from . import windows as m
    elif sys.platform.startswith("linux"):
        from . import linux as m
    else:
        return None
    return m


def build(programs, machine, price, me, now=None):
    """The report. Rent = memory in RAM x price per GB. Nothing is charged for memory that is not in RAM."""
    rows = tenants.sort_out(programs, me, machine["system"])
    for t in rows:
        t["rent"] = t["held"] / GB * price["each"]
    billed = [t for t in rows if t["kind"] != "system"]
    system = [t for t in rows if t["kind"] == "system"]
    held, away = sum(t["held"] for t in billed), sum(t["away"] for t in billed)
    own = sum(t["held"] for t in system)
    agents = [t for t in rows if t["kind"] == "agent"]
    ram, squeezed = machine["ram"], machine["squeezed"]
    rest = ram - held - own - (squeezed or 0)
    return {"taken": now if now is not None else time.time(), "system": machine["system"], "chip": machine["chip"], "ram": ram, "price": price, "tenants": billed,
            "held": held, "away": away, "rent": held / GB * price["each"], "wish": away / GB * price["each"], "worth": ram / GB * price["each"],
            "own": own, "own_away": sum(t["away"] for t in system), "squeezed": squeezed, "disk": machine["disk"], "rest": max(0, rest), "over": max(0, -rest),
            "checked": sum(1 for p in programs if p.get("asked")), "copies": [(t["name"], t["copies"], t["known"]) for t in sorted(billed, key=lambda t: (-t["copies"], t["name"])) if t["copies"]],
            "agents": {"held": sum(t["held"] for t in agents), "away": sum(t["away"] for t in agents), "count": sum(t["count"] for t in agents), "left": sum(t["left"] for t in agents),
                       "rent": sum(t["rent"] for t in agents)}}


def gather(price):
    """Measure this computer and build the report. None when the system gives no list of programs."""
    m = source()
    if m is None:
        return None, []
    import os
    programs, machine = m.programs(), m.machine()
    if not programs or not machine["ram"]:
        return None, programs
    return build(programs, machine, price, os.getuid() if hasattr(os, "getuid") else 1000), programs


def size(b):
    if b >= 9.95 * GB:
        return "%.1f GB" % (b / GB)
    if b >= GB * .9995:
        return "%.2f GB" % (b / GB)
    return "%.0f MB" % (b / 2 ** 20)


def public(r):
    """The report for --json: no program numbers."""
    out = dict(r, tenants=[{k: v for k, v in t.items() if k not in ("pids", "mains")} for t in r["tenants"]])
    out["copies"] = [{"name": n, "copies": c} for n, c, _ in r["copies"]]
    out["unit"] = "bytes"
    return out
