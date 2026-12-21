"""Export a small per-frame motion table for the rigid props, with no dependencies beyond Blender."""

import bpy, json, sys, argparse
from pathlib import Path
from mathutils import Matrix

ap = argparse.ArgumentParser()
ap.add_argument(
    "--out",
    type=Path,
    default=Path(__file__).resolve().parents[1] / "props" / "motion.json",
)
ap.add_argument("--replace", action="store_true")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
s = bpy.context.scene
labels = ["housing", "scale", "pointer", "sector", "pinion", "valve", "feed", "wheel"]
active = [
    s.objects[k]
    for k in [
        "Gauge housing",
        "Dial assembly",
        "Pointer",
        "Sector wheel",
        "Pinion",
        "Gate valve",
        "Feed assembly",
        "Pump wheel",
    ]
]
name = lambda i: labels[i]
result = {
    "convention": "glTF, metres, +Y up, quaternion xyzw. Row 0 is frame 1. World origin follows the scene. Geometry is rigid here. Use the master scene for deformation.",
    "fps": 24,
    "nodes": [
        {"name": o.name, "asset": name(i) + ".glb"} for i, o in enumerate(active)
    ],
    "columns": ["x", "y", "z", "qx", "qy", "qz", "qw"],
    "frames": [],
}
convert = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
offset = s.camera.location.copy() * 0
prev = {}
for f in range(1, 181):
    s.frame_set(f)
    row = []
    for i, o in enumerate(active):
        p = convert @ (
            (o.matrix_world.translation - offset) * s.unit_settings.scale_length
        )
        q = (
            convert @ o.matrix_world.to_quaternion().to_matrix() @ convert.transposed()
        ).to_quaternion()
        if f > 1 and prev[i].dot(q) < 0:
            q.negate()
        prev[i] = q.copy()
        row.append([round(v, 7) for v in (*p, q.x, q.y, q.z, q.w)])
    result["frames"].append(row)
args.out.parent.mkdir(parents=True, exist_ok=True)
with args.out.open("w" if args.replace else "x", encoding="utf8") as h:
    json.dump(result, h, separators=(",", ":"))
print("EXPORTED", len(active), "rigid tracks,", len(result["frames"]), "frames")
