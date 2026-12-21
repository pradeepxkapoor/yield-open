"""Check a saved shot in the background without rendering or changing it."""

from pathlib import Path
import sys, json, math

import bpy

if not bpy.app.background or not bpy.data.filepath:
    raise RuntimeError("Open the shot using Blender -b before running these checks.")
s = bpy.context.scene
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
settings = json.loads(
    (Path(__file__).resolve().parents[1] / "scene/settings.json").read_text("utf-8")
)
if args:
    settings.update(json.loads(Path(args[0]).read_text("utf-8-sig")))


def check(value, message):
    if not value:
        raise ValueError(message)


check(
    (s.frame_start, s.frame_end, s.render.fps, s.render.fps_base) == (1, 228, 24, 1),
    "Unexpected timeline",
)
check(s.camera and s.camera.type == "CAMERA", "Camera missing")
check(
    (s.render.resolution_x, s.render.resolution_y) == (1920, 1080),
    "Unexpected source resolution",
)
check(s.render.filepath.startswith("//"), "Output directory is not relative")
check(not [p for p in bpy.utils.blend_paths() if p], "Unexpected external dependencies")
check(
    s["seed"] == settings["seed"], "The scene seed differs from the supplied settings"
)
check(
    not any(t.use_module for t in bpy.data.texts),
    "A text block is set to run automatically",
)
assets = {
    k: sum(1 for obj in getattr(bpy.data, k) if obj.asset_data)
    for k in ["materials", "collections", "node_groups"]
}
check(
    assets["materials"] >= 12
    and assets["collections"] >= 10
    and assets["node_groups"] >= 1,
    "Missing marked assets",
)
objects = bpy.data.objects
nwire = sum(o.name.startswith("Steel strand • breaking") for o in objects)
check(nwire == settings["wire_breaks"] * 2, "Wire end count differs from settings")
pane = [o for o in objects if o.name.startswith("Pane • ")]
check(len(pane) > 60, "Expected the full plate glass, including shards")
check(len(s.timeline_markers) >= 7, "Missing timing markers")


def point(name, f):
    s.frame_set(f)
    return objects[name].matrix_world.translation.copy()


def travel(name, start, end):
    delta = (point(name, start) - point(name, end)).length
    check(math.isfinite(delta) and delta > 0.08, "No motion for " + name)
    return round(delta, 4)


motion = {
    name: travel(name, a, b)
    for name, a, b in [
        ("Ball and sling", 1, 49),
        ("Trunnion • constrained fall", 110, 188),
        ("Freed stud", 66, 144),
        ("Safety sling 0", 92, 190),
        (s.camera.name, 1, 228),
    ]
}
for f in [1, 49, 67, 89, 119, 127, 180, 228]:
    s.frame_set(f)
    check(
        all(math.isfinite(v) for row in s.camera.matrix_world for v in row),
        "Non-finite camera matrix",
    )
    check(s.camera.data.lens > 0, "Invalid lens")
s.frame_set(1)
summary = dict(
    objects=len(objects),
    actions=len(bpy.data.actions),
    assets=assets,
    glass_pieces=len(pane),
    wire_ends=nwire,
    travel_m=motion,
    markers={m.name: m.frame for m in s.timeline_markers},
)
print("PASS", json.dumps(summary, sort_keys=True), flush=True)
