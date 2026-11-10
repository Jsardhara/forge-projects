"""Labelled control: does starfarm actually separate farmed stars from adoption?

This is the test Lens' 2026-11-10 follow-up asks for. The fixture
(`fixtures/labelled_corpus.json`) is a real 40-repository `gh api
search/repositories` payload copied verbatim, with hand-assigned ground truth:
16 farm, 21 organic, 3 ambiguous (excluded from every figure, never counted as
a win for either side).

What it measures, in the order the card asks for it:

1. Per-rule precision and recall over the labelled set.
2. Whether the farm repositories that carry NO brand/abuse vocabulary are
   caught by the corpus rules (SF-001/SF-002/SF-003) rather than by the term
   lists -- the design claim under test.
3. Whether a legitimately high-star organic repository comes out CLEAN.
4. The false-positive rate on the organic control.

Run it directly for the printed report:

    PYTHONPATH=src python3 tests/test_labelled_control.py

or as part of the suite (the report prints, then the assertions run):

    PYTHONPATH=src python3 -m unittest discover -s tests

Nothing here touches the network and no flagged repository is cloned, installed
or executed: every input is metadata already on disk.
"""

from __future__ import annotations

import json
import pathlib
import sys
import unittest
from collections import Counter

from starfarm.model import parse_payload
from starfarm.verdict import aggregate

FIXTURE = pathlib.Path(__file__).with_name("fixtures") / "labelled_corpus.json"

CORPUS_CODES = frozenset({"SF-001", "SF-002", "SF-003"})
VOCAB_CODES = frozenset({"SF-010", "SF-011", "SF-012"})
STRUCT_CODES = frozenset({"SF-013", "SF-014"})
FAMILIES = (("corpus", CORPUS_CODES),
            ("vocab", VOCAB_CODES),
            ("structural", STRUCT_CODES))
RANK = {"clean": 0, "info": 1, "warn": 2, "flag": 3}

# The two repositories Lens named as vocabulary misses, plus the third this
# control found, which Lens' vocabulary subset also drops.
NAMED_MISSES = (
    "dhruvthakur11/youtube-ai-video-editing-system",
    "AbhramJohn/instagram-engagement-bot",
    "shammahcharumbira/universal-neural-injector-center",
)

HIGH_STAR = 1000


def load():
    """(raw fixture, Corpus, {full_name: verdict})."""
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    corpus = parse_payload(data)
    labels = {name: entry["verdict"]
              for name, entry in data["labels"].items()}
    return data, corpus, labels


def by_repo(corpus):
    return {finding.repo: finding for finding in aggregate(corpus)}


def family(hit_codes, family_codes):
    return tuple(code for code in hit_codes if code in family_codes)


def measure():
    """Every number the report needs, computed once."""
    data, corpus, labels = load()
    findings = by_repo(corpus)
    farm = sorted(n for n, v in labels.items() if v == "farm")
    organic = sorted(n for n, v in labels.items() if v == "organic")
    ambiguous = sorted(n for n, v in labels.items() if v == "ambiguous")

    # --- per rule -------------------------------------------------------
    per_rule = []
    for code in ("SF-001", "SF-002", "SF-003", "SF-010", "SF-011", "SF-012",
                 "SF-013", "SF-014"):
        hit = [n for n, f in findings.items() if code in f.codes]
        tp = len(set(hit) & set(farm))
        fp = len(set(hit) & set(organic))
        per_rule.append({
            "code": code,
            "scope": ("corpus" if code in CORPUS_CODES else
                      "vocab" if code in VOCAB_CODES else "structural"),
            "hit": len(hit),
            "tp": tp,
            "fp": fp,
            "precision": (tp / len(hit)) if hit else None,
            "recall": tp / len(farm),
        })

    # --- per family (does the family fire at all on this repository) -----
    per_family = []
    for name, codes in FAMILIES:
        hit = [n for n, f in findings.items() if family(f.codes, codes)]
        tp = len(set(hit) & set(farm))
        fp = len(set(hit) & set(organic))
        per_family.append({
            "family": name,
            "hit": len(hit),
            "tp": tp,
            "fp": fp,
            "fn": len(farm) - tp,
            "precision": (tp / len(hit)) if hit else None,
            "recall": tp / len(farm),
        })

    # --- severity confusion matrix over the labelled set -----------------
    def at_least(finding, level):
        return RANK[finding.severity] >= RANK[level]

    matrix = {}
    for level in ("info", "warn", "flag"):
        tp = sum(1 for n in farm if at_least(findings[n], level))
        fp = sum(1 for n in organic if at_least(findings[n], level))
        matrix[level] = {
            "tp": tp, "fn": len(farm) - tp,
            "fp": fp, "tn": len(organic) - fp,
            "recall": tp / len(farm),
            "precision": tp / (tp + fp) if (tp + fp) else None,
            "fp_rate": fp / len(organic),
        }

    # --- the vocabulary-miss repositories, code by code ------------------
    misses = []
    for name in NAMED_MISSES:
        finding = findings[name]
        misses.append({
            "repo": name,
            "severity": finding.severity,
            "codes": finding.codes,
            "corpus_codes": family(finding.codes, CORPUS_CODES),
            "vocab_codes": family(finding.codes, VOCAB_CODES),
            "structural_codes": family(finding.codes, STRUCT_CODES),
        })

    vocab_clean_farm = [n for n in farm
                        if not family(findings[n].codes, VOCAB_CODES)]

    high_star_organic = [n for n in organic if findings[n].stars >= HIGH_STAR]
    high_star_organic_clean = [n for n in high_star_organic
                               if findings[n].severity == "clean"]
    organic_with_hits = [(n, findings[n].severity, findings[n].codes)
                         for n in organic if findings[n].hits]

    return {
        "provenance": data["provenance"],
        "counts": {"items": len(corpus.repos), "farm": len(farm),
                   "organic": len(organic), "ambiguous": len(ambiguous)},
        "ambiguous": ambiguous,
        "per_rule": per_rule,
        "per_family": per_family,
        "matrix": matrix,
        "misses": misses,
        "vocab_clean_farm": vocab_clean_farm,
        "high_star_organic": high_star_organic,
        "high_star_organic_clean": high_star_organic_clean,
        "organic_with_hits": organic_with_hits,
        "severities": Counter(f.severity for f in findings.values()),
        "clean_skipped": corpus.skipped,
        "unmeasured": aggregate(corpus).unmeasured,
    }


def _pct(value):
    return "  n/a" if value is None else "%5.1f%%" % (100.0 * value)


def report(metrics):
    """The printed metrics. Plain text: it is meant to be read in a log."""
    c = metrics["counts"]
    lines = []
    add = lines.append
    add("starfarm -- labelled control (fixtures/labelled_corpus.json)")
    add("source: %s  sha256 %s" % (metrics["provenance"]["source_path"],
                                   metrics["provenance"]["source_sha256"][:16]))
    add("labels: %d repositories = %d farm / %d organic / %d ambiguous(excluded)"
        % (c["items"], c["farm"], c["organic"], c["ambiguous"]))
    add("verdict spread: %s" % dict(sorted(metrics["severities"].items())))
    add("")
    add("1. PER-RULE  (tp = fired on a farm repo, fp = fired on an organic repo)")
    add("   %-8s %-11s %4s %4s %4s %9s %8s" %
        ("rule", "scope", "hit", "tp", "fp", "precision", "recall"))
    for row in metrics["per_rule"]:
        add("   %-8s %-11s %4d %4d %4d %9s %8s" %
            (row["code"], row["scope"], row["hit"], row["tp"], row["fp"],
             _pct(row["precision"]), _pct(row["recall"])))
    add("")
    add("   by rule family (fires if ANY code in the family fires):")
    add("   %-12s %4s %4s %4s %4s %9s %8s" %
        ("family", "hit", "tp", "fp", "fn", "precision", "recall"))
    for row in metrics["per_family"]:
        add("   %-12s %4d %4d %4d %4d %9s %8s" %
            (row["family"], row["hit"], row["tp"], row["fp"], row["fn"],
             _pct(row["precision"]), _pct(row["recall"])))
    add("")
    add("2. THE DESIGN CLAIM: vocab-miss farm repos, caught by corpus rules?")
    add("   %d of %d farm repos carry no SF-010/011/012 vocabulary hit."
        % (len(metrics["vocab_clean_farm"]), c["farm"]))
    for miss in metrics["misses"]:
        add("   %-58s %-5s corpus=%s vocab=%s other=%s" % (
            miss["repo"], miss["severity"].upper(),
            list(miss["corpus_codes"]) or "-",
            list(miss["vocab_codes"]) or "-",
            list(miss["structural_codes"]) or "-"))
    add("")
    add("3. HIGH-STAR ORGANIC CONTROL (>= %d stars)" % HIGH_STAR)
    add("   %d of %d high-star organic repos are CLEAN"
        % (len(metrics["high_star_organic_clean"]),
           len(metrics["high_star_organic"])))
    for name in metrics["high_star_organic"]:
        if name not in metrics["high_star_organic_clean"]:
            add("   not clean: %s" % name)
    add("")
    add("4. FALSE-POSITIVE RATE on the %d labelled organic repos" % c["organic"])
    add("   %-8s %9s %9s %9s" % ("at", "tp", "fp", "fp_rate"))
    for level in ("info", "warn", "flag"):
        row = metrics["matrix"][level]
        add("   %-8s %9d %9d %9s" % (level, row["tp"], row["fp"],
                                     _pct(row["fp_rate"])))
    for name, severity, codes in metrics["organic_with_hits"]:
        add("   organic with any hit: %-40s %-4s %s"
            % (name, severity.upper(), list(codes)))
    add("")
    add("unmeasured: %s" % (metrics["unmeasured"] or "none"))
    return "\n".join(lines)


class FixtureProvenanceTest(unittest.TestCase):
    """The fixture must really be the payload it claims to be."""

    def test_items_are_verbatim_and_complete(self):
        metrics = measure()
        self.assertEqual(metrics["counts"]["items"], 40)
        self.assertEqual(metrics["clean_skipped"], 0)

    def test_fixture_reproduces_lens_measurement(self):
        """The four facts Lens published, re-derived from the fixture."""
        data, corpus, _ = load()
        stars = Counter(r.stars for r in corpus.repos)
        self.assertEqual((stars[480], stars[481]), (11, 5))
        self.assertEqual(sum(1 for r in corpus.repos
                             if 0 <= r.stars < 480), 0)
        created = [r.created for r in corpus.repos if r.stars in (480, 481)]
        self.assertEqual(set(created), {"2026-11-06"})
        self.assertEqual(len(created), 16)

    def test_every_repository_carries_a_label(self):
        data, _, labels = load()
        self.assertTrue(len(labels) >= 20)
        self.assertEqual(set(labels), {i["full_name"] for i in data["items"]})


class SeparationTest(unittest.TestCase):
    """Points 3 and 4: the classifier must have information content."""

    def test_no_organic_repository_reaches_warn(self):
        metrics = measure()
        for level in ("warn", "flag"):
            self.assertEqual(metrics["matrix"][level]["fp"], 0,
                             "organic false positive at %s" % level)
        print("\nfalse-positive rate at warn: %s"
              % _pct(metrics["matrix"]["warn"]["fp_rate"]))

    def test_a_legitimately_high_star_repository_is_clean(self):
        metrics = measure()
        _, _, _ = load()
        findings = by_repo(load()[1])
        self.assertEqual(findings["NotRexed/Hookshot"].severity, "clean")
        self.assertGreaterEqual(len(metrics["high_star_organic_clean"]), 10)

    def test_the_whole_corpus_still_gates(self):
        """A gate that never fires is as useless as one that always fires."""
        corpus = load()[1]
        self.assertEqual(aggregate(corpus).overall, "flag")


class DesignClaimTest(unittest.TestCase):
    """Point 2: does the corpus-level signal beat the term lists?"""

    def test_vocab_miss_repositories_exist(self):
        metrics = measure()
        self.assertGreaterEqual(len(metrics["vocab_clean_farm"]), 2,
                                "no vocabulary miss to argue about")

    def test_corpus_rules_catch_a_vocabulary_miss(self):
        """shammahcharumbira/... has no brand/abuse term; a term filter drops it.

        It is flagged because 11 repositories sit at 480 stars, all created
        on 2026-11-06, with nothing in the 100..479 band. That is the design
        claim, and it holds for this repository.
        """
        findings = by_repo(load()[1])
        finding = findings["shammahcharumbira/universal-neural-injector-center"]
        self.assertEqual(finding.severity, "flag")
        self.assertEqual(set(finding.codes), CORPUS_CODES)
        self.assertFalse(family(finding.codes, VOCAB_CODES))

    def test_corpus_rules_do_not_reach_the_481_band(self):
        """MEASURED LIMITATION, 2026-11-10 -- not a target.

        Five repositories sit at 481 stars, one short of the six-repository
        collision bar, so SF-001/SF-002/SF-003 never see them. Of those five
        the two WITHOUT vocabulary evidence are caught only by a structural
        rule (AbhramJohn: zero forks, zero issues) or by nothing at all
        (dhruvthakur11: one fork, so SF-013 does not fire either).

        This test pins the measurement so that lowering MIN_COLLISION -- which
        would catch them and would also be fitting the threshold to today's
        count -- fails here and forces the README claim to be rewritten
        deliberately rather than quietly.
        """
        findings = by_repo(load()[1])
        abhram = findings["AbhramJohn/instagram-engagement-bot"]
        dhruv = findings["dhruvthakur11/youtube-ai-video-editing-system"]

        self.assertFalse(family(abhram.codes, CORPUS_CODES))
        self.assertEqual(set(abhram.codes), {"SF-013"})
        self.assertEqual(abhram.severity, "warn")

        self.assertEqual(dhruv.codes, ())
        self.assertEqual(dhruv.severity, "clean")

    def test_family_recall_is_printed_and_compared(self):
        metrics = measure()
        rows = {r["family"]: r for r in metrics["per_family"]}
        self.assertEqual(rows["corpus"]["fp"], 0)
        self.assertEqual(rows["vocab"]["fp"], 0)
        # The term lists alone miss at least the three named cases.
        self.assertLess(rows["vocab"]["recall"], 1.0)
        print("\nrecall  corpus=%s  vocab=%s  structural=%s" % (
            _pct(rows["corpus"]["recall"]), _pct(rows["vocab"]["recall"]),
            _pct(rows["structural"]["recall"])))


if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]
                           / "src"))
    print(report(measure()), flush=True)
    print()
    unittest.main(argv=[sys.argv[0]], verbosity=2)
