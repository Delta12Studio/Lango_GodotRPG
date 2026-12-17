"""Run Strive's headless checks with a separate user profile per suite."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile

SUITES = {"interiors": "INTERIORS", "save": "SAVE", "save_picker": "PICKER",
          "collision": "COLLISION", "audio_shutdown": "AUDIO"}
ERROR = re.compile(r"\b(?:FAIL(?:ED|URE)?|ERROR|ERRORS|LEAKED)\b|resources still in use", re.I)


def passed(code, output, suite):
    return (code == 0 and f"{SUITES[suite]} TEST PASS" in output.splitlines()
            and not ERROR.search(output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("godot", type=Path)
    parser.add_argument("suites", nargs="+", choices=SUITES)
    args = parser.parse_args()
    godot = args.godot.resolve()
    if not godot.is_file() or not Path("game/project.godot").is_file():
        parser.error("Supply the Godot console executable and run from Strive's root.")
    root = Path(tempfile.mkdtemp(prefix="strive-qa-"))
    print("Logs", root)
    failed = False
    for suite in dict.fromkeys(args.suites):
        profile = root / suite
        profile.mkdir()
        env = os.environ.copy()
        for key in ("APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME", "XDG_CONFIG_HOME",
                    "XDG_CACHE_HOME", "HOME", "USERPROFILE"):
            env[key] = str(profile)
        log = profile / "test.log"
        cmd = [str(godot), "--headless", "--path", "game", "--fixed-fps", "60",
               "--quit-after", "6000", "--script", f"res://tools/{suite}_test.gd"]
        with log.open("wb") as stream:
            try:
                code = subprocess.run(cmd, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                      timeout=120).returncode
            except subprocess.TimeoutExpired:
                code = -1
                stream.write(b"\nTimed out\n")
        ok = passed(code, log.read_text(encoding="utf-8", errors="replace"), suite)
        print(suite, "PASS" if ok else "FAIL", code)
        failed |= not ok
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
