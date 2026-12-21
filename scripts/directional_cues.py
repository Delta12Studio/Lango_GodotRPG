"""Compile only choreography. Target selection and projectile travel belong to Godot."""
import json
from pathlib import Path
import sys
import io
import zipfile

ROOT = Path(__file__).resolve().parents[1] / "game/assets/vfx/mayhem/directional"


def compile_cues(source):
    prefix = "Elemental_Mayhem_Directional/"
    with zipfile.ZipFile(source) as outer:
        with zipfile.ZipFile(io.BytesIO(outer.read(prefix + "00_docs_and_tools.zip"))) as docs:
            manifest = json.loads(docs.read(prefix + "manifest.json"))
    result = {"version": 1}
    for anim in manifest["animations"]:
        key, mode = anim["spell_id"], anim["mode"]
        if mode not in ("forward", "area"):
            continue
        tracks = {}
        for direction, timeline in anim["example_timeline"].items():
            clips = []
            for c in timeline["clips"]:
                _, spell, group, heading, part = c["part"].split("/")
                if part.startswith(("bolt_", "lead_")):
                    continue
                assert group == mode and spell == f"T{len(key)}_{key}"
                start = c["at_ms"]
                finish = c.get("until_ms", start + anim["phases"][part]["ms"])
                clips.append([heading+"/"+part, start, finish, c["offset_from_caster_feet"],
                              c.get("velocity_px_s", [0, 0]), c.get("skip_ms", 0),
                              c.get("start_height_px", 0), c.get("fall_px_s", 0)])
            tracks[direction] = sorted(clips, key=lambda x: x[1])
        result[key+"_"+mode] = tracks
    assert len(result) == 77
    ROOT.mkdir(exist_ok=True, parents=True)
    (ROOT/"cues.json").write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    compile_cues(sys.argv[1])
