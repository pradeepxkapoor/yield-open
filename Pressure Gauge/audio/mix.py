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
        "Pressure Gauge.wav",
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
if sr != 48000 or n != 360000:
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
# The bearings carry through the dial cut. The pumping rhythm becomes a whine.
stop, split, pin = [events_at[k] for k in ("Stop pin", "Glass lets go", "Pinion flies")]


def bell(at, freq, release, g, side):
    for r, m, d in [(1, 0, 1), (2.058, -6, 0.82), (3.57, -9, 0.44), (5.997, -15, 0.25)]:
        impact("Movement", at, freq * r * 1.011, freq * r, release * d, g + m, side)


speed = (
    1 + np.clip(t / stop, 0, 1) ** 2 * 0.36 - 0.51 * np.clip((t - stop) / 1.02, 0, 1)
)
phase = 2 * np.pi * np.cumsum(47.7 * speed) / sr
base = (
    np.sin(phase) + 0.359 * np.sin(phase * 2.006) + 0.125 * np.sin(phase * 4.014)
) * (0.82 - 0.15 * np.cos(phase * 0.068))
add("Mill", 0, base, -21.7, -0.12, "revolving shaft")
add(
    "Mill",
    0,
    filt(rng.normal(size=n), 69, 680) * (0.72 + 0.25 * np.sin(phase * 0.059)),
    -26,
    0.11,
    "room air",
)
air("Mill", 0, 0.46, 63, 1300, -14, -0.1, 0.17)
for i in range(14):
    hit(
        "Mill",
        0.08 + i * 0.532,
        "Metal_heavy_002",
        -27.5,
        0.36 + 0.015 * i,
        -0.64,
        42,
        284,
        dur=0.24,
    )
# Run a thin bright squeal up to the pin. Each marked interval is a new tick.
v = t[t < stop]
peak = v / stop
add(
    "Movement",
    0,
    (np.sin(2 * np.pi * np.cumsum(256 + pow(peak, 2) * 685 + 14 * np.sin(31 * v)) / sr))
    * (0.07 + peak**3),
    -22,
    0.24,
    "needle winding",
)
air("Spring", 0.031, stop, 645, 6950, -18, 0.51, 0.96)
for i, f in enumerate(
    [2, 7, 13, 20, 24, 26, 33, 41, 47, 51, 54, 57, 60, 63, 65, 67, 69]
):
    a = sec(f)
    hit(
        "Movement",
        a,
        "Metal_light_00" + str(i % 2 + 1),
        -19.8 + i * 0.22,
        0.8 + i * 0.023,
        -0.35 + i * 0.046,
        300,
        12000,
        dur=0.11,
    )
    impact("Movement", a, 751 + i * 17, 538 + i * 23, 0.017, -28)
    hit("Movement", a + 0.037, "Metal_light_002", -25, 1.54, 0.21, 1500, dur=0.047)
hit("Movement", stop, "Metal_heavy_003", -5.9, 1.04, 0.3)
impact("Mill", stop, 121, 43, 0.274, -6.6)
bell(stop, 459, 0.376, -16, 0.23)
for i in range(27):
    a = stop + 0.011 + (0.498 * (i / 27) ** 0.76)
    hit(
        "Glass",
        a,
        "Glass_light_00" + str(i % 3 + 1),
        U(-23.0, -16.0),
        U(0.6, 1.52),
        0.66 - i * 0.041,
        1150,
        dur=U(0.037, 0.126),
    )
    if i % 4 == 0:
        hit("Glass", a, "1300", -20.0, 1.2, 0.35 - i * 0.029, 495, dur=0.079)
air("Glass", split - 0.309, 0.785, 155, 8800, -11, 0.23, 0.43)
hit("Glass", split, "0387", -5.6, 0.53, 0.18, 55, 11300, dur=2.27, tail=0.38)
hit("Glass", split + 0.012, "Glass_heavy_001", -8.5, 1.12, -0.21)
hit("Glass", split + 0.26, "1591", -17, 1.48, 0.36, dur=1.46)
impact("Mill", split + 0.011, 106, 29, 0.371, -5.5)
for i in range(81):
    gap = U(0.0, 1.0) ** 1.58 * 3.65
    hit(
        "Glass",
        split + 0.034 + gap,
        "Glass_light_00" + str(i % 3 + 1),
        U(-27, -14.67) - gap * 3.38,
        U(0.82, 1.96),
        U(-0.83, 0.86),
        520,
        dur=U(0.04, 0.61),
    )
hit("Movement", sec(111), "1043", -17, 0.664, -0.364, 190, 3470, dur=0.872, tail=0.24)
hit("Spring", sec(116), "1773", -15, 0.98, 0.067, 123, 3970, dur=0.69)
for i in range(9):
    hit(
        "Movement",
        sec(116) + i * 0.066,
        "Metal_light_001",
        -21 + i * 0.58,
        1.87 - 0.103 * i,
        0.13,
        247,
        dur=0.093,
    )
air("Spring", pin - 0.57, 1.17, 112, 2700, -12, -0.36, 0.56)
hit("Spring", pin - 0.029, "Metal_heavy_000", -6.8, 0.91, -0.17)
impact("Spring", pin, 128, 39, 0.29, -7.9)
bell(pin, 603, 0.325, -15, 0.21)
v = np.arange(samples(0.86)) / sr
x = np.sin(
    2 * np.pi * np.cumsum(991 - 404 * v + 61 * np.sin(58 * v) * np.exp(-3 * v)) / sr
) * np.exp(-3.5 * v)
add("Spring", pin, fades(x), -21, np.linspace(0.04, -0.67, len(x)), "spring recoil")
hit("Spring", sec(149), "1778", -11, 1.37, 0.24, 109, 9600, dur=1.09)
hit("Movement", sec(153), "Metal_light_002", -11.0, 1.183, 0.37)
for i in range(5):
    a = sec(154) + i * 0.201 - i * i * 0.014
    hit("Movement", a, "Metal_light_001", -13.0 - 2.42 * i, 1.487, 0.39, 200, dur=0.141)
air("Spring", sec(146), 1.82, 390, 6300, -17, 0.22, 0.85)
impact("Mill", sec(175), 63, 41, 0.28, -16.5)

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
        str(out / "Pressure Gauge.wav"),
    ],
    input=master.astype("<f4").tobytes(),
    check=True,
)
print(
    f"{len(events)} events in {len(final)} stereo stems. Mix and cue list saved in {out}."
)
