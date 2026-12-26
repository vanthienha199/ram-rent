#!/usr/bin/env python3
"""Compare the numbers of ram-rent with other counters of macOS, and show where they disagree.

    python3 scripts/compare.py            print the table
    python3 scripts/compare.py out.csv    and save it

It prints totals only, never the name of a program.
"""
import csv
import ctypes
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ramrent import mac  # noqa: E402

GB = 2.0 ** 30


def footprints(pids):
    """{pid: bytes} straight from the kernel (proc_pid_rusage, ri_phys_footprint), for your own programs only."""
    call, out = mac.libc().proc_pid_rusage, {}
    call.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    for pid in pids:
        buf = (ctypes.c_uint64 * 64)()
        if call(pid, 0, buf) == 0:
            out[pid] = buf[2 + 7]  # 16 bytes of uuid, then the eighth number of struct rusage_info_v0
    return out


def pages():
    s, n, page = mac.VMStats(), ctypes.c_uint32(ctypes.sizeof(mac.VMStats) // 4), ctypes.c_ulong()
    host = mac.libc().mach_host_self()
    mac.libc().host_statistics64(host, 4, ctypes.byref(s), ctypes.byref(n))
    mac.libc().host_page_size(host, ctypes.byref(page))
    return {k: getattr(s, k) * page.value for k in ("internal", "wire", "external", "free", "compressor_pages", "uncompressed_in_compressor")}


def main():
    a = pages()
    alone, refine = [], mac.refine
    mac.refine = lambda programs: alone.append(sum(p["held"] for p in programs)) or refine(programs)
    programs = mac.programs()
    mac.refine = refine
    kernel, b = footprints([p["pid"] for p in programs if p["user"] == os.getuid()]), pages()
    v = {k: (a[k] + b[k]) / 2 for k in a}  # the middle of just before and just after
    mine = sum(p["held"] + p["away"] for p in programs if p["pid"] in kernel)
    held, away = sum(p["held"] for p in programs), sum(p["away"] for p in programs)
    disk = mac.machine()["disk"] or 0
    rows = [("your programs, RAM + STORED", mine, "the same programs, asked one by one (proc_pid_rusage)", sum(kernel.values())),
            ("all programs, IN RAM", held, "anonymous memory in RAM (vm_stat)", v["internal"]),
            ("all programs, STORED", away, "memory inside the compressor and swap (vm_stat)", v["uncompressed_in_compressor"]),
            ("all programs, IN RAM", held, "the same from top alone (MEM - CMPRS)", alone[0])]
    print("%-30s %9s   %-54s %9s %8s" % ("ram-rent", "GB", "second source", "GB", "differs"))
    for name, x, other, y in rows:
        print("%-30s %9.2f   %-54s %9.2f %+7.1f%%" % (name, x / GB, other, y / GB, (x / y - 1) * 100 if y else 0))
    print("\nSTORED counts memory at its full size. Squeezed it takes %.2f GB in RAM and %.2f GB of swap." % (v["compressor_pages"] / GB, disk / GB))
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["ram_rent", "bytes", "second_source", "bytes"])
            w.writerows((n, int(x), o, int(y)) for n, x, o, y in rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
