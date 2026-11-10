import contextlib
import io
import json
import os
import tempfile
import unittest

from starfarm.cli import main

import fixtures


def run(args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = main(args)
    return code, buf.getvalue()


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="starfarm-test-")

    def tearDown(self):
        for name in os.listdir(self.tmp):
            os.unlink(os.path.join(self.tmp, name))
        os.rmdir(self.tmp)

    def write(self, data):
        path = os.path.join(self.tmp, "payload.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        return path

    def farm_payload(self):
        return fixtures.payload(fixtures.farm_cluster(11))

    def organic_payload(self):
        return fixtures.payload(fixtures.organic_tail(24))

    def test_farm_corpus_exits_one(self):
        code, out = run(["classify", self.write(self.farm_payload())])
        self.assertEqual(code, 1, out)

    def test_organic_corpus_exits_zero(self):
        code, out = run(["classify", self.write(self.organic_payload())])
        self.assertEqual(code, 0, out)

    def test_json_output_is_machine_readable(self):
        code, out = run(["classify", self.write(self.farm_payload()), "--json"])
        self.assertEqual(code, 1)
        doc = json.loads(out)
        self.assertEqual(doc["tool"], "starfarm")
        self.assertIn("findings", doc)
        self.assertIn("summary", doc)
        self.assertTrue(any(f["severity"] == "flag" for f in doc["findings"]))

    def test_top_limits_the_reported_findings(self):
        code, out = run(["classify", self.write(self.farm_payload()),
                         "--json", "--top", "2"])
        doc = json.loads(out)
        self.assertEqual(len(doc["findings"]), 2)
        self.assertGreater(doc["summary"]["flagged_total"], 2)

    def test_fail_on_warn_tightens_the_gate(self):
        data = fixtures.payload(
            [fixtures.item(full_name="u/quiet-tool", stars=481, forks=0,
                           issues=0, description="A neat utility")]
            + fixtures.organic_tail(14))
        lenient, _ = run(["classify", self.write(data)])
        strict, _ = run(["classify", self.write(data), "--fail-on", "warn"])
        self.assertEqual(lenient, 0)
        self.assertEqual(strict, 1)

    def test_missing_file_exits_two(self):
        code, out = run(["classify", os.path.join(self.tmp, "absent.json")])
        self.assertEqual(code, 2)
        self.assertIn("absent.json", out)

    def test_malformed_json_exits_two(self):
        path = os.path.join(self.tmp, "broken.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{not json")
        code, out = run(["classify", path])
        self.assertEqual(code, 2)
        self.assertIn("starfarm:", out)

    def test_wrong_shape_exits_two_not_zero(self):
        code, out = run(["classify", self.write({"nope": True})])
        self.assertEqual(code, 2)

    def test_tiny_corpus_exits_two_unmeasured(self):
        data = fixtures.payload([fixtures.item(), fixtures.item(full_name="b/c")])
        code, out = run(["classify", self.write(data)])
        self.assertEqual(code, 2)
        self.assertIn("UNMEASURED", out.upper())

    def test_text_report_names_the_fired_rule(self):
        code, out = run(["classify", self.write(self.farm_payload())])
        self.assertIn("SF-002", out)
        self.assertIn("FLAG", out)

    def test_no_subcommand_prints_usage_and_exits_two(self):
        code, out = run([])
        self.assertEqual(code, 2)

    def test_version_flag_prints_the_version(self):
        code, out = run(["--version"])
        self.assertEqual(code, 0)
        self.assertIn("starfarm", out)

    def test_unknown_subcommand_exits_two(self):
        code, _ = run(["frobnicate"])
        self.assertEqual(code, 2)

    def test_top_zero_is_rejected(self):
        code, out = run(["classify", self.write(self.organic_payload()),
                         "--top", "0"])
        self.assertEqual(code, 2)
        self.assertIn("--top", out)

    def test_min_collision_override_is_honoured(self):
        items = fixtures.farm_cluster(4) + fixtures.organic_tail(20)
        path = self.write(fixtures.payload(items))
        default, out = run(["classify", path])
        strict, strict_out = run(["classify", path, "--min-collision", "4"])
        self.assertNotIn("SF-001", out)
        self.assertIn("SF-001", strict_out)


if __name__ == "__main__":
    unittest.main()
