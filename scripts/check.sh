#!/usr/bin/env bash
# The checks every change must pass before a pull request. CI runs this on every PR
# (.github/workflows/qa.yml), and the Stop hook runs it in cloud sessions.
#
#   bash scripts/check.sh            # everything: linters, import, startup, every suite, playthrough
#   bash scripts/check.sh --quick    # linters, import, startup and scene loading (about a minute)
#
# Env: GODOT (Godot 4.8 binary; installed to /tmp/godot when missing), BASE_REF (default
# origin/main, for the art lint), QA_OUT (default /tmp/kiana-qa/check). Works on Ubuntu from
# a fresh clone and on Windows (Git Bash) with GODOT set. Exits 1 if anything failed.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

QUICK=0
[ "${1:-}" = "--quick" ] && QUICK=1
OUT=${QA_OUT:-/tmp/kiana-qa/check}
BASE_REF=${BASE_REF:-origin/main}
PY=$(command -v python3 || command -v python)
failed=()

step() { echo; echo "== $1"; }

step "Art lint (changed images vs $BASE_REF)"
"$PY" game/tools/qa/art_lint.py --base "$BASE_REF" || failed+=("art lint")

step "Design rules (DECISIONS.md)"
"$PY" game/tools/qa/design_rules.py || failed+=("design rules")

step "Godot"
if [ -z "${GODOT:-}" ]; then
  if command -v godot >/dev/null; then GODOT=$(command -v godot)
  elif [ -x /opt/godot/Godot_v4.8-stable_linux.x86_64 ]; then GODOT=/opt/godot/Godot_v4.8-stable_linux.x86_64
  elif [ -x /tmp/godot/Godot_v4.8-stable_linux.x86_64 ]; then GODOT=/tmp/godot/Godot_v4.8-stable_linux.x86_64
  else
    eval "$(bash game/tools/qa/setup_godot.sh /tmp/godot | grep '^GODOT=')" || true
  fi
fi
if [ -z "${GODOT:-}" ] || ! "$GODOT" --version >/dev/null 2>&1; then
  echo "Godot 4.8 not found and could not be installed (set GODOT)."
  failed+=("godot missing")
else
  "$GODOT" --version
  step "Godot suites"
  if [ $QUICK = 1 ]; then
    "$PY" game/tools/qa/run_suites.py --godot "$GODOT" --out "$OUT" --only scene_load_check --headless \
      || failed+=("godot: see $OUT/summary.json")
  else
    "$PY" game/tools/qa/run_suites.py --godot "$GODOT" --out "$OUT" \
      || failed+=("godot suites: see $OUT/summary.json")
  fi
fi

echo
if [ ${#failed[@]} -eq 0 ]; then
  echo "CHECK PASS"
  exit 0
fi
echo "CHECK FAIL:"
printf '  - %s\n' "${failed[@]}"
exit 1
