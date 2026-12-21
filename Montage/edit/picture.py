"""Build the graded 1080p H.264 movie from the included sources without intermediate re-encoding."""

import argparse, shutil, sys, subprocess, tempfile
from sequence import CUT, ROOT, MEDIA, FF, read_cut, check_video, write_cut, Path

# The mill clips carry the finished enamel treatment. Earlier studies get gentle
# matching curves on full-range RGB, then one explicitly tagged Rec.709 conversion.
LEVELS = {
    "mill": None,
    "table": "r='0/0.009 0.075/0.073 0.31/0.345 0.64/0.683 0.86/0.894 1/0.996':g='0/0.017 0.075/0.084 0.31/0.336 0.64/0.665 0.86/0.869 1/0.993':b='0/0.028 0.075/0.089 0.31/0.321 0.64/0.629 0.86/0.846 1/0.985'",
    "lamp": "r='0/0.013 0.08/0.092 0.32/0.39 0.64/0.713 0.87/0.917 1/0.998':g='0/0.023 0.08/0.102 0.32/0.36 0.64/0.675 0.87/0.881 1/0.989':b='0/0.032 0.08/0.108 0.32/0.341 0.64/0.638 0.87/0.839 1/0.972'",
}


def match(look):
    if not LEVELS[look]:
        return "format=yuv420p"
    return (
        "scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=gbrp16le,curves="
        + LEVELS[look]
        + ",scale=in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv420p"
    )


def filter_for(c, i, flat=False):
    return (
        f"[{i}:v:0]trim=start_frame={c['start']}:end_frame={c['end']},"
        "setpts=PTS-STARTPTS,setsar=1,"
        + match("mill" if flat else c["look"])
        + ",setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
        + f"[clip{i}]"
    )


def flags(name):
    choices = {
        "libx264": ["-preset", "slow", "-crf", "15", "-profile:v", "high"],
        "h264_nvenc": [
            "-preset",
            "p7",
            "-profile:v",
            "high",
            "-rc",
            "vbr",
            "-cq",
            "14",
            "-b:v",
            "0",
            "-spatial-aq",
            "1",
            "-temporal-aq",
            "1",
        ],
        "h264_mf": ["-b:v", "36M"],
        "h264_videotoolbox": ["-b:v", "36M", "-profile:v", "high"],
    }
    return ["-c:v", name] + choices[name]


def encoder(name):
    if name != "auto":
        return name
    choices = subprocess.check_output([FF, "-v", "error", "-encoders"], text=True)
    for option in ["libx264", "h264_videotoolbox", "h264_mf", "h264_nvenc"]:
        if option in choices:
            return option
    raise RuntimeError("Install FFmpeg with a supported H.264 encoder.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--cut", type=Path, default=CUT)
    p.add_argument("--media", type=Path, default=MEDIA)
    p.add_argument("--audio", type=Path, default=ROOT / "audio" / "Under Load.wav")
    p.add_argument(
        "--encoder",
        default="auto",
        choices=["auto", "libx264", "h264_nvenc", "h264_videotoolbox", "h264_mf"],
    )
    p.add_argument(
        "--flat", action="store_true", help="Leave early clips at their original levels"
    )
    args = p.parse_args()
    out = args.output.resolve()
    if out.exists():
        raise FileExistsError("Use a new output name.")
    cfg = read_cut(args.cut)
    out.parent.mkdir(exist_ok=True, parents=True)
    wav = args.audio.resolve()
    if not wav.exists():
        raise FileNotFoundError(wav)
    files = []
    for c in cfg["clips"]:
        path = args.media / (c["id"] + ".mp4")
        check_video(path, c["length"])
        files.append(path)
    n = len(files)
    with tempfile.TemporaryDirectory(prefix="yield-", dir=out.parent) as tmp:
        write_cut(cfg, tmp)
        filters = [filter_for(c, j, args.flat) for j, c in enumerate(cfg["clips"])]
        filters.append(
            "".join(f"[clip{i}]" for i in range(n))
            + f"concat=n={n}:v=1:a=0,settb=1/24,setpts=N[master]"
        )
        cmd = [
            FF,
            "-nostdin",
            "-hide_banner",
            "-v",
            "error",
            "-stats",
            "-n",
            "-filter_complex_threads",
            "4",
        ]
        for f in files:
            cmd += ["-threads", "2", "-i", str(f)]
        cmd += [
            "-i",
            str(wav),
            "-f",
            "ffmetadata",
            "-i",
            str(Path(tmp) / "chapters.txt"),
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[master]",
            "-map",
            f"{n}:a:0",
            "-map_metadata",
            str(n + 1),
            "-map_chapters",
            str(n + 1),
            "-fps_mode",
            "cfr",
            "-r",
            "24",
            "-af",
            "aresample=async=1:first_pts=0",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-ar",
            "48000",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_range",
            "tv",
        ]
        cmd += flags(encoder(args.encoder)) + [
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-t",
            f"{cfg['frames'] / 24:.8f}",
            str(out),
        ]
        subprocess.run(cmd, check=True)
    info = check_video(out, cfg["frames"])
    assert len(info["chapters"]) == n
    a = next(s for s in info["streams"] if s["codec_type"] == "audio")
    assert abs(float(a["duration"]) - cfg["frames"] / 24) < 0.042
    for c, k in zip(cfg["clips"], info["chapters"]):
        assert abs(c["at"] / 24 - float(k["start_time"])) < 0.002
    print("Checked", cfg["frames"], "frames and", n, "chapter starts.")


if __name__ == "__main__":
    main()
