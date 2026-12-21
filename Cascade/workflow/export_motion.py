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
labels = [
    "hub",
    "bearing",
    "pinion",
    "governor",
    "pendulum",
    "stairs",
    "landing",
    "rollers",
    "sling-a",
    "sling-b",
    "rim-00",
    "rib-00",
    "rim-01",
    "rim-02",
    "rib-02",
    "rim-03",
    "rim-04",
    "rib-04",
    "rim-05",
    "rim-06",
    "rib-06",
    "rim-07",
    "rim-08",
    "rib-08",
    "rim-09",
    "rim-10",
    "rib-10",
    "rim-11",
    "rim-12",
    "rib-12",
    "rim-13",
    "rim-14",
    "rib-14",
    "rim-15",
]
active = [
    s.objects[k]
    for k in [
        "Central ironwork",
        "Trunnion • constrained fall",
        "Pinion",
        "Governor wheel",
        "Ball and sling",
        "Broken stringers",
        "Gallery overhang",
        "Rollers tear free",
        "Sling tail 0",
        "Sling tail 1",
        "Segment 00",
        "Rib 00",
        "Segment 01",
        "Segment 02",
        "Rib 02",
        "Segment 03",
        "Segment 04",
        "Rib 04",
        "Segment 05",
        "Segment 06",
        "Rib 06",
        "Segment 07",
        "Segment 08",
        "Rib 08",
        "Segment 09",
        "Segment 10",
        "Rib 10",
        "Segment 11",
        "Segment 12",
        "Rib 12",
        "Segment 13",
        "Segment 14",
        "Rib 14",
        "Segment 15",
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
for f in range(1, 313):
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
