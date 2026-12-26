"""Calm terminal output. Works without colour, in a narrow window, and when the output goes to a file."""
import contextlib
import os
import re
import shutil
import sys
import textwrap
import unicodedata

COLORS = {"rent": "38;5;209", "agent": "38;5;221", "good": "38;5;78", "bad": "38;5;203", "dim": "2", "bold": "1"}
CODES = re.compile(r"\033\[[0-9;]*m")


def clean(name):
    """The name of a program is chosen by its maker, so take out everything that could steer a terminal."""
    return "".join(c for c in name if c.isprintable() and unicodedata.category(c) not in ("Cf", "Cc", "Co")).strip() or "no name"


def cells(text):
    """How many columns a text takes. East Asian letters take two."""
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in CODES.sub("", text))


def cut(text, room, mark="."):
    if cells(text) <= room:
        return text + " " * (room - cells(text))
    while cells(text) > room - len(mark):
        text = text[:-1]
    return cut(text.rstrip() + mark, room, mark)


class Screen:
    def __init__(self, color=None, stream=None):
        self.out = stream or sys.stdout
        self.tty = bool(getattr(self.out, "isatty", lambda: False)())
        plain = "NO_COLOR" in os.environ or os.environ.get("TERM") == "dumb" or (os.name == "nt" and "WT_SESSION" not in os.environ)
        self.color = self.tty and not plain if color is None else color
        self.fancy = "utf" in (getattr(self.out, "encoding", None) or "").lower()
        self.inner = None  # the room inside the paper while one is open

    @property
    def width(self):
        return max(40, min(shutil.get_terminal_size((80, 24)).columns, 80))

    @property
    def room(self):
        return min(self.width - 6, 62)

    @contextlib.contextmanager
    def paper(self):
        """A sheet of paper around everything printed inside, at most 68 columns wide, so it fits a screenshot."""
        flat, c = ("─", "┌┐") if self.fancy else ("-", "++")
        self.line("  " + c[0] + flat * (self.room + 2) + c[1])
        self.inner = self.room
        try:
            yield
        finally:
            self.inner = None
            wide = self.room + 4
            self.line("  " + (("╵" + "╲╱" * wide)[:wide - 1] + "╵" if self.fancy else ("+" + "\\/" * wide)[:wide - 1] + "+"))

    def paint(self, text, *names):
        if not self.color or not names:
            return text
        return "\033[%sm%s\033[0m" % (";".join(COLORS[n] for n in names), text)

    def line(self, text=""):
        if self.inner is not None:
            side = "│" if self.fancy else "|"
            text = "  " + side + " " + text + " " * max(0, self.inner - cells(text)) + " " + side
        self.out.write(text + "\n")

    def rule(self):
        self.line(self.paint(("─" if self.fancy else "-") * self.inner, "dim"))

    def para(self, text, indent=2, names=()):
        room = self.inner if self.inner is not None else self.width - indent - 1
        for row in textwrap.wrap(text, room, break_on_hyphens=False) or [""]:
            self.line(" " * (0 if self.inner is not None else indent) + self.paint(row, *names))

    def status(self, text):
        """One line that is replaced by the next. Printed only in a real terminal."""
        if self.tty and os.environ.get("TERM") != "dumb" and (os.name != "nt" or "WT_SESSION" in os.environ):
            self.out.write("\r\033[K" + ("  " + text if text else ""))
            self.out.flush()
