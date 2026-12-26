"""Ask an app to close, the polite way: the same request as Quit in its menu. The app may ask you to save, or stay.

Nothing here can force a program to stop, and nothing here touches the system, coding agents or your own terminal.
"""
import os
import signal
import sys
import time

from . import tenants
from .run import run

# NSRunningApplication.terminate sends the normal Quit request to one exact program number. It is not a kill.
QUIT = """ObjC.import('AppKit');
function run(argv) { return argv.map(function (n) { var a = $.NSRunningApplication.runningApplicationWithProcessIdentifier(parseInt(n));
  return a.isNil() ? 0 : (a.terminate ? 1 : 0); }).join(' '); }"""


def candidates(r, programs, me=None):
    """The tenants that may be asked: normal apps of yours, but not the one you are typing in."""
    keep = tenants.family(programs, me if me is not None else os.getpid())
    return [t for t in r["tenants"] if t["kind"] == "app" and t["mains"] and not keep & set(t["pids"]) and t["name"] not in ("Finder", "GNOME Shell", "KDE Plasma")]


def pick(rows, word):
    """Tenants whose name matches the word: exact first, then the start of the name."""
    low = word.lower()
    exact = [t for t in rows if t["name"].lower() == low]
    return exact or [t for t in rows if t["name"].lower().startswith(low)] or [t for t in rows if low in t["name"].lower()]


def ask_to_quit(pids, platform=sys.platform):
    """Send the request. Returns how many programs took it."""
    if platform == "darwin":
        code, out, _ = run(["/usr/bin/osascript", "-l", "JavaScript", "-e", QUIT] + [str(p) for p in pids], 20)
        return out.split().count("1") if code == 0 else 0
    if platform == "win32":
        return sum(run(["taskkill", "/PID", str(p)], 20)[0] == 0 for p in pids)  # without /F, so it only asks
    done = 0
    for p in pids:
        try:
            os.kill(p, signal.SIGTERM)
            done += 1
        except OSError:
            pass
    return done


def alive(pid, platform=sys.platform):
    if platform == "win32":  # os.kill would send a real signal there, even with the number 0
        return str(pid) in run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"], 20)[1].split()
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass
    return True


def wait(pids, seconds=20, still=alive, sleep=time.sleep):
    """True when all of them have left within the time."""
    for _ in range(int(seconds * 2)):
        if not any(still(p) for p in pids):
            return True
        sleep(.5)
    return False
