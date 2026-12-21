"""Optional check for missing, repeated or shuffled frames after an encode.

The comparison is intended for the supplied grade and an unchanged shot.
Input is a numbered PNG folder and a finished movie. NumPy and FFmpeg are required.
"""

import argparse
import csv
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.dont_write_bytecode = True
import finish


def difference(a, b):
    return np.abs(a - b).mean(axis=(1, 2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("frames", type=Path)
    p.add_argument("movie", type=Path)
    p.add_argument("--csv", type=Path, help="Save frame measurements to a new CSV file")
    p.add_argument(
        "--flat", action="store_true", help="Use if the movie was encoded with --flat"
    )
    p.add_argument(
        "--count",
        type=int,
        default=finish.frame_count,
        help="Use a shorter opening range",
    )
    args = p.parse_args()
    n = args.count
    if not 3 <= n <= finish.frame_count:
        p.error("Check the frame count")

    def decode(options):
        command = [
            os.environ.get("FFMPEG", "ffmpeg"),
            "-v",
            "error",
            "-threads",
            "4",
            "-filter_threads",
            "4",
            "-filter_complex_threads",
            "4",
            *options,
            "-frames:v",
            str(n),
            "-an",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
        raw = subprocess.check_output(command, cwd=finish.here)
        if len(raw) != n * 180 * 320:
            raise ValueError("The movie or the PNG sequence is missing frames.")
        return np.frombuffer(raw, "uint8").reshape(n, 180, 320).astype("float32")

    down = "scale=320:180:flags=area,format=gray"
    matrix = "scale=in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709"
    grade = "" if args.flat else finish.grade + ","
    expected = decode(
        [
            "-framerate",
            str(finish.fps),
            "-start_number",
            "1",
            "-i",
            str(args.frames.resolve() / "%04d.png"),
            "-filter_complex",
            "[0:v]" + grade + matrix + "," + down + "[out]",
            "-map",
            "[out]",
        ]
    )
    actual = decode(["-i", str(args.movie.resolve()), "-map", "0:v", "-vf", down])

    error = difference(expected, actual)
    luma = actual.mean(axis=(1, 2))
    motion = difference(actual[1:], actual[:-1])
    nearby = []
    for shift in (0, -1, 1, -2, 2):
        score = difference(np.roll(expected, -shift, 0), actual)
        if shift < 0:
            score[:-shift] = np.inf
        elif shift > 0:
            score[-shift:] = np.inf
        nearby.append(score)
    offset = np.take([0, -1, 1, -2, 2], np.argmin(np.stack(nearby), axis=0))
    if args.csv:
        args.csv.parent.mkdir(exist_ok=True, parents=True)
        with args.csv.open("x", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(
                ("frame", "mean_luma", "vs_previous", "vs_original", "matched_offset")
            )
            w.writerows(zip(range(1, n + 1), luma, [0, *motion], error, offset))
    flags = np.flatnonzero((offset != 0) | (error > 5) | (np.r_[1, motion] == 0)) + 1
    print(
        f"Checked {n} frames. Largest frame-average luma error was {error.max():.2f} on an 8-bit scale."
    )
    if flags.size:
        print(
            "Inspect these frames for a possible repeat, change in grade or timing shift",
            *flags,
        )
        return 1
    print(
        "PASS   All frames matched their corresponding source better than adjacent frames."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
