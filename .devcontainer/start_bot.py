#!/usr/bin/env python3
"""Starts the training buddy (its Showdown server and PracticeBot) and tells the phone when it can be played.

start.sh runs this. Once PracticeBot is signed in, it writes ready.json into the Buddy's Showdown server, so
https://<codespace>-8000.<domain>/ready.json answers only when there is a bot to challenge. The iPhone
shortcut waits for that file. Port 8000 has to be public for it, and for Showdown's socket (see
codespace_showdown_url in suite/web/server.py); a restart can make it private again, so this checks from outside.
"""
from __future__ import annotations

import asyncio
import fcntl
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "trainer"), str(ROOT / "suite")]

import websockets
from vgc_suite import buddy

READY = ROOT / buddy.SERVER["dir"] / "server/static/ready.json"
BOT = buddy.PRACTICE["username"]


def say(msg: str) -> None:
    print(f"[bot] {msg}", flush=True)


async def _online() -> bool:
    async with websockets.connect(buddy.PRACTICE["url"], max_size=None, proxy=None) as ws:
        await ws.send(f"|/cmd userdetails {BOT}")
        async for raw in ws:
            for line in raw.split("\n"):
                if line.startswith("|queryresponse|userdetails|"):
                    # "rooms" is false for a name that isn't signed in
                    return (json.loads(line.split("|", 3)[3]) or {}).get("rooms", False) is not False
    return False


def online() -> bool:
    try:
        return asyncio.run(asyncio.wait_for(_online(), 5))
    except (OSError, asyncio.TimeoutError, ValueError, websockets.WebSocketException):
        return False


def wait_online(limit: float = 180) -> bool:
    t0 = time.monotonic()
    while time.monotonic() - t0 < limit:
        if online():
            return True
        if not buddy.practice_pid(ROOT):
            return False
        time.sleep(1)
    return False


def make_public(stamp: str, tries: int = 20) -> bool:
    """Makes port 8000 public, and checks it by reading ready.json from outside without signing in."""
    name = os.environ["CODESPACE_NAME"]
    url = f"https://{name}-8000.{os.environ.get('GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN', 'app.github.dev')}/ready.json"
    for i in range(tries):
        try:
            with urllib.request.urlopen(f"{url}?{time.time_ns()}", timeout=10) as r:
                if stamp in r.read(1000).decode("utf8", "replace"):
                    return True
        except OSError:
            pass
        if i % 3 == 0:
            subprocess.run(["gh", "codespace", "ports", "visibility", "8000:public", "-c", name], capture_output=True, timeout=60)
        time.sleep(2)
    return False


def main() -> int:
    lock = open(ROOT / ".cache/start_bot.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        say("already being started.")
        return 0
    if not online():
        READY.unlink(missing_ok=True)
        # After a restart these can hold a number that now belongs to another process, and the bot would count as running.
        for f in (buddy.PRACTICE["pid"], buddy.SERVER["pid"]):
            (ROOT / f).unlink(missing_ok=True)
        say(buddy.start_practice(ROOT))
        if not wait_online():
            say(f"{BOT} didn't sign in. Its log ({buddy.PRACTICE['out']}) ends:")
            log = ROOT / buddy.PRACTICE["out"]
            print("\n".join(log.read_text(encoding="utf8", errors="replace").splitlines()[-15:]) if log.exists() else "(empty)", flush=True)
            return 1
    stamp = str(time.time_ns())
    READY.write_text(json.dumps({"status": "buddy-ready", "bot": BOT, "stamp": stamp}), encoding="utf8")
    say(f"{BOT} is signed in and takes challenges.")
    if os.environ.get("CODESPACE_NAME"):
        if make_public(stamp):
            say("Port 8000 is public: a phone can play. Port 8765 (the app) stays private.")
        else:
            say("Port 8000 isn't public, so a phone can't play. Ports tab > right-click 8000 > Port Visibility > Public.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
