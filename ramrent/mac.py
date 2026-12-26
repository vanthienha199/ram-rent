"""macOS: what every running program holds. Read only, no admin rights.

`top` is Apple's own tool. It may look at the programs of all users, so it knows more than we may ask ourselves.
  MEM     the "physical memory footprint", the number Activity Monitor shows as Memory
  CMPRS   the part of it that is not in plain RAM any more: squeezed by the compressor, or moved to the disk
So MEM - CMPRS should be what sits in RAM right now. For graphics it is not: `top` leaves pictures and video frames that
were squeezed or moved out of CMPRS, so they look as if they were in RAM. On the test Mac one Chrome helper seemed to hold
1,081 MB and really held 63 MB. So the bigger programs are asked a second time with Apple's `footprint`, which gets it right.
"""
import ctypes
import json
import os
import re
import shutil
import struct
import tempfile

from .run import run

U32, U64 = ctypes.c_uint32, ctypes.c_uint64
UNITS = {"B": 1, "K": 2 ** 10, "M": 2 ** 20, "G": 2 ** 30, "T": 2 ** 40}
TOP = ["/usr/bin/top", "-l", "1", "-n", "100000", "-stats", "pid,ppid,uid,mem,cmprs,command"]
BIG = 16 * 2 ** 20  # programs that seem to hold at least this much are asked again
ROW = re.compile(r"\s*(\d+)[*+-]?\s+(\d+)\s+(\d+)\s+([\d.]+)([BKMGT])[+-]?\s+([\d.]+)([BKMGT])[+-]?\s?(.*)")
_c = None


class VMStats(ctypes.Structure):
    """struct vm_statistics64 from <mach/vm_statistics.h>, in the order Apple publishes it."""
    _fields_ = [(n, U32) for n in ("free", "active", "inactive", "wire")] + \
               [(n, U64) for n in ("zero_fill", "reactivations", "pageins", "pageouts", "faults", "cow_faults", "lookups", "hits", "purges")] + \
               [(n, U32) for n in ("purgeable", "speculative")] + \
               [(n, U64) for n in ("decompressions", "compressions", "swapins", "swapouts")] + \
               [(n, U32) for n in ("compressor_pages", "throttled", "external", "internal")] + [("uncompressed_in_compressor", U64)]


def libc():
    global _c
    if _c is None:
        _c = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
        _c.mach_host_self.restype = U32
        _c.host_statistics64.argtypes = [U32, ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(U32)]
        _c.host_page_size.argtypes = [U32, ctypes.POINTER(ctypes.c_ulong)]
        _c.proc_pidpath.argtypes = [ctypes.c_int, ctypes.c_void_p, U32]
        _c.sysctlbyname.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), ctypes.c_void_p, ctypes.c_size_t]
    return _c


def sysctl(name, size=256):
    buf, n = ctypes.create_string_buffer(size), ctypes.c_size_t(size)
    return None if libc().sysctlbyname(name.encode(), buf, ctypes.byref(n), None, 0) else buf.raw[:n.value]


def path_of(pid):
    buf = ctypes.create_string_buffer(4096)
    n = libc().proc_pidpath(pid, buf, 4096)
    return os.fsdecode(buf.raw[:n]) if n > 0 else ""


def words_of(pid):
    """The first start arguments of one of your own programs. They can hold private things: see tenants.py, which
    compares them with short fixed patterns and never passes them on."""
    mib, buf, n = (ctypes.c_int * 3)(1, 49, pid), ctypes.create_string_buffer(262144), ctypes.c_size_t(262144)  # KERN_PROCARGS2
    if libc().sysctl(mib, 3, buf, ctypes.byref(n), None, ctypes.c_size_t(0)) or n.value < 8:
        return []
    count = struct.unpack("i", buf.raw[:4])[0]
    rest = buf.raw[4:n.value]
    rest = rest[rest.find(b"\0"):].lstrip(b"\0")  # skip the path of the program
    return [w.decode("utf-8", "replace") for w in rest.split(b"\0")[:max(0, min(count, 12))]]


def responsible(pid):
    """The app a helper of the system works for, as macOS sees it. An unpublished call, so it may be missing."""
    try:
        return libc().responsibility_get_pid_responsible_for_pid(pid)
    except AttributeError:
        return -1


def parse(text):
    """[(pid, parent, user, held, away, short name)] from the output of `top`."""
    out, inside = [], False
    for line in text.split("\n"):
        if line.startswith("PID"):
            inside = True
        elif inside:
            m = ROW.match(line)
            if m:
                mem, away = float(m[4]) * UNITS[m[5]], float(m[6]) * UNITS[m[7]]
                out.append((int(m[1]), int(m[2]), int(m[3]), int(max(0, mem - away)), int(away), m[8].strip()))
    return out


def programs():
    code, text, _ = run(TOP, 60)
    out, me = [], os.getuid()
    for pid, parent, user, held, away, short in parse(text) if code == 0 else []:
        if parent == os.getpid() and short == "top":
            continue  # the `top` we have just started
        p = {"pid": pid, "parent": parent, "user": user, "held": held, "away": away, "path": path_of(pid) or short, "words": words_of(pid) if user == me else [], "boss": -1}
        if p["path"].startswith("/System/") and ("com.apple.WebKit." in p["path"] or "Virtualization" in p["path"]):
            p["boss"] = responsible(pid)
        out.append(p)
    return refine(out)


def corrections(report):
    """{pid: (held, away)} from the JSON report of `footprint`. Memory shared by several programs is given to its owner."""
    out, owned = {}, {}
    for part in report.get("shared") or []:
        pid = part.get("specific_to_pid")
        if pid is not None:
            owned[pid] = owned.get(pid, 0) + sum(c.get("swapped", 0) for c in part.get("categories", {}).values())
    for p in report.get("processes") or []:
        whole = (p.get("auxiliary") or {}).get("phys_footprint")
        if whole is not None:
            away = min(whole, sum(c.get("swapped", 0) for c in p.get("categories", {}).values()) + owned.get(p["pid"], 0))
            out[p["pid"]] = (whole - away, away)
    return out


def refine(programs):
    """Ask `footprint` about your bigger programs and put its numbers in place of the ones from `top`."""
    big = [str(p["pid"]) for p in programs if p["user"] == os.getuid() and p["held"] >= BIG]
    if not big:
        return programs
    tmp = tempfile.mkdtemp(prefix="ram-rent-")
    try:
        path = os.path.join(tmp, "f.json")
        run(["/usr/bin/footprint", "--swapped", "-j", path] + [w for pid in big for w in ("-p", pid)], 60)
        with open(path, encoding="utf-8", errors="replace") as f:
            better = corrections(json.load(f))
    except (OSError, ValueError):
        return programs  # an older macOS without it: the numbers of `top` stay
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for p in programs:
        if p["pid"] in better:
            p["held"], p["away"], p["asked"] = better[p["pid"]] + (True,)
    return programs


def machine():
    s, n, page = VMStats(), U32(ctypes.sizeof(VMStats) // 4), ctypes.c_ulong()
    host = libc().mach_host_self()
    ok = not libc().host_statistics64(host, 4, ctypes.byref(s), ctypes.byref(n)) and not libc().host_page_size(host, ctypes.byref(page))
    ram, swap, chip = sysctl("hw.memsize"), sysctl("vm.swapusage"), sysctl("machdep.cpu.brand_string")
    return {"system": "macOS", "chip": chip.split(b"\0")[0].decode("utf-8", "replace") if chip else "", "ram": struct.unpack("Q", ram[:8])[0] if ram else 0,
            "squeezed": s.compressor_pages * page.value if ok else None, "disk": struct.unpack("QQQ", swap[:24])[2] if swap and len(swap) >= 24 else None}
