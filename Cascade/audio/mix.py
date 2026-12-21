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
        "Cascade.wav",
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
if sr != 48000 or n != 624000:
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
# Flights and impacts share the time curve the camera sees.
sim = np.load(root.parent / "scene" / "rigid.npz", allow_pickle=False)
impulses, clock = sim["impulses"], sim["times"]
assert len(clock) == n // 2000
to_screen = lambda seconds: np.interp(seconds, clock, np.arange(len(clock)) / 24.0)
# The slow vibration of the engine, two beating partials and a thin rub at the rim.
spin = np.interp(
    t,
    [0, 0.53, 0.87, 1.27, 1.82, 2.45, 2.76, 3.25, 4.19, 5.69, 6.21, 8.0, 10.9, 13.0],
    [74, 83, 75, 88, 78, 56, 66, 70, 75, 51, 47, 42, 37, 36],
)
phi = np.pi * 2 * np.cumsum(spin) / sr
drive = sum(
    a * np.sin(phi * b)
    for a, b in [
        (1.0, 1.0),
        (0.13, 0.9843),
        (0.317, 2.025),
        (0.135, 4.019),
        (0.054, 7.1),
    ]
)
drive += filt(rng.normal(size=n), 43, 692) * 1.71
drive *= np.interp(
    t,
    [0, 1.2, 2.3, 2.571, 2.772, 3.86, 5.811, 6.549, 9.116, 10.571, 12.4, 13],
    [0.68, 0.93, 0.124, 0.014, 0.677, 0.922, 1, 0.583, 0.618, 0.29, 0.06, 0.0],
)
add("Mill", 0, drive, -17, -0.06, "rotating bearing")
for j in (-1, 1):
    air("Mill", 0, 2.41, 60, 2300, -18, 0.66 * j, 0.317 + 0.06 * j)
    air("Mill", 1.26, 1.443, 46, 532, -14, 0.71 * j, 0.689)
    air("Mill", 2.681, 6.73, 34, 491, -17.8, 0.52 * j, 0.32)
    air("Mill", 7.71, 5.27, 101, 1564, -23, 0.66 * j, 0.383)
    air("Mill", 8.171, 3.881, 1097, 5721, -31, 0.75 * j, 0.218)
# Unravelling strands are harmonic, then stop abruptly as both ropes lose tension.
for f, pan, dyn in [(17, -0.24, -7.0), (32, 0.25, -5.0)]:
    onset = sec(f)
    for j in range(11):
        at = onset + U(-0.091, 0.031)
        x = np.arange(samples(0.354)) / sr
        freq = U(300, 1090)
        twang = sum(
            np.sin(2 * np.pi * (freq * x * harm + U(26, 89) * (1 - np.exp(-5 * x))))
            * weight
            for harm, weight in [(1.0, 0.83), (2.014, 0.32), (3.039, 0.186)]
        )
        add(
            "Iron",
            at,
            fades(twang * np.exp(-x * U(11, 27)), 0.001),
            -24 + U(-4, 2),
            pan + U(-0.17, 0.17),
            "drawn wire",
        )
    hit("Iron", onset - 0.027, "Metal_light_002", dyn, 0.693, pan, lo=202, dur=0.496)
    hit("Iron", onset, "1778", dyn + 1, 0.71, pan, lo=110, dur=0.84)
    impact("Iron", onset + 0.018, 271, 61, 0.219, dyn, pan)
    hit("Iron", onset + 0.046, "1300", dyn - 2, 1.71, pan, dur=0.213)
# Give the principal events space. Steel, glass and timber are recorded independently.
for f, clip, freq, low, gain_db, pan in [
    (66, "Metal_heavy_003", 0.476, 39, -5, 0.18),
    (74, "1773", 0.553, 42, -6, 0.39),
    (82, "Metal_heavy_000", 0.599, 43, -5, -0.182),
    (99, "0387", 0.75, 52, -10, 0.262),
    (109, "1300", 0.637, 58, -8, -0.076),
    (123, "1591", 0.707, 64, -13, -0.53),
    (140, "Metal_heavy_002", 0.411, 34, -3.5, -0.06),
    (152, "1300", 0.389, 43, -7, 0.11),
    (167, "1773", 0.927, 42, -11, 0.46),
    (180, "1778", 0.497, 53, -8.0, 0.587),
    (198, "Metal_heavy_003", 0.426, 43, -9, -0.43),
    (215, "0387", 0.537, 63, -14, 0.56),
    (239, "Metal_heavy_000", 0.59, 39, -5, -0.1),
    (243, "1773", 0.4, 36, -3, 0.278),
    (254, "1300", 0.744, 42, -10, -0.285),
    (279, "Metal_light_002", 0.91, 72, -17, -0.41),
]:
    at = sec(f)
    hit("Impact", at, clip, gain_db, freq, pan, lo=low, dur=U(0.67, 1.321))
    impact(
        "Impact",
        at,
        111 if f in (140, 243) else 156,
        low,
        0.56 if f == 243 else 0.32,
        gain_db - 1,
        pan,
    )
    air("Impact", at - 0.057, 0.664, 51, 949, gain_db - 6, pan, 0.16)
# Fine abrasive material follows the moving scrape and bursts of sparks.
for f, rate, dur, pan in [
    (68, 0.47, 1.353, 0.31),
    (81, 0.52, 0.927, -0.39),
    (100, 0.67, 1.322, -0.26),
    (137, 0.72, 1.062, 0.176),
    (180, 0.643, 0.698, 0.511),
    (240, 0.531, 0.831, -0.06),
]:
    at = sec(f)
    hit(
        "Iron",
        at,
        "1043",
        -12,
        rate,
        pan,
        lo=129,
        hi=5391,
        skip=U(0, 0.09),
        dur=dur,
        tail=0.13,
    )
    air("Iron", at - 0.022, dur * 0.78, 1912, 10211, -23, pan, 0.172)
    for j in range(11):
        hit(
            "Falling",
            at + U(0, dur * 0.87),
            rng.choice(["Glass_light_003", "Metal_light_002", "Glass_light_001"]),
            U(-39, -28),
            U(0.771, 2.232),
            pan + U(-0.25, 0.25),
            lo=841,
            dur=U(0.031, 0.107),
        )
# The strongest local contact per short interval. Do not score resting contacts.
cells = {}
for force, ts, x, y, z in impulses:
    at = to_screen(ts)
    loc = np.clip((x - 1.8) / 9, -0.879, 0.879)
    cell = (int(at / 0.054), int((loc + 1) * 1.63))
    if at > 12.72 or y < -11.0 or force < 23.0:
        continue
    if cell in cells:
        continue
    cells[cell] = (float(force), at, loc)
for strength, at, pan in sorted(cells.values(), reverse=True)[:228]:
    size = np.clip(np.log10(strength / 26.0) / 2.01, 0.0, 1.0)
    db = -32.0 + size * 17.0 - max(0, at - 10.34) * 5.32
    choices = (
        ["Metal_heavy_000", "1778", "Metal_heavy_002", "Soft_heavy_001", "1300"]
        if size > 0.6
        else [
            "Metal_light_001",
            "Glass_light_002",
            "Metal_light_002",
            "1300",
            "Glass_heavy_001",
        ]
    )
    hit(
        "Falling",
        at,
        str(rng.choice(choices)),
        db,
        U(0.812, 1.48) * (1 - 0.462 * size),
        pan,
        lo=122,
        hi=12400,
        dur=U(0.079, 0.344) + size * 0.259,
    )
# One pitched shiver and two little taps continue after the body of the sound dies.
hit("Iron", sec(262), "Bell_heavy_001", -17, 0.573, 0.17, lo=71, dur=2.043, tail=0.427)
for f, rr, vol in [
    (278, 1.07, -22),
    (287, 1.197, -24),
    (293, 1.265, -27),
    (297, 1.356, -30),
]:
    hit(
        "Falling",
        sec(f),
        "Metal_light_001",
        vol,
        rr,
        -0.338,
        lo=430,
        dur=0.33,
        tail=0.126,
    )
    impact("Iron", sec(f), 382, 337, 0.085, vol - 4, -0.327)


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
        str(out / "Cascade.wav"),
    ],
    input=master.astype("<f4").tobytes(),
    check=True,
)
print(
    f"{len(events)} events in {len(final)} stereo stems. Mix and cue list saved in {out}."
)
