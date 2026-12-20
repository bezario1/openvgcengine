"""Tests for scout/run.py and scout/join.py, with a stub in place of the engine (no model needed).

  python scout/tests/test_scout.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCOUT = HERE.parent
STUB = r'''
import json, sys
a = sys.argv[1:]
theirs = open(a[a.index("--theirs") + 1]).read()
if "FAILME" in theirs:
    sys.exit(3)
rep = {"my_options": [{"lead": ["A", "B"], "back": ["C", "D"]}, {"lead": ["E", "A"], "back": ["B", "C"]}],
       "safest": 0, "best_response": 1, "vs_predicted": [0.55, 0.61], "model": "ckpt_stub.pt"}
open(a[a.index("--json") + 1], "w").write(json.dumps(rep))
'''


def make_input(d: Path, fail_one=False):
    theirs = [{"id": f"t{i}", "paste": ("FAILME\n" if fail_one and i == 3 else "") + f"Mon{i} @ Leftovers\n"} for i in range(20)]
    inp = {"week": "2026-12-20", "hash": "h1", "mine": [{"id": "m1", "title": "One", "paste": "A @ Leftovers\n"},
                                                     {"id": "m2", "title": "Two", "paste": "E @ Leftovers\n"}],
           "theirs": theirs}
    (d / "input.json").write_text(json.dumps(inp))
    (d / "stub.py").write_text(STUB)
    return d / "input.json"


def run(d: Path, mine: str):
    out = d / "out" / f"{mine}.json"
    p = subprocess.run([sys.executable, str(SCOUT / "run.py"), "--input", str(d / "input.json"), "--mine", mine, "--out", str(out),
                        "--cmd", f"{sys.executable} {d / 'stub.py'}"], capture_output=True, text=True)
    return p, out


class TestScout(unittest.TestCase):
    def test_run_writes_twenty_answers(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            make_input(d)
            p, out = run(d, "m1")
            self.assertEqual(p.returncode, 0, p.stderr)
            o = json.loads(out.read_text())
            self.assertEqual(len(o["res"]), 20)
            r = o["res"]["m1|t0"]
            self.assertEqual(r["safest"], {"lead": ["A", "B"], "back": ["C", "D"]})
            self.assertEqual(r["best"], {"lead": ["E", "A"], "back": ["B", "C"]})
            self.assertEqual((r["win_safest"], r["win_best"]), (0.55, 0.61))
            self.assertEqual(o["model"], "ckpt_stub.pt")

    def test_a_failed_opponent_is_skipped(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            make_input(d, fail_one=True)
            p, out = run(d, "m1")
            self.assertEqual(p.returncode, 0, p.stderr)
            o = json.loads(out.read_text())
            self.assertEqual(len(o["res"]), 19)
            self.assertNotIn("m1|t3", o["res"])

    def test_join(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            make_input(d)
            run(d, "m1"), run(d, "m2")
            res = d / "results.json"
            p = subprocess.run([sys.executable, str(SCOUT / "join.py"), "--input", str(d / "input.json"), "--outdir", str(d / "out"),
                                "--results", str(res)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            r = json.loads(res.read_text())
            self.assertEqual(len(r["res"]), 40)
            self.assertEqual((r["week"], r["hash"], r["model"]), ("2026-12-20", "h1", "ckpt_stub.pt"))
            self.assertTrue(r["updated"])


if __name__ == "__main__":
    unittest.main()
