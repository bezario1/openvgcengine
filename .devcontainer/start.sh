#!/usr/bin/env bash
# Starts the web app (port 8765) and the training buddy (its Showdown on port 8000, and PracticeBot).
#   start.sh --boot  each time the Codespace starts (postStartCommand), also with no editor open: that is how
#                    the iPhone shortcut starts it. Runs in the background; the log is .cache/boot.log.
#   start.sh         when the editor opens (postAttachCommand). Does nothing twice: shows the bot's log if all is up.
# --lan lets the app answer at the Codespace's forwarded address; port 8765 stays private
# (only your GitHub account can open it).
cd "$(dirname "$0")/.."
if [ ! -f .venv/bin/activate ]; then
  echo "openVGCengine isn't built yet: run  bash .devcontainer/setup.sh"
  exit 0
fi
mkdir -p .cache trainer/runs
READY=trainer/runs/buddy_server/server/static/ready.json

if [ "${1:-}" = "--boot" ]; then
  rm -f "$READY"
  setsid nohup bash .devcontainer/start.sh < /dev/null > .cache/boot.log 2>&1 &
  # Don't return before it is up: the hook's terminal closes on return, and that kills a
  # background job that hasn't detached yet (most likely why an earlier background start died silently).
  for _ in $(seq 180); do
    [ -f "$READY" ] && break
    kill -0 $! 2>/dev/null || break
    grep -q "didn't sign in" .cache/boot.log && break
    sleep 1
  done
  cat .cache/boot.log
  exit 0
fi

. .venv/bin/activate
app_up() { curl -s -o /dev/null --max-time 2 http://127.0.0.1:8765/; }
# In a terminal, show the bot's log. It also keeps the Codespace awake: output in a terminal counts as activity.
follow() { [ -t 1 ] && tail -n 3 -F trainer/runs/buddy_host.out 2>/dev/null; }

exec 9> .cache/start.lock
if ! flock -n 9 || app_up; then
  exec 9>&-
  echo "openVGCengine is already running on port 8765 (log: .cache/boot.log or .cache/server.log)."
  python .devcontainer/start_bot.py
  follow
  exit 0
fi
python .devcontainer/start_bot.py 9>&- &
follow 9>&- &
echo "Starting openVGCengine on port 8765 (log: .cache/server.log)..."
python -u suite/web/server.py --lan --device cpu 2>&1 | tee .cache/server.log
