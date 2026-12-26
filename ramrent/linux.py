"""Linux: what every running program holds, read from /proc. Read only, no admin rights.

  Pss       the memory of a program in RAM. Memory that several programs share is split between them
  SwapPss   the same for the part that was moved to swap
Both are in smaps_rollup, which the kernel shows for your own programs only. For the others RssAnon, RssShmem and VmSwap
from `status` are used. Those are open to everybody, and leave out the files a program has loaded.
"""
import os


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def fields(text):
    """{'Pss': bytes} from lines such as 'Pss:   123 kB'."""
    out = {}
    for line in text.split("\n"):
        key, _, rest = line.partition(":")
        w = rest.split()
        if len(w) == 2 and w[1] == "kB" and w[0].isdigit():
            out[key] = int(w[0]) * 1024
    return out


def programs(root="/proc"):
    out = []
    for name in os.listdir(root):
        if not name.isdigit():
            continue
        at = os.path.join(root, name)
        status = read(os.path.join(at, "status"))
        f = fields(status)
        if "VmRSS" not in f:
            continue  # a thread of the kernel, or a program that has just ended
        head = dict(line.split(":", 1) for line in status.split("\n") if ":" in line)
        roll = fields(read(os.path.join(at, "smaps_rollup")))
        if "Pss" in roll:
            held, away = roll["Pss"], roll.get("SwapPss", f.get("VmSwap", 0))
        else:
            held, away = f.get("RssAnon", 0) + f.get("RssShmem", 0), f.get("VmSwap", 0)
        words = [w for w in read(os.path.join(at, "cmdline")).split("\0") if w][:12]
        try:
            path = os.readlink(os.path.join(at, "exe")).replace(" (deleted)", "")
        except OSError:
            # Chromium joins all its arguments into one word, so keep only the part before the first space
            path = words[0].split()[0] if words and words[0].startswith("/") else head.get("Name", "").strip()
        out.append({"pid": int(name), "parent": int(head.get("PPid", "0")), "user": int(head.get("Uid", "0").split()[0]), "held": held, "away": away, "path": path, "words": words, "boss": -1})
    return out


def machine(root="/proc"):
    f = fields(read(os.path.join(root, "meminfo")))
    chip = next((line.split(":", 1)[1].strip() for line in read(os.path.join(root, "cpuinfo")).split("\n") if line.startswith("model name")), "")
    return {"system": "Linux", "chip": chip, "ram": f.get("MemTotal", 0), "squeezed": f.get("Zswap"), "disk": f["SwapTotal"] - f.get("SwapFree", 0) if "SwapTotal" in f else None}
