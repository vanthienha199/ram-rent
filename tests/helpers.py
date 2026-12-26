"""Made-up computers. No number and no name in here comes from a real one."""
import io
import json
import os

from ramrent import bill, prices

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MB, GB = 2 ** 20, 2 ** 30
ME = 501
CHROME = "/Applications/Google Chrome.app/Contents/"
HELPER = CHROME + "Frameworks/Google Chrome Framework.framework/Versions/1/Helpers/Google Chrome Helper (Renderer).app/Contents/MacOS/Google Chrome Helper (Renderer)"


def prog(pid, parent, path, held=10, away=0, words=(), user=ME, boss=-1):
    return {"pid": pid, "parent": parent, "user": user, "held": held * MB, "away": away * MB, "path": path, "words": list(words) or [path], "boss": boss}


def mac_programs():
    return [
        prog(1, 0, "/sbin/launchd", 20, user=0),
        prog(10, 1, "/System/Library/PrivateFrameworks/SkyLight.framework/Resources/WindowServer", 400, 100, user=88),
        prog(100, 1, CHROME + "MacOS/Google Chrome", 300, 200),
        prog(101, 100, HELPER, 200, 900, ["Google Chrome Helper", "--type=renderer", "--lang=en"]),
        prog(102, 100, HELPER, 100, 0, ["Google Chrome Helper", "--type=gpu-process"]),
        prog(110, 1, CHROME + "MacOS/Google Chrome", 50, 0, ["Google Chrome", "--user-data-dir=/tmp/x"]),
        prog(111, 110, HELPER, 50, 0, ["Google Chrome Helper", "--type=utility"]),
        prog(200, 1, "/Applications/Slack.app/Contents/MacOS/Slack", 80, 300),
        prog(201, 200, "/Applications/Slack.app/Contents/Frameworks/Slack Helper.app/Contents/MacOS/Slack Helper", 40, 0, ["Slack Helper", "--type=renderer"]),
        prog(300, 1, "/System/Applications/Utilities/Terminal.app/Contents/MacOS/Terminal", 60),
        prog(301, 300, "/bin/zsh", 2),
        prog(302, 301, "/Users/someone/.local/share/claude/versions/9.9.9", 500, 100, ["claude"]),
        prog(303, 302, "/opt/homebrew/bin/node", 30, 60, ["npm exec @example/server-mcp --token hunter2"]),
        prog(304, 303, "/opt/homebrew/bin/node", 40, 80, ["node", "/x/.bin/thing", "--password=hunter2"]),
        prog(305, 302, "/bin/zsh", 3, 0, ["zsh", "-c", "grep -- --type=renderer notes about mcp"]),
        prog(306, 1, "/opt/homebrew/bin/node", 25, 0, ["node", "/x/node_modules/.bin/mcp-server-example"]),
        prog(307, 301, "/opt/homebrew/bin/node", 70, 0, ["node", "/opt/homebrew/lib/node_modules/@openai/codex/bin/codex.js"]),
        prog(400, 1, "/Applications/Secret Client Project.app/Contents/MacOS/Secret", 90, 10),
        prog(500, 1, "/System/Library/Frameworks/WebKit.framework/XPCServices/com.apple.WebKit.WebContent.xpc/Contents/MacOS/com.apple.WebKit.WebContent", 70, 0, boss=501),
        prog(501, 1, "/Applications/Safari.app/Contents/MacOS/Safari", 30),
        prog(600, 1, "/opt/homebrew/Cellar/python/Frameworks/Python.framework/Versions/3/Resources/Python.app/Contents/MacOS/Python", 15),
        prog(700, 1, "/Users/someone/bin/thing", 5),
    ]


def machine(system="macOS", ram=16, **more):
    return dict({"system": system, "chip": "Apple M9", "ram": ram * GB, "squeezed": 2 * GB, "disk": GB}, **more)


def report(programs=None, price=None, **more):
    return bill.build(mac_programs() if programs is None else programs, machine(**more), prices.choose(price), ME, now=1798185770)


def tenant(r, name):
    return next(t for t in r["tenants"] if t["name"] == name)


class Paper(io.StringIO):
    """A stream that says it can or cannot show Unicode."""

    def __init__(self, encoding="utf-8", tty=False):
        super().__init__()
        self._encoding, self._tty = encoding, tty

    encoding = property(lambda self: self._encoding)

    def isatty(self):
        return self._tty


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def saved():
    return json.loads(read("docs", "data", "this_mac.json"))
