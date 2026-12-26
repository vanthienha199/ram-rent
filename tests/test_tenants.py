import json
import unittest

from ramrent import bill, tenants

from .helpers import MB, ME, mac_programs, prog, report, tenant


class Grouping(unittest.TestCase):
    def setUp(self):
        self.r = report()

    def test_helpers_belong_to_their_app(self):
        t = tenant(self.r, "Google Chrome")
        self.assertEqual((t["count"], t["held"] // MB, t["away"] // MB), (5, 700, 1100))

    def test_copies_of_the_engine(self):
        self.assertEqual([(n, c) for n, c, _ in self.r["copies"]], [("Google Chrome", 2), ("Slack", 1)])

    def test_a_shell_that_only_mentions_the_words_is_no_browser(self):
        self.assertEqual(tenant(self.r, "Started by agents")["copies"], 0)

    def test_chromium_on_linux_joins_its_arguments(self):
        self.assertTrue(tenants.is_engine(prog(1, 0, "/opt/x", words=["/opt/x --type=renderer --lang=en"])))
        self.assertFalse(tenants.is_engine(prog(1, 0, "/opt/x", words=["/opt/x --type=other"])))

    def test_engine_tree_with_a_zygote_is_one_copy(self):
        p = [prog(1, 0, "/opt/slack/slack"), prog(2, 1, "/opt/slack/slack", words=["slack", "--type=zygote"]), prog(3, 2, "/opt/slack/slack", words=["slack --type=renderer"])]
        self.assertEqual(report(p, system="Linux")["copies"], [("Slack", 1, True)])

    def test_agents_and_their_helpers(self):
        self.assertEqual(tenant(self.r, "Claude Code")["held"] // MB, 500)
        self.assertEqual(tenant(self.r, "Codex")["held"] // MB, 70)
        t = tenant(self.r, "MCP helpers")
        self.assertEqual((t["count"], t["held"] // MB, t["left"]), (3, 95, 1))
        self.assertEqual(tenant(self.r, "Started by agents")["held"] // MB, 3)
        self.assertEqual(self.r["agents"]["count"], 6)

    def test_web_pages_belong_to_the_browser_that_asked(self):
        self.assertEqual(tenant(self.r, "Safari")["held"] // MB, 100)

    def test_python_is_not_an_app(self):
        self.assertEqual(tenant(self.r, "Python")["kind"], "cli")

    def test_system_pays_no_rent(self):
        self.assertNotIn("macOS itself", [t["name"] for t in self.r["tenants"]])
        self.assertEqual(self.r["own"] // MB, 420)

    def test_private_apps_are_marked(self):
        self.assertFalse(tenant(self.r, "Secret Client Project")["known"])

    def test_nothing_is_lost_or_counted_twice(self):
        p = mac_programs()
        self.assertEqual(self.r["held"] + self.r["own"], sum(x["held"] for x in p))
        self.assertEqual(self.r["away"] + self.r["own_away"], sum(x["away"] for x in p))
        pids = [n for t in self.r["tenants"] for n in t["pids"]]
        self.assertEqual(len(pids), len(set(pids)))

    def test_arguments_never_leave(self):
        self.assertNotIn("hunter2", json.dumps(self.r))
        self.assertNotIn("hunter2", json.dumps(bill.public(self.r)))

    def test_circles_do_not_hang(self):
        p = [prog(5, 6, "/x/a", words=["a", "--type=renderer"]), prog(6, 5, "/x/b", words=["b", "--type=renderer"])]
        self.assertEqual(sum(t["count"] for t in tenants.sort_out(p, ME)), 2)
        self.assertEqual(tenants.family(p, 5), {5, 6})

    def test_every_row_of_the_list_is_readable(self):
        book = tenants.Book()
        self.assertEqual({k for k in book.kinds.values()}, {"agent", "terminal", "app", "cli"})
        self.assertEqual(book.named("CODE", ("app",)), ("app", "Visual Studio Code"))
        self.assertEqual(book.named("claude"), ("agent", "Claude Code"))
        self.assertEqual(book.named("claude", ("app",)), ("app", "Claude"))


class Sums(unittest.TestCase):
    def test_rent_is_memory_times_price(self):
        r = report(price="10")
        self.assertAlmostEqual(tenant(r, "Google Chrome")["rent"], 700 / 1024 * 10)
        self.assertAlmostEqual(r["rent"], sum(t["rent"] for t in r["tenants"]))
        self.assertAlmostEqual(r["worth"], 160)

    def test_the_building_adds_up(self):
        r = report()
        self.assertEqual(r["held"] + r["own"] + r["squeezed"] + r["rest"], r["ram"])

    def test_too_much_is_said_not_hidden(self):
        r = report(ram=2)
        self.assertEqual(r["rest"], 0)
        self.assertGreater(r["over"], 0)

    def test_sizes(self):
        self.assertEqual([bill.size(x) for x in (0, 500 * MB, 1023.8 * MB, 1.5 * bill.GB, 12 * bill.GB)], ["0 MB", "500 MB", "1.00 GB", "1.50 GB", "12.0 GB"])


if __name__ == "__main__":
    unittest.main()
