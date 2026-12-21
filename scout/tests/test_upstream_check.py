"""Tests for scout/upstream_check.py: a newer HibikiDev release than the results were worked out with starts a run."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCOUT = Path(__file__).resolve().parents[1]


def check(results, latest):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "results.json"
        if results is not None:
            p.write_text(json.dumps(results))
        r = subprocess.run([sys.executable, str(SCOUT / "upstream_check.py"), "--results", str(p), "--latest", latest],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip().splitlines()[-1]


class UpstreamCheck(unittest.TestCase):
    def test_same_release_no_run(self):
        self.assertEqual(check({"release": "v0.3.5", "res": {"a|b": {}}}, "v0.3.5"), "rerun=false")

    def test_new_release_runs(self):
        self.assertEqual(check({"release": "v0.3.5", "res": {"a|b": {}}}, "v0.3.6"), "rerun=true")

    def test_results_without_a_release_run(self):
        self.assertEqual(check({"res": {"a|b": {}}}, "v0.3.6"), "rerun=true")

    def test_no_results_yet_no_run(self):
        # no input has been worked out yet: the Monday input push starts the first run, not this check
        self.assertEqual(check(None, "v0.3.6"), "rerun=false")

    def test_unknown_latest_no_run(self):
        self.assertEqual(check({"release": "v0.3.5", "res": {}}, ""), "rerun=false")


if __name__ == "__main__":
    unittest.main()
