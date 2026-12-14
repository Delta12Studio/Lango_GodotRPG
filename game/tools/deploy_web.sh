#!/usr/bin/env bash
# Builds the "Web" preset and prepares it for GitHub Pages (the gh-pages branch).
#
#   GODOT=godot game/tools/deploy_web.sh <gh-pages checkout dir>
#
# Then commit and push that directory. What it does, so every deploy loads cleanly:
# - no PWA service worker (preset "Web" has it off, and nothing here needs threads)
# - keeps tools/web/index.service.worker.js at its old URL: it retires the caching
#   worker one earlier deploy installed (see that file). Never delete it from gh-pages.
# - names the game data index-<commit>.pck and adds ?v=<commit> to the page's
#   scripts, so a browser can never mix files from two builds after a deploy.
set -euo pipefail

GODOT=${GODOT:-godot}
DEST=${1:?usage: deploy_web.sh <gh-pages checkout dir>}
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
OUT="$ROOT/export/web"
VER=$(git -C "$ROOT" rev-parse --short HEAD)
if ! git -C "$ROOT" diff --quiet HEAD -- game; then VER="$VER-dirty"; fi

rm -rf "$OUT" && mkdir -p "$OUT"
"$GODOT" --headless --path "$ROOT/game" --import >/dev/null 2>&1 || true
"$GODOT" --headless --path "$ROOT/game" --export-release "Web" "$OUT/index.html"

mv "$OUT/index.pck" "$OUT/index-$VER.pck"
python3 - "$OUT/index.html" "$VER" <<'PY'
import json, re, sys
path, ver = sys.argv[1], sys.argv[2]
html = open(path).read()
m = re.search(r"const GODOT_CONFIG = (\{.*?\});", html)
cfg = json.loads(m.group(1))
assert "serviceWorker" not in cfg, "the Web preset must not export a PWA service worker"
pck = f"index-{ver}.pck"
cfg["mainPack"] = pck
cfg["fileSizes"][pck] = cfg["fileSizes"].pop("index.pck")
html = html.replace(m.group(0), "const GODOT_CONFIG = " + json.dumps(cfg, separators=(",", ":")) + ";")
html = html.replace('<script src="index.js"></script>', f'<script src="index.js?v={ver}"></script>')
assert f"index.js?v={ver}" in html
open(path, "w").write(html)
PY
cp "$ROOT/game/tools/web/index.service.worker.js" "$OUT/"
touch "$OUT/.nojekyll"

# replace the site's files; old index*.pck builds go too
find "$DEST" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
cp -a "$OUT/." "$DEST/"
echo "web build $VER ready in $DEST"
