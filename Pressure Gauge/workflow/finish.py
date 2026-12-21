"""Finish the numbered PNG sequence with the look and optional stereo master."""

import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess

here = Path(__file__).resolve().parent
fps = 24
frame_count = 180
# Input: AgX display-referred RGB. The file name is relative to the workflow folder.
grade = """format=gbrp16le,split=2[clean][input];[input]lut3d=file=DriveBelt.cube:interp=tetrahedral[graded];[clean][graded]blend=all_expr='A*0.61+B*0.39',curves=r='0/0.019 0.17/0.187 0.43/0.487 0.76/0.791 1/0.995':g='0/0.024 0.17/0.193 0.43/0.481 0.76/0.786 1/0.99':b='0/0.036 0.17/0.204 0.43/0.473 0.76/0.761 1/0.988'"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "frames", type=Path, help="Directory containing 0001.png through 0180.png"
    )
    parser.add_argument("movie", type=Path, help="New .mp4 file")
    parser.add_argument(
        "--audio",
        type=Path,
        default=here.parent / "audio" / "mix" / "Pressure Gauge.wav",
    )
    parser.add_argument("--silent", action="store_true")
    parser.add_argument(
        "--flat", action="store_true", help="Leave the Blender colors alone"
    )
    parser.add_argument(
        "--encoder",
        choices=["auto", "libx264", "h264_nvenc", "h264_mf", "h264_videotoolbox"],
        default="auto",
    )
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    src = args.frames.resolve()
    dst = args.movie.resolve()
    if dst.exists() and not args.replace:
        raise FileExistsError(str(dst))
    if dst.suffix.lower() != ".mp4":
        parser.error("Use an .mp4 destination")
    dst.parent.mkdir(parents=True, exist_ok=True)
    ff = shutil.which(os.environ.get("FFMPEG", "ffmpeg"))
    if not ff:
        raise RuntimeError("FFmpeg is required. Either put it on PATH or set FFMPEG.")
    listing = subprocess.check_output(
        [ff, "-hide_banner", "-encoders"], encoding="utf-8", errors="replace"
    )
    choices = (
        ["libx264", "h264_mf", "h264_videotoolbox", "h264_nvenc"]
        if args.encoder == "auto"
        else [args.encoder]
    )
    encoder = next((name for name in choices if f" {name} " in listing), None)
    if not encoder:
        parser.error(
            "This FFmpeg does not list a compatible H.264 encoder. See WORKFLOW.md."
        )
    args.encoder = encoder
    print("Encoder", encoder, flush=True)
    size = None
    for i in range(1, frame_count + 1):
        path = src / f"{i:04}.png"
        with path.open("rb") as f:
            h = f.read(24)
            f.seek(-12, 2)
            if h[:8] != bytes.fromhex("89504e470d0a1a0a") or f.read(8) != bytes.fromhex(
                "0000000049454e44"
            ):
                raise IOError("Incomplete image: " + path.name)
            dims = struct.unpack(">II", h[16:24])
            if size and dims != size:
                raise ValueError("Mixed image dimensions")
            size = dims
    if any(v % 2 for v in size):
        raise ValueError("Choose an even width and height")
    cmd = [
        ff,
        "-hide_banner",
        "-loglevel",
        "warning",
        "-nostdin",
        "-y" if args.replace else "-n",
        "-filter_complex_threads",
        "4",
        "-framerate",
        str(fps),
        "-start_number",
        "1",
        "-i",
        str(src / "%04d.png"),
    ]
    if not args.silent:
        cmd += ["-i", str(args.audio.resolve())]
    matrix = "scale=in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709"
    look = ("" if args.flat else grade + ",") + matrix
    cmd += ["-filter_complex", "[0:v]" + look + "[master]", "-map", "[master]"]
    if not args.silent:
        cmd += [
            "-map",
            "1:a:0",
            "-af",
            "aresample=async=1:first_pts=0",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-ar",
            "48000",
        ]
    cmd += [
        "-t",
        str(frame_count / fps),
        "-fps_mode",
        "cfr",
        "-r",
        str(fps),
        "-c:v",
        args.encoder,
    ]
    flags = {
        "libx264": ["-preset", "slow", "-crf", "15", "-profile:v", "high"],
        "h264_nvenc": [
            "-preset",
            "p7",
            "-profile:v",
            "high",
            "-rc",
            "vbr",
            "-cq",
            "15",
            "-b:v",
            "0",
            "-spatial-aq",
            "1",
            "-temporal-aq",
            "1",
        ],
        "h264_videotoolbox": ["-b:v", "32M", "-profile:v", "high"],
        "h264_mf": ["-b:v", "32M"],
    }
    cmd += flags[args.encoder] + [
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(dst),
    ]
    subprocess.run(cmd, cwd=here, check=True)
    print("Encoded", dst.name, "at", size, fps, "fps", flush=True)


if __name__ == "__main__":
    main()
