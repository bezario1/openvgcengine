#!/usr/bin/env bash
# Starts the web app each time the Codespace starts. --lan lets it answer at the Codespace's
# forwarded address; the port stays private (only your GitHub account can open it).
cd "$(dirname "$0")/.."
[ -f .venv/bin/activate ] || exit 0
mkdir -p .cache
. .venv/bin/activate
pkill -f "suite/web/server.py" 2>/dev/null || true
setsid nohup python suite/web/server.py --lan --device cpu > .cache/server.log 2>&1 < /dev/null &
