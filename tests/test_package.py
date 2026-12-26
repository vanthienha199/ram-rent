import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from ramrent import __version__, bill, card
from ramrent.prices import money

from .helpers import ROOT, read, saved

SOURCES = [n for n in sorted(os.listdir(os.path.join(ROOT, "ramrent"))) if n.endswith(".py")]


class Promises(unittest.TestCase):
    """What the README and SECURITY.md promise, checked against the source."""

    def test_no_network_no_shell_no_admin(self):
        for name in SOURCES:
            code = read("ramrent", name)
            for word in ("import socket", "urllib", "http.client", "requests", "shell=True", "os.system", "os.popen", "curl", "eval(", "exec("):
                self.assertNotIn(word, code, name)
            self.assertIsNone(re.search(r"['\"]sudo", code), name)

    def test_only_evict_can_stop_a_program_and_never_by_force(self):
        for name in SOURCES:
            code = read("ramrent", name)
            if name != "evict.py":
                self.assertIsNone(re.search(r"os\.kill|killpg|signal\.|taskkill|\.kill\(|terminate", code), name)
            self.assertNotIn("SIGKILL", code)
            self.assertNotIn('"/F"', code)
            self.assertNotIn("forceTerminate", code)

    def test_who_can_write(self):
        writers = [n for n in SOURCES if re.search(r"""open\([^)]*["'][wax]b?["']|os\.replace|os\.remove|rmtree|copyfile|makedirs""", read("ramrent", n))]
        self.assertEqual(writers, ["card.py", "cli.py", "mac.py"])  # the picture, uninstall, and a temporary folder

    def test_programs_it_starts(self):
        started = set()
        for name in SOURCES:
            started |= set(re.findall(r'"(/usr/(?:bin|sbin)/[^":]+)"', read("ramrent", name)))
        self.assertEqual(started, {"/usr/bin/top", "/usr/bin/footprint", "/usr/bin/osascript", "/usr/bin/qlmanage", "/usr/bin/sips"})


class Papers(unittest.TestCase):
    def test_versions_agree(self):
        self.assertEqual(json.loads(read("package.json"))["version"], __version__)
        self.assertIn('VERSION="%s"' % __version__, read("install.sh"))
        self.assertIn("## " + __version__, read("CHANGELOG.md"))

    def test_no_install_script_in_the_npm_package(self):
        d = json.loads(read("package.json"))
        self.assertNotIn("scripts", d)
        self.assertNotIn("dependencies", d)

    def test_checksum_in_the_installer(self):
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        try:
            import build_release
            self.assertIn(hashlib.sha256(build_release.pack()).hexdigest(), read("install.sh"), "run python3 scripts/build_release.py --write")
        finally:
            sys.path.pop(0)

    def test_readme_numbers_are_the_measured_ones(self):
        d, text = saved(), read("README.md")
        copies = sum(c["copies"] for c in d["copies"])
        for part in (money(d["rent"]), "%d copies" % copies, bill.size(d["held"]), bill.size(d["away"]), bill.size(d["agents"]["held"]), "%d programs" % d["agents"]["count"], money(d["price"]["each"])):
            self.assertIn(part, text)
        self.assertIn(money(d["rent"]), read("docs", "index.html"))

    def test_readme_size_and_words(self):
        text = read("README.md")
        self.assertLess(len(text.encode("utf-8")), 7000)
        for name in ("README.md", "CONTRIBUTING.md", "SECURITY.md", "CHANGELOG.md", "docs/method.md", "docs/index.html"):
            self.assertNotIn("\u2014", read(*name.split("/")), name)

    def test_pictures(self):
        self.assertLess(os.path.getsize(os.path.join(ROOT, "assets", "social-preview.png")), 1000000)
        with open(os.path.join(ROOT, "assets", "social-preview.png"), "rb") as f:
            head = f.read(24)
        self.assertEqual((int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")), (1280, 640))

    def test_links_in_the_papers_exist(self):
        for name in ("README.md", "CONTRIBUTING.md", "SECURITY.md"):
            for link in re.findall(r"\]\(([^)#]+)\)", read(name)):
                if "://" not in link:
                    self.assertTrue(os.path.exists(os.path.join(ROOT, link)), link)


class PictureFonts(unittest.TestCase):
    def test_the_pictures_of_the_repository_name_only_the_open_fonts(self):
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        try:
            import openfont
        finally:
            sys.path.pop(0)
        fonts = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, fonts)
        for _, _, name in openfont.FILES:
            with open(os.path.join(fonts, name), "wb") as f:
                f.write(b"not a real font")
        body = card.text(0, 0, "a", 20) + card.text(0, 0, "b", 20, family=card.MONO)
        with mock.patch.dict(os.environ, {"RAMRENT_FONT_DIR": fonts}):
            out = openfont.use(body)
            self.assertRaises(ValueError, openfont.use, '<text font-family="Arial">c</text>')
        self.assertEqual(re.findall(r'font-family="([^"]*)"', out), [openfont.SANS, openfont.MONO])
        self.assertNotIn("SF ", out)


@unittest.skipIf(sys.platform == "win32", "the installer is for macOS and Linux")
class Installer(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.tar = os.path.join(self.home, "p.tar")
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        try:
            import build_release
            with open(self.tar, "wb") as f:
                f.write(build_release.pack())
        finally:
            sys.path.pop(0)

    def tearDown(self):
        shutil.rmtree(self.home)

    def sh(self, *args):
        p = subprocess.run(args, env={"HOME": self.home, "PATH": "/usr/bin:/bin", "RAM_RENT_FILE": self.tar}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
        return p.returncode, p.stdout.decode("utf-8", "replace")

    def test_install_and_remove(self):
        code, out = self.sh("/bin/bash", os.path.join(ROOT, "install.sh"))
        self.assertEqual(code, 0, out)
        start = os.path.join(self.home, ".local", "bin", "ram-rent")
        self.assertIn(__version__, self.sh(start, "--version")[1])
        self.assertEqual(self.sh(start, "uninstall")[0], 1)  # nobody said yes
        self.assertTrue(os.path.exists(start))
        self.assertEqual(self.sh(start, "uninstall", "--yes")[0], 0)
        self.assertFalse(os.path.exists(start) or os.path.exists(os.path.join(self.home, ".ram-rent")))

    def test_a_changed_download_is_thrown_away(self):
        with open(self.tar, "ab") as f:
            f.write(b"x")
        code, out = self.sh("/bin/bash", os.path.join(ROOT, "install.sh"))
        self.assertEqual(code, 1)
        self.assertIn("checksum", out)
        self.assertFalse(os.path.exists(os.path.join(self.home, ".ram-rent")))


if __name__ == "__main__":
    unittest.main()
