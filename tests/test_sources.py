"""The three systems. macOS is also measured for real when the tests run on a Mac."""
import os
import subprocess
import sys
import tempfile
import unittest

from ramrent import linux, mac, windows

from .helpers import GB, MB, report

TOP = """Processes: 3 total
PhysMem: 15G used

PID    PPID  UID MEM   CMPRS COMMAND
99     1     0   9377K 8832K StandaloneUpdate
41874* 1214  501 1151M+ 897M- 2.1.354
163    1     88  2G    0B    Window Server
broken line
"""


class Mac(unittest.TestCase):
    def test_parse_top(self):
        rows = mac.parse(TOP)
        self.assertEqual([(r[0], r[1], r[2], r[5]) for r in rows], [(99, 1, 0, "StandaloneUpdate"), (41874, 1214, 501, "2.1.354"), (163, 1, 88, "Window Server")])
        self.assertEqual((rows[1][3] // MB, rows[1][4] // MB), (254, 897))
        self.assertEqual(rows[2][3], 2 * GB)

    def test_corrections_give_shared_memory_to_its_owner(self):
        d = {"processes": [{"pid": 7, "auxiliary": {"phys_footprint": 1000}, "categories": {"IOSurface": {"swapped": 600}, "stack": {"swapped": 100}}},
                           {"pid": 8, "auxiliary": {"phys_footprint": 50}, "categories": {"stack": {"swapped": 90}}}, {"pid": 9, "categories": {}}],
             "shared": [{"specific_to_pid": 7, "categories": {"a": {"swapped": 50}}}, {"pids": [7, 8], "categories": {"b": {"swapped": 999}}}]}
        self.assertEqual(mac.corrections(d), {7: (250, 750), 8: (0, 50)})

    @unittest.skipUnless(sys.platform == "darwin", "needs a Mac")
    def test_a_program_with_a_known_size(self):
        """A program that fills 200 MB with random bytes must show up with 200 MB, plus what Python itself needs."""
        code = "import os,sys\nx=os.urandom(200*2**20)\nprint('ready',flush=True)\nsys.stdin.read()\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "hold.py")
            with open(path, "w") as f:
                f.write(code)
            p = subprocess.Popen([sys.executable, "-I", path], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            try:
                self.assertEqual(p.stdout.readline(), b"ready\n")
                found = [x for x in mac.programs() if x["pid"] == p.pid]
            finally:
                p.communicate(b"")
        self.assertEqual(len(found), 1)
        whole = (found[0]["held"] + found[0]["away"]) / MB
        self.assertGreater(whole, 199)
        self.assertLess(whole, 230)

    @unittest.skipUnless(sys.platform == "darwin", "needs a Mac")
    def test_machine(self):
        m = mac.machine()
        self.assertGreaterEqual(m["ram"], 4 * GB)
        self.assertLess(m["squeezed"], m["ram"])


@unittest.skipIf(sys.platform == "win32", "needs links like the ones in /proc")
class Linux(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.put("meminfo", "MemTotal:       16000000 kB\nSwapTotal: 2000000 kB\nSwapFree: 1500000 kB\n")
        self.put("cpuinfo", "processor : 0\nmodel name\t: Made Up CPU\n")
        status = "Name:\t%s\nPPid:\t%d\nUid:\t%d\t1\t1\t1\nVmRSS:\t  9000 kB\nRssAnon:\t  5000 kB\nRssFile:\t 3000 kB\nRssShmem:\t 1000 kB\nVmSwap:\t  700 kB\n"
        self.put("10/status", status % ("slack", 1, 501))
        self.put("10/smaps_rollup", "00400000-7fff ---p 00000000 00:00 0 [rollup]\nRss: 9000 kB\nPss: 6000 kB\nSwapPss: 400 kB\n")
        self.put("10/cmdline", "/opt/slack/slack\0")
        os.symlink("/opt/slack/slack (deleted)", os.path.join(self.root, "10", "exe"))
        self.put("11/status", status % ("slack", 10, 501))
        self.put("11/smaps_rollup", "Pss: 1000 kB\nSwapPss: 0 kB\n")
        self.put("11/cmdline", "/opt/slack/slack --type=renderer --lang=en")
        os.symlink("/opt/slack/slack", os.path.join(self.root, "11", "exe"))
        self.put("12/status", status % ("postgres", 1, 70))  # another user: no smaps_rollup, no exe
        self.put("13/status", "Name:\tkworker\nPPid:\t2\nUid:\t0\n")  # a thread of the kernel

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, name, text):
        path = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def test_read(self):
        p = {x["pid"]: x for x in linux.programs(self.root)}
        self.assertEqual(sorted(p), [10, 11, 12])
        self.assertEqual((p[10]["held"], p[10]["away"], p[10]["path"]), (6000 * 1024, 400 * 1024, "/opt/slack/slack"))
        self.assertEqual((p[12]["held"], p[12]["away"], p[12]["path"]), (6000 * 1024, 700 * 1024, "postgres"))

    def test_arguments_do_not_become_a_path(self):
        self.put("14/status", "Name:\tchrome\nPPid:\t1\nUid:\t501\t1\t1\t1\nVmRSS:\t 100 kB\n")  # no exe link
        self.put("14/cmdline", "/opt/google/chrome/chrome --type=renderer --origin=https://private.app/x\0")
        p = {x["pid"]: x for x in linux.programs(self.root)}
        self.assertEqual(p[14]["path"], "/opt/google/chrome/chrome")

    def test_whole_bill(self):
        m = linux.machine(self.root)
        self.assertEqual((m["chip"], m["ram"], m["disk"]), ("Made Up CPU", 16000000 * 1024, 500000 * 1024))
        r = report(linux.programs(self.root), system="Linux", ram=16)
        self.assertEqual([(t["name"], t["count"], t["copies"]) for t in r["tenants"]], [("Slack", 2, 1)])
        self.assertEqual(r["own"], 6000 * 1024)


class Windows(unittest.TestCase):
    def test_read(self):
        d = {"programs": [{"pid": 0, "held": 1}, {"pid": 4, "parent": 0, "path": None, "name": "System", "line": None, "held": 1000, "all": 10},
                          {"pid": 8, "parent": 4, "path": "C:\\Program Files\\Slack\\slack.exe", "name": "slack.exe", "line": "slack.exe", "held": 90 * MB, "all": 100 * MB},
                          {"pid": 9, "parent": 8, "path": "C:\\Program Files\\Slack\\slack.exe", "name": "slack.exe", "line": "slack.exe --type=renderer", "held": 10 * MB, "all": 5 * MB},
                          {"pid": 10, "parent": 4, "path": "C:\\Windows\\explorer.exe", "name": "explorer.exe", "line": "", "held": MB, "all": MB}, {"pid": 11, "name": "gone", "held": None}]}
        from ramrent import bill, prices
        r = bill.build(windows.parse(d), {"system": "Windows", "chip": "", "ram": 16 * GB, "squeezed": None, "disk": None}, prices.choose(), 1000)
        self.assertEqual([(t["name"], t["held"] // MB, t["away"] // MB, t["copies"]) for t in r["tenants"]], [("Slack", 100, 10, 1)])
        self.assertEqual(r["own"], MB + 1000)


if __name__ == "__main__":
    unittest.main()
