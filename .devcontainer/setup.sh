#!/usr/bin/env bash
# Builds openVGCengine inside the Codespace: Showdown at the pinned commit, CPU PyTorch,
# the app's Python packages, the engine, and the newest release's model files.
set -euo pipefail
cd "$(dirname "$0")/.."
log() { echo "== $*"; }

PIN=$(grep -oE '[0-9a-f]{40}' SHOWDOWN_PIN.md | head -1)
if [ ! -d vendor/pokemon-showdown ]; then
  log "Showdown at $PIN"
  git clone -q https://github.com/smogon/pokemon-showdown vendor/pokemon-showdown
fi
git -C vendor/pokemon-showdown fetch -q origin "$PIN" || true
git -C vendor/pokemon-showdown checkout -q "$PIN"
(cd vendor/pokemon-showdown && npm ci --omit=dev --silent && node build >/dev/null)
if [ ! -f trainer/runs/buddy_server/dist/config/formats-showdown.js ]; then
  log "Buddy's own Showdown server"
  bash tools/buddy/make_server.sh >/dev/null
fi
log "Buddy's Showdown page for the phone"
python3 tools/buddy/make_phone_client.py

log "Python packages (CPU PyTorch)"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -q --upgrade pip
TORCH=$(grep -E '^torch==' requirements/app.txt)
pip install -q "$TORCH" --index-url https://download.pytorch.org/whl/cpu
pip install -q -r requirements/app.txt -r requirements/dev.txt

log "Engine"
command -v rustup >/dev/null || { curl -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain none; }
# The devcontainer Rust feature puts cargo in /usr/local/cargo; a rustup install puts it in ~/.cargo.
[ -f "$HOME/.cargo/env" ] && . "$HOME/.cargo/env"
export PATH="/usr/local/cargo/bin:$PATH"
(cd crates/engine-py && maturin build --release -q -o ../../target/wheels)
pip install -q --force-reinstall target/wheels/vgc_engine-*.whl

log "Model files from the newest release"
mkdir -p .cache/models
TAG=$(gh release view --repo HibikiDev/openVGCengine --json tagName -q .tagName)
ASSET=$(gh release view "$TAG" --repo HibikiDev/openVGCengine --json assets -q '.assets[].name' | grep -i 'model' | grep -i '\.zip$' | head -1)
FROM_PACKAGE=0
if [ -z "$ASSET" ]; then
  # No separate models zip: take models/ out of the Mac package, which ships them.
  ASSET=$(gh release view "$TAG" --repo HibikiDev/openVGCengine --json assets -q '.assets[].name' | grep -- '-macos-arm64\.zip$' | head -1)
  FROM_PACKAGE=1
fi
if [ -z "$ASSET" ]; then
  echo "No models zip or Mac package in release $TAG. Assets:"; gh release view "$TAG" --repo HibikiDev/openVGCengine --json assets -q '.assets[].name'
  exit 1
fi
if [ ! -f ".cache/models/$TAG.done" ]; then
  gh release download "$TAG" --repo HibikiDev/openVGCengine --pattern "$ASSET" --dir .cache/models --clobber
  if [ "$FROM_PACKAGE" = 1 ]; then
    rm -rf .cache/models/pkg && unzip -q ".cache/models/$ASSET" -d .cache/models/pkg
    SRC=$(find .cache/models/pkg -type d -name models | head -1)
    [ -n "$SRC" ] || { echo "No models/ folder inside $ASSET"; exit 1; }
    mkdir -p models && cp -r "$SRC"/. models/
    rm -rf .cache/models/pkg
  else
    unzip -oq ".cache/models/$ASSET" -d .
  fi
  rm -f ".cache/models/$ASSET"
  touch ".cache/models/$TAG.done"
fi
ls models/*.pt >/dev/null 2>&1 || { echo "The zip didn't fill models/: check its layout"; exit 1; }
log "Done: models from $TAG"
