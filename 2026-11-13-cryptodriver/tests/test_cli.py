"""CLI: exit 0 ATTRIBUTED / 1 NO_STORY / 2 CANNOT_MEASURE, and it must never traceback."""
import contextlib
import datetime as dt
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

from cryptodriver.cli import main
from fixtures import NOW, UNRELATED_HEADLINE, btc_row, coin_row, fng_doc, rss

UTC = dt.timezone.utc
NVDA = (
    "Bitcoin slides toward $71K as Nvidia stock tumbles after Huang steps down",
    dt.datetime(2026, 11, 12, 15, 46, 6, tzinfo=UTC),
    "https://cointelegraph.com/news/bitcoin-slides-toward-71k",
)
ROWS = [
    coin_row("btc", "Bitcoin", 68452.0, -6.85236, when=NOW - dt.timedelta(minutes=20)),
    coin_row("eth", "Ethereum", 1914.0, -6.27503, when=NOW - dt.timedelta(minutes=20)),
    coin_row("xmr", "Monero", 118.0, -8.64539, when=NOW - dt.timedelta(minutes=20)),
    coin_row("zec", "Zcash", 902.73, -7.93548, when=NOW - dt.timedelta(minutes=20)),
    coin_row("leo", "LEO Token", 8.1, 0.40029, when=NOW - dt.timedelta(minutes=20)),
]
NOW_ARG = NOW.strftime("%Y-%m-%dT%H:%M:%SZ")


class CliCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="cryptodriver-test-")
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        for name in os.listdir(self.dir):
            os.unlink(os.path.join(self.dir, name))
        os.rmdir(self.dir)

    def write(self, name, content):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        return path

    def tape(self, rows=None):
        return self.write("cg.json", json.dumps(rows if rows is not None else ROWS))

    def feed(self, items=None):
        return self.write("feed.xml", rss(items if items is not None else [NVDA]))

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main([str(a) for a in argv])
        return code, out.getvalue(), err.getvalue()


class TestExitCodes(CliCase):
    def test_attributed_exits_zero(self):
        code, out, _ = self.run_cli(self.tape(), "--feed", self.feed(), "--subject", "btc", "--now", NOW_ARG)
        self.assertEqual(code, 0)
        self.assertIn("ATTRIBUTED", out)

    def test_no_story_exits_one(self):
        code, out, _ = self.run_cli(self.tape(), "--feed", self.feed(), "--now", NOW_ARG)
        self.assertEqual(code, 1)
        self.assertIn("NO_STORY", out)
        self.assertIn("xmr", out.lower())

    def test_missing_feed_argument_exits_two(self):
        code, _, err = self.run_cli(self.tape(), "--now", NOW_ARG)
        self.assertEqual(code, 2)
        self.assertIn("no feed", err.lower())

    def test_stale_tape_exits_two(self):
        later = (NOW + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
        code, out, _ = self.run_cli(self.tape(), "--feed", self.feed(), "--subject", "btc", "--now", later)
        self.assertEqual(code, 2)
        self.assertIn("CANNOT_MEASURE", out)

    def test_missing_tape_file_exits_two_without_traceback(self):
        code, _, err = self.run_cli(
            os.path.join(self.dir, "nope.json"), "--feed", self.feed(), "--now", NOW_ARG
        )
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)

    def test_unparseable_feed_exits_two_without_traceback(self):
        bad = self.write("bad.xml", "<html>blocked</html>")
        code, _, err = self.run_cli(self.tape(), "--feed", bad, "--now", NOW_ARG)
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)

    def test_unknown_subject_exits_two_with_a_reason(self):
        code, _, err = self.run_cli(
            self.tape(), "--feed", self.feed(), "--subject", "doge", "--now", NOW_ARG
        )
        self.assertEqual(code, 2)
        self.assertIn("doge", err)


class TestOutput(CliCase):
    def test_text_report_names_the_headline_and_the_url(self):
        code, out, _ = self.run_cli(self.tape(), "--feed", self.feed(), "--subject", "btc", "--now", NOW_ARG)
        self.assertIn("Nvidia stock tumbles", out)
        self.assertIn(NVDA[2], out)

    def test_text_report_shows_the_matched_tokens(self):
        _, out, _ = self.run_cli(self.tape(), "--feed", self.feed(), "--subject", "btc", "--now", NOW_ARG)
        self.assertIn("bitcoin", out.lower())

    def test_json_round_trips_and_carries_the_verdict(self):
        code, out, _ = self.run_cli(
            self.tape(), "--feed", self.feed(), "--subject", "btc", "--now", NOW_ARG, "--format", "json"
        )
        doc = json.loads(out)
        self.assertEqual(doc["verdict"], "ATTRIBUTED")
        self.assertEqual(doc["exit"], 0)
        self.assertEqual(doc["subject"]["symbol"], "btc")
        self.assertTrue(doc["matches"])

    def test_json_reports_breadth_and_coverage(self):
        _, out, _ = self.run_cli(
            self.tape(), "--feed", self.feed(), "--now", NOW_ARG, "--format", "json"
        )
        doc = json.loads(out)
        self.assertEqual(doc["breadth"]["negative"], 4)
        self.assertEqual(doc["breadth"]["total"], 5)
        self.assertEqual(doc["stables_excluded"], 0)
        self.assertEqual(doc["verdict"], "NO_STORY")

    def test_fear_and_greed_is_reported_as_context(self):
        fng = self.write("fng.json", fng_doc())
        _, out, _ = self.run_cli(
            self.tape(), "--feed", self.feed(), "--subject", "btc", "--now", NOW_ARG, "--fng", fng
        )
        self.assertIn("Extreme Fear", out)

    def test_bad_fng_does_not_change_the_verdict(self):
        fng = self.write("fng.json", "{not json")
        code, _, _ = self.run_cli(
            self.tape(), "--feed", self.feed(), "--subject", "btc", "--now", NOW_ARG, "--fng", fng
        )
        self.assertEqual(code, 0)

    def test_immaterial_but_fresh_still_reports_the_move(self):
        rows = [
            coin_row("btc", "Bitcoin", 1.0, -0.4, when=NOW - dt.timedelta(minutes=5)),
            coin_row("eth", "Ethereum", 1.0, -0.2, when=NOW - dt.timedelta(minutes=5)),
        ]
        code, out, _ = self.run_cli(
            self.tape(rows), "--feed", self.feed([UNRELATED_HEADLINE]), "--subject", "btc", "--now", NOW_ARG
        )
        self.assertEqual(code, 1)
        self.assertIn("0.40", out)


class TestModuleEntryPoint(CliCase):
    def test_python_dash_m_returns_the_same_exit_code(self):
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env = dict(os.environ)
        env["PYTHONPATH"] = os.path.join(repo, "src")
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "cryptodriver",
                self.tape(),
                "--feed",
                self.feed(),
                "--subject",
                "btc",
                "--now",
                NOW_ARG,
            ],
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("ATTRIBUTED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
