"""Build the labelled control fixture from a real `gh api` payload.

Run once, by hand, when the corpus changes:

    python3 tools/build_labelled_corpus.py /path/to/gh_new.json

It copies every `items[]` entry **verbatim** (no field added, dropped or
renamed) and appends two blocks of its own:

  ``provenance``  where the payload came from, its sha256, and the facts the
                  fixture is supposed to reproduce
  ``labels``      hand-assigned ground truth, one entry per repository

The point of copying verbatim is that the fixture cannot drift away from the
payload it claims to represent: `tests/test_labelled_control.py` re-derives
Lens' 2026-11-10 measurements from the fixture itself, so an invented or
edited item shows up as a failure.

Ground-truth criteria (applied by hand, 2026-11-10):

  farm      the repository is a lure: a crack/brand-piracy advert, a
            credential or hardware-abuse tool, or an engagement-bot distro.
            Corroborated by shape -- zero or near-zero forks and issues at
            480+ stars, and a creation day shared with every other farm item.
  organic   a project whose star count is explained by adoption: real forks,
            real issues, a licence, a language, and a description that
            describes software rather than an installer.
  ambiguous the metadata supports neither reading. EXCLUDED from every
            precision/recall figure below rather than counted as a win for
            either side. Three repositories land here; each is named with the
            reason in the fixture.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys

FARM = {
    "mahmoudtawfik1998/secure-pdf-document-processor":
        "Acrobat Pro advert, 481 stars, 0 forks, 0 issues, HTML shell",
    "abhijot11/fabfilter-total":
        "FabFilter 'security assessment toolkit' advert, 481 stars, 0 forks",
    "dhruvthakur11/youtube-ai-video-editing-system":
        "teleprompter/editing 'workflow' advert at 481 stars, 1 fork, 0 issues; "
        "shares the 2026-11-06 creation day and the 481 band with the other lures",
    "abdulmannanmalik13-wq/adobe-substance-3d-studio":
        "Substance 3D 'installer' advert, 481 stars, 0 forks, 0 issues",
    "AbhramJohn/instagram-engagement-bot":
        "'Community-driven' Instagram liker bot, 481 stars, 0/0, HTML shell",
    "shammahcharumbira/universal-neural-injector-center":
        "DLSS 5 'injector and game center', 480 stars, 0 forks, 'all RTX titles'",
    "xebhjb-blip/claude-desktop-toolkit-full":
        "Claude 'Pre-Activated Desktop Edition, Everything Included', 480 stars",
    "jmanalabe/hwid-spoofer":
        "HWID spoofer, 480 stars, 0/0 -- hardware-abuse lure",
    "MrsanjayYT/cellebrite-ufed-forensic-suite":
        "Cellebrite UFED 'pre-configured toolset', 480 stars, 0/0",
    "RolandoV3/metatrader-5-bot":
        "MetaTrader 5 bot 'full features ready', 480 stars, 0/0",
    "nabilaolivia2104-commits/adobe-indesign-deployment-pipeline":
        "InDesign 'deployment pipeline' advert, 480 stars, 0/0",
    "thiagoaureliomartins-programador/chief-architect-premier":
        "Chief Architect 'Pre-Configured ... All Features Enabled', 480 stars",
    "marcoscarrillo26/audio-workbench-desktop":
        "Audio Workbench 'Standalone Desktop Setup', 480 stars, 0/0",
    "Dipanshu9997/seedphrase-audit":
        "seedphrase generator labelled an 'audit', 480 stars, 0/0 -- credential lure",
    "radim-hossain94/abbyy-finereader-pdf":
        "ABBYY FineReader advert, 480 stars, 0/0",
    "Thormass007/substance-3d-alt-access":
        "Adobe Substance 3D 'alt access' advert, 480 stars, 0/0",
}

ORGANIC = {
    "NotRexed/Hookshot": "5383 stars, 481 forks, 105 issues, GPL-3.0, C++",
    "huamidev/GestaltX": "2735 stars, 1099 forks, 30 issues, Swift",
    "tangerineturtle1/NX2navi": "2508 stars, 167 forks, 329 issues; no description",
    "jhaizhou-ops/S2Arm": "2044 stars, 395 forks, 157 issues, Apache-2.0",
    "DIYgod/pinky": "1509 stars, 163 forks, 17 issues; known maintainer",
    "IainKay/ram-altman": "1501 stars, 43 forks, 21 issues; joke project, real repo",
    "livliv-dev/player": "1417 stars, 147 forks, Apache-2.0, TypeScript",
    "voyager-so/vork": "1309 stars, 99 forks, 'Research preview', Rust",
    "jamesondh/chimera-vocal-synth": "1300 stars, 151 forks, 26 issues, MIT",
    "egoist/mygo-music": "1138 stars, 184 forks, 84 issues; known maintainer",
    "sostenesfreitas/ocarina-recomp": "1067 stars, 71 forks, 99 issues, GPL-3.0",
    "WoYun520/gif-factory": "1039 stars, 126 forks, MIT, documented in Chinese",
    "Th0rgal/satmux": "1016 stars, 49 forks; technical description",
    "JosssphZhou/poki": "798 stars, 167 forks, 38 issues, AGPL-3.0",
    "yappologistic/CUI": "753 stars, 41 forks, 12 issues, MIT",
    "AtomIllusionistDwell/watson-username-footprint-finder":
        "701 stars, 102 forks, MIT, TypeScript; people-search tool -- "
        "privacy-unpleasant but distributed, not farmed",
    "majorminorlabs/hermes-voice": "627 stars, 38 forks, MIT",
    "riyadhHDA/wichforks": "546 stars, 6 forks, 6 issues, MIT",
    "CityPulso/PulsoIcon": "545 stars, 16 forks, Kotlin",
    "lxe/phoneuse": "541 stars, 53 forks, 9 issues, MIT",
    "devvmhq/devvm": "498 stars, 21 forks, 10 issues, MIT",
}

AMBIGUOUS = {
    "JenkinWoo/sheeridVerify":
        "1952 stars and 1047 forks say adoption, zero issues and no description "
        "say nothing was ever discussed; a 'verification' tool with no stated "
        "purpose could be either",
    "mmdoctor/google-pro-helper":
        "1470 stars, 521 forks but no description, no licence and 2 issues; "
        "name reads like a crack advert, fork count reads like a project",
    "sassiestrhihno/boxshelf-beta":
        "743 stars, 19 forks, 22 issues, but no description, no licence and no "
        "language -- a private beta described only by its README",
}


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: %s PAYLOAD.json\n" % argv[0])
        return 2
    source = pathlib.Path(argv[1])
    raw = source.read_bytes()
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        sys.stderr.write("%s: not a search/repositories payload\n" % source)
        return 2

    out = {
        "provenance": {
            "source_path": str(source),
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "source_bytes": len(raw),
            "query": "search/repositories?q=created:>2026-11-03&sort=stars",
            "fetched": "2026-11-10T05:36Z by the lens daily pipeline",
            "labels_assigned": "2026-11-10 by forge, by hand, from the "
                               "metadata only (no repository was cloned, "
                               "installed or executed)",
            "note": "items[] are copied verbatim from the source payload; "
                    "the labels and provenance blocks are added around them",
        },
        "total_count": data.get("total_count"),
        "incomplete_results": data.get("incomplete_results"),
        "items": data["items"],
        "labels": {},
    }

    for item in data["items"]:
        name = item.get("full_name", "")
        for verdict, table in (("farm", FARM), ("organic", ORGANIC),
                               ("ambiguous", AMBIGUOUS)):
            if name in table:
                out["labels"][name] = {"verdict": verdict,
                                       "basis": table[name]}
                break
        else:
            sys.stderr.write("unlabelled repository: %s\n" % name)
            return 1

    target = pathlib.Path(__file__).resolve().parents[1] / \
        "tests" / "fixtures" / "labelled_corpus.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n",
                      encoding="utf-8")
    counts = {}
    for entry in out["labels"].values():
        counts[entry["verdict"]] = counts.get(entry["verdict"], 0) + 1
    print("wrote %s (%d items, labels %s)" % (target, len(out["items"]),
                                              sorted(counts.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
