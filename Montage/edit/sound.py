"""Rebuild the linked stereo mix and three separately editable layers."""

import argparse, subprocess, json, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from sequence import Path, ROOT, MEDIA, CUT, FF, read_cut, tc

SR = 48000
SPF = 2000


def gain(d):
    return 10 ** (d / 20)


def vec(t):
    return int(round(t * SR))


def convert(data):
    if data.dtype.kind == "f":
        return np.asarray(data, np.float32)
    return data.astype(np.float32) / (np.iinfo(data.dtype).max + 1.0)


def band(x, f1, f2):
    return sosfilt(
        butter(2, [f1, f2], fs=SR, btype="bandpass", output="sos"), x
    ).astype("f")


def stereo(x, pan):
    a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], axis=-1).astype("f")


def rms(x):
    return max(1e-9, float(np.sqrt(np.mean(x * x))))


def level(x, d):
    return x * (gain(d) / rms(x))


def shoulder(x, length, out=False):
    if length <= 1:
        return
    view = x[::-1] if out else x
    k = min(len(x) // 2, int(length))
    view[:k] *= np.sin(np.linspace(0, np.pi / 2, k, dtype="f"))[:, None] ** 2


def editor_audio(cfg, folder):
    n = cfg["frames"] * SPF
    layer = np.zeros((n, 2), "f")
    rows = cfg["clips"]
    for j, c in enumerate(rows):
        rate, x = wavfile.read(folder / (c["id"] + ".wav"))
        if rate != SR or x.shape != (c["length"] * SPF, 2):
            raise ValueError(c["title"] + " requires stereo, 48 kHz source handles.")
        start = c["at"] * SPF
        stop = start + c["frames"] * SPF
        a = c["start"] * SPF
        b = c["end"] * SPF
        bridge = round(SR * c["bridge_ms"] * 0.001)
        next_bridge = (
            round(SR * rows[j + 1]["bridge_ms"] * 0.001) if j + 1 < len(rows) else 0
        )
        head = min(a, int(0.42 * bridge), start)
        tail = min(len(x) - b, int(0.87 * next_bridge), n - stop)
        clip = convert(x[a - head : b + tail]).copy()
        shoulder(clip, head + vec(0.007))
        shoulder(clip, tail + vec(0.027 if tail else 0.011), True)
        layer[start - head : stop + tail] += clip * gain(c["gain_db"])
    return layer


def mechanical(cfg, n, rng):
    # A low rotational tone connects the studio studies to the big hall. The
    # shiver increases through the dial, then releases when the wheel gives way.
    row = cfg["clips"]
    onset = {c["id"]: c["at"] / 24 for c in row}
    t = np.arange(n) / SR
    knots = [c["at"] / 24 for c in row] + [n / SR]
    root = {
        "strike": 43.6,
        "glass": 46.3,
        "filament": 46.5,
        "porcelain": 48.7,
        "steel": 51.1,
        "concrete": 49.8,
        "wood": 53.4,
        "belt": 56.3,
        "gauge": 58.3,
        "oil": 62.3,
        "cascade": 49.7,
    }
    hz = np.interp(t, knots, [root.get(c["id"], 49.0) for c in row] + [33.4])
    phase = np.cumsum(2 * np.pi * (hz * (1 + 0.003 * np.sin(2.07 * t))) / SR)
    tonal = (
        np.sin(phase)
        + 0.344 * np.sin(phase * 2.012)
        + 0.143 * np.sin(phase * 3.004)
        + 0.047 * np.sin(phase * 6.952)
    )
    throb = 0.44 + 0.56 * (0.5 + 0.5 * np.sin(phase / 31 - 0.54)) ** 2.1
    press = onset.get("cascade", 0.8 * n / SR)
    env = np.interp(
        t,
        [
            0,
            0.28,
            press * 0.13,
            press * 0.276,
            press * 0.591,
            press * 0.709,
            press * 0.872,
            press - 0.39,
            press,
            press + 1.22,
            press + 2.6,
            press + 3.0,
            press + 6.0,
            max(press + 6.01, n / SR - 0.91),
            n / SR,
        ],
        [
            0,
            0.39,
            0.62,
            0.38,
            0.714,
            0.64,
            0.81,
            1.0,
            0.79,
            0.84,
            0.038,
            0.48,
            0.36,
            0,
            0,
        ],
    )
    m = stereo(level(tonal * throb, -29.0) * env, 0.042 * np.sin(0.81 * t))
    for ix in range(2):
        rough = level(band(rng.normal(size=n), 124, 920), -42.3)
        m[:, ix] += rough * env
    # On either side of the cut, follow the moving rim with a soft filtered air pass.
    for j, c in enumerate(row[1:]):
        at = c["at"] / 24
        dur = {
            "filament": 1.121,
            "steel": 0.474,
            "oil": 0.43,
            "cascade": 1.497,
            "gauge": 0.652,
            "belt": 0.78,
        }.get(c["id"], 0.618)
        l = vec(dur)
        a = vec(at - 0.58 * dur)
        if a < 0 or a + l > n:
            continue
        hi = {"glass": 5900, "porcelain": 2730, "gauge": 1510, "cascade": 1282}.get(
            c["id"], 2460
        )
        u = np.linspace(0, 1, l)
        air = level(band(rng.normal(size=l), 72, hi), -33.6)
        b = 2 * np.pi * np.cumsum(129 - 93 * u**1.2) / SR
        wave = (air + 0.036 * np.sin(b) + 0.011 * np.sin(b * 2.12)) * np.sin(
            np.pi * u
        ) ** 3
        m[a : a + l] += stereo(wave, (-1) ** j * (u - 0.5) * 1.21)
    # The instant before the final drop goes quiet on purpose.
    if "cascade" in onset:
        for off, db in [(1.296, -26.0), (2.731, -22.0), (5.83, -20.6), (10.03, -21.2)]:
            a = vec(press + off)
            if a >= n:
                continue
            l = min(n - a, vec(1.41))
            x = np.arange(l) / SR
            w = (
                np.sin(2 * np.pi * (32 * x + 6.41 * (1 - np.exp(-10.4 * x))))
                * np.exp(-3.91 * x)
                * (1 - np.exp(-56 * x))
            )
            m[a : a + l] += stereo(w * gain(db), 0)
    shoulder(m, vec(0.025))
    shoulder(m, vec(0.527), True)
    return m


def reflection(src, rng):
    out = np.zeros_like(src)
    x = np.arange(vec(1.146)) / SR
    for ch, sec in enumerate([0.041, 0.055]):
        ir = band(rng.normal(size=len(x)), 123, 4270) * np.exp(-5.018 * x)
        ir[: vec(0.061)] = 0
        ir /= np.linalg.norm(ir)
        for offset, g in [
            (sec, 0.891),
            (0.117 - sec * 0.341, 0.48),
            (0.157 + sec, 0.279),
        ]:
            ir[vec(offset)] += g
        out[:, ch] = fftconvolve(
            0.62 * src[:, ch] + 0.38 * src[:, 1 - ch], ir, mode="full"
        )[: len(src)]
    shoulder(out, vec(0.533), True)
    return out * 0.063


def stats(x):
    p = subprocess.run(
        [
            FF,
            "-v",
            "info",
            "-nostdin",
            "-f",
            "f32le",
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-i",
            "pipe:0",
            "-af",
            "loudnorm=print_format=json",
            "-f",
            "null",
            "-",
        ],
        input=np.asarray(x, "<f4").tobytes(),
        stderr=subprocess.PIPE,
        check=True,
    )
    r = p.stderr.decode("utf8", "replace")
    a = json.loads(r[r.rfind("{") : r.rfind("}") + 1])
    return float(a["input_i"]), float(a["input_tp"])


def save(file, x):
    subprocess.run(
        [
            FF,
            "-v",
            "error",
            "-n",
            "-nostdin",
            "-f",
            "f32le",
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-i",
            "pipe:0",
            "-c:a",
            "pcm_s24le",
            str(file),
        ],
        input=np.asarray(x, "<f4").tobytes(),
        check=True,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cut", type=Path, default=CUT)
    p.add_argument("--media", type=Path, default=MEDIA)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    out = args.out
    cfg = read_cut(args.cut)
    out.mkdir(exist_ok=True, parents=True)
    target = out / "Under Load.wav"
    if any((out / (stem + ".wav")).exists() for stem in [*cfg["mix_db"], "Under Load"]):
        raise FileExistsError("Use a new output directory.")
    n = cfg["frames"] * SPF
    rng = np.random.default_rng(cfg["seed"])
    local = editor_audio(cfg, args.media)
    movement = mechanical(cfg, n, rng)
    room = reflection(local, rng)
    stems = {"Location": local, "Flywheel": movement, "Rooms": room}
    for k, x in stems.items():
        x *= gain(cfg["mix_db"][k])
    # Stereo-linked, transparent attenuation of occasional coinciding transients.
    combined = sum(stems.values())
    peak = maximum_filter1d(abs(combined).max(axis=1), vec(0.022))
    duck = np.maximum(0, np.log(np.maximum(1.0e-8, peak) / 0.664))
    for length in [0.005, 0.006, 0.008]:
        duck = uniform_filter1d(duck, vec(length))
    shape = np.exp(-duck)
    dry = combined * shape[:, None]
    loud, high = stats(dry)
    offset = min(-14.0 - loud, -1.64 - high)
    envelope = shape[:, None] * gain(offset)
    premaster = np.zeros((n, 2), "f")
    for k, x in stems.items():
        x *= envelope
        if np.max(abs(x)) > 1:
            raise ValueError("A stem clips. Lower the input gain.")
        premaster += x
        save(out / (k + ".wav"), x)
    save(target, premaster)
    peaks = {}
    for c in cfg["clips"]:
        a = c["at"] * SPF
        b = a + c["frames"] * SPF
        part = premaster[a:b]
        peaks[c["id"]] = [
            round(20 * np.log10(rms(part)), 2),
            round(float(np.max(abs(part))), 5),
        ]
    summary = {
        "rate_hz": SR,
        "samples_per_channel": n,
        "channels": 2,
        "integrated_lufs": round(loud + offset, 2),
        "true_peak_dbtp": round(high + offset, 2),
        "chapter_rms_db_and_peak": peaks,
    }
    (out / "levels.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf8"
    )
    print(summary)


if __name__ == "__main__":
    main()
