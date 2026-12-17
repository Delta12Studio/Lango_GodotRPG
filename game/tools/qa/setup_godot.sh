#!/usr/bin/env bash
# Installs Godot 4.8 (Linux, x86_64) and its export templates for QA runs in a cloud or CI box.
#
#   game/tools/qa/setup_godot.sh [dir]      (default /tmp/godot)
#
# Prints the GODOT path to use. Templates go under the HOME given in QA_HOME (default
# <dir>/home), which is also the HOME to use for exports, so the real profile is never touched.
set -euo pipefail
DIR=${1:-/tmp/godot}
VER=4.8-stable
BASE=https://github.com/godotengine/godot-builds/releases/download/$VER
QA_HOME=${QA_HOME:-$DIR/home}
mkdir -p "$DIR"
if [ ! -x "$DIR/Godot_v${VER}_linux.x86_64" ]; then
  curl -fsSLo "$DIR/godot.zip" "$BASE/Godot_v${VER}_linux.x86_64.zip"
  unzip -oq "$DIR/godot.zip" -d "$DIR" && rm "$DIR/godot.zip"
fi
TPL="$QA_HOME/.local/share/godot/export_templates/${VER/-/.}"
if [ ! -f "$TPL/web_nothreads_release.zip" ]; then
  curl -fsSLo "$DIR/templates.tpz" "$BASE/Godot_v${VER}_export_templates.tpz"
  mkdir -p "$TPL" && unzip -oq "$DIR/templates.tpz" -d "$DIR/tpl" && cp -r "$DIR/tpl/templates/." "$TPL/"
  rm -rf "$DIR/tpl" "$DIR/templates.tpz"
fi
echo "GODOT=$DIR/Godot_v${VER}_linux.x86_64"
echo "QA_HOME=$QA_HOME"
