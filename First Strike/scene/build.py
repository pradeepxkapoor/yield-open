"""YIELD / First Strike. Original set, props and animation. Blender 5.x."""

import bpy, math, random, sys, os, time
import numpy as np
from mathutils import Vector as V, Matrix, Euler, Quaternion
from math import sin, cos, atan2, acos, asin, pi, exp, sqrt, radians as rad
from pathlib import Path

T0 = time.time()
if not bpy.app.background:
    raise RuntimeError("Start a new Blender process with -b to build this scene.")
base = Path(__file__).resolve().parent
root = base.parent
argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []


def opt(k, v):
    return argv[argv.index(k) + 1] if k in argv else v


import json

from string import hexdigits

cfg = json.loads((base / "settings.json").read_text(encoding="utf8"))
if "--settings" in argv:
    overrides = json.loads(Path(opt("--settings", "")).read_text(encoding="utf-8-sig"))
    if not isinstance(overrides, dict):
        raise ValueError("The scene preset must be a JSON object.")
    for field in overrides:
        if field not in cfg:
            raise ValueError("Unknown scene setting: " + field)
    cfg.update(overrides)
for field in ("enamel_dark", "enamel_light", "gold_dark", "gold_light"):
    code = cfg[field]
    if (
        not isinstance(code, str)
        or len(code) != 6
        or not all(c in hexdigits for c in code)
    ):
        raise ValueError(field + " requires six hex digits without #.")
for field, lo, hi in (
    ("glass_rays", 12, 72),
    ("wire_breaks", 0, 14),
    ("samples", 1, 4096),
):
    if type(cfg[field]) is not int or not lo <= cfg[field] <= hi:
        raise ValueError(f"Use an integer from {lo} to {hi} for {field}.")
for field in ("shutter", "wheel_speed", "exposure"):
    if type(cfg[field]) not in (int, float) or not math.isfinite(cfg[field]):
        raise ValueError(field + " must be a finite number.")
if type(cfg["initial_dust"]) is not bool or type(cfg["seed"]) is not int:
    raise ValueError("Use a boolean for initial_dust and an integer for seed.")
tmp = Path(opt("--out", str(root / "renders"))).resolve()
dest = Path(opt("--directory", str(root / "scenes"))).resolve()
test = "--test" in argv
if test:
    tmp.mkdir(parents=True, exist_ok=True)
if "--save" in argv:
    dest.mkdir(parents=True, exist_ok=True)
lite = "--lite" in argv
FPS = 24
N = 228
TAU = 2 * pi
random.seed(cfg["seed"])
U = random.uniform
R = random.random
X = V((1, 0, 0))
Y = V((0, 1, 0))
Z = V((0, 0, 1))
O = V((0, 0, 0))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.use_global_undo = False
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
s = bpy.context.scene
s.name = "01  FIRST STRIKE"
s.render.engine = "CYCLES"
s.render.fps = FPS
s.frame_start = 1
s.frame_end = N
s.render.resolution_x = 1920
s.render.resolution_y = 1080
s.render.resolution_percentage = int(opt("--size", 40 if test else 100))
s.cycles.samples = int(opt("--samples", 6 if test else cfg["samples"]))
s.cycles.use_adaptive_sampling = True
s.cycles.adaptive_threshold = 0.016
s.cycles.max_bounces = 7
s.cycles.glossy_bounces = 4
s.cycles.transmission_bounces = 6
s.cycles.diffuse_bounces = 3
s.cycles.transparent_max_bounces = 12
s.cycles.volume_bounces = 1
s.cycles.caustics_reflective = False
s.cycles.caustics_refractive = False
s.cycles.use_denoising = True
s.cycles.denoiser = "OPENIMAGEDENOISE"
s.render.use_motion_blur = "--sharp" not in argv
s.render.motion_blur_shutter = cfg["shutter"]
s.render.use_persistent_data = True
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.color_depth = "8"
s.render.image_settings.compression = 18
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.view_settings.exposure = cfg["exposure"]
s.cycles.device = "GPU"
if test or "--cpu" in argv:
    s.cycles.device = "CPU"
    if "--cpu" not in argv:
        pref = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                pref.compute_device_type = backend
                pref.get_devices()
            except (TypeError, RuntimeError):
                continue
            selected = next((dev for dev in pref.devices if dev.type == backend), None)
            if selected:
                for dev in pref.devices:
                    dev.use = dev.id == selected.id
                s.cycles.device = "GPU"
                print("Preview device", selected.name, flush=True)
                break


def include(f):
    exec(
        compile((base / (f + ".py")).read_text(encoding="utf8"), f + ".py", "exec"),
        globals(),
    )


def stage(n):
    global col
    col = bpy.data.collections.new(n)
    s.collection.children.link(col)
    print(
        n,
        len(bpy.data.objects),
        "objects",
        round(time.time() - T0, 2),
        "sec",
        flush=True,
    )


def setpose(o, pt, rot=None, parent=None):
    o.location = pt
    if rot is not None:
        if isinstance(rot, Quaternion):
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = rot
        else:
            o.rotation_euler = rot
    if parent:
        o.parent = parent
    return o


def obj(n, data=None, pt=O, rot=None, parent=None):
    o = bpy.data.objects.new(n, data)
    col.objects.link(o)
    if data is None:
        o.empty_display_size = 0.15
    return setpose(o, pt, rot, parent)


def mesh(n, vs, fs, m, smooth=False):
    d = bpy.data.meshes.new(n)
    d.from_pydata(vs, [], fs)
    d.update()
    if m:
        d.materials.append(m)
    if smooth:
        for p in d.polygons:
            p.use_smooth = True
    return d


def bevel(o, b, seg=3):
    if b:
        q = o.modifiers.new("Milled edges", "BEVEL")
        q.segments = seg
        q.width = b
        q.limit_method = "ANGLE"
        q.angle_limit = 0.44
        q.harden_normals = True
        q.use_clamp_overlap = True
    return o


def make(n, vs, fs, m, b=0, pt=O, rot=None, p=None, sm=False):
    return bevel(obj(n, mesh(n, vs, fs, m, sm), pt, rot, p), b)


def centered(n, vs, fs, m, b=0, p=None):
    c = sum((V(v) for v in vs), V()) / len(vs)
    return make(n, [V(v) - c for v in vs], fs, m, b, c, p=p)


boxes = {}
cycache = {}


def box(n, pt, sz, m, b=0, p=None, rot=None):
    t = tuple(sz) + (m,)
    if t not in boxes:
        x, y, z = V(sz) / 2
        vs = [(i * x, j * y, k * z) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
        boxes[t] = mesh(
            n,
            vs,
            [
                (0, 2, 3, 1),
                (4, 5, 7, 6),
                (0, 1, 5, 4),
                (2, 6, 7, 3),
                (0, 4, 6, 2),
                (1, 3, 7, 5),
            ],
            m,
        )
    return bevel(obj(n, boxes[t], pt, rot, p), b, 3 if b > 0.01 else 2)


def beam(n, a, b, width, depth, m, be=0, p=None):
    v = V(b) - V(a)
    return box(
        n,
        (V(a) + V(b)) * 0.5,
        (width, depth, v.length),
        m,
        be,
        p,
        v.to_track_quat("Z", "Y"),
    )


def cyl(n, pt, r, L, m, b=0, p=None, axis=Z, seg=48):
    t = (r, L, m, seg)
    if t not in cycache:
        vs = [
            (r * cos(TAU * i / seg), r * sin(TAU * i / seg), z)
            for z in (-L / 2, L / 2)
            for i in range(seg)
        ]
        fs = [(i, (i + 1) % seg, (i + 1) % seg + seg, i + seg) for i in range(seg)]
        fs.extend([tuple(reversed(range(seg))), tuple(range(seg, seg * 2))])
        d = mesh(n, vs, fs, m, False)
        if seg > 9:
            for i in range(seg):
                d.polygons[i].use_smooth = True
        cycache[t] = d
    return bevel(
        obj(n, cycache[t], pt, Z.rotation_difference(V(axis).normalized()), p),
        b,
        3 if b > 0.008 else 2,
    )


def pipe(n, a, b, r, m, p=None, seg=24, be=0):
    v = V(b) - V(a)
    return cyl(n, (V(a) + V(b)) * 0.5, r, v.length, m, be, p, v, seg)


def ring(n, pt, r, Rr, L, m, b=0, p=None, axis=Y, seg=112):
    vs = []
    fs = []
    for i in range(seg):
        a = TAU * i / seg
        for u, v in [(r, -L / 2), (Rr, -L / 2), (Rr, L / 2), (r, L / 2)]:
            vs.append((u * cos(a), u * sin(a), v))
        j = i * 4
        k = ((i + 1) % seg) * 4
        for q in range(4):
            fs.append((j + q, k + q, k + (q + 1) % 4, j + (q + 1) % 4))
    d = mesh(n, vs, fs, m)
    for i in range(1, len(fs), 2):
        d.polygons[i].use_smooth = True
    return bevel(obj(n, d, pt, Z.rotation_difference(V(axis).normalized()), p), b)


def tor(n, pt, r, t, m, p=None, axis=Y, seg=64, minor=12):
    vs = []
    fs = []
    for i in range(seg):
        a = TAU * i / seg
        for j in range(minor):
            u = TAU * j / minor
            v = r + t * cos(u)
            vs.append((v * cos(a), v * sin(a), t * sin(u)))
            k = (i + 1) % seg
            l = (j + 1) % minor
            fs.append((i * minor + j, k * minor + j, k * minor + l, i * minor + l))
    return make(
        n, vs, fs, m, 0, pt, Z.rotation_difference(V(axis).normalized()), p, True
    )


def line(n, pts, rad, m, p=None, res=2):
    d = bpy.data.curves.new(n, "CURVE")
    d.dimensions = "3D"
    d.resolution_u = 1
    d.bevel_depth = rad
    d.bevel_resolution = res
    d.use_fill_caps = True
    sp = d.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for a, b in zip(sp.points, pts):
        a.co = (*b, 1)
    d.materials.append(m)
    return obj(n, d, parent=p)


def flatpoly(n, pts, d, m, b=0, p=None):
    # Counter-clockwise x,z profile extruded across the y axis.
    l = len(pts)
    if sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(pts, pts[1:] + pts[:1])) < 0:
        pts = list(reversed(pts))
    vs = [(x, y, z) for y in (-d / 2, d / 2) for x, z in pts]
    fs = [tuple(range(l)), tuple(reversed(range(l, l * 2)))]
    fs.extend((i, i + l, (i + 1) % l + l, (i + 1) % l) for i in range(l))
    return centered(n, vs, fs, m, b, p)


def sphere(n, pt, r, m, p=None, seg=32, lat=16):
    vs = [(0, 0, r)]
    fs = []
    for j in range(1, lat):
        a = pi * j / lat
        for i in range(seg):
            h = TAU * i / seg
            vs.append((r * sin(a) * cos(h), r * sin(a) * sin(h), r * cos(a)))
            q = 1 + i + (j - 1) * seg
            k = 1 + (i + 1) % seg + (j - 1) * seg
            if j == 1:
                fs.append((0, q, k))
            else:
                fs.append((q - seg, q, k, k - seg))
            if j == lat - 1:
                fs.append((q, len(range((lat - 1) * seg)) + 1, k))
    vs.append((0, 0, -r))
    return make(n, vs, fs, m, 0, pt, None, p, True)


def bolt(pt, r, p=None, m=None, axis=-Y, detail=1):
    if m is None:
        m = nickel
    loc = V(pt)
    v = V(axis).normalized()
    if detail:
        cyl(
            "Keeper washer",
            loc + v * r * 0.105,
            r * 1.23,
            r * 0.21,
            iron,
            0.004,
            p,
            v,
            24,
        )
    cyl(
        "Forged hex",
        loc + v * r * 0.47,
        r,
        r * 0.70,
        m,
        r * 0.105 if detail else 0,
        p,
        v,
        6,
    )
    if detail > 1:
        cyl("Stud", loc + v * r * 0.93, r * 0.54, r * 0.34, gun, 0.004, p, v, 24)
        cyl("Witness dot", loc + v * r * 1.11, r * 0.18, r * 0.011, black, 0, p, v, 8)


def cable(n, pt, length, r, p, detail=True):
    ob = obj(n, pt=pt, parent=p)
    cyl(n + " core", Z * length / 2, r * 0.68, length, gun, p=ob, seg=20)
    turns = length / (r * 15)
    for i in range(6):
        phase = i * TAU / 6
        steps = int(turns * 25) + 1
        path = []
        for k in range(steps + 1):
            f = k / steps
            a = phase + TAU * turns * f
            path.append(V((0.68 * r * cos(a), 0.68 * r * sin(a), length * f)))
        line("Right lay", path, r * 0.33, wire, ob, 1)
        if detail:
            for j in [-1, 1]:
                line(
                    "Drawn steel",
                    [
                        (a.x * 1.48 - j * 0.16 * a.y, a.y * 1.48 + j * 0.16 * a.x, a.z)
                        for a in path
                    ],
                    r * 0.039,
                    nickel,
                    ob,
                    0,
                )
    return ob


def marker(kind, t):
    s.timeline_markers.new(kind, frame=round(t * FPS) + 1)


for mod in [
    "materials",
    "mill",
    "engine",
    "dress",
    "impact",
    "fx",
    "motion",
    "tension",
    "lighting",
    "finish",
    "assets",
]:
    include(mod)
s.frame_set(1)
print("Scene built", len(bpy.data.objects), time.time() - T0, flush=True)
if "--audit" in argv:
    include("audit")
if "--save" in argv:
    bpy.context.preferences.filepaths.save_version = 0
    project_file = dest / opt("--save", "First Strike.blend")
    if project_file.exists() and "--replace" not in argv:
        raise FileExistsError(
            "Use a new project filename or pass --replace for a deliberate rebuild."
        )
    bpy.ops.wm.save_as_mainfile(
        filepath=str(project_file), compress=True, relative_remap=False
    )
if test:
    f = int(opt("--frame", "94"))
    if not 1 <= f <= N:
        raise ValueError("The preview frame must be between 1 and 228.")
    s.frame_set(f)
    s.render.filepath = str(tmp / (opt("--name", "test") + "_%03d.png" % f))
    if Path(s.render.filepath).exists() and "--replace" not in argv:
        raise FileExistsError("Use another --name for this still, or --replace.")
    bpy.ops.render.render(write_still=True)
