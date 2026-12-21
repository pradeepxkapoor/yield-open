"""Build the four stems and mix from the supplied audio. No network calls."""

import argparse, csv, json, math, os, subprocess
from pathlib import Path
from fractions import Fraction
from functools import lru_cache
import numpy as np
from scipy import signal
from scipy.io import wavfile

root = Path(__file__).resolve().parent
opts = argparse.ArgumentParser()
opts.add_argument("--settings", type=Path, default=root / "mix.json")
opts.add_argument(
    "--scene-settings", type=Path, help="Match the wire count in a custom scene preset"
)
opts.add_argument("--out", type=Path, default=root / "mix")
opts.add_argument("--replace", action="store_true")
args = opts.parse_args()
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
cfg = json.loads(args.settings.read_text("utf-8"))
if not args.replace and any(
    (out / name).exists()
    for name in [
        "events.csv",
        "First Strike.wav",
        *[name + ".wav" for name in cfg["levels_db"]],
    ]
):
    raise FileExistsError("Choose a new --out folder, or --replace to rebuild the mix.")
scene_conf = json.loads((root.parent / "scene" / "settings.json").read_text("utf-8"))
if args.scene_settings:
    scene_conf.update(json.loads(args.scene_settings.read_text("utf-8-sig")))
sr = int(cfg["sample_rate"])
n = int(sr * cfg["duration_seconds"])
ff = os.environ.get("FFMPEG", "ffmpeg")


def samples(t):
    return round(t * sr)


def gain(db):
    return 10 ** (db / 20)


rng = np.random.default_rng(cfg["seed"])
U = rng.uniform
cues = cfg["cues"]
stems = {k: np.zeros((n, 2)) for k in cfg["levels_db"]}
events = []


def filt(x, lo=25, hi=17000):
    return signal.sosfilt(
        signal.butter(
            2, [lo, min(hi, 0.46 * sr)], btype="bandpass", output="sos", fs=sr
        ),
        x,
    )


def peak_rms(x):
    block = min(len(x), samples(0.025))
    power = np.r_[0, np.cumsum(x * x)]
    return np.sqrt(max(1.0e-14, (power[block:] - power[:-block]).max() / block))


def fades(x, t=0.005, u=0.02):
    x = x.copy()
    for s, y in [(t, x), (u, x[::-1])]:
        l = min(len(y) // 2, samples(s))
        if l:
            y[:l] *= np.sin(np.linspace(0, np.pi / 2, l)) ** 2
    return x


@lru_cache(maxsize=None)
def read(name):
    src = (
        root
        / "sources"
        / (name + ".wav" if name.isdigit() else "impact" + name + ".ogg")
    )
    data = subprocess.check_output(
        [
            ff,
            "-v",
            "error",
            "-i",
            str(src),
            "-ar",
            str(sr),
            "-ac",
            "1",
            "-f",
            "f32le",
            "pipe:1",
        ]
    )
    x = np.frombuffer(data, dtype="<f4").astype("d")
    x = filt(x, 27, 18300)
    start = max(0, np.argmax(abs(x) >= 0.049 * abs(x).max()) - samples(0.002))
    return x[start:]


def add(bus, at, x, db, pan=0, desc="tone", rate=1):
    if len(x) < 10 or at >= n / sr:
        return
    i = samples(at)
    x = x[: n - i]
    x = x * gain(db) / peak_rms(x)
    if np.isscalar(pan):
        a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    else:
        a = (np.asarray(pan[: len(x)]) + 1) * np.pi / 4
    stems[bus][i : i + len(x)] += np.c_[x * np.cos(a), x * np.sin(a)]
    events.append(
        (round(at, 5), bus, desc, round(len(x) / sr, 4), round(rate, 4), round(db, 2))
    )


def hit(
    bus,
    at,
    name,
    db,
    rate=1,
    pan=0,
    lo=35,
    hi=15100,
    skip=0,
    dur=None,
    fade=0.00051,
    tail=0.023,
):
    x = read(name)[samples(skip) :]
    if dur:
        x = x[: samples(dur * rate)]
    if rate != 1:
        q = Fraction(1 / float(rate)).limit_denominator(240)
        x = signal.resample_poly(x, q.numerator, q.denominator)
    x = fades(filt(x, lo, hi), fade, tail)
    add(bus, at, x, db, pan, name, rate)


def impact(bus, at, f1, f2, decay, db, pan=0):
    t = np.arange(samples(decay * 5)) / sr
    phase = 2 * np.pi * np.cumsum(f2 + (f1 - f2) * np.exp(-t / (decay * 0.33))) / sr
    wave = (
        np.sin(phase) + 0.28 * np.sin(phase * 2.012) + 0.096 * np.sin(phase * 3.18)
    ) * np.exp(-t / decay)
    add(bus, at, fades(wave, 0.003), db, pan, "resonance")


def air(bus, at, dur, lo, hi, db, pan, center=0.6):
    t = np.linspace(0, 1, samples(dur))
    x = filt(rng.normal(size=len(t)), lo, hi)
    env = np.where(t < center, t / center, (1 - t) / (1 - center))
    add(bus, at, x * env**1.8, db, pan, "air")


def glide(at, db, pan, f):
    # Damped, slightly inharmonic drawn wire.
    t = np.arange(samples(0.39)) / sr
    phase = 2 * np.pi * np.cumsum(f * (1 + 0.59 * np.exp(-t / 0.022))) / sr
    x = sum(
        np.sin(p * phase) * np.exp(-t * (9 + p * 4)) / p for p in (1, 2.03, 3.16, 4.24)
    )
    add("Sling", at, fades(x, 0.0007), db, pan, "twang")


# A moving, slightly irregular wheel with two rows of overtones.
t = np.arange(n) / sr
speed = np.interp(
    t,
    [0, 0.75, 1.9, 3.63, 5.5, 7.39, 7.5, 9.5],
    [1, 0.941, 0.62, 0.53, 0.82, 0.952, 0.68, 0.49],
)
phase = 2 * np.pi * np.cumsum(68 * speed) / sr
env = np.interp(
    t,
    [0, 1.37, 1.97, 2.22, 3.6, 5.22, 6.96, 7.525, 8.46, 9.5],
    [0.99, 0.71, 0.114, 0.16, 0.23, 0.62, 1, 0.21, 0.16, 0.09],
)
x = sum(
    np.sin(p * phase) * a
    for p, a in [(1, 0.77), (1.013, 0.19), (2.01, 0.161), (3.13, 0.073), (5.01, 0.039)]
)
x += filt(rng.normal(size=n), 90, 850) * 0.82
x *= env * (0.787 + 0.21 * np.sin(phase / 17))
add(
    "Mill",
    0,
    fades(x, 0.007, 0.134),
    -26,
    np.interp(t, [0, 3, 7], [0.54, 0.26, -0.03]),
    "mill bed",
)
for j in range(18):
    at = 0.09 + j * 0.378 + U(-0.007, 0.007)
    hit(
        "Mill",
        at,
        "Metal_heavy_003",
        -35 if 1.45 < at < 4.42 else -29,
        U(0.29, 0.43),
        0.37,
        80,
        1740,
    )
    hit("Mill", at + 0.117, "Metal_light_001", -38, U(0.59, 0.72), 0.56, 93, 2970)
air("Mill", 0, 1.68, 52, 834, -18.6, np.linspace(-0.88, 0.06, samples(1.68)), 0.301)
air("Mill", 0.128, 1.53, 480, 6130, -28, -0.29, 0.25)
hit("Mill", 0.04, "1043", -28, 0.48, 0.29, 95, 2100, 0.98, 1.33, 0.142, 0.56)
air("Mill", 1.11, 1.0, 71, 427, -24.4, -0.26, 0.797)

# The attack is crisp even as the drawn-out splitting sound slows.
g = cues["glass"]
release = cues["release"]
hit("Glass", g, "Glass_heavy_001", -14, 0.854, -0.32)
hit("Glass", g + 0.003, "1591", -20, 0.57, -0.26, 250, 13700)
impact("Glass", g + 0.007, 144, 44, 0.291, -17, -0.15)
for i in range(29):
    tt = g + 0.029 + U(0.001, 0.806)
    hit(
        "Glass",
        tt,
        "1300",
        U(-37, -28),
        U(0.53, 1.71),
        U(-0.58, 0.06),
        750,
        12200,
        0,
        0.09,
    )
    if i % 4 == 0:
        hit("Glass", tt + 0.01, "Glass_light_002", -33, U(0.44, 1.18), U(-0.65, 0.27))
hit("Glass", release, "0387", -18.5, 0.42, -0.18, 136, 11455)
hit("Glass", release + 0.069, "1591", -23, 0.24, 0.037)
for i in range(73):
    tt = release + 0.015 + U(0, 1) ** 1.43 * 4.39
    hit(
        "Glass",
        tt,
        "Glass_light_00" + str(1 + i % 3),
        U(-40, -29),
        U(0.34, 1.4),
        U(-0.84, 0.51),
        350,
        14600,
    )

b = cues["brake"]
drop = cues["wheel"]
catch = cues["catch"]
impact("Iron", b + 0.01, 131, 38, 0.529, -12, -0.11)
hit("Iron", b, "Metal_heavy_000", -14, 0.58, -0.14)
hit("Iron", b + 0.016, "Soft_heavy_001", -15, 0.536, -0.13)
hit("Iron", b + 0.036, "1778", -17, 0.483, -0.117, 46, 7722)
hit("Iron", b + 0.047, "Bell_heavy_001", -23, 0.428, 0.02, 112, 6170)
air("Iron", b + 0.032, 1.88, 190, 5790, -27, 0.05, 0.29)
for i, dt in enumerate([0.18, 0.327, 0.442, 0.53]):
    hit("Iron", b + dt, "Metal_light_002", -26 + U(-2, 1), U(0.53, 0.92), U(-0.3, 0.12))
hit("Iron", drop - 0.39, "1043", -22, 0.56, 0.05, 80, 4844, 4.87, 2.27, 0.12, 0.27)
hit("Iron", drop, "1773", -20, 0.395, 0.19, 55, 7811)
hit("Iron", drop + 0.466, "Metal_heavy_002", -21, 0.56, 0.29)
air("Iron", drop + 0.195, 2.66, 55, 654, -17.9, 0.18, 0.885)
hit("Iron", drop + 1.0, "1043", -24, 0.44, 0.39, 65, 2840, 7.61, 1.6, 0.25, 0.18)
for j in range(9):
    at = drop + 1.077 + j * 0.124 + U(-0.042, 0.035)
    hit("Iron", at, "Metal_light_001", U(-37, -28), U(0.37, 0.97), U(-0.83, 0.45))

# A heavy catch, then exposed twisting steel and each of the 14 loose filaments.
impact("Sling", catch, 103, 36, 0.367, -13, 0.05)
hit("Sling", catch, "1773", -16, 0.68, 0.176)
hit("Sling", catch + 0.002, "Metal_heavy_002", -13.7, 0.754, 0.06)
hit("Sling", catch + 0.043, "Bell_heavy_001", -21.4, 0.747, 0.103)
hit("Sling", catch + 0.067, "1043", -27, 0.87, 0.026, 500, 6083, 2.66, 1.64, 0.17, 0.17)
for j in range(min(14, int(scene_conf["wire_breaks"]))):
    at = cues["strands"] + 0.121 * j + 0.063 * math.sin(2.74 * j)
    pan = U(-0.26, 0.18)
    accent = 4 if j in (0, 7, 13) else 0
    hit("Sling", at, "Metal_light_002", -27 + accent, U(0.9, 1.46), pan, 580, 13000)
    hit("Sling", at, "1300", -29 + accent, U(1.03, 1.68), pan, 790, 13750, 0, 0.098)
    glide(at + 0.002, -27 + accent, pan, U(349, 830))

# One impulse response across all stems keeps their space and timing consistent.
length = samples(cfg["room_seconds"])
tt = np.arange(length) / sr
ir = []
for side in (-1, 1):
    a = filt(rng.normal(size=length), 100, 5700) * np.exp(-tt * 3.35)
    a[: samples(0.034)] = 0
    a /= np.linalg.norm(a)
    for d, v in [(54, 0.63), (86, 0.36), (168, 0.32), (209, 0.151)]:
        a[samples((d + side * 2) / 1000)] += v
    ir.append(a)
final = {}
for name, track in stems.items():
    wet = np.column_stack([signal.fftconvolve(track.mean(axis=1), a)[:n] for a in ir])
    result = (track + cfg["room_gain"] * wet) * gain(cfg["levels_db"][name])
    result[: samples(0.006)] *= np.linspace(0, 1, samples(0.006))[:, None]
    result[-samples(0.064) :] *= np.linspace(1, 0, samples(0.064))[:, None]
    final[name] = result
mix = sum(final.values())
scale = 0.838 / max(1.0e-10, max(abs(x).max() for x in [mix, *final.values()]))
for name, track in final.items():
    wavfile.write(
        out / (name + ".wav"),
        sr,
        np.round(np.clip(track * scale, -1, 1) * 32766).astype("<i2"),
    )
with (out / "events.csv").open("w", encoding="utf-8", newline="") as file:
    w = csv.writer(file)
    w.writerow(
        [
            "seconds",
            "stem",
            "source_or_synthesis",
            "duration_seconds",
            "rate",
            "peak_rms_db",
        ]
    )
    w.writerows(sorted(events))
subprocess.run(
    [
        ff,
        "-v",
        "error",
        "-y",
        "-f",
        "f32le",
        "-ar",
        str(sr),
        "-ac",
        "2",
        "-i",
        "pipe:0",
        "-af",
        f"loudnorm=I={cfg['target_lufs']}:TP={cfg['peak_dbtp']}:LRA=15",
        "-ar",
        str(sr),
        "-c:a",
        "pcm_s24le",
        str(out / "First Strike.wav"),
    ],
    input=(mix * scale).astype("<f4").tobytes(),
    check=True,
)
print(
    f"{len(events)} events in {len(final)} stereo stems. Mix and cue list saved in {out}."
)
