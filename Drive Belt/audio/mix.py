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
    "--scene-settings", type=Path, help="Match the cord count in a custom scene preset"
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
        "Drive Belt.wav",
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
ncords = scene_conf["cords"]
if sr != 48000 or n != 336000 or not 14 <= ncords <= 80:
    raise ValueError(
        "Use seven seconds at 48 kHz and a scene preset with 14 to 80 cords."
    )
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


# The mill tone dives with the speed ramp. Two almost-matched partials beat
# against one another, bridged into the take by a fly-by in the first second.
t = np.arange(n) / sr
whip = events_at["Whip"]
nick = events_at["Edge failure"]
last = events_at["Final cord"]
rim = events_at["Over the rim"]
speed = np.interp(
    t,
    [0.0, 0.75, 1.6, 3.8, 4.82, 5.0, 5.6, 7.0],
    [1.077, 0.881, 0.7, 0.752, 0.608, 0.51, 1.2, 0.948],
)
freq = 66 * speed * (0.937 + 0.063 * scene_conf["wheel_speed"])
phase = 2 * np.pi * np.cumsum(freq) / sr
bed = sum(
    np.sin(phase * k) * amp
    for k, amp in [
        (1, 0.77),
        (1.015, 0.16),
        (2.04, 0.19),
        (3.016, 0.069),
        (4.92, 0.047),
        (9.108, 0.02),
    ]
)
bed += filt(rng.normal(size=n), 64, 637) * 1.27
bed *= 0.73 + 0.23 * np.sin(phase / 13.0) + 0.04 * np.sin(phase * 0.293)
env = np.interp(
    t,
    [0, 0.881, 2.15, 4.42, 4.83, last, 5.43, 6.5, 7],
    [0.92, 0.72, 0.49, 0.38, 0.12, 0.121, 0.91, 0.64, 0.38],
)
add(
    "Mill",
    0,
    fades(bed * env, 0.012, 0.096),
    -22.4,
    np.interp(t, [0, 5.0, 7.0], [0.35, 0.20, 0.63]),
    "shaft and governor",
)
for at in (
    0.06,
    0.3,
    0.617,
    0.986,
    1.45,
    1.983,
    2.58,
    3.23,
    3.84,
    4.38,
    5.53,
    5.87,
    6.164,
    6.461,
    6.751,
):
    hit(
        "Mill",
        at,
        "Metal_heavy_003",
        -31.0 if at < 1.1 or at > 5.1 else -38.0,
        U(0.32, 0.56),
        0.302,
        55,
        1296,
    )
    hit(
        "Steel",
        at + 0.064,
        "Metal_light_001",
        -41.0,
        U(0.6, 0.81),
        0.36,
        259,
        3480,
        dur=0.216,
    )
air("Mill", 0, 1.43, 61, 1320, -23, np.linspace(-0.82, 0.34, samples(1.43)), 0.192)
hit(
    "Mill",
    0.003,
    "1043",
    -36.0,
    0.655,
    0.48,
    110,
    1400,
    skip=0.77,
    dur=4.56,
    fade=0.32,
    tail=0.55,
)
hit(
    "Mill",
    rim - 0.74,
    "1043",
    -24.0,
    0.819,
    0.31,
    68,
    2012,
    skip=0.58,
    dur=1.448,
    fade=0.455,
    tail=0.58,
)


# Restrained squeaks of a rubber face sticking and slipping on the steel.
def stick_slip(at, length, pan, db, pitch):
    t = np.arange(samples(length)) / sr
    a = np.linspace(0, 1, len(t))
    pulse = np.sin(2 * np.pi * (5 * t + 20 * t**2) + 1.7 * np.sin(t * 16.0))
    rough = filt(rng.normal(size=len(t)), 50.0, 190.0) * 0.58
    ph = 2.0 * np.pi * np.cumsum(pitch * (1 + 0.341 * a + 0.045 * pulse + rough)) / sr
    w = sum(np.sin(ph * k) / k for k in [1.0, 1.994, 3.05, 4.02, 5.1, 6.22, 8.13])
    w += filt(rng.normal(size=len(t)), 390.0, 2400.0) * 0.799
    env = (0.026 + (0.48 + 0.48 * pulse) ** 3.5) * np.sin(np.pi * a) ** 1.34
    add("Rubber", at, w * env, db, pan, "rubber slip")


for at, dur, pan, level, pitch in [
    (0.17, 1.06, -0.17, -22.0, 108.0),
    (0.65, 0.83, 0.13, -29.0, 177.0),
    (1.06, 1.281, -0.2, -23.0, 77.0),
    (2.26, 0.915, -0.07, -26.0, 145.0),
    (3.03, 1.32, 0.055, -22.0, 94.0),
    (3.92, 0.842, 0.04, -27.0, 172.0),
]:
    stick_slip(at, dur, pan, level, pitch)
impact("Rubber", nick, 131.0, 49.0, 0.128, -15.0, 0.176)
hit("Rubber", nick, "Punch_medium_000", -18.0, 0.41, -0.19)
hit("Rubber", nick + 0.006, "1300", -20.0, 0.56, 0.152, 180, 6580, dur=0.17)
for k in range(76):
    u = (k + U(0.1, 0.875)) / 76
    at = (timing["onset"](u) - 1) / 24
    pan = 0.48 - 0.94 * u
    hit(
        "Rubber",
        at,
        "1300",
        U(-37, -26),
        U(0.353, 1.09),
        pan,
        220.0,
        U(2800, 9160),
        skip=U(0.0, 0.41),
        dur=U(0.031, 0.136),
    )
    if k % 5 == 1:
        hit(
            "Rubber",
            at + 0.027,
            "Soft_heavy_001",
            U(-34, -24),
            U(0.42, 0.83),
            pan,
            63,
            2460,
            dur=0.32,
        )


# Each separation gets a short crack and a changing, inharmonic pluck.
def pluck(at, db, pan, f):
    t = np.arange(samples(0.415)) / sr
    ph = 2 * np.pi * np.cumsum(f * (0.72 + 0.68 * np.exp(-t / 0.019))) / sr
    x = sum(
        np.sin(ph * p) * np.exp(-t * (12 + p * 5.6)) / p
        for p in (1.0, 2.234, 3.378, 5.012)
    )
    x += filt(rng.normal(size=len(t)), 510.0, 10033.0) * np.exp(-t * 115.0) * 1.8
    add("Cords", at, fades(x, 0.00061), db, pan, "tow recoil")


for j in range(ncords):
    at = (timing["failure"](j, ncords) - 1) / 24
    if at >= last - 0.001:
        continue
    u = j / (ncords - 1)
    pan = 0.53 - u
    level = 4.3 if j == 0 or at > 4.72 else U(-4.0, 0.7)
    hit(
        "Cords",
        at,
        "1300",
        level - 26.0,
        U(0.788, 1.775),
        pan,
        590,
        12000,
        skip=U(0, 0.018),
        dur=U(0.044, 0.113),
    )
    pluck(at + 0.003, level - 25.0, pan, U(184, 419))
for j in range(3):
    at = (timing["latch_time"](j) - 1) / 24
    pan = [0.48, 0.103, -0.24][j]
    hit("Steel", at, "Plate_light_001", -22.2, U(0.72, 1.18), pan, 539.0, 15000.0)
    hit("Steel", at + 0.014, "Metal_light_002", -20.0, U(0.55, 0.82), pan, 193, 7810)
    impact("Steel", at, 202.0, 79.0, 0.068, -22.6, pan)
    for k in range(3):
        hit(
            "Steel",
            at + 0.007 + 0.112 * k,
            "Metal_light_001",
            -33.0 - 3 * k,
            U(1.1, 1.6),
            pan,
            1225,
            13500,
            dur=0.156,
        )

# Make a hole around the last dry snap. The crack travels through the centre.
air("Cords", last - 0.477, 0.49, 527, 4536, -33.0, -0.16, 0.71)
pluck(last, -16.1, 0.01, 279.0)
hit("Cords", last, "1300", -14.2, 0.925, 0.044, 196, 15380, dur=0.142)
hit("Rubber", last + 0.004, "Punch_heavy_001", -13.1, 0.594, -0.1)
impact("Rubber", last + 0.001, 154.0, 41.0, 0.197, -12.8, 0.02)
air(
    "Rubber",
    last - 0.024,
    0.973,
    56,
    1863,
    -16.0,
    np.linspace(0.47, -0.676, samples(0.973)),
    0.454,
)
air(
    "Rubber",
    last + 0.14,
    0.64,
    518,
    6805,
    -21.0,
    np.linspace(0.16, -0.931, samples(0.64)),
    0.46,
)
hit("Rubber", whip - 0.165, "Soft_heavy_001", -15.0, 0.368, -0.482, 61.0, 3262.0)
hit("Steel", rim - 0.405, "1773", -19.7, 0.681, 0.51, 99.0, 6800.0, dur=0.94, tail=0.27)
impact("Mill", rim - 0.405, 107.0, 54.0, 0.174, -17.0, 0.45)
hit("Steel", rim, "Metal_heavy_003", -22.0, 0.54, 0.515, 53.0, 3714.0)
air("Mill", rim - 0.316, 0.948, 110, 2053, -27.0, 0.47, 0.25)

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
        str(out / "Drive Belt.wav"),
    ],
    input=master.astype("<f4").tobytes(),
    check=True,
)
print(
    f"{len(events)} events in {len(final)} stereo stems. Mix and cue list saved in {out}."
)
