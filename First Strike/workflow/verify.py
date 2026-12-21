"""Check the distribution in place, without connecting to a service or rendering frames."""

import argparse
import csv
import json
import shutil
import struct
import subprocess
from fractions import Fraction
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote
import wave

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def must_exist(file):
    f = (ROOT / file).resolve()
    require(f.is_relative_to(ROOT), f"Path outside kit: {file}")
    require(f.is_file() and f.stat().st_size, f"Missing or empty file: {file}")
    return f


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.anchors = set()
        self.count = 0

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if "id" in attr:
            require(attr["id"] not in self.ids, "Duplicate id " + attr["id"])
            self.ids.add(attr["id"])
        for key in ("src", "href", "poster"):
            if key not in attr:
                continue
            address = unquote(attr[key])
            if address.startswith("#"):
                self.anchors.add(address[1:])
            else:
                must_exist(address)
                self.count += 1


def check_glb(path, animated=False):
    with path.open("rb") as f:
        magic, version, length, n, chunk = struct.unpack("<4sIII4s", f.read(20))
        require(
            (magic, version, chunk) == (b"glTF", 2, b"JSON"),
            "Bad GLB header in " + path.name,
        )
        require(
            length == path.stat().st_size and n < length - 20, "Truncated " + path.name
        )
        data = json.loads(f.read(n))
        bin_size, chunk_type = struct.unpack("<I4s", f.read(8))
        require(
            chunk_type == b"BIN\x00" and f.tell() + bin_size == length,
            "Bad BIN chunk in " + path.name,
        )
    require(
        data.get("meshes") and data.get("materials"),
        path.name + " lacks geometry or shading",
    )
    require(
        all(
            "uri" not in asset
            for section in ("buffers", "images")
            for asset in data.get(section, [])
        ),
        "External resource in " + path.name,
    )
    indices = [
        data["accessors"][p["indices"]]["count"]
        for m in data["meshes"]
        for p in m["primitives"]
    ]
    require(all(i % 3 == 0 for i in indices), "Non-triangular mesh in " + path.name)
    if animated:
        require(len(data.get("animations", [])) == 1, "Expected one action")
        anim = data["animations"][0]
        targets = {data["nodes"][c["target"]["node"]]["name"] for c in anim["channels"]}
        require(
            {"Ball and sling", "Twenty tonne flywheel", "Safety sling 0", "Freed stud"}
            <= targets,
            "Missing motion",
        )
        for sampler in anim["samplers"]:
            keys = data["accessors"][sampler["input"]]
            require(
                keys["count"] == 228
                and abs(keys["min"][0]) < 0.0001
                and abs(keys["max"][0] - 227 / 24) < 0.0001,
                "Expected 228 samples starting at zero",
            )
    return sum(indices) // 3


def inspect_audio():
    cfg = json.loads(must_exist("audio/mix.json").read_text("utf-8"))
    names = set(cfg["levels_db"])
    require(names == {"Mill", "Glass", "Iron", "Sling"}, "Check stem names")
    for name in sorted(names | {"First Strike"}):
        path = must_exist("audio/mix/" + name + ".wav")
        with wave.open(str(path), "rb") as wav:
            require(
                (wav.getnchannels(), wav.getframerate(), wav.getnframes())
                == (2, 48000, 456000),
                "Invalid stem format: " + name,
            )
            require(
                wav.getsampwidth() == (3 if name == "First Strike" else 2),
                "Wrong bit depth: " + name,
            )
            samples = wav.readframes(wav.getnframes())
            require(
                len(samples) == 456000 * 2 * wav.getsampwidth() and any(samples),
                "Silent or incomplete: " + name,
            )
    with must_exist("audio/mix/events.csv").open(newline="", encoding="utf-8") as f:
        events = list(csv.DictReader(f))
    times = [float(r["seconds"]) for r in events]
    require(
        0 <= times[0] <= times[-1] < 9.5 and sorted(times) == times,
        "Invalid sound event timing",
    )
    require({r["stem"] for r in events} == names, "Stem missing from event list")
    for code in ("0387", "1043", "1300", "1591", "1773", "1778"):
        must_exist(f"audio/sources/{code}.wav")
    require(
        len(list((ROOT / "audio/sources").glob("impact*.ogg"))) == 11,
        "Missing impact sounds",
    )
    must_exist("audio/sources/Kenney-CC0.txt")
    print(f"PASS   4 layers, stereo master and {len(events)} events")


def inspect_picture(probe):
    path = must_exist("preview/first-strike.mp4")
    info = json.loads(
        subprocess.check_output(
            [
                probe,
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next(s for s in info["streams"] if s["codec_type"] == "audio")
    require(
        (v["width"], v["height"], Fraction(v["avg_frame_rate"]), int(v["nb_frames"]))
        == (1920, 1080, 24, 228),
        "Movie timing or dimensions",
    )
    require(
        (a["channels"], int(a["sample_rate"])) == (2, 48000), "Expected 48 kHz stereo"
    )
    for stream in (a, v):
        require(abs(float(stream["duration"]) - 9.5) < 1 / 24, "Wrong duration")
    print("PASS   Movie metadata, 9.5 seconds of picture and sound")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--blender",
        nargs="?",
        const="blender",
        metavar="PATH",
        help="Also open both projects and reimport all GLBs in separate background sessions",
    )
    args = p.parse_args()
    for path in (
        "README.md",
        "LICENSE",
        "CREDITS.md",
        "scene/build.py",
        "scene/settings.json",
        "workflow/palette.py",
        "workflow/finish.py",
        "workflow/render.py",
        "audio/mix.py",
    ):
        must_exist(path)
    links = Links()
    links.feed(must_exist("index.html").read_text("utf-8"))
    require(links.anchors <= links.ids, "Broken anchor")
    print(f"PASS   {links.count} local file links, no remote dependencies in the guide")
    catalog = json.loads(must_exist("props/catalog.json").read_text("utf-8"))
    require(len(catalog) == 8, "Missing props")
    triangles = 0
    for name, asset in catalog.items():
        count = check_glb(must_exist("props/" + asset["file"]))
        require(count == asset["triangles"], "Triangle count differs for " + name)
        triangles += count
    check_glb(must_exist("props/mechanism.glb"), True)
    print(
        f"PASS   8 standalone props with {triangles:,} triangles, 1 zero-based animated mechanism"
    )
    inspect_audio()
    if probe := shutil.which("ffprobe"):
        inspect_picture(probe)
    else:
        print("SKIP   Install ffprobe to inspect the movie's audio and video streams")
    if args.blender:
        for project, script in [
            ("scenes/First Strike.blend", "check_scene"),
            ("scenes/Sound edit.blend", "check_edit"),
            (None, "check_props"),
        ]:
            cmd = [args.blender, "-b", "--factory-startup", "--python-exit-code", "1"]
            if project:
                cmd.append(str(must_exist(project)))
            cmd += ["-P", str(must_exist("workflow/" + script + ".py"))]
            subprocess.run(cmd, check=True, cwd=ROOT)
    print("Kit checks complete.")


if __name__ == "__main__":
    main()
