#!/usr/bin/env python3
"""Joins scout/out/*.json (one file per job, from run.py) into scout/results.json."""
import argparse
import datetime
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=str(ROOT / "scout" / "input.json"))
    ap.add_argument("--outdir", default=str(ROOT / "scout" / "out"))
    ap.add_argument("--results", default=str(ROOT / "scout" / "results.json"))
    ap.add_argument("--release", default="", help="HibikiDev's release the model files came from (upstream-check.yml reads it)")
    a = ap.parse_args()
    inp = json.loads(Path(a.input).read_text(encoding="utf8"))
    res, model = {}, ""
    for f in sorted(Path(a.outdir).glob("**/*.json")):
        o = json.loads(f.read_text(encoding="utf8"))
        res.update(o.get("res", {}))
        model = o.get("model") or model
    out = {"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "week": inp["week"],
           "hash": inp["hash"], "model": model,
           "release": a.release, "res": res}
    Path(a.results).write_text(json.dumps(out, indent=1) + "\n", encoding="utf8")
    print(f"{len(res)} answers")


if __name__ == "__main__":
    main()
