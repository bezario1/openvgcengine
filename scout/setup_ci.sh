#!/usr/bin/env bash
# The parts of .devcontainer/setup.sh the team-preview advisor needs, for GitHub Actions: CPU PyTorch, the app's
# Python packages, the engine, and the newest release's model files. (No Showdown: the advisor plays with the engine.)
set -euo pipefail
cd "$(dirname "$0")/.."
log() { echo "== $*"; }

log "Python packages (CPU PyTorch)"
python -m pip install -q --upgrade pip
TORCH=$(grep -E '^torch==' requirements/app.txt)
python -m pip install -q "$TORCH" --index-url https://download.pytorch.org/whl/cpu
python -m pip install -q -r requirements/app.txt -r requirements/dev.txt

log "Engine"
(cd crates/engine-py && maturin build --release -q -o ../../target/wheels)
python -m pip install -q --force-reinstall target/wheels/vgc_engine-*.whl

log "Model files from the newest release"
TAG=${MODEL_TAG:-$(gh release view --repo HibikiDev/openVGCengine --json tagName -q .tagName)}
ASSET=$(gh release view "$TAG" --repo HibikiDev/openVGCengine --json assets -q '.assets[].name' | grep -i 'model' | grep -i '\.zip$' | head -1 || true)
mkdir -p .cache/models
if [ -n "$ASSET" ]; then
  gh release download "$TAG" --repo HibikiDev/openVGCengine --pattern "$ASSET" --dir .cache/models --clobber
  unzip -oq ".cache/models/$ASSET" -d .
else
  ASSET=$(gh release view "$TAG" --repo HibikiDev/openVGCengine --json assets -q '.assets[].name' | grep -- '-macos-arm64\.zip$' | head -1)
  gh release download "$TAG" --repo HibikiDev/openVGCengine --pattern "$ASSET" --dir .cache/models --clobber
  unzip -q ".cache/models/$ASSET" -d .cache/models/pkg
  SRC=$(find .cache/models/pkg -type d -name models | head -1)
  mkdir -p models && cp -r "$SRC"/. models/
fi
ls models/*.pt >/dev/null
log "Done: models from $TAG"
