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
if "SLOW" in theirs:
    import time; time.sleep(1)
rep = {"my_options": [{"lead": ["A", "B"], "back": ["C", "D"]}, {"lead": ["E", "A"], "back": ["B", "C"]}],
       "safest": 0, "best_response": 1, "vs_predicted": [0.55, 0.61], "model": "ckpt_stub.pt"}
open(a[a.index("--json") + 1], "w").write(json.dumps(rep))
'''


def make_input(d: Path, fail_one=False, slow=False):
    theirs = [{"id": f"t{i}", "paste": ("FAILME\n" if fail_one and i == 3 else "") + ("SLOW\n" if slow else "") + f"Mon{i} @ Leftovers\n"}
              for i in range(20)]
    inp = {"week": "2026-12-20", "hash": "h1", "mine": [{"id": "m1", "title": "One", "paste": "A @ Leftovers\n"},
                                                     {"id": "m2", "title": "Two", "paste": "E @ Leftovers\n"}],
           "theirs": theirs}
    (d / "input.json").write_text(json.dumps(inp))
    (d / "stub.py").write_text(STUB)
    return d / "input.json"


def run(d: Path, mine: str, *extra):
    out = d / "out" / f"{mine}.json"
    p = subprocess.run([sys.executable, str(SCOUT / "run.py"), "--input", str(d / "input.json"), "--mine", mine, "--out", str(out),
                        "--cmd", f"{sys.executable} {d / 'stub.py'}", *extra], capture_output=True, text=True)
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

    def test_time_budget_keeps_what_was_answered(self):
        # the job's time limit kills the step outright, so the script stops starting matchups before its budget runs out
        # and has written every answer so far
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            make_input(d, slow=True)
            p, out = run(d, "m1", "--budget-min", "0.06")
            self.assertEqual(p.returncode, 0, p.stderr)
            o = json.loads(out.read_text())
            self.assertTrue(0 < len(o["res"]) < 20, len(o["res"]))
            self.assertIn("time budget", p.stdout)

    def test_answers_are_saved_as_they_come(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            make_input(d, slow=True)
            out = d / "out" / "m1.json"
            proc = subprocess.Popen([sys.executable, str(SCOUT / "run.py"), "--input", str(d / "input.json"), "--mine", "m1",
                                     "--out", str(out), "--cmd", f"{sys.executable} {d / 'stub.py'}"])
            import time
            time.sleep(4.5)
            proc.kill()
            proc.wait()
            o = json.loads(out.read_text())
            self.assertTrue(len(o["res"]) >= 2, len(o["res"]))

    def test_shards_split_the_opponents(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            make_input(d)
            seen = []
            for i in range(3):
                out = d / "out" / f"m1-{i}.json"
                p = subprocess.run([sys.executable, str(SCOUT / "run.py"), "--input", str(d / "input.json"), "--mine", "m1",
                                    "--out", str(out), "--shard", f"{i}/3", "--cmd", f"{sys.executable} {d / 'stub.py'}"],
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stderr)
                keys = list(json.loads(out.read_text())["res"])
                self.assertTrue(6 <= len(keys) <= 7, keys)
                seen += keys
            self.assertEqual(sorted(seen), sorted(f"m1|t{i}" for i in range(20)))

    def test_join(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            make_input(d)
            run(d, "m1"), run(d, "m2")
            res = d / "results.json"
            p = subprocess.run([sys.executable, str(SCOUT / "join.py"), "--input", str(d / "input.json"), "--outdir", str(d / "out"),
                                "--results", str(res), "--release", "v9.9.9"], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            r = json.loads(res.read_text())
            self.assertEqual(len(r["res"]), 40)
            self.assertEqual((r["week"], r["hash"], r["model"], r["release"]), ("2026-12-20", "h1", "ckpt_stub.pt", "v9.9.9"))
            self.assertTrue(r["updated"])


if __name__ == "__main__":
    unittest.main()
