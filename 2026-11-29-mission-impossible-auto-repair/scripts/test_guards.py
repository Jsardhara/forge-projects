#!/usr/bin/env python3
"""Negative tests: prove the guards actually fail loudly.

1. A gallery image path that does not exist must break `npm run build`.
2. A brief with no business_name must break config generation.

Each test restores the file it touched. Exits non-zero if any guard does NOT
fire, because a guard that never fires is worse than no guard.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

SITE = os.path.expanduser("~/hermes-projects/forge-projects-repo/2026-11-11-ember-oak-coffee")
CONFIG = os.path.join(SITE, "src", "site.config.ts")
SCRIPTS = os.path.expanduser("~/code/jarmes/scripts")
failures = []


def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def test_missing_image_fails_build():
    backup = CONFIG + ".bak"
    shutil.copy2(CONFIG, backup)
    try:
        text = open(CONFIG, encoding="utf-8").read()
        broken = text.replace(
            'src: "/images/placeholder-1.png"',
            'src: "/images/this-file-does-not-exist.png"',
            1,
        )
        if broken == text:
            failures.append("could not inject a bad image path into site.config.ts")
            return
        open(CONFIG, "w", encoding="utf-8").write(broken)
        proc = run(["npm", "run", "build"], cwd=SITE)
        combined = proc.stdout + proc.stderr
        if proc.returncode == 0:
            failures.append("BUILD PASSED with a missing gallery image — guard is dead")
            print("  [FAIL] missing image did not fail the build")
        elif "gallery image missing on disk" not in combined:
            failures.append("build failed but not with the expected validator message")
            print(f"  [FAIL] wrong failure reason: {combined[-300:]}")
        else:
            print("  [PASS] missing image fails the build with a readable message")
    finally:
        shutil.move(backup, CONFIG)


def test_brief_without_name_fails():
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump({"services": ["Coffee"]}, fh)
        path = fh.name
    try:
        proc = run([sys.executable, os.path.join(SCRIPTS, "brief_to_config.py"),
                    "--brief", path, "--out", os.path.join(tempfile.gettempdir(), "nope.ts")])
        if proc.returncode == 0:
            failures.append("brief with no business_name was accepted")
            print("  [FAIL] nameless brief accepted")
        elif "business_name is required" not in (proc.stdout + proc.stderr):
            failures.append("nameless brief rejected with the wrong message")
            print(f"  [FAIL] wrong message: {proc.stderr[-200:]}")
        else:
            print("  [PASS] nameless brief is rejected")
    finally:
        os.unlink(path)


def test_clean_build_still_passes():
    proc = run(["npm", "run", "build"], cwd=SITE)
    if proc.returncode != 0:
        failures.append("restored config no longer builds")
        print(f"  [FAIL] restored config broken: {(proc.stdout + proc.stderr)[-300:]}")
    else:
        print("  [PASS] restored config builds cleanly")


if __name__ == "__main__":
    print("negative tests:")
    test_missing_image_fails_build()
    test_brief_without_name_fails()
    test_clean_build_still_passes()
    if failures:
        print("\nFAILURES:")
        for f in failures:
            print(f"  - {f}")
        raise SystemExit(1)
    print("\nall guards fired as designed")
