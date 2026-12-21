"""Offline checks for a relocated release. No third-party Python packages."""

from pathlib import Path
import csv, hashlib, json, math, shutil, struct, subprocess

root = Path(__file__).resolve().parents[1]


def require(ok, what):
    if not ok:
        raise ValueError(str(what))


info = json.loads((root / "shot.json").read_text(encoding="utf8"))
for item in info["files"]:
    require((root / item).is_file(), item)
for script in root.rglob("*.py"):
    compile(script.read_text(encoding="utf8"), script.name, "exec")
duration = info["frames"] / 24.0
with (root / "audio/mix/events.csv").open(encoding="utf8") as f:
    events = list(csv.DictReader(f))
require(
    events and all(0 <= float(e["seconds"]) < duration for e in events),
    "Sound event out of range",
)
for w in (root / "audio/mix").glob("*.wav"):
    raw = w.read_bytes()
    fmt = raw.index(b"fmt ") + 8
    data = raw.index(b"data") + 4
    channels, hz, _, align = struct.unpack_from("<HIIH", raw, fmt + 2)
    size = struct.unpack_from("<I", raw, data)[0]
    require(channels == 2 and hz == 48000 and size == round(hz * duration) * align, w)
if shutil.which("ffprobe"):
    report = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-of",
                "json",
                "-show_streams",
                str(root / info["movie"]),
            ]
        )
    )
    v = next(st for st in report["streams"] if st["codec_type"] == "video")
    require(
        v["width"] == 1920
        and v["height"] == 1080
        and int(v["nb_frames"]) == info["frames"],
        "preview count or size",
    )
    require(
        any(st["codec_type"] == "audio" for st in report["streams"]), "preview sound"
    )
props = root / "props"
catalog = json.loads((props / "catalog.json").read_text(encoding="utf8"))
for name, item in catalog.items():
    data = (props / item["file"]).read_bytes()
    magic, ver, length, spec, typ = struct.unpack_from("<4sIII4s", data)
    require(
        magic == b"glTF" and typ == b"JSON" and ver == 2 and length == len(data), name
    )
    glb = json.loads(data[20 : 20 + spec].decode("utf8"))
    require(
        glb["meshes"]
        and all(
            "uri" not in ob for ob in glb.get("buffers", []) + glb.get("images", [])
        ),
        name,
    )
    require(item["triangles"] > 0, name)
if (props / "motion.json").is_file():
    motion = json.loads((props / "motion.json").read_text())
    require(
        all((props / a["asset"]).is_file() for a in motion["nodes"]), "motion assets"
    )
    require(len(motion["frames"]) == info["frames"], "motion duration")
    for row in motion["frames"]:
        require(len(row) == len(motion["nodes"]), "track count")
        for xyzq in row:
            require(
                all(math.isfinite(a) for a in xyzq)
                and abs(sum(v * v for v in xyzq[3:]) - 1) < 1e-4,
                "bad pose",
            )
if (root / "SHA256SUMS").exists():
    for line in (root / "SHA256SUMS").read_text(encoding="utf8").splitlines():
        checksum, rel = line.split("  ", 1)
        require(hashlib.sha256((root / rel).read_bytes()).hexdigest() == checksum, rel)
print(
    "PASS",
    info["title"],
    len(catalog),
    "self-contained GLBs,",
    len(events),
    "audio cues,",
    duration,
    "seconds.",
)
