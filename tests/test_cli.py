import contextlib
import datetime
import io
import json
import os
import tempfile
import unittest
from unittest import mock

from ramrent import bill, card, cli, evict, prices, ui

from .helpers import Paper, mac_programs, report, saved


def shown(work, width=80, encoding="utf-8", color=False):
    with mock.patch.dict(os.environ, {"COLUMNS": str(width)}):
        s = ui.Screen(color, Paper(encoding))
        code = work(s)
    return s.out.getvalue(), code


class Bill(unittest.TestCase):
    def test_fits_every_window(self):
        for width in (40, 52, 60, 80, 200):
            for r in (report(), report(price="99999"), dict(report(), copies=[], tenants=[])):
                text, _ = shown(lambda s: cli.show(s, r), width)
                self.assertLessEqual(max(ui.cells(x) for x in text.split("\n")), min(width, 80), width)

    def test_plain_letters_only_when_needed(self):
        text, _ = shown(lambda s: cli.show(s, report(price="ddr5-eur")), encoding="ascii")
        text.encode("ascii")
        self.assertIn("EUR", text)

    def test_says_the_important_things(self):
        text = " ".join(shown(lambda s: cli.show(s, report()))[0].split())
        for part in ("3 copies of the Chromium browser engine are running", "Google Chrome 2, Slack 1", "1 MCP helper has no living agent", "Once, not per month", "Read on Dec 21, 2026", "up to 420 MB"):
            self.assertIn(part, text)

    def test_no_colour_codes_in_a_file(self):
        self.assertNotIn("\033", shown(lambda s: cli.show(s, report()))[0])
        self.assertFalse(ui.Screen(stream=Paper()).color)
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            self.assertFalse(ui.Screen(stream=Paper(tty=True)).color)

    def test_names_cannot_steer_the_terminal(self):
        self.assertEqual(ui.clean("Ev\033[2Jil\n\u202eapp"), "Ev[2Jilapp")
        self.assertEqual(ui.clean("\n"), "no name")
        self.assertEqual(ui.cells(ui.cut("微信开发者工具微信", 9)), 9)

    def test_all_tenants(self):
        text, _ = shown(lambda s: cli.show(s, report(), 3))
        self.assertIn("smaller tenants", text)
        self.assertNotIn("smaller tenants", shown(lambda s: cli.show(s, report(), None))[0])

    def test_row_hides_private_names(self):
        r = report()
        r["tenants"].sort(key=lambda t: t["name"] != "Secret Client Project")
        self.assertNotIn("Secret", cli.row_line(r))
        self.assertEqual(cli.row_line(report()).count("|"), 9)

    def test_json(self):
        out = io.StringIO()
        with mock.patch.object(bill, "gather", return_value=(report(), [])), contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(["--json"]), 0)
        d = json.loads(out.getvalue())
        self.assertNotIn("pids", d["tenants"][0])

    def test_wrong_price(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--price", "cheap"]), 2)


class Prices(unittest.TestCase):
    def test_every_price_has_a_date_and_a_link(self):
        for r in prices.rows():
            self.assertLessEqual(datetime.date.fromisoformat(r["date"]), datetime.date.today() + datetime.timedelta(days=1))
            self.assertTrue(r["source"].startswith("https://"))
            self.assertTrue(.5 < r["each"] < 500, r["name"])

    def test_choose(self):
        self.assertAlmostEqual(prices.choose()["each"], 439 / 32)
        self.assertEqual(prices.choose("9.5")["each"], 9.5)
        for bad in ("nan", "inf", "-1", "0", "x"):
            self.assertIsNone(prices.choose(bad), bad)

    def test_old_prices_are_called_old(self):
        with mock.patch.object(prices, "age", return_value=200):
            self.assertIn("200 days ago", cli.price_words(report()))


class Evict(unittest.TestCase):
    def ask(self, answer="y", word=None, typing=True, took=1, left=True, me=302):
        self.asked, r, programs = [], report(), mac_programs()
        real = evict.candidates
        with mock.patch.object(evict, "candidates", lambda r, p: real(r, p, me)):
            return shown(lambda s: cli.do_evict(s, r, programs, word, ask=lambda q: answer, typing=typing, quit_them=lambda pids: self.asked.append(pids) or took, wait=lambda pids: left))

    def test_yes(self):
        text, code = self.ask()
        self.assertEqual((code, self.asked), (0, [[100, 110]]))
        self.assertIn("Google Chrome has left", text)

    def test_anything_but_yes_does_nothing(self):
        for answer in ("", "n", "no", "maybe", "yeah"):
            text, code = self.ask(answer)
            self.assertEqual((code, self.asked), (0, []))
            self.assertIn("Kept", text)

    def test_needs_a_person(self):
        self.assertEqual((self.ask(typing=False)[1], self.asked), (1, []))

    def test_system_agents_and_own_terminal_are_safe(self):
        for word in ("macOS", "WindowServer", "Claude Code", "MCP helpers", "Terminal", "Finder", "Python"):
            self.assertEqual((self.ask(word=word)[1], self.asked), (1, []), word)

    def test_an_app_that_hosts_us_is_safe(self):
        names = [t["name"] for t in evict.candidates(report(), mac_programs(), 201)]
        self.assertNotIn("Slack", names)
        self.assertIn("Google Chrome", names)

    def test_it_may_stay(self):
        text, code = self.ask(left=False)
        self.assertEqual(code, 1)
        self.assertIn("Nothing was forced", text)
        self.assertEqual(self.ask(took=0)[1], 1)

    def test_looking_on_windows_sends_no_signal(self):
        with mock.patch.object(os, "kill", side_effect=AssertionError), mock.patch.object(evict, "run", return_value=(0, "slack.exe   77 Console 1 9 K\n", "")):
            self.assertTrue(evict.alive(77, "win32"))
            self.assertFalse(evict.alive(78, "win32"))

    def test_pick(self):
        rows = [{"name": "Slack"}, {"name": "Slack Beta"}, {"name": "Zoom"}]
        self.assertEqual(evict.pick(rows, "slack"), rows[:1])
        self.assertEqual(evict.pick(rows, "sla"), rows[:2])
        self.assertEqual(evict.pick(rows, "oo"), rows[2:])


class Picture(unittest.TestCase):
    def test_private_names_never_reach_it(self):
        svg = card.build(card.numbers(report()))[0]
        self.assertNotIn("Secret", svg)
        self.assertIn("Google Chrome", svg)
        self.assertIn("An app", svg)

    def test_without_names(self):
        n = card.numbers(report(), names=False)
        svg = card.build(n)[0]
        for name in ("Google", "Slack", "Claude", "Codex", "Terminal", "Secret", "MCP"):
            self.assertNotIn(name, svg)
        self.assertEqual(sum(1 for r in n["rows"] if r[0] == "Coding agents"), 1)

    def test_rows_and_rest_add_up(self):
        for names in (True, False):
            n = card.numbers(report(), names)
            self.assertLessEqual(sum(r[1] for r in n["rows"]), n["held"])

    def test_saves_a_picture(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = card.save(card.numbers(report()), os.path.join(tmp, "bill.png"))
            self.assertGreater(os.path.getsize(path), 2000)

    def test_saved_reading_is_public(self):
        for t in saved()["tenants"]:
            self.assertTrue(t["known"] or t["name"] == "An app")


if __name__ == "__main__":
    unittest.main()
