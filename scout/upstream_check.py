#!/usr/bin/env python3
"""Says whether scout/results.json was worked out with an older HibikiDev release than the newest one.

Prints `rerun=true` or `rerun=false` (appended to $GITHUB_OUTPUT by .github/workflows/upstream-check.yml).
No results yet, or no newest release known: false (the Monday input push starts the first run).
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(ROOT / "scout" / "results.json"))
    ap.add_argument("--latest", required=True, help="HibikiDev's newest release tag")
    a = ap.parse_args()
    p = Path(a.results)
    if not a.latest or not p.exists():
        print("rerun=false")
        return
    used = json.loads(p.read_text(encoding="utf8")).get("release", "")
    print(f"results from {used or 'an unknown release'}, newest {a.latest}", file=sys.stderr)
    print(f"rerun={'true' if used != a.latest else 'false'}")


if __name__ == "__main__":
    main()
