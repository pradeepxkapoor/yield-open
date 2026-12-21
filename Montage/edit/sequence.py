"""Read the edit once for picture, sound, Blender, chapters and interchange.
All cut coordinates are integers. Source end is exclusive. The first frame is zero.
"""

from pathlib import Path
import csv, json, os, re, subprocess

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "media"
CUT = ROOT / "cut.json"
FF = os.environ.get("FFMPEG", "ffmpeg")
PROBE = os.environ.get("FFPROBE", "ffprobe")


def read_cut(file=CUT):
    cfg = json.loads(Path(file).read_text("utf-8-sig"))
    if (cfg["frames_per_second"], cfg["rate"], cfg["width"], cfg["height"]) != (
        24,
        48000,
        1920,
        1080,
    ):
        raise ValueError("The source clocks are 24 fps and 48 kHz at 1920 by 1080.")
    start = 0
    if not cfg["clips"]:
        raise ValueError("Empty edit")
    for i, row in enumerate(cfg["clips"], 1):
        if not re.fullmatch("[-a-z0-9]+", row["id"]):
            raise ValueError("Use a simple file stem.")
        if (
            not all(type(row[a]) == int for a in ("start", "end", "length"))
            or not 0 <= row["start"] < row["end"] <= row["length"]
        ):
            raise ValueError(f"Bad source trim at cut {i}")
        if row["look"] not in ("mill", "table", "lamp"):
            raise ValueError("Unknown matching curve.")
        row["at"] = start
        row["frames"] = row["end"] - row["start"]
        row["order"] = i
        start += row["frames"]
    cfg["frames"] = start
    return cfg


def tc(frame):
    seconds, sub = divmod(frame, 24)
    minutes, s = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    return f"{h:02}:{m:02}:{s:02}:{sub:02}"


def probe(path):
    return json.loads(
        subprocess.check_output(
            [
                PROBE,
                "-v",
                "error",
                "-show_streams",
                "-show_chapters",
                "-of",
                "json",
                str(path),
            ]
        )
    )


def check_video(path, frames):
    p = probe(path)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    assert (
        v["width"] == 1920 and v["height"] == 1080 and int(v["nb_frames"]) == frames
    ), path
    from fractions import Fraction

    assert (
        Fraction(v["avg_frame_rate"]) == 24
        and abs(float(v.get("start_time", 0))) < 1 / 48
    ), path
    return p


def chapters(cfg):
    lines = [";FFMETADATA1", "title=" + cfg["title"], "artist=Yield"]
    for row in cfg["clips"]:
        name = (
            row["title"]
            .replace("\n", " ")
            .replace("=", "\\=")
            .replace("#", "\\#")
            .replace(";", "\\;")
        )
        lines += [
            "[CHAPTER]",
            "TIMEBASE=1/24",
            "START=" + str(row["at"]),
            "END=" + str(row["at"] + row["frames"]),
            "title=" + name,
        ]
    return "\n".join(lines) + "\n"


def write_cut(cfg, dest):
    dest = Path(dest)
    dest.mkdir(exist_ok=True, parents=True)
    (dest / "chapters.txt").write_text(chapters(cfg), encoding="utf-8")
    with (dest / "cuts.csv").open("w", newline="", encoding="utf8") as h:
        out = csv.writer(h)
        out.writerow(
            [
                "Position",
                "Chapter",
                "Movie",
                "Source in",
                "Source out exclusive",
                "Record in",
                "Record out exclusive",
                "Length in frames",
                "Intent",
            ]
        )
        for c in cfg["clips"]:
            out.writerow(
                [
                    c["order"],
                    c["title"],
                    c["id"] + ".mp4",
                    tc(c["start"]),
                    tc(c["end"]),
                    tc(c["at"]),
                    tc(c["at"] + c["frames"]),
                    c["frames"],
                    c["description"],
                ]
            )


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", type=Path, default=CUT)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    cfg = read_cut(args.cut)
    write_cut(cfg, args.out)
    print(
        f"{len(cfg['clips'])} chapters, {cfg['frames']} frames, {cfg['frames'] / 24:g} seconds."
    )
