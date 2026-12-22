#!/usr/bin/env python3
"""QA runner for The Legend of Kiana: every Godot test suite plus a native startup check.

    python3 game/tools/qa/run_suites.py --godot /path/to/godot --out /tmp/qa [--only combat,items]
                                        [--scope arena|sandbox|full]

Scope: follows kiana/game_mode in game/project.godot. "arena" runs every combat suite and the
arena's own (ARENA_SUITES), "sandbox" adds Willowbrook (SANDBOX_SUITES); the world, dungeon and
progression suites are then skipped and listed as such. --scope full runs them all.
Each suite gets its game mode through KIANA_MODE (suite_mode()).

Run from the repository root. Each suite gets its own empty HOME (so saves and settings
never touch a real profile), runs under xvfb with a renderer when xvfb-run exists (so
capture suites save screenshots to <out>/<suite>/shots), and is judged on:
exit code 0, its exact "... TEST PASS" line, and no SCRIPT ERROR / ERROR / WARNING /
leak lines in the log. Writes <out>/summary.json and prints one line per suite.
It never edits the project; it only reads it and writes under --out.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

# suite -> (pass text, needs a capture dir after --, extra args after the dir)
SUITES = {
    "audio_shutdown": ("AUDIO TEST PASS", False, []),
    "boss": ("BOSS", True, ["god"]),          # dev tool without a PASS line: judged on errors + "BOSS ... defeated"
    "collision": ("COLLISION TEST PASS", False, []),
    "combat": ("COMBAT TEST PASS", True, []),
    "desert": ("DESERT TEST PASS", True, []),
    "element_magic": ("ELEMENT MAGIC TEST PASS", True, []),
    "spell_layers": ("SPELL LAYERS TEST PASS", False, []),
    "animation_consistency": ("ANIMATION CONSISTENCY TEST PASS", False, []),
    "guardian_sword": ("GUARDIAN SWORD TEST PASS", True, []),
    "spell_lab": ("SPELL LAB TEST PASS", True, []),
    "spell_environment": ("SPELL ENVIRONMENT TEST PASS", True, []),
    "directional_assets": ("DIRECTIONAL ASSETS TEST PASS", False, []),
    "spell_matrix": ("SPELL MATRIX TEST PASS", False, []),
    "mayhem_puzzle": ("MAYHEM PUZZLE TEST PASS", False, []),
    "mayhem": ("MAYHEM TEST PASS", False, []),
    "mayhem_imbue": ("MAYHEM IMBUE TEST PASS", False, []),
    "arena_mode": ("ARENA MODE TEST PASS", True, []),
    "arena_controls": ("ARENA CONTROLS TEST PASS", True, []),
    "arena_perf": ("ARENA PERF TEST PASS", False, []),
    "arena_visual_swap": ("ARENA VISUAL SWAP TEST PASS", True, []),
    "animation_inspector": ("ANIMATION INSPECTOR TEST PASS", True, []),
    "arena_tools": ("ARENA TOOLS TEST PASS", True, []),
    "fury": ("FURY TEST PASS", False, []),
    "infusion": ("INFUSION TEST PASS", True, []),
    "interiors": ("INTERIORS TEST PASS", False, []),
    "item_get": ("ITEM GET TEST PASS", True, []),
    "items": ("ITEMS TEST PASS", True, []),
    "magic": ("MAGIC TEST PASS", True, []),
    "sandbox": ("SANDBOX TEST PASS", True, []),
    "save_picker": ("PICKER TEST PASS", False, []),
    "save": ("SAVE TEST PASS", False, []),
    "secrets": ("SECRETS TEST PASS", True, []),
    "shrine_bow": ("SHRINE BOW TEST PASS", True, []),
    "spin_run": ("SPINRUN TEST PASS", True, []),
    "temple": ("TEMPLE TEST PASS", True, []),
    "trial_rewards": ("TRIAL REWARDS TEST PASS", False, []),
    "village": ("VILLAGE TEST PASS", True, []),
    "woods": ("WOODS TEST PASS", False, []),
    "world_map": ("WORLD MAP TEST PASS", True, []),
    "scene_load_check": ("SCENE LOAD CHECK PASS", False, []),
    "qa_playthrough": ("QA PLAYTHROUGH PASS", True, []),   # tools/qa_playthrough.gd, real key + pad events
}
# The combat sandbox scope: the town, the arena, combat systems, saves and UI basics.
SANDBOX_SUITES = {"animation_consistency", "guardian_sword", "directional_assets", "spell_lab", "spell_environment", "spell_matrix",
                  "arena_tools", "audio_shutdown", "collision", "combat", "element_magic", "fury", "infusion",
                  "item_get", "magic", "mayhem", "mayhem_imbue", "sandbox", "save", "save_picker", "spin_run",
                  "trial_rewards", "village", "scene_load_check"}
# Arena-only scope: the same combat coverage without the town, plus the arena's own suites, the
# boss fight and the item weapons.
# Suites that only make sense in arena mode, whatever the scope.
ARENA_ONLY = {"arena_mode", "arena_controls", "arena_perf", "arena_visual_swap", "animation_inspector"}
ARENA_SUITES = SANDBOX_SUITES - {"village"} | ARENA_ONLY | {"boss", "items"}
# Combat suites that play in the arena scene: in the arena scope they run in the mode people
# play. The rest need other rooms or the old Arena Tools page, so they keep the full game.
ARENA_PLAYED = {"animation_consistency", "audio_shutdown", "collision", "combat", "directional_assets", "fury", "guardian_sword", "infusion",
                "mayhem", "mayhem_imbue", "spell_environment", "spell_matrix"}
NOT_TESTS = {"scene_load_check", "qa_playthrough"}      # scripts named without the _test suffix
ERROR = re.compile(r"SCRIPT ERROR|^\s*ERROR:|USER ERROR|^\s*WARNING:|USER WARNING|"
                   r"\bLEAKED\b|resources still in use|\bFAIL\b", re.M)
# Noise from the CI box itself (no sound card, software GL), not from the game.
IGNORE = re.compile(r"ALSA|pulse|PulseAudio|Xlib|XInput|libdecor|V-Sync|"
                    r"dri3|MESA|lavapipe|swrast|glx|GLX|OpenGL API", re.I)
# Lines a suite provokes on purpose (it feeds bad input to check the game copes).
EXPECTED = {
    "world_map": re.compile(r"WorldMapData: skipping missing scene 'res://scenes/levels/no_such_"),
}


def game_mode():
    """kiana/game_mode in game/project.godot (scripts/systems/game_mode.gd): arena, sandbox or full."""
    text = Path("game/project.godot").read_text(errors="replace")
    section = re.search(r"^\[kiana\]$(.*?)(?=^\[|\Z)", text, re.M | re.S)
    mode = section and re.search(r'^game_mode\s*=\s*"(arena|sandbox|full)"\s*$', section.group(1), re.M)
    if not mode:
        sys.exit("game/project.godot: [kiana] game_mode must be \"arena\", \"sandbox\" or \"full\"")
    return mode.group(1)


def suite_mode(name, scope):
    """The game mode a suite runs in (KIANA_MODE)."""
    if name in ARENA_ONLY or (scope == "arena" and name in ARENA_PLAYED):
        return "arena"
    return "sandbox" if name == "sandbox" else "full"


def problems(text, suite=""):
    allowed = EXPECTED.get(suite)
    return [line.strip() for line in text.splitlines()
            if ERROR.search(line) and not IGNORE.search(line)
            and not (allowed and allowed.search(line))]


def run(cmd, env, log, timeout):
    t0 = time.time()
    with log.open("wb") as stream:
        try:
            code = subprocess.run(cmd, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                  timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    return code, round(time.time() - t0, 1)


def profile_env(home):
    home.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    for key in ("HOME", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME",
                "APPDATA", "LOCALAPPDATA"):
        env[key] = str(home)
    if os.name == "nt":
        # Keep Windows shell folders resolvable. Godot stores saves under APPDATA.
        for driver in ("XINPUT_ENABLED", "DIRECTINPUT_ENABLED", "JOYSTICK_RAWINPUT",
                       "JOYSTICK_HIDAPI", "JOYSTICK_WGI", "JOYSTICK_GAMEINPUT"):
            env["SDL_" + driver] = "0"
    else:
        env["USERPROFILE"] = str(home)
    return env


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--godot", default=os.environ.get("GODOT", "godot"))
    ap.add_argument("--out", type=Path, default=Path("/tmp/kiana-qa"))
    ap.add_argument("--only", default="", help="comma-separated suite names")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--headless", action="store_true", help="never use xvfb (no screenshots)")
    ap.add_argument("--scope", choices=["arena", "sandbox", "full"], default=None,
                    help="default: kiana/game_mode in game/project.godot")
    args = ap.parse_args()
    if not Path("game/project.godot").is_file():
        ap.error("run from the repository root")
    godot = shutil.which(args.godot) or args.godot
    xvfb = None if args.headless else shutil.which("xvfb-run")
    rendered = bool(xvfb) or (os.name == "nt" and not args.headless)
    display = [xvfb, "-a", "-s", "-screen 0 1280x720x24"] if xvfb else []
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    found = sorted(p.stem for p in Path("game/tools").glob("*_test.gd"))
    unknown = [s for s in found if s.removesuffix("_test") not in SUITES]
    scope = args.scope or game_mode()
    in_scope = {"arena": ARENA_SUITES, "sandbox": SANDBOX_SUITES}.get(scope, set(SUITES))
    names = [n for n in SUITES if not args.only or n in args.only.split(",")]
    skipped = [n for n in names if n not in in_scope and not args.only]
    names = [n for n in names if n not in skipped]
    print(f"scope: {scope}" + (f" (skipped: {', '.join(skipped)})" if skipped else ""), flush=True)
    results = {}
    if unknown:
        results["_new_suites"] = {"ok": False, "note": "add to run_suites.py SUITES: " + ", ".join(unknown)}

    # 1. Import once, then the 300-frame startup check (STUDIO.md "Before opening a PR").
    env = profile_env(out / "_startup" / "home")
    code, secs = run([godot, "--headless", "--path", "game", "--import"], env, out / "_startup" / "import.log", 900)
    imp = problems((out / "_startup" / "import.log").read_text(errors="replace"))
    results["import"] = {"ok": code == 0 and not imp, "exit": code, "secs": secs, "problems": imp[:20]}
    code, secs = run([godot, "--headless", "--path", "game", "--quit-after", "300"], env,
                     out / "_startup" / "startup_headless.log", 120)
    pr = problems((out / "_startup" / "startup_headless.log").read_text(errors="replace"))
    results["startup_headless"] = {"ok": code == 0 and not pr, "exit": code, "secs": secs, "problems": pr[:20]}
    if rendered:
        cmd = display + [godot, "--path", "game",
               "--rendering-driver", "opengl3", "--audio-driver", "Dummy", "--quit-after", "600"]
        code, secs = run(cmd, env, out / "_startup" / "startup_window.log", 180)
        pr = problems((out / "_startup" / "startup_window.log").read_text(errors="replace"))
        results["startup_window"] = {"ok": code == 0 and not pr, "exit": code, "secs": secs, "problems": pr[:20]}

    # 2. Every suite in its own profile.
    for name in names:
        pass_text, wants_dir, extra = SUITES[name]
        script = f"res://tools/{name}.gd" if name in NOT_TESTS else f"res://tools/{name}_test.gd"
        d = out / name
        env = profile_env(d / "home")
        env["KIANA_MODE"] = suite_mode(name, scope)
        cmd = [godot, "--path", "game", "--fixed-fps", "60", "--script", script]
        if name == "audio_shutdown":
            cmd.insert(1, "--verbose")
        if rendered:
            cmd = display + cmd[:1] + ["--rendering-driver", "opengl3", "--audio-driver", "Dummy"] + cmd[1:]
            if wants_dir:
                (d / "shots").mkdir(parents=True, exist_ok=True)
                cmd += ["--", str(d / "shots")] + extra
            elif name == "fury":
                (d / "shots").mkdir(parents=True, exist_ok=True)
                cmd += ["--", "7", "18", str(d / "shots")]
        else:
            cmd.insert(1, "--headless")
            if name == "boss":
                cmd += ["--", str(d / "shots"), "god"]
        code, secs = run(cmd, env, d / "test.log", args.timeout)
        text = (d / "test.log").read_text(errors="replace")
        pr = problems(text, name)
        if name == "boss":
            passed = code == 0 and re.search(r"BOSS.*(defeat|victory|won)", text, re.I) is not None
        else:
            passed = code == 0 and any(line.strip() == pass_text or line.strip().endswith(pass_text)
                                       for line in text.splitlines())
        results[name] = {"ok": passed and not pr, "pass_line": passed, "exit": code, "secs": secs,
                         "problems": pr[:20], "log": str(d / "test.log")}
        print(f"{name:18} {'PASS' if results[name]['ok'] else 'FAIL'}  exit={code} {secs}s"
              + (f"  {len(pr)} problem lines" if pr else ""), flush=True)

    for k in ("import", "startup_headless", "startup_window"):
        if k in results:
            print(f"{k:18} {'PASS' if results[k]['ok'] else 'FAIL'}  exit={results[k]['exit']}")
    if skipped:
        results["_scope"] = {"ok": True, "scope": scope, "skipped": skipped}
    (out / "summary.json").write_text(json.dumps(results, indent=2))
    bad = [k for k, v in results.items() if not v["ok"]]
    print("QA SUITES", "PASS" if not bad else "FAIL: " + ", ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
