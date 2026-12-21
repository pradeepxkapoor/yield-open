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
    "--scene-settings", type=Path, help="Use the supplied scene preset for cues"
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
        "Oil Line.wav",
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
import runpy

timing = runpy.run_path(str(root.parent / "scene" / "timing.py"))
events_at = {name: (f - 1) / 24 for f, name in timing["CUES"]}
if sr != 48000 or n != 336000:
    raise ValueError("The sound preset length must match the picture at 48 kHz.")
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


t = np.arange(n) / sr
sec = lambda f: (f - 1) / 24.0
# The same air and bearings now seen through a copper pipe.
release = events_at["Seal lifts"]
begin = sec(34)
unhook = sec(107)
phase = (
    2
    * np.pi
    * np.cumsum(49.0 + np.cos(t * 1.78) * 0.82 - 14 * np.clip(t / 6.0, 0, 1))
    / sr
)
bed = (
    (np.sin(phase) + 0.252 * np.sin(phase * 2.016) + 0.083 * np.sin(phase * 6))
    * (1.0 - 0.31 * np.cos(phase * 0.064))
    * np.exp(-0.19 * t)
)
add("Mill", 0, bed, -18.3, -0.161, "mill rumble")
add(
    "Mill",
    0,
    filt(rng.normal(size=n), 94, 542) * np.exp(-t * 0.38),
    -23.6,
    0.329,
    "mill air",
)
for i in range(10):
    hit(
        "Mill",
        0.042 + i * 0.549,
        "Metal_heavy_002",
        -24 - i * 1.2,
        0.43,
        -0.51,
        40,
        492,
        dur=0.245,
    )
air("Fitting", 0, 1.48, 150, 5110, -17, 0.098, 0.836)
# Small polished touches of metal before the broad sound of unseating.
for i in range(9):
    a = 0.054 + i * 0.19 - i**2 * 0.0077
    hit(
        "Fitting",
        a,
        "Metal_light_00" + str(i % 2 + 1),
        -22.4 + i * 0.972,
        1.73 - i * 0.109,
        -0.092 - i * 0.03,
        384,
        9600,
        dur=0.104,
    )
hit(
    "Fitting",
    0.917,
    "1043",
    -12.4,
    0.74,
    -0.14,
    104,
    4808,
    dur=0.667,
    fade=0.071,
    tail=0.121,
)
hit("Fitting", release, "Metal_heavy_003", -6, 0.79, -0.289, 58)
impact("Mill", release, 129, 36, 0.389, -5)
for tone, am, r in [
    (355, -17, 0.28),
    (733, -18, 0.21),
    (1344, -20, 0.185),
    (2574, -22, 0.114),
]:
    impact("Fitting", release, tone * 1.048, tone, r, am, -0.227)
hit("Fitting", begin + 0.141, "Metal_light_002", -12, 1.31, -0.465)
hit("Fitting", sec(59), "Metal_light_001", -19, 1.69, -0.65)
# Pressure pulses, low-passed at the point of release and spread in stereo.
air("Oil", begin - 0.19, 0.351, 2480, 12532, -10, -0.167, 0.59)
air("Oil", begin - 0.012, 0.911, 78, 1150, -9, -0.041, 0.263)
noise = rng.normal(size=n)
flutter = (0.82 + 0.12 * np.sin(48 * t) + 0.092 * np.cos(132 * t)) ** 1.26
for j, (a, b, vol) in enumerate(
    [(86, 446, -14.58), (500, 1661, -17.51), (2152, 7499, -19.3), (6111, 14420, -23.71)]
):
    du = np.maximum(0, t - begin)
    gate = (
        np.minimum(1, du * 17)
        * np.exp(-du * (0.73 + j * 0.076))
        * (0.865 + 0.14 * np.sin(16 * du))
    )
    y = filt(np.roll(noise, 18 * j), a, b)
    add(
        "Oil",
        0,
        y * gate * flutter,
        vol,
        -0.38 + 0.63 * np.tanh(du * 0.8),
        "turbulent flow",
    )


# A pulse of filtered noise and a descending, damped mode give the small beads a wet attack.
def bead(a, f, r, g, side):
    x = np.arange(samples(5 * r)) / sr
    p = (
        2
        * np.pi
        * np.cumsum(
            f * (1.0 + 0.55 * np.exp(-x / (r * 0.32)) + 0.074 * np.sin(x * 117))
        )
        / sr
    )
    y = (np.sin(p) + 0.341 * np.sin(p * 1.98) + 0.081 * np.sin(p * 3.71)) * np.exp(
        -x / r
    )
    y += (
        0.526
        * filt(rng.normal(size=len(x)), f * 0.42, min(16700, f * 6.5))
        * np.exp(-x / (r * 0.235))
    )
    add("Drops", a, fades(y, 0.00075, 0.006), g, side, "droplet")


for j in range(int(scene_conf["spray_count"] * 0.615)):
    u = U(0, 1) ** 2.22
    a = begin + 0.041 + u * 4.18
    bead(
        a,
        U(523, 3964),
        U(0.0032, 0.022),
        U(-34.0, -22.0) - 3 * u,
        U(-0.65, 0.48) + 0.39 * u,
    )
for j in range(19):
    u = U(0, 1)
    bead(
        begin + 0.17 + u * 3.4,
        U(205, 792),
        U(0.017, 0.046),
        U(-22, -17.9),
        U(-0.8, 0.83),
    )
air("Oil", unhook - 1.266, 1.66, 55, 443, -14, 0.44, 0.689)
bead(unhook, 298, 0.133, -10.1, 0.45)
bead(unhook + 0.106, 663, 0.046, -18, 0.42)
bead(unhook + 0.257, 830, 0.026, -21, 0.32)
impact("Oil", unhook + 0.04, 83.0, 41.1, 0.499, -11.0, 0.183)
# As the camera moves into the drop, the drive train becomes audible again.
air("Mill", 5.61, 1.62, 44, 240, -14.0, 0.04, 0.78)
for i in range(3):
    impact("Mill", 6.142 + i * 0.151, 72 + 29 * i, 40.0, 0.438, -15.3 - i * 2, 0.09)
hit(
    "Mill",
    6.471,
    "1773",
    -21.0,
    0.42,
    -0.28,
    114,
    833,
    dur=0.508,
    fade=0.105,
    tail=0.132,
)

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
# Treat the dry layers as an editable premaster. On the reference mix only,
# smooth the gain around tall transients with a linked stereo look-ahead.
from scipy.ndimage import maximum_filter1d, uniform_filter1d

master = mix * scale
peak = maximum_filter1d(abs(master).max(axis=1), samples(0.049))
limiting = np.maximum(0.0, np.log(np.maximum(1e-9, peak) / 0.147)) * 0.89
for sec in [0.013, 0.013, 0.008]:
    limiting = uniform_filter1d(limiting, samples(sec))
master *= np.exp(-limiting[:, None])
hot = signal.resample_poly(master, 4, 1, axis=0)
master = signal.resample_poly(0.144 * np.tanh(hot / 0.144), 1, 4, axis=0)
probe = subprocess.run(
    [
        ff,
        "-v",
        "info",
        "-f",
        "f32le",
        "-ar",
        str(sr),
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
    input=master.astype("<f4").tobytes(),
    stderr=subprocess.PIPE,
    check=True,
)
report = probe.stderr.decode("utf8", "replace")
metrics = json.loads(report[report.rfind("{") : report.rfind("}") + 1])
boost = min(
    float(cfg["target_lufs"]) - float(metrics["input_i"]),
    float(cfg["peak_dbtp"]) - float(metrics["input_tp"]),
)
print("Master gain", round(boost, 2), "dB")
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
        f"volume={boost:.5f}dB",
        "-ar",
        str(sr),
        "-c:a",
        "pcm_s24le",
        str(out / "Oil Line.wav"),
    ],
    input=master.astype("<f4").tobytes(),
    check=True,
)
print(
    f"{len(events)} events in {len(final)} stereo stems. Mix and cue list saved in {out}."
)
