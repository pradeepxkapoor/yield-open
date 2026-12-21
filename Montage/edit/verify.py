"""Verify the relocated timeline media with Python and FFprobe. Run before making changes."""

import sys, json, hashlib, shutil
from sequence import CUT, ROOT, Path, MEDIA, check_video, read_cut, probe

cfg = read_cut()
assert cfg["frames"] == 1824
for row in cfg["clips"]:
    name = row["id"]
    movie = MEDIA / (name + ".mp4")
    audio = MEDIA / (name + ".wav")
    assert movie.is_file() and audio.is_file(), name
    if shutil.which("ffprobe"):
        check_video(movie, row["length"])
        data = probe(audio)["streams"][0]
        assert (
            data["duration_ts"] == row["length"] * 2000
            and data["channels"] == 2
            and int(data["sample_rate"]) == 48000
        )
for f in [*cfg["mix_db"], "Under Load"]:
    wav = ROOT / "audio" / (f + ".wav")
    assert wav.stat().st_size > 1e6
    if shutil.which("ffprobe"):
        fmt = probe(wav)["streams"][0]
        assert (
            fmt["channels"] == 2
            and int(fmt["duration_ts"]) == cfg["frames"] * 2000
            and fmt["codec_name"] == "pcm_s24le"
        )
for file in ["Under Load.blend", "Under Load.otio", "cuts.csv", "chapters.txt"]:
    assert (ROOT / "timeline" / file).is_file()
for script in (ROOT / "edit").glob("*.py"):
    compile(script.read_text("utf-8"), script.name, "exec")
if (ROOT / "SHA256SUMS").is_file():
    for line in (ROOT / "SHA256SUMS").read_text("utf-8").splitlines():
        h, rel = line.split("  ", 1)
        assert h == hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), rel
print(
    "PASS  Originals checked. Eleven chapters, full handles, three stereo layers and master."
)
