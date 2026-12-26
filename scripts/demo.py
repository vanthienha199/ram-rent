#!/usr/bin/env python3
"""Make the short terminal film assets/demo.gif from the saved reading. Needs ffmpeg and macOS.

    python3 scripts/demo.py

The words and numbers are what the program itself prints for docs/data/this_mac.json. In the film the answer to the
evict question is no, so no app was closed for it.
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import art  # noqa: E402  (sets the path to the program)
import openfont  # noqa: E402
import snapshot  # noqa: E402
from ramrent import card, cli, evict, ui  # noqa: E402

W, H, SIZE, FPS = 1000, 860, 20, 10
PROMPT = "\033[1m$ %s\033[0m"
NOTE = "real numbers from one Mac"


class Paper(io.StringIO):
    encoding = "utf-8"

    def isatty(self):
        return True


def lines_of(work):
    os.environ.update(COLUMNS="78", TERM="xterm-256color")
    os.environ.pop("NO_COLOR", None)
    s = ui.Screen(True, Paper())
    work(s)
    return s.out.getvalue().rstrip("\n").split("\n")


def picture(lines):
    return art.terminal(lines, W, H, SIZE, NOTE)


def typing(command, before=()):
    return [(picture(list(before) + [PROMPT % command[:i] + "\033[2m_\033[0m"]), 1) for i in range(1, len(command) + 1, 3)] + [(picture(list(before) + [PROMPT % command]), 3)]


def story():
    r = snapshot.load()
    start = "ram-rent"
    full = [PROMPT % start] + lines_of(lambda s: cli.show(s, r))
    paper = next(i for i, x in enumerate(full) if "╵" in x) + 1
    facts = next(i for i, x in enumerate(full) if "STORED did not fit" in x)
    out = typing(start)
    out += [(picture(full[:i]), 2) for i in range(3, paper + 1)]     # the bill prints line by line
    out += [(picture(full[:paper]), 12), (picture(full[:facts]), 36)]
    question = "  Ask %s to leave? [y/N] "

    def ask(q):
        nonlocal question
        question = q
        return "n"

    keep, evict.candidates = evict.candidates, lambda r, programs: [t for t in r["tenants"] if t["kind"] == "app"]
    try:
        said = [x for x in lines_of(lambda s: cli.do_evict(s, r, [], None, ask=ask, typing=True))]
    finally:
        evict.candidates = keep
    end = next(i for i, x in enumerate(said) if "Kept" in x)
    screen = [PROMPT % "ram-rent evict"] + said[:end]
    out += typing("ram-rent evict") + [(picture(screen + [question]), 10), (picture(screen + [question + "n"]), 5), (picture(screen + [question + "n"] + said[end:]), 10)]
    body, w, h = card.build(card.numbers(r))
    k = W / w
    out.append((f'<rect width="{W}" height="{H}" fill="{card.BRICK}"/><g transform="translate(0 {(H - h * k) / 2:.1f}) scale({k})">{body}</g>', 24))
    return out


def main():
    if not shutil.which("ffmpeg"):
        print("ffmpeg is needed for the film")
        return 1
    tmp = tempfile.mkdtemp(prefix="ram-rent-film-")
    try:
        names, down = [], (W - H) / 2
        for i, (body, n) in enumerate(story()):
            name = os.path.join(tmp, "f%04d.svg" % i)
            with open(name, "w", encoding="utf-8") as f:
                f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{W}" viewBox="0 0 {W} {W}"><rect width="{W}" height="{W}" fill="{art.GROUND}"/><g transform="translate(0 {down})">{openfont.use(body)}</g></svg>')
            names.append((name, n))
        for i in range(0, len(names), 20):
            subprocess.run(["/usr/bin/qlmanage", "-t", "-s", str(W), "-o", tmp] + [n for n, _ in names[i:i + 20]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=180)
        at = 0
        for name, n in names:  # one file per film frame, so the timing is exact
            for _ in range(n):
                os.link(name + ".png", os.path.join(tmp, "s%05d.png" % at))
                at += 1
        gif = os.path.join(art.ASSETS, "demo.gif")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "2", "-framerate", str(FPS), "-i", os.path.join(tmp, "s%05d.png"), "-vf",
                        "crop=%d:%d:0:%d,split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" % (W, H, down), "-loop", "0", gif], check=True, timeout=180)
        print(gif, os.path.getsize(gif), "%.1f s" % (at / FPS))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
