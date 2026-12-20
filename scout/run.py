#!/usr/bin/env python3
"""One of the owner's teams against every opponent in scout/input.json, through the team-preview advisor.

  python scout/run.py --mine <team id> --out scout/out/<id>.json [--shard I/N] [--games N] [--k K] [--budget-min M]

Each answer keeps the safest bring (the best against their worst answer) and the bring best against what they're
predicted to bring, each with the model's win chance (vs_predicted). An opponent that fails is skipped and logged.
Answers are written after every matchup, and no matchup is started that the --budget-min time budget (default 320
minutes, under the job's 340-minute limit) can't fit, so a slow week still keeps what was answered.
Used by .github/workflows/model-preview.yml; the input comes from the rotom app's weekly task.
"""
import argparse
import json
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def answer(rep: dict) -> dict:
    opt = rep["my_options"]
    s, b = int(rep["safest"]), int(rep["best_response"])
    pick = lambda i: {"lead": list(opt[i]["lead"]), "back": list(opt[i]["back"])}
    return {"safest": pick(s), "best": pick(b), "win_safest": round(float(rep["vs_predicted"][s]), 3),
            "win_best": round(float(rep["vs_predicted"][b]), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=str(ROOT / "scout" / "input.json"))
    ap.add_argument("--mine", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--games", type=int, default=96)
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--budget-min", type=float, default=320.0)
    ap.add_argument("--shard", default="0/1", help="I/N: only every N-th opponent, starting at the I-th")
    ap.add_argument("--cmd", default=f"{shlex.quote(sys.executable)} {shlex.quote(str(ROOT / 'suite' / 'vgc_suite' / 'cli.py'))}")
    a = ap.parse_args()
    inp = json.loads(Path(a.input).read_text(encoding="utf8"))
    mine = next(t for t in inp["mine"] if t["id"] == a.mine)
    out, model = {}, ""
    t0, longest = time.time(), 0.0
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)

    def save():
        Path(a.out).write_text(json.dumps({"model": model, "res": out}, indent=1), encoding="utf8")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        mf = tmp / "mine.txt"
        mf.write_text(mine["paste"], encoding="utf8")
        si, sn = (int(x) for x in a.shard.split("/"))
        for t in inp["theirs"][si::sn]:
            if time.time() - t0 + longest > a.budget_min * 60:
                print(f"{a.mine}: stopping at the time budget ({a.budget_min:g} min) before {t['id']}", flush=True)
                break
            tf, jf = tmp / f"{t['id']}.txt", tmp / f"{t['id']}.json"
            tf.write_text(t["paste"], encoding="utf8")
            start = time.time()
            cmd = shlex.split(a.cmd) + ["preview", "--mine", str(mf), "--theirs", str(tf), "--json", str(jf),
                                        "--k", str(a.k), "--games", str(a.games)]
            p = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
            took = time.time() - start
            longest = max(longest, took)
            if p.returncode or not jf.exists():
                print(f"{a.mine} vs {t['id']}: failed ({p.returncode}) in {took:.0f} s\n{p.stderr[-2000:]}", flush=True)
                continue
            rep = json.loads(jf.read_text(encoding="utf8"))
            model = rep.get("model", model)
            out[f"{a.mine}|{t['id']}"] = answer(rep)
            save()
            print(f"{a.mine} vs {t['id']}: {took:.0f} s", flush=True)
    save()
    print(f"{a.mine} ({a.shard}): {len(out)} of {len(inp['theirs'][si::sn])} answered")


if __name__ == "__main__":
    main()
