#!/usr/bin/env bash
# Starts the web app whenever the Codespace is opened (postAttachCommand). It runs in the
# foreground, in the terminal VS Code opens for it, so it stays up and any error shows there
# and in .cache/server.log. A background start from postStartCommand was killed silently.
# --lan lets it answer at the Codespace's forwarded address; the port stays private
# (only your GitHub account can open it).
cd "$(dirname "$0")/.."
if [ ! -f .venv/bin/activate ]; then
  echo "openVGCengine isn't built yet: run  bash .devcontainer/setup.sh"
  exit 0
fi
if curl -s -o /dev/null --max-time 2 http://127.0.0.1:8765/; then
  echo "openVGCengine is already running on port 8765."
  exit 0
fi
mkdir -p .cache
. .venv/bin/activate
# Buddy from a phone: Showdown's client (phone.html, served by the Buddy's server) connects to port
# 8000, and Safari won't send the GitHub sign-in to its socket, so 8000 must be public. 8765 (this app) stays private.
if [ -n "${CODESPACE_NAME:-}" ]; then
  if gh codespace ports visibility 8000:public -c "$CODESPACE_NAME" >/dev/null 2>&1; then
    echo "Port 8000 (Buddy's Showdown) is public; 8765 stays private."
  else
    echo "For Buddy on a phone, make port 8000 public once: Ports tab > right-click 8000 > Port Visibility > Public."
  fi
fi
echo "Starting openVGCengine on port 8765 (log: .cache/server.log)..."
python -u suite/web/server.py --lan --device cpu 2>&1 | tee .cache/server.log
