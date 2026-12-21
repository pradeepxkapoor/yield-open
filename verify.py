"""Run from any location. Check the extracted studio with standard Python 3.11+."""

from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote
import argparse, hashlib, json, struct, subprocess, re, shutil, zipfile
from get_assets import inventory

root = Path(__file__).resolve().parent
args = argparse.ArgumentParser(description=__doc__)
edition = args.add_mutually_exclusive_group()
edition.add_argument("--source", action="store_true", help="Test a plain Git checkout")
edition.add_argument("--full", action="store_true", help="Require all studio assets")
options = args.parse_args()
assets = inventory(root)
source_only = options.source or (not options.full and not (root / "film/Under Load.mp4").exists())


def check(test, message):
    if not test:
        raise ValueError(message)


def local(base, link):
    if link.startswith(("https:", "http:", "#", "data:", "mailto:")):
        return
    file = (base / unquote(link.partition("#")[0])).resolve()
    check(file.is_relative_to(root), (base, link))
    rel = file.relative_to(root).as_posix()
    check(file.exists() or (source_only and rel in assets), (base, link))


class Read(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src", "poster") and v:
                local(self.path.parent, v)


seen = set()
for line in (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
    h, rel = line.split("  ", 1)
    fp = (root / rel).resolve()
    check(fp.is_relative_to(root) and rel not in seen, rel)
    seen.add(rel)
    if rel in assets:
        check(assets[rel] == h, rel)
        if source_only:
            continue
    check(fp.is_file(), "Missing " + rel + ". See get_assets.py to install release data.")
    with fp.open("rb") as f:
        check(hashlib.file_digest(f, "sha256").hexdigest() == h, rel)
    if fp.suffix == ".py":
        compile(fp.read_bytes(), rel, "exec")
    if fp.suffix == ".html":
        Read(fp).feed(fp.read_text(encoding="utf-8"))
    if fp.suffix == ".md":
        for link in re.findall(r"\]\(([^()]+)\)", fp.read_text(encoding="utf-8")):
            local(fp.parent, link)
    if fp.suffix == ".pptx":
        with zipfile.ZipFile(fp) as z:
            check(z.testzip() is None, fp)
check(set(assets) <= seen, "Asset index disagrees with the complete manifest")
print("Checked", len(seen) - (len(assets) if source_only else 0), "files and local links.")
catalog = json.loads(
    (root / "library/catalog.js")
    .read_text(encoding="utf-8")
    .strip()
    .removeprefix("const library=")
    .removesuffix(";")
)
check(len(catalog["rows"]) == 77, "Model count")
check(
    len(catalog["wheel"]["ids"]) == 26 and len(catalog["wheel"]["frames"]) == 312,
    "Assembly",
)
part_ids = set(catalog["wheel"]["ids"])
check(len(part_ids) == 26 and part_ids <= {r["id"] for r in catalog["rows"]}, "Wheel parts")
for item in catalog["rows"]:
    if source_only and item["id"] not in part_ids:
        continue
    model = root / item["file"]
    check(model.stat().st_size == item["bytes"], item["file"])
    with model.open("rb") as handle:
        magic, version, size = struct.unpack("<4sII", handle.read(12))
        check((magic, version, size) == (b"glTF", 2, item["bytes"]), model)
    view = root / "library/packed" / item["packet"]
    with view.open("r", encoding="ascii") as h:
        check(
            h.read(170).startswith("YIELD.receive(" + json.dumps(item["id"]) + ","),
            view,
        )
check(sum(c["end"] - c["start"] for c in catalog["cut"]) == 1824, "Edit length")
if source_only:
    print("Verified the 26-part replay and source tree. Open replay.html.")
    raise SystemExit(0)
if shutil.which("ffprobe"):
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_chapters",
            "-of",
            "json",
            str(root / "film/Under Load.mp4"),
        ]
    )
    info = json.loads(out)
    pic = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next(s for s in info["streams"] if s["codec_type"] == "audio")
    check(
        pic["width"] == 1920
        and pic["height"] == 1080
        and int(pic["nb_frames"]) == 1824
        and len(info["chapters"]) == 11,
        "Picture checks",
    )
    check(
        abs(float(a["duration"]) - 76) < 1 / 24 and a["channels"] == 2, "Sound checks"
    )
print("Verified 77 objects, wheel replay, edit duration and film structure.")
