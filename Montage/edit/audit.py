"""Compare a published encode to the edit one frame at a time. FFmpeg, NumPy and SciPy."""

import subprocess, argparse, csv, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate, correlation_lags
from sequence import CUT, ROOT, MEDIA, read_cut, check_video, FF, Path
from picture import match


def frames(path, extra=""):
    cmd = [
        FF,
        "-v",
        "error",
        "-threads",
        "3",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        extra + "scale=160:90:flags=area,format=gray",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "gray",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, dtype="u1").reshape(-1, 90, 160).astype(np.float32)


def difference(a, b):
    return abs(a - b).mean(axis=(1, 2))


def check_sound(movie, cfg, master):
    rate, w = wavfile.read(master)
    assert rate == 48000 and len(w) == cfg["frames"] * 2000
    wave = w.astype("f") / 2147483648 if w.dtype.kind == "i" else w
    decoded = np.frombuffer(
        subprocess.check_output(
            [
                FF,
                "-v",
                "error",
                "-i",
                str(movie),
                "-map",
                "0:a:0",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-f",
                "f32le",
                "pipe:1",
            ]
        ),
        dtype="<f4",
    ).reshape(-1, 2)
    if abs(len(decoded) - len(wave)) > 2048:
        raise ValueError("Audio length differs by more than an AAC packet and padding")
    lags = []
    for c in cfg["clips"]:
        a = c["at"] * 2000
        b = min(a + c["frames"] * 2000, len(decoded), len(wave))
        x = wave[a:b].mean(axis=1)
        y = decoded[a:b].mean(axis=1)
        lag = correlation_lags(len(y), len(x))
        score = correlate(y, x, method="fft") / (
            np.linalg.norm(x) * np.linalg.norm(y) + 1e-15
        )
        i = int(np.argmax(score))
        lags.append((c["id"], int(lag[i]), float(score[i])))
    shifts = max(abs(l[1]) for l in lags)
    corr = min(l[2] for l in lags)
    print(
        "Maximum audio shift",
        shifts,
        "samples. Lowest chapter correlation",
        round(corr, 4),
    )
    if shifts > 12 or corr < 0.942:
        raise ValueError("Check sound timing at " + str(lags))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie", type=Path)
    p.add_argument("--cut", type=Path, default=CUT)
    p.add_argument("--master", type=Path, default=ROOT / "audio" / "Under Load.wav")
    p.add_argument("--media", type=Path, default=MEDIA)
    p.add_argument("--report", type=Path)
    args = p.parse_args()
    cfg = read_cut(args.cut)
    co = check_video(args.movie, cfg["frames"])
    assert len(co["chapters"]) == len(cfg["clips"])
    actual = frames(args.movie)
    assert len(actual) == cfg["frames"]
    rows = []
    warning = []
    for c, k in zip(cfg["clips"], co["chapters"]):
        assert k["tags"]["title"] == c["title"]
        assert abs(c["at"] / 24 - float(k["start_time"])) < 0.002
        expect = frames(
            args.media / (c["id"] + ".mp4"),
            f"trim=start_frame={c['start']}:end_frame={c['end']},setpts=PTS-STARTPTS,setsar=1,"
            + match(c["look"])
            + ",",
        )
        start = c["at"]
        v = actual[start : start + len(expect)]
        if len(v) != len(expect) or len(expect) != c["frames"]:
            raise ValueError(
                f"{c['id']}: expected {c['frames']} frames, decoded {len(expect)} source and {len(v)} output frames."
            )
        errors = difference(expect, v)
        motion = np.r_[100.0, difference(v[1:], v[:-1])]
        order = [0, -1, 1, -2, 2]
        diffs = []
        for offset in order:
            value = difference(np.roll(expect, -offset, 0), v)
            if offset < 0:
                value[:-offset] = np.inf
            if offset > 0:
                value[-offset:] = np.inf
            diffs.append(value)
        delta = np.take(order, np.argmin(diffs, axis=0))
        for j in range(len(expect)):
            rows.append(
                (
                    c["id"],
                    start + j,
                    c["start"] + j,
                    round(float(errors[j]), 4),
                    int(delta[j]),
                    round(float(motion[j]), 5) if j else "cut",
                )
            )
            if errors[j] > 3 or delta[j] != 0 or motion[j] == 0:
                warning.append(rows[-1])
        print(
            c["id"],
            len(v),
            "frames. Maximum mean luma error",
            round(float(errors.max()), 2),
        )
    if args.report:
        with args.report.open("x", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "Shot",
                    "Edit frame",
                    "Source frame",
                    "Mean error",
                    "Closest offset",
                    "Movement",
                ]
            )
            writer.writerows(rows)
    check_sound(args.movie, cfg, args.master)
    if warning:
        raise ValueError(f"Inspect {len(warning)} frames. First cases {warning[:12]}")
    print("PASS", len(rows), "frames, chapter markers and soundtrack")


if __name__ == "__main__":
    main()
