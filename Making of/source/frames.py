"""Extract the published stills from a complete set of chapter movies."""

import argparse, csv, concurrent.futures as cf, json, shutil, subprocess as sp
from pathlib import Path

root = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument("--library", type=Path, default=root.parent)
p.add_argument("--output", type=Path, default=root / "images")
p.add_argument("--chapter", default="all")
p.add_argument("--replace", action="store_true")
args = p.parse_args()
dest = args.output
dest.mkdir(parents=True, exist_ok=True)
media = args.library / "Montage" / "media"
stills = {
    "strike": [1, 49, 67, 80, 115, 175, 224],
    "glass": [128],
    "filament": [138],
    "porcelain": [83],
    "steel": [88],
    "concrete": [79],
    "wood": [81],
    "belt": [75, 96, 121, 139, 168],
    "gauge": [1, 49, 81, 111, 154, 180],
    "oil": [1, 58, 86, 111, 160, 168],
    "cascade": [1, 26, 69, 96, 127, 146, 174, 212, 254, 292, 307, 309],
}


def extract(item):
    src, n = item
    out = dest / (f"{src}-{n:03d}.jpg")
    if out.exists() and not args.replace:
        raise FileExistsError(out)
    sp.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-threads",
            "2",
            "-ss",
            str((n - 1) / 24),
            "-i",
            str(media / (src + ".mp4")),
            "-vf",
            "scale=1920:-2:flags=lanczos:out_range=full",
            "-frames:v",
            "1",
            "-q:v",
            "1",
            "-pix_fmt",
            "yuvj444p",
            "-update",
            "1",
            str(out),
        ],
        check=True,
    )
    if not out.exists() or out.stat().st_size < 4096:
        raise ValueError(out)


items = [
    (k, n)
    for k, frames in stills.items()
    if args.chapter in ("all", k) or args.chapter == "first-ten" and k != "cascade"
    for n in frames
]
if not items:
    raise ValueError(args.chapter)
with cf.ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(extract, items))
print("Extracted", len(items), "chapter frames. Frame numbers start at one.")
